# Subskill 09 — Lazy Execution

**Goal:** write only the code the task needs. This is an engineering heuristic, not a measured token lever; keep it as behavior, not as a savings claim.

## Rules

1. Apply YAGNI: no premature abstractions, no unused options, no speculative configuration.
2. Reuse existing utilities before writing a new function.
3. Ship changes as surgical patches. Do not re-emit whole files above 50 lines.
4. Adopt the role that narrows the search space:
   - Software engineer: correctness and clean diffs.
   - QA engineer: minimal tests for critical branches and error paths.
   - DevOps engineer: direct commands and idempotent scripts.
5. If the target has severe code smells (very long methods, complex conditionals), refactor briefly before complex reasoning.
6. Do not add a skill block, rule or abstraction without an A/B showing lower cost and no accuracy loss.

## When not to use

- The task requires a broader refactor to be correct.
- A small abstraction prevents a known class of bug across several call sites.

## Evidence

- Removing skill blocks raised pass rate in **8/11** cases and cut cost in **9/11**; adding blocks raised pass rate in **0/9** (arXiv:2604.09297).
- Minimal literal code solved **25/70** vs **19/70** for full context at **−79.4%** tokens (arXiv:2607.09691).
- The "−45% tokens / −53% code" figure comes from the Ponytail project, not a controlled study. Treat it as a project claim, not scientific evidence.
- Indirect measured evidence for the cost side (2026-12-10): a from-scratch rewrite of bloated repositories cut source+config tokens **−45.3%** (9 repositories, **715/715** frozen behavior checks), and agents on the rewrite spent **−36.5%** tokens on downstream understanding tasks; the paper states that "agent-written code accelerates this growth" of bloat (arXiv:2612.10354). This quantifies the cost of the opposite behavior; it is **not** an A/B of the YAGNI rule itself, so rule 6 and the heuristic label stand.

## Metric

Diff size, files touched, and review comments per change. Do not attribute token savings to this subskill without measurement.
