# Ghazanfar Bank — Penetration Test Report
**Target:** ebanking.ghazanfarbank.com / *.ghazanfarbank.com  
**Platform:** HackerOne (handle: goodgoodnobad)  
**Engagement Date:** 2026-12-12  
**Status:** ACTIVE — ongoing  
**Classification:** CONFIDENTIAL — HackerOne only

---

## Executive Summary

Ghazanfar Bank runs Oracle FLEXCUBE Digital Experience (DIGX / OBP) for its internet banking portal at `ebanking.ghazanfarbank.com`. The backend is built on Oracle WebLogic (JVM cluster: `1494713127` / `-61953829`), fronted by Oracle HTTP Server 11g. The React/Vite SPA was fully analysed via the 1.4 MB JS bundle.

**Findings: 7 (1 MEDIUM, 2 LOW, 4 INFO)**

The main authentication endpoint (`/digx/j_security_check`) is blocked at the OHS WAF layer on POST, preventing authentication testing. Backend availability was intermittent — DIGX_CO_0003 returned on many endpoints — but the DIGX framework layer was consistently accessible.

---

## Infrastructure

| Component | Detail |
|-----------|--------|
| Web server | Oracle-HTTP-Server-11g |
| App server | Oracle WebLogic cluster |
| JVM IDs | 1494713127, -61953829 |
| Framework | Oracle FLEXCUBE DIGX / OBP |
| Frontend | React + Vite (PWA, service worker) |
| Auth | Java EE form auth at `/digx/j_security_check` |
| API base | `/digx/v1/` (REST) |
| Custom namespace | `/digx/cz/v1/` (bank customisations) |
| Mail | Zoho Mail (imappro.zoho.com) |
| Main website | `www.ghazanfarbank.com` — Next.js |
| Card BINs | 529612 (Mastercard), 900403 |

---

## Scope Confirmed

- `ebanking.ghazanfarbank.com` — DIGX banking SPA ✅
- `www.ghazanfarbank.com` — marketing site (Next.js) ✅
- `mail.ghazanfarbank.com` — Zoho mail portal ✅

---

## Findings

### F001 — MEDIUM: Password Policy Exposed Unauthenticated
**URL:** `GET https://ebanking.ghazanfarbank.com/digx/v1/passwordPolicy?locale=en`  
**Auth required:** None  
**Status:** Confirmed

**Evidence:**
```json
{
  "pwdMinLength": 6,
  "pwdMaxLength": 15,
  "pwdExpiry": true,
  "pwdMaxExpiryDays": 5,
  "pwdFailureCountInterval": 5,
  "pwdUpperCase": 1,
  "pwdLowerCase": 1,
  "pwdDigit": 1,
  "pwdSpecialChar": 1,
  "allowedSpecialCharacters": "@#$"
}
```

