# Security & Privacy

## Design commitments

- **No telemetry, no network calls.** The OpenCode plugin (`plugins/opencode/*.ts`) imports no
  network module and makes no request. The Python hooks do the same. CI guards this with
  `tests/test_privacy.py`.
- **No persisted usage logs by default.** Session counters are in memory only. Debug output
  (`OMNI_DEBUG=1`) goes to stderr and vanishes.
- **Stash is opt-in.** If you set `stash: true` / `OMNI_STASH=1`, full tool outputs are written
  locally under the user data directory with mode `0600` (directory `0700`) and TTL cleanup.
  Those files can contain sensitive data from your tool outputs; leave stash off if in doubt.
- **Fail-open runtime.** Any error in a hook leaves the original tool output or context
  untouched.
- **Installation is inspectable.** `install.sh` copies files and patches `opencode.json`
  idempotently with a backup; it does not `eval` downloaded content. Use `--ref <tag>` to pin
  a release.
- **Community submissions** are aggregate-only and validated by `benchmarks/community/check.py`
  for forbidden keys (prompts, code, paths, stdout/stderr) and secret/path patterns before CI
  accepts them.

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting on this repository (Security → Report a
vulnerability) or contact the maintainer directly. Do not open a public issue containing
exploit details, personal data or secrets.

We aim to acknowledge reports within a few days. Scope includes: data leakage from the plugin
or hooks, fails that are not fail-open, installer path issues, and bypasses of the community
privacy checker.
