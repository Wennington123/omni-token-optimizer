import test from "node:test"
import assert from "node:assert/strict"
import {
  charWindow,
  collapseProgress,
  collapseRepeats,
  estimateTokens,
  stripAnsi,
  trimContent,
  trimText,
} from "../plugins/opencode/trim.ts"

const base = { maxChars: 6000, maxLines: 160, headLines: 40, tailLines: 30, maxErrorLines: 10 }

test("stripAnsi removes color and cursor sequences", () => {
  assert.equal(stripAnsi("\x1b[31merror\x1b[0m \x1b[2Kok"), "error ok")
})

test("collapseProgress keeps the final carriage-return state", () => {
  const text = "downloading 10%\rdownloading 50%\rdone\nnext"
  assert.equal(collapseProgress(text), "done\nnext")
})

test("collapseRepeats collapses runs of three or more", () => {
  assert.deepEqual(collapseRepeats(["a", "a", "b", "c", "c", "c", "d"]), [
    "a",
    "a",
    "b",
    "c",
    "[... line repeated ×3 ...]",
    "d",
  ])
})

test("trimText leaves short text untouched", () => {
  assert.equal(trimText("hello\nworld", base), undefined)
})

test("trimText handles a single huge line (JSON/minified output)", () => {
  const text = "x".repeat(50_000)
  const out = trimText(text, base)
  assert.ok(out)
  assert.ok(out!.length < 10_000, `expected trimmed output, got ${out!.length}`)
  assert.match(out!, /elided/)
  assert.match(out!, /50000/)
})

test("trimText keeps head, tail and error lines", () => {
  const lines = Array.from({ length: 500 }, (_, i) =>
    i === 250 ? "ERROR: boom" : `line ${i} ${"a".repeat(80)}`,
  )
  const out = trimText(lines.join("\n"), { ...base, maxChars: 20_000, maxLines: 100 })
  assert.ok(out)
  assert.match(out!, /^line 0 /)
  assert.match(out!, /ERROR: boom/)
  assert.match(out!, /line 499 /)
  assert.match(out!, /elided/)
  assert.ok(!out!.includes("line 250 ") || out!.includes("ERROR: boom"))
})

test("trimText appends the stash pointer only when provided", () => {
  const text = Array.from({ length: 300 }, (_, i) => `line ${i} ${"z".repeat(60)}`).join("\n")
  const out = trimText(text, { ...base, pointer: "[full: /tmp/x.txt]" })
  assert.ok(out?.endsWith("[full: /tmp/x.txt]"))
})

test("trimText must not return unchanged or longer text", () => {
  const text = Array.from({ length: 200 }, (_, i) => `l${i}`).join("\n") // ~800 chars, 200 lines
  const out = trimText(text, { ...base, maxChars: 100_000, maxLines: 100 })
  assert.ok(out)
  assert.ok(out!.length < text.length)
})

test("trimContent skips lists containing attachments", () => {
  const content = [
    { type: "text", text: "x".repeat(50_000) },
    { type: "media", media: {} },
  ]
  assert.equal(trimContent(content, base), undefined)
})

test("trimContent trims text parts and keeps other fields", () => {
  const content = [{ type: "text", text: "y".repeat(50_000), extra: 1 }]
  const out = trimContent(content, base)
  assert.ok(Array.isArray(out))
  assert.equal((out as any[])[0].extra, 1)
  assert.ok((out as any[])[0].text.length < 10_000)
})

test("charWindow keeps head and tail under budget", () => {
  const out = charWindow("a".repeat(10_000) + "TAIL", 2000)
  assert.ok(out.length < 2100)
  assert.ok(out.endsWith("TAIL"))
  assert.match(out, /elided/)
})

test("estimateTokens is a rough chars/4 and skips metadata/native", () => {
  const msg = [{ role: "user", content: [{ type: "text", text: "a".repeat(4000) }], metadata: { x: "y".repeat(4000) } }]
  // 4008 chars across text + role/type labels → 1002
  assert.equal(estimateTokens(msg), 1002)
})
