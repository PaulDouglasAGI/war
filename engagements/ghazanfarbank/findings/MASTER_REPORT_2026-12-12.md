# Ghazanfar Bank — Penetration Test Report
**Target:** ebanking.ghazanfarbank.com / *.ghazanfarbank.com  
**Platform:** HackerOne (handle: goodgoodnobad)  
**Engagement Date:** 2026-12-12  
**Status:** ACTIVE — ongoing  
**Classification:** CONFIDENTIAL — HackerOne only

---

## Executive Summary

Ghazanfar Bank runs Oracle FLEXCUBE Digital Experience (DIGX / OBP) for its internet banking portal at `ebanking.ghazanfarbank.com`. The backend is built on Oracle WebLogic (JVM cluster: `1494713127` / `-61953829`), fronted by Oracle HTTP Server 11g. The React/Vite SPA was fully analysed via the 1.4 MB JS bundle.

**Findings: 11 (1 MEDIUM, 2 LOW, 4 INFO, 4 INTEL)**

The main authentication endpoint (`/digx/j_security_check`) is blocked at the OHS WAF layer on POST, preventing authentication testing. Backend availability was intermittent — DIGX_CO_0003 returned on many endpoints — but the DIGX framework layer was consistently accessible.

Extensive unauthenticated data exfiltration completed: 47 branch/ATM locations with GPS coordinates, full enumeration data, complete leadership profiles for all C-suite and board members, 34 annual/quarterly financial report PDFs (2009–2026), and full app feature mapping via service worker analysis.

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

### F008 — INFO: Branch/ATM Locations with GPS Coordinates Exposed
**URL:** `GET https://ebanking.ghazanfarbank.com/digx/v1/locations`  
**Auth required:** None  
**Response size:** 29,551 bytes  
**Status:** Confirmed

47 entries (20 branches + 27 ATMs) returned unauthenticated. Each entry includes:
- Branch name, branch code, bank code (`08`)
- Full street address (line1/line2/city/country)
- Exact GPS coordinates (latitude/longitude)
- Locality and landmark names
- Operating radius in meters

**Sample:**
```json
{"id":"A01","name":"Head Office 1st ATM","type":"ATM","bankCode":"08","branchCode":"A01",
 "locality":"Wazir Akbar Khan","landMark":"Sher Pur Square","radius":160.0,
 "geoCoordinate":{"latitude":34.5339789,"longitude":69.1779056},
 "postalAddress":{"line1":"866 Sher Pur Square","line2":"Wazir Akbar Khan..."}}
```

**Impact:** Full physical infrastructure map of the bank's Afghanistan network, precise to GPS coordinates. Enables physical reconnaissance and social engineering (branch impersonation).

**Data saved:** `/gb_exfil/data_locations.json` (29,551 bytes)

---

### F009 — INFO: Additional Enumeration Data Exposed Unauthenticated
**URLs:**  
- `GET /digx/v1/enumerations/locale?locale=en` → `["en"]`
- `GET /digx/v1/enumerations/gender?locale=en` → `["M","F"]`
- `GET /digx/v1/enumerations/maritalStatus?locale=en` → `["MRRD","SNGL","WDWD","DVRCD","RMRD","SPTD"]`

Marital status codes: Married, Single, Widowed, Divorced, Remarried, Separated — confirms KYC data schema used for customer registration. Combined with other disclosed fields (NID, DOB, photo, signature from JS bundle analysis), reveals complete personal data model.

---

### F010 — INTEL: Complete Leadership & Org Structure Extracted
**Source:** `https://www.ghazanfarbank.com/leadership/` (unauthenticated)

