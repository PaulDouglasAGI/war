# Wolt — Exhaustive Tested Log
**Purpose**: Complete record of everything attempted so far. Never repeat these. Check this before any test.
**Last Updated**: 2026-12-14

---

## AUTHENTICATION ENDPOINTS — authentication.wolt.com

### /v1/captcha/site_key
- `POST {phone_number:"+358501234567", operation:"start_phone_number_authentication"}` → 200 `{operation_token, site_key:"52e8a1e4-..."}` ✅
- `POST {phone_number:"+358501234567", operation:"create_user"}` → 200 `{operation_token, site_key:null}` ✅ **FINDING WLT-002**
- `POST {phone_number:"+358501234567", operation:"phone_email_login"}` → 200 `{operation_token, site_key:"85fed6af-..."}` ✅
- `POST {phone_number:"+358501234567", operation:"guest_user_creation"}` → 200 `{operation_token, site_key:"52e8a1e4-..."}` ✅
- `POST {phone_number:"+358501234567", operation:"invalid_operation"}` → 400 with full valid operation list ✅ **FINDING WLT-003**
- All 10 operations confirmed: consumer_sms, start_phone_number_authentication, consumer_sms_find_my_account, courier_pin, self_service_update_phone_number, create_user, start_phone_number_authentication_consumer, consumer_sms_login_methods, phone_email_login, guest_user_creation

### /v2/wauth2/consumer-sms/start-phone-number-authentication
- `POST {phone_number, operation_token}` with NO h-captcha-response → 200 `{}` ✅ **FINDING WLT-001**
- `POST {phone_number, operation_token}` with FAKE h-captcha-response header → 200 `{}` ✅
- `POST {phone_number, operation_token}` using `create_user` token (wrong operation) → 200 `{}` ✅
- Cannot confirm SMS sent — no phone number to receive it

### /v1/wauth2/consumer-sms/validate-number
- `POST {phone_number, code:"000000"}` → 200 `{"available":true}` (phone number availability check, not OTP validation)
- `POST {phone_number, code:"123456"}` → 200 `{"available":true}`
- `POST {phone_number, code:"999999"}` → 200 `{"available":true}`
- `POST {phone_number, code:""}` → 200 `{"available":true}`
- Result: This is NOT an OTP endpoint — it checks if a phone number is registered

### /v3/users/email_login
- `POST {email:"goodgoodnobad@wearehackerone.com"}` → 200 `{email_hash:"oCnD39ZZ...", includes_code:false}` ✅
- `POST {email:"test@example.com"}` → 200 `{email_hash:"lz3-Rj7I...", includes_code:false}`
- `POST {email:"admin@wolt.com"}` → 200 `{email_hash:"P2SAZ9pO...", includes_code:false}`
- `POST {email:"...", user_flow:"registration"}` → same 200 response (user_flow ignored)
- `POST {email:"...", user_flow:"login"}` → same 200
- `POST {email:"...", user_flow:"magic_link"}` → same 200
- `POST {email:"...", audience:"wolt-com", include_code:true, debug:true}` → same 200 (includes_code always false)
- `POST {email:"...", attribution:"http://169.254.169.254/..."}` → 403 CloudFront block
- `POST {email:"...", attribution:"file:///etc/passwd"}` → 200 (attribution param not fetched server-side)
- Result: Sends magic link to ANY email, no registration check, includes_code ALWAYS false

### /v1/wauth2/consumer-sms-email-verification
- `POST {email_token:""}` → 400 Python error "EmailTokenSmsRequest missing 1 required positional argument: 'email_token'" (endpoint exists)
- `POST {email_token:"fake_token"}` → 400 (endpoint exists, needs valid token)

### /v1/wauth2/consumer-sms/verification-delivery-methods
- `GET` → 200 (public endpoint, delivery methods for SMS/WhatsApp/etc.)

### /v1/wauth2/login_methods/
- `GET` → 404 on authentication.wolt.com
- `GET ?phone_number=+358501234567` → 404
- Not found on this host

### /v2/wauth2/me/request_number_verification
- Not tested (requires auth)

### /v1/wauth2/me/verify_number
- Not tested (requires auth)

### /v1/emag-login
- `GET` → 403 CloudFront block
- `POST {}` → 404

### /v1/migrate
- Not tested

