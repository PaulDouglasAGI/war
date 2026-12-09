# Report 43: Unauthenticated MCP `tools/list` Discloses Full Account Management API Surface (126 Tools, 42 Destructive)

**Target:** `mcp.northwestregisteredagent.com`  
**Program:** Northwest Registered Agent / Corporate Tools — HackerOne (handle: `peytonnafziger`)  
**Date:** 2026-12-09  
**CVSS:** 5.3 Medium (AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**CWE:** CWE-200 (Exposure of Sensitive Information to an Unauthorized Actor)  

---

## Summary

The NWRA MCP server at `mcp.northwestregisteredagent.com` responds to `tools/list` JSON-RPC requests without any authentication, disclosing the full tool catalog including 123 authenticated tool definitions (names, descriptions, complete input schemas, destructive/idempotent hints) covering the entire NWRA account management API surface. 42 of these tools are flagged `destructiveHint: true` (write, modify, delete, payment operations). Three tools are intentionally public; the remaining 123 require a valid OAuth token to execute — but the schemas describing them are openly returned.

This provides unauthenticated attackers complete API reconnaissance: exact parameter names, types, required vs. optional fields, and behavioral annotations (destructive, idempotent, open-world) for every operation available on a customer's account including payment methods, EINs, legal documents, domain DNS, company filings, and service cancellation.

---

## Affected Host

- `mcp.northwestregisteredagent.com` (Python/uvicorn MCP server, production)

---

## Technical Details

### MCP Server Architecture

The NWRA MCP server follows the [MCP Streamable HTTP specification](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports/http). The server declares itself as an **OAuth 2.0 Resource Server** (RFC 9728) at `/.well-known/oauth-protected-resource`, but does not enforce authentication on the `tools/list` introspection endpoint.

The server publicly documents (at `/auth.md`) that `tools/list` is accessible without a token:

> "Without a token, POST https://mcp.northwestregisteredagent.com/ answers initialize, ping, tools/list, prompts/list, resources/list…"

This is by design for the 3 public tools, but the server returns all 126 tool definitions — including the 123 requiring authentication — in the same response.

### Reproduction

```bash
curl -si -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  "https://mcp.northwestregisteredagent.com/"
```

**Response:** HTTP 200, `Content-Length: 372707` (364 KB), all 126 tools with full schemas.

### Tool Inventory

| Category | Count |
|----------|-------|
| Intentionally public (no auth) | 3 |
| Authenticated `v2_client__*` tools | 123 |
| **Total** | **126** |
| Tools with `destructiveHint: true` | 42 |

**Public tools (by design):**
- `public_formation_bundles_tool`
- `public_check_company_name_tool`
- `public_account_creation_tool`

**Authenticated tools exposed (selected high-sensitivity):**

| Tool | Sensitivity |
|------|-------------|
| `v2_client__get_payment_methods_tool` | Payment card enumeration |
| `v2_client__get_company_ein_tool` | EIN (federal tax ID, PII) |
| `v2_client__get_document_content_tool` | Full legal document content |
| `v2_client__get_account_summary_tool` | Full account profile |
| `v2_client__pay_invoice_tool` | Payment triggering |
| `v2_client__checkout_cart_tool` | Checkout flow |
| `v2_client__enable_autopay_tool` | Autopay modification |
| `v2_client__cancel_service_tool` | Service cancellation (destructive) |
| `v2_client__delete_company_signature_tool` | Signature deletion (destructive) |
| `v2_client__delete_domain_dns_record_tool` | DNS deletion (destructive) |
| `v2_client__update_company_name_tool` | Company name mutation (destructive) |
| `v2_client__update_domain_nameservers_tool` | Nameserver modification (destructive) |
| `v2_client__get_missing_order_information_tool` | Order PII (SSN references in schema) |

### Schema Detail Exposed

Each tool entry includes:
1. `name` — exact tool identifier
2. `description` — behavioral description including auth requirements, owner-only restrictions, preconditions
3. `inputSchema` — full JSON Schema (Draft 2020-12) with all parameter names, types, descriptions
4. `annotations` — `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`
5. `_meta.securitySchemes` — OAuth scopes required

Example of destructive tool schema exposed without auth:

```json
{
  "name": "v2_client__cancel_service_tool",
  "description": "Needs the person signed in. Cancels a Northwest service...",
  "inputSchema": {
    "required": ["service_id"],
    "properties": {
      "service_id": {"type": "string"},
      "company_id": {"type": "string"},
      "cancellation_reason": {"type": "string"}
    }
  },
  "annotations": {"destructiveHint": true},
  "_meta": {"securitySchemes": [{"type": "oauth2", "scopes": ["openid","profile","email"]}]}
}
```

---

## Security Impact

### Direct Impact
Complete unauthenticated enumeration of NWRA's entire MCP account management API surface — 126 tools, 42 destructive, covering payments, legal filings, company data, domain infrastructure, and communications.

### Attack Value
1. **API Reconnaissance**: Attackers gain exact parameter names, types, and business logic before obtaining credentials. This eliminates the need to reverse-engineer the API from JavaScript bundles.
2. **IDOR Attack Planning**: Tool schemas expose exact ID field names (`company_id`, `service_id`, `domain_name`, `invoice_id`) enabling systematic IDOR testing against each operation.
3. **Social Engineering**: Descriptions reveal authentication requirements and owner-only restrictions, allowing attackers to understand privilege boundaries.
4. **Chained with CORS Bypass (Report 39)**: An attacker who registers `evilonlineaccount.net` can exfiltrate OAuth tokens cross-origin, then immediately know exactly which MCP operations to invoke with those tokens.
5. **Chained with Any Future Token Theft**: Knowing the exact tool catalog in advance enables immediate, targeted account takeover operations without any trial-and-error.

### Note on Intentional vs. Unintentional Disclosure
The `/auth.md` document indicates `tools/list` is meant to be accessible pre-authentication (to allow MCP clients to show available tools before sign-in). The 3 public tools appropriately appear. However, returning all 123 authenticated tool schemas in the same unauthenticated response goes beyond this stated intent and provides unnecessary API reconnaissance capability.

**Recommended fix:** Return only public tool definitions in unauthenticated `tools/list` responses. Post-authentication responses should return the full catalog. The MCP protocol supports this pattern via OAuth token inspection on the `tools/list` route.

---

## Reproduction Steps

1. No authentication, no account required.
2. Send the following HTTP request:

```bash
curl -si -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  "https://mcp.northwestregisteredagent.com/"
```

3. Observe HTTP 200 response with 364 KB body containing 126 tool definitions including complete schemas for all 123 authenticated tools.

---

## CVSS Vector

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **5.3 Medium**

- **Attack Vector: Network** — exploitable over internet
- **Attack Complexity: Low** — single unauthenticated HTTP request
- **Privileges Required: None** — no account needed
- **User Interaction: None**
- **Scope: Unchanged**
- **Confidentiality: Low** — API surface and schemas disclosed, not user data directly
- **Integrity: None** — read-only
- **Availability: None**

---

## Related Reports

- Report 36: NWRA MCP server (prior session) — public tool disclosure (original discovery)
- Report 39: CORS origin suffix bypass — enables cross-origin token exfiltration, compounding this finding
- Report 40: Feature flag disclosure — another unauthenticated internal API exposure pattern
