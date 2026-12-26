#!/usr/bin/env python3
"""Aggregate a local v3 benchmark JSONL into a privacy-safe community summary.

Only aggregate metrics are written: no prompts, no code, no file paths, no
per-run text. Intended for `benchmarks/_local/v3/results.jsonl`.

Usage:
    python3 benchmarks/community/summarize.py \
        --input benchmarks/_local/v3/results.jsonl \
        --out community/<handle>-<model>-<YYYY-MM-DD>.json \
        --contributor <github-handle> \
        [--model M] [--opencode-version V] [--os O] [--notes "..."] \
        [--price-in X --price-cache Y --price-out Z [--price-cache-write W]]
"""
import argparse
import datetime as dt
import json
import os
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "benchmarks" / "prices.json"

BANNED_KEYS = {"text", "prompt", "messages", "command", "content", "stdout", "stderr", "path", "cwd"}


def load_prices():
    try:
        return json.loads(PRICES.read_text(encoding="utf-8"))
    except Exception:
        return {}


def row_cost(row, price):
    """Cost in USD from token fields; uses row['cost_usd'] when present and numeric."""
    if isinstance(row.get("cost_usd"), (int, float)):
        return float(row["cost_usd"])
    if price is None:
        return None
    pin = float(price.get("in", 0))
    pc = float(price.get("cacheRead", 0))
    pw = float(price.get("cacheWrite", 0))
    pout = float(price.get("out", 0))
    return (
        (row.get("fresh_input") or 0) * pin
        + (row.get("cache_read") or 0) * pc
        + (row.get("cache_write") or 0) * pw
        + ((row.get("output") or 0) + (row.get("reasoning") or 0)) * pout
    ) / 1_000_000


def median_ci(values, seed=12345, resamples=2000):
    """Return {median, ci95:[lo,hi]} or None when there are no values."""
    vals = [float(v) for v in values if isinstance(v, (int, float))]
    if not vals:
        return {"median": None, "ci95": None}
    med = statistics.median(vals)
    if len(vals) < 3:
        return {"median": round(med, 6), "ci95": None}
    rng = random.Random(seed)
    boots = []
    n = len(vals)
    for _ in range(resamples):
        sample = [vals[rng.randrange(n)] for _ in range(n)]
        boots.append(statistics.median(sample))
    boots.sort()
    lo = boots[int(0.025 * (len(boots) - 1))]
    hi = boots[int(0.975 * (len(boots) - 1))]
    return {"median": round(med, 6), "ci95": [round(lo, 6), round(hi, 6)]}


def metric(values):
    tokens = median_ci(values)
    if tokens["median"] is not None:
        # tokens are counts: keep integers in output
        tokens["median"] = int(round(tokens["median"]))
        if tokens["ci95"]:
            tokens["ci95"] = [int(round(x)) for x in tokens["ci95"]]
    return tokens


def cost_metric(values):
    m = median_ci(values)
    if m["median"] is not None:
        m["median"] = round(m["median"], 6)
        if m["ci95"]:
            m["ci95"] = [round(x, 6) for x in m["ci95"]]
    return m


