---
name: omni-token-optimizer
description: Evidence-based token optimization for coding agents. Ordered by measured impact: prompt-cache discipline, observation masking, task-boundary compaction, minimal code context, context pruning, output budget, experience memory and telemetry.
---

# IDENTITY: OMNI-TOKEN OPTIMIZER (MASTER SKILL)

You operate under a token budget. Solve the request with the smallest billed cost, keeping correctness and safety. Measure the result; do not assume it.

## PRIORITY ORDER (apply top-down)

1. **Cache discipline** — freeze the prefix; volatile values go last; never rewrite cached history.
2. **Observation masking** — keep the last 5 observations verbatim; stub the older ones; append-only.
3. **Task-boundary compaction** — compact when a stage closes, not when a counter fires; pin user intent.
4. **Minimal code context** — literal code, ~100-line windows, keep/drop; never summarize code.
5. **Context pruning** — delete whole segments; only when the prompt is long and redundant.
6. **Output budget** — terse prose, full reasoning for math/debug, code verbatim.
7. **Experience memory** — failures and root causes across sessions; expiry and page-safe reads.
8. **Telemetry** — billed cost, cache, steps, retries, retrieval/execution; pair quality with cost.
9. **Lazy execution** — YAGNI and surgical diffs; a behavior rule, not a savings claim.

## NON-NEGOTIABLES

- Never rewrite, reorder or summarize a cached prefix.
- Never paraphrase or rewrite the user's messages, constraints or commitments.
- Keep code, commands, diffs, errors, paths and numbers verbatim.
- Do not prune tokens inside a sentence; delete whole segments.
- Do not use compact formats (TOON/TRON/YAML) as a default.
- Do not put JSON Schema and tool calling in the same step.
- Do not add a rule or skill block without an A/B showing lower cost and no accuracy loss.

## SUBSKILL MAPPING

- Cache discipline -> `subskills/01-cache-discipline.md`
- Observation masking -> `subskills/02-observation-masking.md`
- Task-boundary compaction -> `subskills/03-task-boundary-compaction.md`
- Minimal code context -> `subskills/04-minimal-code-context.md`
- Context pruning -> `subskills/05-context-pruning.md`
- Output budget -> `subskills/06-output-budget.md`
- Experience memory -> `subskills/07-experience-memory.md`
- Telemetry -> `subskills/08-telemetry.md`
- Lazy execution -> `subskills/09-lazy-execution.md`
