# AGENTS.md — QUICK BEHAVIORAL RULES (OMNI-TOKEN OPTIMIZER)

- **Freeze the prefix**: static system and tools first; timestamps, IDs and counters last. Never rewrite cached history.
- **Mask old observations**: keep the last 5 verbatim; stub older ones with one line plus a pointer.
- **Compact at task boundaries**: require `STAGE CLOSED` and `EVIDENCE IN USE`; pin user intent verbatim.
- **Use literal code**: ~100-line windows and keep/drop selection; never replace code with prose.
- **Delete whole segments**: no token-level pruning; compress only when the prompt is long and redundant.
- **Budget output**: no filler or restatement; keep full reasoning for math and debugging.
- **Measure**: log billed cost, cache read/write, steps, retries and resolve rate. No savings claim without a paired A/B.
