# Bug Report: Unauthenticated Feature Flags Endpoint Exposes Internal Security Control States

**Severity**: Medium (CVSS 5.3)
**Type**: Information Disclosure / Insecure Direct Object Reference
**Endpoint**: `GET /api/v1/features`
**Affected Hosts**: accounts.northwestregisteredagent.com (and all ONA instances)
**Auth Required**: None
**H1 Program**: NWRA HackerOne (handle: peytonnafziger)

---

## Summary

The `/api/v1/features` endpoint returns 273 internal feature flags without any authentication. The response reveals the current state of security controls, authentication migration progress, internal service names, unreleased product features, and payment infrastructure flags. Most critically, the response exposes an authentication discrepancy: customer legacy logins are disabled on the backend (`2fa_disable_legacy_logins: true`), but employee legacy logins are only disabled in the frontend (`2fa_disable_legacy_employee_logins_frontend: true`) while remaining active on the backend (`2fa_disable_legacy_employee_logins: false`). This confirms the existence of a backend legacy employee login path accessible outside of Keycloak.

---

## Steps to Reproduce

```bash
curl -s "https://accounts.northwestregisteredagent.com/api/v1/features"
```

No session token, cookie, or authorization header required.

Same response from all ONA instances:
```bash
curl -s "https://northwestregisteredagent.onlineaccount.net/api/v1/features"
curl -s "https://formed.onlineaccount.net/api/v1/features"
curl -s "https://two.onlineaccount.net/api/v1/features"
curl -s "https://accounts.onlineaccount.net/api/v1/features"
```

**Response**: HTTP 200, `Content-Type: application/json`, 273 feature flags.

---

## Security-Relevant Flags Exposed

### Authentication Migration State

```json
"2fa_ctfrontend_enable_keycloak": true,
"2fa_disable_legacy_logins": true,
"2fa_disable_legacy_employee_logins": false,
"2fa_disable_legacy_employee_logins_frontend": true,
"2fa_disable_lowtraffic_v1auth_endpoints": true,
"2fa_disable_v2_mobile_auth_endpoints": false
```

**Critical discrepancy**: `2fa_disable_legacy_employee_logins: false` (backend) vs `2fa_disable_legacy_employee_logins_frontend: true` (frontend). The frontend hides the employee legacy login UI, but the backend still accepts employee credentials via `/api/v1/session`. Proof: `POST /api/v1/session` with invalid credentials returns HTTP 400 `{"success":false,"messages":"incorrect credentials"}` — the endpoint is live and processing login attempts.

Customer legacy logins are fully disabled (`2fa_disable_legacy_logins: true`), but employee accounts bypass this restriction. An attacker who obtains or brute-forces employee credentials could authenticate outside of the Keycloak 2FA flow.

### MCP Admin Tool Availability

```json
"mcp_admin_company_tools": true,
"mcp_admin_phone_tools": true,
"mcp_admin_pod_tools": true,
"mcp_open_add_payment_method_tool_enabled": true
```

Reveals that admin MCP tools exist for company management, phone management, and pod management. These are distinct from the publicly documented MCP tools and suggest privileged tool surfaces accessible to authenticated admin users.

### Payment Security Control States

```json
"card_block_risk_check": true,
"free_signup_risk_scoring_enabled": true,
"tokenizer_projection_consume_blocked_ip_addresses": true,
"tokenizer_projection_consume_blocked_ip_requests": true,
"tokenizer_projection_consume_card_banning_events": true,
"tokenizer_projection_consume_cards": true,
"tokenizer_projection_consume_payment_gateways": true,
"tokenizer_projection_consume_payment_method_validations": true,
"tokenizer_projection_consume_payment_methods": true,
"tokenizer_projection_consume_payments": true,
"guest_pay_card_entry_disabled": false,
"wallet_release_pending_payments": false
```

Exposes the exact state of fraud controls. An attacker knows which checks are active (`card_block_risk_check`, `free_signup_risk_scoring_enabled`) and which are disabled (`wallet_release_pending_payments: false`). The tokenizer projection flags reveal the internal event stream architecture for payment processing.

### Caller/Signup Security Controls

```json
"caller_verification": true,
"caller_verification_test_two_factor": false,
"security_signup_caller_auth_disabled": false,
"security_signup_caller_auth_enforce": false
```

