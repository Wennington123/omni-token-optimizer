#!/usr/bin/env python3
"""
Local hook (zero LLM tokens, zero network, zero persistence) - Context Monitor v3

Reads the host hook payload on stdin (JSON) and estimates the transcript size.
Above OMNI_TOKEN_THRESHOLD it emits a one-time-ish notice pointing to
subskills/03-task-boundary-compaction.md and the host's native compaction.

The estimate uses the transcript file size (≈4 chars/token) instead of reading
the whole file on every tool call. It is deliberately rough and local.
"""

import json
import os
import sys

TOKEN_THRESHOLD = int(os.environ.get("OMNI_TOKEN_THRESHOLD", "120000"))
CHARS_PER_TOKEN = 4


def estimate_tokens(path: str) -> int:
    if not path:
        return 0
    try:
        return os.path.getsize(path) // CHARS_PER_TOKEN
    except OSError:
        return 0


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}

    tokens = estimate_tokens(str(payload.get("transcript_path", "") or ""))
    if tokens <= TOKEN_THRESHOLD:
        return 0

    print(
        json.dumps(
            {
                "suppressOutput": True,
                "systemMessage": (
                    f"[omni-token-optimizer] Estimated history of ~{tokens} tokens "
                    f"(limit: {TOKEN_THRESHOLD}). Compact at the next task boundary "
                    "(STAGE CLOSED / EVIDENCE IN USE) — subskills/03-task-boundary-compaction.md."
                ),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": (
                        f"[TOKEN_WARNING] Session history estimated at ~{tokens} tokens "
                        f"(limit: {TOKEN_THRESHOLD}). Prefer the host's native compaction at "
                        "the next task boundary; keep user intent pinned verbatim and never "
                        "rewrite a cached prefix."
                    ),
                },
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
