# Finding 14: Internal Subdomain and Infrastructure Disclosure via Public JS Bundle

## Severity
**Low** (CVSS 3.1: 4.3 — AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)

## Summary
The public JS bundle at `stageline.corporatetools.com/assets/index-ChRzlafo.js` (2.5 MB) discloses 15+ internal subdomains including an IAM service, admin portals, staging environments, and testlab instances.

## Affected URL
`https://stageline.corporatetools.com/assets/index-ChRzlafo.js`

## Disclosed Infrastructure

### Production Services
| Subdomain | Status | Notes |
|-----------|--------|-------|
| `iam.corporatetools.com` | **Live** (401) | IAM service with `/api/v1/users`, `/api/v1/roles`, `/api/v1/portals` |
| `admin.corporatetools.com` | 502 Bad Gateway | Admin panel (service down or misconfigured proxy) |
| `notifications.corporatetools.com` | 403 (CloudFront) | IP-restricted |
| `workflows.corporatetools.com` | 403 (CloudFront) | IP-restricted |
| `ct-reports.corporatetools.com` | 403 (CloudFront) | IP-restricted |
| `v2.corporatetools.com` | 403 (CloudFront) | IP-restricted |

### Staging/Testlab Environments
| Subdomain | Status |
|-----------|--------|
| `stageline-staging.corporatetools.com` | SSL error (443 not served) |
| `v2-staging.corporatetools.com` | 403 |
| `admin-staging.corporatetools.com` | 403 |
| `notifications-staging.corporatetools.com` | 403 |
| `two.test-6.testlab.corporatetools.com` | Custom 403 HTML |
| `two.test-risingwave.testlab.corporatetools.com` | Custom 403 HTML |

### Disclosed Configuration
```javascript
VITE_IAM_SERVICE: "https://iam.corporatetools.com"
VITE_KC_ROUTE: "https://id.corporatetools.com/auth"
VITE_PORTAL_ID: "fdaea9c6-a42f-4a5c-97ca-f27bbf8f5f04"
```

## IAM Service Endpoints (authenticated)
```
GET /api/v1/users   → 401 (exists)
GET /api/v1/roles   → 401 (exists)
GET /api/v1/portals → 401 (exists)
```

## Steps to Reproduce
```bash
curl -s "https://stageline.corporatetools.com/assets/index-ChRzlafo.js" | \
  grep -oE "https://[a-z0-9.-]+\.corporatetools\.com[^\"']*"
```

## Impact
- Attackers can enumerate internal infrastructure without authentication
- Testlab environments (`testlab.corporatetools.com`) may have weaker security controls
- IAM service endpoint disclosure enables targeted privilege escalation research
- Admin portal existence confirms `admin.corporatetools.com` attack surface

## Recommendation
Strip internal subdomain references from the stageline public JS bundle. Apply source map exclusion for production builds. Consider serving the portal from a path under the main domain rather than a dedicated subdomain with internal references.
