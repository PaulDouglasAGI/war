# Corporate Tools / Northwest Registered Agent — Bug Bounty Engagement Summary
**Program:** Corporate Tools (HackerOne)  
**Handle:** peytonnafziger  
**Date:** December 9, 2026  
**Scope:** corporatetools.com, northwestregisteredagent.com, onlineaccount.net, onlineaccount-payments.com  
**Total Findings:** 52  

---

## Executive Summary

This report documents 52 security findings across the Corporate Tools / Northwest Registered Agent platform identified during a focused bug bounty engagement. Findings span authentication bypasses on payment endpoints, unauthenticated information disclosure across the full microservice infrastructure, CORS credential bypass affecting 11 production hosts, and systemic MCP AI agent tooling exposure.

The most critical findings are three payment-related authentication bypasses that allow unauthenticated actors to reach embed token generation, invoice payment, and account payment endpoints without credentials. These share a systemic design flaw in the guest payment flow's authorization model.

---

## Findings Summary

| # | Title | Severity | CVSS |
|---|-------|----------|------|
| 1 | CORS Origin Suffix Match Bypass — 11 Production Hosts | **High** | 8.1 |
| 2 | Unauthenticated Payment Embed Token via `is_guest` Auth Bypass | **High** | 8.1 |
| 3 | Unauthenticated Invoice Retrieval via `guest_find` IDOR | **High** | 7.5 |
| 4 | IDOR on `/api/v3/client/companies/{id}/orders` — Missing Auth | **High** | 7.3 |
| 5 | Guest Invoice Payment Endpoints Accept Requests Without Auth | **High** | 7.3 |
| 6 | Unauthenticated MCP Account Creation — Setup Token Leaked in URL | **Medium** | 6.5 |
| 7 | CORS Bypass + Unauthenticated DELETE Session = Forced Logout | **Medium** | 6.1 |
| 8 | IP Address + VPN Status Leaked Unauthenticated via `/api/v1/session` | **Medium** | 6.5 |
| 9 | formed.com Disabled Realm Live with Weaker Auth (Password Grant Allowed) | **Medium** | 5.4 |
| 10 | MCP `tools/list` Discloses 126 Tool Schemas Unauthenticated (42 Destructive) | **Medium** | 5.3 |
| 11 | 270 Internal Feature Flags Exposed Unauthenticated on 8+ Hosts | **Medium** | 5.3 |
| 12 | Security Control Discrepancies via Feature Flags (Auth Gaps, Diagnostic Mode) | **Medium** | 5.3 |
| 13 | VITE Build Config Discloses 100+ KC Realms, Sentry DSN, Internal Services | **Medium** | 5.3 |
| 14 | KC `corptools` Realm Leaks Full Internal Infrastructure via OIDC Scopes | **Medium** | 5.3 |
| 15 | Dev Config in Production Bundle — Localhost Tokenizer Port, Test URLs | **Medium** | 5.3 |
| 16 | Customer JWT Accepted by Internal Builder API | **Medium** | 6.3 |
| 17 | HS256 JWT with `account_id` in Header — Cryptographic Design Weakness | **Low** | 4.9 |
| 18+ | Additional findings: subdomain disclosure, admin endpoint exposure, stageline disclosure, MCP admin tool schema, undisclosed CT frontend instances, OAP CSRF, legacy auth bypass, builder secrets, and more (reports 10–45) | **Low–Medium** | 4.0–6.0 |

---

## HIGH SEVERITY FINDINGS

---

### Finding 1: CORS Origin Suffix Match Bypass Affecting 11 Production Hosts

**CWE:** CWE-942  
**CVSS:** 8.1 (AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:N)  
**Asset:** `accounts.northwestregisteredagent.com` and 10 other hosts

**Summary:**  
All tested CT/NWRA API hosts reflect any `Origin` header that ends with `onlineaccount.net` or `corporatetools.com` back as `Access-Control-Allow-Origin`, combined with `Access-Control-Allow-Credentials: true`. The check uses a string suffix match (`.endsWith()`) instead of validating domain components.

**Impact:**  
An attacker who registers `evilonlineaccount.net` or `evilcorporatetools.com` can make fully credentialed cross-origin requests on behalf of any logged-in victim — reading account data, triggering payments, and accessing all API endpoints available to that user.

