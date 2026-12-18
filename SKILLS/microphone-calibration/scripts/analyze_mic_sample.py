#!/usr/bin/env python3
"""Zero-dependency PCM WAV microphone sample diagnostics (Python 3 stdlib only).

Analyzes 16-bit, 24-bit, 32-bit integer, or 32-bit IEEE float WAV files and emits
JSON diagnostics: sample rate, channels, duration, RMS/peak dBFS, rail-clipping
plateaus, excess kurtosis, 50/60 Hz Goertzel hum energy, and coarse spectral
band balance.
"""

import argparse
import cmath
import json
import math
import statistics
import struct
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def _read_wav_samples(path: Path) -> Tuple[int, int, int, str, List[float]]:
    """Parse a RIFF/WAV file and return (sample_rate, channels, sampwidth, fmt_name, mono_samples).

    Supports PCM int (format 1: 16/24/32-bit) and IEEE float (format 3: 32-bit),
    plus WAVE_FORMAT_EXTENSIBLE (0xFFFE) with PCM or IEEE float subformat.
    """
    data = path.read_bytes()
    if len(data) < 44 or data[0:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError(f"Not a valid RIFF/WAVE file: {path}")

    pos = 12
    audio_format: Optional[int] = None
    channels: Optional[int] = None
    sample_rate: Optional[int] = None
    bits_per_sample: Optional[int] = None
    raw_audio: Optional[bytes] = None

    while pos + 8 <= len(data):
        chunk_id = data[pos : pos + 4]
        chunk_size = struct.unpack_from("<I", data, pos + 4)[0]
        chunk_data_start = pos + 8
        chunk_data_end = min(chunk_data_start + chunk_size, len(data))

        if chunk_id == b"fmt ":
            if chunk_size < 16:
                raise ValueError("Invalid fmt chunk size")
            (
                fmt_tag,
                ch,
                sr,
                _byte_rate,
                _block_align,
                bps,
            ) = struct.unpack_from("<HHIIHH", data, chunk_data_start)
            if fmt_tag == 0xFFFE and chunk_size >= 40:
                subformat_tag = struct.unpack_from("<H", data, chunk_data_start + 24)[0]
                fmt_tag = subformat_tag
            audio_format = fmt_tag
            channels = ch
            sample_rate = sr
            bits_per_sample = bps
        elif chunk_id == b"data":
            raw_audio = data[chunk_data_start:chunk_data_end]

        pos = chunk_data_start + chunk_size + (chunk_size & 1)

    if (
        audio_format is None
        or channels is None
        or sample_rate is None
        or bits_per_sample is None
        or raw_audio is None
    ):
        raise ValueError("Missing required fmt or data chunk in WAV file")

    if channels < 1 or sample_rate < 1:
        raise ValueError(f"Invalid channels={channels} or sample_rate={sample_rate}")

    sampwidth = bits_per_sample // 8
    total_samples = len(raw_audio) // sampwidth
    num_frames = total_samples // channels
    if num_frames == 0:
        raise ValueError("WAV file contains zero audio frames")

    raw_audio = raw_audio[: num_frames * channels * sampwidth]

    if audio_format == 1:
        fmt_name = "pcm_int"
        if bits_per_sample == 16:
            unpacked = struct.unpack(f"<{num_frames * channels}h", raw_audio)
            scale = 1.0 / 32768.0
            norm = [s * scale for s in unpacked]
        elif bits_per_sample == 24:
            scale = 1.0 / 8388608.0
            norm = []
            for i in range(0, len(raw_audio), 3):
                b0, b1, b2 = raw_audio[i], raw_audio[i + 1], raw_audio[i + 2]
                val = b0 | (b1 << 8) | (b2 << 16)
                if val & 0x800000:
                    val -= 0x1000000
                norm.append(val * scale)
        elif bits_per_sample == 32:
            unpacked = struct.unpack(f"<{num_frames * channels}i", raw_audio)
            scale = 1.0 / 2147483648.0
            norm = [s * scale for s in unpacked]
        else:
            raise ValueError(f"Unsupported PCM bit depth: {bits_per_sample}")
    elif audio_format == 3:
        fmt_name = "ieee_float"
        if bits_per_sample == 32:
            norm = list(struct.unpack(f"<{num_frames * channels}f", raw_audio))
        else:
            raise ValueError(f"Unsupported IEEE float bit depth: {bits_per_sample}")
    else:
        raise ValueError(f"Unsupported WAV format tag: {audio_format}")

    if channels == 1:
        mono = norm
    else:
        inv_ch = 1.0 / channels
        mono = [
            sum(norm[i * channels : (i + 1) * channels]) * inv_ch
            for i in range(num_frames)
        ]

    return sample_rate, channels, sampwidth, fmt_name, mono


def _to_dbfs(linear_amp: float, floor_db: float = -120.0) -> float:
    """Convert linear amplitude in [0, 1+] to dBFS with a safe floor."""
    if linear_amp <= 1e-12:
        return floor_db
    return round(max(floor_db, 20.0 * math.log10(linear_amp)), 2)


def _count_clipping_plateaus(
    samples: List[float], threshold: float = 0.99, min_consecutive: int = 3
) -> Tuple[int, int]:
    """Count consecutive rail-clipping plateaus (>= threshold for >= min_consecutive samples)."""
    plateau_count = 0
    clipped_samples = 0
    run_len = 0
    run_sign = 0

    for x in samples:
        ax = abs(x)
        sign = 1 if x >= 0.0 else -1
        if ax >= threshold:
            clipped_samples += 1
            if run_len == 0 or sign == run_sign:
                run_len += 1
                run_sign = sign
            else:
                if run_len >= min_consecutive:
                    plateau_count += 1
                run_len = 1
                run_sign = sign
        else:
            if run_len >= min_consecutive:
                plateau_count += 1
            run_len = 0
            run_sign = 0

    if run_len >= min_consecutive:
        plateau_count += 1

    return plateau_count, clipped_samples


def _excess_kurtosis(samples: List[float]) -> float:
    """Compute population excess kurtosis (normal=0, clipped<0, speech>0)."""
    n = len(samples)
    if n < 4:
        return 0.0
    mean = statistics.fmean(samples)
    m2 = 0.0
    m4 = 0.0
    for x in samples:
        d = x - mean
        d2 = d * d
        m2 += d2
        m4 += d2 * d2
    m2 /= n
    m4 /= n
    if m2 <= 1e-24:
        return 0.0
    return round((m4 / (m2 * m2)) - 3.0, 3)


def _goertzel_dbfs(samples: List[float], sample_rate: int, target_hz: float) -> float:
    """Estimate single-frequency magnitude in dBFS using Hann-windowed Goertzel."""
    n = len(samples)
    if n == 0 or target_hz >= sample_rate * 0.5:
        return -120.0

    omega = 2.0 * math.pi * target_hz / sample_rate
    coeff = 2.0 * math.cos(omega)
    q1 = 0.0
    q2 = 0.0
    two_pi_over_n = 2.0 * math.pi / max(1, n - 1)
    win_sum = 0.0

    for idx, x in enumerate(samples):
        w = 0.5 * (1.0 - math.cos(two_pi_over_n * idx))
        win_sum += w
        q0 = coeff * q1 - q2 + (x * w)
        q2 = q1
        q1 = q0

    real = q1 - q2 * math.cos(omega)
    imag = q2 * math.sin(omega)
    mag = (2.0 * math.hypot(real, imag)) / max(1e-12, win_sum)
    return _to_dbfs(mag)


def _fft_radix2(buf: List[complex]) -> List[complex]:
    """Iterative Cooley-Tukey radix-2 FFT (len(buf) must be a power of 2)."""
    n = len(buf)
    out = list(buf)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            out[i], out[j] = out[j], out[i]

    length = 2
    while length <= n:
        half = length >> 1
        angle = -2.0 * math.pi / length
        w_step = cmath.rect(1.0, angle)
        for start in range(0, n, length):
            w = 1.0 + 0.0j
            for k in range(half):
                even = out[start + k]
                odd = out[start + k + half] * w
                out[start + k] = even + odd
                out[start + k + half] = even - odd
                w *= w_step
        length <<= 1
    return out


def _spectral_band_balance(
    samples: List[float], sample_rate: int
) -> Tuple[Dict[str, float], int]:
    """Compute averaged coarse spectral band energies (dBFS) and effective bandwidth."""
    nfft = 2048
    hop = 1024
    if len(samples) < nfft:
        padded = samples + [0.0] * (nfft - len(samples))
        frames = [padded]
    else:
        # Cap frame count to keep stdlib runtime fast on very long recordings.
        max_frames = 200
        step = max(hop, (len(samples) - nfft) // max_frames)
        frames = [
            samples[i : i + nfft] for i in range(0, len(samples) - nfft + 1, step)
        ]

    hann = [0.5 * (1.0 - math.cos(2.0 * math.pi * k / (nfft - 1))) for k in range(nfft)]
    hann_norm = sum(hann)

    bands = [
        ("sub_bass_20_80_hz", 20.0, 80.0),
        ("low_body_80_250_hz", 80.0, 250.0),
        ("low_mid_250_500_hz", 250.0, 500.0),
        ("mid_500_2000_hz", 500.0, 2000.0),
        ("presence_2000_6000_hz", 2000.0, 6000.0),
        ("air_6000_20000_hz", 6000.0, 20000.0),
    ]

    nyquist = sample_rate * 0.5
    bin_hz = sample_rate / nfft
    half_bins = nfft // 2

    accum_power = [0.0] * len(bands)
    for frame in frames:
        windowed = [complex(frame[k] * hann[k], 0.0) for k in range(nfft)]
        spec = _fft_radix2(windowed)
        # Single-sided power normalized to full-scale sine wave
        powers = [
            ((abs(spec[k]) * 2.0 / hann_norm) ** 2) for k in range(half_bins + 1)
        ]
        for b_idx, (_, lo, hi) in enumerate(bands):
            if lo >= nyquist:
                continue
            eff_hi = min(hi, nyquist)
            k_lo = max(1, int(math.ceil(lo / bin_hz)))
            k_hi = min(half_bins, int(math.floor(eff_hi / bin_hz)))
            if k_hi >= k_lo:
                accum_power[b_idx] += sum(powers[k_lo : k_hi + 1])

    num_frames = max(1, len(frames))
    band_dbfs: Dict[str, float] = {}
    for b_idx, (name, lo, hi) in enumerate(bands):
        if lo >= nyquist:
            band_dbfs[name] = -120.0
        else:
            rms_band = math.sqrt(accum_power[b_idx] / num_frames)
            band_dbfs[name] = _to_dbfs(rms_band)

    mid_db = band_dbfs["mid_500_2000_hz"]
    if band_dbfs["air_6000_20000_hz"] >= mid_db - 30.0 and nyquist >= 14000.0:
        eff_bw = int(min(20000, nyquist))
    elif band_dbfs["presence_2000_6000_hz"] >= mid_db - 30.0 and nyquist >= 6000.0:
        eff_bw = int(min(8000, nyquist))
    else:
        eff_bw = int(min(4000, nyquist))

    return band_dbfs, eff_bw


def analyze_wav(path: Path) -> Dict[str, object]:
    """Run full diagnostic suite on a WAV file and return a JSON-serializable dict."""
    sample_rate, channels, sampwidth, fmt_name, mono = _read_wav_samples(path)
    num_frames = len(mono)
    duration_sec = round(num_frames / sample_rate, 3)

    rms = math.sqrt(sum(x * x for x in mono) / num_frames)
    peak = max(abs(x) for x in mono)
    rms_dbfs = _to_dbfs(rms)
    peak_dbfs = _to_dbfs(peak)

    plateau_count, clipped_samples = _count_clipping_plateaus(mono)
    kurtosis = _excess_kurtosis(mono)

    # Analyze up to first 4 seconds for Goertzel hum detection to keep runtime fast
    hum_slice = mono[: min(len(mono), sample_rate * 4)]
    hz_50 = _goertzel_dbfs(hum_slice, sample_rate, 50.0)
    hz_60 = _goertzel_dbfs(hum_slice, sample_rate, 60.0)
    hz_100 = _goertzel_dbfs(hum_slice, sample_rate, 100.0)
    hz_120 = _goertzel_dbfs(hum_slice, sample_rate, 120.0)
    side_45 = _goertzel_dbfs(hum_slice, sample_rate, 45.0)
    side_55 = _goertzel_dbfs(hum_slice, sample_rate, 55.0)
    side_65 = _goertzel_dbfs(hum_slice, sample_rate, 65.0)

    hum_50_prominence = hz_50 - max(side_45, side_55)
    hum_60_prominence = hz_60 - max(side_55, side_65)
    dominant_mains: Optional[int] = None
    hum_detected = False
    if hum_50_prominence >= 10.0 and hz_50 > hz_60 + 3.0 and hz_50 > -70.0:
        dominant_mains = 50
        hum_detected = True
    elif hum_60_prominence >= 10.0 and hz_60 > hz_50 + 3.0 and hz_60 > -70.0:
        dominant_mains = 60
        hum_detected = True

    band_balance, eff_bw = _spectral_band_balance(mono, sample_rate)

    return {
        "file": str(path.name),
        "sample_rate_hz": sample_rate,
        "channels": channels,
        "sample_width_bytes": sampwidth,
        "sample_format": fmt_name,
        "num_frames": num_frames,
        "duration_sec": duration_sec,
        "rms_dbfs": rms_dbfs,
        "peak_dbfs": peak_dbfs,
        "clipping": {
            "plateau_count": plateau_count,
            "clipped_samples": clipped_samples,
            "threshold": 0.99,
            "min_consecutive": 3,
            "clipping_detected": plateau_count > 0,
        },
        "excess_kurtosis": kurtosis,
        "hum_analysis": {
            "hz_50_dbfs": hz_50,
            "hz_60_dbfs": hz_60,
            "hz_100_dbfs": hz_100,
            "hz_120_dbfs": hz_120,
            "dominant_mains_hz": dominant_mains,
            "hum_detected": hum_detected,
        },
        "spectral_band_balance_dbfs": band_balance,
        "effective_bandwidth_hz": eff_bw,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze a PCM/IEEE-float WAV microphone sample (stdlib-only)."
    )
    parser.add_argument("wav_path", type=Path, help="Path to input .wav file")
    parser.add_argument(
        "--pretty", action="store_true", help="Pretty-print JSON output"
    )
    args = parser.parse_args(argv)

    if not args.wav_path.is_file():
        print(f"Error: file not found: {args.wav_path}", file=sys.stderr)
        return 1

    try:
        result = analyze_wav(args.wav_path)
    except Exception as exc:
        print(f"Error analyzing WAV: {exc}", file=sys.stderr)
        return 1

    indent = 2 if args.pretty else None
    print(json.dumps(result, indent=indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
