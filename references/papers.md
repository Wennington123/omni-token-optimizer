# References

The suite is based on a review of **41 papers** (2023–2026). Every quantitative claim in the README and subskills traces to one of these papers. Numbers were checked against the converted full text, not only the abstract.

The review corpus (PDFs, converted Markdown, extraction sheets and evidence matrix) is kept outside this repository. This file lists the public sources.

## Core evidence map

| Claim in this repo | Source |
|---|---|
| Breaking the prefix costs about 5x; 90% of cache bugs are silent | arXiv:2610.34817 |
| Prompt caching saves 41–80% of input cost | arXiv:2601.06007 |
| Observation masking saves 50.9–57.1% cost | arXiv:2508.21433 |
| Last-5 observations: 18.0% vs 15.0% | arXiv:2405.15793 |
| Compress new observation: −33.0% tokens, +2.0 pp | arXiv:2607.02911 |
| Fixed-threshold compaction: −1.6 pp; progress trigger: +9.2 pp | arXiv:2610.02163 |
| Pinning commitments: 74.1% vs 53.1% | arXiv:2610.20116 |
| Hidden interaction cost: retrieval +41 calls | arXiv:2608.16370 |
| Literal code: 19,300 vs 93,700 tokens per resolve | arXiv:2607.09691 |
| Prose summary: 4/45 vs 27/45 | arXiv:2607.09691 |
| Skill pruning: 8/11 pass up, 0/9 add up | arXiv:2604.09297 |
| Context files: +20% cost, no accuracy gain | arXiv:2602.11988 |
| Concise output: −48.7% output, −22.67% cost | arXiv:2401.05618 |
| Code review is 59.4% of tokens; input 53.9% | arXiv:2601.14470 |
| TOON/TRON: 18–27% best case, negative end-to-end | arXiv:2605.29676 |
| Schema + tools in one step: tool calling 100% → 0% | arXiv:2606.25605 |
| TRC policy: 0.57x tokens, 0.71x cost | arXiv:2609.32961 |
| Budget controller: −5.46 EM if removed | arXiv:2310.05736 |
| Memory: 21/24 vs 6/24 root causes | arXiv:2610.36153 |
| RouteLLM: up to 3.66x, OOD collapse | arXiv:2406.18665 |
| Lost in the middle: −22 pp within 20 docs | arXiv:2307.03172 |
| From-scratch rewrite: −45.3% code tokens, 715/715 frozen checks | arXiv:2612.10354 |
| Downstream on rewritten repo: −36.5% understand, −35.1% execute | arXiv:2612.10354 |

## Full corpus


### Prompt compression

