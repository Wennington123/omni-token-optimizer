import test from "node:test"
import assert from "node:assert/strict"
import { resolveConfig } from "../plugins/opencode/config.ts"
import { estimateTokens } from "../plugins/opencode/trim.ts"
import {
  applyBreakLater,
  applyCompactionElide,
  breakEvenTurns,
  collectToolResults,
  createPolicyState,
  rewriteToolResults,
  stubText,
} from "../plugins/opencode/policy.ts"

function toolMsg(id: string, text: string, name = "shell") {
  return {
    role: "tool",
    content: [{ type: "tool-result", id, name, result: { type: "content", value: [{ type: "text", text }] } }],
  }
}
function textMsg(role: string, text: string) {
  return { role, content: [{ type: "text", text }] }
}

function longConversation(n: number, size = 4000) {
  const msgs: any[] = [textMsg("user", "fix the bug")]
  for (let i = 0; i < n; i++) {
    msgs.push({
      role: "assistant",
      content: [
        { type: "reasoning", text: "thinking " + i },
        { type: "tool-call", id: `c${i}`, name: "shell", input: { command: "run" } },
      ],
    })
    msgs.push(toolMsg(`c${i}`, `output ${i} ` + "z".repeat(size)))
  }
  return msgs
}

test("collectToolResults counts text results and skips media parts", () => {
  const msgs: any[] = [
    textMsg("user", "hi"),
    toolMsg("a", "hello"),
    {
      role: "token",
      content: [
        {
          type: "tool-result",
          id: "b",
          name: "read",
          result: { type: "content", value: [{ type: "text", text: "x" }, { type: "media", media: {} }, { type: "text", text: "y" }] },
        },
      ],
    },
  ]
  const refs = collectToolResults(msgs)
  assert.deepEqual(refs.map((r) => r.text), ["hello", "x", "y"])
  assert.equal(refs[1].id, "read:b#0")
  assert.equal(refs[2].id, "read:b#2")
})

test("rewriteToolResults replaces only text and preserves everything else", () => {
  const msgs = longConversation(3)
  const out = rewriteToolResults(msgs, (ref) => (ref.order === 0 ? "STUB" : undefined))
  assert.equal(out.changed, true)
  assert.equal(msgs[2].role, "tool")
  assert.equal((out.messages as any)[2].content[0].result.value[0].text, "STUB")
  assert.notEqual(msgs[2].content[0].result.value[0].text, "STUB")
  // media parts in a mixed result survive
  const mixed: any[] = [
    {
      role: "tool",
      content: [
        {
          type: "tool-result",
          id: "m",
          name: "read",
          result: { type: "content", value: [{ type: "text", text: "long".repeat(500) }, { type: "media", media: { a: 1 } }] },
        },
      ],
    },
  ]
  const rewritten = rewriteToolResults(mixed, (ref) => (ref.order === 0 ? "S" : undefined))
  assert.equal(rewritten.changed, true)
  const val = (rewritten.messages[0] as any).content[0].result.value
  assert.equal(val[0].text, "S")
  assert.deepEqual(val[1], { type: "media", media: { a: 1 } })
  // user message untouched by identity
  const res2 = rewriteToolResults(msgs, () => undefined)
  assert.equal(res2.changed, false)
  assert.equal((res2.messages as any)[0], (msgs[0] as any))
})

test("breakEvenTurns uses fresh/cache price ratio", () => {
  const ds = { in: 0.15, cacheRead: 0.003, cacheWrite: 0, out: 0.6, limit: 100 }
  const kimi = { in: 2, cacheRead: 0.2, cacheWrite: 2, out: 10, limit: 60 }
  assert.equal(breakEvenTurns(ds, 50_000, 50_000), 49)
  assert.equal(breakEvenTurns(kimi, 50_000, 50_000), 9)
  assert.equal(breakEvenTurns({ ...ds, cacheRead: 0 }, 1, 1), Number.POSITIVE_INFINITY)
})

