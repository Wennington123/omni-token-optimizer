import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRIMMER = ROOT / "hooks" / "observation_trimmer.py"
MONITOR = ROOT / "hooks" / "context_monitor.py"


def run_script(script, stdin="", env=None):
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    return subprocess.run(
        [sys.executable, str(script)],
        input=stdin,
        capture_output=True,
        text=True,
        env=full_env,
        timeout=30,
    )


class TrimmerTests(unittest.TestCase):
    def test_short_text_passthrough(self):
        r = run_script(TRIMMER, "hello\nworld")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "hello\nworld")

    def test_single_huge_line_is_trimmed(self):
        r = run_script(TRIMMER, "x" * 50_000)
        self.assertEqual(r.returncode, 0)
        self.assertLess(len(r.stdout), 10_000)
        self.assertIn("elided", r.stdout)

    def test_head_tail_and_error_line(self):
        lines = [f"line {i} " + "a" * 80 for i in range(500)]
        lines[250] = "ERROR: boom"
        r = run_script(TRIMMER, "\n".join(lines))
        self.assertEqual(r.returncode, 0)
        self.assertIn("line 0 ", r.stdout)
        self.assertIn("ERROR: boom", r.stdout)
        self.assertIn("line 499 ", r.stdout)
        self.assertIn("elided", r.stdout)

    def test_ansi_and_progress_cleanup(self):
        r = run_script(TRIMMER, "\x1b[31mred\x1b[0m\nprogress 10%\rprogress 100%\n")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "red\nprogress 100%\n")

    def test_repeats_collapse(self):
        text = "\n".join(["same"] * 200)
        r = run_script(TRIMMER, text)
        self.assertEqual(r.returncode, 0)
        self.assertIn("line repeated ×", r.stdout)
        self.assertLess(len(r.stdout), 300)


class MonitorTests(unittest.TestCase):
    def test_silent_below_threshold(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as fh:
            fh.write("x" * 1000)
            path = fh.name
        try:
            payload = json.dumps({"transcript_path": path})
            r = run_script(MONITOR, payload, env={"OMNI_TOKEN_THRESHOLD": "100000"})
            self.assertEqual(r.returncode, 0)
            self.assertEqual(r.stdout.strip(), "")
        finally:
            os.unlink(path)

    def test_emits_notice_above_threshold(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as fh:
            fh.write("x" * 8000)
            path = fh.name
        try:
            payload = json.dumps({"transcript_path": path})
            r = run_script(MONITOR, payload, env={"OMNI_TOKEN_THRESHOLD": "100"})
            self.assertEqual(r.returncode, 0)
            out = json.loads(r.stdout)
            self.assertIn("TOKEN_WARNING", out["hookSpecificOutput"]["additionalContext"])
        finally:
            os.unlink(path)

    def test_invalid_json_is_silent(self):
        r = run_script(MONITOR, "not json")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
