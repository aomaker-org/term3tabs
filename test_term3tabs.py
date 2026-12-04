"""Unit tests for term3tabs (make2wsl and launch_3tabs)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import launch_3tabs
import make2wsl


class TestMake2Wsl(unittest.TestCase):
    def test_to_wsl_unc(self) -> None:
        self.assertEqual(
            make2wsl.to_wsl_unc("/home/fekerr/src/term3tabs", distro="Ubuntu-26.04"),
            "//wsl$/Ubuntu-26.04/home/fekerr/src/term3tabs",
        )

    def test_build_wsl_tab_subcommand_with_cmd(self) -> None:
        sub = make2wsl.build_wsl_tab_subcommand(
            title="WSL2 agy",
            linux_dir="/home/fekerr/src/aomaker-org-2026",
            distro="Ubuntu-26.04",
            profile_guid="{541734e8-10d9-52a6-b820-75ccf4bb2026}",
            cmd="agy",
        )
        self.assertEqual(sub[:6], [
            "new-tab",
            "-p",
            "{541734e8-10d9-52a6-b820-75ccf4bb2026}",
            "--title",
            "WSL2 agy",
            "-d",
        ])
        self.assertIn("wsl.exe", sub)
        self.assertEqual(sub[-1], "agy")

    def test_join_wt_command_inserts_semicolons(self) -> None:
        subs = make2wsl.build_wsl_tab_subcommands(
            tab1_dir="/home/fekerr/src/a",
            tab2_dir="/home/fekerr/src/b",
            tab2_cmd="agy",
        )
        cmd = make2wsl.join_wt_command("wt.exe", subs, window="0")
        self.assertEqual(cmd[:3], ["wt.exe", "-w", "0"])
        self.assertEqual(cmd.count(";"), 1)

    def test_launch_two_wsl_tabs_dry_run(self) -> None:
        rc, cmd = make2wsl.launch_two_wsl_tabs(wt_exe="wt.exe", dry_run=True)
        self.assertEqual(rc, 0)
        self.assertEqual(cmd[0], "wt.exe")
        self.assertIn("new-tab", cmd)


class TestConfigAndOverrides(unittest.TestCase):
    def test_load_default_and_preset(self) -> None:
        default_cfg = launch_3tabs.load_config()
        self.assertEqual(default_cfg["tab2"]["cmd"], "agy && exec /bin/bash -li")
        self.assertEqual(default_cfg["tab3"]["cmd"], "agy")

        preset_cfg = launch_3tabs.load_config(preset="aomaker-org-2026")
        self.assertEqual(preset_cfg["tab1"]["dir"], "/home/fekerr/src/aomaker-org-2026")
        self.assertEqual(
            preset_cfg["tab2"]["dir"],
            "/home/fekerr/src/aomaker-org-2026/bash-WSL2-Terminal",
        )
        self.assertEqual(
            preset_cfg["tab3"]["sync_dest"],
            r"C:\Gaomakers\aomaker-org-2026\PS7-Win11-Terminal",
        )

    def test_cli_overrides(self) -> None:
        cfg = launch_3tabs.load_config()
        args = launch_3tabs.parse_args([
            "--wsl-distro", "Ubuntu-24.04",
            "--tab1-dir", "/tmp/one",
            "--tab2-dir", "/tmp/two",
            "--tab2-cmd", "agy --help",
            "--tab3-dir", r"D:\work\proj",
            "--tab3-cmd", "pwsh",
            "--sync-src", "/tmp/two",
            "--sync-dest", r"D:\work\proj",
            "--window", "new",
            "--insert-index", "1",
        ])
        updated = launch_3tabs.apply_cli_overrides(cfg, args)
        self.assertEqual(updated["wsl_distro"], "Ubuntu-24.04")
        self.assertEqual(updated["tab1"]["dir"], "/tmp/one")
        self.assertEqual(updated["tab2"]["dir"], "/tmp/two")
        self.assertEqual(updated["tab2"]["cmd"], "agy --help")
        self.assertEqual(updated["tab3"]["dir"], r"D:\work\proj")
        self.assertEqual(updated["tab3"]["cmd"], "pwsh")
        self.assertEqual(updated["tab3"]["sync_src"], "/tmp/two")
        self.assertEqual(updated["tab3"]["sync_dest"], r"D:\work\proj")
        self.assertEqual(updated["window"], "new")
        self.assertEqual(updated["insert_index"], 1)


class TestPs7AndProfile(unittest.TestCase):
    def test_build_ps7_command_agy_fallback(self) -> None:
        cmd = launch_3tabs.build_ps7_command("agy", distro="Ubuntu-26.04")
        self.assertIn(r"C:\Gaomakers\PS7\agy.ps1", cmd)
        self.assertIn("agy_ps7.ps1", cmd)
        self.assertIn("-Distro 'Ubuntu-26.04'", cmd)

        custom = launch_3tabs.build_ps7_command("Get-Location")
        self.assertEqual(custom, "Get-Location")

    def test_build_profile_commandline_has_three_tabs(self) -> None:
        cfg = launch_3tabs.load_config(preset="aomaker-org-2026")
        cmdline = launch_3tabs.build_profile_commandline(cfg)
        self.assertEqual(cmdline.count("new-tab"), 3)
        self.assertIn("agy_ps7.ps1", cmdline)
        self.assertIn("pwsh.exe -NoExit -Command", cmdline)

    def test_install_wt_profile_replaces_idempotently_with_backup(self) -> None:
        cfg = launch_3tabs.load_config(preset="aomaker-org-2026")
        with tempfile.TemporaryDirectory() as tmpdir:
            settings_path = Path(tmpdir) / "settings.json"
            initial = {
                "profiles": {
                    "list": [
                        {"guid": "{11111111-1111-1111-1111-111111111111}", "name": "One"},
                        {"guid": "{22222222-2222-2222-2222-222222222222}", "name": "Two"},
                        {"guid": cfg["profile_guid"], "name": "Old"},
                        {"guid": "{44444444-4444-4444-4444-444444444444}", "name": "Four"},
                    ]
                }
            }
            settings_path.write_text(json.dumps(initial), encoding="utf-8")

            profile, backup = launch_3tabs.install_wt_profile(
                cfg, settings_path=settings_path, insert_index=1, dry_run=False
            )
            self.assertIsNotNone(backup)
            self.assertTrue(backup.exists())

            updated = json.loads(settings_path.read_text(encoding="utf-8"))
            guids = [p["guid"] for p in updated["profiles"]["list"]]
            self.assertEqual(guids.count(profile["guid"]), 1)
            self.assertEqual(guids[1], profile["guid"])
            self.assertEqual(len(guids), 4)

    def test_install_wt_profile_dry_run_makes_no_writes(self) -> None:
        cfg = launch_3tabs.load_config()
        with tempfile.TemporaryDirectory() as tmpdir:
            settings_path = Path(tmpdir) / "settings.json"
            raw = json.dumps({"profiles": {"list": []}})
            settings_path.write_text(raw, encoding="utf-8")

            _, backup = launch_3tabs.install_wt_profile(
                cfg, settings_path=settings_path, dry_run=True
            )
            self.assertIsNone(backup)
            self.assertEqual(settings_path.read_text(encoding="utf-8"), raw)

    def test_dry_run_launch_all_3_tabs(self) -> None:
        cfg = launch_3tabs.load_config(preset="aomaker-org-2026")
        rc, cmds = launch_3tabs.launch_all_3_tabs(
            cfg, wt_exe="wt.exe", pwsh_exe="pwsh.exe", dry_run=True
        )
        self.assertEqual(rc, 0)
        self.assertIn("-DryRun", cmds["sync"])
        self.assertEqual(cmds["wt"].count("new-tab"), 3)

        main_rc = launch_3tabs.main(["--preset", "aomaker-org-2026", "--wt-exe", "wt.exe", "--pwsh-exe", "pwsh.exe", "--dry-run"])
        self.assertEqual(main_rc, 0)


if __name__ == "__main__":
    unittest.main()
