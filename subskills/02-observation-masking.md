# Subskill 02 — Observation Masking

**Goal:** keep tool output out of the long-term context without losing the state needed for the next action. Masking old observations beats model-written summaries on cost.

## Rules

1. Keep the **last five observations verbatim**.
2. Replace earlier observations with one line each:
   `[obs 12 | shell | exit=1 | 3 errors | src/api.ts]` plus a pointer to the full artifact.
3. Compress **the new observation before appending it**. Never rewrite observations that were already sent.
4. Preserve verbatim: exit code, stderr and stack trace, file paths, line numbers, diff hunks, the snippet the next command refers to.
5. Never mask the output of the tool that is central to the current task (edit, test, build).
6. Read files in windows of about **100 lines**; do not dump whole files by default.
7. When an observation is large and unreferenced, truncate the middle and keep head, tail and error lines.

## When not to use

- The task depends on exact historical output (audit, compliance, cryptographic hashes, full diff review).
- The agent is still in the same subtask and the old observation is the evidence being used.

## Evidence

- Observation masking cut cost per instance by **50.9% to 57.1%**, with equal or better solve rate in 4 of 5 configurations; LLM summarization never beat it consistently (arXiv:2508.21433).
- Keeping the last five observations scored **18.0% vs 15.0%** with full history on SWE-bench Lite (arXiv:2405.15793).
- Compressing only the new observation, before append, cut total tokens by **33.0%** and raised PASS@1 by **2.0 pp**, without increasing steps (arXiv:2607.02911).
- Aggressive compression can backfire: LLMLingua-2 added **+111%** steps, and recurrent summarization cut correct termination from **60.6% to 37.3%** (arXiv:2607.02911, arXiv:2608.06503).

## Metric

Retrieval calls divided by execution calls. If retrieval rises more than **1.5x to 2x** without task progress, the masking is too aggressive.
