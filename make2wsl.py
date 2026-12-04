#!/usr/bin/env python3
"""Build and launch the two WSL2 tabs in Windows Terminal."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

WSL_DISTRO = "Ubuntu-26.04"
WSL_PROFILE_GUID = "{541734e8-10d9-52a6-b820-75ccf4bb2026}"
DEFAULT_TAB1_DIR = "/home/fekerr/src"
DEFAULT_TAB2_DIR = "/home/fekerr/src"
DEFAULT_TAB2_CMD = "agy && exec /bin/bash -li"
DEFAULT_WT_FALLBACK = (
    "/mnt/c/Users/feker/AppData/Local/Microsoft/WindowsApps/wt.exe"
)


def to_wsl_unc(linux_path: str, distro: str = WSL_DISTRO) -> str:
    """Convert a Linux path to a Windows Terminal //wsl$/<distro>/... path."""
    cleaned = linux_path.lstrip("/")
    return f"//wsl$/{distro}/{cleaned}"


def resolve_wt_exe(explicit_wt: str | None = None) -> str:
    """Locate wt.exe on PATH or at the standard WindowsApps location."""
    if explicit_wt:
        return explicit_wt
    found = shutil.which("wt.exe")
    if found:
        return found
    if Path(DEFAULT_WT_FALLBACK).exists():
        return DEFAULT_WT_FALLBACK
    return "wt.exe"


def build_wsl_tab_subcommand(
    title: str,
    linux_dir: str,
    distro: str = WSL_DISTRO,
    profile_guid: str = WSL_PROFILE_GUID,
    cmd: str = "",
) -> list[str]:
    """Build a single Windows Terminal `new-tab` subcommand for a WSL2 tab."""
    sub = [
        "new-tab",
        "-p",
        profile_guid,
        "--title",
        title,
        "-d",
        to_wsl_unc(linux_dir, distro),
    ]
    if cmd:
        sub.extend(
            [
                "wsl.exe",
                "-d",
                distro,
                "--cd",
                linux_dir,
                "--",
                "/bin/bash",
                "-lic",
                cmd,
            ]
        )
    return sub


def build_wsl_tab_subcommands(
    distro: str = WSL_DISTRO,
    profile_guid: str = WSL_PROFILE_GUID,
    tab1_dir: str = DEFAULT_TAB1_DIR,
    tab2_dir: str = DEFAULT_TAB2_DIR,
    tab1_title: str = "wsl2-main",
    tab2_title: str = "wsl2-agy",
    tab1_cmd: str = "",
    tab2_cmd: str = DEFAULT_TAB2_CMD,
) -> list[list[str]]:
    """Return the two Windows Terminal `new-tab` subcommands for the WSL2 tabs."""
    return [
        build_wsl_tab_subcommand(
            title=tab1_title,
            linux_dir=tab1_dir,
            distro=distro,
            profile_guid=profile_guid,
            cmd=tab1_cmd,
        ),
        build_wsl_tab_subcommand(
            title=tab2_title,
            linux_dir=tab2_dir,
            distro=distro,
            profile_guid=profile_guid,
            cmd=tab2_cmd,
        ),
    ]


def join_wt_command(
    wt_exe: str,
    subcommands: list[list[str]],
    window: str = "0",
) -> list[str]:
    """Assemble a full `wt.exe` argv list separated by `;` subcommand tokens."""
    cmd: list[str] = [wt_exe, "-w", window]
    for idx, sub in enumerate(subcommands):
        if idx > 0:
            cmd.append(";")
        cmd.extend(sub)
    return cmd


def launch_two_wsl_tabs(
    window: str = "0",
    wt_exe: str | None = None,
    distro: str = WSL_DISTRO,
    profile_guid: str = WSL_PROFILE_GUID,
    tab1_dir: str = DEFAULT_TAB1_DIR,
    tab2_dir: str = DEFAULT_TAB2_DIR,
    tab1_title: str = "wsl2-main",
    tab2_title: str = "wsl2-agy",
    tab1_cmd: str = "",
    tab2_cmd: str = DEFAULT_TAB2_CMD,
    dry_run: bool = False,
) -> tuple[int, list[str]]:
    """Build and optionally execute the `wt.exe` command for the 2 WSL2 tabs."""
    resolved_wt = resolve_wt_exe(wt_exe)
    subcommands = build_wsl_tab_subcommands(
        distro=distro,
        profile_guid=profile_guid,
        tab1_dir=tab1_dir,
        tab2_dir=tab2_dir,
        tab1_title=tab1_title,
        tab2_title=tab2_title,
        tab1_cmd=tab1_cmd,
        tab2_cmd=tab2_cmd,
    )
    argv = join_wt_command(resolved_wt, subcommands, window=window)
    if dry_run:
        print(" ".join(argv))
        return 0, argv

    if os.name != "nt" and not Path(resolved_wt).exists() and not shutil.which(resolved_wt):
        raise FileNotFoundError(f"wt.exe not found: {resolved_wt}")

    proc = subprocess.run(
        argv,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.stdout:
        print(proc.stdout, end="")
    if proc.stderr:
        print(proc.stderr, file=sys.stderr, end="")
    return proc.returncode, argv


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Launch 2 WSL2 tabs in Windows Terminal."
    )
    parser.add_argument("--window", default="0", help="Target WT window (default: 0).")
    parser.add_argument("--distro", default=WSL_DISTRO, help="WSL2 distro name.")
    parser.add_argument("--profile-guid", default=WSL_PROFILE_GUID, help="WT profile GUID.")
    parser.add_argument("--tab1-dir", default=DEFAULT_TAB1_DIR, help="Tab 1 Linux directory.")
    parser.add_argument("--tab2-dir", default=DEFAULT_TAB2_DIR, help="Tab 2 Linux directory.")
    parser.add_argument("--tab1-title", default="wsl2-main", help="Tab 1 title.")
    parser.add_argument("--tab2-title", default="wsl2-agy", help="Tab 2 title.")
    parser.add_argument("--tab1-cmd", default="", help="Optional command for Tab 1.")
    parser.add_argument("--tab2-cmd", default=DEFAULT_TAB2_CMD, help="Command for Tab 2.")
    parser.add_argument("--wt-exe", default=None, help="Explicit path to wt.exe.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the wt.exe command without launching it.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    rc, _ = launch_two_wsl_tabs(
        window=args.window,
        wt_exe=args.wt_exe,
        distro=args.distro,
        profile_guid=args.profile_guid,
        tab1_dir=args.tab1_dir,
        tab2_dir=args.tab2_dir,
        tab1_title=args.tab1_title,
        tab2_title=args.tab2_title,
        tab1_cmd=args.tab1_cmd,
        tab2_cmd=args.tab2_cmd,
        dry_run=args.dry_run,
    )
    return rc


if __name__ == "__main__":
    sys.exit(main())