### Magic login paths
- `/v1/wauth2/magic-login` → 404
- `/v1/wauth2/consumer-sms/magic-login` → 404
- `/v1/wauth2/consumer/magic-login` → 404
- `/v1/magic-login` → 404
- `/v2/wauth2/magic-login` → 404

---

## USER CREATION — restaurant-api.wolt.com

### POST /v2/user
- `{phone_number, operation_token}` → 400/108 `{country:["required field"]}` (validation)
- `{client_id:"web", operation_token, country:"FIN", phone_number, consents:[], email}` → 400/108 `{}` (generic validation fail)
- `{client_id:"web", operation_token, country:"FIN", phone_number, consents:[], email, email_token:""}` → 400/109 "Error creating account" ✅ **FINDING WLT-004** — different error code = validation passed but account creation failed
- `{client_id:"web", operation_token, country:"FIN", phone_number, consents:[], email, email_token:"email_hash_value"}` → 400/109 (email_hash ≠ email_token)
- `{..., emag_token:"fake_emag_token_123"}` → 400/109 (emag token validation fails at account creation)
- `{..., h-captcha-response:" "}` → 400/108 (captcha empty = validation fail)
- With `client_id:"com.wolt.woltapp"` but no country → 400/108 `{country:["required field"]}`

---

## VENUE / RESTAURANT API — restaurant-api.wolt.com

### /v1/pages/front
- `GET ?lat=60.169&lon=24.935` → 200, Helsinki venue data (18 sections) ✅ Public

### /v3/venues/{id}
- `GET /v3/venues/670e7897e3c56dcc5b5a0989` → 410 "app needs update" (deprecated)

### /v3/venues/slug/{slug}
- `GET /v3/venues/slug/test-670e7897e3c56dcc5b5a0989-sh0p` → 410

### /v4/venues/{slug}
- `GET /v4/venues/670e7897e3c56dcc5b5a0989` → 404 (HTML)
- `GET /v4/venues/slug/test-670e7897e3c56dcc5b5a0989-sh0p` → 404

### /v1/pages/venue/{slug}
- `GET /v1/pages/venue/test-670e7897e3c56dcc5b5a0989-sh0p` → 404 JSON "Article not found"

### /v2/pages/venue/{slug}
- `GET /v2/pages/venue/test-670e7897e3c56dcc5b5a0989-sh0p` → 404 HTML

### Venue admin paths (all 404 HTML)
- `/v1/venues/670e7897e3c56dcc5b5a0989/admin`
- `/v1/venues/670e7897e3c56dcc5b5a0989/orders`
- `/v1/venues/670e7897e3c56dcc5b5a0989/stats`
- `/v1/venues/670e7897e3c56dcc5b5a0989/financials`
- `/v1/venues/670e7897e3c56dcc5b5a0989/staff`

### Merchant API paths (all 404 on restaurant-api)
- `/merchant/v1/venues`, `/merchant/v2/venues`
- `/v1/merchant/venues`, `/v2/merchant/venues`
- `/partner/v1/venues`
- `/wmt/v1/venues/670e7897e3c56dcc5b5a0989`
- `/merchant/v1/venues/670e7897e3c56dcc5b5a0989/orders` etc.

### Order / Loyalty paths
- `/order-xp/v1/pages/order-tracking/WOLT-FAKE12345` → 404 blank
- `/loyalty-gateway/v1/incentives/test123/claim` → 404 blank (PUT method needed; host unknown)

### Payment / Group Order
- `GET /v3/user/me/payment_methods` → 401 (exists, needs auth)
- `GET /v1/group_order/{id}` → 401
- `GET /v1/group_order/guest/{id}` → 403

### Config
- `GET /v2/config` → 429 rate limited (exists)
- `GET /v2/config/consents` → 200 (public)

---

## CONSUMER API — consumer-api.wolt.com

- `GET /v1/user/me` (with Origin header) → 401 ✅ (exists, needs auth)
- `GET /v1/user/670fa3e9ead6e49d65cc3614` → 404
- `GET /v1/users/670fa3e9ead6e49d65cc3614` → 404
- `GET /v2/user/me` → 404
- `GET /v3/user/me` → 404
- `GET /v1/profile` → 301 redirect to `/v1/profile/`
- `GET /consumer-api/v1/user/me` → 404
- `GET /consumer-api/consumer-assortment/v1/venues/slug/test-.../assortment/items` → 404
- `GET /v1/pages/front?lat=60.169&lon=24.935` → 200 (same as restaurant-api, shared backend?)
- `POST /v2/user` → 404 (not on this host)

