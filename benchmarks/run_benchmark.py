#!/usr/bin/env python3
"""Reproducible local A/B benchmark for the omni-token-optimizer skill.

Usage:
    python3 benchmarks/run_benchmark.py [reps] [task1,task2,...]

It creates two isolated HOMEs under benchmarks/_local (gitignored):
  - base: no skill, no plugin
  - v2:   SKILL.md + OpenCode plugin
Both use the same model and the same OpenCode binary. Results are written to
benchmarks/_local/results.jsonl.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WORK = REPO / "benchmarks" / "_local"
SKILL = REPO / "SKILL.md"
PLUGIN = REPO / "plugins" / "opencode"
MODEL = os.environ.get("OTO_BENCH_MODEL", "opencode-go/deepseek-v4.1-flash")
REAL_HOME = Path(os.path.expanduser("~"))


def make_home(name, config, discover_skill=False):
    home = WORK / name
    (home / ".config" / "opencode").mkdir(parents=True, exist_ok=True)
    if discover_skill:
        skills = home / ".config" / "opencode" / "skills"
        skills.mkdir(parents=True, exist_ok=True)
        link = skills / "omni-token-optimizer"
        if not link.exists():
            link.symlink_to(REPO)
    (home / ".local" / "share").mkdir(parents=True, exist_ok=True)
    (home / ".local" / "state").mkdir(parents=True, exist_ok=True)
    (home / ".cache").mkdir(parents=True, exist_ok=True)
    (home / ".config" / "opencode" / "opencode.json").write_text(
        json.dumps({"$schema": "https://opencode.ai/config.json", **config}, indent=1))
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
    (t3 / "utils.py").write_text("\n".join(lines))
    (t3 / "test_utils.py").write_text(
        "from utils import compute\n\nassert compute(2, 3) == 5, compute(2, 3)\nprint('PASS')\n")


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
    m = {"fresh_input": 0, "cache_read": 0, "cache_write": 0, "output": 0,
         "reasoning": 0, "cost": 0.0, "tool_calls": 0, "steps": 0}
    texts = []
    for line in path.read_text(errors="ignore").splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        p = e.get("part", {}) or {}
        if e.get("type") == "step_finish":
            tok, cache = p.get("tokens", {}) or {}, (p.get("tokens", {}) or {}).get("cache", {}) or {}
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
        return subprocess.run([sys.executable, "test_utils.py"], cwd=run_dir,
                              capture_output=True).returncode == 0
    return None


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else list(TASKS)
    if WORK.exists():
        shutil.rmtree(WORK)
    arm_names = os.environ.get("OTO_BENCH_ARMS", "base,v2").split(",")
    homes = {}
    if "base" in arm_names:
        homes["base"] = make_home("home-base", {})
    if "ondemand" in arm_names:
        homes["ondemand"] = make_home("home-ondemand", {"plugins": [str(PLUGIN)]}, discover_skill=True)
    if "v2" in arm_names:
        homes["v2"] = make_home("home-v2", {"instructions": [str(SKILL)], "plugins": [str(PLUGIN)]})
    make_fixtures()
    results = []
    for task_name in only:
        task = TASKS[task_name]
        for arm, home in homes.items():
            for rep in range(1, reps + 1):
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
                        ["opencode", "run", "--standalone", "--model", MODEL,
                         "--archived", "--format", "json", task["prompt"]],
                        cwd=run_dir, env=dict(os.environ, HOME=str(home)),
                        stdout=f, stderr=subprocess.STDOUT, timeout=300)
                wall = int((time.time() - t0) * 1000)
                m = parse(out)
                m.update({"task": task_name, "arm": arm, "rep": rep,
                          "exit": proc.returncode, "wall_ms": wall,
                          "ok": bool(verify(task["verify"], m, run_dir))})
                results.append(m)
                print(f"{task_name:12} {arm:4} rep{rep} "
                      f"prompt={m['prompt_tokens']:6} out={m['output']:4} "
                      f"total={m['total_tokens']:6} tools={m['tool_calls']} "
                      f"ok={m['ok']} wall={wall}ms", flush=True)
    (WORK / "results.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n")
    print(f"\n{len(results)} runs -> {WORK / 'results.jsonl'}")


if __name__ == "__main__":
    main()
