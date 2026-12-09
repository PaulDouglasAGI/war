# Finding Report 58: Stageline Deployment Pipeline Dashboard Publicly Accessible

**Date:** 2024-12-09  
**Target:** stageline.corporatetools.com, stageline-api.corporatetools.com  
**Severity:** Medium  
**CVSS v3.1:** 5.3 (AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**CWE:** CWE-200: Exposure of Sensitive Information to an Unauthorized Actor  

---

## Summary

`stageline.corporatetools.com` is an internal deployment pipeline and onboarding workflow management tool that is publicly accessible from the internet without authentication. The application front-end loads fully and discloses the structure of CT's deployment pipeline system, including stage names, workflow categories, trigger types, and the full API schema. The backend API at `stageline-api.corporatetools.com` requires authentication, but the frontend JS bundle reveals the complete API structure including all endpoint paths and query parameters.

---

## Discovery

The subdomain was discovered by analyzing the CT main application JS bundle (`ct_main_app.js`, 3.9MB, served via `ct-frontend.corporatetools.com`) which hardcodes all internal service URLs. The bundle was downloaded from the publicly accessible CDN path.

Additionally, `stageline.corporatetools.com` redirects to itself via the `/api/v2/` endpoint on the ONA API (`accounts.northwestregisteredagent.com/api/v2/` → 302 → `ct-frontend.corporatetools.com/builds/2.56.106/5e108a7f890ece45ff24ed307473b811702e3369/api/v2/`), inadvertently confirming both the CDN path and the current build version **2.56.106** with commit hash `5e108a7f890ece45ff24ed307473b811702e3369`.

---

## Vulnerability Details

### Accessible Endpoint

```
GET https://stageline.corporatetools.com/
```

Returns HTTP 200 and loads the full Stageline Vue.js SPA with JS bundles including:
- `index-Czklp35x.js` (2.5MB main bundle)
- `stageService-Cgr3ZxMc.js` (stage API client)
- `stage.store-D2Q3dttx.js` (state management)
- `stages.store-DE7jEJC8.js`
- `substagePlanner.store-bq0HOjzv.js`
- `stageCategories.store-CFS0rKqm.js`

### API Schema Disclosed (from JS Bundle)

The `stageService-Cgr3ZxMc.js` bundle reveals the complete API specification for `stageline-api.corporatetools.com`:

**Base path:** `/api/v1/stage_manager`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/stages` | GET | List all onboarding/deployment stages |
| `/stages/{id}` | GET | Get specific stage with full include tree |
| `/stages/{id}/stats` | GET | Stage statistics (with reseller_id, date filters) |
| `/stages/{id}/onboarding_ranking` | GET | Onboarding ranking data |
| `/stages/{id}/versions` | GET | Stage version history |
| `/stages/onboarding_preview` | GET | Preview onboarding for a reseller |
| `/stages/signup_skips` | GET | Signup skip configuration (`account_id` param) |
| `/accounts_stages/{id}/events` | GET | Events for account stage |

The `signup_skips` endpoint accepts an `account_id` parameter — suggesting that knowing a customer's account UUID may expose their configured onboarding skip conditions.

**Authenticated API Response Example:**
```json
{"response":"authentication required","status":401,"success":false,"timestamp":"2026-12-09T14:28:58.195-08:00"}
```

### Unauthenticated Health Endpoints

| Endpoint | Response |
|----------|----------|
| `https://stageline-api.corporatetools.com/health` | `All gud in stage manager land!` |

---

## Additional New Subdomains Discovered in This Session

The following subdomains were newly discovered via bundle analysis (not in prior reports):

| Subdomain | HTTP Status | Notes |
|-----------|-------------|-------|
| `stageline.corporatetools.com` | **200** | Deployment pipeline SPA — this report |
| `stageline-api.corporatetools.com` | 401 (API exists) | Pipeline API backend |
| `stageline-staging.corporatetools.com` | (not tested) | Staging version |
| `two.onlineaccount.net` | **200** | ONA v2 instance — same `guest_find_compliance_filings` auth bypass as main (see report_53) |
| `iam.corporatetools.com` | 404 root, 401 `/api/v1/users` | IAM service, `/health` → `All gud` |
| `matomo.corporatetools.com` | 404 root, 200 `/matomo.php` | Live Matomo analytics instance |
| `testlab.corporatetools.com` | 403 | Test/lab environment |
| `spectra.corporatetools.com` | 403 | Internal tool (found in CSP header) |
| `v2-chat.corporatetools.com` | 404 root, 401 `/api/v1/public/*` | Live chat bot (see report_57) |
| `comms-livechat.corporatetools.com` | 400 `/cable` | Live chat comms (ActionCable) |

**Notable IAM findings:**
- `iam.corporatetools.com/api/v1/users` → HTTP 401 (endpoint exists, requires auth)
- `iam.corporatetools.com/api/v1/roles` → HTTP 401 (endpoint exists, requires auth)
- `iam.corporatetools.com/health` → `All gud` (unauthenticated)

**Notable Matomo finding:**
- `matomo.corporatetools.com/matomo.php` → HTTP 200 (live Matomo tracking endpoint)
- Matomo is used to track NWRA/CT website visitors; admin interface blocked by IP restriction

**`two.onlineaccount.net` auth bypass:**
```bash
curl https://two.onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings
# → HTTP 200 {"success":true,"result":[]}  (same as accounts.northwestregisteredagent.com)
```

---

## Impact

1. **Pipeline structure disclosure**: Any external attacker can enumerate CT's entire deployment/onboarding pipeline structure by analyzing the publicly accessible Stageline JS bundles.

2. **Service discovery**: Stageline references all internal service URLs including `stageline-api.corporatetools.com`, `iam.corporatetools.com`, `ct-reports.corporatetools.com`, and others in its configuration, extending the attack surface map.

3. **Build version disclosure**: The `/api/v2/` redirect reveals the exact CT frontend build version (`2.56.106`) and commit hash (`5e108a7f890ece45ff24ed307473b811702e3369`), enabling targeted attacks against known vulnerabilities in that specific build.

---

## Recommendations

1. Place `stageline.corporatetools.com` behind authentication (Keycloak SSO) or IP restriction, as it's an internal deployment tool.
2. Remove internal service URLs from the production JS bundle configuration or move them to a server-side API response.
3. Add `two.onlineaccount.net` to the scope of the `guest_find_compliance_filings` fix (see report_53).
4. Restrict `matomo.corporatetools.com` to internal IPs or add authentication to the admin interface.

---

*Found during authorized HackerOne engagement (handle: peytonnafziger)*
