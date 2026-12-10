# Report 87: Additional Internal Subdomain/Service Disclosure via Stageline Frontend Bundle

## Summary
The publicly accessible `stageline.corporatetools.com` SPA loads a 2.5 MB JavaScript bundle (`/assets/index-Czklp35x.js`) that exposes 11 previously undisclosed internal service URLs, staging environments, testlab hosts, and the stageline backend API domain. This information was not disclosed in the CT frontend bundle (report 84) and represents a broader attack surface disclosure.

## Severity
**Medium** — CVSS 3.1 Score: **5.3**

`AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`

## Affected Asset
- `stageline.corporatetools.com` (CRM SPA, publicly accessible)
- `stageline-api.corporatetools.com` (backend API, unauthenticated health endpoint)

## Proof of Concept

### 1. Stageline frontend bundle publicly accessible
```
GET https://stageline.corporatetools.com/assets/index-Czklp35x.js
→ HTTP 200 (2,533,380 bytes)
```

### 2. Undisclosed internal URLs extracted from bundle
The following hardcoded service URLs were extracted from the 2.5 MB bundle via regex over string literals — all are NWRA-controlled domains not previously disclosed in public documentation:

**New services not in CT frontend bundle (report 84):**
```
https://stageline-api.corporatetools.com        — CRM backend API (Rails)
https://notifications.corporatetools.com         — notification service
https://ct-reports.corporatetools.com/reports    — reports service
https://matomo.corporatetools.com                — Matomo analytics instance
https://admin.corporatetools.com                 — internal admin portal
https://admin-staging.corporatetools.com         — admin staging
https://v2.corporatetools.com                    — v2 ONA instance
https://v2-staging.corporatetools.com            — v2 ONA staging
https://workflows.corporatetools.com             — workflow engine
https://workflows-staging.corporatetools.com     — workflow staging
```

**Testlab/non-production environments exposed:**
```
https://two.test-6.testlab.corporatetools.com
https://two.test-risingwave.testlab.corporatetools.com
https://one.staging.corporatetools.com
https://two.staging.corporatetools.com
https://stageline-staging.corporatetools.com
```

### 3. stageline-api unauthenticated health endpoint
```
GET https://stageline-api.corporatetools.com/health
→ HTTP 200: "All gud in stage manager land!"
```
No authentication required. Rails app identified by response headers (`x-runtime`, `x-request-id`, `vary: Origin`).

### 4. stageline-api embedded AI agent health
```
GET https://stageline-api.corporatetools.com/api/agent_chat/health
→ HTTP 200: "ok"
```
An AI agent chat endpoint exists on the stageline backend with an unauthenticated health route.

## Impact
- Enumerating the NWRA service mesh without authentication (zero credentials needed)
- Testlab subdomains under `testlab.corporatetools.com` could expose pre-production environments with weaker security controls or test credentials
- `admin.corporatetools.com` existence confirms an internal admin panel; targeted attacks can be crafted
- The stageline-api CORS reflects `*.onlineaccount.net` origins (without credentials), enabling cross-origin reads from ONA pages for any unauthenticated data the stageline API serves

## Steps to Reproduce
1. `curl https://stageline.corporatetools.com/` — note script src `/assets/index-Czklp35x.js`
2. `curl https://stageline.corporatetools.com/assets/index-Czklp35x.js > bundle.js`
3. `grep -oP 'https?://[a-zA-Z0-9._-]+\.(?:corporatetools\.com|onlineaccount\.net)[^"'"'"' >]+' bundle.js | sort -u`
4. All 11+ new service URLs are present

## Remediation
- Remove hardcoded production, staging, and testlab service URLs from client-side bundles; use relative paths or runtime configuration served from authenticated endpoints
- Restrict access to `stageline.corporatetools.com` to authenticated users (currently serves the full SPA to anonymous visitors)
- Ensure testlab environments require authentication and are not reachable from arbitrary internet clients
