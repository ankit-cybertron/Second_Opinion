"""
Test ensuring that all numbers in README.md, docs/index.html, and docs/demo_video_script.md
match the single source of truth in docs/numbers.json, and verifying CLI output matches live_results.json.
"""

import json
import os
import re
import subprocess
import sys
import unittest


class TestNumbersAgreement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("docs/numbers.json", "r", encoding="utf-8") as f:
            cls.numbers = json.load(f)
        with open("docs/live_results.json", "r", encoding="utf-8") as f:
            cls.live_results = json.load(f)
        with open("README.md", "r", encoding="utf-8") as f:
            cls.readme = f.read()
        cls.script = ""
        if os.path.exists("docs/demo_video_script.md"):
            with open("docs/demo_video_script.md", "r", encoding="utf-8") as f:
                cls.script = f.read()
        with open("docs/index.html", "r", encoding="utf-8") as f:
            cls.index_html = f.read()

    def test_calibration_numbers_match(self):
        cal = self.numbers["calibration"]
        # Exact numbers present in validate.py section in README
        self.assertIn(f"{cal['naive_false_win_percent']:.2f}%", self.readme)
        self.assertIn(f"{cal['msprt_false_alarm_percent']:.2f}%", self.readme)
        self.assertIn(f"{cal['full_engine_false_ship_percent']:.2f}%", self.readme)
        self.assertIn(f"{cal['base_rate_percent']:.0f}% base rate", self.readme)
        if self.script:
            self.assertIn(f"{cal['base_rate_percent']:.0f}% base rate", self.script)

        # Range representations across documents
        range_str = "about 19-20% (varies slightly with Python version)"
        msprt_range_str = "about 1-2%"
        self.assertIn(range_str, self.readme)
        if self.script:
            self.assertIn(range_str, self.script)
        self.assertIn(range_str, self.index_html)
        self.assertIn(msprt_range_str, self.readme)
        if self.script:
            self.assertIn(msprt_range_str, self.script)
        self.assertIn(msprt_range_str, self.index_html)

    def test_hidden_harm_numbers_match(self):
        hh = self.numbers["scenarios"]["hidden-harm"]
        self.assertIn(f"{hh['live_chance_to_win_percent']:.1f}%", self.readme)
        self.assertIn(f"{hh['live_lift_percent']:.1f}%", self.readme)
        if self.script:
            self.assertIn(f"{hh['live_chance_to_win_percent']:.1f}%", self.script)
            self.assertIn(f"{hh['live_lift_percent']:.1f}%", self.script)
        self.assertIn(f"{hh['live_chance_to_win_percent']:.1f}%", self.index_html)
        self.assertIn(f"{hh['live_lift_percent']:.1f}%", self.index_html)

    def test_honest_win_numbers_match(self):
        hw = self.numbers["scenarios"]["honest-win"]
        self.assertIn(f"+{hw['live_lift_percent']:.1f}%", self.readme)
        self.assertIn("16k users", self.readme)

    def test_cli_flagsmith_output_matches_live_results(self):
        """Runs the CLI and verifies that the printed Flagsmith line matches live_results.json."""
        for sc in ["honest-win", "hidden-harm", "guardrail"]:
            res = subprocess.run(
                [sys.executable, "-m", "second_opinion.cli", "analyze", "--demo", sc],
                capture_output=True,
                text=True,
            )
            clean_out = re.sub(r"\x1b\[[0-9;]*m", "", res.stdout)
            flagsmith_line = next((line for line in clean_out.splitlines() if line.startswith("Flagsmith:")), None)
            self.assertIsNotNone(flagsmith_line, f"Flagsmith comparison line not found for {sc}")

            live_sc = self.live_results[sc]["live_flagsmith"]
            expected_cwin = f"{live_sc['chance_to_win'] * 100:.1f}% chance to win"
            expected_lift = f"{live_sc['lift_percent']:+.1f}% lift"

            self.assertIn(expected_cwin, flagsmith_line, f"Chance to win mismatch for {sc}")
            self.assertIn(expected_lift, flagsmith_line, f"Lift mismatch for {sc}")


if __name__ == "__main__":
    unittest.main()

