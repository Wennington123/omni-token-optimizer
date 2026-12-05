# Subskill 06 — Output Budget

**Goal:** cut output tokens without cutting reasoning quality. Output is about **24.4%** of token spend in a coding agent, so this is a real but bounded lever.

## Rules

1. Set `max_tokens` by response type: short for status and summaries, larger for plans and reviews.
2. Remove preambles, restatements of the question, and summaries of work just completed.
3. Be concise in prose. Keep full chain-of-thought for mathematics, debugging and architecture decisions.
4. Preserve verbatim: code, commands, diffs, errors, file paths, identifiers and numbers.
5. Do not mix structured output with tool calling in the same step. Use two passes: tools first, schema on the final answer.
6. Never optimize output by deleting required code or test output.

## When not to use

- Mathematical reasoning, formal proofs, security analysis, or any task where a skipped step changes the result.
- The user explicitly asks for a detailed explanation.

## Evidence

- Concise chain-of-thought cut output length by **48.70%** and cost by **22.67%**; quality was flat overall, but GPT-3.5 lost **27.69%** on math (arXiv:2401.05618).
- Output was **24.4%** of tokens in a coding-agent study; input was **53.9%** and reasoning **21.6%** (arXiv:2601.14470).
- Structured output combined with tools drove tool invocation from **100% to 0%** in 7 of 7 open-weight configurations; a two-pass design restored tool calling at the cost of one extra round (arXiv:2606.25605).
- Compact output formats are not a free win: TOON scored **54.9% vs 88.9%** for JSON in one-shot generation (arXiv:2603.03306).

## Metric

Output tokens per task, cost per task, and task accuracy. Track math/debug separately.
