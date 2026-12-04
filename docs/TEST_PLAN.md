# Test Plan (`term3tabs`)

Mirrors GitHub tracking issues in `aomaker-org/term3tabs`:
- Master Test Plan: `#7`
- 2x WSL2 launch & `agy`: `#4`
- PS7 sync & `agy_ps7.ps1` fallback: `#5`
- WT `settings.json` profile install & backup: `#6`

## 1. Automated Unit & Dry-Run Suite (WSL2 / Linux)

Run from `/home/fekerr/src/term3tabs`:

```bash
python3 -m unittest test_term3tabs.py -v
python3 launch_3tabs.py --dry-run
python3 launch_3tabs.py --preset aomaker-org-2026 --dry-run
python3 make2wsl.py --dry-run
```

Expected:
- `test_term3tabs.py` passes all 11 tests with exit code `0`.
- `--dry-run` commands print `Sync command:` and `WT command:` with 3 `new-tab` segments separated by `;`, and make zero filesystem or Windows Terminal mutations.

## 2. Live 2x WSL2 Tab Launch (`#4`)

```bash
python3 make2wsl.py
```

Verify:
- Two WSL2 tabs open in the target Windows Terminal window (`-w 0`).
- Tab 1 starts in `tab1.dir` with an interactive shell.
- Tab 2 starts in `tab2.dir` and executes `agy`.
- Exiting `agy` in Tab 2 leaves an interactive `/bin/bash -li` shell open.

## 3. Live PS7 Sync & `agy_ps7.ps1` Fallback (`#5`)

```bash
python3 launch_3tabs.py --preset aomaker-org-2026 --sync-only
python3 launch_3tabs.py --preset aomaker-org-2026
```

Verify:
- `--sync-only` invokes `pwsh.exe` -> `make3rdPS7.ps1` -> `robocopy` and mirrors `PS7-Win11-Terminal` to `C:\Gaomakers\aomaker-org-2026\PS7-Win11-Terminal`.
- `--skip-sync` bypasses `robocopy` and opens all 3 tabs directly.
- When `C:\Gaomakers\PS7\agy.ps1` is absent (`fekerr/fekerr-dev#154`), Tab 3 falls back to `//wsl$/Ubuntu-26.04/.../agy_ps7.ps1` and launches `agy` via `wsl.exe`.

## 4. WT `settings.json` Profile Install & Backup (`#6`)

```bash
python3 launch_3tabs.py --preset aomaker-org-2026 --install-profile --skip-launch --dry-run
python3 launch_3tabs.py --preset aomaker-org-2026 --install-profile --skip-launch
```

Verify:
- `--dry-run` does not touch `settings.json` or create `.bak.*` files.
- Live install creates `settings.json.bak.<timestamp>`, inserts the profile at `insert_index`, and replaces any prior entry sharing `profile_guid` without duplicating it.
- Selecting the installed profile from the Windows Terminal dropdown opens all 3 tabs.
