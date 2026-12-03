#!/usr/bin/env python3
"""Check a SpecStream MCP connection: initialize, then tools/list, for a preset.

  export SPECSTREAM_API_KEY=...
  python3 verify_mcp.py --preset search      # or links, dora, full

Exit code 0 when every expected tool is listed. Zero dependencies.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("SPECSTREAM_MCP_URL", "https://api.specstream.ai/mcp").split("?")[0]
EXPECTED = {
    "search": {"search_web", "read_pages", "list_web_searches", "get_web_search"},
    "links": {"check_domain_authority", "get_backlinks", "get_anchor_texts", "get_site_intelligence"},
    "dora": {"get_dora_subprocessors"},
    "full": {"search_web", "read_pages", "check_domain_authority", "get_dora_subprocessors"},
}
PROTOCOL = "2025-06-18"


def endpoint(preset: str) -> str:
    return BASE if preset == "full" else f"{BASE}?tools={preset}"


def parse_body(body: str, content_type: str) -> dict:
    """A Streamable HTTP reply is JSON, or an SSE stream whose last data line is the JSON reply."""
    if "text/event-stream" in content_type:
        data = [ln[5:].strip() for ln in body.splitlines() if ln.startswith("data:")]
        if not data:
            raise ValueError("empty event stream")
        body = data[-1]
    return json.loads(body)


def rpc(url: str, key: str, method: str, params: dict, rid: int, session: str | None = None) -> tuple[dict, str | None]:
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": PROTOCOL,
        "User-Agent": "mcp-web-data-starter/1.0",
    }
    if session:
        headers["Mcp-Session-Id"] = session
    req = urllib.request.Request(url, data=json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        msg = parse_body(r.read().decode(), r.headers.get("content-type", ""))
        return msg, r.headers.get("mcp-session-id") or session


def check(tools: list[str], preset: str) -> list[str]:
    """Expected tools that the server did not list."""
    return sorted(EXPECTED[preset] - set(tools))


def verify(preset: str, key: str) -> int:
    url = endpoint(preset)
    init, session = rpc(url, key, "initialize", {
        "protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "mcp-web-data-starter", "version": "1.0"},
    }, 1)
    server = init.get("result", {}).get("serverInfo", {})
    listed, _ = rpc(url, key, "tools/list", {}, 2, session)
    if "error" in listed:
        print(f"tools/list failed: {listed['error']}")
        return 1
    tools = [t["name"] for t in listed["result"]["tools"]]
    missing = check(tools, preset)
    print(f"{url}\nserver: {server.get('name', '?')} {server.get('version', '')}\n{len(tools)} tools: {', '.join(tools)}")
    if missing:
        print("missing: " + ", ".join(missing))
        return 1
    print("OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=list(EXPECTED), default="search")
    a = ap.parse_args(argv)
    key = os.environ.get("SPECSTREAM_API_KEY", "").strip()
    if not key:
        print("Set SPECSTREAM_API_KEY. A free account has $2 of credit and needs no card: https://specstream.ai/signup")
        return 2
    try:
        return verify(a.preset, key)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} from {endpoint(a.preset)}" + (" (check the key)" if e.code in (401, 403) else ""))
        return 1


if __name__ == "__main__":
    sys.exit(main())
