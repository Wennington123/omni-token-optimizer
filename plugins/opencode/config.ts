export const VERSION = "3.0.0"

export type Mode = "compat" | "safe" | "auto"

export interface ModelPrice {
  /** USD per 1M fresh input tokens. */
  in: number
  /** USD per 1M cache-read tokens. */
  cacheRead: number
  /** USD per 1M cached input write tokens (0 when the provider has no write premium). */
  cacheWrite: number
  /** USD per 1M output or reasoning tokens. */
  out: number
  /** Monthly allowance limit of the model (USED ONLY by the optional normalized view). */
  limit: number
}

/**
 * Snapshot of the OpenCode Go catalog used by the suite's analysis (2026-12).
 * Pricing for other providers/models can be supplied through `options.prices`
 * or the OMNI_PRICES env var. Unknown models never trigger automatic history cuts.
 */
export const DEFAULT_PRICES: Record<string, ModelPrice> = {
  "deepseek-v4.1-flash": { in: 0.15, cacheRead: 0.003, cacheWrite: 0, out: 0.6, limit: 100 },
  "kimi-k3.1-pro": { in: 2, cacheRead: 0.2, cacheWrite: 2, out: 10, limit: 60 },
  "glm-5.3": { in: 1.4, cacheRead: 0.26, cacheWrite: 0, out: 4.4, limit: 200 },
  "longcat-2.5": { in: 0.3, cacheRead: 0.006, cacheWrite: 0, out: 1.2, limit: 60 },
  "gpt-6-luna": { in: 0.1, cacheRead: 0.01, cacheWrite: 0, out: 0.5, limit: 15 },
}

export interface TrimProfile {
  maxChars: number
  maxLines: number
  headLines: number
  tailLines: number
  maxErrorLines: number
}

export interface Config {
  mode: Mode
  version: string
  debug: boolean
  // Reading
  readWindow: number
  respectExplicitReadLimit: boolean
  // Ingestion trimming
  trimTools: string[]
  trimProfiles: Record<string, TrimProfile>
  defaultTrimProfile: TrimProfile
  // Stash (opt-in only; disabled by default)
  stash: boolean
  stashDir?: string
  stashTtlHours: number
  // Context monitor (counters are local, in-memory only)
  contextThreshold: number
  contextRewarnRatio: number
  contextRewarnMs: number
  // Break-later history cuts (only used in mode "auto")
  breakLater: {
    keepRecentToolResults: number
    cooldownTurns: number
    minCutTokens: number
    breakEvenMaxTurns: number
    compactionElide: boolean
  }
  prices: Record<string, ModelPrice>
}

export type PluginOptions = Record<string, unknown>

const positive = (value: unknown, fallback: number): number => {
  const n = Number(value)
  return Number.isFinite(n) && n > 0 ? n : fallback
}

const list = (value: unknown, fallback: string[]): string[] => {
  if (Array.isArray(value)) return value.map(String).map((s) => s.trim()).filter(Boolean)
  if (typeof value === "string") {
    const items = value.split(",").map((s) => s.trim()).filter(Boolean)
    return items.length > 0 ? items : fallback
  }
  return fallback
}

const profile = (p: Partial<TrimProfile> | undefined, base: TrimProfile): TrimProfile => ({
  maxChars: positive(p?.maxChars, base.maxChars),
  maxLines: positive(p?.maxLines, base.maxLines),
  headLines: positive(p?.headLines, base.headLines),
  tailLines: positive(p?.tailLines, base.tailLines),
  maxErrorLines: positive(p?.maxErrorLines, base.maxErrorLines),
})

