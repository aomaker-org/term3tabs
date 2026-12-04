# Architecture (`term3tabs`)

`term3tabs` is a cross-boundary (WSL2 <-> Windows) Windows Terminal workspace launcher that opens **3 tabs** in a single Windows Terminal window:

1. **Tab 1 — WSL2 Shell**: Interactive login shell in the target Linux directory.
2. **Tab 2 — WSL2 `agy`**: Interactive WSL2 shell in the target Linux directory running `agy` (and dropping back to `/bin/bash -li` on exit).
3. **Tab 3 — PowerShell 7 `agy`**: Windows-side PowerShell 7 session in the target Windows directory (optionally synced from WSL2 via `robocopy`) running `agy`.

## Execution Flow

```text
launch_3tabs.py
  ├── 1. load_config(--config / --preset) + apply_cli_overrides()
  ├── 2. [optional] install_wt_profile(--install-profile)
  │      └── Reads settings.json -> creates .bak.<timestamp> -> inserts/replaces profile GUID
  ├── 3. [unless --skip-sync] sync_ps7_terminal()
  │      └── Invokes pwsh.exe -> //wsl$/<distro>/.../make3rdPS7.ps1
  │          └── Runs robocopy <sync_src> <sync_dest> /MIR (with -DryRun / -SkipSync support)
  └── 4. [unless --skip-launch / --sync-only] launch_all_3_tabs()
         ├── Tab 1 & Tab 2: make2wsl.build_wsl_tab_subcommands()
         │      └── UNC paths (//wsl$/<distro>/...) + wsl.exe -d <distro> --cd <dir> -- /bin/bash -lic <cmd>
         ├── Tab 3: launch_3tabs.build_ps7_tab_subcommand()
         │      └── pwsh.exe -NoExit -Command <build_ps7_command()>
         └── Joins all 3 subcommands with ';' and invokes wt.exe -w <window>
```

## Components

### `make2wsl.py`
- Converts Linux paths (`/home/fekerr/...`) to Windows Terminal UNC paths (`//wsl$/<distro>/home/fekerr/...`) via `to_wsl_unc()`.
- Locates `wt.exe` via `resolve_wt_exe()` (explicit path, `PATH`, or `WindowsApps` fallback).
- Builds `new-tab` subcommands for Tab 1 and Tab 2 and joins subcommands with `;` for `wt.exe`.

### `launch_3tabs.py`
- Orchestrates configuration loading (`DEFAULT_CONFIG` <- JSON config/preset <- CLI overrides).
- Builds Tab 3's `new-tab` subcommand and wraps `agy` commands via `build_ps7_command()`:
  - Checks `Test-Path 'C:\Gaomakers\PS7\agy.ps1'` first.
  - Falls back to `agy_ps7.ps1` via WSL UNC (`//wsl$/<distro>/.../agy_ps7.ps1 -Distro '<distro>'`) when `C:\Gaomakers\PS7\agy.ps1` is missing (`fekerr/fekerr-dev#154`).
- Installs/updates the 3-tab profile in Windows Terminal `settings.json` idempotently by matching `profile_guid` case-insensitively and creating a timestamped backup.

### `make3rdPS7.ps1`
- Windows PowerShell 7 helper invoked from WSL2 via `pwsh.exe -NoProfile -ExecutionPolicy Bypass -File ...`.
- Mirrors `SourceDir` to `TargetDir` using `robocopy` (when neither `-SkipSync` nor empty paths apply), then optionally launches Tab 3 directly.

### `agy_ps7.ps1`
- Fallback PowerShell 7 shim for `agy` when `C:\Gaomakers\PS7\agy.ps1` is absent.
- Forwards execution into WSL2 `wsl.exe -d <Distro> -- /bin/bash -lic "agy ..."`.

## Known Constraints & Edge Cases
- **WT `settings.json` symlinks**: On some hosts `LocalState/settings.json` is a symlink (see `fekerr/fekerr-dev#204`). `install_wt_profile()` currently writes directly to `settings_path` and places `.bak.<timestamp>` next to it.
- **PS7 working directory translation**: When `agy_ps7.ps1` runs from a Windows path such as `C:\Gaomakers\...`, WSL2 `agy` does not yet translate the Windows CWD via `wslpath` (tracked in `aomaker-org/term3tabs#2`).
