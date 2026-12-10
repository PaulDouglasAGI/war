# Report 78 — New Undisclosed ONA Instance: two.onlineaccount.net — CORS Wildcard with Credentials

## Summary
A previously undisclosed Online Account (ONA) application instance was discovered at `two.onlineaccount.net` via JavaScript bundle analysis of `stageline.corporatetools.com`. Like all other ONA instances, this endpoint implements a wildcard suffix CORS policy that reflects any origin ending in `.onlineaccount.net` or `.corporatetools.com` with `Access-Control-Allow-Credentials: true`. This extends the attack surface of the previously documented CORS wildcard vulnerability (Reports 60, 63, 76) to include this additional production endpoint.

## Vulnerability Details
- **Type**: CORS Misconfiguration — Wildcard Suffix Match with Credentials
- **Affected Host**: `two.onlineaccount.net`
- **Discovery Method**: JavaScript bundle analysis of `stageline.corporatetools.com/assets/index-Czklp35x.js` (stageline internal CRM frontend)
- **CVSS v3.1 Score**: 5.3 (Medium) — same as Reports 60/63/76
- **CVSS Vector**: `AV:N/AC:H/PR:N/UI:R/S:U/C:H/I:N/A:N`

## Discovery

The domain `two.onlineaccount.net` was found embedded as a hardcoded URL inside the stageline CRM frontend JavaScript bundle:

```
https://stageline.corporatetools.com/assets/index-Czklp35x.js
```

Bundle excerpt (URL list):
```
url:"https://two.onlineaccount.net"
```

This subdomain was not publicly listed or linked from any discoverable page, indicating it is an internal or secondary production instance.

## Proof of Concept

**CORS wildcard — `.onlineaccount.net` suffix:**
```bash
curl -si \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://two.onlineaccount.net/api/v3/client/invoices/guest_find?id=test"
```

Response headers:
```
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-methods: GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS
access-control-allow-credentials: true
```

**CORS wildcard — `.corporatetools.com` suffix:**
```bash
curl -si \
  -H "Origin: https://evil.corporatetools.com" \
  "https://two.onlineaccount.net/api/v3/client/invoices/guest_find?id=test"
```

Response headers:
```
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-credentials: true
```

## Attack Surface

`two.onlineaccount.net` exposes the same authenticated API surface as other ONA instances:
- Unauthenticated guest endpoints accessible (same as other ONA instances)
- `POST /api/v3/client/invoices/guest_pay` returns 422 (unauthenticated processing)
- 274 feature flags exposed via `/api/v1/features` without authentication

An attacker who can register a subdomain ending in `.onlineaccount.net` or `.corporatetools.com` can exploit this CORS policy to perform cross-origin authenticated API requests on behalf of any victim with an active session on `two.onlineaccount.net`.

## Stageline CRM Discovery — Additional New Domains

The `stageline.corporatetools.com` JS bundle also revealed the following additional production/staging hosts not found in prior analysis:

| Domain | Status | Notes |
|--------|--------|-------|
| `admin.corporatetools.com` | 403 (IP restricted) | Production admin panel |
| `v2.corporatetools.com` | 403 (IP restricted) | Production v2 instance |
| `ct-reports.corporatetools.com` | 403 (IP restricted) | Reporting service |
| `notifications.corporatetools.com` | 403 (IP restricted) | Notification service |
| `matomo.corporatetools.com` | Active (JS at `/matomo.js`) | Web analytics (Matomo) |
| `two.staging.corporatetools.com` | Not tested | Staging instance |
| `one.staging.corporatetools.com` | Active (200) | Staging instance |
| `admin-staging.corporatetools.com` | 403 (IP restricted) | Admin staging |

## Impact
Same as CORS reports 60, 63, 76: an attacker controlling a registerable subdomain of `onlineaccount.net` or `corporatetools.com` can perform cross-origin authenticated requests against this production ONA instance, potentially accessing sensitive customer data for any victim user with an active session.

## Remediation
See Reports 60/63/76 — fix the wildcard suffix CORS policy across ALL ONA instances to only allow specific, explicitly listed trusted origins rather than any origin matching a suffix pattern.

## Timeline
- **Discovery**: 2026-12-10
- **Testing**: 2026-12-10

---
*Engagement: NWRA / Corporate Tools — HackerOne (handle: peytonnafziger)*
