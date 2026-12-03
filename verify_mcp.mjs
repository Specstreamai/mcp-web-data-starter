#!/usr/bin/env node
// Check a SpecStream MCP connection from Node 18+: initialize, then tools/list.
//   SPECSTREAM_API_KEY=... node verify_mcp.mjs --preset links
const BASE = (process.env.SPECSTREAM_MCP_URL || "https://api.specstream.ai/mcp").split("?")[0];
const EXPECTED = {
  search: ["search_web", "read_pages", "list_web_searches", "get_web_search"],
  links: ["check_domain_authority", "get_backlinks", "get_anchor_texts", "get_site_intelligence"],
  dora: ["get_dora_subprocessors"],
  full: ["search_web", "read_pages", "check_domain_authority", "get_dora_subprocessors"],
};
const i = process.argv.indexOf("--preset");
const preset = i > -1 ? process.argv[i + 1] : "search";
if (!EXPECTED[preset]) { console.error(`preset is one of ${Object.keys(EXPECTED).join(", ")}`); process.exit(2); }
const key = (process.env.SPECSTREAM_API_KEY || "").trim();
if (!key) { console.error("Set SPECSTREAM_API_KEY. A free account has $2 of credit and needs no card: https://specstream.ai/signup"); process.exit(2); }
const url = preset === "full" ? BASE : `${BASE}?tools=${preset}`;

async function rpc(method, params, id, session) {
  const headers = { Authorization: `Bearer ${key}`, "Content-Type": "application/json", Accept: "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18" };
  if (session) headers["Mcp-Session-Id"] = session;
  const r = await fetch(url, { method: "POST", headers, body: JSON.stringify({ jsonrpc: "2.0", id, method, params }) });
  if (!r.ok) throw new Error(`HTTP ${r.status} from ${url}`);
  let body = await r.text();
  if ((r.headers.get("content-type") || "").includes("text/event-stream")) {
    body = body.split("\n").filter((l) => l.startsWith("data:")).map((l) => l.slice(5).trim()).pop();
  }
  return [JSON.parse(body), r.headers.get("mcp-session-id") || session];
}

const [init, session] = await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "mcp-web-data-starter", version: "1.0" } }, 1);
const [listed] = await rpc("tools/list", {}, 2, session);
const tools = listed.result.tools.map((t) => t.name);
const missing = EXPECTED[preset].filter((t) => !tools.includes(t));
console.log(`${url}\nserver: ${init.result?.serverInfo?.name ?? "?"} ${init.result?.serverInfo?.version ?? ""}\n${tools.length} tools: ${tools.join(", ")}`);
if (missing.length) { console.log(`missing: ${missing.join(", ")}`); process.exit(1); }
console.log("OK");
