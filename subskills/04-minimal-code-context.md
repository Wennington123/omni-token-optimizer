# Subskill 04 — Minimal Code Context

**Goal:** give the model the smallest set of literal code that still allows the edit. Do not summarize code.

**Enforcement:** the OpenCode plugin caps a plain `read` at **120 lines** by default (`readWindow` option; set `OMNI_READ_WINDOW=0` to disable). The read tool returns `next` for the following page, so this is pagination, not silent truncation.

## Rules

1. Locate the edit site with search, AST or a repository map. Do not start from the whole repository.
2. Pass code **literally**. Never replace source code with a prose summary.
3. Read a window of about **100 lines** around the target. Do not dump whole files by default.
4. Prefer keep/drop selection: include the edit unit and the exact call sites; drop the rest.
5. Do not add structural aids (tiers, UML, call-flow diagrams) unless they contain the literal code needed for the edit.
6. Expose skill and tool metadata first. Load the full body or schema only when the agent uses it.

## When not to use

- The edit requires whole-file invariants that no local window can express (generated files, large refactors).
- The task is review of a full diff; then pass the diff, not a summary.

## Evidence

- Keep/drop context used **19,300 vs 93,700 tokens per resolve (−79.4%)**, with 25/70 vs 19/70 resolved (arXiv:2607.09691).
- Prose summaries answered **4/45** behavioral questions; source code answered **27/45** (arXiv:2607.09691).
- A 100-line read window solved **18.0%**; whole file solved **12.7%**; 30 lines solved **14.3%** (arXiv:2405.15793).
- Repository context files did not improve correctness and added over **20%** cost (arXiv:2602.11988).

## Metric

Context tokens per resolved task, plus resolve rate. Track whether the agent re-reads the same path.
