# Report 52: Security Control Discrepancies Disclosed via Unauthenticated Feature Flags

**Program:** Northwest Registered Agent / Corporate Tools (HackerOne)
**Severity:** Medium
**CWE:** CWE-200 (Exposure of Sensitive Information) / CWE-284 (Improper Access Control)
**Asset:** `accounts.northwestregisteredagent.com` (and 7+ other hosts)

---

## Summary

The unauthenticated `/api/v1/features` endpoint (documented in Report 46) exposes 270 feature flags including several that reveal specific security control misconfigurations:

1. **Employee legacy auth inconsistency**: The backend still accepts legacy employee logins (`2fa_disable_legacy_employee_logins: false`) while the frontend hides the login option (`2fa_disable_legacy_employee_logins_frontend: true`).
2. **Unenforced caller authentication**: Caller auth for signups is enabled but not enforced (`security_signup_caller_auth_enforce: false`).
3. **Production tokenizer in diagnostic mode**: `tokenizer_origin_diagnostics: true` indicates diagnostic functionality is active on the production tokenizer.
4. **MCP AI agent tool surface**: 30+ `mcp_*` flags reveal an extensive AI agent tool surface including write access to company details, documents, contacts, emails, domains, and admin tooling.

---

## Proof of Concept

```
GET https://accounts.northwestregisteredagent.com/api/v1/features
(No authentication required — HTTP 200)
```

**Key flags extracted:**

```json
{
  "2fa_disable_legacy_employee_logins": false,
  "2fa_disable_legacy_employee_logins_frontend": true,
  "2fa_disable_legacy_logins": true,
  "security_signup_caller_auth_disabled": false,
  "security_signup_caller_auth_enforce": false,
  "tokenizer_origin_diagnostics": true,
  "tokenizer_credential_swap": false,
  "tokenizer_mtls_degraded": false,
  "mcp_admin_company_tools": true,
  "mcp_admin_phone_tools": true,
  "mcp_admin_pod_tools": true,
  "mcp_client_company_details_write_tools": true,
  "mcp_client_document_upload": true,
  "mcp_client_email_tools": true,
  "mcp_client_email_tools_2": true,
  "mcp_client_email_tools_3": true,
  "mcp_customer_memory_writer": true,
  "mcp_open_add_payment_method_tool_enabled": true,
  "mcp_refund_status": true,
  "mcp_request_refund": true
}
```

---

## Finding 1: Employee Legacy Auth Inconsistency

**Flags:**
```
2fa_disable_legacy_employee_logins: false       ← backend: legacy logins NOT disabled
2fa_disable_legacy_employee_logins_frontend: true ← frontend: UI hides legacy login
2fa_disable_legacy_logins: true                 ← customers: legacy logins ARE disabled
```

**Interpretation**: Customer legacy logins are disabled (the flag is `true`). But employee legacy logins are still active on the backend (`false` = not disabled) while the frontend hides the entry point (`true`). This means:
- Employees can authenticate via legacy auth paths even though no UI presents this option to them
- Security through obscurity: the route is live but hidden
- If the legacy employee auth path uses weaker security controls (no MFA, no KC-based session), it represents a persistent attack surface for employee account takeover

---

## Finding 2: Caller Auth Not Enforced

**Flags:**
```
security_signup_caller_auth_disabled: false   ← caller auth code is active
security_signup_caller_auth_enforce: false    ← but enforcement is OFF
```

The `_enforce: false` flag combined with `_disabled: false` indicates caller authentication runs but its result is not enforced. This means the signup flow may validate a caller signature without blocking requests that fail validation — a check that runs in audit/log mode rather than enforcement mode. Depending on what "caller auth" protects (e.g., verifying that signup requests originate from legitimate app clients rather than bots or attackers), this could weaken bot mitigation on the signup endpoint.

---

## Finding 3: Tokenizer Diagnostic Mode in Production

**Flag:**
```
tokenizer_origin_diagnostics: true
```

The production payment tokenizer has diagnostic mode enabled. The tokenizer handles PCI-sensitive card tokenization. Diagnostic endpoints, if exposed, may:
- Return verbose internal state (request routing, token metadata)
- Expose internal service addresses or API keys in debug output
- Bypass normal input validation

Combined with the report_49 finding (localhost tokenizer URL `http://localhost:3501/api/v1/payments/token` hardcoded in production bundle), this further suggests the tokenizer's development/diagnostic configuration is active in production.

---

## Finding 4: AI Agent MCP Tool Surface Disclosure

The feature flags expose the complete set of active MCP tools for the CT Agent (`chat-agent.corporatetools.com`):

| Flag | Value | Capability |
|---|---|---|
| `mcp_admin_company_tools` | `true` | Admin write access to companies |
| `mcp_admin_phone_tools` | `true` | Admin phone management |
| `mcp_admin_pod_tools` | `true` | Admin pod management |
| `mcp_client_company_details_write_tools` | `true` | Write company details |
| `mcp_client_account_contact_write_tools` | `true` | Write account contacts |
| `mcp_client_document_upload` | `true` | Upload documents |
| `mcp_client_email_tools` / `_2` / `_3` | `true` | Email management |
| `mcp_client_customer_memory_tools` | `true` | Read/write customer memory |
| `mcp_customer_memory_writer` | `true` | Write customer memory |
| `mcp_open_add_payment_method_tool_enabled` | `true` | Add payment methods via agent |
| `mcp_request_refund` | `true` | Request refunds |
| `mcp_refund_status` | `true` | Check refund status |

An AI agent with write access to company details, contacts, documents, emails, payment methods, and refund workflows represents a large attack surface for prompt injection. Any customer-facing AI chat interface that accepts untrusted input and routes it through these MCP tools could be manipulated to perform unauthorized write operations.

This is consistent with the `ct-agent-keycloak-mcp-roles` scope discovered in Report 50, which showed the CT Agent also has MCP access to Keycloak admin APIs.

---

## Combined Impact

These flags, exposed without authentication, allow an attacker to:
1. Identify active employee auth paths not visible in the UI (legacy login bypass research)
2. Understand that caller auth for signups logs but doesn't block failures (bot signup research)
3. Confirm the payment tokenizer is in diagnostic mode (targeted tokenizer probing)
4. Map the complete AI agent attack surface for prompt injection research

---

## CVSS

**Base Score: 5.3 (Medium)**
- AV:N / AC:L / PR:N / UI:N / S:U / C:L / I:N / A:N

Unauthenticated access, the flags themselves disclose security configuration details rather than directly enabling exploitation.

---

## Remediation

1. Require authentication for `/api/v1/features` or return only flags relevant to the requesting user's role.
2. Align backend employee legacy auth state with frontend: either enable the legacy auth disable flag on the backend (`2fa_disable_legacy_employee_logins: true`) or document why the asymmetry is intentional.
3. Set `security_signup_caller_auth_enforce: true` to enforce caller authentication.
4. Disable `tokenizer_origin_diagnostics` in production.
5. Audit the CT Agent's MCP tool permissions for minimal-privilege principle.
