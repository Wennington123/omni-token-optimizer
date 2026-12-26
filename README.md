<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="omni-token-optimizer" width="220">
  </picture>
</p>

# Omni-Token Optimizer — v3 (Cache Economics)

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-1a7f37?style=flat-square"></a>
  <img alt="Version" src="https://img.shields.io/badge/version-3.0.0-1a7f37?style=flat-square">
  <img alt="No telemetry" src="https://img.shields.io/badge/telemetry-none-0ea5e9?style=flat-square">
  <img alt="OpenCode v2" src="https://img.shields.io/badge/OpenCode-v2-6366f1?style=flat-square">
  <a href="#11--call-for-benchmark-results"><img alt="PRs: benchmark results welcome" src="https://img.shields.io/badge/PRs-benchmark%20results%20welcome-f59e0b?style=flat-square"></a>
  <a href="https://ko-fi.com/wenningtondaquino"><img alt="Ko-fi" src="https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=kofi&logoColor=white"></a>
</p>

**Cache-aware token optimization for coding agents.** v3 is built around one measured fact:
the biggest line item in a long agent session is usually **re-reading the context that is
already there**. So the suite does two things — cut what *enters* the context at the source,
and cut what is *already there* only in rare, batched, break-even-checked steps.

It is **local-only by design**: no telemetry, no network calls, no analytics, no stored logs.
Your prompts, code and costs never leave your machine.

> **The short version**
> 1. **Ingestion gate (always on, cache-safe):** trim noisy tool output *before* it enters context.
> 2. **Prefix discipline:** never rewrite a cached prefix; keep the stable prompt static.
> 3. **Break-later (opt-in `auto`):** when a long session's cache-read bill pays for it, elide
>    old tool outputs in **one deterministic batch** — keep user text, recent evidence and media verbatim.
> 4. **Measure locally:** the harness reports **cost**, not only tokens. Nothing is uploaded.

## Table of Contents