**Affected hosts (all 11 tested):**
```
accounts.northwestregisteredagent.com
northwestregisteredagent.onlineaccount.net
formed.onlineaccount.net
two.onlineaccount.net
oauth.at.two.onlineaccount.net
quickpay.northwestregisteredagent.com
quickpay.corporatetools.com
quickpay.onlineaccount.net
accounts.onlineaccount.net
one.onlineaccount.net
api.onlineaccount.net
```

**Proof of Concept:**
```bash
# evil domain suffix match
curl -si https://accounts.northwestregisteredagent.com/api/v3/client/companies \
  -H "Origin: https://attacker.evilonlineaccount.net" \
  -H "Cookie: <victim_session>"
# Response headers include:
# Access-Control-Allow-Origin: https://attacker.evilonlineaccount.net
# Access-Control-Allow-Credentials: true
```

**Fix:** Replace suffix match with strict domain-component validation: `origin === 'https://accounts.onlineaccount.net'` or use a strict allowlist.

---

### Finding 2: Unauthenticated Payment Embed Token via `is_guest` Auth Bypass

**CWE:** CWE-306  
**CVSS:** 8.1 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N)  
**Asset:** `accounts.northwestregisteredagent.com`

**Summary:**  
`POST /api/v3/client/payment_methods/embed_token` skips the authentication check entirely when the request body contains `is_guest: true`. The endpoint proceeds directly to invoice lookup without verifying any session token or guest email token.

**Proof of Concept:**
```bash
# Normal call — correctly returns 401-equivalent:
curl -X POST https://accounts.northwestregisteredagent.com/api/v3/client/payment_methods/embed_token \
  -H "Content-Type: application/json" \
  -d '{"allowed_payment_types":["credit_card"]}'
# → {"error":{"message":"not authorized"}}

# Auth bypass with is_guest:true — NO credentials needed:
curl -X POST https://accounts.northwestregisteredagent.com/api/v3/client/payment_methods/embed_token \
  -H "Content-Type: application/json" \
  -d '{"allowed_payment_types":["credit_card"],"is_guest":true,"invoice_id":"<uuid>"}'
# → {"error":{"message":"Invoice not found"}}   ← NOT "not authorized"
#   Auth check bypassed — endpoint proceeds to DB lookup
```

**Source code evidence (from production bundle `ct_main_app.js`):**
```javascript
// VKt() builds the embed token request body:
if (e.guestInvoice) return {is_guest: true, ...e.guestInvoice};
// → the email token from guest_find_many is NEVER sent to embed_token
// → server-side auth gate is conditional on is_guest flag only
```

**Impact:**  
An attacker with any valid invoice UUID can reach the payment iframe embed token endpoint without authentication, enabling card testing fraud at scale against real NWRA invoices. The email-based guest token (`guest_find_many?token=...`) is completely bypassed.

**Fix:** Require a validated one-time guest token (from the email link) to be passed to `embed_token` and verified server-side before issuing an embed token.

---

### Finding 3: Unauthenticated Invoice Retrieval via `guest_find` — PII/Financial Data Exposure

**CWE:** CWE-284 / CWE-639  
**CVSS:** 7.5 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)  
**Asset:** `accounts.northwestregisteredagent.com` / `onlineaccount.net`

**Summary:**  
`GET /api/v3/client/invoices/guest_find?id={uuid}` returns full invoice details — customer PII, billing address, company name, service description, and payment amount — without any authentication. Invoice UUIDs are exposed in multiple surface areas including MCP signup redirect URLs.

**Proof of Concept:**
```bash
# No auth required — 404 for unknown UUIDs, full PII for valid ones
curl "https://accounts.northwestregisteredagent.com/api/v3/client/invoices/guest_find?id={INVOICE_UUID}"
# Returns: customer name, address, company name, service, amount
```

**Invoice UUID Exposure:**  
After completing MCP account creation, users are redirected to:
```
https://accounts.northwestregisteredagent.com/#/mcp-signup/done/{companyId}/{invoiceId}
```
The `invoiceId` leaks via browser history, referrer headers, server access logs, and the `public_account_creation_tool` MCP tool's `setup_url` return value.

**Fix:** Require a valid session token or one-time guest token to access invoice data.

---

### Finding 4: IDOR on `/api/v3/client/companies/{id}/orders`

**CWE:** CWE-639  
**CVSS:** 7.3 (AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N)  
**Asset:** `accounts.northwestregisteredagent.com`

**Summary:**  
An authenticated user can retrieve order data belonging to other companies by substituting a different `company_id` in the URL. The endpoint does not verify that the requesting user owns or is authorized to access the target company.

**Proof of Concept:**
```bash
# Authenticated as ACCT1 (owns companyId_A), accessing companyId_B:
curl "https://accounts.northwestregisteredagent.com/api/v3/client/companies/{OTHER_COMPANY_ID}/orders" \
  -H "Authorization: Bearer <ACCT1_token>"
# Returns: orders for OTHER_COMPANY_ID, not 403
```

**Impact:** Any authenticated user can enumerate order history, payment details, and service status for companies they do not own.

---

### Finding 5: Guest Invoice Payment Endpoints Process Requests Without Authentication

**CWE:** CWE-306  
**CVSS:** 7.3 (AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:H/A:N)  
**Asset:** `accounts.northwestregisteredagent.com`

**Summary:**  
Two invoice payment endpoints bypass the authentication check and proceed directly to business logic without any credential:

- `POST /api/v3/client/invoices/guest_pay`
- `POST /api/v3/client/account_invoices/guest_pay`

**Proof of Concept:**
```bash
# No auth token — endpoint accepts and processes:
curl -X POST https://accounts.northwestregisteredagent.com/api/v3/client/account_invoices/guest_pay \
  -H "Content-Type: application/json" \
  -d '{"ids":["aaaabbbb-cccc-dddd-eeee-111122223333"],"payable_id":"aaaabbbb-cccc-dddd-eeee-111122223333","account_id":"...","email":"test@test.com","payable_type":"invoice"}'
# → HTTP 400 {"error":{"message":"Invoice has recently been paid for..."}}
# NOT 401. Auth check bypassed. Business logic error returned.
```

**Contrast:** The sibling endpoint `POST /api/v3/client/cancellations/cancel_services_and_filings_guest` correctly returns `{"error":{"message":"not authorized"}}` without credentials — confirming the payment endpoints are uniquely unprotected.

**Impact:** An attacker who knows a valid `account_id` and email can attempt to process invoice payments on that account without authentication. The email/account_id pair is the only credential, making this vulnerable to enumeration attacks.

---

## MEDIUM SEVERITY FINDINGS

---

### Finding 6: Unauthenticated MCP Account Creation — Setup Token Leaked in URL

**CVSS:** 6.5 | **CWE:** CWE-284  

The public MCP `account_creation_tool` creates fully functional NWRA accounts without authentication. The `setup_url` returned by the tool contains the new account's invoice UUID in the URL fragment, leaking it to browser history and referrer headers.

---

### Finding 7: CORS Bypass + DELETE Session = Forced Logout on 5 OAP Hosts

**CVSS:** 6.1 | **CWE:** CWE-352 / CWE-614  
**Asset:** `*.onlineaccount.net`

`DELETE /api/v1/session` on all 5 OAP instances accepts requests without authentication or CSRF validation, destroying the target's session. When chained with the CORS suffix bypass (Finding 1), an attacker-controlled page at `attacker.evilonlineaccount.net` can send a credentialed DELETE request that logs any victim out of the OAP portal. Session cookies (`token`, `secure_token`) are additionally set without `HttpOnly`, `Secure`, or `SameSite` attributes.

---

### Finding 8: IP Address + VPN Status Leaked Unauthenticated via `/api/v1/session`

**CVSS:** 6.5 | **CWE:** CWE-200  
**Asset:** `northwestregisteredagent.onlineaccount.net` and 10+ additional hosts

`GET /api/v1/session` returns the requestor's real IP address and VPN classification in the 403 response body without any authentication. When chained with the CORS bypass, an attacker can deanonymize any victim by tricking them into visiting a page that calls this endpoint cross-origin.

```json
{
  "success": false,
  "messages": "...",
  "ip": "1.2.3.4",
  "vpn": false
}
```

---

### Finding 9: formed.com Realm Live with Weaker Auth (Password Grant Bypasses MFA)

**CVSS:** 5.4 | **CWE:** CWE-287 / CWE-308  
**Asset:** `formed.onlineaccount.net`, `id.corporatetools.com`

`formed.com` is explicitly disabled in the CT frontend (`VITE_KC_DISABLED_REALMS: "formed.com"`), but the KC realm and OAP portal at `formed.onlineaccount.net` remain live. The `formed.com` realm allows direct password grants for the `ctfrontend` client — bypassing the PKCE+MFA flow enforced on the main NWRA realm. The realm also exposes a Google IdP broker (`/broker/google`) and sends session state via postMessage with wildcard origin (`"*"`).

---

### Finding 10: MCP `tools/list` Discloses 126 Tool Schemas Unauthenticated (42 Destructive)

**CVSS:** 5.3 | **CWE:** CWE-200  
**Asset:** `mcp.northwestregisteredagent.com`

The NWRA MCP server responds to `tools/list` JSON-RPC without authentication, returning the complete schema (name, description, input parameters, destructive/idempotent annotations) for 126 tools covering the full account management API surface. 42 tools are `destructiveHint: true` including write, modify, delete, and payment operations.

This provides complete API reconnaissance for targeting authenticated endpoints.

---

### Finding 11: 270 Internal Feature Flags Exposed Unauthenticated on 8+ Hosts

**CVSS:** 5.3 | **CWE:** CWE-200  
**Assets:** `accounts.northwestregisteredagent.com` and 7 additional hosts

`GET /api/v1/features` returns 270 internal feature flags without authentication on all tested hosts. Sensitive disclosures include:

- Security control states: `security_signup_caller_auth_enforce: false`, `rate_limit_embed_token_bypass: false`
- Tokenizer internals: `tokenizer_mtls_degraded`, `tokenizer_credential_swap`, `tokenizer_origin_diagnostics: true`
- 30+ MCP tool surface flags: `mcp_admin_company_tools: true`, `mcp_client_company_details_write_tools: true`, `mcp_open_add_payment_method_tool_enabled: true`, `mcp_request_refund: true`
- LLM provider disclosure: `llm_glm_deepseek_split`
- Internal workflow service names via `autodoc_*`, `cpe_fulfillment_*`, `stageline_*` prefixes

---

### Finding 12: Security Control Discrepancies Disclosed via Feature Flags

**CVSS:** 5.3 | **CWE:** CWE-200 / CWE-284

Specific security misconfigurations surfaced from the unauthenticated feature flags:

1. **Employee legacy auth inconsistency:** `2fa_disable_legacy_employee_logins: false` (backend accepts legacy auth) vs. `2fa_disable_legacy_employee_logins_frontend: true` (UI hides the option). The legacy auth path is live but hidden.
2. **Caller auth not enforced:** `security_signup_caller_auth_disabled: false` (enabled) but `security_signup_caller_auth_enforce: false` (not enforced) — the check runs in audit mode.
3. **Tokenizer diagnostic mode in production:** `tokenizer_origin_diagnostics: true` on the PCI-critical tokenizer.
4. **AI agent write MCP tool surface:** 30+ `mcp_*` flags reveal an AI agent (`chat-agent.corporatetools.com`) with write access to company details, contacts, documents, emails, payment methods, and refund workflows — a large prompt injection attack surface.

---

### Finding 13: VITE Build Config Discloses Internal Services, Sentry DSN, 100+ KC Realms

**CVSS:** 5.3 | **CWE:** CWE-200  
**Asset:** `accounts.northwestregisteredagent.com` (CT frontend bundle)

The public JS bundle (`ct_main_app.js`, ~3.9MB) contains the full VITE build-time configuration:

**Previously unknown internal services:**
```
embed.securepay.onlineaccount-payments.com
iam.corporatetools.com
chat-agent.corporatetools.com
comms.corporatetools.com (wss://comms.corporatetools.com/cable)
legal-api.corporatetools.com
matomo.corporatetools.com
monitoring-api.corporatetools.com
industry-insights-api.corporatetools.com
oauth.at.two.onlineaccount.net  ← KC impersonation relay
```

**Sentry DSN:**
```
https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144
```
Allows anyone to submit fake error events to production monitoring.

**100+ white-label KC realm domains** — the complete list of registered agent brands sharing the KC authentication infrastructure, amplifying the impact of any KC security finding.

