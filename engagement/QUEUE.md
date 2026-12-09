# Engagement Work Queue
**Program:** Corporate Tools Bug Bounty  
**Last updated:** 2026-12-09

Pick the top unchecked `[ ]` item. Mark `[x]` when done. Add `[!]` if finding confirmed.

---

## PRIORITY 1 — Impact Strengtheners (Upgrade Existing Reports)

- [ ] **Get a real invoice UUID** to prove report_2_guest_find actual PII exposure
  - Try the mcp-signup flow with ACCT1: complete a purchase to get an invoice
  - Look at MCP tool `v2_client__get_invoices_tool` responses after any order
  - Check if NWRA MCP `v2_client__checkout_cart_tool` can complete with test card
  - Target: demonstrate `guest_find?id=REAL_UUID` returns actual PII

- [ ] **Orders IDOR with real order data** (report_2 upgrade)
  - Find or create an account with real orders, then test IDOR
  - Try ACCT1's MCP `v2_client__get_order_items_requiring_attention_tool` — do any orders exist?
  - Alternative: search for other company IDs (UUID enumeration via IDOR itself)

---

## PRIORITY 2 — New Attack Surface

- [ ] **ActionCable WebSocket** `wss://onlineaccount.net/api/v3/cable`
  - Use wscat or curl for WebSocket handshake
  - Try subscribing to CompanyChannel, AccountChannel, NotificationChannel
  - **IDOR test:** subscribe with ACCT2 token to ACCT1's company_id channel
  - Evidence of: unauthorized cross-account notifications

- [ ] **legal-api.corporatetools.com** auth mechanism
  - The `_interslice_session` cookie is scoped to onlineaccount.net
  - Try sending it to legal-api.corporatetools.com in Cookie header
  - Find the Rails session secret sharing mechanism
  - Look in CT bundle for how `db` (legal-api axios instance) sends auth
  - Look for `store_session` response — does it return a token for legal-api?

- [ ] **CT LazyLoaded chunk analysis** — download and analyze:
  - `McpSignupDone-tICU1uHb.js` — what happens after MCP signup
  - `GuestPay-BYQ33I6M.js` — guest payment flow, how tokens are generated
  - `FreeAccountSignup-BwdFtzds.js` — free account signup flow
  - Look for: invoice UUID exposure, hidden parameters, auth bypass paths

- [ ] **Builder API endpoint enumeration**
  - Currently known: /websites, /health, /domains (403), /admin/users (403), /support/sessions (403)
  - Fuzz with wordlist: /templates, /themes, /pages, /settings, /users, /content, /blocks, /sections
  - Look for endpoints accepting NWRA customer token that shouldn't
  - Method: iterate plausible paths with NWRA JWT, record non-404 responses

---

## PRIORITY 3 — Untested In-Scope Domains

- [ ] **Epik.com** — completely untested domain
  - Subdomain enumeration
  - OIDC discovery: `/.well-known/openid-configuration`
  - Feature flags: `/api/v1/features`
  - Check if NWRA JWT accepted (same auth pattern as builder-api?)
  - API version discovery: /api/v1/, /api/v2/, /api/v3/
  - Any MCP endpoints?

- [ ] **northwestregisteredagent.com** vs onlineaccount.net
  - Are there endpoints at northwestregisteredagent.com not at onlineaccount.net?
  - OIDC scope disclosure: `id.northwestregisteredagent.com/auth/realms/northwestregisteredagent.com/.well-known/openid-configuration`
  - API differences: test same IDOR on northwestregisteredagent.com API if it exists
  - `claudeai` scope in NWRA realm — what service does this correspond to?

---

## PRIORITY 4 — Deeper Exploitation

- [ ] **NWRA MCP admin tool probing**
  - Feature flags show: `mcp_admin_company_tools: true`, `mcp_admin_phone_tools: true`, `mcp_admin_pod_tools: true`
  - Are these admin tools in the MCP server? Try calling them with customer JWT
  - Look for admin tool names in the 123-tool list from `tools/list`
  - Any tools return more data for one account vs. another?

- [ ] **guest_find_many token format**
  - Download GuestPay-BYQ33I6M.js chunk and analyze
  - Look at the guest-pay/link/:token URL — what format is the token?
  - Is it a JWT? A UUID? An HMAC signature?
  - If JWT: check if it's HS256 (forgeable with shared secret knowledge)

- [ ] **MCP-signup flow full analysis**
  - Route: `/mcp-signup` is in auth-bypass routes
  - What does POST to `/mcp-signup` do server-side?
  - Is there an API endpoint at onlineaccount.net/api/ for mcp-signup?
  - Look for any POST body parameters

- [ ] **Compliance Events / Filings IDOR deeper**
  - Confirmed: ACCT2 can GET `/api/v3/client/compliance_events?company_id=ACCT1_COMPANY` → 200 (but empty)
  - Try with real company from a paying customer — does it leak data?
  - Try direct compliance_event access: `/api/v3/client/compliance_events/455b6a1a-0c34-417d-ba73-7035d8ca3950` with ACCT2

---

## PRIORITY 5 — Speculative / Lower Value

- [ ] **Account sharing endpoints**
  - Frontend has `shared_companies_by_others_count` state
  - Look for company sharing/delegation endpoints that might have auth issues

- [ ] **Shopping basket IDOR**
  - Endpoint: `/api/v3/client/shopping_baskets/:shoppingBasketId/shopping_basket_items`
  - With shoppingBasketId — try ACCT2 accessing ACCT1's basket

- [ ] **Account access key generation** (requires different auth tier)
  - Endpoint: `/api/v3/client/account_access_keys` — returns "not authorized" for test accounts
  - Are these customer API keys? What scope do they provide?

- [ ] **person_emails, person_phones, person_addresses** IDOR
  - `/api/v3/client/person_emails`, `/api/v3/client/person_phones`, `/api/v3/client/person_addresses`
  - Try ACCT2 accessing these with ACCT1's person ID

---

## SKIP (DO NOT DO UNSUPERVISED)

- [ ] **Stored XSS on acoparte.com** — REQUIRES USER PRESENT, do not run autonomously

---

## Completed

- [x] Report #1: Customer JWTs on builder-api (CVSS 6.3)
- [x] Report #2: Unauthenticated invoice retrieval via guest_find (CVSS 7.5)
- [x] Report #3: 200+ feature flags unauthenticated (CVSS 5.3)
- [x] Report #4: MCP unauthenticated account creation + setup token leak (CVSS 6.4)
- [x] Report #5: HS256 JWT account_id in header (CVSS 4.9)
- [x] Report #6: Unauthenticated MCP tool enumeration (CVSS 5.3)
- [x] Report #7: OIDC scopes leak internal infra stack (CVSS 5.3)
- [x] Report #8: IDOR on /companies/{id}/orders (CVSS 6.5)
- [x] CT frontend bundle downloaded and analyzed
- [x] NWRA MCP server confirmed: 123+ tools, auth optional
- [x] legal-api.corporatetools.com base URL confirmed
- [x] compliance_events with cross-account company_id: 200 but data scoped correctly
- [x] NWRA MCP cross-account company access: properly blocked (404)
- [x] Services/guest_find: properly blocked without valid service_id