**Impact:**  
An unauthenticated attacker can retrieve the complete password policy before mounting any brute-force attack. Combined with the lockout interval of **5 attempts** and the restricted special-character set (**only @, #, $**), this enables highly optimised password-spray campaigns while staying under the lockout threshold. Max password length of 15 and minimum of 6 further constrains the keyspace.

**Recommendation:** Restrict `/digx/v1/passwordPolicy` to authenticated sessions.

---

### F002 — LOW: Currency List Exposed Unauthenticated
**URL:** `GET https://ebanking.ghazanfarbank.com/digx/v1/enumerations/currencies?locale=en`  
**Auth required:** None  
**Response size:** 5788 bytes  
**Status:** Confirmed

**Impact:** Full currency code list exposed prior to login. Minor information disclosure; confirms supported currencies.

---

### F003 — LOW: Account Type Enumeration Unauthenticated
**URL:** `GET https://ebanking.ghazanfarbank.com/digx/v1/enumerations/accountTypes?locale=en`  
**Auth required:** None  
**Status:** Confirmed

**Evidence:**
```json
["CSA","LON","TRD","CCA"]
```
CSA = Demand Deposit, LON = Loan, TRD = Term Deposit, CCA = Credit Card.

---

### F004 — INFO: CORS Wildcard on DIGX API
**Affected:** All `/digx/v1/*` endpoints  
**Status:** Confirmed

All DIGX API responses include `Access-Control-Allow-Origin: *`. While this alone does not allow authenticated cookie-bearing cross-origin requests (browsers restrict cookies with CORS wildcard), combined with any future stored XSS or authentication bypass it would expand the blast radius. Additionally, all unauthenticated endpoints (F001–F003) are readable from any third-party origin.

**Recommendation:** Restrict CORS to `https://ebanking.ghazanfarbank.com`.

---

### F005 — INFO: Internal Oracle BU Name Disclosed via Wallet Error
**URL:** `GET https://ebanking.ghazanfarbank.com/digx/v1/wallets?locale=en`  
**Status:** Confirmed

**Evidence:**
```json
{
  "code": "DIGX_PROD_DEF_0000",
  "relatedMessage": [{
    "detail": "Could not load Market entity for a given Business unit:  WALLET_BU ",
    "code": "1001"
  }]
}
```

Reveals internal Oracle business unit name `WALLET_BU` and indicates a misconfigured wallet module. DIGX_PROD_DEF_0000 is a framework exception leaking configuration state.

---

### F006 — INFO: Card BINs Publicly Accessible
**URLs:**  
- `GET https://ebanking.ghazanfarbank.com/cards/529612.png` (1,007,378 bytes — card art)  
- `GET https://ebanking.ghazanfarbank.com/cards/900403.png` (259,365 bytes — card art)

Confirms the bank issues cards under BINs **529612** (Mastercard) and **900403**. Card art images are unauthenticated. BINs are not strictly secret but exposure confirms card product portfolio for social engineering / phishing kit construction.

---

### F007 — INFO: Mail Provider Disclosed via Autodiscover
**URL:** `GET https://mail.ghazanfarbank.com/autodiscover/autodiscover.xml`  
**Status:** Confirmed

**Evidence:**
```xml
<Protocol><Type>IMAP</Type><Server>imappro.zoho.com</Server><Port>993</Port>
<LoginName>admin@ghazanfarbank.com</LoginName></Protocol>
<Protocol><Type>SMTP</Type><Server>smtppro.zoho.com</Server><Port>465</Port>
```

Reveals Ghazanfar Bank uses Zoho Mail, with the login name format `{user}@ghazanfarbank.com`. This confirms the email addressing scheme, useful for social engineering / spear-phishing.

---

## Attack Surface Mapped

### Full DIGX API Namespace (from JS bundle analysis)
```
/digx/v1/session/nonce          — CSRF nonce generation (backend-dependent)
/digx/j_security_check          — Auth endpoint (OHS WAF blocks POST)
/digx/v1/me                     — Current user info (requires auth)
/digx/v1/users/*                — User management (all require auth)
/digx/v1/accounts               — Accounts (requires auth)
/digx/v1/payments/*             — Payments (requires auth)
/digx/v1/fileUploads            — Bulk upload (requires auth)
/digx/v1/passwordPolicy         — ⚡ UNAUTHENTICATED (F001)
/digx/v1/enumerations/currencies — ⚡ UNAUTHENTICATED (F002)
/digx/v1/enumerations/accountTypes — ⚡ UNAUTHENTICATED (F003)
/digx/v1/wallets                — Error disclosure (F005)
/digx/v1/billers                — Requires auth (403)
/digx/v1/forex                  — Backend down
/digx/cz/v1/cashWithdrawal      — Custom endpoint, requires auth
```

### App Features (from service worker)
- Accounts & transactions
- Transfers (domestic/international)
- Electricity bill payment (DABS)
- Cheque status inquiry
- Forex converter
- Mobile top-up
- Wallet module (misconfigured — WALLET_BU error)
- KYC module
- Loyalty programme
- Wealth management
- Bulk payments / file upload
- Service requests
- Approval workflows
- In-app mailbox

---

## Authentication Wall

`POST /digx/j_security_check` returns `403:75` (OHS WAF/mod_access deny rule, **not** Oracle Access Manager). The block fires on HTTP method POST to that URL path regardless of:
- Content-Type
- Headers (X-Target-Unit, X-Requested-With, Origin, Referer)
- HTTP version (1.1, 2.0)
- URL encoding variations

GET to the same URL returns 405 (Method Not Allowed from OHS itself, with `Allow: POST`), confirming the endpoint exists but POST is WAF-blocked.

The REST session endpoint `POST /digx/v1/session` returns 201 Created for any body — but validation requires the backend, which is intermittently unavailable (DIGX_CO_0003). Sessions created this way are anonymous (all protected endpoints return DIGX_FW_NON_002 or DIGX_PROD_ACCESS_DENIED_0000).

---

## Credentials & Secrets

None found for DIGX banking system. No `.env`, no config files, no source maps, no credentials in JS bundle.

---

## Next Steps / Blockers

1. **Unblock j_security_check POST** — requires either WAF rule removal or alternate network path; likely an IP allowlist or OHS access directive. Cannot authenticate without resolving this.
2. **Re-test when backend fully online** — many endpoints currently returning DIGX_CO_0003 (Oracle backend unavailable).
3. **Test authenticated endpoints** — accounts, transactions, payments, transfers, KYC, bulk upload once auth is obtained.
4. **Potential IDOR in accounts/_id** — account IDs in URL (`/accounts/{id}`) common IDOR surface in DIGX.
5. **Business logic in cash-withdrawal cz endpoint** — custom endpoint `/digx/cz/v1/cashWithdrawal` worth testing post-auth.
