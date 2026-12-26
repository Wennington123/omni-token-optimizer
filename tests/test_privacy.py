import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "opencode"

NETWORK_PATTERNS = [
    r"\bfetch\s*\(",
    r"\bXMLHttpRequest\b",
    r"\bWebSocket\b",
    r"from\s+[\"']node:(http|https|http2|net|tls|dgram|dns)[\"']",
    r"require\([\"'](node:)?(http|https|http2|net|tls|dgram|dns)[\"']\)",
    r"\baxios\b",
    r"\bundici\b",
]


class PrivacyTests(unittest.TestCase):
    def test_plugin_sources_have_no_network_imports_or_calls(self):
        for path in sorted(PLUGIN.glob("*.ts")):
            text = path.read_text(encoding="utf-8")
            for pat in NETWORK_PATTERNS:
                self.assertIsNone(re.search(pat, text), f"{path.name} matches network pattern {pat!r}")

    def test_plugin_has_no_telemetry_endpoint_or_analytics(self):
        for path in sorted(PLUGIN.glob("*.ts")):
            text = path.read_text(encoding="utf-8").lower()
            for word in ("telemetry", "analytics", "sentry", "posthog", "mixpanel"):
                self.assertNotIn(word, text, f"{path.name} mentions {word}")

    def test_no_fetch_in_hooks(self):
        for path in sorted((ROOT / "hooks").glob("*.py")):
            text = path.read_text(encoding="utf-8")
            for pat in (r"\burllib\b", r"\brequests\b", r"\bhttpx\b", r"\bhttp\.client\b", r"\bsocket\."):
                self.assertIsNone(re.search(pat, text), f"{path.name} matches network pattern {pat!r}")

    def test_default_config_disables_stash_and_telemetry(self):
        text = (PLUGIN / "config.ts").read_text(encoding="utf-8")
        self.assertRegex(text, r"stash:\s*options\.stash === true \|\| env\.OMNI_STASH === \"1\"")
        self.assertIn('rawMode === "compat" || rawMode === "auto" ? rawMode : "safe"', text)


if __name__ == "__main__":
    unittest.main()
