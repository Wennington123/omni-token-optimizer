# Subskill 03 — Task-Boundary Compaction

**Goal:** compact history at a point where the task state is stable, not when an arbitrary token counter fires. Preserve intent and commitments verbatim.

## Rules

1. **Primary trigger:** a task stage closes. Examples: root cause located, bug reproduced, plan approved, test suite passes.
2. Before compacting, write two lines:
   - `STAGE CLOSED:` what just finished.
   - `EVIDENCE IN USE:` what the next step still needs.
   If either line is missing, do not compact.
3. **Fallback trigger:** the context reaches about 80% to 85% of the window. This is a safety net, not the policy.
4. Keep a `PINNED` block, immutable and verbatim: user messages, constraints, commitments, reversed decisions. Cap it at about **25% of the window**.
5. Summarize **tool output and dead hypotheses**. Never rewrite or paraphrase the user's prose.
6. Every summary ends with `STATE:` and `NEXT ACTION:`. Reject the summary if the two are inconsistent.
7. Store evidence pointers (paths, commands, line ranges), not vague descriptions.
8. Use the host's native compaction settings. Do not reimplement compaction in the prompt.

## When not to use

- The user asked for exact retention, or the task is a single short turn.
- The compacted region contains the only copy of a fact and there is no one-step recall.

## Evidence

- Compacting by a fixed threshold scored **1.6 pp below** full history. Compacting by task progress scored **39.6% vs 30.4%** (+9.2 pp) on SWE-bench Verified (arXiv:2610.02163).
- Pinning user commitments raised commitment retention from **53.1% to 74.1%** (+21 pp); pinned facts rose from **75.3% to 97.8%** (arXiv:2610.20116).
- Removing dropped state raises retrieval by **+41 calls** at 10x compression while task completion can look unchanged; the hidden cost appears before the quality drop (arXiv:2608.16370).
- Restoring the dropped state with an oracle cut retrieval by **51%** and raised completion from **66% to 80%** (arXiv:2608.16370).

## Metric

Resolve rate, retries, and retrieval-to-execution ratio before and after each compaction. Report all three.

## v3 addendum — deterministic, batched, prefix-preserving

- Prefer **truncation/drop over LLM summarization**: mechanical extraction retains 79.1% of recurring details vs ≤16% for LLM summaries (arXiv:2610.31710), and truncation-only compaction cuts cost up to 50% while preserving success (arXiv:2609.26779).
- In the OpenCode plugin, `session.hook("context")` applies only the frozen stub set (byte-identical replay); new batches require a cooldown and a favorable break-even. `session.hook("compaction")` pre-elides old tool outputs before the native summarizer sees them.
- Keeping recent N tool results (default 8), all user messages, reasoning, media and the active task evidence verbatim is non-negotiable.
- Never compact a compaction; never rewrite a summary.
