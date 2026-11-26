"""
Tests for CLI invocations and outputs.
"""

import json
import os
import subprocess
import tempfile
import unittest


class TestCLI(unittest.TestCase):
    def test_cli_help(self):
        res = subprocess.run([".venv/bin/python", "-m", "second_opinion.cli", "--help"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0)
        self.assertIn("Second Opinion", res.stdout)
        self.assertIn("analyze", res.stdout)

    def test_cli_analyze_demo_json(self):
        res = subprocess.run(
            [".venv/bin/python", "-m", "second_opinion.cli", "analyze", "--demo", "hidden-harm", "--format", "json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 20)
        data = json.loads(res.stdout)
        self.assertEqual(data["verdict"], "DON'T SHIP")
        self.assertEqual(data["exit_code"], 20)
        self.assertIn("reasons", data)

    def test_cli_analyze_demo_html(self):
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            temp_path = f.name
        try:
            res = subprocess.run(
                [".venv/bin/python", "-m", "second_opinion.cli", "analyze", "--demo", "hidden-harm", "--format", "html", "-o", temp_path],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 20)
            self.assertTrue(os.path.exists(temp_path))
            with open(temp_path, "r", encoding="utf-8") as rf:
                content = rf.read()
            self.assertIn("Second Opinion", content)
            self.assertIn("DON'T SHIP", content)
            self.assertIn("<svg", content)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def test_cli_init(self):
        with tempfile.NamedTemporaryFile(suffix=".yml", delete=False) as f:
            temp_path = f.name
        try:
            res = subprocess.run(
                [".venv/bin/python", "-m", "second_opinion.cli", "init", "-f", "-o", temp_path],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0)
            self.assertTrue(os.path.exists(temp_path))
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


if __name__ == "__main__":
    unittest.main()
