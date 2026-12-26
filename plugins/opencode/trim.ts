import type { TrimProfile } from "./config.ts"

export interface TrimOptions extends TrimProfile {
  /** Optional pointer appended after the elision marker (for opt-in stashes). */
  pointer?: string
  /** Tool name, used only in the marker. */
  tool?: string
}

export type ContentPart = { type: string; text?: string; [k: string]: unknown }

const ANSI_RE = /\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-Z\\-_])/g
export const ERROR_RE = /error|exception|failed|fatal|traceback|panic|assertionerror|exit code|exit status|segmentation fault|not found|denied/i

/** Removes ANSI escape sequences (colors, cursor movement, OSC hyperlinks). */
export function stripAnsi(text: string): string {
  return text.replace(ANSI_RE, "")
}

/** Collapses carriage-return progress lines to their final state. */
export function collapseProgress(text: string): string {
  if (!text.includes("\r")) return text
  return text
    .split(/\r?\n/)
    .map((line) => {
      if (!line.includes("\r")) return line
      const parts = line.split("\r").filter((p) => p.length > 0)
      return parts.length > 0 ? parts[parts.length - 1] : ""
    })
    .join("\n")
}

/** Collapses runs of >= 3 identical consecutive lines into the first line plus a count marker. */
export function collapseRepeats(lines: string[]): string[] {
  const out: string[] = []
  let i = 0
  while (i < lines.length) {
    let j = i + 1
    while (j < lines.length && lines[j] === lines[i]) j++
    const run = j - i
    if (run >= 3) {
      out.push(lines[i], `[... line repeated ×${run} ...]`)
    } else {
      for (let k = i; k < j; k++) out.push(lines[k])
    }
    i = j
  }
  return out
}

/** Keeps the head and tail of an over-long single block of text. */
export function charWindow(text: string, maxChars: number, pointer?: string): string {
  if (text.length <= maxChars) return text
  const reserve = (pointer ? pointer.length + 1 : 0) + 120
  const budget = Math.max(200, maxChars - reserve)
  const headLen = Math.floor(budget * 0.6)
  const tailLen = budget - headLen
  const marker = `\n[... omni-token-optimizer: ${text.length - headLen - tailLen} of ${text.length} chars elided ...]\n`
  const out = text.slice(0, headLen) + marker + text.slice(text.length - tailLen)
  return pointer ? `${out}\n${pointer}` : out
}

function normalizeInput(text: string): string {
  let out = stripAnsi(text)
  out = collapseProgress(out)
  return out
}

/**
 * Deterministic ingestion-gate trimmer. Returns `undefined` when the text
 * should be left untouched, so callers can keep the original object.
 */
export function trimText(text: string, options: TrimOptions): string | undefined {
  if (!text) return undefined
  const normalized = normalizeInput(text)
  const lines = normalized.split("\n")

  // Size guards use the normalized text: ANSI/carriage-return noise is free to remove.
  const overChars = normalized.length > options.maxChars
  const overLines = lines.length > options.maxLines
  if (!overChars && !overLines) {
    if (normalized.length !== text.length) return normalized
    return undefined
  }

  let out: string
  if (overLines) {
    const head = lines.slice(0, options.headLines)
    const tail = lines.slice(-options.tailLines)
    const middle = lines.slice(options.headLines, lines.length - options.tailLines)
    const errors = middle.filter((line) => ERROR_RE.test(line)).slice(0, options.maxErrorLines)

    const marker =
      `[... omni-token-optimizer: ${Math.max(0, middle.length - errors.length)} lines elided ...]`
    const errorBlock =
      errors.length > 0
        ? [`[... ${errors.length} error line(s) kept from the middle ...]`, ...errors]
        : []
    const pointerLen = options.pointer ? options.pointer.length + 1 : 0
    const fixedLen =
      marker.length + errorBlock.join("\n").length + pointerLen + 16
    let budget = Math.max(200, options.maxChars - fixedLen)
    let headBudget = Math.floor(budget * 0.6)
    let tailBudget = budget - headBudget
    const pickWithin = (source: string[], limit: number, fromEnd: boolean): string[] => {
      const outLines: string[] = []
      let used = 0
      const seq = fromEnd ? [...source].reverse() : source
      for (const line of seq) {
        const cost = line.length + 1
        if (used + cost > limit && outLines.length > 0) break
        if (used + cost > limit && outLines.length === 0) {
          outLines.push(line.slice(0, Math.max(0, limit - 1)))
          break
        }
        outLines.push(line)
        used += cost
      }
      return fromEnd ? outLines.reverse() : outLines
    }
    const keptHead = pickWithin(head, headBudget, false)
    const keptTail = pickWithin(tail, tailBudget, true)
    let kept = [...keptHead, ...errorBlock, marker, ...keptTail]
    out = collapseRepeats(kept).join("\n")
    if (out.length > options.maxChars) out = charWindow(out, options.maxChars)
  } else {
    out = charWindow(normalized, options.maxChars)
  }

  if (options.pointer) out = `${out}\n${options.pointer}`
  if (out.length >= text.length) return undefined
  return out
}

/**
 * Trims a tool result's `content`, which may be a plain string or a list of parts.
 * Lists containing attachments (images, PDFs) are never touched.
 */
export function trimContent(
  content: string | readonly ContentPart[] | undefined,
  options: TrimOptions,
): string | ContentPart[] | undefined {
  if (typeof content === "string") return trimText(content, options)
  if (!Array.isArray(content) || content.length === 0) return undefined
  if (content.some((part) => part?.type !== "text")) return undefined

  let changed = false
  const next = content.map((part) => {
    const trimmed = typeof part.text === "string" ? trimText(part.text, options) : undefined
    if (trimmed === undefined) return part
    changed = true
    return { ...part, text: trimmed }
  })
  return changed ? next : undefined
}

/** Rough token estimate (~4 chars/token) over a message tree, cycle-safe. */
export function estimateChars(value: unknown): number {
  const seen = new WeakSet<object>()
  let chars = 0

  const walk = (node: unknown, depth: number) => {
    if (depth > 12 || node == null) return
    if (typeof node === "string") {
      chars += node.length
      return
    }
    if (typeof node !== "object") return
    if (seen.has(node as object)) return
    seen.add(node as object)
    if (Array.isArray(node)) {
      for (const item of node) walk(item, depth + 1)
      return
    }
    for (const key of Object.keys(node)) {
      if (key === "native" || key === "metadata" || key === "providerMetadata" || key === "time") continue
      walk((node as Record<string, unknown>)[key], depth + 1)
    }
  }

  try {
    walk(value, 0)
  } catch {
    return 0
  }
  return chars
}

export function estimateTokens(value: unknown): number {
  return Math.round(estimateChars(value) / 4)
}
