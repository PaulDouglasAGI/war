# HackerOne Report: 200+ Internal Feature Flags Exposed Unauthenticated via /api/v1/features

**Program:** Corporate Tools  
**Handle:** peytonnafziger  
**Severity:** Medium (CVSS 5.3)

---

## Summary

The endpoint `GET /api/v1/features` returns over 200 internal feature flags without any authentication. The disclosed flags include internal architecture details, security configuration states, MCP admin tool categories, payment security bypass flags, and AI integration capabilities — giving an attacker a complete map of internal systems to target.

## Vulnerability Details

**Endpoint:** `GET https://onlineaccount.net/api/v1/features`  
**Also at:** `GET https://accounts.northwestregisteredagent.com/api/v1/features`  
**Authentication:** None required

## Proof of Concept

```bash
curl "https://onlineaccount.net/api/v1/features" \
  -H "X-HackerOne-Handle: peytonnafziger"
```

**Response (excerpt):**
```json
{
  "mcp_admin_company_tools": true,
  "mcp_admin_phone_tools": true,
  "mcp_admin_pod_tools": true,
  "security_signup_caller_auth_enforce": false,
  "tokenizer_api": true,
  "rate_limit_embed_token_bypass": false,
  "rate_limit_guest_mint_bypass": false,
  "2fa_disable_legacy_logins": true,
  "2fa_disable_legacy_employee_logins_frontend": true,
  "2fa_disable_lowtraffic_v1auth_endpoints": true,
  "2fa_ctfrontend_enable_keycloak": true,
  "agent_email_case_file": true,
  "ai_autoclose_email_auto_reply": true,
  "ai_autoclose_email_junk": true,
  "ai_chat_customer_account_context": true,
  "ai_chat_generated_ui": false,
  "ai_chat_marketing_dynamic_page_intros": true,
  "ai_chat_voice_input": true,
  ...
}
```

**Total flags returned:** 200+

## Security-Relevant Flags Exposed

| Flag | Value | Security Implication |
|------|-------|---------------------|
| `mcp_admin_company_tools` | `true` | Confirms admin MCP tools exist and are enabled |
| `mcp_admin_phone_tools` | `true` | Confirms admin phone tools exist and are enabled |
| `mcp_admin_pod_tools` | `true` | Confirms admin pod tools exist and are enabled |
| `security_signup_caller_auth_enforce` | `false` | Auth not enforced for signup callers |
| `rate_limit_embed_token_bypass` | `false` | Rate limit bypass exists (even if currently disabled) |
| `rate_limit_guest_mint_bypass` | `false` | Guest token minting bypass exists |
| `2fa_disable_lowtraffic_v1auth_endpoints` | `true` | Specific v1 endpoints have 2FA disabled |
| `tokenizer_api` | `true` | Payment tokenization API is enabled |

## Impact

1. **Internal architecture mapping**: An attacker gains a complete internal roadmap: which features are enabled, what security controls are bypassed, what AI and payment integrations exist.

2. **Admin MCP tool discovery**: The flags `mcp_admin_company_tools`, `mcp_admin_phone_tools`, and `mcp_admin_pod_tools` confirm the existence of privileged admin MCP endpoints. These can be directly targeted in a privilege escalation attack.

3. **Security posture inference**: Flags like `rate_limit_guest_mint_bypass` and `security_signup_caller_auth_enforce: false` tell an attacker which security controls are weaker and where to focus bypass attempts.

4. **Attack planning**: An attacker can use this endpoint as a first reconnaissance step before probing other targets, knowing exactly what systems are deployed and their current states.

## Notes

- This endpoint is intentionally public for feature-flag-based frontend rendering (A/B testing, gradual rollouts). However, the flags should be filtered to return only UI-safe flags without exposing internal security states and admin tool configurations.
- The same endpoint is accessible on `accounts.northwestregisteredagent.com/api/v1/features` (confirmed during testing).

## Suggested Fix

1. Filter the flags returned to public endpoints — only expose flags that are safe for public consumption (e.g., UI rendering flags).
2. Move security-sensitive and admin configuration flags to authenticated endpoints.
3. Consider a separate `/api/v1/public_features` endpoint that only returns explicitly whitelisted flags.

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **5.3 (Medium)**

- Attack Vector: Network
- Complexity: Low
- Privileges Required: None
- User Interaction: None
- Scope: Unchanged
- Confidentiality: Low (internal configuration, not user data)
- Integrity: None
- Availability: None