test("applyBreakLater does not cut below threshold or for unknown prices", () => {
  const cfg = resolveConfig({ mode: "auto", contextThreshold: 1000 })
  const state = createPolicyState()
  const msgs = longConversation(20)
  const noPrice = applyBreakLater({ messages: msgs, totalTokens: 500_000, cfg, price: undefined, state })
  assert.equal(noPrice.changed, false)
  const lowContext = applyBreakLater({
    messages: msgs,
    totalTokens: 500, // below threshold
    cfg,
    price: cfg.prices["kimi-k3.1-pro"],
    state,
  })
  assert.equal(lowContext.changed, false)
  assert.equal(state.cuts, 0)
})

test("applyBreakLater cuts on Kimi (cheap ratio) but not DeepSeek (expensive ratio)", () => {
  const msgs = longConversation(20)
  const total = estimateTokens(msgs) + 1000
  const dsCfg = resolveConfig({ mode: "auto", contextThreshold: 5_000 })
  const dsState = createPolicyState()
  const ds = applyBreakLater({ messages: msgs, totalTokens: total, cfg: dsCfg, price: dsCfg.prices["deepseek-v4.1-flash"], state: dsState })
  assert.equal(ds.changed, false)
  assert.equal(dsState.cuts, 0)

  const kCfg = resolveConfig({ mode: "auto", contextThreshold: 5_000 })
  const kState = createPolicyState()
  const k = applyBreakLater({ messages: msgs, totalTokens: total, cfg: kCfg, price: kCfg.prices["kimi-k3.1-pro"], state: kState })
  assert.equal(k.changed, true)
  assert.equal(kState.cuts, 1)
  assert.ok(k.cut && k.cut.removedTokens >= 1000)
  // user + recent tool results untouched
  const kMsgs = k.messages as any[]
  assert.deepEqual(kMsgs[0], msgs[0])
  assert.ok(JSON.stringify(kMsgs[kMsgs.length - 1]).includes("z".repeat(100)))
  // oldest tool result is stubbed
  const firstToolText = kMsgs[2].content[0].result.value[0].text
  assert.match(firstToolText, /omni-token-optimizer v3: old tool output elided/)
  assert.equal(firstToolText, stubText({ tool: "shell", text: msgs[2].content[0].result.value[0].text.length ? "output 0 " + "z".repeat(4000) : "" }))
  // deterministic replay on the original messages: same output
  const k2 = applyBreakLater({ messages: msgs, totalTokens: total, cfg: kCfg, price: kCfg.prices["kimi-k3.1-pro"], state: kState })
  assert.equal(k2.changed, true)
  assert.equal(JSON.stringify(k2.messages), JSON.stringify(k.messages))
  // cooldown: new messages do not create a second cut immediately
  const grown = [...msgs, textMsg("assistant", "ok"), toolMsg("new1", "small")]
  const k3 = applyBreakLater({ messages: grown, totalTokens: total + 100, cfg: kCfg, price: kCfg.prices["kimi-k3.1-pro"], state: kState })
  assert.equal(k3.changed, true)
  assert.equal(k3.cut, undefined)
  assert.equal(kState.cuts, 1)
})

test("applyCompactionElide stubs old results and keeps recent ones", () => {
  const cfg = resolveConfig({ mode: "safe" })
  const msgs = longConversation(12)
  const res = applyCompactionElide(msgs, cfg)
  assert.equal(res.changed, true)
  assert.ok(res.elided > 0)
  const out = res.messages as any[]
  const last = out[out.length - 1].content[0].result.value[0].text
  assert.ok(last.includes("z".repeat(100)))
  const first = out[2].content[0].result.value[0].text
  assert.match(first, /elided/)
  // disabled option -> no change
  const off = resolveConfig({ mode: "compat" })
  assert.equal(applyCompactionElide(msgs, off).changed, false)
})
