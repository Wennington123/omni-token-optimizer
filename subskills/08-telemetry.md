# Subskill 08 — Local Measurement (no telemetry)

**Goal:** replace projected savings with measured savings **without collecting anything**. This is a public skill: prompts, code, costs and session data are personal.

## Rules

1. **No telemetry in the runtime.** The plugin writes no JSONL, no logs, no analytics and makes no network calls. Session counters (trims, chars saved, cuts, tokens cut) stay in memory and disappear on unload. Debug output goes to stderr only when `OMNI_DEBUG=1`.
2. **No persisted user data by default.** The opt-in stash (`stash: true`) is local, `0600`, TTL-cleaned and never uploaded.
3. **Measure with the local harness.** `benchmarks/run_v3_bench.py` runs isolated HOMEs, same model, ≥3 runs per arm (8 recommended), and reports **list-price cost in USD**, tokens, correctness, tool calls and wall time. The raw JSONL stays under `benchmarks/_local/` (gitignored).
4. **Share only aggregates, only by PR.** `benchmarks/community/summarize.py` strips prompts/code/paths; `check.py` rejects private paths, keys and banned fields. Nothing leaves your machine unless you open a PR.
5. **Personal spend analysis is done by the user from the provider console** (official request logs + daily rollup), not from client telemetry. Keep such scripts and data personal, outside this repository.
6. **Report the pair (quality, cost)** and Pareto dominance. Never report one savings number alone. Effects below 5 pp need more runs; use bootstrap confidence intervals.
7. **A/B discipline:** same model, same tasks, multiple runs, default sampling where relevant; note OpenCode version and model ID.

## Evidence

- At 0.6x tokens, billed cost was 0.71x–0.95x and latency 0.79x–1.0x; tokens alone mislead (arXiv:2609.32961).
- Compression raised retrieval by +41 calls while completion looked unchanged (arXiv:2608.16370).
- Cache mis-integration was invisible in output correctness in 90% of cases; only billing telemetry found it (arXiv:2610.34817).
- Tokens are not cost: cache reads cost ~1/10 or less of fresh input, so the harness reports cost from a price table.

## Metric

Billed/list-price cost per resolved task; secondary: total tokens, cache hit rate, retrieval/execution ratio, retries, wall-clock.
