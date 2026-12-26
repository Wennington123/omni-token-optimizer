import type { Config, ModelPrice } from "./config.ts"
import { estimateTokens } from "./trim.ts"

export interface PolicyState {
  toolResultsSeen: number
  /** Stable ids of tool results chosen for elision in this session (in memory only). */
  stubbed: Set<string>
  /** refs.length at the last batched cut. */
  lastCutAtSeen: number
  cuts: number
  tokensCutTotal: number
  lastWarnTokens: number
  lastWarnAt: number
  trims: number
  trimCharsIn: number
  trimCharsOut: number
}

export function createPolicyState(): PolicyState {
  return {
    toolResultsSeen: 0,
    stubbed: new Set<string>(),
    lastCutAtSeen: 0,
    cuts: 0,
    tokensCutTotal: 0,
    lastWarnTokens: 0,
    lastWarnAt: 0,
    trims: 0,
    trimCharsIn: 0,
    trimCharsOut: 0,
  }
}

type Obj = Record<string, any>

const isObj = (v: unknown): v is Obj => typeof v === "object" && v !== null

export interface ToolResultRef {
  id: string
  tool: string
  text: string
  tokenEstimate: number
  messageIndex: number
  /** Order among all tool-result text blocks, 0-based. */
  order: number
}

/**
 * Lists textual tool results in the shape OpenCode hands to the `context` hook
 * (AI messages: role user/assistant/tool, content parts with type "tool-result").
 * Media/file parts are ignored and never rewritten.
 */
export function collectToolResults(messages: readonly unknown[]): ToolResultRef[] {
  const refs: ToolResultRef[] = []
  for (let mi = 0; mi < messages.length; mi++) {
    const message = messages[mi]
    if (!isObj(message) || !Array.isArray(message.content)) continue
    for (let pi = 0; pi < message.content.length; pi++) {
      const part = message.content[pi]
      if (!isObj(part) || part.type !== "tool-result") continue
      const result = part.result
      if (!isObj(result)) continue
      const tool = typeof part.name === "string" ? part.name : "tool"
      const baseId = `${tool}:${typeof part.id === "string" ? part.id : `#${mi}.${pi}`}`
      const push = (text: string, id: string) => {
        if (!text) return
        refs.push({
          id,
          tool,
          text,
          tokenEstimate: Math.ceil(text.length / 4),
          messageIndex: mi,
          order: refs.length,
        })
      }
      if (result.type === "text" && typeof result.value === "string") {
        push(result.value, baseId)
      } else if (result.type === "content" && Array.isArray(result.value)) {
        result.value.forEach((item: unknown, ii: number) => {
          if (isObj(item) && item.type === "text" && typeof item.text === "string") {
            push(item.text, `${baseId}#${ii}`)
          }
        })
      }
    }
  }
  return refs
}

/**
 * Returns a copy-on-write message array where each tool-result text block for
 * which `pick` returns a string is replaced. Everything else keeps identity.
 */
export function rewriteToolResults(
  messages: readonly unknown[],
  pick: (ref: ToolResultRef) => string | undefined,
): { messages: unknown[]; changed: boolean } {
  let order = 0
  let anyChanged = false
  const nextMessages: unknown[] = []

  for (let mi = 0; mi < messages.length; mi++) {
    const message = messages[mi]
    if (!isObj(message) || !Array.isArray(message.content)) {
      nextMessages.push(message)
      continue
    }
    let messageChanged = false
    const nextContent: unknown[] = []

    for (let pi = 0; pi < message.content!.length; pi++) {
      const part = message.content![pi]
      if (!isObj(part) || part.type !== "tool-result" || !isObj(part.result)) {
        nextContent.push(part)
        continue
      }
      const tool = typeof part.name === "string" ? part.name : "tool"
      const id = `${tool}:${typeof part.id === "string" ? part.id : `#${mi}.${pi}`}`
      const result = part.result as Obj
      const tokenEstimateOf = (text: string) => Math.ceil(text.length / 4)
      const refFor = (text: string): ToolResultRef => ({
        id,
        tool,
        text,
        tokenEstimate: tokenEstimateOf(text),
        messageIndex: mi,
        order: order++,
      })

      if (result.type === "text" && typeof result.value === "string") {
        const newText = result.value ? pick(refFor(result.value)) : undefined
        if (newText !== undefined && newText !== result.value) {
          nextContent.push({ ...part, result: { ...result, value: newText } })
          messageChanged = true
        } else {
          nextContent.push(part)
        }
      } else if (result.type === "content" && Array.isArray(result.value)) {
        let valueChanged = false
        const nextValue = result.value.map((item: unknown, ii: number) => {
          if (!isObj(item) || item.type !== "text" || typeof item.text !== "string" || !item.text) return item
          const ref = refFor(item.text)
          ref.id = `${ref.id}#${ii}`
          const newText = pick(ref)
          if (newText === undefined || newText === item.text) return item
          valueChanged = true
          return { ...item, text: newText }
        })
        if (valueChanged) {
          nextContent.push({ ...part, result: { ...result, value: nextValue } })
          messageChanged = true
        } else {
          nextContent.push(part)
        }
      } else {
        nextContent.push(part)
      }
    }

    if (messageChanged) {
      anyChanged = true
      nextMessages.push({ ...message, content: nextContent })
    } else {
      nextMessages.push(message)
    }
  }

  return { messages: anyChanged ? nextMessages : (messages as unknown[]), changed: anyChanged }
}

