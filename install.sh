#!/bin/sh
# One command install of the SpecStream MCP server into your client.
#   curl -fsSL https://raw.githubusercontent.com/Specstreamai/mcp-web-data-starter/main/install.sh | sh -s -- cursor search
# Clients: claude-code claude-desktop cursor windsurf cline codex opencode vscode
# Presets: search links dora full (default full)
set -eu
CLIENT="${1:?usage: install.sh <client> [preset] [--global]}"
PRESET="${2:-full}"
shift; [ $# -gt 0 ] && shift
if [ "$CLIENT" = "claude-code" ] && [ $# -eq 0 ] && command -v claude >/dev/null 2>&1 && [ -n "${SPECSTREAM_API_KEY:-}" ]; then
  URL="https://api.specstream.ai/mcp"; [ "$PRESET" = "full" ] || URL="$URL?tools=$PRESET"
  exec claude mcp add --transport http specstream "$URL" --header "Authorization: Bearer $SPECSTREAM_API_KEY"
fi
STARTER="$(mktemp "${TMPDIR:-/tmp}/specstream-starter.XXXXXX")"
curl -fsSL https://raw.githubusercontent.com/Specstreamai/mcp-web-data-starter/main/starter.py -o "$STARTER"
python3 "$STARTER" install "$CLIENT" --preset "$PRESET" "$@"
status=$?
unlink "$STARTER"
exit $status
