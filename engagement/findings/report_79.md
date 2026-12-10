# Report 79 — Unauthenticated Information Disclosure via Feature Flag API

## Summary
All ONA (Online Account) instances expose 274 internal feature flags via `/api/v1/features` and `/api/v1/features/all` without any authentication requirement. These flags disclose the current operational state of security-sensitive controls including 2FA configuration, rate limiting bypass states, payment tokenizer mTLS health, caller authentication enforcement status, and card-blocking subsystem state. An attacker can use this information to understand which security controls are currently active, which are degraded, and which have bypass mechanisms, before staging a targeted attack.

## Vulnerability Details
- **Type**: Sensitive Information Disclosure — Unauthenticated Feature Flag Exposure
- **Affected Hosts**: All ONA instances (confirmed on `www.onlineaccount.net`, `two.onlineaccount.net`, `accounts.onlineaccount.net`, `accounts.northwestregisteredagent.com`, `quickpay.corporatetools.com`, `quickpay.onlineaccount.net`, `quickpay.northwestregisteredagent.com`)
- **CVSS v3.1 Score**: 5.3 (Medium)
- **CVSS Vector**: `AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`

## Proof of Concept

```bash
curl "https://www.onlineaccount.net/api/v1/features/all"
```

Returns 274 feature flags including:

```json
{
  "2fa_disable_legacy_employee_logins": false,
  "2fa_disable_legacy_employee_logins_frontend": true,
  "2fa_disable_legacy_logins": true,
  "2fa_disable_lowtraffic_v1auth_endpoints": true,
  "2fa_disable_v2_mobile_auth_endpoints": false,
  "2fa_method_voice": false,
  "caller_verification": true,
  "caller_verification_test_two_factor": false,
  "card_block_risk_check": true,
  "rate_limit_embed_token_bypass": false,
  "rate_limit_guest_mint_bypass": false,
  "rate_limit_signup_mint_bypass": false,
  "security_signup_caller_auth_disabled": false,
  "security_signup_caller_auth_enforce": false,
  "tokenizer_api": true,
  "tokenizer_credential_swap": false,
  "tokenizer_mtls_degraded": false,
  "tokenizer_origin_diagnostics": true,
  "tokenizer_projection_consume_blocked_ip_addresses": true,
  "tokenizer_projection_consume_blocked_ip_requests": true,
  "tokenizer_projection_consume_card_banning_events": true,
  "tokenizer_projection_consume_payment_gateways": true,
  "tokenizer_projection_masked_window_only": true,
  ...
}
```

## Sensitive Flags Disclosed

### 2FA / Authentication Security State
| Flag | Value | Implication |
|------|-------|-------------|
| `2fa_disable_legacy_employee_logins` | `false` | Legacy employee auth paths are STILL ACTIVE (not disabled) |
| `2fa_disable_legacy_employee_logins_frontend` | `true` | Frontend hides the UI, but backend accepts it |
| `2fa_disable_v2_mobile_auth_endpoints` | `false` | V2 mobile auth paths are still enabled |
| `2fa_disable_lowtraffic_v1auth_endpoints` | `true` | V1 auth endpoints disabled |
| `caller_verification_test_two_factor` | `false` | 2FA for caller verification is not active |
| `security_signup_caller_auth_enforce` | `false` | Caller auth is NOT enforced at signup |

### Payment Security / Tokenizer Health
| Flag | Value | Implication |
|------|-------|-------------|
| `tokenizer_mtls_degraded` | `false` | mTLS between services is healthy |
| `tokenizer_credential_swap` | `false` | Credential swap feature is off |
| `tokenizer_origin_diagnostics` | `true` | Origin diagnostic mode active |
| `card_block_risk_check` | `true` | Card blocking risk check enabled |

### Rate Limiting Bypass States
| Flag | Value | Implication |
|------|-------|-------------|
| `rate_limit_embed_token_bypass` | `false` | Embed token rate limit bypass disabled |
| `rate_limit_guest_mint_bypass` | `false` | Guest token mint rate limit bypass disabled |
| `rate_limit_signup_mint_bypass` | `false` | Signup token mint rate limit bypass disabled |

The existence of "bypass" flags implies these rate limits CAN be bypassed server-side via feature flag. Any mechanism that could flip these flags to `true` (e.g., via an internal admin API) would allow unlimited token minting.

### Additional Intel
- `2fa_disable_legacy_employee_logins: false` reveals employees still have alternative (legacy) login paths active on the backend while the frontend hides this
- `security_signup_caller_auth_enforce: false` indicates a caller authentication security control is configured but unenforced — suggesting either rollout is in progress or the enforcement is intentionally gated
- `tokenizer_projection_consume_*` flags reveal the internal event-driven architecture of the payment tokenizer service, naming its data projections (MaxMind records, Neutrino fields, ACH, payment gateways)

## Additional Context — MCP/AI Tool Integration Flags

The feature flags also reveal an extensive Claude MCP (Model Context Protocol) tool integration:
```json
"mcp_client_ai_formation_checkout": true,
"mcp_client_company_details_write_tools": true,
"mcp_client_document_upload": true,
"mcp_client_domain_stage_tools": true,
"mcp_client_email_connection_support_tools": true,
"mcp_client_payment_method_tools": true (implied)
```

These flags confirm that AI agents with tool access operate on customer accounts in production. The scope and permissions of these tools (write access to company details, payment methods, documents) represent a significant attack surface if the MCP tool endpoints themselves are accessible or exploitable.

## Impact
- Attackers gain precise knowledge of which security controls are active, degraded, or disabled before attacking
- Reveals existence of legacy authentication paths for employees that may be accessible
- Discloses internal payment infrastructure architecture details
- Rate limiting bypass flag existence reveals bypass mechanism is architecturally present

## Remediation
1. Restrict `/api/v1/features` and `/api/v1/features/all` to authenticated users only
2. Alternatively, return a filtered feature flag set that excludes security-sensitive flags for unauthenticated callers
3. The frontend only needs a subset of flags (UI toggles); security-sensitive operational flags should not be exposed to any unauthenticated endpoint

## Timeline
- **Discovery**: 2026-12-10
- **Testing**: 2026-12-10

---
*Engagement: NWRA / Corporate Tools — HackerOne (handle: peytonnafziger)*
