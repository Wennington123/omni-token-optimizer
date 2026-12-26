#!/usr/bin/env python3
"""Schema + privacy checker for community benchmark results.

Usage:
    python3 benchmarks/community/check.py community/<file>.json [--markdown]

Exit code 0 when valid. Rejects personal paths, tokens/keys, prompt text and
oversized files. No network access.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SCHEMA = "omni-token-optimizer/community-result@1"
MAX_BYTES = 200_000
CONTRIBUTOR_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
FORBIDDEN_PATTERNS = [
    re.compile(r"/home/[A-Za-z0-9._-]+"),
    re.compile(r"/Users/[A-Za-z0-9._-]+"),
    re.compile(r"/root/"),
    re.compile(r"[A-Za-z]:\\\\Users\\\\"),
    re.compile(r"\bsk-[A-Za-z0-9]{10,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{10,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{10,}"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._-]{10,}"),
    re.compile(r"ANTHROPIC_API_KEY|OPENAI_API_KEY|AWS_SECRET_ACCESS_KEY"),
]
BANNED_KEYS = {"text", "prompt", "messages", "command", "content", "stdout", "stderr", "path", "cwd"}


def walk(node, trail="", problems=None):
    if problems is None:
        problems = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k in BANNED_KEYS:
                problems.append(f"forbidden key {trail}.{k}" if trail else f"forbidden key {k}")
            walk(v, f"{trail}.{k}" if trail else k, problems)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            walk(item, f"{trail}[{i}]", problems)
    elif isinstance(node, str):
        if trail == "notes":
            # notes are free text; still refuse paths/keys, allow normal prose
            pass
        for pat in FORBIDDEN_PATTERNS:
            if pat.search(node):
                problems.append(f"forbidden pattern in {trail or 'value'}: {pat.pattern}")
                break
    return problems


def validate_file(path):
    p = Path(path)
    if not p.is_file():
        return ["file not found"]
    if p.stat().st_size > MAX_BYTES:
        return [f"file too large ({p.stat().st_size} bytes > {MAX_BYTES})"]
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"invalid JSON: {e}"]
    return validate(data)


def validate(data):
    problems = []
    if not isinstance(data, dict):
        return ["top-level JSON must be an object"]
    if data.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA!r}")
    for key in ("suite", "contributor", "model", "opencode_version", "os", "reps", "tasks", "totals"):
        if key not in data:
            problems.append(f"missing required key: {key}")
    c = data.get("contributor")
    if not isinstance(c, str) or not CONTRIBUTOR_RE.match(c):
        problems.append("contributor must be a GitHub handle matching ^[A-Za-z0-9][A-Za-z0-9-]{0,38}$")
    if not isinstance(data.get("model"), str) or not data.get("model"):
        problems.append("model must be a non-empty string")
    if not isinstance(data.get("opencode_version"), str) or not data.get("opencode_version"):
        problems.append("opencode_version must be a non-empty string")
    if not isinstance(data.get("os"), str) or not data.get("os"):
        problems.append("os must be a non-empty string")
    reps = data.get("reps")
    if not isinstance(reps, int) or isinstance(reps, bool) or reps < 3:
        problems.append("reps must be an integer >= 3")
    if isinstance(data.get("notes"), str) and len(data["notes"]) > 500:
        problems.append("notes longer than 500 characters")
    tasks = data.get("tasks")
    if not isinstance(tasks, dict) or not tasks:
        problems.append("tasks must be a non-empty object")
    else:
        for task, arms in tasks.items():
            if not isinstance(arms, dict) or len(arms) < 2:
                problems.append(f"task {task!r} must have at least two arms")
                continue
            for arm, entry in arms.items():
                if not isinstance(entry, dict):
                    problems.append(f"task {task!r} arm {arm!r} must be an object")
                    continue
                for key in ("n", "total_tokens", "cost_usd", "correct"):
                    if key not in entry:
                        problems.append(f"task {task!r} arm {arm!r} missing {key}")
                corr = entry.get("correct")
                if not isinstance(corr, str) or not re.match(r"^\d+/\d+$", corr):
                    problems.append(f"task {task!r} arm {arm!r} invalid correct")
                if not isinstance(entry.get("n"), int) or entry.get("n", 0) < 1:
                    problems.append(f"task {task!r} arm {arm!r} invalid n")
    totals = data.get("totals")
    if not isinstance(totals, dict):
        problems.append("totals must be an object")
    else:
        for arm in ("base", "v3", "delta"):
            if arm not in totals:
                problems.append(f"totals missing {arm}")
    problems.extend(walk({k: v for k, v in data.items() if k != "schema"}))
    # de-duplicate while preserving order
    seen = set()
    uniq = []
    for p in problems:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def markdown_row(data, filename):
    t = data["totals"]
    tasks = data["tasks"]
    reps = data.get("reps", "?")
    base_cost = t["base"].get("cost_usd_sum")
    v3_cost = t["v3"].get("cost_usd_sum")
    base_s = f"${base_cost:.6f}" if isinstance(base_cost, (int, float)) else "n/a"
    v3_s = f"${v3_cost:.6f}" if isinstance(v3_cost, (int, float)) else "n/a"
    def pct(v):
        return "n/a" if v is None else f"{v:+.2f}%"
    return (
        f"| {data.get('created', '')[:10]} | @{data['contributor']} | `{data['model']}` | "
        f"{data['opencode_version']} | {len(tasks)} ({reps}×) | {base_s} | {v3_s} | "
        f"{pct(t['delta'].get('cost_pct'))} | {pct(t['delta'].get('tokens_pct'))} | "
        f"{t['v3'].get('correct', '?')} / {t['base'].get('correct', '?')} | "
        f"[{filename}](community/{filename}) |"
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--markdown", action="store_true", help="print a README table row on success")
    a = ap.parse_args()
    problems = validate_file(a.file)
    if problems:
        print("INVALID:", a.file)
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print(f"OK: {a.file}")
    if a.markdown:
        data = json.loads(Path(a.file).read_text(encoding="utf-8"))
        print(markdown_row(data, Path(a.file).name))


if __name__ == "__main__":
    main()
