# Subskill 01 — Cache Discipline

**Goal:** keep the prompt prefix byte-identical across turns so the provider can reuse its prompt cache. This is the largest measured cost lever in the suite.

## Rules

1. Freeze the prefix: system prompt, tool definitions, skill instructions and static examples go first and never change during a session.
2. Put every volatile value at the end: timestamps, UUIDs, counters, absolute paths, `git status`, `pwd`, token estimates, user-specific data.
3. Serialize deterministically: stable key order, stable tool order, no random IDs, no map iteration order.
4. Freeze the tool set per session. Adding or removing an MCP tool invalidates the whole prefix.
5. Never rewrite, reorder or summarize history that was already sent. Compress only the uncached tail, before appending it.
6. Prefer the provider's native prefix cache over custom caching. Measure `cache_read` and `cache_write` per call.

## When not to use

- The provider has no prompt cache, or the prefix is below the minimum cacheable length (for example 1,024 tokens on some providers, 4,096 on others).
- The session is short enough that cache write costs more than it saves.

## Evidence

- Rebuilding the prefix every turn raised cost by **75%** in a real agent case; **108/120 (90%)** of cache mis-integrations produced no error and correct output. Only billing telemetry detected them (arXiv:2610.34817).
- Correct prompt caching saved **41% to 80%** of input cost across models and providers (arXiv:2601.06007).
- A cache read costs about **1/10** of a normal input token. If most of the prefix is stable, breaking the cache costs roughly **5x** on prefix spend. A compression must remove **more than 80%** of the input to break even against that loss (derived from the two papers above).

## Metric

`cache_read_tokens / (cache_read_tokens + input_tokens)` per call. A drop after a change means the change broke the prefix.

## v3 addendum — cache economics

- Cache read is cheap **per token** but usually dominates the bill because every turn re-reads the whole context. Measure the share, not only the hit rate.
- Before breaking the prefix, compute `R* = (S_after / D) × (p_in − p_cache) / p_cache` (see `subskills/10-cache-economics.md`). Under DeepSeek's 50× ratio a cut needs a very long session to pay back; under GLM's 5.4× or Kimi's 10× it pays in single-digit turns.
- Batch breaks at task boundaries and replay a frozen stub set byte-identically. Never roll-mask every turn: arXiv:2611.22238 finds rolling masking can raise cost by 38–116% with a 1/10-price cache, while batched masking preserves 95–98% prefix reuse (Break Later or Never).
- The plugin's `safe` mode never rewrites history; `auto` adds the break-even-gated batch. Ingestion-gate trimming (subskill 02) is always cache-safe and is the first lever.
