# Subskill 10 — Cache Economics (v3)

**Goal:** decide *whether* and *when* to shrink a context that is already cached, using the provider's actual price ratio instead of a token count.

## Rules

1. **Never break the prefix to save tokens alone.** A rewrite invalidates reuse from the edited point onward; under a cheap cache a rolling mask can cost more than it saves (arXiv:2611.22238).
2. **Ingestion first.** Trim new observations before they enter context — that is always cache-safe.
3. **Batch breaks.** If old content must go, elide one batch (many observations) at a boundary, not a little every turn. Batched masking preserves 95–98% prefix reuse (Break Later or Never).
4. **Compute break-even:**
   `R* = (S_after / D) × (p_in − p_cache) / p_cache`
   - `D` = tokens removed by the batch; `S_after` = tokens after the earliest edited token that must be re-prefilled; `R*` = future turns needed to break even.
   - Cut only if `R* ≤ expected remaining turns`. In the OpenCode plugin `auto` mode this is `breakEvenMaxTurns` (default 20).
5. **Price ratio is per model.** Snapshot (Go catalog, 2026-12): DeepSeek V4.1 Flash 50× (cut rarely), Kimi K3.1 Pro 10×, GLM-5.3 5.4× (cut earlier), LongCat-2.5 50×, GPT-6 Luna 10×. Unknown models: no automatic cuts.
6. **Deterministic stubs only.** Replace old tool outputs with `[omni v3: old tool output elided — tool=… · N chars ≈ T tok]`. Never LLM-summarize; never re-summarize a summary (arXiv:2610.31710, arXiv:2609.26779).
7. **Never touch**: user text, system prompt, reasoning, media, tool-call/result pairing, recent N tool results, current evidence.
8. **Epochs and cooldowns.** Freeze the stub set and replay it byte-identically until the next planned epoch; require a cooldown (default 8 tool results) and a minimum removed size (default 1000 tokens).
9. **Local only.** No telemetry. If you analyze real spend, use the provider console export and keep it personal.

## Evidence

- Context Has a Price (arXiv:2611.22238): rolling masking saves 19–36% without a cache discount but **increases cost 38–116%** with a 1/10-price cache; shorter prompts can increase steps.
- Break Later or Never (Research Square rs-11684582): uncompacted trajectories reuse 98–99% of prefix; batched masking preserves 95–98% reuse, ≤50% less context, ≤18% less serving cost, ≤21% faster completion.
- Cache Engineering for Agents (arXiv:2610.28577): KV-level drop gives −27.7% cost; text-level equivalent requires batching at boundaries.
- Residency Is Not Enough (arXiv:2612.11419): batching history rewrites cuts prefill −40% with no quality change.
- TokenPilot (EMNLP 2026 findings): ingestion-aware compaction + lifecycle eviction −56% to −87% cost.
- CliffCompaction (arXiv:2609.26779): truncation-only compaction −50% cost with success preserved.
- Compact-Bench (arXiv:2610.31710): mechanical extraction retains 79.1% of recurring details vs ≤16% for LLM summaries.

## Metric

Billed/normalized cost per resolved task, cache hit rate, turns, and retrieval-to-execution ratio. A cut is only successful if cost per resolved task drops without a quality loss outside the confidence interval.