**Board of Management (Executive Team):**
| Role | Name | Notes |
|------|------|-------|
| CEO | Khisrow Fazli | In role since 2020; prev COO, CCO, Dep CEO; BBA Dunya Uni, MBA Kabul Uni; AACC banking group co-chair |
| Deputy CEO | Matiullah Obaidi | Prev Chief Compliance Officer; CAMS (ACAMS-USA), CFCS (ACFCS-USA); Bangor University UK MBA (in progress) |
| Chief Credit Officer | Hakimullah Hafiz Kofi | Since 2021; joined 2011; CISTF (CIBAFI); WORLDCOB BIZZ Award 2026 |
| CFO | Ghulam Haidar Rasooli | ACCA, MSc London, BBA, DBA; prev UNICEF HACT Consultant, DAB Senior FCM |
| COO | Abdul Waris Latifi | 11 yrs banking; CAMS (ACAMS-US); AML/KYC; Toronto Compliance & AML Enterprise |
| Chief Shariah Officer | Sarferaz Miakhil | IIUM Malaysia (MA Fiqh al-Muamalat); CSAA (AAOIFI); CISPD (CIBAFI) |

**Audit, Risk & Compliance:**
| Role | Name |
|------|------|
| Chief Internal Auditor | Abdul Wahed Zwak (12 yrs banking; ACCA affiliate; MA Finance & Banking Kabul Uni) |
| Chief Compliance Officer | Ahmad Ehsan Fahim (CAMS + CAMS-Advanced Audit; CGSS; CFCS) |

**Supervisory Board:**
| Role | Name | Background |
|------|------|------------|
| Chairman | Kailash Giri | Indian banking executive |
| Member | Sunil Pant | — |
| Member | Sreenivasan Iyer | IMF/ADB background |

**Ownership:**
| Shareholder | Stake |
|-------------|-------|
| Mohammad Ibrahim Ghazanfar | 36.16% |
| Mohammad Ismail Ghazanfar | 36.15% |
| Shukria Amin | 27.69% |

**Data saved:** `/gb_exfil/www_leadership.html` (117,384 bytes)

---

### F011 — INTEL: Financial Reports Publicly Accessible (34 PDFs, 2009–2026)
**URL:** `https://ghazanfarbank.com/admin/media/pdf/report/`  
**Auth required:** None  
**Status:** Confirmed

34 annual/quarterly financial statements accessible with direct URL enumeration. Files include:
- Full audited financial statements (Balance Sheet, P&L, Cash Flow, Capital Adequacy)
- Quarterly reports (2009–2026)

**Most recent downloaded:**
- Sep 2026 financial statement — 7,558,494 bytes
- Latest annual report — 12,778,732 bytes

**Impact:** Complete financial history of the bank available unauthenticated. Useful for OSINT / understanding capital structure, liquidity, and large account holders.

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

### Full DIGX API Namespace (from JS bundle analysis + live probing)
```
/digx/v1/session/nonce             — CSRF nonce generation (backend-dependent)
/digx/j_security_check             — Auth endpoint (OHS WAF blocks POST — BLOCKER)
/digx/v1/me                        — Current user info (requires auth)
/digx/v1/users/*                   — User management (all require auth)
/digx/v1/accounts                  — ⚠️ Backend live, auth required (403)
/digx/v1/accounts/demandDeposit    — ⚠️ Backend live, auth required (403)
/digx/v1/payments/*                — Backend down (500/DIGX_CO_0003)
/digx/v1/fileUploads               — Backend down (500/DIGX_CO_0003)
/digx/v1/passwordPolicy            — ⚡ UNAUTHENTICATED (F001)
/digx/v1/enumerations/currencies   — ⚡ UNAUTHENTICATED (F002)
/digx/v1/enumerations/accountTypes — ⚡ UNAUTHENTICATED (F003)
/digx/v1/enumerations/locale       — ⚡ UNAUTHENTICATED (F009)
/digx/v1/enumerations/gender       — ⚡ UNAUTHENTICATED (F009)
/digx/v1/enumerations/maritalStatus— ⚡ UNAUTHENTICATED (F009)
/digx/v1/locations                 — ⚡ UNAUTHENTICATED (F008) — 47 branches/ATMs with GPS
/digx/v1/wallets                   — Error disclosure (F005)
/digx/v1/billers                   — Backend down (500)
/digx/v1/forex                     — Backend down (500)
/digx/v1/remittance                — Backend down (500)
/digx/v1/bulkPayments              — Backend down (500)
/digx/v1/approval/workitems        — Backend down (500)
/digx/cz/v1/cashWithdrawal         — ⚠️ Backend live, auth required (403)
/digx/cz/v1/cashWithdrawal/configurations — ⚠️ Backend live, auth required (403)
```

