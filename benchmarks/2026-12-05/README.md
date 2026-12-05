# Local benchmark — 2026-12-05

Small A/B test of the v2 skill against a no-skill baseline. It measures **tokens**, not billed dollars: the provider reported cost `0` for every run, so no price conclusion is possible.

## Setup

- OpenCode **2.4.5**, `opencode run --standalone --format json`.
- Model: `opencode-go/deepseek-v4.1-flash` for both arms.
- Isolated `HOME` for each arm:
  - `base`: empty config, no skill, no plugin.
  - `v2`: `instructions: [SKILL.md]` + `plugins: [omni-token-optimizer]`.
- Same prompt, same fixture, fresh directory per run.
- Tokens from `step_finish` events: `fresh input + cache read + output + reasoning`.
- Correctness checked after the run (answer content or test exit code).

## Tasks

| ID | Task | Correctness check | Runs per arm |
|---|---|---|---|
| `t1_truncate` | Run `seq 1 3000` exactly and report the last number | answer contains `3000` | 4 |
| `t2_terse` | Explain what a hash table is, no tools | contains “key” and “value” | 4 |
| `t3_fix` | Fix a bug in an 1,805-line `utils.py` and run `test_utils.py` | test exits `0` | 8 |

## Results (median total tokens)

| Task | Base | v2 | Delta | Correctness |
|---|---:|---:|---:|---|
| `t1_truncate` | 15,202 | 11,426 | **−24.8%** | 4/4 vs 4/4 |
| `t2_terse` | 5,505 | 6,078 | **+10.4%** | 4/4 vs 4/4 |
| `t3_fix` | 57,892 | 60,356 | **+4.3%** | 8/8 vs 8/8 |

### What the numbers mean

- **Truncation pays, but less than the raw output reduction suggests.** The runtime already capped `seq` at ~9,090 characters (2,003 lines). The trimmer reduced that to 324 characters, saving ~2.5k tokens, while the skill added ~625 prompt tokens. Net: −24.8%.
- **Short tasks lose.** The v2 prompt is ~625 tokens larger. Output fell 12.6% (552→482 median), not enough to offset the prompt. The suite is not a universal win; it needs a long session or a large tool output to amortize.
- **The 100-line rule was not reliably followed.** `t3_fix` v2 is bimodal:
  - 3/8 runs: **24.4k–24.6k** tokens (−58% vs base), 3 tool calls.
  - 5/8 runs: **60.3k–66.5k** tokens (same as base), 4–5 tool calls.
  A prompt-only policy is not enforcement. A read hook or a hard file-window limit is needed before claiming the −79.4% from the paper.

## Caveats

- n = 4 or 8 per arm; one model; synthetic tasks; one machine.
- Default sampling settings, not temperature 0. Run-to-run variance is visible in `t1` and `t3`.
- Cost = 0 in the provider account; only tokens are compared.
- These results do not validate the paper numbers. They test whether this implementation changes behavior.

## Raw data

- `results-t1-t2-4runs.jsonl` — 16 runs (4 per arm per task).
- `results-t3-8runs.jsonl` — 16 runs (8 per arm).
- Each line has task, arm, rep, token fields, tool calls, wall time and correctness.

## Reproduce

```bash
python3 benchmarks/run_benchmark.py 4
```

The script creates two isolated HOMEs under `benchmarks/_local/` (gitignored), generates the fixtures, runs OpenCode headless, and writes `benchmarks/_local/results.jsonl`. Set `OTO_BENCH_MODEL` to change the model.
