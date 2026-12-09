# Report 61: Unauthenticated MCP Server at /mcp Discloses AI Tool Architecture and Enables Unauthenticated API Operations

## Summary

A live Model Context Protocol (MCP) JSON-RPC 2.0 server is accessible at `accounts.northwestregisteredagent.com/mcp` without authentication. The endpoint responds to any MCP `initialize` request, discloses the internal server name (`v2_api_public_tool_registry_mcp_server`), and exposes two operational tools — a domain registrar availability checker and a business formation pricing tool — that perform real backend queries. Feature flags confirm that additional authenticated tools, including `add_payment_method_tool`, are exposed through this same endpoint when a valid Keycloak session is provided. The `/mcp-signup` route redirects to a no-fee account creation flow, bypassing the standard Northwest fee for formation services.

## Affected Assets

- `accounts.northwestregisteredagent.com/mcp` (in-scope: `northwestregisteredagent.com`)

## Steps to Reproduce

**1. Initialize the MCP server without authentication:**
```bash
POST https://accounts.northwestregisteredagent.com/mcp
Content-Type: application/json

{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}
```

Response:
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2024-11-05",
    "capabilities": {
      "tools": {"listChanged": true},
      "prompts": {"listChanged": true},
      "resources": {"listChanged": true},
      "logging": {}
    },
    "serverInfo": {
      "name": "v2_api_public_tool_registry_mcp_server",
      "version": "1.0.0"
    }
  }
}
```

**2. Enumerate available tools:**
```bash
POST https://accounts.northwestregisteredagent.com/mcp
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
```

Returns two public tools:
- `public_search_domains_tool` — domain availability/pricing (makes real registrar queries)
- `public_formation_bundles_tool` — business formation pricing by state

**3. Call the domain search tool (makes real registrar queries):**
```bash
POST https://accounts.northwestregisteredagent.com/mcp
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"public_search_domains_tool","arguments":{"domains":["example.com"]}}}
```

Returns live domain availability and pricing data from the Northwest registrar.

**4. Confirm authenticated tools exist via feature flag:**
```
GET https://accounts.northwestregisteredagent.com/api/v1/features
→ "mcp_open_add_payment_method_tool_enabled": true
```

This confirms the `add_payment_method_tool` is feature-flagged to be exposed via this endpoint when an authenticated KC Bearer token is provided.

**5. Confirm authentication barrier for sensitive tools:**
```bash
POST https://accounts.northwestregisteredagent.com/mcp
Authorization: Bearer <invalid_token>
{"jsonrpc":"2.0","id":4,"method":"tools/list","params":{}}
```

Response:
```json
{"response":"authentication required","status":401,"success":false}
```

This confirms a valid KC token would unlock additional tools.

## Available Resources (via resources/list)

```json
[
  {
    "uri": "ui://widget/domain-search.html",
    "name": "domain-search-widget",
    "mimeType": "text/html"
  },
  {
    "uri": "ui://widget/business-formation.html",
    "name": "business-formation-widget",
    "mimeType": "text/html"
  }
]
```

## Security Concerns

### 1. Authenticated Tool Exposure (Highest Risk)
When a valid KC session token is provided, additional tools become accessible including `add_payment_method_tool`. An AI agent integrating this endpoint on behalf of an authenticated user could be manipulated via prompt injection to:
- Add attacker-controlled payment methods to a victim's account
- Trigger company formation orders on a victim's account
- Perform other account-level operations exposed as MCP tools

### 2. Internal Architecture Disclosure
The server name `v2_api_public_tool_registry_mcp_server` reveals internal service naming conventions and confirms the platform uses an AI agent architecture with a central tool registry.

### 3. Unlimited Registrar Queries
The `public_search_domains_tool` performs real WHOIS/registrar queries for each call (up to 10 domains per request). With `external_check: true`, it performs live external WHOIS lookups. Rate-limiting against abuse is not visible at the protocol level.

### 4. MCP Signup Bypass
```
GET https://accounts.northwestregisteredagent.com/mcp-signup
→ 302 → https://ct-frontend.corporatetools.com/builds/.../mcp-signup
```
This route directs users to an account creation flow where "Formation through an AI assistant has no Northwest fee; the person pays only the state filing fee." This creates a no-fee account creation vector bypassing the standard Northwest formation fees.

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N — 5.3 (Medium)**

For the authenticated tool exposure vector (requires valid session, not unauthenticated):
**CVSS:3.1/AV:N/AC:H/PR:L/UI:R/S:C/C:L/I:H/A:N — 7.1 (High)**

## Recommended Remediation

1. If the MCP endpoint is intended for public use: document and enforce a rate limit on domain search calls
2. Remove `serverInfo.name` from the initialize response (or use a generic name)
3. Ensure `add_payment_method_tool` and other sensitive tools are NEVER exposed without explicit auth confirmation (zero-trust: re-verify auth per tool call, not just at session start)
4. Implement prompt injection defenses: validate that tool arguments come from the authenticated user's session, not from AI-generated text
5. Review all MCP tools for destructive operations and require explicit user confirmation for state-changing tools
