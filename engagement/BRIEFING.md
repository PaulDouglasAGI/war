# Corporate Tools Bug Bounty — Engagement Briefing
**Last updated:** 2026-12-10  
**Status:** ACTIVE — 7-day autonomous engagement  
**Branch:** `claude/automate-bug-bounty-rTD2Z`

---

## CRITICAL CONSTRAINTS — READ FIRST

- Add `X-HackerOne-Handle: peytonnafziger` header to **every** request to in-scope targets
- CACERT: `/root/.ccr/ca-bundle.crt` on all curl requests
- Must use `curl` subprocess for HTTP (urllib fails through proxy)
- **Maximum 3 test accounts** — already at 3: DO NOT create more
- Test card numbers only — **STOP before final submit/pay step** on any checkout
- Feedback comment XSS (unauthenticated endpoint): **DO NOT RUN UNSUPERVISED** — user must be present
- acoparte.com: **NOT A CONFIRMED TARGET** — do not test
- All findings committed to `engagement/findings/` before each session ends

---

## Program Info

**Program:** Corporate Tools (HackerOne)  
**Handle:** peytonnafziger  
**In-scope:** corporatetools.com, northwestregisteredagent.com, onlineaccount.net, onlineaccount-payments.com  
**Out-of-scope:** epik.com (explicitly excluded by user), acoparte.com (not confirmed in-scope), third-party services, payment processors

---

## Test Accounts (DO NOT CREATE MORE — AT LIMIT)

| Account | Email | Password | NWRA Account ID |
|---------|-------|----------|-----------------|
| ACCT1 | hackeronenwa1@mailinator.com | HackerOne2024!CT | 5cf52a08-088a-4fc1-b25e-b526739d87ed |
| ACCT2 | hackeronenwa2@mailinator.com | HackerOne2024!CT | fb8cd27a-1d2f-4f55-aa70-62ca4d49b1d3 |
| ACCT3 | hackeronenwa3@mailinator.com | HackerOne2024!CT | (created via MCP tool — may not be finalized) |

**ACCT1 Company:** HackerOne peytonnafziger LLC  
**ACCT1 Company ID:** `1496f2e7-47de-41d5-9c06-4f6dd618041f`

---

## Token Setup

KC tokens expire every ~1 hour. Refresh scripts are in `engagement/scripts/`.

```bash
# Check if tokens are fresh (need refresh if older than 50 min)
TOKEN_FILE="/tmp/ct_engagement/token.txt"
TOKEN2_FILE="/tmp/ct_engagement/token2.txt"

# If files don't exist or are stale, run:
mkdir -p /tmp/ct_engagement
node /home/user/war/engagement/scripts/refresh_token.js
node /home/user/war/engagement/scripts/refresh_token2.js

# Read tokens
TOKEN=$(cat /tmp/ct_engagement/token.txt)
TOKEN2=$(cat /tmp/ct_engagement/token2.txt)
```

The HS256 internal token (for onlineaccount.net API calls) is obtained via:
```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  "https://onlineaccount.net/api/v3/client/auth/refresh" \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-HackerOne-Handle: peytonnafziger"
```

---

## Architecture Map

