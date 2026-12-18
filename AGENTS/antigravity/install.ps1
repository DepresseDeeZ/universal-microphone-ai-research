[CmdletBinding()]
param(
    [ValidateSet('Project', 'User')]
    [string]$Scope = 'User',

    [ValidateSet('Junction', 'Copy')]
    [string]$Mode = 'Junction',

    [string]$Target = ''
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$SkillsSrc = Join-Path $RepoRoot 'SKILLS'

if (-not (Test-Path -Path $SkillsSrc -PathType Container)) {
    throw "Canonical SKILLS directory not found at: $SkillsSrc"
}

if ([string]::IsNullOrWhiteSpace($Target)) {
    if ($Scope -eq 'Project') {
        $Target = Join-Path $RepoRoot '.agents\skills'
    } else {
        $Target = Join-Path $HOME '.gemini\config\skills'
    }
}

if (-not (Test-Path -Path $Target -PathType Container)) {
    New-Item -ItemType Directory -Path $Target -Force | Out-Null
}

$SkillDirs = Get-ChildItem -Path $SkillsSrc -Directory
$Count = 0

foreach ($SkillDir in $SkillDirs) {
    $Dest = Join-Path $Target $SkillDir.Name

    if (Test-Path -LiteralPath $Dest) {
        $Existing = Get-Item -LiteralPath $Dest -Force
        if ($Existing.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            $Existing.Delete()
        } else {
            Remove-Item -LiteralPath $Dest -Recurse -Force
        }
    }

    if ($Mode -eq 'Junction') {
        New-Item -ItemType Junction -Path $Dest -Target $SkillDir.FullName | Out-Null
    } else {
        Copy-Item -LiteralPath $SkillDir.FullName -Destination $Dest -Recurse -Force
    }

    $Count++
}

$SkillsJsonPath = Join-Path $HOME '.gemini\config\skills.json'
$EscapedSkillsSrc = $SkillsSrc.Replace('\', '\\')

Write-Output "Installed $Count Antigravity skills into $Target (Mode: $Mode)."
Write-Output ""
Write-Output "Optional: To register via $SkillsJsonPath without overwriting existing config,"
Write-Output "merge the following entry into its `"entries`" array:"
Write-Output "  { `"path`": `"$EscapedSkillsSrc`" }"
