import type { Config, TrimProfile } from "./config.ts"
import type { Stash } from "./stash.ts"
import { trimContent, trimText, type ContentPart } from "./trim.ts"

export interface IngestResult {
  content: string | ContentPart[] | undefined
  changed: boolean
  charsIn: number
  charsOut: number
  stashed?: string
}

export function profileForTool(tool: string, cfg: Config): TrimProfile {
  return cfg.trimProfiles[tool] ?? cfg.defaultTrimProfile
}

function textLength(content: string | readonly ContentPart[] | undefined): number {
  if (typeof content === "string") return content.length
  if (!Array.isArray(content)) return 0
  return content.reduce((n, part) => n + (typeof part.text === "string" ? part.text.length : 0), 0)
}

/**
 * Ingestion gate: deterministic, cache-safe reduction applied to a tool result
 * BEFORE it enters the conversation. Returns `changed: false` when untouched.
 */
export function applyIngest(
  tool: string,
  content: string | readonly ContentPart[] | undefined,
  cfg: Config,
  stash: Stash | undefined,
  sessionID: string,
  callID: string,
): IngestResult {
  const charsIn = textLength(content)
  if (!content || charsIn === 0) return { content: content as typeof content, changed: false, charsIn, charsOut: charsIn }

  const profile =
    tool === "shell"
      ? cfg.trimProfiles.shell
      : profileForTool(tool, cfg)

  // A stash only makes sense when content is plain text or all-text parts.
  const plain =
    typeof content === "string"
      ? content
      : Array.isArray(content) && content.every((p) => p?.type === "text")
        ? content.map((p) => p.text ?? "").join("\n")
        : undefined

  // First pass: decide whether trimming would happen without a pointer, so we
  // do not stash outputs that stay untouched.
  const probe = trimContent(content, { ...profile, tool })
  if (probe === undefined) {
    return { content: content as typeof content, changed: false, charsIn, charsOut: charsIn }
  }

  let pointer: string | undefined
  let stashed: string | undefined
  if (stash && plain !== undefined) {
    stashed = stash.save(sessionID, callID, tool, plain)
    if (stashed) pointer = `[omni-token-optimizer: full output saved locally at ${stashed}]`
  }

  const options = { ...profile, tool, pointer }
  let next: string | ContentPart[] | undefined
  if (typeof content === "string") {
    next = trimText(content, options)
  } else if (Array.isArray(content) && plain !== undefined && pointer) {
    const trimmed = trimText(plain, options)
    if (trimmed !== undefined) {
      // All-text parts: keep a single trimmed text part.
      next = [{ ...(content[0] as ContentPart), text: trimmed }]
    }
  } else {
    next = trimContent(content, options)
  }
  if (next === undefined) {
    return { content: content as typeof content, changed: false, charsIn, charsOut: charsIn }
  }
  return { content: next, changed: true, charsIn, charsOut: textLength(next), stashed }
}
