## What does this PR do?

- [ ] Bug fix (with a minimal fixture/test when possible)
- [ ] Documentation / evidence update
- [ ] **Community benchmark result** — use the dedicated template in
      `.github/PULL_REQUEST_TEMPLATE/benchmark.md` and read section 11 of the README
- [ ] Other:

## Checklist

- [ ] `node --test tests/*.test.ts` passes
- [ ] `python3 -m unittest discover -s tests -p 'test_*.py'` passes
- [ ] No prompts, code, paths, secrets, personal data or telemetry added
- [ ] Claims cite a source or measured run; no savings number without a paired A/B

## Benchmark submissions only

- Summary file added under `community/` and `python3 benchmarks/community/check.py <file>` prints `OK`
- One row added to the **Community results** table in `README.md`
- `reps >= 3` (8 recommended), same model in both arms, correctness reported next to cost