export function resolveConfig(options: PluginOptions = {}, env: Record<string, string | undefined> = process.env): Config {
  const rawMode = String(options.mode ?? env.OMNI_MODE ?? "safe").toLowerCase()
  const mode: Mode = rawMode === "compat" || rawMode === "auto" ? rawMode : "safe"

  const debug = options.debug === true || env.OMNI_DEBUG === "1"
  const legacyCompatible = mode === "compat"

  const maxChars = positive(options.trimMaxChars ?? env.OMNI_TRIM_MAX_CHARS, legacyCompatible ? 6000 : 6000)
  const maxLines = positive(options.trimMaxLines ?? env.OMNI_TRIM_MAX_LINES, legacyCompatible ? 160 : 160)
  const base = profile(
    { maxChars, maxLines },
    { maxChars: 6000, maxLines: 160, headLines: 40, tailLines: 30, maxErrorLines: 10 },
  )
  const shell = profile(options.trimShell as Partial<TrimProfile> | undefined, base)
  const web = profile(undefined, { maxChars: base.maxChars, maxLines: 80, headLines: 40, tailLines: 20, maxErrorLines: 10 })
  const task = profile(undefined, { maxChars: base.maxChars, maxLines: 120, headLines: 50, tailLines: 25, maxErrorLines: 10 })
  const search = profile(undefined, { maxChars: base.maxChars, maxLines: 120, headLines: 60, tailLines: 15, maxErrorLines: 10 })

  const trimProfiles: Record<string, TrimProfile> = { shell, webfetch: web, task, grep: search, glob: search }
  if (typeof options.trimProfiles === "object" && options.trimProfiles) {
    for (const [tool, p] of Object.entries(options.trimProfiles as Record<string, Partial<TrimProfile>>)) {
      trimProfiles[tool] = profile(p, trimProfiles[tool] ?? base)
    }
  }

  const rawReadWindow = options.readWindow ?? env.OMNI_READ_WINDOW
  const readWindowOff = String(rawReadWindow ?? "") === "0"
  const readWindow = readWindowOff ? 0 : positive(rawReadWindow, 120)

  // compat keeps v2 behavior (also caps explicit read limits); safe/auto only
  // cap calls that did not specify a limit, so the model can paginate freely.
  const respectExplicitReadLimit = legacyCompatible ? false : options.respectExplicitReadLimit !== false

  let prices: Record<string, ModelPrice> = { ...DEFAULT_PRICES }
  if (typeof options.prices === "object" && options.prices) {
    prices = { ...prices, ...(options.prices as Record<string, ModelPrice>) }
  }
  if (env.OMNI_PRICES) {
    try {
      prices = { ...prices, ...JSON.parse(env.OMNI_PRICES) }
    } catch {
      // ignore malformed price overrides
    }
  }

  const defaultTrim: string[] = ["shell", "webfetch", "task"]
  const trimTools = list(options.trimTools ?? env.OMNI_TRIM_TOOLS, mode === "compat" ? ["shell"] : defaultTrim)

  const b = (options.breakLater ?? {}) as Record<string, unknown>

  return {
    mode,
    version: VERSION,
    debug,
    readWindow,
    respectExplicitReadLimit,
    trimTools,
    trimProfiles,
    defaultTrimProfile: base,
    stash: options.stash === true || env.OMNI_STASH === "1",
    stashDir: typeof options.stashDir === "string" ? options.stashDir : env.OMNI_STASH_DIR,
    stashTtlHours: positive(options.stashTtlHours ?? env.OMNI_STASH_TTL_HOURS, 24),
    contextThreshold: positive(
      options.contextThreshold ?? env.OMNI_TOKEN_THRESHOLD,
      mode === "compat" ? 8000 : 120_000,
    ),
    contextRewarnRatio: positive(options.contextRewarnRatio, 1.25),
    contextRewarnMs: positive(options.contextRewarnMs, 120_000),
    breakLater: {
      keepRecentToolResults: positive(b.keepRecentToolResults ?? options.keepRecentToolResults, 8),
      cooldownTurns: positive(b.cooldownTurns ?? options.cooldownTurns, 8),
      minCutTokens: positive(b.minCutTokens ?? options.minCutTokens, 1000),
      breakEvenMaxTurns: positive(b.breakEvenMaxTurns ?? options.breakEvenMaxTurns, 20),
      compactionElide: mode === "compat" ? false : (b.compactionElide ?? options.compactionElide) !== false,
    },
    prices,
  }
}

/** Match by full model id or by the id after the last `/` (provider prefix). */
export function priceFor(modelId: string | undefined, cfg: Config): ModelPrice | undefined {
  if (!modelId) return undefined
  return cfg.prices[modelId] ?? cfg.prices[modelId.split("/").pop() ?? ""]
}
