# 🧪 Community benchmark submission

Copy this checklist into your PR description and fill the blanks.

- **Contributor:** @<github-handle>
- **Model:** `<provider/model-id>` (e.g. `opencode-go/deepseek-v4.1-flash`)
- **OpenCode version:** `<opencode --version>`
- **OS:** `<uname -srm>`
- **Runs per task/arm:** `>= 3` (8 recommended)
- **Summary file:** `community/<handle>-<model>-<YYYY-MM-DD>.json`
- **Command used:**

```bash
python3 benchmarks/run_v3_bench.py 8
python3 benchmarks/community/summarize.py \
  --input benchmarks/_local/v3/results.jsonl \
  --out community/<handle>-<model>-<YYYY-MM-DD>.json \
  --contributor <handle>
python3 benchmarks/community/check.py community/<handle>-<model>-<YYYY-MM-DD>.json --markdown
```

## Privacy checklist

- [ ] The file was produced by `benchmarks/community/summarize.py` (aggregate only).
- [ ] No prompts, code, file paths, usernames, hostnames, API keys or console exports.
- [ ] `check.py` prints `OK`.
- [ ] I added one row to the **Community results** table in `README.md` using the `--markdown` output.
- [ ] I did not include `benchmarks/_local/` raw JSONL in this PR.

## What will be reviewed

- CI privacy/schema check passes.
- Enough runs (`reps >= 3`, ideally 8), both `base` and `v3` arms present.
- Correctness reported next to cost — never a savings number alone.
- Numbers are from the submitted command; feel free to paste `--markdown` output in a comment.

Maintainer note: no telemetry is collected. Your file contains only aggregate numbers
you chose to publish in this PR.