---

## UNIFIED GATEWAY — unified-gateway.dashapi.com

- `GET /v1/pages/front?lat=...` → 404 `{code:"resource_not_found",...,"Endpoint descriptor not found"}`
- `GET /consents/v1/configuration/consents?organization=ORGANIZATION_WOLT` → 200 (public, via browser capture)
- `GET /order-xp/v1/pages/order-tracking/WOLT-FAKE12345` → 404 "Endpoint descriptor not found"
- `GET /order-xp/v1/pages/order-tracking/670fa3e9ead6e49d65cc3614` → 404

---

## WOLT.COM (FRONTEND PROXY)

- `GET /v1/country_list` → 200, country list ✅
- `GET /v1/geo_ip` → 200 `{"countryCode2":"US","countryCode3":"USA"}` ✅
- `GET /v1/geo_ip_approximate` → 200 `{"lon":-97.822,"lat":37.751}` ✅
- `GET /v1/version` → 200 `{"version":"1.16.166-PR24853","revision":"f1a384fe..."}` ✅
- All other `/v1/` paths → 301/404
- `/regatta/v1/pages/front` → not tested on this host yet

---

## IMAGEPROXY — imageproxy.wolt.com

- `GET /` → 404
- `GET /{encoded_https_httpbin_org_get}` → 307 (redirect to what? Location header not captured)
- `GET /{encoded_https_evil_example_com}` → 307
- `GET /{encoded_wolt_logo_url}` → 307
- `GET /https://httpbin.org/anything` → 403 CloudFront
- `GET //httpbin.org/get` → 403 CloudFront
- `GET /../etc/passwd` → 403
- `GET http://169.254.169.254/...` path → 403 CloudFront
- Result: Likely CDN-protected, not an open proxy. 307s need further investigation.

---

## SUBDOMAINS DISCOVERED

| Subdomain | Status | Notes |
|-----------|--------|-------|
| `beta.wolt.com` | 401 HTTP Basic Auth | "Missing username and password" / "Invalid username/password combination" — staging env |
| `merchant.wolt.com` | 200 | Merchant portal (Next.js). No API endpoints found yet. |
| `courier.wolt.com` | 307 → `/sq/` | Courier portal |
| `drive.wolt.com` | 307 → `/en` | Wolt Drive B2B delivery (Next.js) |
| `status.wolt.com` | 200 | Status page, mentions `explore.wolt.com` |
| `explore.wolt.com` | 308 → `wolt.com` | Just redirects to main site |
| `staging.wolt.com` | 000 (not found) | — |
| `dev.wolt.com` | 000 | — |
| `sandbox.wolt.com` | 000 | — |
| `test.wolt.com` | 000 | — |
| `api.wolt.com` | 000 | — |
| `qa.wolt.com` | 000 | — |
| `uat.wolt.com` | 000 | — |
| `partners.wolt.com` | 000 | — |
| `admin.wolt.com` | 000 | — |
| `dashboard.wolt.com` | 000 | — |
| `internal.wolt.com` | 000 | — |
| `app.wolt.com` | 000 | — |
| `portal.wolt.com` | 000 | — |
| `support.wolt.com` | 000 | — |
| `corp.wolt.com` | 000 | — |
| `business.wolt.com` | 000 | — |
| `merchant-api.wolt.com` | 404 HTML (domain exists, no API) | — |
| `subscriptions-api.wolt.com` | 000 (DNS fail) | — |
| `pos.wolt.com` | 000 | — |

---

## beta.wolt.com CREDENTIALS TRIED (ALL FAILED)
- admin:admin, wolt:wolt, beta:beta, test:test, staging:staging, admin:password, admin:wolt123, wolt:beta

---

## GRAPHQL / DEBUG ENDPOINTS TESTED (ALL 404/403)
- `/graphql`, `/api/graphql`, `/v1/graphql`, `/gql`, `/query` on all 3 main API hosts
- `/health`, `/healthz`, `/status`, `/debug`, `/metrics`, `/_health`, `/api/health`, `/v1/health` on all 3 main API hosts

