# Subskill 08 — Token Telemetry

**Goal:** replace projected savings with measured savings. Token count alone does not predict cost or latency.

## Rules

1. Log one JSON line per model call:
   `session`, `task`, `arm`, `turn`, `input_fresh`, `cache_write`, `cache_read`, `output`, `reasoning`, `tool`, `tool_class`, `steps`, `retries`, `blocked`, `wall_ms`, `resolved`.
2. Classify tool calls as `retrieval` (read, grep, repeated git status) or `execution` (edit, test, build).
3. Compute billed cost with the provider's price table, including cache write and cache read tiers.
4. Run A/B with the same model, same tasks, at least 3 runs. At temperature 0, about **9%** of per-task results still flip between identical runs (arXiv:2607.09691).
5. Report the pair (quality, cost) and Pareto dominance. Never report one savings number alone.
6. Treat a change as real only with a confidence interval. Effects below **5 pp** need more runs.

## When not to use

- There is no way to read provider billing data. Then label the estimate as projected.

## Evidence

- At **0.6x tokens**, billed cost was **0.71x to 0.95x** and latency **0.79x to 1.0x**; on Terminal-Bench, one-third of tokens ran **1.2x to 1.8x slower** (arXiv:2609.32961).
- Compression raised retrieval by **+41 calls** while completion stayed statistically unchanged; completion-only evaluation missed the cost (arXiv:2608.16370).
- Compaction decisions changed behavior: ignoring compaction calls cost **19.9%** pass rate at a $0.10 budget (arXiv:2610.02163).
- Cache mis-integration was invisible in output correctness in **90%** of cases; only billing telemetry found it (arXiv:2610.34817).

## Metric

Billed cost per resolved task. Secondary: total tokens, cache hit rate, retrieval/execution ratio, retries, blocked actions, wall-clock.
