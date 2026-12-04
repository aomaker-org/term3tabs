"""Generic 3-tab Windows Terminal workspace launcher (2x WSL2 + 1x PS7).

Loads configuration from a JSON config file or preset, applies CLI overrides,
optionally installs a Windows Terminal profile, syncs a Windows-side directory
for PowerShell 7, and launches 3 tabs (two WSL2 tabs and one PS7 tab).
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from make2wsl import (
    WSL_DISTRO,
    WSL_PROFILE_GUID,
    build_wsl_tab_subcommands,
    join_wt_command,
    resolve_wt_exe,
    to_wsl_unc,
)

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "term3tabs.json"
PRESETS_DIR = REPO_ROOT / "presets"
AGY_PS7_SCRIPT = REPO_ROOT / "agy_ps7.ps1"
MAKE3RD_PS7_SCRIPT = REPO_ROOT / "make3rdPS7.ps1"

PS7_PROFILE_GUID = "{c0f3a46d-3b7c-4a2a-bc9e-0158dfb6920f}"
THREE_TABS_PROFILE_GUID = "{3a7b9c10-2026-4d8e-9a4b-37ab00000001}"
DEFAULT_WT_SETTINGS_PATH = Path(
    "/mnt/c/Users/feker/AppData/Local/Packages/"
    "Microsoft.WindowsTerminal_8wekyb3d8bbwe/LocalState/settings.json"
)
DEFAULT_PWSH_FALLBACK = "/mnt/c/Program Files/PowerShell/7/pwsh.exe"

DEFAULT_CONFIG: dict[str, Any] = {
    "profile_name": "term3tabs (2x WSL2 + PS7)",
    "profile_guid": THREE_TABS_PROFILE_GUID,
    "insert_index": 3,
    "window": "0",
    "wsl_distro": WSL_DISTRO,
    "wsl_profile_guid": WSL_PROFILE_GUID,
    "ps7_profile_guid": PS7_PROFILE_GUID,
    "tab1": {
        "title": "WSL2 Shell",
        "dir": "~",
        "cmd": "",
    },
    "tab2": {
        "title": "WSL2 agy",
        "dir": "~",
        "cmd": "agy",
    },
    "tab3": {
        "title": "PS7 agy",
        "dir": "C:\\Users\\feker",
        "cmd": "agy",
        "sync_src": "",
        "sync_dest": "",
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy of base merged with override."""
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def resolve_config_path(
    config_path: str | Path | None = None,
    preset: str | None = None,
) -> Path:
    """Resolve the configuration file path from --preset or --config."""
    if preset:
        candidate = PRESETS_DIR / f"{preset}.json"
        if not candidate.exists():
            raise FileNotFoundError(f"Preset not found: {candidate}")
        return candidate
    if config_path:
        candidate = Path(config_path)
        if not candidate.exists():
            raise FileNotFoundError(f"Config file not found: {candidate}")
        return candidate
    return DEFAULT_CONFIG_PATH


def load_config(
    config_path: str | Path | None = None,
    preset: str | None = None,
) -> dict[str, Any]:
    """Load configuration merged over DEFAULT_CONFIG."""
    path = resolve_config_path(config_path=config_path, preset=preset)
    if not path.exists():
        return copy.deepcopy(DEFAULT_CONFIG)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError(f"Config must be a JSON object: {path}")
    return _deep_merge(DEFAULT_CONFIG, loaded)


def apply_cli_overrides(
    config: dict[str, Any],
    args: argparse.Namespace,
) -> dict[str, Any]:
    """Apply non-None CLI overrides onto a copy of config."""
    cfg = copy.deepcopy(config)
    if args.wsl_distro is not None:
        cfg["wsl_distro"] = args.wsl_distro
    if args.window is not None:
        cfg["window"] = args.window
    if args.insert_index is not None:
        cfg["insert_index"] = args.insert_index
    if args.tab1_dir is not None:
        cfg["tab1"]["dir"] = args.tab1_dir
    if args.tab2_dir is not None:
        cfg["tab2"]["dir"] = args.tab2_dir
    if args.tab2_cmd is not None:
        cfg["tab2"]["cmd"] = args.tab2_cmd
    if args.tab3_dir is not None:
        cfg["tab3"]["dir"] = args.tab3_dir
    if args.tab3_cmd is not None:
        cfg["tab3"]["cmd"] = args.tab3_cmd
    if args.sync_src is not None:
        cfg["tab3"]["sync_src"] = args.sync_src
    if args.sync_dest is not None:
        cfg["tab3"]["sync_dest"] = args.sync_dest
    return cfg


