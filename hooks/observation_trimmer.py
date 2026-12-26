#!/usr/bin/env python3
"""
Local hook (zero LLM tokens) - Observation Trimmer v3

Deterministic, cache-safe ingestion-gate trimming for custom Python agents:
head + error lines + tail, ANSI/carriage-return cleanup, repeated-line
collapse and a character fallback for single-line (minified JSON) outputs.

Reads the raw tool output on stdin and writes the trimmed text on stdout.
Never modifies the original on disk; when the input is short or dense it
passes through unchanged.
"""

import os
import re
import sys

ANSI_RE = re.compile(
    r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-Z\\-_])"
)
ERROR_RE = re.compile(
    r"error|exception|failed|fatal|traceback|panic|assertionerror|exit code|exit status|segmentation fault|not found|denied",
    re.IGNORECASE,
)


def _num(name: str, default: int) -> int:
    try:
        value = int(os.environ.get(name, ""))
        return value if value > 0 else default
    except ValueError:
        return default


MAX_CHARS = _num("OMNI_TRIM_MAX_CHARS", 6000)
MAX_LINES = _num("OMNI_TRIM_MAX_LINES", 160)
HEAD_LINES = _num("OMNI_TRIM_HEAD_LINES", 40)
TAIL_LINES = _num("OMNI_TRIM_TAIL_LINES", 30)
MAX_ERROR_LINES = _num("OMNI_TRIM_MAX_ERROR_LINES", 10)


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def collapse_progress(text: str) -> str:
    if "\r" not in text:
        return text
    lines = []
    for line in re.split(r"\r?\n", text):
        if "\r" in line:
            parts = [p for p in line.split("\r") if p]
            line = parts[-1] if parts else ""
        lines.append(line)
    return "\n".join(lines)


def collapse_repeats(lines: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(lines):
        j = i + 1
        while j < len(lines) and lines[j] == lines[i]:
            j += 1
        run = j - i
        if run >= 3:
            out.extend([lines[i], f"[... line repeated ×{run} ...]"])
        else:
            out.extend(lines[i:j])
        i = j
    return out


def char_window(text: str, max_chars: int, pointer: str = "") -> str:
    if len(text) <= max_chars:
        return text
    budget = max(200, max_chars - (len(pointer) + 1 if pointer else 0) - 120)
    head_len = int(budget * 0.6)
    tail_len = budget - head_len
    marker = (
        f"\n[... omni-token-optimizer: {len(text) - head_len - tail_len} of {len(text)} chars elided ...]\n"
    )
    out = text[:head_len] + marker + text[-tail_len:]
    return f"{out}\n{pointer}" if pointer else out


def trim_observation(text: str, pointer: str = "") -> str:
    if not text:
        return text
    normalized = collapse_progress(strip_ansi(text))
    lines = normalized.split("\n")
    over_chars = len(normalized) > MAX_CHARS
    over_lines = len(lines) > MAX_LINES
    if not over_chars and not over_lines:
        return normalized if len(normalized) != len(text) else text

    if over_lines:
        head = lines[:HEAD_LINES]
        tail = lines[-TAIL_LINES:]
        middle = lines[HEAD_LINES : len(lines) - TAIL_LINES]
        errors = [line for line in middle if ERROR_RE.search(line)][:MAX_ERROR_LINES]
        marker = f"[... omni-token-optimizer: {max(0, len(middle) - len(errors))} lines elided ...]"
        error_block = (
            [f"[... {len(errors)} error line(s) kept from the middle ...]", *errors]
            if errors
            else []
        )
        pointer_len = len(pointer) + 1 if pointer else 0
        fixed_len = len(marker) + len("\n".join(error_block)) + pointer_len + 16
        budget = max(200, MAX_CHARS - fixed_len)
        head_budget = int(budget * 0.6)
        tail_budget = budget - head_budget

        def pick(source: list[str], limit: int, from_end: bool) -> list[str]:
            picked: list[str] = []
            used = 0
            seq = list(reversed(source)) if from_end else source
            for line in seq:
                cost = len(line) + 1
                if used + cost > limit:
                    if not picked:
                        picked.append(line[: max(0, limit - 1)])
                    break
                picked.append(line)
                used += cost
            return list(reversed(picked)) if from_end else picked

        kept = pick(head, head_budget, False) + error_block + [marker] + pick(tail, tail_budget, True)
        out = "\n".join(collapse_repeats(kept))
        if len(out) > MAX_CHARS:
            out = char_window(out, MAX_CHARS)
    else:
        out = char_window(normalized, MAX_CHARS)

    if pointer:
        out = f"{out}\n{pointer}"
    return out if len(out) < len(text) else text


if __name__ == "__main__":
    raw_input = sys.stdin.read()
    sys.stdout.write(trim_observation(raw_input))
