# Claude Code Integration

This adapter connects [Claude Code](https://docs.anthropic.com/en/docs/claude-code) to the canonical skills in [`../../SKILLS/`](../../SKILLS/).

## Official Conventions Supported

1. **Plugin Manifest (Zero-Install at Repo Root)**
   - [`.claude-plugin/plugin.json`](../../.claude-plugin/plugin.json) already declares `"skills": "./SKILLS"`.
   - [`CLAUDE.md`](../../CLAUDE.md) at the repository root provides project-level instructions.
   - When using this repository directly as a Claude Code plugin, no extra installation step is required.

2. **Direct Skill Linking / Copying**
   - Project scope: `.claude/skills/<skill-name>/`
   - User scope: `~/.claude/skills/<skill-name>/`

## Installation

### macOS / Linux / Git Bash (`install.sh`)

```bash
# Project scope (links SKILLS/* into .claude/skills/)
./AGENTS/claude/install.sh --scope project --mode symlink

# User scope (links SKILLS/* into ~/.claude/skills/)
./AGENTS/claude/install.sh --scope user --mode symlink

# Copy instead of symlink
./AGENTS/claude/install.sh --scope user --mode copy

# Custom target directory
./AGENTS/claude/install.sh --target /path/to/project/.claude/skills --mode symlink
```

### Windows PowerShell 5.1+ (`install.ps1`)

Uses NTFS directory junctions (`-Mode Junction`) by default so no administrator privileges are required.

```powershell
# Project scope (junctions SKILLS/* into .claude\skills\)
.\AGENTS\claude\install.ps1 -Scope Project -Mode Junction

# User scope (junctions SKILLS/* into ~\.claude\skills\)
.\AGENTS\claude\install.ps1 -Scope User -Mode Junction

# Copy instead of junction
.\AGENTS\claude\install.ps1 -Scope User -Mode Copy
```
