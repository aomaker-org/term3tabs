# TODO — term3tabs

Tracking near-term live verification, repository backlog, and cross-repo dependencies for `aomaker-org/term3tabs`.

---

## Immediate / Live Verification (Windows + WSL2)

- [ ] **Run dry-run sanity check** from WSL2:
  ```bash
  python3 launch_3tabs.py --dry-run
  ```
- [ ] **Install or inspect Windows Terminal profile** (`aomaker-org/term3tabs#6`, `fekerr/fekerr-dev#203`):
  ```bash
  python3 launch_3tabs.py --install-profile --dry-run
  python3 launch_3tabs.py --install-profile
  ```
  - Confirm `settings.json` symlink in Windows Terminal `LocalState/` is preserved after `--install-profile` and a timestamped backup is created.
- [ ] **Live-launch 3 tabs (2x WSL2 + 1x PS7)** (`aomaker-org/term3tabs#4`, `#5`, `#7`):
  ```bash
  python3 launch_3tabs.py
  ```
  - Verify Tab 1 (WSL2) starts in the configured `cwd` and runs `agy` (or `wsl.tab1_command`).
  - Verify Tab 2 (WSL2) starts in the configured `cwd` at a clean prompt (or `wsl.tab2_command`).
  - Verify Tab 3 (PS7) syncs `ps7.sync_files`, opens in `ps7.cwd`, and launches `agy`.
  - Verify `agy_ps7.ps1` fallback works when `C:\Gaomakers\PS7\agy.ps1` is missing (`fekerr/fekerr-dev#154`).
- [ ] **Verify `make2wsl.py` standalone entry point** (`aomaker-org/term3tabs#4`):
  ```bash
  python3 make2wsl.py --dry-run
  python3 make2wsl.py
  ```

---

## Repository Backlog (`aomaker-org/term3tabs`)

- [ ] **CI workflow** — [`aomaker-org/term3tabs#1`](https://github.com/aomaker-org/term3tabs/issues/1)
  - Add GitHub Actions workflow to run `python3 -m unittest test_term3tabs.py -v` and `python3 launch_3tabs.py --dry-run` on `push` and `pull_request`.
- [ ] **PS7 path translation in `agy_ps7.ps1`** — [`aomaker-org/term3tabs#2`](https://github.com/aomaker-org/term3tabs/issues/2)
  - Translate Windows working directory / path arguments to WSL2 paths via `wslpath` before forwarding to `wsl.exe` `agy`.
- [ ] **Profile uninstall & `settings.json` validation** — [`aomaker-org/term3tabs#3`](https://github.com/aomaker-org/term3tabs/issues/3)
  - Add `--uninstall-profile` to `launch_3tabs.py` and validate Windows Terminal `settings.json` structure before writing.
- [ ] **Test Plan Issues** — [`aomaker-org/term3tabs#7`](https://github.com/aomaker-org/term3tabs/issues/7) (Master Test Plan)
  - [`#4`](https://github.com/aomaker-org/term3tabs/issues/4): Verify 2x WSL2 tab launch and `agy` startup (`make2wsl.py`).
  - [`#5`](https://github.com/aomaker-org/term3tabs/issues/5): Verify PS7 sync, 3rd tab launch, and `agy_ps7.ps1` fallback.
  - [`#6`](https://github.com/aomaker-org/term3tabs/issues/6): Verify Windows Terminal `settings.json` profile install and backup.

---

## Cross-Repo Dependencies (`fekerr/fekerr-dev`)

- [ ] **Live-verify `term3tabs` on workstation** — [`fekerr/fekerr-dev#203`](https://github.com/fekerr/fekerr-dev/issues/203)
- [ ] **Scrub Windows Terminal `settings.json` backups and preserve symlink** — [`fekerr/fekerr-dev#204`](https://github.com/fekerr/fekerr-dev/issues/204)
  - Clean up the 5 stale `.bak` / `.backup` files in `LocalState/` and ensure future edits preserve the symlink to `clouds-labs-nogit/windows/terminal/settings.json`.
- [ ] **Audit Windows Terminal options & profiles** — [`fekerr/fekerr-dev#153`](https://github.com/fekerr/fekerr-dev/issues/153)
- [ ] **Resolve missing `C:\Gaomakers\PS7\agy.ps1` & profile scripts** — [`fekerr/fekerr-dev#154`](https://github.com/fekerr/fekerr-dev/issues/154)

---

## Docs Index

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Architecture, execution flow, file inventory, and symlink/sync design.
- [docs/CONFIGURATION.md](docs/CONFIGURATION.md) — Full `term3tabs.json` schema, CLI flags, and preset guide.
- [docs/TEST_PLAN.md](docs/TEST_PLAN.md) — Automated unit tests and manual Windows+WSL2 verification checklist.
