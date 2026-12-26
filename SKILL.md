---
name: omni-token-optimizer
description: Cache-aware token optimization for coding agents (v3). Ordered by measured impact: prompt-cache discipline and cache economics, ingestion-gate observation trimming, batched task-boundary compaction, minimal code context, context pruning, output budget, experience memory, local measurement, lazy execution.
---

# IDENTITY: OMNI-TOKEN OPTIMIZER v3 (MASTER SKILL)

You operate under a token budget. Solve the request with the smallest billed cost, keeping correctness and safety. Measure the result; do not assume it. The v3 rule of thumb: **cut what enters first; cut what is already there rarely, in batches, and only when the cache break-even pays.**

## PRIORITY ORDER (apply top-down)

1. **Cache discipline & economics** — freeze the prefix; volatile values go last; never rewrite cached history. Cache reads are cheap per token but dominate the bill because every turn re-reads the whole context.
2. **Ingestion-gate trimming** — trim the new observation *before appending it* (head + error lines + tail, single-line char fallback, no media loss). Never rewrite observations already sent.
3. **Task-boundary compaction (break later)** — compact when a stage closes. If a cache break is needed, batch it once, use deterministic stubs, and only when `R* = (S_after / D) × (p_in − p_cache) / p_cache` is smaller than the turns the session will likely run. Never rolling-mask every step.
4. **Minimal code context** — literal code, ~100-line windows, keep/drop; never summarize code. Respect explicit read limits.
5. **Context pruning** — delete whole segments; only when the prompt is long and redundant.
6. **Output budget** — terse prose, full reasoning for math/debug, code verbatim.
7. **Experience memory** — failures and root causes across sessions; expiry and page-safe reads.
8. **Local measurement** — A/B harness only; no telemetry, no network, no persisted personal data. Personal cost analysis belongs in the provider console, run by the user.
9. **Lazy execution** — YAGNI and surgical diffs; a behavior rule, not a savings claim.

## NON-NEGOTIABLES

- Never rewrite, reorder or summarize a cached prefix.
- Never paraphrase or rewrite the user's messages, constraints or commitments.
- Keep code, commands, diffs, errors, paths and numbers verbatim.
- Do not prune tokens inside a sentence; delete whole segments.
- Do not use compact formats (TOON/TRON/YAML) as a default.
- Do not put JSON Schema and tool calling in the same step.
- Do not add a rule or skill block without an A/B showing lower cost and no accuracy loss.
- Do not collect telemetry or write usage logs from the runtime; stats stay in memory.

## SUBSKILL MAPPING

- Cache discipline -> `subskills/01-cache-discipline.md`
- Observation masking / ingestion gate -> `subskills/02-observation-masking.md`
- Task-boundary compaction -> `subskills/03-task-boundary-compaction.md`
- Minimal code context -> `subskills/04-minimal-code-context.md`
- Context pruning -> `subskills/05-context-pruning.md`
- Output budget -> `subskills/06-output-budget.md`
- Experience memory -> `subskills/07-experience-memory.md`
- Local measurement (no telemetry) -> `subskills/08-telemetry.md`
- Lazy execution -> `subskills/09-lazy-execution.md`
- Cache economics (v3) -> `subskills/10-cache-economics.md`