def resolve_pwsh_exe(explicit_pwsh: str | None = None) -> str:
    """Locate pwsh.exe from explicit path, PATH, or default Windows location."""
    if explicit_pwsh:
        return explicit_pwsh
    found = shutil.which("pwsh.exe") or shutil.which("pwsh")
    if found:
        return found
    if Path(DEFAULT_PWSH_FALLBACK).exists():
        return DEFAULT_PWSH_FALLBACK
    return "pwsh.exe"


def _quote_wt_token(token: str) -> str:
    """Quote a Windows Terminal commandline token when it has spaces or quotes."""
    if not token:
        return '""'
    if any(ch in token for ch in (' ', '\t', '"', ';')):
        escaped = token.replace('"', '\\"')
        return f'"{escaped}"'
    return token


def build_ps7_command(
    command: str,
    distro: str = WSL_DISTRO,
    agy_ps7_script: Path = AGY_PS7_SCRIPT,
) -> str:
    """Build the command executed inside the PS7 tab.

    When command is 'agy' (or starts with 'agy '), wrap it so PS7 checks
    C:\\Gaomakers\\PS7\\agy.ps1 first and falls back to agy_ps7.ps1 via UNC.
    """
    stripped = command.strip()
    if not stripped:
        return ""
    if stripped == "agy" or stripped.startswith("agy "):
        extra_args = stripped[3:].strip()
        fallback_unc = to_wsl_unc(str(agy_ps7_script), distro=distro)
        arg_suffix = f" {extra_args}" if extra_args else ""
        return (
            "& { "
            "if (Test-Path 'C:\\Gaomakers\\PS7\\agy.ps1') { "
            f"& 'C:\\Gaomakers\\PS7\\agy.ps1'{arg_suffix} "
            "} else { "
            f"& '{fallback_unc}' -Distro '{distro}'{arg_suffix} "
            "} "
            "}"
        )
    return stripped


def build_ps7_tab_subcommand(
    config: dict[str, Any],
) -> list[str]:
    """Build the WT `new-tab` subcommand for the 3rd (PS7) tab."""
    tab3 = config["tab3"]
    distro = config.get("wsl_distro", WSL_DISTRO)
    ps7_guid = config.get("ps7_profile_guid", PS7_PROFILE_GUID)
    title = tab3.get("title", "PS7")
    start_dir = tab3.get("dir") or tab3.get("sync_dest") or "C:\\Users\\feker"
    raw_cmd = tab3.get("cmd", "")
    ps7_cmd = build_ps7_command(raw_cmd, distro=distro)

    subcommand = [
        "new-tab",
        "--profile",
        ps7_guid,
        "--title",
        title,
        "-d",
        start_dir,
    ]
    if ps7_cmd:
        subcommand.extend(["pwsh.exe", "-NoExit", "-Command", ps7_cmd])
    return subcommand


def build_profile_commandline(
    config: dict[str, Any],
    wt_exe: str = "wt.exe",
) -> str:
    """Build the full Windows Terminal `commandline` string for all 3 tabs."""
    distro = config.get("wsl_distro", WSL_DISTRO)
    wsl_guid = config.get("wsl_profile_guid", WSL_PROFILE_GUID)
    tab1 = config["tab1"]
    tab2 = config["tab2"]

    subcommands = build_wsl_tab_subcommands(
        distro=distro,
        profile_guid=wsl_guid,
        tab1_dir=tab1["dir"],
        tab2_dir=tab2["dir"],
        tab1_title=tab1["title"],
        tab2_title=tab2["title"],
        tab1_cmd=tab1.get("cmd", ""),
        tab2_cmd=tab2.get("cmd", ""),
    )
    subcommands.append(build_ps7_tab_subcommand(config))
    tokens = join_wt_command(wt_exe, subcommands, window=config.get("window", "0"))
    return " ".join(_quote_wt_token(token) for token in tokens)


