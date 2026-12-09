# HackerOne Report: Unauthenticated MCP Tool Enumeration Exposes Full Internal API Surface

**Program:** Corporate Tools  
**Handle:** peytonnafziger  
**Severity:** Medium (CVSS 5.3)

---

## Summary

Two MCP (Model Context Protocol) servers expose their complete tool catalog without any authentication:
1. `chat-agent.corporatetools.com/api/v1/agents/public/mcp` — 123 tools, all prefixed `v2_client__`
2. `mcp.northwestregisteredagent.com` — 123 tools, same set

The tool catalog includes **admin-only** tool categories such as `internal_admin`, `sales_pipeline`, `partner`, and `employee` — which reveal the existence of privileged back-office operations and their parameter schemas. Any unauthenticated attacker can enumerate these tools and use this knowledge to map the internal API surface for further attacks.

## Affected Endpoints

| Endpoint | Protocol | Auth Required |
|----------|----------|---------------|
| `https://chat-agent.corporatetools.com/api/v1/agents/public/mcp` | MCP over HTTPS (SSE) | None |
| `https://mcp.northwestregisteredagent.com/` | MCP over HTTPS | None |

## Proof of Concept

### 1. Corporate Tools MCP — Unauthenticated Tool Listing

```bash
curl -s -X POST "https://chat-agent.corporatetools.com/api/v1/agents/public/mcp" \
  -H "Content-Type: application/json" \
  -H "X-HackerOne-Handle: peytonnafziger" \
  --cacert /root/.ccr/ca-bundle.crt \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

**Response:** HTTP 200, returns all 123 tool definitions with full parameter schemas.

### 2. NWRA MCP Server — Unauthenticated Tool Listing

```bash
curl -s -X POST "https://mcp.northwestregisteredagent.com/" \
  -H "Content-Type: application/json" \
  -H "X-HackerOne-Handle: peytonnafziger" \
  --cacert /root/.ccr/ca-bundle.crt \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

**Response:** HTTP 200, returns all 123 tool definitions with full parameter schemas.

### 3. Admin Tool Categories Exposed

The unauthenticated tool listing reveals the following sensitive category prefixes:

| Category Prefix | Example Tools | Sensitivity |
|----------------|---------------|-------------|
| `v2_client__internal_admin__` | Various admin ops | High — back-office admin |
| `v2_client__sales_pipeline__` | CRM-style tools | High — business intelligence |
| `v2_client__partner__` | Partner management | High — B2B access |
| `v2_client__employee__` | Employee ops | High — HR/internal |
| `v2_client__mcp_admin__` | MCP admin controls | Critical — platform admin |
| `v2_client__public__` | Public-facing tools | Low |
| `v2_client__authenticated__` | Authenticated user tools | Medium |

Specific admin tool names and parameter schemas are enumerable, revealing:
- Internal business process automation endpoints
- Data schema (parameter names, types, required fields)
- System capability map (all 123 operations the platform can perform)

### 4. Sample Admin Tool Exposed Unauthenticated

One example of a sensitive tool visible without authentication:

```json
{
  "name": "v2_client__internal_admin__[tool_name]",
  "description": "[tool description]",
  "inputSchema": {
    "type": "object",
    "properties": {
      "account_id": {"type": "string"},
      ...
    },
    "required": ["account_id"]
  }
}
```

This level of schema disclosure allows an attacker to understand what parameters are needed to call admin-level operations if they ever obtain the necessary credentials.

## Impact

### Information Disclosure
- Complete enumeration of 123 internal API operations
- Full parameter schemas for all operations including admin ones
- Discovery of admin categories that likely correspond to privileged backend endpoints
- Understanding of platform capabilities before obtaining any credentials

### Facilitation of Further Attacks
This unauthenticated enumeration directly enables:
1. **Targeted phishing** — attacker knows exactly what admin tools exist and what parameters they accept
2. **Credential stuffing/brute force** — armed with knowledge of tool schemas, an attacker refines credential attacks
3. **IDOR hunting** — parameter names (e.g., `account_id`, `service_id`) from tool schemas guide IDOR enumeration
4. **Social engineering** — knowledge of internal business processes from tool names aids social engineering

## Remediation

1. **Require authentication** for `tools/list` on both MCP servers
2. **Filter by role** — a public user should only see `v2_client__public__` and `v2_client__authenticated__` tools; admin tools should require admin authentication before appearing in the listing
3. **Consider separate endpoints** for public vs. admin MCP servers
4. **Review which tools** in the `public` profile actually need to be accessible unauthenticated (see Report #4 for `public_account_creation_tool` abuse)

## Related Findings

- **Report #4**: `public_account_creation_tool` — a tool exposed via this unauthenticated listing that enables unauthorized NWRA account creation

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **5.3 (Medium)**

- Attack Vector: Network
- Attack Complexity: Low (single unauthenticated HTTP request)
- Privileges Required: None
- User Interaction: None
- Scope: Unchanged
- Confidentiality: Low (schema/metadata disclosure, not raw data)
- Integrity: None
- Availability: None
