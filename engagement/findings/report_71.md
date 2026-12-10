# Report 71: Unauthenticated Feature Flag Disclosure Exposing Internal Infrastructure Details

**Program:** NW Registered Agent / Corporate Tools (HackerOne)  
**Asset:** *.northwestregisteredagent.com, *.corporatetools.com, *.onlineaccount.net  
**Severity:** Low  
**CVSS Score:** 5.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**Status:** New  

---

## Summary

The `/api/v1/features` endpoint on all Online Account (ONA) instances returns a JSON object containing 274 feature flags with no authentication required. Among these flags are 31+ entries that reveal sensitive details about internal infrastructure: payment tokenizer architecture, MCP admin tool enablement status, rate-limiting bypass states, and security authentication control flags. This endpoint is replicated identically across all tested ONA instances and subdomains.

---

## Vulnerability Details

**Endpoint:** `GET /api/v1/features`  
**Authentication Required:** None  
**Affected Instances:** All ONA instances (confirmed on 10+ hosts)  

**Confirmed Affected Hosts:**
- `accounts.northwestregisteredagent.com`
- `accounts.onlineaccount.net`
- `one.onlineaccount.net`
- `two.onlineaccount.net`
- `quickpay.corporatetools.com`
- `quickpay.northwestregisteredagent.com`
- `quickpay.onlineaccount.net`
- All other `*.onlineaccount.net` and `*.northwestregisteredagent.com` ONA instances

---

## Proof of Concept

```bash
curl -s https://accounts.northwestregisteredagent.com/api/v1/features | python3 -m json.tool | head -50
```

**Total flags returned:** 274  
**Response size:** ~10,738 bytes

---

## Sensitive Flags Disclosed

### Tokenizer Payment Infrastructure (20 flags)

The flags below reveal the existence and operational state of a payment tokenization service and its internal event sourcing architecture:

```json
"tokenizer_api": true,
"tokenizer_origin_diagnostics": true,
"tokenizer_mtls_degraded": false,
"tokenizer_credential_swap": false,
"tokenizer_projection_consume_automated_clearing_houses": true,
"tokenizer_projection_consume_banned_neutrino_fields": true,
"tokenizer_projection_consume_blocked_ip_addresses": true,
"tokenizer_projection_consume_blocked_ip_requests": true,
"tokenizer_projection_consume_card_banning_events": true,
"tokenizer_projection_consume_cards": true,
"tokenizer_projection_consume_clients": true,
"tokenizer_projection_consume_customers": true,
"tokenizer_projection_consume_data_hash_records": true,
"tokenizer_projection_consume_gateway_errors": true,
"tokenizer_projection_consume_maxmind_records": true,
"tokenizer_projection_consume_minfraud_settings": true,
"tokenizer_projection_consume_payment_gateways": true,
"tokenizer_projection_consume_payment_method_validations": true,
"tokenizer_projection_consume_payment_methods": true,
"tokenizer_projection_consume_payments": true,
"tokenizer_projection_consume_verified_customers": true
```

**Key inferences:**
- `tokenizer_mtls_degraded: false` — Reveals the payment tokenizer uses mTLS (mutual TLS) and that a degraded fallback mode exists
- `tokenizer_credential_swap: false` — Reveals a credential-swap mechanism in the tokenizer
- The 19 `tokenizer_projection_consume_*` flags expose the full internal event sourcing / CQRS projection pipeline and data models

### MCP Admin Tools Enabled (3 flags)

```json
"mcp_admin_company_tools": true,
"mcp_admin_phone_tools": true,
"mcp_admin_pod_tools": true
```

Reveals that admin-level MCP tools exist for company management, phone management, and pod management. Combined with the MCP server unauthenticated tool disclosure (Report 69), this confirms admin capabilities in the AI assistant.

### Rate Limiting Bypass Flags (3 flags)

```json
"rate_limit_embed_token_bypass": false,
"rate_limit_guest_mint_bypass": false,
"rate_limit_signup_mint_bypass": false
```

Reveals the existence of rate-limiting bypass mechanisms for token minting flows. Even though currently `false`, attackers now know:
1. Bypass mechanisms exist and can be enabled
2. The exact feature flag names (enabling targeted monitoring for config changes)
3. Three distinct token minting flows: `embed`, `guest`, and `signup`

### Security Authentication Control Flags (3 flags)

```json
"security_signup_caller_auth_disabled": false,
"security_signup_caller_auth_enforce": false,
"security_signup_caller_signing_disabled": false
```

Reveals an optional caller authentication/signing mechanism for the signup flow. `_disabled: false` and `_enforce: false` suggests this security layer currently does neither enforce nor is disabled (intermediate state). An attacker learns:
- A signing/auth layer wraps the signup API caller
- It can be toggled on or off via feature flags
- It is currently in a non-enforcing state

### Additional Noteworthy Flags

```json
"caller_verification": true,
"caller_verification_test_two_factor": false
```
Two-factor caller verification is live but a test mode exists.

```json
"free_identity_services_daily_cap_disabled": false,
"free_identity_services_preflight_disabled": false
```
Identity services have disableable rate caps and preflight checks.

---

## Impact

**Information Disclosure:** An unauthenticated attacker gains a detailed map of:
- Payment processing infrastructure components and their operational states
- Security mechanism on/off switches (rate limiting, auth bypasses, mTLS states)
- Internal event sourcing pipeline and data entities processed
- Admin feature availability in the AI assistant layer

**Reconnaissance Value:** This flag set enables attackers to:
1. Target payment infrastructure with knowledge of exact pipeline components
2. Identify when security bypasses become enabled by periodically polling this endpoint
3. Understand which security layers are non-enforcing without probing them
4. Correlate with other findings (e.g., MCP admin tools disclosure) to plan escalated attacks

---

## Steps to Reproduce

```bash
# Returns 274 flags with no credentials
curl -s https://accounts.northwestregisteredagent.com/api/v1/features

# Confirmed on quickpay subdomain too (no auth check there either)
curl -s https://quickpay.corporatetools.com/api/v1/features

# Extract sensitive flags
curl -s https://accounts.northwestregisteredagent.com/api/v1/features | \
  python3 -c "
import sys,json
d=json.load(sys.stdin)
sensitive = [k for k in d if any(x in k for x in ['tokenizer','security_signup','rate_limit'])]
for k in sorted(sensitive): print(f'{k}: {d[k]}')
"
```

---

## Affected Assets

All ONA instances share this endpoint, including:
- 10+ `*.northwestregisteredagent.com` subdomains
- `*.onlineaccount.net` instances
- `quickpay.*` subdomains

---

## Recommendations

1. **Require authentication** for `/api/v1/features`. Feature flags intended only for logged-in users should not be served to anonymous callers.
2. **Segment feature flags by audience.** Create a public subset (e.g., UI behavior flags) that is safe to expose to anonymous users, and restrict infrastructure/security flags to authenticated sessions.
3. **Remove infrastructure state flags** from client-side feature flags entirely. Whether `tokenizer_mtls_degraded` is true or false is not needed by the frontend JS; this belongs in backend configuration only.
4. **Remove security bypass flags** (`security_signup_caller_auth_*`, `rate_limit_*_bypass`) from the publicly readable flag set.

---

## Researcher Notes

- This endpoint also exists on the new `quickpay.*` subdomains (see QUEUE), confirming it's a system-wide pattern
- The `tokenizer_projection_consume_*` flags name specific internal domain model entities (cards, customers, payment methods, payment gateways, maxmind, neutrino) — exposing the entire technology stack for fraud detection
- The response is identical across all tested ONA instances, confirming a shared backend flag store