def build_wt_profile(config: dict[str, Any]) -> dict[str, Any]:
    """Build a Windows Terminal profile entry dict for settings.json."""
    return {
        "guid": config.get("profile_guid", THREE_TABS_PROFILE_GUID),
        "name": config.get("profile_name", "term3tabs (2x WSL2 + PS7)"),
        "commandline": build_profile_commandline(config, wt_exe="wt.exe"),
        "hidden": False,
    }


def install_wt_profile(
    config: dict[str, Any],
    settings_path: Path = DEFAULT_WT_SETTINGS_PATH,
    insert_index: int | None = None,
    dry_run: bool = False,
) -> tuple[dict[str, Any], Path | None]:
    """Install or update the 3-tab profile in Windows Terminal settings.json.

    Creates a timestamped backup next to settings.json when writing.
    """
    if not settings_path.exists():
        raise FileNotFoundError(f"WT settings.json not found: {settings_path}")

    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    profiles_obj = settings.setdefault("profiles", {})
    profile_list = profiles_obj.setdefault("list", [])
    if not isinstance(profile_list, list):
        raise ValueError("WT settings.json profiles.list is not a list")

    new_profile = build_wt_profile(config)
    target_guid = new_profile["guid"].lower()
    filtered = [
        p for p in profile_list
        if not (isinstance(p, dict) and str(p.get("guid", "")).lower() == target_guid)
    ]

    idx = config.get("insert_index", 3) if insert_index is None else insert_index
    idx = max(0, min(idx, len(filtered)))
    filtered.insert(idx, new_profile)
    profiles_obj["list"] = filtered

    backup_path: Path | None = None
    if not dry_run:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = settings_path.with_name(f"{settings_path.name}.bak.{timestamp}")
        shutil.copy2(settings_path, backup_path)
        settings_path.write_text(json.dumps(settings, indent=4) + "\n", encoding="utf-8")

    return new_profile, backup_path


def sync_ps7_terminal(
    config: dict[str, Any],
    pwsh_exe: str | None = None,
    skip_sync: bool = False,
    skip_launch: bool = True,
    dry_run: bool = False,
) -> tuple[int, list[str]]:
    """Run make3rdPS7.ps1 to sync the PS7 target directory (and optionally launch tab 3)."""
    tab3 = config["tab3"]
    distro = config.get("wsl_distro", WSL_DISTRO)
    sync_src = tab3.get("sync_src", "")
    sync_dest = tab3.get("sync_dest", "")

    if not sync_src or not sync_dest:
        skip_sync = True

    script_unc = to_wsl_unc(str(MAKE3RD_PS7_SCRIPT), distro=distro)
    resolved_pwsh = resolve_pwsh_exe(pwsh_exe)
    cmd = [
        resolved_pwsh,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        script_unc,
        "-ProfileGuid",
        config.get("ps7_profile_guid", PS7_PROFILE_GUID),
        "-Title",
        tab3.get("title", "PS7"),
        "-Distro",
        distro,
        "-Window",
        config.get("window", "0"),
    ]
    if sync_src:
        src_win = sync_src if ":" in sync_src or sync_src.startswith("\\\\") else to_wsl_unc(sync_src, distro=distro)
        cmd.extend(["-SourceDir", src_win])
    if sync_dest:
        cmd.extend(["-TargetDir", sync_dest])
    if tab3.get("cmd"):
        cmd.extend(["-Command", tab3["cmd"]])
    if skip_sync:
        cmd.append("-SkipSync")
    if skip_launch:
        cmd.append("-SkipLaunch")
    if dry_run:
        cmd.append("-DryRun")
        return 0, cmd

    proc = subprocess.run(cmd, check=False)
    return proc.returncode, cmd


