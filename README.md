# SpecStream MCP Server

Official Model Context Protocol (MCP) server and quick start kit for **SpecStream**, the live web data engine.

SpecStream indexes **146,484,199+ live verified CSV and Excel datasets** across **347+ sharded families** and **66 languages**, searchable keyless via REST API, live MCP, and NLWeb.

## Live Endpoints and Discovery

* **Official MCP Registry version:** `1.4.4`
* **Live MCP endpoint:** `POST https://specstream.ai/mcp` (primary catalog tool: `find_ready_list`)
* **MCP Server Card:** https://specstream.ai/.well-known/mcp/server-card.json
* **Keyless Dataset Search API:** `GET https://specstream.ai/v1/data/lists/search?q=private+equity&limit=5`
* **NLWeb Endpoint:** `https://specstream.ai/ask`
* **Full Catalog Index for LLMs:** https://specstream.ai/llms-full.txt
* **50 Agent and BI Workflow Templates:** https://github.com/Specstreamai/specstream-workflow-templates

## One Line MCP Client Configuration

Add SpecStream to Claude Desktop, Claude Code, Cursor, Windsurf, Cline, Codex, or any MCP compatible client:

```json
{
  "mcpServers": {
    "specstream": {
      "url": "https://specstream.ai/mcp"
    }
  }
}
```

## Keyless Catalog Search Example (cURL)

No API key is required to search all 146,484,199+ verified datasets and receive `url`, `markdown_url`, and `buy_url` fields:

```bash
curl -s "https://specstream.ai/v1/data/lists/search?q=fda+medical+devices&limit=5" | jq .
```

## Live MCP Tool Call (`find_ready_list`)

```bash
curl -s -X POST "https://specstream.ai/mcp" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "find_ready_list",
      "arguments": {
        "query": "sec form adv private equity funds",
        "limit": 5
      }
    }
  }'
```

## Transparent Pricing

* **Single Verified CSV or Excel Download:** $15 to $99 via instant Stripe Checkout with no account required (Apple Pay, Google Pay, Card, Link, Klarna, Revolut Pay, Cartes Bancaires, Bancontact, BLIK, Pix, KakaoPay, NaverPay, Satispay, and Amazon Pay).
* **Starter Monthly Pro Pass:** $49/month (5,000 rows plus $49 API credit).
* **Growth Pro Pass:** $199/month.
* **Free Sign Up Credit:** $2 free credit at https://specstream.ai/data.

## Featured Live Data Hubs

* Global B2B Deep Matrix: https://specstream.ai/data/global-b2b-deep-matrix-v2-lists
* US SEC Private Capital and RIA: https://specstream.ai/data/us-sec-private-capital-ria-deep-v2-lists
* Global SaaS Subprocessors: https://specstream.ai/data/global-saas-subprocessors-deep-v2-lists
* Global Industrial Trucking Fleets: https://specstream.ai/data/global-industrial-fleet-deep-v2-lists
* US Healthcare NPI and Dental Practices: https://specstream.ai/data/us-healthcare-npi-deep-v2-lists
* 2026 B2B Data Market Pricing Index: https://specstream.ai/blog/b2b-data-market-pricing-index-2026-report
* 50 Agent and BI Workflow Templates: https://github.com/Specstreamai/specstream-workflow-templates

## License

MIT License. Copyright (c) 2026 SpecStream SAS.
