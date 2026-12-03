import json
import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import starter  # noqa: E402


class Configs(unittest.TestCase):
    def test_eight_clients_four_presets(self):
        self.assertEqual(len(starter.CLIENTS), 8)
        self.assertEqual(set(starter.PRESETS), {"search", "links", "dora", "full"})

    def test_committed_configs_match_generator(self):
        with tempfile.TemporaryDirectory() as d:
            written = starter.generate(Path(d))
            self.assertEqual(len(written), 32)
            for path in written:
                committed = ROOT / "configs" / path.relative_to(d)
                self.assertEqual(committed.read_text(), path.read_text(), committed)

    def test_every_config_parses_and_points_at_its_preset(self):
        for client in starter.CLIENTS:
            for preset in starter.PRESETS:
                text = starter.render(client, preset)
                doc = tomllib.loads(text) if starter.CLIENTS[client]["fmt"] == "toml" else json.loads(text)
                if client == "claude-desktop":
                    entry = doc["mcpServers"]["specstream"]
                    self.assertEqual((entry["command"], entry["args"]), ("uvx", starter.STDIO_ARGS))
                    self.assertEqual(entry["env"].get("SPECSTREAM_MCP_TOOLS"), None if preset == "full" else preset)
                    continue
                want = "https://api.specstream.ai/mcp" + ("" if preset == "full" else f"?tools={preset}")
                self.assertIn(json.dumps(want), json.dumps(doc), (client, preset))

    def test_no_config_holds_a_key(self):
        for path in (ROOT / "configs").rglob("*"):
            if path.is_file():
                text = path.read_text().replace(starter.KEY_PLACEHOLDER, "")
                self.assertNotRegex(text, r"Bearer [A-Za-z0-9_]{8,}", path)


class Install(unittest.TestCase):
    def test_merge_keeps_other_servers_and_backs_up(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / ".cursor/mcp.json"
            cfg.parent.mkdir()
            cfg.write_text(json.dumps({"mcpServers": {"other": {"url": "https://x"}}}))
            starter.install("cursor", "links", use_global=False, dry_run=False, cwd=Path(d))
            doc = json.loads(cfg.read_text())
            self.assertEqual(set(doc["mcpServers"]), {"other", "specstream"})
            self.assertTrue(doc["mcpServers"]["specstream"]["url"].endswith("?tools=links"))
            self.assertTrue((Path(d) / ".cursor/mcp.json.bak").exists())

    def test_vscode_input_added_once(self):
        with tempfile.TemporaryDirectory() as d:
            for _ in range(2):
                starter.install("vscode", "search", use_global=False, dry_run=False, cwd=Path(d))
            doc = json.loads((Path(d) / ".vscode/mcp.json").read_text())
            self.assertEqual(len(doc["inputs"]), 1)

    def test_codex_toml_block_replaced_not_duplicated(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "config.toml"
            cfg.write_text('model = "x"\n\n[mcp_servers.specstream]\nurl = "old"\n\n[mcp_servers.other]\ncommand = "y"\n')
            doc = tomllib.loads(starter.merge_toml(cfg, "dora"))
            self.assertEqual(doc["mcp_servers"]["specstream"]["url"], "https://api.specstream.ai/mcp?tools=dora")
            self.assertEqual(doc["mcp_servers"]["specstream"]["bearer_token_env_var"], "SPECSTREAM_API_KEY")
            self.assertEqual(doc["mcp_servers"]["other"]["command"], "y")
            self.assertEqual(doc["model"], "x")

    def test_claude_desktop_gets_key_from_environment_and_keeps_it(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "claude_desktop_config.json"
            with mock.patch.dict(os.environ, {"SPECSTREAM_API_KEY": "sk_test_123"}), mock.patch.object(starter, "global_path", return_value=cfg):
                starter.install("claude-desktop", "search", use_global=True, dry_run=False)
            entry = json.loads(cfg.read_text())["mcpServers"]["specstream"]
            self.assertEqual(entry["env"]["SPECSTREAM_MCP_TOOLS"], "search")
            self.assertEqual(entry["env"]["SPECSTREAM_API_KEY"], "sk_test_123")
            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(starter, "global_path", return_value=cfg):
                starter.install("claude-desktop", "full", use_global=True, dry_run=False)
            entry = json.loads(cfg.read_text())["mcpServers"]["specstream"]
            self.assertEqual(entry["args"], starter.STDIO_ARGS)
            self.assertNotIn("SPECSTREAM_MCP_TOOLS", entry["env"])
            self.assertEqual(entry["env"]["SPECSTREAM_API_KEY"], "sk_test_123")

    def test_cline_header_filled_and_placeholder_without_key(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "cline_mcp_settings.json"
            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(starter, "global_path", return_value=cfg):
                starter.install("cline", "dora", use_global=True, dry_run=False)
            self.assertEqual(json.loads(cfg.read_text())["mcpServers"]["specstream"]["headers"]["Authorization"], "Bearer YOUR_SPECSTREAM_API_KEY")
            with mock.patch.dict(os.environ, {"SPECSTREAM_API_KEY": "sk_live_9"}), mock.patch.object(starter, "global_path", return_value=cfg):
                starter.install("cline", "dora", use_global=True, dry_run=False)
            entry = json.loads(cfg.read_text())["mcpServers"]["specstream"]
            self.assertEqual(entry["headers"]["Authorization"], "Bearer sk_live_9")
            self.assertEqual(entry["type"], "streamableHttp")

if __name__ == "__main__":
    unittest.main()