---

## JS BUNDLES ANALYZED
- `wolt-com-static-assets.wolt.com/app-77c9c77adea3ea03.js` (891KB) — main app bundle ✅ analyzed
- `wolt-com-static-assets.wolt.com/js-modules-v2-authModal-...js` (217KB) — auth modal ✅ analyzed
- `wolt-com-static-assets.wolt.com/js-modules-v2-frontPage-...js` (69KB) — front page chunk ✅ analyzed
- Key paths extracted from bundles (see master report)

---

## SSRF ATTEMPTS (ALL BLOCKED/NOT APPLICABLE)
- attribution param in `/v3/users/email_login` with `http://169.254.169.254/` → 403 CloudFront
- attribution param with `http://localhost:80/` → 403 CloudFront
- attribution param with `file:///etc/passwd` → 200 (param not fetched, just stored)
- attribution param with `http://[::1]/` → 403 CloudFront
- imageproxy.wolt.com with internal URLs → 403 CloudFront

---

## NEW ENDPOINTS DISCOVERED THIS SESSION (2026-12-14)

### Via woltEnv config from /email-login?universal=x
Full list extracted. All probed at root — most return nginx 404 (internal-only).

| Host | Root Response | Notes |
|------|--------------|-------|
| `consumer-api-experiment.wolt.com` | 404 root, 401 on /v1/user/me | Same auth behavior as consumer-api |
| `plutos.wolt.com/public` | 404 | All paths 404 |
| `payment-service.wolt.com` | 404 | |
| `gatekeeper.wolt.com/v1/consumer` | 405 GET, 401 POST | POST with ApiKey → 401 |
| `gatekeeper.wolt.com/v1/corporate_admin` | 405 GET, 401 POST | POST with ApiKey → 401 |
| `prodinfo.wolt.com` | 404 | |
| `corporate-service.wolt.com` | 404 all paths tried | |
| `gift-card-shop-http-api.wolt.com` | 404 | |
| `topup-service.wolt.com` | 000 (DNS fail) | |
| `corporate.wolt.com` | 200 (React SPA) | All routes return SPA HTML |
| `identity.wolt.com` | 200 (DoorDash identity login) | Serves DoorDash app-identity SPA |
| `ops.wolt.com` | 200 (React SPA titled "OpsTools") | All routes return SPA HTML |

### Via corporate portal window.__env base64 config
| Host | Root Response | Notes |
|------|--------------|-------|
| `wolf.wolt.com` | 404 | |
| `legitimizer.wolt.com` | nginx 404 | |
| `daas-self-service-api.wolt.com` | nginx 404 | |
| `merchant-payout-service.wolt.com` | nginx 404 | |
| `daas-public-api.wolt.com` | nginx 404 all paths | |
| `converse-api.wolt.com` | 404 all paths | Discovered in ops.wolt.com JS bundle |

### beta.wolt.com /.well-known/ bypass
- `/.well-known/security.txt` → 200 (no auth needed)
- `/.well-known/apple-app-site-association` → 200 (no auth needed) ✅ **FINDING WLT-007**
- `/.well-known/assetlinks.json` → 200 (no auth needed)
- `/.well-known/openid-configuration` → 301 → 401 (redirect to Basic Auth page)
- `/.well-known/jwks.json` → 301 → 401
- All other paths: 401

### authentication.wolt.com new endpoint
- `POST /v1/wauth2/consumer-sms/login-methods {phone_number, operation_token, device_token (32-char exact)}` → 200 `{"login_methods":["email"],"phone_login_access_confirmation_required":false}` ✅ **FINDING WLT-008**
  - device_token="" → error "Device token must contain exactly 32 characters"
  - device_token=null → error "Device token must be a string"
  - device_token UUID → error "Device token must contain exactly 32 characters"
  - device_token="a1b2c3d4e5f67890a1b2c3d4e5f67890" (32 hex) → success
  - Tested numbers: +358501234567, +358401234567, +15550000000, +441234567890 — ALL return same response
  - Cannot confirm PII oracle without registered test account

### corporate.wolt.com config extraction
- `GET /` → React SPA with base64 window.__env containing full config ✅ **FINDING WLT-006**
  - SEVEN_ELEVEN_CORPORATE_IDS: e3ebbc005b5b4247a988b0e6f941eeef (7-Eleven corporate ID)
  - GATEKEEPER_API_KEY: Uyf4t2ie9Y1dWJDBjrmwmCdjsz9QFT21jU3WoAg1
  - 7+ new internal service URLs

