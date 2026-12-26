# Community benchmark submission template

Copy this checklist into your PR description and fill the blanks.

- **Contributor:** @<github-handle>
- **Model:** `<provider/model-id>` (e.g. `opencode-go/deepseek-v4.1-flash`)
- **OpenCode version:** `<opencode --version>`
- **OS:** `<uname -srm>`
- **Runs per task/arm:** `>= 3` (8 recommended)
- **Summary file:** `community/<handle>-<model>-<YYYY-MM-DD>.json`
- **Command used:** `python3 benchmarks/run_v3_bench.py 8 && python3 benchmarks/community/summarize.py ...`

## Privacy checklist

- [ ] The file was produced by `benchmarks/community/summarize.py` (aggregate only).
- [ ] No prompts, code, file paths, usernames, hostnames, API keys or console exports.
- [ ] `python3 benchmarks/community/check.py community/<file>.json` prints `OK`.
- [ ] I added one row to the Community results table in `README.md`.

## What will be reviewed

- Schema and privacy check pass in CI.
- Enough runs (`reps >= 3`, ideally 8) and both `base` and `v3` arms present.
- Correctness reported next to cost — never a savings number alone.

Maintainer note: no telemetry is collected. Your file contains only aggregate numbers
you chose to publish in this PR.