| Service | URL | Notes |
|---------|-----|-------|
| NWRA Customer API | onlineaccount.net | Main API — HS256 tokens |
| ONA Instance (CT brand) | accounts.onlineaccount.net | NEW: discovered via JS cancel-compliance redirect; CORS wildcard (Report 76) |
| ONA Instance (NWRA brand) | accounts.northwestregisteredagent.com | NEW: same CORS wildcard as www.onlineaccount.net |
| QuickPay (CT) | quickpay.corporatetools.com | NEW: Keycloak bypass subdomain, CORS wildcard (Report 75) |
| QuickPay (ONA) | quickpay.onlineaccount.net | NEW: same as above |
| QuickPay (NWRA) | quickpay.northwestregisteredagent.com | NEW: same as above |
| NWRA KC (Customer) | id.northwestregisteredagent.com | Realm: northwestregisteredagent.com; claudeai scope |
| CT KC (Employee) | id.corporatetools.com | Realm: corptools — 47 scopes exposed |
| CT SSO | sso.corporatetools.com | Employee realm |
| NWRA MCP | mcp.northwestregisteredagent.com | POST / — 123+ tools, auth optional |
| CT MCP | chat-agent.corporatetools.com/api/v1/agents/public/mcp | tools/list may need auth now |
| CT Builder API | builder-api.corporatetools.com | Accepts NWRA customer tokens (Finding #4) |
| CT Legal API | legal-api.corporatetools.com | Needs interslice session auth |
| CT IAM | iam.corporatetools.com | iam-rails; /api/v1/users, /api/v1/roles → 401; no CORS wildcard |
| CT IAM v2 | iam.corporatetools.com | /api/v2/users, /api/v2/accounts → 401 |
| CT Stageline API | stageline-api.corporatetools.com | /health 200; /api/v1/analytics → 401; all else 404 |
| CT Stageline | stageline.corporatetools.com | Vue SPA; missing ALL security headers (Report 93); no CSP/HSTS/X-Frame |
| CT v2-chat | v2-chat.corporatetools.com | AnyCable 1.6.2; unauthenticated WS connect (HTTP/1.1 required); channels need auth |
| CT Comms Livechat | comms-livechat.corporatetools.com | AnyCable 1.5.6; immediately disconnects unauthorized |
| CT Industry Insights | industry-insights-api.corporatetools.com | Rails; /api/v1/insights → 401; /api/v1/reports → 401; no CORS |
| CT Notifications | notifications.corporatetools.com | 403 IP-blocked from cloud container |
| CT Matomo | matomo.corporatetools.com | /matomo.php 200; admin panel nginx-blocked; PHP 8.4.28 |
| CT Workflows | workflows.corporatetools.com | Unreachable |
| Tokenizer | embed.securepay.onlineaccount-payments.com | /sdk/v1/tokenizer.js public; embed forms 401 |
| ONA Instance (two) | two.onlineaccount.net | Same CORS wildcard suffix match as v3 |
| CT API (Backend) | api.corporatetools.com | /graphql → 401; /store_session → 401; CORS reflects *.onlineaccount.net |
| NWRA WordPress | northwestregisteredagent.com | WP with 13+ custom plugins; REST API enumeration (Report 73) |
| CT Frontend | ct-frontend.corporatetools.com | Build 2.56.109 (index-mZQd5A4c.js, 65KB entry); 2.56.99 also active |
| CT Frontend Bundle | ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed.../assets/main-G_Fr0-9u.js | 3.8MB, in scratchpad as ct_entry.js |

---

## Confirmed Findings (11 Total — Reports Written)

All reports in `engagement/findings/`. See `all_reports_submission.md` for submission-ready text.

| # | File | Title | Severity | Status |
|---|------|-------|----------|--------|
| 1 | report_2_guest_find.md | Unauthenticated invoice retrieval via guest_find | High 7.5 | Needs invoice UUID to strengthen |
| 2 | report_8_orders_idor.md | IDOR on /companies/{id}/orders | Med 6.5 | Confirmed HTTP 200 vs 403 |
| 3 | report_4_mcp_account_creation.md | MCP unauthenticated account creation + token leak | Med 6.4 | Full exploit chain confirmed |
| 4 | report_1_builder_api.md | Customer JWTs on internal builder-api | Med 6.3 | Confirmed 201 Created |
| 5 | report_94.md | Unauthenticated feedback, no rate limit, company_id injection | Med 5.3+ | Confirmed; XSS untested |
| 6 | report_6_mcp_unauthenticated.md | Unauthenticated MCP tool enumeration | Med 5.3 | Confirmed |
| 7 | report_7_oidc_scope_disclosure.md | OIDC scopes leak internal infra | Med 5.3 | 47 scopes confirmed |
| 8 | report_3_feature_flags.md | 200+ feature flags unauthenticated | Med 5.3 | Confirmed |
| 9 | report_92.md | WordPress REST API info disclosure (272 routes) | Low 5.3 | Confirmed |
| 10 | report_93.md | stageline.corporatetools.com missing security headers | Low 4.3 | Confirmed |
| 11 | report_5_hs256_jwt.md | HS256 JWT account_id in header | Low 4.9 | Design issue, all bypasses rejected |

---

## Key IDs for Testing

```
ACCT1 account_id:         5cf52a08-088a-4fc1-b25e-b526739d87ed
ACCT1 company_id:         1496f2e7-47de-41d5-9c06-4f6dd618041f
ACCT1 compliance_event:   455b6a1a-0c34-417d-ba73-7035d8ca3950
ACCT1 filing_id:          1e63920b-1a27-43b1-98fb-a8e674fa0048
ACCT1 registration_id:    28292bcb-bba5-4b19-9cd5-67d180ed056f
ACCT2 account_id:         fb8cd27a-1d2f-4f55-aa70-62ca4d49b1d3
```

---

## What's NOT Been Tested (Remaining Work)

See `engagement/QUEUE.md` for the prioritized work list. Key gaps:

1. **legal-api.corporatetools.com** — interslice session auth not cracked yet
2. **ActionCable WebSocket** at `wss://onlineaccount.net/api/v3/cable`
3. **KC OTP BLOCKER** — mailinator MX rejecting NWRA emails permanently; ALL KC-auth-required testing blocked
4. **Invoice UUID** — needed to prove report_2_guest_find actual data exposure
5. **Builder API endpoints beyond /websites** — /templates, /themes, /pages, etc.
6. **CT LazyLoaded bundles** — GuestPay-BYQ33I6M.js, McpSignupDone-tICU1uHb.js, FreeAccountSignup-BwdFtzds.js
7. **northwestregisteredagent.com** vs onlineaccount.net differences
8. **Feedback comment stored XSS** — requires supervisor present
9. **stageline-api.corporatetools.com** — all routes 404 without KC token
10. **industry-insights-api.corporatetools.com** — auth-gated, needs KC token

---

## Technical Notes

### How the NWRA MCP works
- Endpoint: `POST https://mcp.northwestregisteredagent.com/`
- Protocol: JSON-RPC 2.0
- Auth: NWRA KC JWT in `Authorization: Bearer` header (optional for tools/list, required for tool calls)
- 123+ tools — customer tools require auth, public tools work without

### CT Frontend Bundle Location
Downloaded: `/tmp/claude-0/-home-user-war/.../scratchpad/ct_main.js` (3.8MB)
NOTE: This path is session-specific. If container restarted, re-download:
```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  "https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js" \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -o /tmp/ct_main.js
```

### Key Frontend Findings
- `/mcp-signup` route is in `$routesIgnoringAuth` (no auth required)
- `legal-api.corporatetools.com` base URL from `db` axios instance
- guest endpoints: guest_find, guest_find_many (token param), guest_pay, guest_find_compliance_filings
- ActionCable at `/api/v3/cable`
- `store_session` stores KC JWT in Rails `_interslice_session` cookie (shared between services)
- `client/feedback/sites` → unauthenticated, returns `["formed.com","northwestregisteredagent.com"]`
- `client/feedback` → unauthenticated POST, no rate limit, accepts company_id/account_id/comment/metadata
- stageline bundle at `stageline.corporatetools.com/assets/index-Czklp35x.js` reveals:
  - `stageline-api.corporatetools.com` as backend
  - `notifications.corporatetools.com`, `workflows.corporatetools.com`
  - `two.onlineaccount.net`, `matomo.corporatetools.com` subdomains
- ONA v3 also has: `cancel_services_and_filings_guest` (needs token), `notify_guest_payment` (needs token)

### KC OTP Blocker (PERMANENT)
Mailinator MX servers REFUSE delivery from NWRA's email provider. The KC login screen shows
"We sent a verification code to the email on file" but the inbox is ALWAYS empty. This is NOT a
rate-limit — emails are never delivered. No workaround available. All KC-auth-required endpoints
(stageline-api, industry-insights-api, ActionCable channels, etc.) cannot be tested until resolved.
Workaround options: use a real email, configure a different KC redirect, or get tokens another way.

### IDOR Proof (Report #2)
```bash
# ACCT2 accessing ACCT1's orders → 200 (IDOR)
# ACCT2 accessing ACCT1's services → 403 (correctly blocked)
# ACCT2 accessing ACCT1's registrations → 403 (correctly blocked)
# This proves the authorization check is missing ONLY on /orders
```

### Builder API Auth (Report #4)
```bash
# NWRA KC token from id.northwestregisteredagent.com is accepted by builder-api.corporatetools.com
# Expected: bronkbuilder CT realm token
# Actual: any NWRA customer token works
# IDOR properly blocked (cross-account website → 404)
```

---

## Session Wake-Up Checklist

When a new session fires (from scheduled trigger or manual):
1. Read this BRIEFING.md
2. Check/refresh tokens: `node engagement/scripts/refresh_token.js`
3. Read QUEUE.md — pick the top `[ ]` item
4. Run the test, collect evidence
5. If it's a finding: write report to `engagement/findings/report_N_title.md`
6. Update QUEUE.md (mark done, add notes)
7. Update this BRIEFING.md if new IDs or discoveries
8. Commit everything: `git add engagement/ && git commit -m "engagement: <what was done>"`
9. Push: `git push origin claude/automate-bug-bounty-rTD2Z`
