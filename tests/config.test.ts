import test from "node:test"
import assert from "node:assert/strict"
import { DEFAULT_PRICES, priceFor, resolveConfig } from "../plugins/opencode/config.ts"

test("default mode is safe: ingestion on, history cuts off, stash off", () => {
  const cfg = resolveConfig({}, {})
  assert.equal(cfg.mode, "safe")
  assert.equal(cfg.stash, false)
  assert.equal(cfg.breakLater.compactionElide, true)
  assert.equal(cfg.contextThreshold, 120_000)
  assert.deepEqual(cfg.trimTools, ["shell", "webfetch", "task"])
  assert.equal(cfg.readWindow, 120)
  assert.equal(cfg.respectExplicitReadLimit, true)
})

test("compat reproduces v2 behavior", () => {
  const cfg = resolveConfig({ mode: "compat" }, {})
  assert.equal(cfg.mode, "compat")
  assert.equal(cfg.respectExplicitReadLimit, false)
  assert.deepEqual(cfg.trimTools, ["shell"])
  assert.equal(cfg.contextThreshold, 8000)
  assert.equal(cfg.breakLater.compactionElide, false)
})

test("env and options parse read window, trim tools and prices", () => {
  assert.equal(resolveConfig({}, { OMNI_READ_WINDOW: "0" }).readWindow, 0)
  assert.equal(resolveConfig({ readWindow: 200 }, {}).readWindow, 200)
  assert.deepEqual(resolveConfig({}, { OMNI_TRIM_TOOLS: "shell, grep" }).trimTools, ["shell", "grep"])
  assert.deepEqual(resolveConfig({}, { OMNI_TRIM_TOOLS: "" }).trimTools, ["shell", "webfetch", "task"])
  const withPrices = resolveConfig({}, { OMNI_PRICES: JSON.stringify({ "my-model": { in: 1, cacheRead: 0.1, cacheWrite: 0, out: 2, limit: 50 } }) })
  assert.equal(priceFor("provider/my-model", withPrices)?.in, 1)
  assert.equal(resolveConfig({ prices: { x: { in: 2, cacheRead: 0.2, cacheWrite: 0, out: 4, limit: 10 } } }, {}).prices.x.in, 2)
})

test("price snapshot has the five Go models with expected ratios", () => {
  assert.equal(DEFAULT_PRICES["deepseek-v4.1-flash"].in / DEFAULT_PRICES["deepseek-v4.1-flash"].cacheRead, 50)
  assert.equal(DEFAULT_PRICES["kimi-k3.1-pro"].in / DEFAULT_PRICES["kimi-k3.1-pro"].cacheRead, 10)
  assert.equal(priceFor("opencode-go/glm-5.3", resolveConfig({}, {}))?.limit, 200)
  assert.equal(priceFor("unknown", resolveConfig({}, {})), undefined)
})

test("auto mode keeps safe defaults and turns breakLater on", () => {
  const cfg = resolveConfig({ mode: "auto" }, {})
  assert.equal(cfg.mode, "auto")
  assert.equal(cfg.breakLater.keepRecentToolResults, 8)
  assert.equal(cfg.breakLater.breakEvenMaxTurns, 20)
  assert.equal(cfg.stash, false)
})
