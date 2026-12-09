# Finding 16: Admin Financial Report and Credit Wallet Endpoints Enumerated

## Severity
**Medium** (CVSS 3.1: 6.5 — AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N)
*(Severity assumes authorization check holds; would be Critical if check is bypassed)*

## Summary
Admin-only API endpoints handling financial reports and credit wallet management are enumerated from the legacy `onlineaccount.net` AngularJS bundle. These endpoints exist on `api.corporatetools.com`, return 401 (not 404), and represent high-value IDOR targets. If the authorization check fails to distinguish customer vs. employee tokens, any authenticated customer could access aggregate financial data for the entire company.

## Affected Endpoints
All confirmed live (401) on `https://api.corporatetools.com`:

| Endpoint | Purpose |
|----------|---------|
| `GET /v3/admin/financial_reports/accounts-report` | Customer account financial summary |
| `GET /v3/admin/financial_reports/payments-report` | Payment transaction history |
| `GET /v3/admin/financial_reports/sales-report` | Sales data |
| `GET /v3/admin/financial_reports/sales-report-website-detail` | Website-level sales detail |
| `GET /v3/admin/financial_reports/sales-report-website-summary` | Website sales summary |
| `POST /v3/admin/credit_wallet_entries/` | Create credit wallet entries |
| `GET /v3/admin/credit_wallet_entries/has_dispute` | Check credit dispute status |
| `POST /v3/admin/v1_lockdown` | Toggle v1 lockdown state (internal control) |

## Discovery Method
Found in `https://onlineaccount.net/assets/js/common.js` (AngularJS 1.4.8 bundle):

```javascript
"/api/v3/admin/financial_reports/accounts-report"
"/api/v3/admin/financial_reports/payments-report"
"/api/v3/admin/financial_reports/sales-report"
"/api/v3/admin/financial_reports/sales-report-website-detail"
"/api/v3/admin/financial_reports/sales-report-website-summary"
"/api/v3/admin/credit_wallet_entries/"
"/api/v3/admin/credit_wallet_entries/has_dispute"
"/api/v3/admin/v1_lockdown"
```

## Verification
```bash
curl -s -o /dev/null -w "%{http_code}" \
  "https://api.corporatetools.com/v3/admin/financial_reports/accounts-report"
# Returns: 401

curl -s -o /dev/null -w "%{http_code}" \
  "https://api.corporatetools.com/v3/admin/credit_wallet_entries/"
# Returns: 401
```

## Impact
- **Financial data exposure (potential)**: Admin financial reports would expose aggregate revenue, payment, and customer account data
- **Credit manipulation**: `POST /v3/admin/credit_wallet_entries/` could allow arbitrary credit wallet additions
- **Operational disruption**: `POST /v3/admin/v1_lockdown` could lock all v1 customers out of the system

## Testing Priority
These endpoints should be tested with:
1. Customer JWT token (KC-issued with `ctfrontend` client_id) — to verify role-based access control is enforced
2. Various HTTP methods (GET/POST/PATCH/DELETE) on each endpoint

## Recommendation
1. Verify that authorization check on these endpoints validates role=admin and not just authentication
2. Move admin endpoints to a separate subdomain (`admin-api.corporatetools.com`) with network-level isolation
3. Rotate or remove admin endpoints from the publicly accessible `api.corporatetools.com` host
4. Remove admin endpoint URLs from public JS bundles
