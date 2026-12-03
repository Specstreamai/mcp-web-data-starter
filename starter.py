#!/usr/bin/env python3
"""SpecStream MCP configs for 8 clients and 4 presets, and a one command installer.

  python3 starter.py generate                  # rewrite configs/ from the table below
  python3 starter.py install cursor --preset search [--global] [--dry-run]
  python3 starter.py show codex --preset links

Zero dependencies. The files in configs/ hold no key: remote clients read it from the
SPECSTREAM_API_KEY environment variable (VS Code asks for it once), and for the two
clients that cannot read the environment (Claude Desktop, Cline) the installer writes your
key from that variable into your local config.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "https://api.specstream.ai/mcp"
KEY_PLACEHOLDER = "YOUR_SPECSTREAM_API_KEY"
PRESETS = {
    "search": "search_web, read_pages, list_web_searches, get_web_search ($1 per 1,000 fast searches, $0.80 per 1,000 pages)",
    "links": "check_domain_authority, get_backlinks, get_anchor_texts, get_site_intelligence (own web index link graph)",
    "dora": "get_dora_subprocessors (EU DORA Register of Information B_05.01 and B_05.02 rows with LEIs)",
    "full": "every SpecStream tool: search, extract, research, link graph, DORA, lists and schedules",
}


def url(preset: str) -> str:
    return BASE if preset == "full" else f"{BASE}?tools={preset}"


def stdio_entry(preset: str) -> dict:
    """Claude Desktop starts local servers only. The full set runs through SpecStream's own
    stdio proxy on PyPI; a preset needs its ?tools= URL, so it runs through the mcp-remote bridge."""
    if preset == "full":
        return {"command": "uvx", "args": ["specstream-mcp-stdio"], "env": {"SPECSTREAM_API_KEY": KEY_PLACEHOLDER}}
    return {
        "command": "npx",
        "args": ["-y", "mcp-remote", url(preset), "--header", "Authorization:${SPECSTREAM_AUTH}"],
        "env": {"SPECSTREAM_AUTH": "Bearer " + KEY_PLACEHOLDER},
    }


# client: (project path, global path, top key, entry builder, format)
CLIENTS: dict[str, dict] = {
    "claude-code": {
        "file": ".mcp.json", "global": None, "key": "mcpServers", "fmt": "json",
        "entry": lambda p: {"type": "http", "url": url(p), "headers": {"Authorization": "Bearer ${SPECSTREAM_API_KEY}"}},
    },
    "claude-desktop": {
        "file": None, "global": "claude_desktop_config.json", "key": "mcpServers", "fmt": "json",
        "entry": stdio_entry,
    },
    "cursor": {
        "file": ".cursor/mcp.json", "global": "~/.cursor/mcp.json", "key": "mcpServers", "fmt": "json",
        "entry": lambda p: {"url": url(p), "headers": {"Authorization": "Bearer ${env:SPECSTREAM_API_KEY}"}},
    },
    "windsurf": {
        "file": None, "global": "~/.codeium/windsurf/mcp_config.json", "key": "mcpServers", "fmt": "json",
        "entry": lambda p: {"serverUrl": url(p), "headers": {"Authorization": "Bearer ${env:SPECSTREAM_API_KEY}"}},
    },
    "cline": {
        "file": None, "global": "cline_mcp_settings.json", "key": "mcpServers", "fmt": "json",
        "entry": lambda p: {"type": "streamableHttp", "url": url(p), "headers": {"Authorization": "Bearer " + KEY_PLACEHOLDER}, "disabled": False, "autoApprove": []},
    },
    "codex": {
        "file": None, "global": "~/.codex/config.toml", "key": "mcp_servers", "fmt": "toml",
        "entry": lambda p: {"url": url(p), "bearer_token_env_var": "SPECSTREAM_API_KEY"},
    },
    "opencode": {
        "file": "opencode.json", "global": "~/.config/opencode/opencode.json", "key": "mcp", "fmt": "json",
        "entry": lambda p: {"type": "remote", "url": url(p), "enabled": True, "oauth": False, "headers": {"Authorization": "Bearer {env:SPECSTREAM_API_KEY}"}},
    },
    "vscode": {
        "file": ".vscode/mcp.json", "global": None, "key": "servers", "fmt": "json",
        "entry": lambda p: {"type": "http", "url": url(p), "headers": {"Authorization": "Bearer ${input:specstream-api-key}"}},
    },
}
VSCODE_INPUT = {"type": "promptString", "id": "specstream-api-key", "description": "SpecStream API key", "password": True}
NAME = "specstream"


def global_path(client: str) -> Path:
    """Where the client keeps its user wide config on this machine."""
    g = CLIENTS[client]["global"]
    home = Path.home()
    if client == "claude-desktop":
        if sys.platform == "darwin":
            return home / "Library/Application Support/Claude" / g
        if sys.platform.startswith("win"):
            return home / "AppData/Roaming/Claude" / g
        return home / ".config/Claude" / g
    if client == "cline":
        sub = "globalStorage/saoudrizwan.claude-dev/settings"
        if sys.platform == "darwin":
            return home / "Library/Application Support/Code/User" / sub / g
        if sys.platform.startswith("win"):
            return home / "AppData/Roaming/Code/User" / sub / g
        return home / ".config/Code/User" / sub / g
    return Path(g).expanduser()


def document(client: str, preset: str) -> dict:
    c = CLIENTS[client]
    doc: dict = {c["key"]: {NAME: c["entry"](preset)}}
    if client == "vscode":
        doc = {"inputs": [VSCODE_INPUT], **doc}
    if client == "opencode":
        doc = {"$schema": "https://opencode.ai/config.json", **doc}
    return doc


def toml_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    return json.dumps(v)


def toml_block(entry: dict) -> str:
    return f"[mcp_servers.{NAME}]\n" + "".join(f"{k} = {toml_value(v)}\n" for k, v in entry.items())


def render(client: str, preset: str) -> str:
    c = CLIENTS[client]
    if c["fmt"] == "toml":
        return toml_block(c["entry"](preset))
    return json.dumps(document(client, preset), indent=2) + "\n"


def config_name(client: str) -> str:
    c = CLIENTS[client]
    return Path(c["file"] or c["global"]).name


def generate(root: Path = HERE / "configs") -> list[Path]:
    written = []
    for client in CLIENTS:
        for preset in PRESETS:
            path = root / client / preset / config_name(client)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(render(client, preset))
            written.append(path)
    return written


def merge_json(path: Path, client: str, preset: str, key: str | None = None) -> str:
    current = json.loads(path.read_text() or "{}") if path.exists() else {}
    new = document(client, preset)
    entry = new.get("mcpServers", {}).get(NAME, {})
    before = json.dumps(current.get("mcpServers", {}).get(NAME, {}))
    old = re.search(r"Bearer ([^\"\\\\]+)|\"SPECSTREAM_API_KEY\": \"([^\"]+)\"", before)
    old_key = next((g for g in old.groups() if g), None) if old else None
    if old_key in (KEY_PLACEHOLDER, "${env:SPECSTREAM_API_KEY}", "{env:SPECSTREAM_API_KEY}", "${SPECSTREAM_API_KEY}"):
        old_key = None
    fill = key or old_key
    if fill and KEY_PLACEHOLDER in json.dumps(entry):
        new["mcpServers"][NAME] = json.loads(json.dumps(entry).replace(KEY_PLACEHOLDER, fill))
    for k, v in new.items():
        if isinstance(v, dict):
            current.setdefault(k, {}).update(v)
        elif k == "inputs":
            ids = {i.get("id") for i in current.get("inputs", [])}
            current.setdefault("inputs", []).extend(i for i in v if i["id"] not in ids)
        else:
            current.setdefault(k, v)
    return json.dumps(current, indent=2) + "\n"


def merge_toml(path: Path, preset: str) -> str:
    text = path.read_text() if path.exists() else ""
    block = toml_block(CLIENTS["codex"]["entry"](preset))
    head = f"[mcp_servers.{NAME}]"
    if head in text:
        start = text.index(head)
        nxt = text.find("\n[", start + len(head))
        text = text[:start] + block + (text[nxt + 1:] if nxt != -1 else "")
        return text
    return (text.rstrip("\n") + "\n\n" if text.strip() else "") + block


def install(client: str, preset: str, use_global: bool, dry_run: bool, cwd: Path | None = None) -> Path:
    c = CLIENTS[client]
    if use_global or not c["file"]:
        path = global_path(client)
    else:
        path = (cwd or Path.cwd()) / c["file"]
    key = os.environ.get("SPECSTREAM_API_KEY", "").strip() or None
    out = merge_toml(path, preset) if c["fmt"] == "toml" else merge_json(path, client, preset, key)
    if dry_run:
        print(f"# {path}\n{out.replace(key, '***') if key else out}")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".bak"))
    path.write_text(out)
    print(f"SpecStream ({preset}) added to {path}")
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("generate", help="rewrite configs/")
    for name in ("install", "show"):
        p = sub.add_parser(name)
        p.add_argument("client", choices=list(CLIENTS))
        p.add_argument("--preset", choices=list(PRESETS), default="full")
        if name == "install":
            p.add_argument("--global", dest="use_global", action="store_true", help="user wide config, not this project")
            p.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "generate":
        print(f"wrote {len(generate())} configs")
    elif a.cmd == "show":
        print(render(a.client, a.preset), end="")
    else:
        install(a.client, a.preset, a.use_global, a.dry_run)
        print("Next: export SPECSTREAM_API_KEY=... then python3 verify_mcp.py --preset " + a.preset)
    return 0


if __name__ == "__main__":
    sys.exit(main())
