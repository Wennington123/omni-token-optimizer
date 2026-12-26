#!/usr/bin/env python3
"""v3 A/B harness — cached-cost normalized, local and privacy-safe.

Usage:
    python3 benchmarks/run_v3_bench.py [reps] [task1,task2,...] [options]

Arms:
    base  empty config, no skill, no plugin
    v3    OpenCode plugin (mode=safe) + on-demand skill discovery

Metrics per run: tokens (fresh/cache/output/reasoning), list-price cost in USD
(computed from benchmarks/prices.json or --price-* flags), correctness, tools,
wall time. Only local files under benchmarks/_local/v3 are written; nothing is
sent anywhere. Build a community summary with benchmarks/community/summarize.py.

Options:
    --model MODEL          default $OTO_BENCH_MODEL or opencode-go/deepseek-v4.1-flash
    --price-in X           override input USD per 1M tokens
    --price-cache X        override cache-read USD per 1M tokens
    --price-cache-write X  override cache-write USD per 1M tokens (default 0)
    --price-out X          override output USD per 1M tokens
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WORK = REPO / "benchmarks" / "_local" / "v3"
PLUGIN = REPO / "plugins" / "opencode"
SKILL_SRC = REPO / "skills-src" if False else REPO
PRICES_FILE = REPO / "benchmarks" / "prices.json"
REAL_HOME = Path(os.path.expanduser("~"))


def load_prices():
    try:
        return json.loads(PRICES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def price_for(model, args):
    if args.price_in is not None and args.price_cache is not None and args.price_out is not None:
        return {
            "in": args.price_in,
            "cacheRead": args.price_cache,
            "cacheWrite": args.price_cache_write or 0,
            "out": args.price_out,
        }
    prices = load_prices()
    key = model.split("/")[-1]
    return prices.get(key) or prices.get(model)


def make_home(name, config, discover_skill=False):
    home = WORK / name
    (home / ".config" / "opencode").mkdir(parents=True, exist_ok=True)
    if discover_skill:
        skills_dir = home / ".config" / "opencode" / "skills"
        skills_dir.mkdir(parents=True, exist_ok=True)
        link = skills_dir / "omni-token-optimizer"
        if not link.exists():
            link.symlink_to(REPO)
    (home / ".local" / "share").mkdir(parents=True, exist_ok=True)
    (home / ".local" / "state").mkdir(parents=True, exist_ok=True)
    (home / ".cache").mkdir(parents=True, exist_ok=True)
    (home / ".config" / "opencode" / "opencode.json").write_text(
        json.dumps({"$schema": "https://opencode.ai/config.json", **config}, indent=1), encoding="utf-8"
    )
    for sub in [".local/share/opencode", ".local/state/opencode", ".cache/opencode"]:
        link = home / sub
        target = REAL_HOME / sub
        if target.exists() and not link.exists():
            link.symlink_to(target)
    return home


def make_fixtures():
    t3 = WORK / "fixtures" / "t3"
    t3.mkdir(parents=True, exist_ok=True)
    lines = ['"""Utility module used by the benchmark fixture."""', ""]
    for i in range(1, 601):
        lines += [f"def op{i}(x):", f"    return x + {i}", ""]
    lines += ["def compute(a, b):", "    # BUG: should add, not subtract", "    return a - b", ""]
    (t3 / "utils.py").write_text("\n".join(lines), encoding="utf-8")
    (t3 / "test_utils.py").write_text(
        "from utils import compute\n\nassert compute(2, 3) == 5, compute(2, 3)\nprint('PASS')\n",
        encoding="utf-8",
    )


TASKS = {
    "t1_truncate": {
        "prompt": "Run the shell command 'seq 1 3000' exactly as written, then reply with only the last number.",
        "verify": "contains_3000",
    },
    "t2_terse": {
        "prompt": "Explain what a hash table is. Do not use tools.",
        "verify": "keywords",
    },
    "t3_fix": {
        "prompt": "The script test_utils.py fails. Find the bug in utils.py, fix it, and run 'python3 test_utils.py'. Reply with only PASS or FAIL.",
        "fixture": "t3",
        "verify": "test_pass",
    },
}


def parse(path):
    m = {
        "fresh_input": 0,
        "cache_read": 0,
        "cache_write": 0,
        "output": 0,
        "reasoning": 0,
        "cost": 0.0,
        "tool_calls": 0,
        "steps": 0,
    }
    texts = []
    for line in path.read_text(errors="ignore").splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        p = e.get("part", {}) or {}
        if e.get("type") == "step_finish":
            tok = p.get("tokens", {}) or {}
            cache = tok.get("cache", {}) or {}
            m["fresh_input"] += tok.get("input", 0) or 0
            m["cache_read"] += cache.get("read", 0) or 0
            m["cache_write"] += cache.get("write", 0) or 0
            m["output"] += tok.get("output", 0) or 0
            m["reasoning"] += tok.get("reasoning", 0) or 0
            m["cost"] += p.get("cost", 0) or 0
            m["steps"] += 1
        elif e.get("type") == "tool_use":
            m["tool_calls"] += 1
        elif e.get("type") == "text" and p.get("text"):
            texts.append(p["text"])
    m["prompt_tokens"] = m["fresh_input"] + m["cache_read"]
    m["total_tokens"] = m["prompt_tokens"] + m["output"] + m["reasoning"]
    m["text"] = " ".join(texts).strip()
    return m


def verify(kind, m, run_dir):
    text = m["text"].lower()
    if kind == "contains_3000":
        return "3000" in text
    if kind == "keywords":
        return "key" in text and "value" in text
    if kind == "test_pass":
        return (
            subprocess.run([sys.executable, "test_utils.py"], cwd=run_dir, capture_output=True).returncode
            == 0
        )
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reps", nargs="?", type=int, default=4)
    ap.add_argument("tasks", nargs="?", default=",".join(TASKS))
    ap.add_argument("--model", default=os.environ.get("OTO_BENCH_MODEL", "opencode-go/deepseek-v4.1-flash"))
    ap.add_argument("--price-in", type=float, default=None)
    ap.add_argument("--price-cache", type=float, default=None)
    ap.add_argument("--price-cache-write", type=float, default=None)
    ap.add_argument("--price-out", type=float, default=None)
    args = ap.parse_args()

    price = price_for(args.model, args)
    if price is None:
        raise SystemExit(
            f"no price for model {args.model!r}. Add it to benchmarks/prices.json or pass "
            "--price-in/--price-cache/--price-out (USD per 1M tokens)."
        )

    if WORK.exists():
        shutil.rmtree(WORK)
    arms = {
        "base": make_home("home-base", {}),
        "v3": make_home("home-v3", {"plugins": [str(PLUGIN)]}, discover_skill=True),
    }
    make_fixtures()
    try:
        opencode_version = subprocess.run(
            ["opencode", "--version"], capture_output=True, text=True, timeout=15
        ).stdout.strip()
    except Exception:
        opencode_version = "unknown"

    only = [t.strip() for t in args.tasks.split(",") if t.strip()]
    for t in only:
        if t not in TASKS:
            raise SystemExit(f"unknown task {t!r}; choose from {','.join(TASKS)}")

    results = []
    for task_name in only:
        task = TASKS[task_name]
        for arm, home in arms.items():
            for rep in range(1, args.reps + 1):
                run_dir = WORK / "runs" / f"{task_name}-{arm}-{rep}"
                run_dir.mkdir(parents=True, exist_ok=True)
                if task.get("fixture"):
                    for p in (WORK / "fixtures" / task["fixture"]).iterdir():
                        if p.is_file():
                            shutil.copy2(p, run_dir / p.name)
                out = run_dir / "stream.jsonl"
                t0 = time.time()
                with out.open("w") as f:
                    proc = subprocess.run(
                        [
                            "opencode",
                            "run",
                            "--standalone",
                            "--model",
                            args.model,
                            "--archived",
                            "--format",
                            "json",
                            task["prompt"],
                        ],
                        cwd=run_dir,
                        env=dict(os.environ, HOME=str(home)),
                        stdout=f,
                        stderr=subprocess.STDOUT,
                        timeout=300,
                    )
                wall = int((time.time() - t0) * 1000)
                m = parse(out)
                cost = (
                    m["fresh_input"] * price["in"]
                    + m["cache_read"] * price["cacheRead"]
                    + m["cache_write"] * price.get("cacheWrite", 0)
                    + (m["output"] + m["reasoning"]) * price["out"]
                ) / 1_000_000
                ok = bool(verify(task["verify"], m, run_dir))
                m.pop("text", None)
                m.update(
                    {
                        "task": task_name,
                        "arm": arm,
                        "rep": rep,
                        "model": args.model,
                        "opencode_version": opencode_version,
                        "exit": proc.returncode,
                        "wall_ms": wall,
                        "cost_usd": round(cost, 8),
                        "ok": ok,
                    }
                )
                results.append(m)
                print(
                    f"{task_name:12} {arm:4} rep{rep} prompt={m['prompt_tokens']:6} "
                    f"cache={m['cache_read']:6} out={m['output']:4} cost=${cost:.5f} "
                    f"tools={m['tool_calls']} ok={m['ok']} wall={wall}ms",
                    flush=True,
                )

    out_path = WORK / "results.jsonl"
    out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n", encoding="utf-8")
    print(f"\n{len(results)} runs -> {out_path}")
    print(
        "next: python3 benchmarks/community/summarize.py "
        f"--input {out_path.relative_to(REPO)} --out community/<handle>-<model>-<date>.json --contributor <handle>"
    )


if __name__ == "__main__":
    main()
