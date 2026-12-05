# Subskill 07 — Experience Memory

**Goal:** persist knowledge across sessions, especially failures and root causes. Memory does not beat full context on quality inside one session; it wins on continuity and reuse.

## Rules

1. Maintain `FAILURES.md` and `RCA.md`, append-only. Each entry:
   - date, task, attempted approach, why it failed, affected paths, reproducible command, expiry.
2. Read the relevant entries at session start, before planning.
3. Page every memory read:
   `content`, `page/total`, `has_more`, `budget_left`, `hint`.
4. Cap the store at about **7k tokens**. Validate writes against the top-10 similar entries.
5. Expire entries that no longer reproduce. A wrong note is worse than a missing note.
6. Do not generate graph links or rewrite notes with an LLM on every write.

## When not to use

- The task is one-shot and nothing will be reused.
- The environment changed and old failures may no longer reproduce.

## Evidence

- A code-repository memory of decisions and root causes scored **21/24 vs 6/24** correct root causes (p = 1.3e-5) and cut input from **196.6K to 43.3K tokens** (arXiv:2610.36153).
- External memory did not beat full context on quality: Mem0 scored **66.88% vs 72.90%** for full context, while cutting latency; its store was **7k vs 26k** tokens (arXiv:2504.19413).
- A-MEM gains did not replicate under an LLM judge, and it rewrites past notes (arXiv:2502.12110).
- An incorrect note poisons future sessions; written-back web content is also a prompt-injection channel (arXiv:2610.36153).

## Metric

Second-session resolve rate, tokens per session, and rate of stale or contradicted notes.
