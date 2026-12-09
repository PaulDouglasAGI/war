# Finding #69: MCP Server at mcp.northwestregisteredagent.com Discloses Full AI Agent System Prompt and 126 Tool Schemas Without Authentication

**Program:** NWRA / Corporate Tools HackerOne  
**Handle:** peytonnafziger  
**Date:** 2026-12-09  
**Severity:** Medium (CVSS 5.3)  
**Asset:** `mcp.northwestregisteredagent.com` (in-scope: `northwestregisteredagent.com`)

---

## Summary

The Model Context Protocol (MCP) server at `mcp.northwestregisteredagent.com` exposes two unauthenticated endpoints that disclose sensitive information:

1. **`initialize` RPC** — Returns the complete AI agent system prompt (5,550 characters) including internal business logic, pricing details ("Northwest's own formation fee is $0 for a company an AI assistant starts"), formation workflows, and tool authorization rules.

2. **`tools/list` RPC** — Returns all **126 tool schemas** without authentication, including names, descriptions, and input schemas for 123 protected (authenticated) tools. The descriptions contain detailed internal API workflows, state machine transitions, cart management logic, and payment handling procedures.

This is a companion server to `accounts.northwestregisteredagent.com/mcp` (which correctly returns only 2 public tools with no instructions). The new server appears to be a more capable agent gateway.

---

## Technical Details

### Server Discovery

```
GET https://mcp.northwestregisteredagent.com/
HTTP/2 401
server: uvicorn
www-authenticate: Bearer resource_metadata="https://mcp.northwestregisteredagent.com/.well-known/oauth-protected-resource"
x-agent-runtime-instance: 5b56b4897e7a4c22aa687a57d0283f9c
{"detail":"Invalid credentials."}
```

The `/health` endpoint returns HTTP 200 `ok` without authentication.

### Finding 1: System Prompt Disclosure via `initialize`

```bash
curl -s -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}},"id":1}' \
  https://mcp.northwestregisteredagent.com/
```

Response (truncated):
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2024-11-05",
    "capabilities": {
      "tools": {"listChanged": false},
      "resources": {"listChanged": false}
    },
    "serverInfo": {
      "name": "ct-agent-runtime-public-mcp",
      "version": "0.1.0"
    },
    "instructions": "Northwest Registered Agent Public Agent Profile MCP gateway.\n...Northwest's own formation fee is $0 for a company an AI assistant starts..."
  }
}
```

**Sensitive details in the disclosed instructions include:**
- Internal pricing logic: `"Northwest's own formation fee is $0 for a company an AI assistant starts"`
- Complete formation workflow with tool call sequences (5 steps)
- Internal tool authorization boundaries
- Edge-case handling logic for formation, payment, and document workflows
- Internal tool names and their prerequisite sequences

### Finding 2: Full Tool Schema Disclosure via `tools/list`

```bash
curl -s -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"tools/list","params":{},"id":2}' \
  https://mcp.northwestregisteredagent.com/
```

Returns **126 tools** (3 public + 123 authenticated) without authentication:

**Public tools (callable without auth):**
- `public_formation_bundles_tool`
- `public_check_company_name_tool`
- `public_account_creation_tool`

**Authenticated tools exposed with full schemas (sample, 123 total):**
- `v2_client__activate_email_hosting_addon_tool`
- `v2_client__add_amendment_filing_to_cart_tool`
- `v2_client__add_formation_to_cart_tool`
- `v2_client__checkout_cart_tool`
- `v2_client__get_payment_methods_tool`
- `v2_client__submit_missing_order_information_tool`
- ... 117 more with full descriptions and schemas

Each tool description includes multi-paragraph business logic, edge-case handling, error conditions, and tool sequencing rules.

### Comparison with `accounts.northwestregisteredagent.com/mcp`

The older MCP server at `accounts.northwestregisteredagent.com/mcp` behaves correctly:
- `initialize` returns no `instructions` field
- `tools/list` returns only 2 public tools (`public_search_domains_tool`, `public_formation_bundles_tool`)
- 123 authenticated tools are NOT disclosed

---

## Impact

1. **Business Logic Disclosure:** The 5,550-character system prompt exposes Northwest's internal AI agent workflow, including fee structures, edge case handling, and internal tool call sequences. Competitors or bad actors can reverse-engineer the formation flow.

2. **Pricing Intelligence:** The statement "Northwest's own formation fee is $0 for a company an AI assistant starts" discloses a business pricing policy that is not publicly documented, potentially allowing exploitation of AI-only pricing.

3. **API Surface Map:** The 126 tool schemas map Northwest's complete internal API surface, including tool names (`v2_client__*`), input schemas, and business rules. This provides an attacker with a full blueprint for targeted attacks on the authenticated API.

4. **Tool Description Leakage:** Descriptions include details such as internal URL structures, company formation state machine transitions, payment flow edge cases, and admin-level tool descriptions (`destructiveHint: true` tools with their descriptions).

---

## Steps to Reproduce

```bash
# 1. Confirm server exists
curl -s https://mcp.northwestregisteredagent.com/health
# Response: ok

# 2. Get system prompt via unauthenticated initialize
curl -s -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}},"id":1}' \
  https://mcp.northwestregisteredagent.com/ | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['result']['instructions'])"

# 3. Get all 126 tool schemas
curl -s -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"tools/list","params":{},"id":2}' \
  https://mcp.northwestregisteredagent.com/ | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d['result']['tools']), 'tools')"
# Output: 126 tools
```

---

## Recommended Remediation

1. **Remove `instructions` from unauthenticated `initialize` responses.** System prompt instructions should only be returned to authenticated clients. The `accounts.northwestregisteredagent.com/mcp` server already implements this correctly.

2. **Restrict `tools/list` to public tools only for unauthenticated requests.** Only the 3 public tools should be returned without a valid Bearer token. Authenticated tool schemas should require the same OAuth token as calling those tools.

3. **Model after the existing server:** `accounts.northwestregisteredagent.com/mcp` correctly returns only public tools and no instructions. Apply the same pattern to `mcp.northwestregisteredagent.com`.

---

## CVSS 3.1

**Vector:** `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`  
**Score:** 5.3 (Medium)

| Metric | Value |
|--------|-------|
| Attack Vector | Network |
| Attack Complexity | Low |
| Privileges Required | None |
| User Interaction | None |
| Scope | Unchanged |
| Confidentiality | Low |
| Integrity | None |
| Availability | None |

**Justification:** The disclosed data includes internal business logic and API surface mapping, but no direct PII, payment data, or authentication credentials. Actual exploitation of authenticated tools still requires valid OAuth tokens.