def launch_all_3_tabs(
    config: dict[str, Any],
    wt_exe: str | None = None,
    pwsh_exe: str | None = None,
    skip_sync: bool = False,
    dry_run: bool = False,
) -> tuple[int, dict[str, list[str]]]:
    """Sync PS7 directory (if configured) and launch all 3 WT tabs."""
    commands: dict[str, list[str]] = {}
    sync_rc, sync_cmd = sync_ps7_terminal(
        config=config,
        pwsh_exe=pwsh_exe,
        skip_sync=skip_sync,
        skip_launch=True,
        dry_run=dry_run,
    )
    commands["sync"] = sync_cmd
    if sync_rc != 0:
        return sync_rc, commands

    resolved_wt = resolve_wt_exe(wt_exe)
    distro = config.get("wsl_distro", WSL_DISTRO)
    wsl_guid = config.get("wsl_profile_guid", WSL_PROFILE_GUID)
    tab1 = config["tab1"]
    tab2 = config["tab2"]

    subcommands = build_wsl_tab_subcommands(
        distro=distro,
        profile_guid=wsl_guid,
        tab1_dir=tab1["dir"],
        tab2_dir=tab2["dir"],
        tab1_title=tab1["title"],
        tab2_title=tab2["title"],
        tab1_cmd=tab1.get("cmd", ""),
        tab2_cmd=tab2.get("cmd", ""),
    )
    subcommands.append(build_ps7_tab_subcommand(config))
    wt_cmd = join_wt_command(resolved_wt, subcommands, window=config.get("window", "0"))
    commands["wt"] = wt_cmd

    if dry_run:
        return 0, commands

    proc = subprocess.run(wt_cmd, check=False)
    return proc.returncode, commands


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Launch 3 Windows Terminal tabs (2x WSL2 + 1x PS7) from config or preset."
    )
    parser.add_argument("--config", default=None, help="Path to JSON config file.")
    parser.add_argument("--preset", default=None, help="Preset name under presets/ (e.g. aomaker-org-2026).")
    parser.add_argument("--wsl-distro", default=None, help="Override WSL2 distro name.")
    parser.add_argument("--tab1-dir", default=None, help="Override tab 1 WSL2 Linux directory.")
    parser.add_argument("--tab2-dir", default=None, help="Override tab 2 WSL2 Linux directory.")
    parser.add_argument("--tab2-cmd", default=None, help="Override tab 2 WSL2 startup command.")
    parser.add_argument("--tab3-dir", default=None, help="Override tab 3 PS7 Windows directory.")
    parser.add_argument("--tab3-cmd", default=None, help="Override tab 3 PS7 startup command.")
    parser.add_argument("--sync-src", default=None, help="Override PS7 sync source directory.")
    parser.add_argument("--sync-dest", default=None, help="Override PS7 sync destination directory.")
    parser.add_argument("--window", default=None, help="Target Windows Terminal window (default from config).")
    parser.add_argument("--install-profile", action="store_true", help="Install/update WT profile in settings.json.")
    parser.add_argument("--settings-path", default=str(DEFAULT_WT_SETTINGS_PATH), help="Path to WT settings.json.")
    parser.add_argument("--insert-index", type=int, default=None, help="Index in WT profiles.list.")
    parser.add_argument("--sync-only", action="store_true", help="Only run PS7 sync without launching WT tabs.")
    parser.add_argument("--skip-sync", action="store_true", help="Skip PS7 directory sync.")
    parser.add_argument("--skip-launch", action="store_true", help="Do not launch WT tabs.")
    parser.add_argument("--wt-exe", default=None, help="Explicit path to wt.exe.")
    parser.add_argument("--pwsh-exe", default=None, help="Explicit path to pwsh.exe.")
    parser.add_argument("--dry-run", action="store_true", help="Print resolved actions/commands without executing.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config(config_path=args.config, preset=args.preset)
    config = apply_cli_overrides(config, args)

    if args.install_profile:
        profile, backup_path = install_wt_profile(
            config=config,
            settings_path=Path(args.settings_path),
            insert_index=args.insert_index,
            dry_run=args.dry_run,
        )
        print(f"WT profile prepared: {profile['name']} ({profile['guid']})")
        if backup_path is not None:
            print(f"Settings backup: {backup_path}")
        if args.skip_launch:
            return 0

    if args.sync_only or args.skip_launch:
        rc, sync_cmd = sync_ps7_terminal(
            config=config,
            pwsh_exe=args.pwsh_exe,
            skip_sync=args.skip_sync,
            skip_launch=True,
            dry_run=args.dry_run,
        )
        print("Sync command:", " ".join(sync_cmd))
        return rc

    rc, commands = launch_all_3_tabs(
        config=config,
        wt_exe=args.wt_exe,
        pwsh_exe=args.pwsh_exe,
        skip_sync=args.skip_sync,
        dry_run=args.dry_run,
    )
    print("Sync command:", " ".join(commands["sync"]))
    print("WT command:", " ".join(commands["wt"]))
    return rc


if __name__ == "__main__":
    sys.exit(main())
