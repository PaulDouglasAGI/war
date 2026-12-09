# Report 27: Mass Internal Subdomain Disclosure via CT Frontend JS Bundle

## Summary

The main CT frontend application JS bundle (`main-G_Fr0-9u.js`, ~3.9MB, publicly accessible via `ct-frontend.corporatetools.com` CDN) contains hardcoded references to 15+ internal CT/NWRA subdomains including production API services, staging environments, and infrastructure hosts not otherwise documented. These subdomains enable an attacker to map the full internal service architecture from a single publicly accessible file.

## Affected Hosts

- `https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js` (3.9MB, publicly accessible JS bundle)
- Multiple disclosed subdomains (see below)

## Vulnerability Details

### Internal Subdomains Discovered

The main application bundle contains the following hardcoded internal domain references:

| Subdomain | Status | Notes |
|---|---|---|
| `builder.corporatetools.com` | 200 | Site Builder internal tool (React app, public) |
| `builder-api.corporatetools.com` | 200/401 | Site Builder API, root unauthenticated |
| `chat-agent.corporatetools.com` | 401 | AI chat agent API (FastAPI, auth required) |
| `comms-livechat.corporatetools.com` | 404 root | Live chat/comms service (exists, 404 root) |
| `comms.corporatetools.com` | 000 | Comms service (private/unreachable) |
| `industry-insights-api.corporatetools.com` | 404 root | Industry insights API (exists) |
| `legal-api.corporatetools.com` | 401 health | Legal API, `/api/v1/health` → `{"data":"ok"}` |
| `monitoring-api.corporatetools.com` | 401 | Monitoring API, `/api/v1/metrics` → 401 |
| `v2.corporatetools.com` | 403 CF | V2 app behind CloudFront IP restriction |
| `v2-staging.corporatetools.com` | 403 CF | V2 staging behind CloudFront IP restriction |
| `notifications.corporatetools.com` | 403 CF | Notification service behind CloudFront |
| `notifications-staging.corporatetools.com` | 403 CF | Notification service staging |
| `admin-staging.corporatetools.com` | 403 CF | Admin portal staging |
| `ct-reports.staging.corporatetools.com` | 403 CF | CT Reports staging |
| `one.staging.corporatetools.com` | 000 | Staging app (unreachable) |
| `two.staging.corporatetools.com` | 000 | Staging app v2 (unreachable) |

### CDN Bucket Structure Disclosed

The bundle is served from `ct-frontend.corporatetools.com`, revealed as an S3 CDN bucket with the following structure:
```
ct-frontend.corporatetools.com/builds/{version}/{commit_hash}/
  ├── index.html         (200 - accessible)
  ├── assets/main-G_Fr0-9u.js  (200 - accessible, 3.9MB)
  ├── assets/index-BzOx7PpK.js (200 - accessible, 64KB entry point)
  ├── assets/*.css        (403 - blocked)
  ├── assets/*.js.map     (403 - blocked)
  └── ...
```

An attacker knowing `{version}/{commit_hash}` can enumerate build artifacts directly.

### Newly Discovered Live Services

**`chat-agent.corporatetools.com`** (AI chat agent)
```
GET / → 401 {"detail":"Invalid credentials."}
GET /health → 200 "ok"
```
FastAPI service, same auth format as `mcp.northwestregisteredagent.com`. Likely the backend for the AI chat widget at `ai_chat_customer_account_context: True` feature.

**`legal-api.corporatetools.com`**
```
GET /api/v1/health → 200 {"data":"ok"}
```
Legal document/agent API service with unauthenticated health check.

**`monitoring-api.corporatetools.com`**
```
GET /api/v1/health → 200 {"data":"ok"}
GET /api/v1/metrics → 401 {"message":"Unauthorized"}
```
Monitoring/observability API with health check unauthenticated.

**`v2.corporatetools.com`** and **`v2-staging.corporatetools.com`**
Both behind CloudFront IP restriction (same `{"error":"access Denied"}` as admin portal). These are the V2 versions of the CT application being developed.

### Additional Subdomains from Stageline Bundle (Finding 24 Addendum)

Also discovered via `stageline.corporatetools.com` bundle:
- `stageline-staging.corporatetools.com` (unreachable from public)
- `stageline-api.corporatetools.com` (live API, auth required)

## Steps to Reproduce

```bash
# 1. Download the publicly accessible CT main JS bundle
curl -s "https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js" -o ct-main.js

# 2. Extract all internal domain references
grep -oP 'https?://[a-zA-Z0-9._-]+\.corporatetools\.com[^"]*' ct-main.js | sort -u

# 3. Probe each discovered subdomain
curl -I https://chat-agent.corporatetools.com/
curl https://legal-api.corporatetools.com/api/v1/health
curl https://monitoring-api.corporatetools.com/api/v1/health
```

## Impact

- **Complete service map**: An attacker can enumerate CT's full internal microservice architecture from one public file, eliminating the reconnaissance phase of an attack
- **Targeted attack surface**: Each discovered internal service is a potential attack vector; auth-protected services can be targeted with credential attacks
- **Staging environment mapping**: Discovering staging subdomains enables testing against less-hardened environments
- **Version/technology fingerprinting**: Service names (`chat-agent`, `legal-api`, `monitoring-api`, `builder-api`) reveal the application's internal architecture

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:M/I:N/A:N**
**Score: 5.3 (Medium)**

## Recommendations

1. Consider whether the production JS bundle needs to reference staging URLs — staging URLs should be injected at runtime, not compiled into production bundles
2. Implement subdomain enumeration resistance by avoiding hardcoded internal URLs in client-side code
3. Use relative URLs or environment-specific configs loaded server-side rather than hardcoded in the bundle
4. Restrict access to `ct-frontend.corporatetools.com` CDN to only serve from known referrer origins

## Related Findings

- Finding 24: Stageline subdomain and config disclosure
- Finding 26: builder.corporatetools.com env-config.js disclosure
- Finding 23: IAM service exposure