1. [What's new in v3](#1-whats-new-in-v3)
2. [Where the money goes](#2-where-the-money-goes)
3. [Architecture (visual)](#3-architecture-visual)
4. [How the break-even works](#4-how-the-break-even-works)
5. [Modes, defaults and options](#5-modes-defaults-and-options)
6. [Privacy: no telemetry, no network](#6-privacy-no-telemetry-no-network)
7. [Installation](#7-installation)
8. [OpenCode integration](#8-opencode-integration)
9. [Other hosts (Claude Code / Command Code / custom)](#9-other-hosts)
10. [Benchmarks](#10-benchmarks)
11. [📊 Call for benchmark results](#11--call-for-benchmark-results)
12. [Evidence base](#12-evidence-base)
13. [Prior art and what is different](#13-prior-art-and-what-is-different)
14. [Repository layout](#14-repository-layout)
15. [Roadmap](#15-roadmap)
16. [Contributing, security, license](#16-contributing-security-license)

---

## 1. What's new in v3

| | v2 | **v3** |
|---|---|---|
| Main runtime lever | 120-line read cap + shell trim above 160 lines | **Ingestion gate** with per-tool deterministic trimmers + char fallback (single-line JSON), ANSI/CR cleanup, repeated-line collapse, error-line preservation |
| History edits | none | **Break-later** (opt-in `auto`): one deterministic batched elision, only when break-even pays |
| Compaction | host-native only | `compaction` hook pre-elides old tool outputs before the summarizer (deterministic, no LLM call) |
| Cache awareness | principles only | **Model-aware break-even** from a price snapshot (fresh/cache ratio, Go catalog) |
| Privacy | no telemetry | **still zero telemetry**; in-memory stats only; stash is opt-in, `0600`, TTL |
| Read cap | hard override (even explicit limits) | **respects explicit limits** in `safe`/`auto`; `compat` reproduces v2 |
| Benchmarks | tokens only | **cost-normalized** (list-price cost in USD) + tokens + correctness |
| Tests / CI | manual | `node --test` + Python `unittest` + GitHub Actions |
| Community | — | one-command anonymized summary + PR invitation |

**Upgrade safety.** v3 keeps the v2 file layout, skill/subskill paths and option names.
`mode: "compat"` restores v2's exact trimming and read-cap behavior. The installer backs up
the previous install and adds a `--rollback` option. Nothing in v3 touches your old reports,
sessions or provider data.

---

## 2. Where the money goes

Empirical studies of coding/long-horizon agents find that **tool output dominates context**
(70–80%), and that **cache reads dominate the bill** — not because caching is bad, but because
every turn re-sends the whole history at cache price:

- Orbyt Labs measured **78.1% of cost-weighted spend** in cache reads across 344 agent sessions
  (341k tokens re-read per turn on average).
- "Context Has a Price" (arXiv:2611.22238) shows that removing observations **every turn**
  under a 1/10-price cache can **increase cost by 38–116%**, because each rewrite invalidates the cached prefix.
- "Break Later or Never" (Research Square rs-11684582) finds **98–99% prefix reuse** in
  uncompacted trajectories; **batched** masking every few steps preserves 95–98% reuse while
  cutting context up to 50%, serving cost up to 18% and completion time up to 21%.

```mermaid
flowchart LR
  subgraph COST["What you pay for every request"]
    A["Fresh input<br/>(new tool output, user turn)"] --> P["Prompt of this turn"]
    B["Cached prefix re-read<br/>(all earlier turns)"] --> P
    C["Output + reasoning"] --> P
  end
  P --> BILL["Bill = fresh × p_in + cache × p_cache + out × p_out"]
  BILL --> L1["Lever 1: shrink what enters<br/>(ingestion gate)"]
  BILL --> L2["Lever 2: shrink what is already there<br/>(batched break-later, break-even gated)"]
  BILL --> L3["Lever 3: never rewrite the prefix<br/>(stability)"]
```

**What this means in practice**

| If your cache read is… | Because… | What v3 does |
|---|---|---|
| High because **tool outputs are huge** | they enter context once and are re-read on every later turn | **Ingestion gate**: trim before append → saving compounds over all remaining turns |
| High because **sessions are long and wide** | context grows to 100k+ tokens over hundreds of turns | **Break-later** in `auto` mode, only on models whose cache pricing makes the cut pay back |
| High because **the prefix broke** | dynamic system text or edits to sent history | **Prefix discipline** + stable replay of frozen stubs; never touches system prompt |

---

## 3. Architecture (visual)

```mermaid
flowchart TB
  TOOL["Tool output<br/>(shell, grep, webfetch, task…)"] --> GATE

  subgraph ING["1 · INGESTION GATE — tool.execute.after · always on · cache-safe"]
    GATE{"tool in trimTools?"} -->|yes| PROFILE["Per-tool profile<br/>head + error lines + tail<br/>ANSI/CR cleanup · repeat collapse"]
    PROFILE --> SINGLE{"huge single line?"}
    SINGLE -->|yes| CHAR["charWindow<br/>(no JSON bypass)"]
    SINGLE -->|no| MARK["elision marker"]
    CHAR --> MARK
    MARK --> STASH{"stash enabled?<br/>(opt-in, off by default)"}
    STASH -->|yes| FILE[("0600 file + pointer<br/>TTL cleanup")]
    STASH -->|no| KEEP["pointer omitted"]
    GATE -->|no| UNTOUCHED["untouched"]
  end

  FILE --> CTX["Outgoing context"]
  KEEP --> CTX
  UNTOUCHED --> CTX

  subgraph CTXHOOK["Before dispatch — session.hook('context')"]
    CTX --> CHECK{"mode = auto AND<br/>C ≥ threshold AND<br/>cooldown ok AND<br/>break-even R* ≤ budget?"}
    CHECK -->|no| STABLE["prefix stays byte-identical<br/>(100% cache reused)"]
    CHECK -->|yes| BATCH["one batched elision:<br/>old tool outputs → deterministic stub<br/>user / reasoning / media / last N results untouched"]
    BATCH --> FROZEN["frozen stub set replayed identically<br/>until next planned epoch"]
  end

  STABLE --> SEND["Model API request"]
  FROZEN --> SEND

  SEND -. "host native compaction" .-> COMP["session.hook('compaction')<br/>pre-elide old tool outputs before summarizer"]
```

**Decision flow for a history cut (`mode: auto`):**

```mermaid
flowchart TD
  A["Context C = system + tools + messages"] --> B{"C ≥ contextThreshold?"}
  B -->|no| NOCUT["No cut — keep prefix frozen"]
  B -->|yes| C{"Tool results since last cut ≥ cooldownTurns?"}
  C -->|no| NOCUT
  C -->|yes| D{"Model price known?"}
  D -->|no| NOCUT
  D -->|yes| E["Candidates = old tool-result texts<br/>(never user, reasoning, media, last N tool results)"]
  E --> F["D = Σ candidate tokens<br/>S_after = tokens after earliest candidate"]
  F --> G{"D ≥ minCutTokens?"}
  G -->|no| NOCUT
  G -->|yes| H["R* = S_after × (p_in − p_cache) / (D × p_cache)"]
  H --> I{"R* ≤ breakEvenMaxTurns?"}
  I -->|no| NOCUT
  I -->|yes| CUT["ONE batch: stub all candidates<br/>store ids in memory only<br/>replay byte-identically next turns"]
```

---

## 4. How the break-even works

A cached prefix is cheap to **read**, expensive to **rebuild**. Eliding `D` tokens that sit
somewhere in the middle of a context of `C` tokens leaves `S_after` tokens after the cut that
must be re-prefilled at fresh-input price. The cut pays for itself after:

```
R* = (S_after / D) × (p_in − p_cache) / p_cache
```

`R*` is the number of future turns needed to break even. If the session ends before that, the
cut **loses** money. That is why `auto` only cuts when `R* ≤ breakEvenMaxTurns` (default 20).

Snapshot of the OpenCode Go catalog used by `plugins/opencode/config.ts` (2026-12):

| Model | p_in / 1M | p_cache / 1M | Ratio | R* for a 50/50 cut | Break-even intuition |
|---|---:|---:|---:|---:|---|
| DeepSeek V4.1 Flash | $0.15 | $0.003 | **50×** | ~49 turns | breaking cache is expensive; cut rarely |
| Kimi K3.1 Pro | $2.00 | $0.20 | 10× | ~9 turns | cut in long sessions |
| GLM-5.3 | $1.40 | $0.26 | 5.4× | ~4.4 turns | cut earlier |
| LongCat-2.5 | $0.30 | $0.006 | 50× | ~49 turns | like DeepSeek |
| GPT-6 Luna | $0.10 | $0.01 | 10× | ~9 turns | short/subagent calls |

Other models are **never auto-cut** unless you add them through `options.prices` / `OMNI_PRICES`.
Normalized Go price (`price × 60 / limit`) does not change the ratio — scratch/allowance math is equivalent.

---

## 5. Modes, defaults and options

| Mode | What it does | History rewrite | Read cap | Compaction pre-elide |
|---|---|---|---|---|
| `compat` | v2 behavior exactly | no | hard: even explicit > 120 lines capped | no |
| **`safe` (default)** | ingestion gate + safe read cap | **no** | only when no explicit `limit` is passed | yes |
| `auto` | safe + break-later batched cuts | **yes**, break-even gated, in memory only | only when no explicit `limit` | yes |

Set mode with `"mode": "safe"` in the plugin options, or `OMNI_MODE=auto`.

### Plugin options (OpenCode)

| Option | Env | Default (`safe`) | Notes |
|---|---|---|---|
| `mode` | `OMNI_MODE` | `safe` | `compat` / `safe` / `auto` |
| `debug` | `OMNI_DEBUG=1` | `false` | prints to stderr only; no files |
| `readWindow` | `OMNI_READ_WINDOW` | `120` | `0` disables the read cap |
| `respectExplicitReadLimit` | — | `true` | `compat` sets `false` |
| `trimTools` | `OMNI_TRIM_TOOLS` | `shell,webfetch,task` | `compat`: `shell` only |
| `trimMaxChars` | `OMNI_TRIM_MAX_CHARS` | `6000` | char budget |
| `trimMaxLines` | `OMNI_TRIM_MAX_LINES` | `160` | line budget |
| `trimProfiles` | — | per-tool | `{ "shell": { "maxChars": 4000, "maxLines": 120, ... } }` |
| `contextThreshold` | `OMNI_TOKEN_THRESHOLD` | `120000` | context notice / auto-cut threshold |
| `contextRewarnRatio` / `contextRewarnMs` | — | `1.25` / `120000` | debug notice frequency |
| `stash` | `OMNI_STASH=1` | `false` | opt-in local full-output copies |
| `stashDir` | `OMNI_STASH_DIR` | `$XDG_DATA_HOME/opencode/omni/stash` | created `0700`, files `0600` |
| `stashTtlHours` | `OMNI_STASH_TTL_HOURS` | `24` | old files cleaned on init |
| `breakLater.keepRecentToolResults` | `minConfig` option | `8` | recent results never stubbed |
| `breakLater.cooldownTurns` | — | `8` | tool results since last cut |
| `breakLater.minCutTokens` | — | `1000` | ignore tiny cuts |
| `breakLater.breakEvenMaxTurns` | — | `20` | R* ceiling |
| `breakLater.compactionElide` | — | `true` | pre-elide before native compaction |
| `prices` | `OMNI_PRICES` (JSON) | snapshot | add your models/provider prices |

**What is never touched:** user messages, system prompt, assistant text, reasoning, media
attachments, the tool-call/result pairing, the last N tool results, and any text currently
under edit. Failures are fail-open (the original content is used).

---

## 6. Privacy: no telemetry, no network

This is a public skill; your prompts and costs are your data. v3 is built so it cannot leak them:

| Data | Default behavior |
|---|---|
| Prompts, code, tool outputs | stay in memory; trimmed result only goes back to your agent host as it would anyway |
| Full tool output copies | **not stored** unless `stash: true`; then local, `0600`, TTL, never sent |
| Session statistics | **in memory only** (`trims`, chars saved, `cuts`, tokens cut); discarded at unload |
| Logs | only `OMNI_DEBUG=1` to local stderr; no JSONL, no files |
| Network | plugin imports no network module and makes no requests; verified by tests/CI |
| Analysis | how much you spent is derived from the **provider console** you already have, personally and locally — there is no client-side telemetry to enable |

If you want a personal cost analysis, export the official console data (for example the
OpenCode Go console's request logs and daily rollup) and run your own local script; keep it
outside this repository. The public repo only ships synthetic fixtures and opt-in aggregate
community summaries.

---

## 7. Installation

**One line** (Linux / macOS):

```bash
curl -fsSL https://raw.githubusercontent.com/Wennington123/omni-token-optimizer/main/install.sh | bash
```

**Pinned to a release** (recommended; reproducible):

```bash
curl -fsSL https://raw.githubusercontent.com/Wennington123/omni-token-optimizer/main/install.sh | bash -s -- --ref v3.0.0
```

Options: `--dir DIR` (skills root), `--ref REF` (tag/branch/commit), `--uninstall`,
`--rollback` (restore the previous plugin/skill backup), `-h`.

The installer copies the skill, subskills, hooks and (when `~/.config/opencode` exists) the
OpenCode plugin. If `python3` is available it idempotently adds the plugin path to
`~/.config/opencode/opencode.json`, backing up the file first. Existing installations are
saved to `~/.local/share/opencode/omni/backup-<timestamp>/` before being replaced.

### Manual installation

```bash
git clone --depth 1 --branch v3.0.0 https://github.com/Wennington123/omni-token-optimizer.git
mkdir -p ~/.config/opencode/skills/omni-token-optimizer ~/.config/opencode/plugins
cp -r omni-token-optimizer/{SKILL.md,AGENTS.md,subskills,hooks,references} ~/.config/opencode/skills/omni-token-optimizer/
cp -r omni-token-optimizer/plugins/opencode ~/.config/opencode/plugins/omni-token-optimizer
chmod +x ~/.config/opencode/skills/omni-token-optimizer/hooks/*.py
```

In `~/.config/opencode/opencode.json`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "plugins": ["/home/YOUR_USER/.config/opencode/plugins/omni-token-optimizer"]
}
```

The skill is auto-discovered; add `"instructions": [".../SKILL.md"]` only if you want the
rules always-on (+~600 prompt tokens per request). **v3 defaults to safe mode.** To try the
experimental batched breaker, pass options through your plugin entry (see
[OpenCode v2 plugin options](https://opencode.ai/v2/docs/build/plugins)) or set `OMNI_MODE=auto`.

---

## 8. OpenCode integration

Tested with OpenCode v2.6.x.

| Hook | Subskill | What it does | Cache-safe? |
|---|---|---|---|
| `tool.execute.before` | 04 | caps `read` at 120 lines **only when no explicit limit was given** (safe/auto) | yes |
| `tool.execute.after` | 02 | ingestion gate: per-tool deterministic trim, ANSI/CR cleanup, repeats collapse, single-line char fallback, optional stash pointer | **yes** (trim before append) |
| `session.hook("context")` | 01/03 | debug notice + `auto` break-later batched elision (copy-on-write, stable replay) | batched only, gated |
| `session.hook("compaction")` | 03/05 | pre-elides old tool outputs before native compaction | deterministic, no LLM call |

**Why `safe` is the default:** it only shrinks what enters the context, so every existing
cached prefix stays intact. `auto` is for long sessions on models where the break-even math is
favorable; it is experimental until the long-session A/B lands (see roadmap). The frozen stub
recipe is replayed identically each turn so the cache hit is restored immediately after a cut.

**Verification**

```bash
OMNI_DEBUG=1 opencode ... # stderr shows trims, tokens saved, cuts and break-even
node --test tests/*.test.ts
python3 -m unittest discover -s tests -p 'test_*.py'
```

---

## 9. Other hosts

- **Claude Code / Command Code:** the skill (`SKILL.md` + `subskills/`) is auto-discovered.
  `context_monitor.py` speaks the JSON hook protocol (default threshold 120000; set
  `OMNI_TOKEN_THRESHOLD`) and emits a compaction notice. `observation_trimmer.py` works as a
  stdin→stdout filter for custom agents. Claude Code's `PostToolUse` hook can replace tool
  output (`updatedToolOutput`); a native adapter is on the v3.1 roadmap.
- **Cursor / VS Code agents:** add `AGENTS.md` to rules.
- **Custom Python agents:** wire `observation_trimmer.py` into your tool-result handler and
  `context_monitor.py` into the session loop. Neither collects or sends data.

---

## 10. Benchmarks

### v3 harness — cost, not just tokens

```bash
python3 benchmarks/run_v3_bench.py 4            # base vs v3, tasks: t1/t2/t3
```

The harness uses isolated HOMEs, the same model for both arms, and reports per-run
`fresh_input`, `cache_read`, `cache_write`, `output`, `reasoning`, **USD cost** (from
`benchmarks/prices.json` or `--price-*`), tool calls, wall time and correctness. Provider
reporting of `cost = 0` no longer hides the bill: cost is computed from the price table.

### Historical v2 results (tokens only, archived)

| Task | Base (median tokens) | v2 (median tokens) | Delta | Correctness |
|---|---:|---:|---:|---|
| `t1_truncate` — `seq 1 3000` | 15,202 | 11,426 | −24.8% | 4/4 vs 4/4 |
| `t2_terse` — short explanation | 5,505 | 6,078 | +10.4% | 4/4 vs 4/4 |
| `t3_fix` — 1,805-line file bug | 60,332 | 51,373 | −14.8% | 8/8 vs 8/8 |

Recomputed at DeepSeek V4.1 Flash list prices (fresh $0.15 / cache $0.003 / out $0.60 per 1M),
the same raw runs show cost deltas of **−48%** (`t1`), **+8%** (`t2`) and **−49%** (`t3`) —
because the token metric counts cached reads 1:1 while they cost ~1/50. This is why v3 reports
cost. Raw data and caveats live in [`benchmarks/2026-12-05/`](benchmarks/2026-12-05/README.md)
and [`benchmarks/2026-12-10/`](benchmarks/2026-12-10/README.md).

### Acceptance targets for v3 (to be validated by community + author runs)

- Short one-shot tasks: cost delta within **±3%** of base.
- Long multi-turn sessions on high-cache-price models (Kimi/GLM): **−10% to −25% cost**
  with quality delta within the confidence interval (no more than −2 p.p.).
- Cache hit ≥ **95%** on requests without a planned cut.
- No request with an unplanned prefix change.

---

## 11. 📊 Call for benchmark results

**We only publish numbers we can reproduce — and we can only reproduce what you share.**
Run the harness on your machine and open a PR with the anonymized summary. Your row goes into
the table below.

### Step by step

```bash
# 1. Run the A/B locally (writes only below benchmarks/_local/, gitignored)
python3 benchmarks/run_v3_bench.py 8

# 2. Build a privacy-safe aggregate summary (strips prompts/code/paths/keys)
python3 benchmarks/community/summarize.py \
  --input benchmarks/_local/v3/results.jsonl \
  --out community/<your-handle>-<model>-<YYYY-MM-DD>.json \
  --contributor <your-handle>

# 3. Validate (same check CI runs) and print your README row
python3 benchmarks/community/check.py community/<your-file>.json --markdown
```

4. Copy [`benchmarks/community/TEMPLATE.md`](benchmarks/community/TEMPLATE.md) into your PR
   description, fill the blanks and tick the privacy checklist.
5. Add **one row** to the table below and open the PR.

### Rules

- **≥ 3 runs** per task/arm (8 recommended for tight confidence intervals); same model for both arms.
- State OpenCode version, model ID, OS and `reps`.
- Report **correctness next to cost** — never one savings number alone.
- Synthetic/repo-free tasks only. **No prompts, code, paths, usernames, hostnames, API keys
  or provider console exports** in the PR.
- `benchmarks/community/check.py` must print `OK`; CI re-runs it. Rejected if any forbidden
  pattern or banned field appears.
- By submitting you agree your aggregate numbers appear in this README under the MIT license
  / CC-BY-4.0 for the table.

### Community results

Rows are added only via PR after `check.py` passes. `Δ cost` is `v3` vs `base` (negative = cheaper).

| Date | Contributor | Model | OpenCode | Tasks (reps) | base cost | v3 cost | Δ cost | Δ tokens | Correctness (v3 / base) | File |
|---|---|---|---|---|---|---:|---:|---:|---:|---|---|
| _waiting for the first run — yours?_ | | | | | | | | | | |

> **Why contribute?** Your machine, model and workload are different from ours. A handful of
> independent runs across models is the only honest way to publish a general savings claim —
> the repo's rule since day one.

---

## 12. Evidence base

The suite is based on a review of **41 papers** plus new v3 evidence. Every quantitative
claim maps to a public source; the full bibliography is in
[`references/papers.md`](references/papers.md).

| Claim | Source |
|---|---|
| Cache read = ~78% of cost-weighted agent spend; ~341k tokens re-read/turn | Orbyt Labs field note (2026-09) |
| Removing context every step can raise cost **+38–116%** under 1/10-price cache | arXiv:2611.22238 *Context Has a Price* |
| Batched masking preserves 95–98% prefix reuse: context −50%, cost −18%, time −21% | *Break Later or Never* (Research Square rs-11684582) |
| 98–99% prefix reuse in uncompacted coding trajectories | same |
| History stabilizer batches rewrites: −40% prefill, no quality change | arXiv:2612.11419 *Residency Is Not Enough* |
| Prompt caching saves 41–80% input cost; 90% of cache bugs are silent | arXiv:2601.06007, arXiv:2610.34817 |
| Observation masking beats LLM summarization on cost | arXiv:2508.21433; last-5: arXiv:2405.15793 |
| Compaction at task boundaries: +9.2 pp; pinning commitments +21 pp | arXiv:2610.02163, arXiv:2610.20116 |
| Mechanical extraction retains 79.1% recurring details vs ≤16% for LLM summaries | arXiv:2610.31710 *Compact-Bench* |
| Truncation-only compaction: −50% cost, quality kept | arXiv:2609.26779 *CliffCompaction* |
| Rule-based elision before LLM summarization is the strongest harness strategy | arXiv:2609.20804 |
| Ingestion-aware compaction + lifecycle eviction: −56% to −87% cost | TokenPilot (EMNLP 2026 findings) |
| Literal code −79.4% tokens; skill blocks can hurt (8/11 vs 0/9) | arXiv:2607.09691, arXiv:2604.09297 |
| Agentic decisions on when to organize context: −19% (128K), −41% (272K) | arXiv:2612.27532 *Penro Loop* |
| Cache-aware compression must be query-agnostic + stable | arXiv:2607.15516 *CAPC* |
| Rewriting source: −45.3% code tokens, 715/715 frozen checks | arXiv:2612.10354 *Nanolize* |

### What we no longer claim (kept from v2)

v2 replaced earlier unsourced claims (wrong paper titles, additive projections, repository
percentage claims). We keep that table and its discipline: **no number without a source, no
savings claim without a paired A/B.** v3 additionally removes the old "savings projection"
framing entirely: the README reports cost deltas only from measured runs.

---

## 13. Prior art and what is different

The OpenCode v2 ecosystem already has strong context plugins. We borrow ideas and cite them:

| Project | Idea we respect | What v3 does differently |
|---|---|---|
| [`opencode-live-compact`](https://github.com/Haoming9527/opencode-live-compact) | local cuts with exact archived originals; Aider-150 cost −14.3% | **break-even gated cuts by model price**; no persistent rewrite in default mode; deterministic stubs |
| [`opencode-cache-compact`](https://github.com/lennartschoch/opencode-cache-compact) | summarize by appending, then cut outgoing context | fully deterministic (no extra summarizer call); ingestion gate first |
| [`opencode-smart-compact`](https://github.com/mokhtarabadi/opencode-smart-compact) | per-turn summaries + retrievable pruning + dedupe | deterministic-only default; opt-in stash instead of always-on retrieval |
| [`opencode-dcp`](https://github.com/artempavlov/opencode-dcp) | outbound-only transforms; model-driven pruning | no LLM calls in the runtime; price-based policy |
| [`opencode-context-optimisations`](https://github.com/StrangeSid/opencode-context-optimisations) | cache-aware, reversible, watermark gates | simpler, zero-dependency, privacy-first |
| Claude Code hooks: `ctx-diet`, `tokenslim`, `trimhook`, `token-saver`, `tokenbrake` | deterministic tool-output trimming, head/tail/error extraction | shared TS + Python trimmer for OpenCode/host hooks; cost-normalized harness |
| `nanolize` (arXiv:2612.10354) | shrink the **stock** (repo code) as well as the flow | v3 is flow-only; stock guidance stays in subskill 04 and the stock×flow benchmark |

**Our angle:** the only suite in this list that (1) makes the cache break-even calculation
from real provider prices a first-class runtime decision, (2) defaults to **no history rewrite**
and **no telemetry**, and (3) ships a **cost-normalized** A/B harness plus an anonymous PR
channel for external results.

---

## 14. Repository layout

```text
omni-token-optimizer/
├── SKILL.md / AGENTS.md          # behavior rules (skill auto-discovered)
├── subskills/01..10              # evidence-backed subskills (07→10 = v3 additions)
├── hooks/
│   ├── observation_trimmer.py    # stdin→stdout deterministic trimmer (custom agents)
│   └── context_monitor.py        # JSON hook protocol; threshold notice
├── plugins/opencode/
│   ├── index.ts                  # hook wiring (read cap, ingest, context, compaction)
│   ├── config.ts                 # single source of defaults + price snapshot
│   ├── trim.ts                   # deterministic trimmers + estimator
│   ├── ingest.ts                 # ingestion gate (profiles + optional stash)
│   ├── policy.ts                 # break-even, stubs, break-later planner
│   └── stash.ts                  # opt-in local copies (0600, TTL)
├── benchmarks/
│   ├── run_v3_bench.py           # base vs v3 cost-normalized harness
│   ├── prices.json               # price snapshot (Go catalog, 2026-12)
│   ├── community/{summarize.py,check.py,schema.json,TEMPLATE.md}
│   └── 2026-12-05/, 2026-12-10/  # archived v2 harness results
├── community/                    # aggregate community summaries (PRs)
├── tests/                        # node --test + python unittest
├── install.sh                    # pinned, backed-up, idempotent installer
└── .github/workflows/ci.yml      # tests + privacy/no-network checks
```

---

## 15. Roadmap

| Version | Item | Status |
|---|---|---|
| v3.0 | Ingestion gate, safe default, break-later `auto`, compaction pre-elide, cost harness, community PR flow | **now** |
| v3.1 | Long-session A/B (Aider-150 / Web-Bench style) with v3 numbers in README | next |
| v3.1 | Claude Code native `PostToolUse` adapter (`updatedToolOutput`) | planned |
| v3.2 | Optional recall command for stash; per-project thresholds; stats summary | planned |
| v3.2 | Subagent isolation guidance with measured break-even | research |

---

## 16. Contributing, security, license

- Issues and PRs are welcome — especially **benchmark results** (section 11), bug reports with
  a minimal fixture, and evidence updates with a link and a claim.
- Security: please report anything that could leak local data or break fail-open behavior in
  a private advisory. See [`SECURITY.md`](SECURITY.md).
- License: MIT (community benchmark summaries CC-BY-4.0). See [`LICENSE`](LICENSE) and
  [`CHANGELOG.md`](CHANGELOG.md).
