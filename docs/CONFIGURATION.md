# Configuration & CLI Reference

`term3tabs` merges configuration in three layers (later layers win):

1. Built-in `DEFAULT_CONFIG` in `launch_3tabs.py`
2. JSON file from `--preset <name>` (`presets/<name>.json`) or `--config <path>` (defaults to `term3tabs.json`)
3. Explicit CLI flags (`--wsl-distro`, `--tab1-dir`, etc.)

## JSON Schema (`term3tabs.json` / `presets/*.json`)

| Key | Type | Description |
| --- | --- | --- |
| `profile_name` | `string` | Display name used when installing the 3-tab profile into WT `settings.json`. |
| `profile_guid` | `string` | GUID for the installed WT profile (used for idempotent updates). |
| `insert_index` | `int` | Target index in WT `profiles.list` when `--install-profile` runs. |
| `window` | `string` | Windows Terminal `-w` target (`"0"` for current/first window, `"new"` for new window). |
| `wsl_distro` | `string` | WSL2 distribution name (e.g. `"Ubuntu-26.04"`). |
| `wsl_profile_guid` | `string` | WT profile GUID used for Tab 1 and Tab 2. |
| `ps7_profile_guid` | `string` | WT profile GUID used for Tab 3 (PowerShell 7). |
| `tab1` | `object` | `{ "title": str, "dir": str (Linux path), "cmd": str }` |
| `tab2` | `object` | `{ "title": str, "dir": str (Linux path), "cmd": str }` |
| `tab3` | `object` | `{ "title": str, "dir": str (Windows path), "cmd": str, "sync_src": str, "sync_dest": str }` |

## Built-in Presets

- `presets/aomaker-org-2026.json` (`--preset aomaker-org-2026`):
  - **Tab 1**: `/home/fekerr/src/aomaker-org-2026` (WSL2 shell)
  - **Tab 2**: `/home/fekerr/src/aomaker-org-2026/bash-WSL2-Terminal` running `agy`
  - **Tab 3**: `C:\Gaomakers\aomaker-org-2026\PS7-Win11-Terminal` (synced from WSL2 `PS7-Win11-Terminal`) running `agy`

## CLI Flags (`launch_3tabs.py`)

```text
--config PATH          Path to custom JSON config file
--preset NAME          Load presets/<NAME>.json
--wsl-distro DISTRO    Override wsl_distro
--tab1-dir DIR         Override tab1.dir (Linux path)
--tab2-dir DIR         Override tab2.dir (Linux path)
--tab2-cmd CMD         Override tab2.cmd
--tab3-dir DIR         Override tab3.dir (Windows path)
--tab3-cmd CMD         Override tab3.cmd
--sync-src PATH        Override tab3.sync_src
--sync-dest PATH       Override tab3.sync_dest
--window WIN           Override wt.exe -w target (e.g. 0, new)
--install-profile      Install or update the WT profile in settings.json
--settings-path PATH   Override WT settings.json path
--insert-index N       Override insert_index in profiles.list
--sync-only            Run PS7 directory sync only (do not launch tabs)
--skip-sync            Skip robocopy sync before launching tabs
--skip-launch          Do not launch WT tabs (useful with --install-profile)
--wt-exe PATH          Explicit path to wt.exe
--pwsh-exe PATH        Explicit path to pwsh.exe
--dry-run              Print resolved actions/commands without executing
```

## Common Invocations

```bash
# Dry-run with the aomaker-org-2026 preset
python3 launch_3tabs.py --preset aomaker-org-2026 --dry-run

# Live launch (sync + 3 tabs)
python3 launch_3tabs.py --preset aomaker-org-2026

# Launch without syncing Tab 3 directory
python3 launch_3tabs.py --preset aomaker-org-2026 --skip-sync

# Install/update the WT profile without launching tabs
python3 launch_3tabs.py --preset aomaker-org-2026 --install-profile --skip-launch
```