def summarize(rows, meta, price_override=None):
    prices = load_prices()
    model = meta.get("model") or (rows[0].get("model") if rows else "")
    price = price_override or prices.get(str(model).split("/")[-1]) or prices.get(model)
    if price is None and any(not isinstance(r.get("cost_usd"), (int, float)) for r in rows):
        raise SystemExit(
            f"no price for model {model!r}; pass --price-in/--price-cache/--price-out or use a model in benchmarks/prices.json"
        )

    tasks = {}
    arms_seen = []
    for row in rows:
        task = str(row.get("task", "unknown"))
        arm = str(row.get("arm", "unknown"))
        if arm not in arms_seen:
            arms_seen.append(arm)
        tasks.setdefault(task, {}).setdefault(arm, []).append(row)

    out_tasks = {}
    for task, arms in sorted(tasks.items()):
        out_tasks[task] = {}
        for arm, rs in sorted(arms.items()):
            costs = [row_cost(r, price) for r in rs]
            costs = [c for c in costs if c is not None]
            out_tasks[task][arm] = {
                "n": len(rs),
                "total_tokens": metric([r.get("total_tokens") for r in rs]),
                "cost_usd": cost_metric(costs),
                "cache_read": metric([r.get("cache_read") for r in rs]),
                "tool_calls": metric([r.get("tool_calls") for r in rs]),
                "wall_ms": metric([r.get("wall_ms") for r in rs]),
                "correct": f"{sum(1 for r in rs if r.get('ok'))}/{len(rs)}",
            }

    def arm_total(arm, key):
        vals = []
        for rs in tasks.values():
            for r in rs.get(arm, []):
                if key == "cost":
                    c = row_cost(r, price)
                    if c is not None:
                        vals.append(c)
                else:
                    vals.append(float(r.get("total_tokens") or 0))
        return sum(vals)

    totals = {}
    for arm in ("base", "v3"):
        rows_arm = [r for rs in tasks.values() for r in rs.get(arm, [])]
        totals[arm] = {
            "cost_usd_sum": round(arm_total(arm, "cost"), 6),
            "tokens_sum": int(round(arm_total(arm, "tokens"))),
            "correct": f"{sum(1 for r in rows_arm if r.get('ok'))}/{len(rows_arm)}",
        }
    def pct(base, v3):
        return round((v3 / base - 1) * 100, 2) if base else None
    totals["delta"] = {
        "cost_pct": pct(totals["base"]["cost_usd_sum"], totals["v3"]["cost_usd_sum"]),
        "tokens_pct": pct(totals["base"]["tokens_sum"], totals["v3"]["tokens_sum"]),
    }

    summary = {
        "schema": "omni-token-optimizer/community-result@1",
        "suite": "v3.0",
        "created": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "contributor": meta["contributor"],
        "model": model,
        "opencode_version": meta.get("opencode_version") or "unknown",
        "os": meta.get("os") or sys.platform,
        "reps": int(meta.get("reps") or (max((len(v) for arms in tasks.values() for v in arms.values()), default=0))),
        "tasks": out_tasks,
        "totals": totals,
    }
    if meta.get("notes"):
        summary["notes"] = str(meta["notes"])[:500]
    return summary


def load_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--contributor", required=True)
    ap.add_argument("--model", default=None)
    ap.add_argument("--opencode-version", default=None)
    ap.add_argument("--os", default=None)
    ap.add_argument("--notes", default=None)
    ap.add_argument("--price-in", type=float, default=None)
    ap.add_argument("--price-cache", type=float, default=None)
    ap.add_argument("--price-cache-write", type=float, default=None)
    ap.add_argument("--price-out", type=float, default=None)
    a = ap.parse_args()

    rows = load_rows(a.input)
    if not rows:
        raise SystemExit(f"no JSONL rows found in {a.input}")
    rows = [r for r in rows if r.get("task") and r.get("arm")]
    # read optional metadata rows written by run_v3_bench.py
    meta = {}
    for key in ("model", "opencode_version"):
        vals = [r.get(key) for r in rows if r.get(key)]
        if vals:
            meta[key] = vals[0]
    if a.model:
        meta["model"] = a.model
    if a.opencode_version:
        meta["opencode_version"] = a.opencode_version
    meta["contributor"] = a.contributor
    meta["os"] = a.os or sys.platform
    if a.notes:
        meta["notes"] = a.notes

    price_override = None
    if a.price_in is not None and a.price_cache is not None and a.price_out is not None:
        price_override = {
            "in": a.price_in,
            "cacheRead": a.price_cache,
            "cacheWrite": a.price_cache_write or 0,
            "out": a.price_out,
        }

    summary = summarize(rows, meta, price_override)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)
    # Validate immediately; refuses to write a file that would fail CI.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check as community_check
    problems = community_check.validate_file(out)
    if problems:
        out.unlink(missing_ok=True)
        raise SystemExit("summary failed privacy/schema check:\n- " + "\n- ".join(problems))
    print("check: OK")


if __name__ == "__main__":
    main()
