#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
SKILLS_SRC="${REPO_ROOT}/SKILLS"

SCOPE="user"
MODE="symlink"
TARGET_DIR=""

usage() {
  cat <<'EOF'
Usage: install.sh [--scope project|user] [--mode symlink|copy] [--target <dir>]

Options:
  --scope   Install into project (.agents/skills) or user (~/.gemini/config/skills). Default: user
  --mode    Use symlink or copy. Default: symlink
  --target  Override destination directory (ignores --scope)
  -h, --help Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --scope)
      SCOPE="${2:?Missing value for --scope}"
      shift 2
      ;;
    --mode)
      MODE="${2:?Missing value for --mode}"
      shift 2
      ;;
    --target)
      TARGET_DIR="${2:?Missing value for --target}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ ! -d "${SKILLS_SRC}" ]]; then
  echo "Error: Canonical SKILLS directory not found at ${SKILLS_SRC}" >&2
  exit 1
fi

if [[ -z "${TARGET_DIR}" ]]; then
  case "${SCOPE}" in
    project) TARGET_DIR="${REPO_ROOT}/.agents/skills" ;;
    user)    TARGET_DIR="${HOME}/.gemini/config/skills" ;;
    *)
      echo "Error: Invalid --scope '${SCOPE}'. Expected 'project' or 'user'." >&2
      exit 1
      ;;
  esac
fi

case "${MODE}" in
  symlink|copy) ;;
  *)
    echo "Error: Invalid --mode '${MODE}'. Expected 'symlink' or 'copy'." >&2
    exit 1
    ;;
esac

mkdir -p "${TARGET_DIR}"

count=0
for skill_dir in "${SKILLS_SRC}"/*; do
  [[ -d "${skill_dir}" ]] || continue
  skill_name="$(basename "${skill_dir}")"
  dest="${TARGET_DIR}/${skill_name}"

  if [[ -L "${dest}" ]]; then
    rm -f "${dest}"
  elif [[ -d "${dest}" ]]; then
    rm -rf "${dest}"
  fi

  if [[ "${MODE}" == "symlink" ]]; then
    ln -s "${skill_dir}" "${dest}"
  else
    cp -R "${skill_dir}" "${dest}"
  fi
  count=$((count + 1))
done

echo "Installed ${count} Antigravity skills into ${TARGET_DIR} (mode: ${MODE})."
echo ""
echo "Optional: To register via ~/.gemini/config/skills.json without overwriting existing config,"
echo "merge the following entry into the \"entries\" array in ${HOME}/.gemini/config/skills.json:"
echo "  { \"path\": \"${SKILLS_SRC}\" }"
