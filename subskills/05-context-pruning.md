# Subskill 05 — Context Pruning

**Goal:** reduce the prompt budget without destroying signal. Delete whole segments; do not prune tokens inside a sentence.

## Rules

1. Allocate budget by block type:
   - System prompt and the latest user message: keep about 85% to 90%.
   - Old history, repeated examples, stale tool output: prune aggressively.
2. Delete whole lines, paragraphs, hunks or files. Never rewrite text token by token.
3. Trigger only when the prompt is long (about **8k to 10k tokens**) **and** redundancy is detectable.
4. If there is no redundancy, pass the prompt through unchanged. Short prompts get worse under compression.
5. Never recompute or rewrite a cached prefix. Compare against the uncompressed baseline in the same session.
6. Optional local compressor: use a small task-agnostic model (for example LLMLingua-2) only as a fallback for long redundant blocks, and keep a "do not compress" switch.

## When not to use

- The prompt is short or already dense.
- The content is code, exact commands, error traces or legal text where every token carries meaning.

## Evidence

- Removing the budget controller cost **5.46 EM**; random selection instead of budgeted selection cost **6.30 EM** (arXiv:2310.05736).
- Token-level pruning (Selective-Context) lost **33.1 points** at 20x compression (arXiv:2310.05736).
- LLMLingua lost **4.0 points** at only 2x on a short-prompt benchmark; the gain in the original paper came from removing redundant demonstrations (arXiv:2505.00019).
- Removing skill blocks raised pass rate in **8/11** cases and cut cost in **9/11**; adding blocks raised pass rate in **0/9** (arXiv:2604.09297).
- Removing the testing section of a context file cut cost by **20.9%** on CTX-bench with accuracy flat (arXiv:2602.11988).

## Metric

Prompt tokens, billed cost, and resolve rate. Report compressed and total tokens separately.
