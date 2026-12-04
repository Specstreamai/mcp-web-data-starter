# MCP web data starter

Give Claude Code, Claude Desktop, Cursor, Windsurf, Cline, Codex, OpenCode or VS Code Copilot live web search, page reading, a backlink and authority graph, and EU DORA subprocessor data, with one command or one copied file.

Every config points at the hosted SpecStream MCP server, `https://api.specstream.ai/mcp` (Streamable HTTP, Bearer key or OAuth), listed on the official MCP Registry as `ai.specstream/specstream`.

## 1. Get a key

Create a free account at [specstream.ai/signup](https://specstream.ai/signup): $2 of credit, no card, enough for 2,000 fast searches or 2,500 pages. For more, $49 once buys 80,000 fast searches that never expire at [specstream.ai/deals](https://specstream.ai/deals). Then copy a key from **Agents & API** and keep it in your shell:

```sh
export SPECSTREAM_API_KEY=...
```

## 2. Install in one command

```sh
curl -fsSL https://raw.githubusercontent.com/Specstreamai/mcp-web-data-starter/main/install.sh | sh -s -- <client> <preset>
```

| Client | `<client>` | File it writes |
|---|---|---|
| Claude Code | `claude-code` | `.mcp.json` (or `claude mcp add` when the CLI is on your PATH) |
| Claude Desktop | `claude-desktop` | `claude_desktop_config.json`, through SpecStream's `specstream-mcp-stdio` proxy on PyPI, preset set by `SPECSTREAM_MCP_TOOLS` |
| Cursor | `cursor` | `.cursor/mcp.json`, or `~/.cursor/mcp.json` with `--global` |
| Windsurf | `windsurf` | `~/.codeium/windsurf/mcp_config.json` |
| Cline | `cline` | `cline_mcp_settings.json` (Streamable HTTP) |
| OpenAI Codex CLI | `codex` | `~/.codex/config.toml` |
| OpenCode | `opencode` | `opencode.json`, or `~/.config/opencode/opencode.json` with `--global` |
| VS Code Copilot | `vscode` | `.vscode/mcp.json` (asks for the key once, stores it encrypted) |

The installer merges into the file you already have, keeps your other servers and saves the old file as `.bak`. Add `--dry-run` to print the result first. From a clone: `python3 starter.py install cursor --preset search`.

## 3. Pick a preset

A preset lists only the tools a job needs, so the agent reads a smaller tool list and calls the right tool.

| Preset | URL | Tools | Price |
|---|---|---|---|
| `search` | `/mcp?tools=search` | `search_web`, `read_pages`, `list_web_searches`, `get_web_search` | $1 per 1,000 fast searches, $0.80 per 1,000 pages |
| `links` | `/mcp?tools=links` | `check_domain_authority`, `get_backlinks`, `get_anchor_texts`, `get_site_intelligence`, from SpecStream's own web index of 223.9 million scored domains | from $0.50 per 1,000 authority calls |
| `dora` | `/mcp?tools=dora` | `get_dora_subprocessors`: a vendor's subprocessors as DORA Register of Information `B_05.01` and `B_05.02` rows with GLEIF LEIs | $0.05 a lookup |
| `full` | `/mcp` | everything above, plus deep research, cited reports, saved lists, schedules and exports | per call |

Every ready file is in [`configs/<client>/<preset>/`](configs). None holds a key.

## 4. Check the connection

```sh
python3 verify_mcp.py --preset links      # Python 3.9+, no dependencies
node verify_mcp.mjs --preset links        # Node 18+
```

```text
https://api.specstream.ai/mcp?tools=links
server: specstream 1.4.0
4 tools: check_domain_authority, get_backlinks, get_anchor_texts, get_site_intelligence
OK
```

It runs the MCP `initialize` handshake and `tools/list`, and exits 0 only when every tool of the preset is listed.

## Copy by hand

**Claude Code**

```sh
claude mcp add --transport http specstream "https://api.specstream.ai/mcp?tools=search" \
  --header "Authorization: Bearer $SPECSTREAM_API_KEY"
```

**Cursor** `.cursor/mcp.json`

```json
{
  "mcpServers": {
    "specstream": {
      "url": "https://api.specstream.ai/mcp?tools=search",
      "headers": { "Authorization": "Bearer ${env:SPECSTREAM_API_KEY}" }
    }
  }
}
```

**Codex CLI** `~/.codex/config.toml`

```toml
[mcp_servers.specstream]
url = "https://api.specstream.ai/mcp?tools=search"
bearer_token_env_var = "SPECSTREAM_API_KEY"
```

**Claude Desktop** starts local servers only, so every preset runs through SpecStream's stdio proxy on PyPI, [`specstream-mcp-stdio`](https://pypi.org/project/specstream-mcp-stdio/) 1.2.10 or later, which needs [`uv`](https://docs.astral.sh/uv/). `SPECSTREAM_MCP_TOOLS` picks the preset: `search`, `links` or `dora`, or several joined by commas. Leave it out for the full set.

```json
{
  "mcpServers": {
    "specstream": {
      "command": "uvx",
      "args": ["--from", "specstream-mcp-stdio>=1.2.10", "specstream-mcp-stdio"],
      "env": {
        "SPECSTREAM_API_KEY": "YOUR_SPECSTREAM_API_KEY",
        "SPECSTREAM_MCP_TOOLS": "search"
      }
    }
  }
}
```

No Node.js and no `mcp-remote` bridge: one Python process speaks stdio to Claude Desktop and Streamable HTTP to `https://api.specstream.ai/mcp?tools=search`.

Claude Desktop and Cline cannot read your shell, so the installer writes the key from `SPECSTREAM_API_KEY` into their local config for you.

Clients that sign in with OAuth (Claude.ai connectors, ChatGPT, Le Chat) take the bare URL `https://api.specstream.ai/mcp` and need no key. Guides for every client: [specstream.ai/docs/mcp](https://specstream.ai/docs/mcp).

## Prompts to try

* "Search the web for the 2026 EU AI Act enforcement dates and cite each source."
* "Read https://docs.python.org/3/whatsnew/3.13.html and list the removed modules."
* "What is the authority of stripe.com and its 20 strongest referring domains?"
* "List the subprocessors of notion.so as DORA B_05.01 rows."

Want to see how the page reader compares with other URL to Markdown extractors? [Specstreamai/url-to-markdown-benchmark](https://github.com/Specstreamai/url-to-markdown-benchmark).

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## Related data and plans

* Side by side: [SerpApi alternative](https://specstream.ai/alternatives/serpapi), [Exa alternative](https://specstream.ai/alternatives/exa), [Tavily alternative](https://specstream.ai/alternatives/tavily), [Firecrawl alternative](https://specstream.ai/alternatives/firecrawl)
* Open samples with DOIs: [SpecStream tools](https://zenodo.org/records/23904369) and [Open Web Authority 100K](https://zenodo.org/records/24798026)
* API reference, quickstarts and the MCP server: [specstream.ai/docs](https://specstream.ai/docs)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT
