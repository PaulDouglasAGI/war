# Finding 13: Unauthenticated Feature Flags Endpoint Exposes 270 Internal Configuration Flags

## Severity
**Low–Medium** (CVSS 3.1: 5.3 — AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)

## Summary
The endpoint `GET /api/v1/features` returns 270 internal feature flags without any authentication. These flags reveal internal security configurations, payment architecture details, AI feature states, and MCP tool capability mappings.

## Affected URLs
- `https://oauth.at.two.onlineaccount.net/api/v1/features`
- `https://accounts.northwestregisteredagent.com/api/v1/features`
- `https://ct-frontend.corporatetools.com/api/v1/features` (via build path proxy)

## Steps to Reproduce
```bash
curl -s "https://oauth.at.two.onlineaccount.net/api/v1/features"
```

## Response (270 flags, truncated)
```json
{
  "2fa_ctfrontend_enable_keycloak": true,
  "2fa_disable_legacy_employee_logins": false,
  "2fa_disable_legacy_logins": true,
  "2fa_disable_legacy_employee_logins_frontend": true,
  "2fa_disable_v2_mobile_auth_endpoints": false,
  "mcp_admin_company_tools": true,
  "mcp_admin_phone_tools": true,
  "mcp_admin_pod_tools": true,
  "mcp_public_account_tools": true,
  "tokenizer_api": true,
  "tokenizer_credential_swap": false,
  "tokenizer_mtls_degraded": false,
  "tokenizer_origin_diagnostics": true,
  "tokenizer_projection_consume_cards": true,
  "tokenizer_projection_consume_payments": true,
  "tokenizer_projection_consume_payment_methods": true,
  "security_signup_caller_auth_enforce": false,
  "security_signup_caller_signing_disabled": false,
  "stageline_disable_account_signup_email": false,
  "venmo_enabled": true,
  "wallet_autopay_token_release": false,
  ...
}
```

## Security-Relevant Disclosures

### 2FA Configuration
- `2fa_disable_legacy_logins: true` — legacy login should be disabled, but backend endpoints are still active (see Finding 15)
- `2fa_disable_legacy_employee_logins: false` — employee legacy logins are **still enabled**
- `2fa_disable_v2_mobile_auth_endpoints: false` — v2 mobile auth endpoints still active

### Payment Tokenizer Architecture
- `tokenizer_api: true` — tokenizer service is live
- `tokenizer_mtls_degraded: false` — mTLS is functional
- 22 `tokenizer_projection_consume_*` flags reveal event-sourced architecture (cqrs/event sourcing pattern) for payment card data

### Admin MCP Tool Catalog
- `mcp_admin_company_tools`, `mcp_admin_phone_tools`, `mcp_admin_pod_tools` — reveals admin-level tool categories

### Security Gaps
- `security_signup_caller_auth_enforce: false` — caller authentication is NOT enforced during signup
- `tokenizer_credential_swap: false` — credential swap disabled (security control state)

## Impact
An attacker can enumerate:
1. Which 2FA controls are active vs. disabled (useful for auth bypass research)
2. Payment processing architecture (event sourcing, projections, tokenizer state)
3. Which MCP tools are admin-only vs. public
4. Internal workflow automation states (stageline automation, SMS disablement flags)

## Recommendation
Restrict `/api/v1/features` to authenticated users or server-to-server requests only. At minimum, strip security-sensitive flag names from the public response.