/** Deterministic stub text. Must depend only on the original block so replays are byte-identical. */
export function stubText(ref: Pick<ToolResultRef, "tool" | "text">): string {
  const chars = ref.text.length
  const tokens = Math.ceil(chars / 4)
  return `[omni-token-optimizer v3: old tool output elided — tool=${ref.tool} · ${chars} chars ≈ ${tokens} tok · rerun the command or read the file if needed]`
}

/** Cache-token equivalents needed to break even on a cut of `removed` tokens at `suffix`. */
export function breakEvenTurns(price: ModelPrice, suffixTokens: number, removedTokens: number): number {
  if (price.cacheRead <= 0 || removedTokens <= 0) return Number.POSITIVE_INFINITY
  return (suffixTokens * (price.in - price.cacheRead)) / (removedTokens * price.cacheRead)
}

export interface BreakLaterInput {
  messages: readonly unknown[]
  totalTokens: number
  cfg: Config
  price: ModelPrice | undefined
  state: PolicyState
}

export interface BreakLaterResult {
  messages: unknown[]
  changed: boolean
  cut?: { removedTokens: number; suffixTokens: number; breakEvenTurns: number; refs: number }
}

/**
 * Prefix-preserving batched elision for mode "auto".
 * 1. Re-apply the frozen set of stubs from earlier epochs (byte-identical).
 * 2. Only if enough turns passed, context is above threshold AND the model's
 *    cache pricing says the cut pays back within `breakEvenMaxTurns`, add ONE
 *    batch of old tool-result stubs. Never touches user text, reasoning,
 *    assistant text, media or the most recent tool results.
 */
export function applyBreakLater(input: BreakLaterInput): BreakLaterResult {
  const { cfg, price, state, totalTokens } = input
  const refs = collectToolResults(input.messages)
  if (refs.length > 0) state.toolResultsSeen = refs.length

  // Existing stubs are always replayed.
  const frozen = new Map<string, string>()
  for (const ref of refs) {
    if (state.stubbed.has(ref.id)) frozen.set(ref.id, stubText(ref))
  }

  let cut: BreakLaterResult["cut"]
  if (
    price &&
    price.cacheRead > 0 &&
    totalTokens >= cfg.contextThreshold &&
    refs.length >= cfg.breakLater.keepRecentToolResults + 1 &&
    refs.length - state.lastCutAtSeen >= cfg.breakLater.cooldownTurns
  ) {
    const cutoff = refs.length - cfg.breakLater.keepRecentToolResults
    const candidates = refs.filter((r) => r.order < cutoff && !state.stubbed.has(r.id))
    const removedTokens = candidates.reduce((n, r) => n + r.tokenEstimate, 0)
    if (candidates.length > 0 && removedTokens >= cfg.breakLater.minCutTokens) {
      const first = candidates[0]
      const prefixTokens = estimateTokens(input.messages.slice(0, first.messageIndex))
      const suffixTokens = Math.max(0, totalTokens - prefixTokens)
      const turns = breakEvenTurns(price, suffixTokens, removedTokens)
      if (turns <= cfg.breakLater.breakEvenMaxTurns) {
        for (const ref of candidates) {
          state.stubbed.add(ref.id)
          frozen.set(ref.id, stubText(ref))
        }
        state.lastCutAtSeen = refs.length
        state.cuts += 1
        state.tokensCutTotal += removedTokens
        cut = {
          removedTokens,
          suffixTokens,
          breakEvenTurns: turns,
          refs: candidates.length,
        }
      }
    }
  }

  const { messages, changed } = rewriteToolResults(input.messages, (ref) =>
    frozen.size > 0 ? frozen.get(ref.id) : undefined,
  )
  return { messages, changed, cut }
}

/** Applies stubs to old tool results before native compaction summarizes the transcript. */
export function applyCompactionElide(
  messages: readonly unknown[],
  cfg: Config,
): { messages: unknown[]; changed: boolean; elided: number } {
  if (!cfg.breakLater.compactionElide) return { messages: messages as unknown[], changed: false, elided: 0 }
  const refs = collectToolResults(messages)
  const cutoff = refs.length - cfg.breakLater.keepRecentToolResults
  if (cutoff <= 0) return { messages: messages as unknown[], changed: false, elided: 0 }
  const toStub = new Map<string, string>()
  for (const ref of refs) {
    if (ref.order < cutoff && ref.text.length > 200) toStub.set(ref.id, stubText(ref))
  }
  const { messages: next, changed } = rewriteToolResults(messages, (ref) => toStub.get(ref.id))
  return { messages: next, changed, elided: toStub.size }
}
