import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARIZE = ROOT / "benchmarks" / "community" / "summarize.py"
CHECK = ROOT / "benchmarks" / "community" / "check.py"


def row(task, arm, rep, cost, tokens, ok=True, **extra):
    r = {
        "task": task,
        "arm": arm,
        "rep": rep,
        "total_tokens": tokens,
        "fresh_input": 1000,
        "cache_read": 500,
        "cache_write": 0,
        "output": 50,
        "reasoning": 10,
        "cost_usd": cost,
        "ok": ok,
        "tool_calls": 1,
        "wall_ms": 1000,
        "model": "opencode-go/deepseek-v4.1-flash",
        "opencode_version": "2.6.7",
        "text": "PRIVATE PROMPT TEXT /home/secret",
    }
    r.update(extra)
    return r


class CommunityTests(unittest.TestCase):
    def test_summarize_strips_text_and_passes_check(self):
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td) / "results.jsonl"
            out = Path(td) / "community.json"
            rows = []
            for i in range(1, 4):
                rows.append(row("t1", "base", i, 0.01, 10000))
                rows.append(row("t1", "v3", i, 0.008, 11000))
            inp.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(SUMMARIZE), "--input", str(inp), "--out", str(out), "--contributor", "user-1"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("check: OK", r.stdout)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["schema"], "omni-token-optimizer/community-result@1")
            self.assertEqual(data["contributor"], "user-1")
            self.assertNotIn("PRIVATE", out.read_text())
            self.assertEqual(data["totals"]["delta"]["cost_pct"], -20.0)
            self.assertEqual(data["totals"]["delta"]["tokens_pct"], 10.0)
            c = subprocess.run(
                [sys.executable, str(CHECK), str(out), "--markdown"], capture_output=True, text=True, timeout=30
            )
            self.assertEqual(c.returncode, 0, c.stdout)
            self.assertIn("| @user-1 |", c.stdout)

    def test_check_rejects_private_paths_keys_and_banned_keys(self):
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / "good.json"
            inp = Path(td) / "results.jsonl"
            inp.write_text("\n".join(json.dumps(row("t1", a, i, 0.01, 1000)) for a in ("base", "v3") for i in range(1, 4)), encoding="utf-8")
            subprocess.run(
                [sys.executable, str(SUMMARIZE), "--input", str(inp), "--out", str(good), "--contributor", "good"],
                capture_output=True, text=True, check=True,
            )
            data = json.loads(good.read_text())
            cases = []
            d1 = json.loads(json.dumps(data)); d1["notes"] = "saw /home/alice/project"; cases.append(d1)
            d2 = json.loads(json.dumps(data)); d2["notes"] = "token sk-abcdef1234567890"; cases.append(d2)
            d3 = json.loads(json.dumps(data)); d3["text"] = "oops"; cases.append(d3)
            d4 = json.loads(json.dumps(data)); d4["reps"] = 2; cases.append(d4)
            d5 = json.loads(json.dumps(data)); d5["contributor"] = "bad handle!"; cases.append(d5)
            for i, d in enumerate(cases):
                p = Path(td) / f"bad{i}.json"
                p.write_text(json.dumps(d))
                c = subprocess.run([sys.executable, str(CHECK), str(p)], capture_output=True, text=True)
                self.assertNotEqual(c.returncode, 0, f"case {i} should be rejected: {c.stdout}")
                self.assertIn("INVALID", c.stdout)


if __name__ == "__main__":
    unittest.main()
