import { mkdirSync, readdirSync, statSync, unlinkSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"
import type { Config } from "./config.ts"

export interface Stash {
  dir: string
  save(sessionID: string, callID: string, tool: string, text: string): string | undefined
  cleanup(): void
}

const safe = (s: string) => s.replace(/[^a-zA-Z0-9._-]+/g, "_").slice(0, 80) || "x"

/** Opt-in local stash of full tool outputs. Off by default; never sent anywhere. */
export function createStash(cfg: Config): Stash | undefined {
  if (!cfg.stash) return undefined
  const base = cfg.stashDir || join(process.env.XDG_DATA_HOME || join(homedir(), ".local", "share"), "opencode", "omni", "stash")
  try {
    mkdirSync(base, { recursive: true, mode: 0o700 })
  } catch {
    return undefined
  }

  const cleanup = () => {
    try {
      const cutoff = Date.now() - cfg.stashTtlHours * 3600_000
      for (const name of readdirSync(base)) {
        const path = join(base, name)
        try {
          if (statSync(path).mtimeMs < cutoff) unlinkSync(path)
        } catch {
          // best-effort cleanup
        }
      }
    } catch {
      // ignore
    }
  }
  cleanup()

  return {
    dir: base,
    save(sessionID, callID, tool, text) {
      try {
        const path = join(base, `${safe(sessionID)}-${safe(callID)}-${safe(tool)}.txt`)
        writeFileSync(path, text, { encoding: "utf8", mode: 0o600 })
        return path
      } catch {
        return undefined
      }
    },
    cleanup,
  }
}
