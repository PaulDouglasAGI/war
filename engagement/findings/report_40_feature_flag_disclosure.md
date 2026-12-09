# Report 40: Unauthenticated Feature Flag Disclosure — Internal Security State Exposed via `/api/v1/features`

**Target:** `accounts.northwestregisteredagent.com`, `northwestregisteredagent.onlineaccount.net`, `formed.onlineaccount.net`, `two.onlineaccount.net`, `oauth.at.two.onlineaccount.net`, `quickpay.northwestregisteredagent.com`, `quickpay.corporatetools.com`, `quickpay.onlineaccount.net`
**Date:** 2026-12-09
**Severity:** Medium (CVSS 5.3)
**CWE:** CWE-200 (Exposure of Sensitive Information to an Unauthorized Actor)

---

## Summary

All CT/NWRA frontend instances expose `/api/v1/features` without authentication, returning a full dump of **200+ internal LaunchDarkly-style feature flags**. While the endpoint is intentionally public (the CT frontend fetches it before Keycloak loads, per source code comments in the page's `<head>`), the flag names and values disclose internal security mechanism states, rate limiting bypass configurations, and MCP tool authorization details that an attacker can use to map the application's security posture.

---

## Technical Evidence

```bash
curl -s https://accounts.northwestregisteredagent.com/api/v1/features
# HTTP 200 — no auth required
# Returns JSON object with 200+ flags
```

The same response is returned by all 8 tested CT/NWRA frontend hosts. The endpoint returns the identical flag state across all instances (shared backend).

### Security-Relevant Flags Disclosed

```json
{
  "security_signup_caller_auth_enforce": false,
  "security_signup_caller_auth_disabled": false,
  "security_signup_caller_signing_disabled": false,

  "rate_limit_guest_mint_bypass": false,
  "rate_limit_embed_token_bypass": false,
  "rate_limit_signup_mint_bypass": false,

  "tokenizer_credential_swap": false,
  "tokenizer_mtls_degraded": false,
  "tokenless_signup_disabled": false,

  "mcp_admin_company_tools": true,
  "mcp_admin_phone_tools": true,
  "mcp_admin_pod_tools": true,

  "mcp_public_account_tools": true,
  "mcp_public_company_tools": true,
  "mcp_public_domain_tools": true,

  "2fa_disable_legacy_logins": true,
  "2fa_disable_legacy_employee_logins": false,
  "2fa_disable_v2_mobile_auth_endpoints": false,

  "caller_verification": true,
  "caller_verification_test_two_factor": false
}
```

---

## Findings by Category

### 1. Security Mechanism State Disclosure

The flags reveal which security controls are active vs. disabled:

- **`security_signup_caller_auth_enforce: false`** — The signup endpoint's caller authentication check EXISTS but is **not being enforced**. Attackers know that signup caller auth is a known bypass target that is currently unenforced.
- **`security_signup_caller_signing_disabled: false`** — Caller signing is active (not disabled), but combined with the enforce flag, enforcement is off.
- **`tokenless_signup_disabled: false`** — The tokenless signup flow is **currently enabled**. Attackers know they can attempt signup without a pre-issued token.

### 2. Rate Limiting Bypass Controls

Three separate "bypass" flags exist for rate-limited authentication operations:

- **`rate_limit_guest_mint_bypass: false`** — A bypass exists for guest token minting rate limits; it is currently disabled.
- **`rate_limit_embed_token_bypass: false`** — A bypass exists for embed token rate limits; currently disabled.
- **`rate_limit_signup_mint_bypass: false`** — A bypass for signup token rate limits exists; currently disabled.

Knowing that bypasses exist (and can be enabled remotely via feature flags) tells attackers:
1. These rate-limited operations are real attack surfaces
2. The bypass flags are toggle-able — an insider or compromised flag system could enable them

### 3. MCP Tool Authorization Surface

The flags expose the complete list of active MCP (Model Context Protocol / AI Assistant) tools:

- **Admin-level tools enabled**: `mcp_admin_company_tools`, `mcp_admin_phone_tools`, `mcp_admin_pod_tools`
- **Public tools enabled**: `mcp_public_account_tools`, `mcp_public_company_tools`, `mcp_public_domain_tools`
- **Customer-facing write tools**: `mcp_client_company_details_write_tools`, `mcp_client_account_contact_write_tools`, `mcp_client_domain_stage_tools`

This reveals the complete capability surface of the AI assistant, including which write operations are MCP-enabled.

### 4. Tokenizer Architecture Disclosure

```json
"tokenizer_api": true,
"tokenizer_credential_swap": false,
"tokenizer_mtls_degraded": false,
"tokenizer_origin_diagnostics": true,
"tokenizer_projection_consume_cards": true,
"tokenizer_projection_consume_payment_methods": true,
"tokenizer_projection_consume_payment_gateways": true,
"tokenizer_projection_consume_customers": true
```

These flags reveal that the payment tokenizer is a separate microservice (`tokenizer_api: true`) with:
- mTLS enabled between services (`tokenizer_mtls_degraded: false`)
- A "credential swap" capability (`tokenizer_credential_swap: false` — disabled but exists)
- Origin diagnostics enabled (`tokenizer_origin_diagnostics: true`)

The existence of `tokenizer_credential_swap` as a named flag tells attackers that the tokenizer has a credential replacement/swap pathway.

### 5. 2FA and Legacy Auth State

```json
"2fa_disable_legacy_logins": true,
"2fa_disable_legacy_employee_logins": false,
"2fa_disable_legacy_employee_logins_frontend": true,
"2fa_disable_v2_mobile_auth_endpoints": false,
"2fa_disable_lowtraffic_v1auth_endpoints": true
```

Notably:
- **`2fa_disable_legacy_employee_logins: false`** — Employee legacy logins (without 2FA) are NOT disabled in the backend even though the frontend is configured to block them (`_frontend: true`). This frontend-only enforcement gap may be exploitable.

---

## Impact

The disclosed flag state allows attackers to:

1. **Target unenforced security controls**: Knowing `security_signup_caller_auth_enforce: false` allows targeted signup flow testing without worrying about caller authentication.

2. **Fingerprint tokenizer architecture**: The `tokenizer_*` flags confirm payment tokenizer details and the existence of a `credential_swap` mechanism.

3. **Plan MCP tool abuse**: The complete MCP tool list allows targeted testing of AI assistant endpoints for injection or privilege escalation.

4. **Identify rate limit bypass targets**: The three `rate_limit_*_bypass` flags name specific operations that have documented bypass mechanisms.

5. **Frontend/backend 2FA enforcement gap**: `2fa_disable_legacy_employee_logins: false` (backend not restricted) while `_frontend: true` (frontend restricted) may indicate that direct API calls by employees bypass 2FA enforcement.

---

## Affected Endpoints

```
GET /api/v1/features       → HTTP 200, no auth (all 8 CT/NWRA hosts)
GET /api/v1/features/mcp   → HTTP 200, no auth (same content, path prefix filter)
```

---

## Why This Endpoint Is Public

The CT Vue frontend source code (embedded in `two.onlineaccount.net/index.html`) confirms the endpoint is intentionally fetched before Keycloak loads:

```javascript
// Starts the two network steps src/kc-boot.js waits on before Keycloak...
window.__kcFeaturesRequest = fetch('/api/v1/features', { referrerPolicy: 'origin' })
  .then(function (r) { return r.json() })
```

The endpoint is designed to configure the app before login. The issue is not the existence of a pre-auth endpoint, but the **granularity of internal security state disclosed** beyond what the frontend needs for feature gating.

---

## Remediation

1. **Audit the flag list** — Remove or shadow any flag that reveals security mechanism state rather than UI feature availability. The frontend needs to know if dark mode is available; it does not need `security_signup_caller_auth_enforce`.

2. **Separate flag categories** — Return only "frontend UI" flags to unauthenticated callers. Backend security/operation flags should be omitted from the public endpoint.

3. **Consider flag names** — Even if values are false, flag names like `rate_limit_guest_mint_bypass` reveal the existence of rate limit bypass mechanisms.

---

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N = 5.3 Medium**

- AV:N — Remotely accessible
- AC:L — No special conditions
- PR:N — No auth required
- UI:N — No user interaction
- C:L — Internal system state disclosed, not direct data

---

## Related Findings

- **Report 36**: NWRA MCP server unauthenticated tool disclosure — same theme of internal service metadata exposure
- **Report 39**: CORS bypass — combined with CORS bypass, an attacker can read these flags cross-origin from any domain ending in `onlineaccount.net`