**Backend Status:** Accounts and cash withdrawal APIs have live backends returning auth-required (DIGX_PROD_ACCESS_DENIED_0000 / FC_SM_025). Payment/remittance/bulk endpoints have downed backends (DIGX_CO_0003). The auth wall at j_security_check is the sole blocker for full access.

### App Features (from service worker + JS bundle — 136 cached URLs mapped)
- Accounts & transactions (demand deposit, term deposit, credit card, loan)
- Transfers: domestic, international SWIFT, wallet, electricity (DABS), mobile top-up, remittance
- Cheque services (book request, stop-cheque, cheque status)
- Standing instructions / recurring payments
- Bulk payment file upload with record status tracking
- Approval / workflow management
- KYC module (schema: customerName, mobileMaskHint, NID, DOB, photoDataUri, signatureDataUri)
- Cash withdrawal via agent (`/digx/cz/v1/cashWithdrawal`) — custom endpoint
- Loyalty programme
- Wealth management / investment (portfolios)
- **Ghazanfar Invest** — separate trading app (equities + sukuk, Shariah-compliant; Google Play)
- Card management (block/replace)
- In-app mailbox (MailboxView)
- E-statements
- Exchange rates display
- Branches/ATMs map (unauthenticated — F008)
- Wallet module (misconfigured — WALLET_BU error — F005)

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

## Exfiltrated Data Summary

| Data Type | Location | Size | Auth Needed |
|-----------|----------|------|-------------|
| Password policy | API response | — | None |
| Currency list (100+ currencies) | `/gb_exfil/enum_currencies.json` | 5,788 B | None |
| Account types (CSA/LON/TRD/CCA) | `/gb_exfil/enum_accountTypes.json` | — | None |
| Locale, gender, marital status | scratchpad | — | None |
| 47 branches/ATMs with GPS | `/gb_exfil/data_locations.json` | 29,551 B | None |
| Full leadership structure (HTML) | `/gb_exfil/www_leadership.html` | 117,384 B | None |
| Financial reports page | `/gb_exfil/www_financial.html` | 120,409 B | None |
| Documentary reports page | `/gb_exfil/www_docs.html` | 75,730 B | None |
| Sep 2026 financial statement (PDF) | `/gb_exfil/gb_financial_sept2026.pdf` | 7,558,494 B | None |
| Latest annual report (PDF) | `/gb_exfil/gb_latest_report.pdf` | 12,778,732 B | None |
| App service worker (JS) | `/scratchpad/gb_sw.js` | 9,546 B | None |
| App JS bundle | `/scratchpad/gb_app.js` | ~1.4 MB | None |

**All 34 financial PDFs (2009–2026) have confirmed accessible URLs via directory enumeration.**

---

## Next Steps / Blockers

1. **Unblock j_security_check POST** — sole authentication blocker. OHS WAF rule blocks POST to this URL path regardless of method/headers/encoding. Cannot authenticate without resolving.
2. **Accounts + cash withdrawal backends are live** — once auth obtained, /digx/v1/accounts and /digx/cz/v1/cashWithdrawal are confirmed ready for testing.
3. **Re-test payment/remittance/bulk endpoints** — currently DIGX_CO_0003 (Oracle backend down for these modules specifically).
4. **Priority authenticated tests:**
   - IDOR: `/digx/v1/accounts/demandDeposit/{accountId}` — iterate account IDs
   - IDOR: `/digx/v1/accounts/demandDeposit/{accountId}/transactions` — transaction history
   - Cash withdrawal agent flow: `/digx/cz/v1/cashWithdrawal/accountInquiry` with arbitrary account
   - KYC endpoint with other users' NID/DOB
   - Bulk file upload — business logic (mass payment injection)
   - Approval workflow bypass
5. **Ghazanfar Invest app** — separate surface; trading app on Google Play with its own API (not yet mapped).
