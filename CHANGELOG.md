# Changelog

## v3.0.0 — 2026-12-26

**Cache Economics.** Built around the finding that cache reads dominate long-session bills.

### Added
- **Ingestion gate** (`plugins/opencode/ingest.ts`): deterministic per-tool trimming before
  output enters context; ANSI/CR cleanup, repeated-line collapse, error-line preservation,
  single-line character fallback (no minified-JSON bypass), opt-in local stash pointer.
- **Break-later** (`plugins/opencode/policy.ts`): model-aware break-even planner
  (`R* = S_after × (p_in − p_cache) / (D × p_cache)`), batched copy-on-write elision with
  frozen stub replay, cooldown, minimum cut size; only in `mode: "auto"`.
- **Compaction pre-elide** hook: old tool outputs are stubbed before native compaction.
- **Modes**: `compat` (v2 behavior), `safe` (default; ingestion + safe read cap),
  `auto` (safe + break-later).
- **Safe read cap**: explicit `read` limits are respected by default; `compat` restores the
  v2 hard cap.
- **Price snapshot** (`config.ts`, `benchmarks/prices.json`) for 5 Go models + `prices`/`OMNI_PRICES` override.
- **Cost-normalized benchmark harness** (`benchmarks/run_v3_bench.py`): reports USD list-price
  cost, tokens, correctness, tool calls, wall time; isolated HOMEs.
- **Community benchmark flow**: `benchmarks/community/{summarize.py,check.py,schema.json,TEMPLATE.md}`,
  `community/`, PR/issue templates, README "Call for benchmark results" section.
- **Tests + CI**: `tests/*.test.ts` (node:test), `tests/test_*.py` (unittest), privacy/no-network
  guards, GitHub Actions workflow.
- **Subskill 10 — Cache Economics**; updated 01, 02, 03, 04, 08 and SKILL/AGENTS for v3.
- New evidence in `references/papers.md` (cache economics, context cost, prior art).
- `SECURITY.md`, `CHANGELOG.md`, `install.sh` with `--ref`, backup, `--rollback`, idempotent config patch.

### Changed
- `hooks/observation_trimmer.py`: v3 trimmer parity with the TS implementation.
- `hooks/context_monitor.py`: default threshold 120000, file-size estimate (no full read).
- `install.sh`: backs up existing installs, pins with `--ref`, cleans config on `--uninstall`.
- README rewritten for v3 with Mermaid architecture/decision diagrams.

### Privacy
- **No telemetry** anywhere in runtime; in-memory counters only; stash disabled by default.
- Personal spend analysis stays outside the public repo (provider console export, run locally).

### Fixed (from v2 review)
- Single-line huge outputs are now trimmed.
- Defaults unified (thresholds, read window, doc claims).
- Reference count and tested-version inconsistencies corrected.
- Benchmark gap: tokens ≠ cost (historical v2 results recomputed at list price in README).

## v2.0.0 — 2026-12-05
- Reordered by measured impact; corrected unsupported claims; added OpenCode plugin, hooks,
  benchmarks (tokens only) and 41-paper evidence base.

## v1.1.0 — 2026-11
- Native OpenCode v2 support.

## v1.0.0 — 2026-11
- Initial release (Caveman/Punisher/Ponytail lineage).
