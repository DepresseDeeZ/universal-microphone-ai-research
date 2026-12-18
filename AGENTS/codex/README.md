# OpenAI Codex Integration

This adapter connects [OpenAI Codex](https://github.com/openai/codex) to the canonical skills in [`../../SKILLS/`](../../SKILLS/).

## Official Conventions Supported

- **Project Context:** [`AGENTS.md`](../../AGENTS.md) at the repository root is automatically read by OpenAI Codex.
- **Skill Directories:** OpenAI Codex recognizes:
  - `.agents/skills/<skill-name>/` (project)
  - `~/.agents/skills/<skill-name>/` (user)

## Installation

### macOS / Linux / Git Bash (`install.sh`)

```bash
# Project scope (links SKILLS/* into .agents/skills/)
./AGENTS/codex/install.sh --scope project --mode symlink

# User scope (links SKILLS/* into ~/.agents/skills/)
./AGENTS/codex/install.sh --scope user --mode symlink

# Copy instead of symlink
./AGENTS/codex/install.sh --scope user --mode copy
```

### Windows PowerShell 5.1+ (`install.ps1`)

Uses NTFS directory junctions (`-Mode Junction`) by default so no administrator privileges are required.

```powershell
# Project scope (junctions SKILLS/* into .agents\skills\)
.\AGENTS\codex\install.ps1 -Scope Project -Mode Junction

# User scope (junctions SKILLS/* into ~\.agents\skills\)
.\AGENTS\codex\install.ps1 -Scope User -Mode Junction

# Copy instead of junction
.\AGENTS\codex\install.ps1 -Scope User -Mode Copy
```