### woltEnv config extraction
- `GET /email-login?universal=x` → React page with inline woltEnv JSON ✅ **FINDING WLT-005**
  - 25+ configuration values extracted
  - All API endpoint URLs, analytics keys, payment gateway keys

---

## SESSION 2 TESTS (2026-12-14 continued)

### corporate-service.wolt.com — full path probe (all 404 CloudFront)
Tried: /v1/companies, /v2/companies, /v1/corporate, /v1/admin, /v1/invoices, /v1/orders, /v1/employees, /v1/benefits, /v1/subscriptions, /v1/payments, /v1/reports, /v1/accounts, /v1/users, /v1/groups, /v1/wallets, /v2/invoices, /v2/orders, /health, /healthz, /docs, /openapi.json, /openapi, /swagger, /swagger.json, /api/v1/companies
- With ApiKey header: all 404
- With 7-Eleven UUID (/v1/companies/e3ebbc005b5b4247a988b0e6f941eeef): 404
- Conclusion: CloudFront blocks all paths — service is internal-only

### corporate.wolt.com — BFF API route probe
All paths from JS bundle (see WLT-010) tested with Accept: application/json — ALL return React SPA HTML (200).
- /v1/waw-api/corporates, /v1/opstools/users/search, /v1/delivery-orders, /api/v3/kyb/registry-data, /portal-api/v1/invoice-management/active-countries, /v1/admin/seven-eleven/taskboard-zipcodes, /oauth2/autologin, /internal/country-configs, /v1/corporate/drive-pricing-config, /v1/converse-token, /v1/alerts
- Conclusion: Express server serves SPA HTML for all unauthenticated requests regardless of path

### consumer-events.wolt.com WebSocket — full probe
- `wss://consumer-events.wolt.com/ws` → HTTP 101 (no auth at transport level) ✅ **FINDING WLT-009**
- Root path `/` → HTTP 404
- After connect, listened 10 seconds: no frames received without sending messages
- Messages tried: {"type":"subscribe","channel":"user"}, {"type":"auth","token":"FAKE"}, {"action":"subscribe","channel":"orders"}, {"event":"subscribe","data":{}}, {"type":"ping"}, {"type":"subscribe","user_id":"670fa3e9ead6e49d65cc3614"}, {"subscribe":"user","id":"670fa3e9ead6e49d65cc3614"} — all timeout
- `{"cmd":"subscribe"}` → server PING response (opcode 9) — confirmed server processes this command pattern
- Rate limit: 120 connections / 60 seconds
- Conclusion: application-layer auth required; server pushes no events without valid JWT

### gift-card-shop-http-api.wolt.com — path probe (all nginx 404)
Tried: /v1/cards, /v1/gift-cards, /v1/balance, /v1/redeem, /v2/cards, /health, /docs, /v1/products, /v1/catalog
- Conclusion: nginx 404 — internal-only service

### corporate.wolt.com JS bundle analysis — path extraction ✅ **FINDING WLT-010**
Extracted from: https://corporate.wolt.com/main.3bc93bae9e64f0f9dfc1.js
See WLT-010 for full path list.

---

## WHAT HAS NOT BEEN TESTED (requires auth OR needs investigation)
- Any endpoint requiring a valid JWT/session token
- IDOR on order tracking (needs real purchaseId)
- IDOR on user profile by ID
- IDOR on group orders
- Loyalty incentive claim (correct host unknown)
- Account linking flow (linking Google/Apple without SMS)
- `/v2/wauth2/me/request_number_verification` (requires auth)
- `/v1/wauth2/me/verify_number` (requires auth)
- Merchant portal API (need merchant credentials)
- Courier portal API
- Drive portal API
- beta.wolt.com (need HTTP Basic Auth credentials)
- regatta API (`/regatta/v1/`) paths on wolt.com
- Mobile API variants (iOS/Android client_id)
- WhatsApp delivery method for OTP
- Password reset flow (find my account)
- consumer_sms_find_my_account operation flow
- Phone number change flow (self_service_update_phone_number)
- Coupon/referral code abuse
- Subscription management endpoints
