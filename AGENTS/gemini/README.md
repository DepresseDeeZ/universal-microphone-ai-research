# Gemini CLI Integration

This adapter connects [Gemini CLI](https://github.com/google-gemini/gemini-cli) to the canonical skills in [`../../SKILLS/`](../../SKILLS/).

## Official Conventions Supported

- **Project Context:** [`GEMINI.md`](../../GEMINI.md) at the repository root is automatically read by Gemini CLI.
- **Skill Directories:** Gemini CLI recognizes both:
  - `.gemini/skills/<skill-name>/` (project) or `~/.gemini/skills/<skill-name>/` (user)
  - `.agents/skills/<skill-name>/` (project) or `~/.agents/skills/<skill-name>/` (user)

By default, the installer scripts target `.gemini/skills/` (project) or `~/.gemini/skills/` (user). Pass `--target` / `-Target` to install into `.agents/skills/` or any custom path.

## Installation

### macOS / Linux / Git Bash (`install.sh`)

```bash
# Project scope (links SKILLS/* into .gemini/skills/)
./AGENTS/gemini/install.sh --scope project --mode symlink

# User scope (links SKILLS/* into ~/.gemini/skills/)
./AGENTS/gemini/install.sh --scope user --mode symlink

# Copy instead of symlink
./AGENTS/gemini/install.sh --scope user --mode copy

# Alternative .agents/skills/ path
./AGENTS/gemini/install.sh --target ~/.agents/skills --mode symlink
```

### Windows PowerShell 5.1+ (`install.ps1`)

Uses NTFS directory junctions (`-Mode Junction`) by default so no administrator privileges are required.

```powershell
# Project scope (junctions SKILLS/* into .gemini\skills\)
.\AGENTS\gemini\install.ps1 -Scope Project -Mode Junction

# User scope (junctions SKILLS/* into ~\.gemini\skills\)
.\AGENTS\gemini\install.ps1 -Scope User -Mode Junction

# Copy instead of junction
.\AGENTS\gemini\install.ps1 -Scope User -Mode Copy
```