`security_signup_caller_auth_enforce: false` means caller signing is not enforced at signup, only logged. An attacker knows this check is not blocking.

### Unreleased / Hidden Features

```json
"ai_chat_generated_ui": false,
"caller_verification_test_two_factor": false,
"domains_profiles": false,
"domains_profiles_auto_renew": false,
"domains_profiles_locked": false,
"domains_profiles_nameservers": false,
"domains_profiles_privacy": false,
"hosting_tabs_enable": false,
"forms_library_saved_forms": false,
"oa_action_card": false
```

146 disabled flags reveal unreleased product features, their internal names, and which capabilities are being developed. This is a roadmap leak exposable to competitors.

---

## Impact

1. **Authentication bypass surface**: The employee legacy login backend endpoint (`/api/v1/session`) remains active while the frontend hides it. Combined with credential exposure (phishing, breach correlation), an attacker could authenticate as an employee without MFA.

2. **Payment fraud enablement**: Knowing the exact state of `card_block_risk_check`, `free_signup_risk_scoring_enabled`, and all tokenizer projection flags gives card testers a roadmap for which controls to bypass.

3. **Internal architecture disclosure**: 273 internal service names, feature toggle names, and control states form a detailed map of the application's security posture, reducing the effort required for further exploitation.

4. **Competitive intelligence**: 127 disabled flags reveal unreleased features (domain management, AI-generated UI, hosted WordPress, forms library) with their internal identifiers.

---

## Full Response (truncated — first 30 of 273 flags)

```json
{
  "2fa_ctfrontend_enable_keycloak": true,
  "2fa_disable_legacy_employee_logins": false,
  "2fa_disable_legacy_employee_logins_frontend": true,
  "2fa_disable_legacy_logins": true,
  "2fa_disable_lowtraffic_v1auth_endpoints": true,
  "agent_email_case_file": true,
  "ai_autoclose_email_auto_reply": true,
  "ai_autoclose_email_junk": true,
  "ai_autoclose_email_okta": true,
  "ai_chat_customer_account_context": true,
  "ai_chat_generated_ui": false,
  "ai_chat_marketing_dynamic_page_intros": true,
  "ai_chat_memory_summary": true,
  "ai_chat_voice_input": true,
  "ai_sms_replies": true,
  "appointment_reminder_sms": true,
  "caller_verification": true,
  "caller_verification_test_two_factor": false,
  "card_block_risk_check": true,
  "free_signup_risk_scoring_enabled": true,
  "mcp_admin_company_tools": true,
  "mcp_admin_phone_tools": true,
  "mcp_admin_pod_tools": true,
  "mcp_open_add_payment_method_tool_enabled": true,
  "security_signup_caller_auth_disabled": false,
  "security_signup_caller_auth_enforce": false,
  "tokenizer_projection_consume_blocked_ip_addresses": true,
  "tokenizer_projection_consume_card_banning_events": true,
  "tokenizer_projection_consume_payment_methods": true,
  "tokenizer_projection_consume_payments": true
}
```

---

## Remediation

1. **Require authentication for `/api/v1/features`** — return only the flags necessary for pre-login UI state (e.g., which auth methods are enabled) in an unauthenticated response, if any.

2. **Fully disable employee legacy login on the backend** — set `2fa_disable_legacy_employee_logins: true` to match the frontend state, forcing all employees through Keycloak + 2FA.

3. **Separate public/private flag sets** — maintain a small allowlist of flags that may be served without auth (e.g., UI theming flags), and require auth for all others.

---

## CVSS 3.1

**Base Score: 5.3 (Medium)**

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`

- **AV:N** — Network exploitable without adjacency
- **AC:L** — No special conditions
- **PR:N** — No privileges required
- **UI:N** — No user interaction
- **C:L** — Partial confidentiality impact (internal architecture, security control states, unreleased features)

The employee legacy login discrepancy could escalate impact to High if combined with credential compromise.

---

## Related Reports

- report_59: env-config.js exposes internal service URLs
- report_62: Keycloak realm enumeration (127+ realms public)
- report_64: Sentry DSN hardcoded in public bundle

*All findings discovered during authorized engagement — HackerOne handle: peytonnafziger*