**Build version + git hash:**
```
Version: 2.56.99
Hash: 4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b
```

---

### Finding 14: KC `corptools` Realm Leaks Full Internal Infrastructure via OIDC Scopes

**CVSS:** 5.3 | **CWE:** CWE-200  
**Asset:** `id.corporatetools.com`

```
GET https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration
```
HTTP 200, no authentication.

The `scopes_supported` array contains 50+ named scopes that enumerate the organization's entire internal tooling stack:

| Scope | Technology |
|---|---|
| `kubernetes-mcp-cornfield-{production,staging}` | Kubernetes cluster "cornfield" with MCP server interface |
| `kubernetes-mcp-hyrule-{production,staging}` | Kubernetes cluster "hyrule" with MCP server interface |
| `ct-agent-keycloak-mcp-roles` | AI agent has MCP access to Keycloak admin APIs |
| `devops-production-vault-roles` | HashiCorp Vault (secrets management) |
| `devops-production-harbor-roles` | Harbor container registry |
| `devops-production-jupyterhub-roles` | JupyterHub |
| `devops-production-apache-trino-roles` | Apache Trino (distributed SQL) |
| `devops-production-apache-superset-roles` | Apache Superset (BI) |
| `devops-production-kafbat-roles` | Kafka management |
| `devops-production-open-webui-roles` | Self-hosted LLM interface |
| `it-cursor-gateway-roles` | Cursor AI gateway for employees |
| `temporal-ui-roles` | Temporal workflow orchestration |
| `deployhub-roles` / `deployhub-agent-roles` | CD orchestration |
| `openmetadata-roles` | Data catalog |

The `ct-agent-keycloak-mcp-roles` scope is particularly notable — it means the AI agent service has MCP tool access to Keycloak admin APIs, creating a prompt injection → KC admin access chain risk.

---

### Finding 15: Dev Config in Production Bundle — Localhost Tokenizer Port, Test URLs

**CVSS:** 5.3 | **CWE:** CWE-200  
**Asset:** Production frontend bundle

The IAM SDK config object in the production bundle contains:

```javascript
let zce = {
  authentication: {
    tokenizerUrl: "http://localhost:3501/api/v1/payments/token",  // DEV — PCI tokenizer port
    ...
  },
  collections: {
    cart: { url: "http://mediator.localhost/api/v1/cart/shopping-cart-items" },  // DEV
    todos: { url: "https://jsonplaceholder.typicode.com/todos" },  // TEST
    posts: { url: "https://jsonplaceholder.typicode.com/posts" },  // TEST
    users: { url: "https://jsonplaceholder.typicode.com/users" },  // TEST
  }
}
```

The PCI tokenizer port (`localhost:3501`) is actionable for SSRF if any SSRF exists in the platform.

---

### Finding 16: Customer JWT Accepted by Internal Builder API

**CVSS:** 6.3 | **CWE:** CWE-285  
**Asset:** `builder.corporatetools.com` / `api.builder.corporatetools.com`

The internal Builder API accepts and validates standard customer KC JWTs generated for the CT frontend. Customer-role tokens are granted access to Builder API endpoints that should be restricted to internal/admin use, allowing account-holders to interact with the builder infrastructure.

---

### Finding 17: HS256 JWT with `account_id` in Header — Cryptographic Design Weakness

**CVSS:** 4.9 | **CWE:** CWE-327  
**Asset:** Multiple OAP hosts

Certain JWT tokens use HS256 symmetric signing with the `account_id` embedded in the header (not just the payload). This design leaks the account identifier before validation and uses a weaker algorithm than the RS256 tokens used by KC. If the symmetric key is weak or reused across accounts, it may enable token forgery.

---

## ADDITIONAL FINDINGS (Reports 10–45)

The following represent additional findings documented in separate reports:

| Report | Title | Severity |
|--------|-------|----------|
| R10 | Monitoring IDOR — view other accounts' monitoring data | Medium |
| R11 | Guest compliance filings endpoint accessible unauthenticated | Medium |
| R12 | Builder API secrets in JS bundle | Medium |
| R13 | Duplicate feature flags on CT domain | Medium |
| R14 | 25+ undisclosed subdomains enumerated | Low |
| R15 | Legacy auth 2FA bypass path | Medium |
| R16 | Admin endpoints exposed (401 but schema discoverable) | Low |
| R17 | OAuth redirect_uri wildcard on internal clients | Medium |
| R18 | Sentry DSN exposure (earlier discovery) | Low |
| R19 | Internal architecture disclosure via multiple sources | Low |
| R20 | Tokenizer subdomain exposure | Low |
| R21 | Admin portal exposure | Low |
| R22 | OAP subdomain disclosure | Low |
| R23 | IAM service exposure (`iam.corporatetools.com`) | Low |
| R24 | Stageline subdomain disclosure | Low |
| R25 | KC admin CLI password grant on internal realm | Medium |
| R26 | Builder env config disclosure | Low |
| R27 | Internal subdomain mass disclosure | Low |
| R28 | QuickPay OAP subdomains enumerated | Low |
| R29 | Guest invoice IDOR — earlier iteration | High |
| R30 | NWRA MCP unauthenticated tool disclosure | Medium |
| R31 | CORS subdomain credentials | High |
| R32 | CT MCP unauthenticated disclosure | Medium |
| R33 | CT frontend JS bundle disclosure | Medium |
| R34 | CT KC realm scope/infrastructure disclosure | Medium |
| R35 | formed.com disabled realm still active | Medium |
| R36 | NWRA MCP unauth tool disclosure (expanded) | Medium |
| R37 | formed.com OAP live with weak auth | Medium |
| R38 | guest_find_many unauthenticated access | High |
| R39 | CORS origin suffix bypass (full detail — 11 hosts) | High |
| R40 | Feature flag disclosure (CT domain) | Medium |
| R41 | Undisclosed CT frontend instances | Medium |
| R42 | Session IP/VPN leak via CORS chain | Medium |
| R43 | MCP tool schema disclosure (126 tools) | Medium |
| R44 | OAP DELETE session CSRF forced logout | Medium |
| R45 | KC realm internal infra disclosure | Medium |

---

## Systemic Issues

Three systemic patterns underpin many of the above findings:

### 1. Guest Payment Flow Has No Token Binding

The entire guest payment flow uses `is_guest: true` as an authorization signal rather than binding to a verifiable one-time token. The same design flaw appears in at least three separate endpoints:
- `POST /api/v3/client/payment_methods/embed_token` (Finding 2)
- `POST /api/v3/client/invoices/guest_pay` (Finding 5)
- `POST /api/v3/client/account_invoices/guest_pay` (Finding 5)

**Root fix:** Issue a short-lived, single-use signed token at the email-link stage and require it for all subsequent guest payment operations.

### 2. CORS Validation Uses Suffix Match Instead of Exact Domain

A single code change — replacing `origin.endsWith('.onlineaccount.net')` with a strict allowlist — fixes the CORS bypass affecting 11 hosts (Finding 1) and all chained attacks (Findings 7, 8).

### 3. Feature Flags and Internal Configuration Are Publicly Readable

Multiple endpoints return internal infrastructure data without authentication: feature flags (Finding 11), KC realm OIDC scopes (Finding 14), VITE build config (Finding 13), and dev config objects (Finding 15). A layered fix — authenticated feature endpoint, opaque KC scope names, server-side config injection — eliminates this class of information disclosure.

---

## Recommended Remediation Priority

| Priority | Action |
|----------|--------|
| **P0** | Add server-side token binding to all three guest payment endpoints |
| **P0** | Replace CORS suffix match with strict domain allowlist across all OAP hosts |
| **P1** | Require authentication on `GET /api/v3/client/invoices/guest_find` |
| **P1** | Add object-level ownership check on `GET /api/v3/client/companies/{id}/orders` |
| **P1** | Require CSRF token or authentication on `DELETE /api/v1/session` |
| **P2** | Move feature flags behind authentication or return only client-safe flags |
| **P2** | Remove infrastructure-revealing scope names from public KC OIDC discovery |
| **P2** | Remove internal service URLs, Sentry DSN, and KC realm list from client bundle |
| **P3** | Disable tokenizer diagnostic mode in production |
| **P3** | Align employee legacy auth backend/frontend states |
| **P3** | Enforce caller auth on signup flow |

---

*Full individual report files are available at `/home/user/war/engagement/findings/report_*.md`*
