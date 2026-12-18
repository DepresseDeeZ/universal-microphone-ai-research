# Generic Agent Integration (`agentskills.io`)

This adapter follows the open [Agent Skills](https://agentskills.io) directory convention to connect tools such as **Cursor**, **GitHub Copilot CLI**, **Goose**, **Roo Code**, **Windsurf**, and other compatible agents to the canonical skills in [`../../SKILLS/`](../../SKILLS/).

## Official Conventions Supported

- **Standard Skill Directory:** `.agents/skills/<skill-name>/` (project) or `~/.agents/skills/<skill-name>/` (user).
- **Custom Target Directory:** Use `--target <dir>` (Bash) or `-Target <dir>` (PowerShell) for agent-specific directories (for example, `.cursor/skills`, `.roo/skills`, or `.github/skills`).
- **Project Context:** [`AGENTS.md`](../../AGENTS.md) at the repository root provides cross-agent instructions.

## Installation

### macOS / Linux / Git Bash (`install.sh`)

```bash
# Project scope (links SKILLS/* into .agents/skills/)
./AGENTS/generic/install.sh --scope project --mode symlink

# User scope (links SKILLS/* into ~/.agents/skills/)
./AGENTS/generic/install.sh --scope user --mode symlink

# Custom agent directory (e.g., Cursor or Roo Code)
./AGENTS/generic/install.sh --target /path/to/project/.cursor/skills --mode symlink

# Copy instead of symlink
./AGENTS/generic/install.sh --scope project --mode copy
```

### Windows PowerShell 5.1+ (`install.ps1`)

Uses NTFS directory junctions (`-Mode Junction`) by default so no administrator privileges are required.

```powershell
# Project scope (junctions SKILLS/* into .agents\skills\)
.\AGENTS\generic\install.ps1 -Scope Project -Mode Junction

# User scope (junctions SKILLS/* into ~\.agents\skills\)
.\AGENTS\generic\install.ps1 -Scope User -Mode Junction

# Custom agent directory
.\AGENTS\generic\install.ps1 -Target C:\path\to\project\.cursor\skills -Mode Junction
```