- **LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models** — Huiqiang Jiang,  Qianhui Wu,  Chin-Yew Lin et al. (2023). [arXiv:2310.05736](https://arxiv.org/abs/2310.05736)
- **LongLLMLingua: Accelerating and Enhancing LLMs in Long Context Scenarios via Prompt Compression** — Huiqiang Jiang,  Qianhui Wu,  Xufang Luo et al. (2023). [arXiv:2310.06839](https://arxiv.org/abs/2310.06839)
- **LLMLingua-2: Data Distillation for Efficient and Faithful Task-Agnostic Prompt Compression** — Zhuoshi Pan,  Qianhui Wu,  Huiqiang Jiang et al. (2024). [arXiv:2403.12968](https://arxiv.org/abs/2403.12968)
- **An Empirical Study on Prompt Compression for Large Language Models** — Zheng Zhang,  Jinyi Li,  Yihuai Lan et al. (2025). [arXiv:2505.00019](https://arxiv.org/abs/2505.00019)

### Agent context and observation compression

- **The Complexity Trap: Simple Observation Masking Is as Efficient as LLM Summarization for Agent Context Management** — Tobias Lindenbauer,  Igor Slinko,  Ludwig Felder et al. (2025). [arXiv:2508.21433](https://arxiv.org/abs/2508.21433)
- **ACON: Optimizing Context Compression for Long-horizon LLM Agents** — Minki Kang,  Wei-Ning Chen,  Dongge Han et al. (2025). [arXiv:2510.00615](https://arxiv.org/abs/2510.00615)
- **Context as a Tool: Context Management for Long-Horizon SWE-Agents** — Shukai Liu,  Jian Yang,  Bo Jiang et al. (2025). [arXiv:2512.22087](https://arxiv.org/abs/2512.22087)
- **CoACT: Action-Preserving Observation Compression for Coding Agents** — Haorui Chen,  Yuancheng Zhu,  Yitong Zhang et al. (2026). [arXiv:2607.02911](https://arxiv.org/abs/2607.02911)
- **Towards Reliable Context Compression for Long-Horizon Agents: An Empirical Study of Execution Instability** — Guanghui Min,  Liang Wu,  Mayank Darbari et al. (2026). [arXiv:2608.06503](https://arxiv.org/abs/2608.06503)
- **What Does Context Compression Cost an Agent? Interaction Costs Unrevealed by Task-Completion Metrics** — Shuyu Liu (2026). [arXiv:2608.16370](https://arxiv.org/abs/2608.16370)
- **An Empirical Cost Attribution of Context-Compression Gateways in Multi-Turn Coding Agents** — Luzhuo Chen,  Jiayu Shi (2026). [arXiv:2609.22114](https://arxiv.org/abs/2609.22114)
- **Beyond Token Savings: A Systematic Study of Context Compression in LLM Agents** — Ritul Satish,  Prasoon Sinha,  Akiho Kawada et al. (2026). [arXiv:2609.32961](https://arxiv.org/abs/2609.32961)
- **AutoCompact: Learning When to Compact Context in Long-Horizon Coding Agents** — Xuan Zhang,  Longtao Zheng,  Cunxiao Du et al. (2026). [arXiv:2610.02163](https://arxiv.org/abs/2610.02163)
- **Maximising Transparency in Context Compaction Improves Retention of Facts and Commitments for Lightweight Coding Agents** — Felix Woolford (2026). [arXiv:2610.20116](https://arxiv.org/abs/2610.20116)

### Agent memory

- **MemGPT: Towards LLMs as Operating Systems** — Charles Packer,  Sarah Wooders,  Kevin Lin et al. (2023). [arXiv:2310.08560](https://arxiv.org/abs/2310.08560)
- **A-MEM: Agentic Memory for LLM Agents** — Wujiang Xu,  Zujie Liang,  Kai Mei et al. (2025). [arXiv:2502.12110](https://arxiv.org/abs/2502.12110)
- **Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory** — Prateek Chhikara,  Dev Khant,  Saket Aryan et al. (2025). [arXiv:2504.19413](https://arxiv.org/abs/2504.19413)
- **Stratum: Repository Memory for Coding Agents Beyond the Context Window** — Yuvraj Sehgal,  Mahsa Panahandeh,  Naser Ezzati-Jivan (2026). [arXiv:2610.36153](https://arxiv.org/abs/2610.36153)

### Prompt and KV cache

- **Lost in the Middle: How Language Models Use Long Contexts** — Nelson F. Liu,  Kevin Lin,  John Hewitt et al. (2023). [arXiv:2307.03172](https://arxiv.org/abs/2307.03172)
- **Don't Break the Cache: An Evaluation of Prompt Caching for Long-Horizon Agentic Tasks** — Elias Lumer,  Faheem Nizar,  Akshaya Jangiti et al. (2026). [arXiv:2601.06007](https://arxiv.org/abs/2601.06007)
- **Silent and Costly: Characterizing and Detecting Prompt-Caching Mis-Integration in LLM Agents** — Ying Zhang,  Ruoqi Guo,  Yi Liu et al. (2026). [arXiv:2610.34817](https://arxiv.org/abs/2610.34817)

### Output formats and structured output

- **Token-Oriented Object Notation vs JSON: A Benchmark of Plain and Constrained Decoding Generation** — Ivan Matveev (2026). [arXiv:2603.03306](https://arxiv.org/abs/2603.03306)
- **ONTO: A Token-Efficient Columnar Notation for LLM Input Optimization** — Harshavardhanan Deekeswar (2026). [arXiv:2604.17512](https://arxiv.org/abs/2604.17512)
- **Notation Matters: A Benchmark Study of Token-Optimized Formats in Agentic AI Systems** — Lorenz Kutschka,  Bernhard Geiger (2026). [arXiv:2605.29676](https://arxiv.org/abs/2605.29676)
- **Constraint Tax in Open-Weight LLMs: An Empirical Study of Tool Calling Suppression Under Structured Output Constraints** — Fangzheng Li,  Aimin Zhang,  Chen Lv (2026). [arXiv:2606.25605](https://arxiv.org/abs/2606.25605)

### System economics and routing

- **FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance** — Lingjiao Chen,  Matei Zaharia,  James Zou (2023). [arXiv:2305.05176](https://arxiv.org/abs/2305.05176)
- **RouteLLM: Learning to Route LLMs with Preference Data** — Isaac Ong,  Amjad Almahairi,  Vincent Wu et al. (2024). [arXiv:2406.18665](https://arxiv.org/abs/2406.18665)
- **Tokenomics: Quantifying Where Tokens Are Used in Agentic Software Engineering** — Mohamad Salim,  Jasmine Latendresse,  SayedHassan Khatoonabadi et al. (2026). [arXiv:2601.14470](https://arxiv.org/abs/2601.14470)
- **ToolCaching: Towards Efficient Caching for LLM Tool-calling** — Yi Zhai,  Dian Shen,  Junzhou Luo et al. (2026). [arXiv:2601.15335](https://arxiv.org/abs/2601.15335)

### Reasoning budget

- **The Benefits of a Concise Chain of Thought on Problem-Solving in Large Language Models** — Matthew Renze,  Erhan Guven (2024). [arXiv:2401.05618](https://arxiv.org/abs/2401.05618)
- **Stop Overthinking: A Survey on Efficient Reasoning for Large Language Models** — Yang Sui,  Yu-Neng Chuang,  Guanchu Wang et al. (2025). [arXiv:2503.16419](https://arxiv.org/abs/2503.16419)

### Coding agents and skills

- **SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering** — John Yang,  Carlos E. Jimenez,  Alexander Wettig et al. (2024). [arXiv:2405.15793](https://arxiv.org/abs/2405.15793)
- **Optimizing Token Consumption in LLMs: A Nano Surge Approach for Code Reasoning Efficiency** — Junwei Hu,  Weicheng Zheng,  Yihan Liu et al. (2025). [arXiv:2504.15989](https://arxiv.org/abs/2504.15989)
- **Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?** — Thibaud Gloaguen,  Niels Mündler-Sasahara,  Mark Niklas Müller et al. (2026). [arXiv:2602.11988](https://arxiv.org/abs/2602.11988)
- **Building Effective AI Coding Agents for the Terminal: Scaffolding, Harness, Context Engineering, and Lessons Learned** — Nghi D. Q. Bui (2026). [arXiv:2603.05344](https://arxiv.org/abs/2603.05344)
- **SkillMOO: Multi-Objective Optimization of Agent Skills for Software Engineering** — Jingzhi Gong,  Ruizhen Gu,  Zhiwei Fei et al. (2026). [arXiv:2604.09297](https://arxiv.org/abs/2604.09297)
- **AgentSlimming: Towards Efficient and Cost-Aware Multi-Agent Systems** — Yulang Chen,  Haoxuan Peng,  Jinyan Liu et al. (2026). [arXiv:2605.08813](https://arxiv.org/abs/2605.08813)
- **What Context Does a Coding Agent Actually Need to Act?** — Brian Sam-Bodden (2026). [arXiv:2607.09691](https://arxiv.org/abs/2607.09691)
- **Authoring Agent Skills: A Software-Engineering Approach** — Giuseppe Destefanis (2026). [arXiv:2607.25032](https://arxiv.org/abs/2607.25032)
- **Do Context Files Help Coding Agents? A Two-Agent Ablation Study on Real Repositories** — Prakhar Khatri (2026). [arXiv:2607.27250](https://arxiv.org/abs/2607.27250)

### Repository-level code reduction

- **Nanolize Code with Agents** — NVIDIA Research Efficient AI Team and Singapore Lab (2026). [arXiv:2612.10354](https://arxiv.org/abs/2612.10354). Rewrites a repository from scratch against behavior checks frozen on the original; open source at [NVlabs/nanolize](https://github.com/NVlabs/nanolize).

## v3 additions — cache economics and context cost (2026-12)

These sources were added for v3. Claims sourced from them are marked in the README
and in `subskills/10-cache-economics.md`.

- **Context Has a Price: Adding and Removing Context for LLM Coding Agents under Prefix Caching** — arXiv:2611.22238 (2026-11). Rolling masking saves 19–36% without cache discount but raises cost 38–116% at 1/10 cache price; shorter prompts can increase steps.
- **Break Later or Never: Prefix-Preserving Context Compaction for Coding Agents** — Research Square rs-11684582 (2026-11). Batched observation masking preserves 95–98% prefix reuse; context −50%, serving cost −18%, completion time −21%.
- **Cache Engineering for Agents** — arXiv:2610.28577 (2026-10). KV-level drop/repos; tool-response rolling-drop improves score +1.7 and cost −27.7%.
- **Residency Is Not Enough: Where Agent Prompts Lose the Prefix Cache, and What the Serving Layer Can Recover** — arXiv:2612.11419 (2026-12). Batching history rewrites cuts prefill per call by 40% on live SWE-bench tasks with no measurable success change.
- **TokenPilot: Cache-Efficient Context Management for LLM Agents** — ACL Anthology 2026.findings-emnlp.899 (2026-10). Ingestion-aware compaction + lifecycle-aware eviction; cost −56% to −87% in continuous mode.
- **Penro Loop: The Endless Ascent Inside a Finite Context Window** — arXiv:2612.27532 (2026-12). Agent-decided context self-management: cost −19% (128K), −41% (272K), −86–93% (1M long sessions).
- **CliffCompaction: Cost-Efficient Compaction for Long-Horizon Coding Agents** — arXiv:2609.26779 (2026-09). Truncation-only, never-rewrite compaction: −50% cost on Terminal-Bench 2.0.
- **Compact-Bench: Measuring What Context Compaction Costs Long-Horizon Coding Agents** — arXiv:2610.31710 (2026-10). LLM summaries retain ≤16% of recurring details; mechanical extraction retains 79.1%.
- **An Empirical Study of Harness Design for Coding Agents** — arXiv:2609.20804 (2026-09). Rule-based elision before LLM summarization is the strongest context strategy; recoverable recall machinery is rarely used.
- **Cache-Aware Prompt Compression: A Two-Tier Cost Model for LLM API Caching (CAPC)** — arXiv:2607.15516 (2026-07). Query-aware compression invalidates the prefix cache; stable query-agnostic compression + cache is cheapest (mean −49% over cache-only).
- **Token Reduction Is Not Cost Reduction: An Empirical Study of End-to-End Efficiency in API-Based Coding Agents** — arXiv:2607.12161. Cache traffic ~87% of reconstructed cost; tokens ≠ dollars.
- **TACO: A Self-Evolving Framework for Efficient Terminal Agents via Observational Context Compression** — arXiv:2604.19572 (2026-04). Learned compression rules; −12% to −27% tokens.
- **Compress What You See, Not What You Say: Anchored Context Distillation for Latent-Observation Software Engineering Agents** — arXiv:2609.31430 (2026-09). Latent compression of old observations.
- **StateTape: Action-Conditioned Evidence Lifecycle Modeling for Long-Horizon Coding Agents** — arXiv:2609.36319 (2026-09). Repository-state-aware evidence lifecycle.
- **Evaluating KV-Cache Eviction Policies for LLM Agents: The Effect on the Shared System Prompt** — arXiv:2612.00909 (2026-12). Keep the shared prefix in cache; it costs no extra memory per session and preserves tool-doc recall.
- **A Systematic Study of Context Compression in LLM Agents** — arXiv:2609.32961 (already in v2 corpus).
- **Orbyt Labs — The Cache-Read Tax: Where AI Agent Token Spend Goes** — field note, 2026-09 (public blog). 344 sessions / 45,876 turns: cache reads 78.1% of cost-weighted spend, average 341,348 tokens re-read per turn.
- **OpenAI prompt caching guide** — 2026 docs (crossover formula for cacheable prefix length vs reuse).

### Community prior art (not papers)

- OpenCode V2 plugins: `opencode-live-compact` (Haoming9527), `opencode-cache-compact` (lennartschoch), `opencode-smart-compact` (mokhtarabadi), `opencode-dcp` (artempavlov), `opencode-context-optimisations` (StrangeSid), `opencode-autocompact` (N0K0), `opencodev2-slim` (serkanalgur), `context-optimizer` (evermeer).
- Claude Code hooks: `ctx-diet` (illuwa), `tokenslim` (alilfrances), `trimhook` (Allan-Nava), `token-saver` (AMKhaan), `tokenbrake` (33kain), `claude-output-trim` (ZizzX), `run-tool` (ibrahim-bayer).
- OpenCode compaction cache note: PR getpaseo/paseo#12048 (native compaction read 0 cached tokens in baseline; fixed read 73,437 / write 618).

