# Report 28: Quickpay/OAP v2 Subdomains Expose Legacy Auth Endpoint Despite Disabled Flag

## Summary

Three `quickpay.*` subdomains and `two.onlineaccount.net` are publicly accessible deployments of the CT frontend application serving as guest payment portals. All expose `/api/v1/session` via POST (the legacy credential-based login endpoint) despite having the feature flag `2fa_disable_legacy_logins: true` set. The backend endpoint continues to process authentication requests and validate credentials, meaning any user with legacy (non-Keycloak) OAP credentials could still authenticate by bypassing the application UI.

## Affected Hosts

- `https://quickpay.onlineaccount.net/`
- `https://quickpay.northwestregisteredagent.com/`
- `https://quickpay.corporatetools.com/`
- `https://two.onlineaccount.net/`

## Vulnerability Details

### Subdomains Discovered

All four hosts are live deployments of the CT frontend application:
- **`quickpay.*`** — Guest payment portals for paying invoices without login (accessed via `#/guest-pay` hash route)
- **`two.onlineaccount.net`** — The main OAP v2 customer portal (CT frontend served under OAP domain)

Each host exposes the same API backend:
```
GET  /api/v3/health    → 200 "All gud!"
GET  /api/v1/features  → 200 (feature flags, unauthenticated)
```

### Legacy Auth Endpoint Still Active Despite Disabled Flag

The feature flags on all these hosts show:
```json
{
  "2fa_disable_legacy_logins": true,
  "2fa_disable_legacy_employee_logins": false,
  "2fa_ctfrontend_enable_keycloak": true
}
```

The flag `2fa_disable_legacy_logins: true` is intended to disable legacy (email+password) authentication in favor of Keycloak. However, the backend `/api/v1/session` endpoint remains active and processes credential submissions:

```bash
POST /api/v1/session
Content-Type: application/json
{"email": "user@example.com", "password": "password"}

→ {"success": false, "messages": "incorrect credentials"}
```

The response `incorrect credentials` (not "legacy logins disabled" or similar) confirms the endpoint is:
1. **Active and processing requests**
2. **Validating credentials against the database**
3. **Returning differentiated outcomes** (would return session for valid creds)

The flag appears to only control the frontend UI (redirecting users to Keycloak login flow), not the backend endpoint itself.

### Additional OAP Subdomains Confirmed

All OAP subdomains expose `/api/v1/features` unauthenticated:
- `accounts.onlineaccount.net/api/v1/features` → 200
- `nch.onlineaccount.net/api/v1/features` → 200
- `singlefiletechnologies.onlineaccount.net/api/v1/features` → 200
- `two.onlineaccount.net/api/v1/features` → 200
- `quickpay.onlineaccount.net/api/v1/features` → 200

### Interesting Feature Flags Disclosed

The `/api/v1/features` endpoints on these hosts also disclose security-sensitive operational state:

| Flag | Value | Implication |
|---|---|---|
| `2fa_disable_legacy_employee_logins` | `false` | Backend still accepts legacy employee credential auth |
| `2fa_disable_legacy_logins` | `true` | Customer legacy logins "disabled" (but endpoint active) |
| `2fa_disable_v2_mobile_auth_endpoints` | `false` | V2 mobile auth endpoints still active |
| `rate_limit_embed_token_bypass` | `false` | Embed token rate limiting bypass is off |
| `mcp_open_add_payment_method_tool_enabled` | `true` | MCP payment method addition tool enabled publicly |
| `mcp_public_account_tools` | `true` | MCP public account tools enabled |
| `guest_pay_card_entry_disabled` | `false` | Guest card entry is enabled |

**Critical flag: `2fa_disable_legacy_employee_logins: false`** — The flag that disables legacy logins for EMPLOYEES is still set to false. This means backend legacy credential authentication for employees is not disabled.

## Steps to Reproduce

```bash
# 1. Confirm all quickpay subdomains are live
curl -I https://quickpay.onlineaccount.net/
curl -I https://quickpay.northwestregisteredagent.com/
curl -I https://quickpay.corporatetools.com/
curl -I https://two.onlineaccount.net/

# 2. Confirm /api/v1/session POST endpoint is active despite disabled flag
curl -X POST https://two.onlineaccount.net/api/v1/session \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@test.com","password":"wrong"}'
# → {"success":false,"messages":"incorrect credentials"}
# (NOT "legacy logins disabled" - confirms endpoint is active and checking creds)

# 3. Check legacy employee login flag
curl https://two.onlineaccount.net/api/v1/features | python3 -c \
  "import sys,json; d=json.load(sys.stdin); print(d.get('2fa_disable_legacy_employee_logins'))"
# → false
```

## Impact

1. **Legacy auth bypass**: Any OAP user whose account was not migrated to Keycloak (or who still has a valid legacy session/credentials) can authenticate directly via `/api/v1/session` by calling the API directly, bypassing the Keycloak MFA flow
2. **Employee legacy auth active**: The `2fa_disable_legacy_employee_logins: false` flag confirms that the backend endpoint for employee authentication via legacy credentials is still active
3. **Persistent attack surface**: Even if no current users have legacy credentials, keeping the endpoint active means it can be re-activated or exploited if credentials are leaked from a breach
4. **Credential stuffing**: The active POST endpoint is a persistent target for credential stuffing attacks against legacy OAP customer accounts

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N**
**Score: 9.1 (Critical)** — if legacy credentials exist for active accounts; **Medium** if all legacy credentials are truly disabled in the database.

Recommend triaging at Medium until exploitation confirmed with valid legacy credentials.

## Recommendations

1. **Decommission `/api/v1/session` endpoint** — disable it at the router level (return 410 Gone), not just frontend flag
2. **Disable legacy employee login backend** — set `2fa_disable_legacy_employee_logins: true` and enforce it at the backend
3. **Restrict quickpay portals** — the guest payment portals should not expose the full API; only `/api/v3/guest_invoices` or equivalent should be accessible
4. **Remove unauthenticated feature flag endpoints** — `/api/v1/features` discloses too much internal operational state

## Related Findings

- Finding 15: Legacy auth `POST /api/v1/session` active on NWRA backend
- Finding 22: OAP subdomains expose feature flags unauthenticated
- Finding 25: KC admin-cli password grant on CT KC nwra realm
