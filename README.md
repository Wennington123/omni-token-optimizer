<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="omni-token-optimizer" width="220">
  </picture>
</p>

# Omni-Token Optimizer Suite

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-1a7f37?style=flat-square"></a>
  <img alt="Release" src="https://img.shields.io/github/v/release/Wennington123/omni-token-optimizer?style=flat-square&color=1a7f37&v=2">
  <img alt="Python" src="https://img.shields.io/badge/python-3.8%2B-1a7f37?style=flat-square&logo=python&logoColor=white">
  <a href="https://ko-fi.com/wenningtondaquino"><img alt="Ko-fi" src="https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=kofi&logoColor=white"></a>
  <a href="#8-installation"><img alt="Install" src="https://img.shields.io/badge/install-curl_%7C_bash-3fb950?style=flat-square&logo=gnu-bash&logoColor=white"></a>
</p>

**Evidence-based token optimization for coding agents.** The suite is ordered by measured impact, not by intuition: prompt-cache discipline first, observation masking second, compaction third. Every savings claim cites a paper listed in [references/papers.md](references/papers.md).

This is **v2**. It is based on a review of **41 papers (2023–2026)**, converted to Markdown and read in full. The review corrected several claims from v1. The old claims and their replacements are listed in [What we no longer claim](#5-what-we-no-longer-claim).

**Lineage.** v1 combined three community projects: **Caveman** (terse output), **Punisher Mode** (autonomy) and **Ponytail** (YAGNI). v2 keeps those behavioral rules where they remain useful, but no longer presents their repository percentages as scientific evidence.

> **The short version:** the largest measured saving is not prompt compression. It is **not breaking the prompt cache**. Compression that rewrites a cached prefix can cost more than it saves.

## Quick Start

```bash
curl -fsSL https://raw.githubusercontent.com/Wennington123/omni-token-optimizer/main/install.sh | bash
```

Restart your agent session. The skill loads automatically. For a manual install, see [Installation](#8-installation).

## Table of Contents

1. [What changed in v2](#1-what-changed-in-v2)
2. [Where tokens actually go](#2-where-tokens-actually-go)
3. [The new order](#3-the-new-order)
4. [Layer by layer](#4-layer-by-layer)
5. [What we no longer claim](#5-what-we-no-longer-claim)
6. [Measured vs projected](#6-measured-vs-projected)
7. [Architecture](#7-architecture)
8. [Installation](#8-installation)
9. [OpenCode integration](#9-opencode-integration)
10. [Benchmark roadmap](#10-benchmark-roadmap)
11. [Local benchmark](#11-local-benchmark)
12. [References](#12-references)

---

## 1. What changed in v2

- **Order reversed.** v1 started with compression. v2 starts with cache discipline, then masks old observations, then compacts at task boundaries.
- **Four new layers.** Cache discipline, minimal code context, experience memory, and telemetry.
- **Claims corrected.** All six paper titles in v1 were wrong. Two numbers were wrong or misattributed. Three claims had no support in the cited text.
- **Projections removed.** The old “−58.5% per session” is gone from the headline. It was an additive projection, not a measurement. The benchmark to replace it is in the [roadmap](#10-benchmark-roadmap).
- **Behavior changed.** The OpenCode context hook no longer writes into the system prompt. A dynamic system message breaks the prefix cache.
- **First local measurement.** A/B on 2026-12-05: −24.8% tokens on a large tool output, +10.4% on a short task, and −14.8% on a large-file fix after the read hook. Details in [§11](#11-local-benchmark).

## 2. Where tokens actually go

| Finding | Number | Source |
|---|---|---|
| Tool output dominates a coding session | **70–80%** of context | arXiv:2603.05344 |
| Code review is the cost center, not coding | **59.4%** of tokens vs 8.6% for coding and 2.4% for design | arXiv:2601.14470 |
| Input dominates spend | **53.9%** input, 24.4% output, 21.6% reasoning | arXiv:2601.14470 |
| Repository context files add cost without accuracy | **+20%** cost, **+22%** reasoning tokens, no accuracy gain | arXiv:2602.11988 |
| A cache read costs about one tenth of an input token | ~**1/10** of input price | arXiv:2610.34817 |

The practical consequence: optimizing the system prompt is a small lever. Tool observations, cache reuse and review loops are the large ones.

### The stock, not just the flow

Every layer in this suite optimizes the **flow**: what enters the prompt each session. One paper in the corpus attacks the **stock** — the code the agent reads. Nanolize rewrites a repository from scratch against behavior checks frozen on the original: **−45.3%** source+config tokens across 9 repositories (**715/715** checks), **−58.8%** across 14 repositories in 7 languages (**603/603** checks), and agents on the rewrite spent **36.5% fewer tokens** on understanding tasks and **35.1% fewer** on end-to-end execution (arXiv:2612.10354). The suite and nanolize multiply rather than compete: smaller code makes every future read cheaper before any masking or compaction rule applies.

Caveats: the paper is days old with no independent replication; the downstream numbers were measured on Detectron2 only; feature-selected reductions include dropped features; and rewriting a dependency you do not own forks it away from upstream. Treat it as an upstream option for repositories you own and work on repeatedly — not as a session rule. No new layer was added for it.

## 3. The new order

```mermaid
flowchart LR
  A[01 Cache discipline] --> B[02 Observation masking]
  B --> C[03 Task-boundary compaction]
  C --> D[04 Minimal code context]
  D --> E[05 Context pruning]
  E --> F[06 Output budget]
  F --> G[07 Experience memory]
  G --> H[08 Telemetry]
  H --> I[09 Lazy execution]
```

| # | Layer | Question it answers | Core rule | Strongest evidence |
|---|---|---|---|---|
| 01 | [Cache discipline](subskills/01-cache-discipline.md) | Is the prefix stable? | Freeze system and tools; volatile values last | −41% to −80% input cost (arXiv:2601.06007); +75% when the prefix is rebuilt (arXiv:2610.34817) |
| 02 | [Observation masking](subskills/02-observation-masking.md) | What can leave the context? | Last 5 observations verbatim; stub the rest | −50.9% to −57.1% cost (arXiv:2508.21433); 18.0% vs 15.0% (arXiv:2405.15793) |
| 03 | [Task-boundary compaction](subskills/03-task-boundary-compaction.md) | When should history shrink? | Compact when a stage closes; pin intent | +9.2 pp vs fixed threshold (arXiv:2610.02163); +21 pp commitments (arXiv:2610.20116) |
| 04 | [Minimal code context](subskills/04-minimal-code-context.md) | What code does the model need? | Literal code, ~100 lines, keep/drop | −79.4% tokens per resolve (arXiv:2607.09691) |
| 05 | [Context pruning](subskills/05-context-pruning.md) | What can be deleted? | Whole segments, only when long and redundant | −5.46 EM without budget control (arXiv:2310.05736) |
| 06 | [Output budget](subskills/06-output-budget.md) | How much should the model say? | Terse prose, full reasoning for math/debug | −22.67% cost (arXiv:2401.05618) |
| 07 | [Experience memory](subskills/07-experience-memory.md) | What should survive the session? | Failures and root causes, with expiry | 21/24 vs 6/24 root causes (arXiv:2610.36153) |
| 08 | [Telemetry](subskills/08-telemetry.md) | Did it actually save money? | Billed cost, cache, steps, retries | 0.6x tokens ≠ 0.6x cost (arXiv:2609.32961) |
| 09 | [Lazy execution](subskills/09-lazy-execution.md) | How small should the change be? | YAGNI and surgical diffs | Engineering heuristic; labeled as such |

## 4. Layer by layer

### 01 — Cache discipline

**Rules**
- Freeze the system prompt, tool definitions and skill text at the top of the prompt.
- Put timestamps, UUIDs, counters, `pwd` and `git status` in the last message, never in the prefix.
- Serialize deterministically; keep the tool set fixed for the session.
- Never rewrite, reorder or summarize history that was already sent.
- Log `cache_read` and `cache_write` per call.

**Evidence**
- Rebuilding the prefix every turn raised cost by **75%** in a real agent case. **108/120 (90%)** of cache mis-integrations produced no error and correct output; only billing telemetry found them (arXiv:2610.34817).
- Correct prompt caching saved **41% to 80%** of input cost (arXiv:2601.06007).
- Derived: a broken prefix costs about **5x** on prefix spend. A compression must remove **more than 80%** of the input to break even against that loss.

### 02 — Observation masking

**Rules**
- Keep the last **five** observations verbatim.
- Replace older observations with one line: `[obs 12 | shell | exit=1 | 3 errors | src/api.ts]` plus a pointer to the full artifact.
- Compress the new observation **before appending it**. Never rewrite observations already sent.
- Preserve exit codes, stderr, stack traces, paths, line numbers and diff hunks.
- Never mask the tool that is central to the current task (edit, test, build).
- Read files in windows of about **100 lines**.

**Evidence**
- Masking cut cost per instance by **50.9% to 57.1%**, with equal or better solve rate in 4 of 5 configurations; LLM summarization never beat it consistently (arXiv:2508.21433).
- Keeping the last five observations scored **18.0% vs 15.0%** with full history (arXiv:2405.15793).
- Compressing only the new observation cut total tokens by **33.0%** and raised PASS@1 by **2.0 pp**, without more steps (arXiv:2607.02911).
- Aggressive compression can backfire: LLMLingua-2 added **+111%** steps, and recurrent summarization cut correct termination from **60.6% to 37.3%** (arXiv:2607.02911, arXiv:2608.06503).

### 03 — Task-boundary compaction

**Rules**
- Compact when a stage closes: root cause located, bug reproduced, plan approved, tests pass.
- Require two lines before compaction: `STAGE CLOSED:` and `EVIDENCE IN USE:`.
- Keep a `PINNED` block verbatim: user messages, constraints, commitments, reversed decisions. Cap at about 25% of the window.
- Summarize tool output and dead hypotheses. Never rewrite the user's prose.
- End with `STATE:` and `NEXT ACTION:`.
- Use the host's native compaction. Do not reimplement it in the prompt.

**Evidence**
- Fixed-threshold compaction scored **1.6 pp below** full history. Progress-triggered compaction scored **39.6% vs 30.4%** (+9.2 pp) (arXiv:2610.02163).
- Pinning commitments raised retention from **53.1% to 74.1%** (+21 pp); pinned facts rose from **75.3% to 97.8%** (arXiv:2610.20116).
- Compression can raise retrieval by **+41 calls** while completion looks unchanged; the hidden cost appears before the quality drop (arXiv:2608.16370).

### 04 — Minimal code context

**Rules**
- Locate the edit site with search, AST or a repository map.
- Pass code **literally**. Never replace source with a prose summary.
- Read about **100 lines** around the target.
- Prefer keep/drop selection; drop what the next command does not reference.
- Expose skill and tool metadata first; load the full body only on use.

**Evidence**
- Keep/drop used **19,300 vs 93,700 tokens per resolve (−79.4%)**, with 25/70 vs 19/70 resolved (arXiv:2607.09691).
- Prose summaries answered **4/45** behavioral questions; source code answered **27/45** (arXiv:2607.09691).
- A 100-line window solved **18.0%**; whole file solved **12.7%** (arXiv:2405.15793).

### 05 — Context pruning

**Rules**
- Keep the system prompt and the latest user message nearly intact (about 85–90%).
- Delete whole segments: lines, paragraphs, hunks or files. Never prune tokens inside a sentence.
- Trigger only when the prompt is long (about 8k–10k tokens) **and** redundancy is detectable.
- If the prompt is short or dense, pass it through unchanged.
- Never rewrite a cached prefix.

**Evidence**
- Removing the budget controller cost **5.46 EM**; random selection cost **6.30 EM** (arXiv:2310.05736).
- Token-level pruning lost **33.1 points** at 20x (arXiv:2310.05736).
- LLMLingua lost **4.0 points** at 2x on a short-prompt benchmark; the original gain came from removing redundant demonstrations (arXiv:2505.00019).
- Removing skill blocks raised pass rate in **8/11** cases and cut cost in **9/11**; adding blocks raised pass rate in **0/9** (arXiv:2604.09297).

### 06 — Output budget

**Rules**
- Set `max_tokens` by response type.
- Remove preambles, restatements and summaries of work just finished.
- Keep full reasoning for math, debugging and architecture.
- Preserve code, commands, diffs, errors, paths and identifiers.
- Never combine structured output with tool calling in the same step. Use two passes.

**Evidence**
- Concise chain-of-thought cut output by **48.70%** and cost by **22.67%**; math on GPT-3.5 lost **27.69%** (arXiv:2401.05618).
- Output is **24.4%** of token spend in a coding-agent study (arXiv:2601.14470).
- Schema plus tools in one step drove tool invocation from **100% to 0%** in 7 of 7 configurations; two-pass restored it (arXiv:2606.25605).

### 07 — Experience memory

**Rules**
- Keep `FAILURES.md` and `RCA.md` append-only: date, attempt, failure, paths, reproducible command, expiry.
- Read relevant entries at session start.
- Page every read: `content`, `page/total`, `has_more`, `budget_left`, `hint`.
- Cap the store at about **7k tokens**; validate writes against similar entries.
- Expire entries that no longer reproduce.

**Evidence**
- Repository memory of decisions and root causes scored **21/24 vs 6/24** (p = 1.3e-5) and cut input from **196.6K to 43.3K tokens** (arXiv:2610.36153).
- External memory did not beat full context on quality: Mem0 scored **66.88% vs 72.90%** while cutting latency (arXiv:2504.19413).
- A wrong note poisons future sessions; written-back web content is a prompt-injection channel (arXiv:2610.36153).

### 08 — Telemetry

**Rules**
- Log one JSON line per call: fresh input, cache write, cache read, output, reasoning, tool class, steps, retries, blocked actions, wall time, result.
- Classify tool calls as retrieval or execution.
- Compute billed cost with provider price tiers.
- Run A/B with the same model and tasks, at least 3 runs.
- Report the pair (quality, cost), never one savings number alone.

**Evidence**
- At **0.6x tokens**, billed cost was **0.71x to 0.95x** and latency **0.79x to 1.0x**; one-third of tokens ran **1.2x to 1.8x slower** (arXiv:2609.32961).
- Compression raised retrieval by **+41 calls** with completion statistically unchanged (arXiv:2608.16370).
- At temperature 0, about **9%** of per-task results still flip between identical runs (arXiv:2607.09691).

### 09 — Lazy execution

**Rules**
- Apply YAGNI; reuse existing utilities.
- Ship surgical patches; do not re-emit whole files.
- Adopt the role that narrows the search space.
- Do not add a rule or abstraction without an A/B.

**Evidence**
- This is an engineering heuristic, not a measured token lever. The “−45% tokens / −53% code” figure comes from the Ponytail project, not a controlled study.
- Removing skill blocks raised pass rate in **8/11** cases; adding them raised it in **0/9** (arXiv:2604.09297).

## 5. What we no longer claim

| v1 claim | Problem | v2 position |
|---|---|---|
| “6 scientific papers” with 6 paraphrased titles | All six titles were wrong | 40 papers reviewed; exact titles in [references/papers.md](references/papers.md) |
| “49.7% CoT cut” | The source reports 0.1015→0.0576, which is **43.25%** | 43.25%, and the metric is token per complexity, not total tokens |
| “TRACE cuts peak tokens 31–54%” | That range belongs to ACON; TRACE does not report peak tokens | ACON: 26–54% peak; TRACE: behavioral stability |
| “ACON 99% cheaper” | The paper reports **>95% retention** of the distilled compressor | >95% retention |
| “LLMLingua preserves 100% of the instruction” | It allocates a budget across instruction, demonstrations and question | Budget allocation |
| “−58.5% per session” | Additive projection, not measured | Removed from the headline; benchmark planned |
| “Caveman −98.9%, Ponytail −45%/−53%” | Repository claims, not controlled studies | Labeled as project claims (grade D) |

## 6. Measured vs projected

| Number | Status | Where it comes from |
|---|---|---|
| Cache saves 41–80% of input cost | Measured | arXiv:2601.06007 |
| Prefix rebuild adds 75% cost | Measured case | arXiv:2610.34817 |
| Masking saves 50.9–57.1% | Measured | arXiv:2508.21433 |
| Last-5 observations: +3 pp | Measured | arXiv:2405.15793 |
| CoACT: −33.0% tokens, +2.0 pp | Measured | arXiv:2607.02911 |
| AutoCompact: +9.2 pp | Measured | arXiv:2610.02163 |
| Pin commitments: +21 pp | Measured | arXiv:2610.20116 |
| Literal code: −79.4% tokens | Measured (single-shot, oracle localization) | arXiv:2607.09691 |
| Root-cause memory: 21/24 vs 6/24 | Measured (n=8, 852 commits) | arXiv:2610.36153 |
| nanolize code-size −45.3%, 715/715 checks | Measured | arXiv:2612.10354 |
| nanolize downstream −36.5% / −35.1% | Measured (Detectron2 only) | arXiv:2612.10354 |
| **End-to-end suite savings** | **Partially measured** (3 tasks, n=4/8, one model) | [§11](#11-local-benchmark) |

No paper measures total billed cost (fresh input + cache write + cache read + output + reasoning + compressor) for a full stack. That is the gap this repo must close before publishing a single savings percentage.

## 7. Architecture

```text
[User request / tool command]
              │
              ▼
┌──────────────────────────────────────────────────────────────┐
│ LAYER 1: LOCAL HOOKS (Python / CPU — 0 LLM tokens)           │
│  • observation_trimmer.py: trims a single large output       │
│  • context_monitor.py: estimates history; emits a notice     │
└───────────────────────────┬──────────────────────────────────┘
                            ▼
┌──────────────────────────────────────────────────────────────┐
│ LAYER 2: MASTER SKILL + SUBSKILLS                            │
│  01 cache discipline        06 output budget                 │
│  02 observation masking     07 experience memory             │
│  03 task-boundary compaction 08 telemetry                    │
│  04 minimal code context    09 lazy execution                │
│  05 context pruning                                          │
└──────────────────────────────────────────────────────────────┘
```

The local hooks cannot see the whole history. They trim the current output and estimate size. The session-level masking and compaction are behavioral rules in the subskills. The OpenCode plugin does **not** modify the system prompt; native compaction handles overflow.

```text
omni-token-optimizer/
├── SKILL.md                    # master skill: priority order and non-negotiables
├── AGENTS.md                   # short behavioral rules for agent configs
├── README.md                   # this file
├── references/papers.md        # 40-paper bibliography and evidence map
├── benchmarks/                 # local A/B harness and raw results
├── subskills/
│   ├── 01-cache-discipline.md
│   ├── 02-observation-masking.md
│   ├── 03-task-boundary-compaction.md
│   ├── 04-minimal-code-context.md
│   ├── 05-context-pruning.md
│   ├── 06-output-budget.md
│   ├── 07-experience-memory.md
│   ├── 08-telemetry.md
│   └── 09-lazy-execution.md
├── hooks/
│   ├── observation_trimmer.py  # trims one large tool output
│   └── context_monitor.py      # estimates history; emits a notice
├── plugins/opencode/           # OpenCode v2 plugin
└── install.sh
```

## 8. Installation

### One-line install (Linux/macOS)

```bash
curl -fsSL https://raw.githubusercontent.com/Wennington123/omni-token-optimizer/main/install.sh | bash
```

The script auto-detects your agent's skills folder (`~/.commandcode/skills`, `~/.claude/skills` or `~/.config/opencode/skills`). It installs the skill, subskills, hooks and, when `~/.config/opencode/` exists, the OpenCode plugin. Options: `--dir DIR` and `--uninstall`.

### Manual installation

```bash
git clone --depth 1 https://github.com/Wennington123/omni-token-optimizer.git
cp -r omni-token-optimizer ~/.claude/skills/omni-token-optimizer
chmod +x ~/.claude/skills/omni-token-optimizer/hooks/*.py
```

### Per-agent notes

- **Claude Code / Command Code**: the skill is auto-discovered. `context_monitor.py` speaks the JSON hook protocol and emits a compaction notice; set `OMNI_TOKEN_THRESHOLD`. `observation_trimmer.py` has no wiring there, because PreToolUse hooks cannot replace the output the model sees.
- **OpenCode**: full support via skill and local plugin. See [§9](#9-opencode-integration).
- **Cursor / VS Code Agent**: add `AGENTS.md` to your rules file.
- **Custom Python agents**: wire `observation_trimmer.py` into the tool-return handler and `context_monitor.py` into the session loop.

## 9. OpenCode integration

Tested on OpenCode 2.4.1. The integration uses the auto-discovered skill and a server plugin.

```bash
mkdir -p ~/.config/opencode/skills/omni-token-optimizer
cp SKILL.md AGENTS.md ~/.config/opencode/skills/omni-token-optimizer/
cp -r subskills hooks references ~/.config/opencode/skills/omni-token-optimizer/
mkdir -p ~/.config/opencode/plugins
cp -r plugins/opencode ~/.config/opencode/plugins/omni-token-optimizer
```

In `~/.config/opencode/opencode.json`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "instructions": [
    "~/.config/opencode/skills/omni-token-optimizer/SKILL.md"
  ],
  "plugins": [
    "/home/YOUR_USER/.config/opencode/plugins/omni-token-optimizer"
  ]
}
```

Recommended compaction settings:

```jsonc
{
  "compaction": {
    "auto": true,
    "keep": { "tokens": 24000 },
    "buffer": "20%",
    "background": true
  },
  "agents": {
    "compaction": { "model": "<cheaper-model>" }
  }
}
```

#### Two install modes

| Mode | Config | Measured prompt overhead | Behavior |
|---|---|---:|---|
| Always-on | `instructions: [".../SKILL.md"]` | **+616 tokens** per turn | Rules apply from turn 1 |
| On-demand | skill auto-discovered, no `instructions` entry | **+86 tokens** of metadata | Loads only when the model invokes it |

Both figures come from the same `t2` prompt, 4 runs per mode: base 5,466 prompt tokens, on-demand 5,552 (**+1.6%**), always-on 6,082 (**+11.3%**). The hook itself adds **0 prompt tokens** in both modes.

### What the plugin does (0 LLM tokens)

| Hook | Subskill | Behavior |
|---|---|---|
| `tool.execute.before` | 04 — Minimal code context | Caps a plain `read` at **120 lines**; the tool returns `next` for the following page. Images and PDFs are left alone. |
| `tool.execute.after` | 02 — Observation masking | Trims long `shell` output above 160 lines and 6,000 characters: keeps the first 40 lines, error lines from the middle and the last 30, with a marker. Never touches attachments. |
| `session.context` | 03 — Task-boundary compaction | Estimates history (~4 chars/token) and **logs** a notice above the threshold. It does not write into the system prompt, because that would break the prefix cache. |

### Options

| Option | Env | Default | Description |
|---|---|---|---|
| `contextThreshold` | `OMNI_TOKEN_THRESHOLD` | `120000` | Token threshold for the context notice |
| `contextRewarnRatio` | — | `1.25` | Re-log once the context grows by this fraction |
| `contextRewarnMs` | — | `120000` | Minimum window between notices |
| `trimTools` | `OMNI_TRIM_TOOLS` | `"shell"` | Tools whose output may be trimmed |
| `trimMaxChars` | `OMNI_TRIM_MAX_CHARS` | `6000` | Character trigger |
| `trimMaxLines` | `OMNI_TRIM_MAX_LINES` | `160` | Line trigger |
| `readWindow` | `OMNI_READ_WINDOW` | `120` | Maximum lines per `read`; `0` disables the cap |
| `enforceReadWindow` | — | `true` | Set `false` to let the agent choose its own read limit |
| `debug` | `OMNI_DEBUG=1` | `false` | Log estimates, trims and read caps |

### Verification

Run `seq 1 3000` in a session. Above the triggers, the output becomes head + marker + tail. To see the context notice, lower `contextThreshold` and enable `debug`. The notice is a log line, not a prompt change.

## 10. Benchmark roadmap

The suite must be measured before it publishes a total savings number.

| Phase | Work | Exit criterion |
|---|---|---|
| 0 | Correct claims and add telemetry | No number without a source |
| 1 | 30 tasks × 3 runs, baseline vs each lever | Billed cost reconciled with provider invoice |
| 2 | Cache + masking | ≥20% cost reduction, resolve rate flat |
| 3 | Task-boundary compaction + pin | +5 pp resolve or −15% cost, no regression |
| 4 | Minimal code context + skill pruning | −30% context tokens per task |
| 5 | Memory + output budget | Gain on repeated tasks, no math regression |

Metrics: resolve rate, billed cost, total tokens per resolve, cache hit rate, retrieval/execution ratio, steps, retries, blocked actions, wall time. Report the pair (quality, cost), with bootstrap confidence intervals and at least 3 runs.

The first small run is reported in [§11](#11-local-benchmark). It is not the full benchmark; it already shows that the suite loses on short tasks in always-on mode and that the read-window hook trades fewer prompt tokens for more tool calls.

### TODO

- [ ] **Next target: multi-turn cache + compaction A/B.** Run a 10–15 turn coding task, same model and fixture, baseline vs v2. Measure `cache_read`, `cache_write`, prompt growth per turn, compaction triggers, tool calls and resolve rate. Exit criterion: ≥15% lower total tokens or ≥10% lower billed cost with resolve rate flat.
- [ ] **Review the install mode after the multi-turn test.** Compare always-on (`instructions`, +616 prompt tokens) with on-demand discovery (+86). The current always-on setup stays as is for now because it is working well; do not change it before the multi-turn data exists.
- [ ] Repeat the benchmark on a provider that reports non-zero cost, so dollars can be compared.
- [ ] Improve the read hook: grep-first nudge and skip the agent's own logs/stream files.
- [ ] Broaden the suite: 20–30 tasks, two models, ≥3 runs, confidence intervals.
- [ ] **Knock-out and sentinel checks for this harness** (nanolize's verification method, arXiv:2612.10354): disable one layer (for example the trimmer) and verify that the benchmark detects the regression; keep the `seq 1 3000` task as the sentinel the trimmer must not break. A check suite that cannot detect an injected fault is not a criterion.
- [x] **Stock × flow A/B (done 2026-12-10):** measured with the local harness on the `t3` fixture (the nanolize CLI harness needs a codex/claude/agy/pi runner). On the modify task the levers substitute: flow −19.8% on the bloated stock but **+11.0%** on the slim one; stock alone −50.4%; best arm slim-base. v2 on a slim stock is a net tax in both tasks. Details in [benchmarks/2026-12-10/](benchmarks/2026-12-10/README.md).

## 11. Local benchmark

A small A/B test was run on **2026-12-05** with OpenCode 2.4.5 and `opencode-go/deepseek-v4.1-flash`. The full protocol and raw results are in [`benchmarks/2026-12-05/`](benchmarks/2026-12-05/README.md).

| Task | Base (median tokens) | v2 (median tokens) | Delta | Correctness |
|---|---:|---:|---:|---|
| `seq 1 3000` + report last number | 15,202 | 11,426 | **−24.8%** | 4/4 vs 4/4 |
| Short explanation, no tools | 5,505 | 6,078 | **+10.4%** | 4/4 vs 4/4 |
| Bug fix in an 1,805-line file | 60,332 | 51,373 | **−14.8%** | 8/8 vs 8/8 |

What this says:

- **The trimmer works, but the skill overhead eats part of the gain.** On the truncation task the net was −24.8%, not the raw output reduction, because the skill adds ~625 prompt tokens.
- **Short tasks lose in always-on mode.** The +10.4% total is mostly the cost of forcing SKILL.md into every prompt (+616 tokens, +11.3%). With on-demand discovery the prompt overhead drops to +86 tokens (+1.6%), but the model may not apply the rules. The suite should not be sold as a universal win; choose the mode by workload.
- **The read-window hook works, with a latency cost.** Before the hook, the large-file task was bimodal: 3/8 v2 runs used ~24.5k tokens, 5/8 used ~60k. After capping every `read` at 120 lines, the median fell to 51,373 (−14.8% vs base), but tool calls rose from 4 to 7 and wall time by 33%. The model still paginates, so this is not the paper's −79.4%.

Caveats: n = 4 or 8 per arm, one model, synthetic tasks, default sampling, and provider cost was reported as `0`, so only tokens were compared.

Reproduce with `python3 benchmarks/run_benchmark.py 4` (creates isolated HOMEs under `benchmarks/_local/`, gitignored).

### Stock × flow (2026-12-10)

First measurement of the interaction between the two levers: repository size (**stock**) vs the suite's rules (**flow**). 2 × 2 over the same `t3` fixture; the slim stock is a behavior-preserving 13-line rewrite of the 1,805-line file (7,231 → 80 cl100k tokens), verified against behavior frozen on the original **before** any run, with the bug kept as part of the contract. 32 runs, 32/32 correct, n=4 per arm, same model.

| Task | orig-base | orig-v2 | slim-base | slim-v2 | Best |
|---|---:|---:|---:|---:|---|
| `t3_fix` (modify) | 60,636 | 48,618 | **30,089** | 33,413 | slim-base |
| `t4_understand` | 23,502 | **22,223** | 29,055 | 33,552 | orig-v2 |

- **The levers substitute, not add.** Flow saves −19.8% while the stock is bloated but costs **+11.0%** on the slim stock; stock alone saves −50.4%; the combined −44.9% is *less* than stock alone. Most of the flow benefit on this task was coping with the large file.
- **v2 on a slim stock is a net tax** (+11.0% modify, +15.5% understand): the always-on rules pay only when there are large reads or outputs to manage.
- **Structure changes what search finds.** On the understand task the slim stock *cost* +23.6%: `op317` was greppable as a literal in the original and generated by a factory in the rewrite, so cost moved from input tokens to reasoning turns.
- **Baseline replicated**: orig-base 60,636 vs 60,332 on 2026-12-05.

Caveats: one synthetic pathological fixture (the −98.9% stock cut is a ceiling, not a repo estimate), agent-written rewrite rather than the nanolize pipeline, n=4, one model, tokens only. Details in [benchmarks/2026-12-10/](benchmarks/2026-12-10/README.md). Reproduce: `python3 benchmarks/run_stock_flow.py 4`.

## 12. References

Core references (full corpus in [references/papers.md](references/papers.md)):

1. **Don't Break the Cache: An Evaluation of Prompt Caching for Long-Horizon Agentic Tasks** — arXiv:2601.06007
2. **Silent and Costly: Characterizing and Detecting Prompt-Caching Mis-Integration in LLM Agents** — arXiv:2610.34817
3. **SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering** — arXiv:2405.15793
4. **The Complexity Trap: Simple Observation Masking Is as Efficient as LLM Summarization for Agent Context Management** — arXiv:2508.21433
5. **CoACT: Action-Preserving Observation Compression for Coding Agents** — arXiv:2607.02911
6. **Towards Reliable Context Compression for Long-Horizon Agents: An Empirical Study of Execution Instability** — arXiv:2608.06503
7. **ACON: Optimizing Context Compression for Long-horizon LLM Agents** — arXiv:2510.00615
8. **AutoCompact: Learning When to Compact Context in Long-Horizon Coding Agents** — arXiv:2610.02163
9. **Maximising Transparency in Context Compaction Improves Retention of Facts and Commitments for Lightweight Coding Agents** — arXiv:2610.20116
10. **What Does Context Compression Cost an Agent? Interaction Costs Unrevealed by Task-Completion Metrics** — arXiv:2608.16370
11. **What Context Does a Coding Agent Actually Need to Act?** — arXiv:2607.09691
12. **SkillMOO: Multi-Objective Optimization of Agent Skills for Software Engineering** — arXiv:2604.09297
13. **Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?** — arXiv:2602.11988
14. **The Benefits of a Concise Chain of Thought on Problem-Solving in Large Language Models** — arXiv:2401.05618
15. **Tokenomics: Quantifying Where Tokens Are Used in Agentic Software Engineering** — arXiv:2601.14470
16. **Notation Matters: A Benchmark Study of Token-Optimized Formats in Agentic AI Systems** — arXiv:2605.29676
17. **Constraint Tax in Open-Weight LLMs: An Empirical Study of Tool Calling Suppression Under Structured Output Constraints** — arXiv:2606.25605
18. **Beyond Token Savings: A Systematic Study of Context Compression in LLM Agents** — arXiv:2609.32961
19. **LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models** — arXiv:2310.05736
20. **Stratum: Repository Memory for Coding Agents Beyond the Context Window** — arXiv:2610.36153
21. **Nanolize Code with Agents** — arXiv:2612.10354

Additional sources used for specific claims: Mem0 (arXiv:2504.19413), RouteLLM (arXiv:2406.18665), FrugalGPT (arXiv:2305.05176), Lost in the Middle (arXiv:2307.03172), and the rest of the 41-paper corpus in [references/papers.md](references/papers.md).

## License

MIT. Contributions with measured evidence are welcome. A performance claim without a harness and a paired A/B will not be merged.
