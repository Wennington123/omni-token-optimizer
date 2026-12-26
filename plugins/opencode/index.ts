import { Plugin } from "@opencode/plugin"
import { type PluginOptions, priceFor, resolveConfig } from "./config.ts"
import { applyIngest } from "./ingest.ts"
import {
  applyBreakLater,
  applyCompactionElide,
  createPolicyState,
} from "./policy.ts"
import { createStash } from "./stash.ts"
import { estimateTokens } from "./trim.ts"

const BINARY_READ = /\.(pdf|png|jpe?g|gif|webp|avif|bmp|ico|tiff?)$/i

export default Plugin.define({
  id: "omni-token-optimizer",
  async setup(ctx: any) {
    const options = (ctx.options ?? {}) as PluginOptions
    const cfg = resolveConfig(options)
    const state = createPolicyState()
    const stash = createStash(cfg)
    const lastWarn = new Map<string, { tokens: number; at: number }>()

    const dbg = (msg: string) => {
      if (cfg.debug) console.log(`[omni-token-optimizer] ${msg}`)
    }

    // 04 · Minimal code context — cap only reads that did not pass an explicit
    // limit (safe default). Mode "compat" reproduces v2's hard cap.
    await ctx.tool.hook("execute.before", (event: any) => {
      if (!cfg.readWindow || event.tool !== "read") return
      const input = event.input as { path?: unknown; offset?: unknown; limit?: unknown } | undefined
      if (!input || typeof input.path !== "string" || BINARY_READ.test(input.path)) return
      const limit = typeof input.limit === "number" ? input.limit : undefined
      if (cfg.respectExplicitReadLimit && limit !== undefined) return
      if (!cfg.respectExplicitReadLimit && limit !== undefined && limit <= cfg.readWindow) return
      input.limit = cfg.readWindow
      if (typeof input.offset !== "number" || input.offset < 1) input.offset = 1
      dbg(`read window ${cfg.readWindow} on ${input.path}`)
    })

    // 02 · Ingestion gate — deterministic, cache-safe trim before the output
    // enters context. Zero model calls; original is kept only when the opt-in
    // local stash is enabled.
    await ctx.tool.hook("execute.after", (event: any) => {
      if (event.status !== "completed") return
      if (!cfg.trimTools.includes(event.tool)) return
      try {
        const result = applyIngest(
          event.tool,
          event.result?.content,
          cfg,
          stash,
          String(event.sessionID ?? "session"),
          String(event.id ?? `${event.tool}-${Date.now()}`),
        )
        if (!result.changed) return
        event.result = { ...event.result, content: result.content }
        state.trims += 1
        state.trimCharsIn += result.charsIn
        state.trimCharsOut += result.charsOut
        dbg(
          `trimmed ${event.tool} (${event.id}): ${result.charsIn} → ${result.charsOut} chars` +
            (result.stashed ? ` · stash ${result.stashed}` : ""),
        )
      } catch (err) {
        // fail-open: never break a tool result because the optimizer failed
        dbg(`ingest error: ${String(err)}`)
      }
    })

    // 03 · Context notice + break-later policy (mode "auto" only).
    // Nothing is persisted and nothing is sent anywhere.
    await ctx.session.hook("context", (event: any) => {
      try {
        const totalTokens =
          estimateTokens(event.messages) + estimateTokens(event.system) + estimateTokens(event.tools)

        if (cfg.debug) {
          const sessionID = String(event.sessionID ?? "")
          const prev = lastWarn.get(sessionID)
          const now = Date.now()
          const shouldWarn =
            totalTokens >= cfg.contextThreshold &&
            (!prev ||
              (totalTokens >= prev.tokens * cfg.contextRewarnRatio && now - prev.at >= cfg.contextRewarnMs))
          if (shouldWarn) {
            if (lastWarn.size > 200) lastWarn.clear()
            lastWarn.set(sessionID, { tokens: totalTokens, at: now })
            dbg(
              `context ~${totalTokens} tokens (threshold ${cfg.contextThreshold})` +
                ` · trims=${state.trims} chars=${state.trimCharsIn}→${state.trimCharsOut}` +
                ` · cuts=${state.cuts} cutTokens=${state.tokensCutTotal}`,
            )
          }
        }

        if (cfg.mode !== "auto") return
        const modelId = event.model?.id ?? event.model?.modelID
        const price = priceFor(modelId, cfg)
        if (!price) {
          dbg(`auto cut skipped: no price snapshot for model ${String(modelId)}`)
          return
        }
        const res = applyBreakLater({ messages: event.messages, totalTokens, cfg, price, state })
        if (res.changed) event.messages = res.messages
        if (res.cut) {
          dbg(
            `break-later cut: ${res.cut.refs} results, ${res.cut.removedTokens} tok removed,` +
              ` suffix ${res.cut.suffixTokens} tok, break-even ${res.cut.breakEvenTurns.toFixed(1)} turns`,
          )
        }
      } catch (err) {
        dbg(`context hook error: ${String(err)}`)
      }
    })

    // 03 · Compaction hook — elide old tool outputs before the native
    // summarizer sees them (auto/safe); zero model calls, deterministic.
    await ctx.session.hook("compaction", (event: any) => {
      if (cfg.mode === "compat") return
      try {
        const res = applyCompactionElide(event.messages, cfg)
        if (res.changed) {
          event.messages = res.messages
          dbg(`compaction pre-elided ${res.elided} old tool results`)
        }
      } catch (err) {
        dbg(`compaction hook error: ${String(err)}`)
      }
    })

    dbg(
      `v${cfg.version} loaded (mode=${cfg.mode}, trimTools=${cfg.trimTools.join(",")},` +
        ` readWindow=${cfg.readWindow || "off"}${cfg.respectExplicitReadLimit ? "" : " hard"},` +
        ` stash=${cfg.stash ? "on" : "off"}, breakLater=${cfg.mode === "auto" ? "on" : "off"})`,
    )

    return () => {
      lastWarn.clear()
      state.stubbed.clear()
    }
  },
})
