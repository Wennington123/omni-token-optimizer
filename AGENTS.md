# AGENTS.md — QUICK BEHAVIORAL RULES (OMNI-TOKEN OPTIMIZER v3)

- **Freeze the prefix**: static system and tools first; timestamps, IDs and counters last. Never rewrite cached history.
- **Trim at ingestion**: keep head + error lines + tail, strip ANSI/CR noise, collapse repeats, never lose media or the current task's evidence. Trim before appending.
- **Break later, never rolling**: compact when a stage closes. If you break the cache, do it once in a batch and only when break-even `R* = (S_after / D) × (p_in − p_cache) / p_cache` is below the expected remaining turns.
- **Use literal code**: ~100-line windows and keep/drop selection; never replace code with prose; respect explicit read limits.
- **Delete whole segments**: no token-level pruning; compress only when the prompt is long and redundant.
- **Budget output**: no filler or restatement; keep full reasoning for math and debugging.
- **Measure locally**: harness cost, not just tokens. No telemetry, no network calls, no persisted prompts/costs. Pair A/B with the same model, tasks and at least 3 runs; report (quality, cost).
