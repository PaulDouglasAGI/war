# Finding #9: Sensitive Configuration Exposed in Public JavaScript Bundle

**Program:** Corporate Tools (HackerOne)
**Handle:** peytonnafziger
**Severity:** Medium (CVSS 5.3 - AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)
**Status:** New

---

## Summary

The Corporate Tools frontend JS bundle (`ct-frontend.corporatetools.com`) is publicly accessible without authentication and exposes a large volume of sensitive internal configuration including: a Sentry DSN with error-ingest credentials, internal service URLs for 10+ backend microservices, OIDC configuration, a PayPal client ID, and build metadata including the full git commit hash.

---

## Vulnerable Asset

- `https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/index.html` - 200 OK (no auth)
- `https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js` - 200 OK, 3.9MB bundle

The build path is leaked via a redirect from `api.corporatetools.com/v2`:

```
GET https://api.corporatetools.com/v2 HTTP/1.1
→ 302 Location: https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/v2
```

---

## Sensitive Data Extracted from Bundle

### 1. Sentry DSN (Error Monitoring Credentials)
```
VITE_SENTRY_DSN=https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144
```
The Sentry project ID is `4510801568006144`. The DSN secret key `19ecbe5465046189617cfe92bbf62d3d` allows unauthenticated parties to inject fake error events into Corporate Tools' Sentry error monitoring, potentially polluting their incident response system.

### 2. Internal Microservice Architecture Disclosure
All internal backend service URLs:
```
VITE_IAM_SERVICE_DOMAIN=https://iam.corporatetools.com
VITE_KC_ROUTE=https://id.corporatetools.com/auth
VITE_LEGAL_API_URL=https://legal-api.corporatetools.com
VITE_LIVECHAT_SESSION_URL=https://v2-workflows-public.corporatetools.com
VITE_LIVECHAT_WS_URL=wss://v2-workflows-public.corporatetools.com
VITE_MATOMO_HOST_URL=https://matomo.corporatetools.com
VITE_MONITORING_URL=https://monitoring-api.corporatetools.com
VITE_SITEBUILDER_URL=https://builder.corporatetools.com
VITE_STAGELINE_API_URL=https://stageline-api.corporatetools.com/
```
Plus:
- `https://admin.corporatetools.com`
- `https://admin-staging.corporatetools.com`
- `https://monitoring-api.corporatetools.com`
- `https://comms.corporatetools.com`
- `https://chat-agent.corporatetools.com`
- `https://ct-reports.corporatetools.com`
- `https://stageline.corporatetools.com`
- `https://workflows.corporatetools.com`

### 3. KC Impersonation Origin
```
VITE_KC_IMPERSONATION_ORIGIN=https://oauth.at.two.onlineaccount.net
```
Discloses that Keycloak impersonation is configured and specifies the allowed origin.

### 4. PayPal Client ID
```
VITE_PAYPAL_CLIENT_ID=AfqJAG2r2gua-4xY1kqevB2pSgFx6SdRatldM_QU-UFRkR2djQSVJhu67U-Rtz_3u_KQ3zavDkDwTvI1
```

### 5. Git Commit Hash (Build Fingerprinting)
```
Build: 2.56.99, Commit: 4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b
```
Leaked via `api.corporatetools.com/v2` redirect. Allows attackers to correlate deployments and potentially identify the source repository.

### 6. Additional Axios Instance Base URLs (from code)
```javascript
db = axios.create({baseURL: "https://legal-api.corporatetools.com"})
ji = axios.create({baseURL: "https://monitoring-api.corporatetools.com"})
// Also: /api/v3/, /api/v4/, https://stageline-api.corporatetools.com/
```

---

## Steps to Reproduce

1. Send: `GET https://api.corporatetools.com/v2`
2. Note the 302 redirect revealing build path: `/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/v2`
3. Fetch the index.html: `GET https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/index.html`
4. Fetch the main JS bundle: `GET https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js`
5. Search for `VITE_SENTRY_DSN`, `VITE_PAYPAL`, `VITE_MONITORING`, `baseURL` etc.

---

## Impact

- **Sentry DSN exposure**: Attacker can inject fabricated errors into CT's monitoring system, creating noise during incident response or masking real attacks
- **Service discovery**: Complete internal architecture map accelerates targeted attacks against other vulnerabilities
- **Build hash**: Correlates to source repository to identify exact code version
- **Staging URL disclosure**: Attacker can target staging systems (often with weaker controls)

---

## Recommendation

1. Remove sensitive config from bundled JavaScript; load at runtime from `/env-config.js` (like builder.corporatetools.com does) served with appropriate cache headers
2. Rotate the Sentry DSN if concerned about fake error injection
3. Restrict S3 access to `ct-frontend.corporatetools.com` to only serve through the CDN, not raw S3
4. Remove the `api.corporatetools.com/v2` redirect that leaks the build path
