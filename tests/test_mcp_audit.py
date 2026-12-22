import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mcp_audit as m

ROOT = Path(__file__).resolve().parents[1]


class TestAudit(unittest.TestCase):
    def setUp(self):
        self.result = m.audit_config(ROOT / "fixtures" / "sample_mcp_config.json")
        self.by_name = {s["name"]: s for s in self.result["servers"]}

    def test_counts_and_overall(self):
        self.assertEqual(self.result["server_count"], 5)
        self.assertIn(self.result["overall_level"], ("high", "critical"))

    def test_env_values_never_shown(self):
        blob = json.dumps(self.result) + m.render_markdown(self.result)
        self.assertNotIn("FAKE-EXAMPLE-VALUE", blob)
        self.assertNotIn("FAKE-EXAMPLE", blob)
        self.assertIn("GITHUB_PERSONAL_ACCESS_TOKEN", self.by_name["github"]["env_var_names"])

    def test_shell_and_auto_approve_score_high(self):
        s = self.by_name["shell-helper"]
        self.assertGreaterEqual(s["score"], 45)
        rules = {f["rule"] for f in s["findings"]}
        self.assertIn("shell-command", rules)
        self.assertIn("auto-approved-tools", rules)

    def test_home_path_and_unpinned_flagged(self):
        s = self.by_name["filesystem-home"]
        self.assertIn("/Users/example", s["filesystem_paths"])
        rules = {f["rule"] for f in s["findings"]}
        self.assertIn("home-directory-path", rules)
        self.assertIn("unpinned-package", rules)
        self.assertIn("filesystem", s["tool_hints"])

    def test_cleartext_http_and_url_token_stripped(self):
        s = self.by_name["remote-notes"]
        self.assertTrue(any(f["rule"] == "cleartext-http" for f in s["findings"]))
        self.assertTrue(all("token" not in u for u in s["urls"]))

    def test_clean_config_is_low(self):
        clean = m.audit_config(ROOT / "fixtures" / "clean_mcp_config.json")
        self.assertEqual(clean["overall_level"], "low")

    def test_redact_arg(self):
        self.assertEqual(m.redact_arg("API_KEY=abc123"), "API_KEY=<redacted>")
        self.assertEqual(m.redact_arg("--port=9000"), "--port=9000")

    def test_secret_flag_value_redacted(self):
        cfg = {"command": "npx", "args": ["-y", "some-mcp", "--token", "s3cr3tValue123456",
                                          "--api-key", "anotherSecret999", "--port", "9000",
                                          "--header", "Authorization: Bearer tok_ABCDEF123"]}
        report = m.audit_server("leaky", cfg)
        blob = json.dumps(m.asdict(report))
        for secret in ("s3cr3tValue123456", "anotherSecret999", "tok_ABCDEF123"):
            self.assertNotIn(secret, blob)
        self.assertIn("9000", report.args)  # non-secret flag values stay visible
        self.assertIn("--token", report.args)

    def test_markdown_shape(self):
        md = m.render_markdown(self.result)
        self.assertIn("# MCP config audit", md)
        self.assertIn("| Server | Risk | Score |", md)

    def test_bad_config_raises(self):
        bad = ROOT / "fixtures" / "_bad_tmp.json"
        bad.write_text('{"nope": 1}', encoding="utf-8")
        try:
            with self.assertRaises(ValueError):
                m.audit_config(bad)
        finally:
            bad.unlink()


if __name__ == "__main__":
    unittest.main()
