# Antigravity Integration

This adapter connects Antigravity to the canonical skills in [`../../SKILLS/`](../../SKILLS/).

## Official Conventions Supported

1. **Auto-Discovery at Repo Root (Zero-Install)**
   - Antigravity automatically discovers [`.agents/skills.json`](../../.agents/skills.json) at the repository root (`{"entries":[{"path":"SKILLS"}]}`).
   - [`AGENTS/antigravity/skills.json`](./skills.json) provides an inheritance template (`{"inherits":[{"path":"../../.agents/skills.json"}]}`) for downstream configurations.

2. **Global User Registration (`~/.gemini/config/skills.json`)**
   - To expose these skills across all workspaces without clobbering your existing user configuration, add an entry pointing to this repository's `SKILLS` directory in `~/.gemini/config/skills.json`:

     ```json
     {
       "entries": [
         {
           "path": "/absolute/path/to/universal-microphone-ai-research/SKILLS"
         }
       ]
     }
     ```

3. **Direct Skill Linking / Copying (`~/.gemini/config/skills/`)**
   - Project scope: `.agents/skills/<skill-name>/`
   - User scope: `~/.gemini/config/skills/<skill-name>/`

## Installation

### macOS / Linux / Git Bash (`install.sh`)

```bash
# User scope (links SKILLS/* into ~/.gemini/config/skills/ and prints skills.json snippet)
./AGENTS/antigravity/install.sh --scope user --mode symlink

# Project scope (links SKILLS/* into .agents/skills/)
./AGENTS/antigravity/install.sh --scope project --mode symlink
```

### Windows PowerShell 5.1+ (`install.ps1`)

Uses NTFS directory junctions (`-Mode Junction`) by default so no administrator privileges are required.

```powershell
# User scope (junctions SKILLS/* into ~\.gemini\config\skills\ and prints skills.json snippet)
.\AGENTS\antigravity\install.ps1 -Scope User -Mode Junction

# Project scope (junctions SKILLS/* into .agents\skills\)
.\AGENTS\antigravity\install.ps1 -Scope Project -Mode Junction
```
