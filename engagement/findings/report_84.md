# Report 84: Internal Service Subdomain Enumeration via Public Frontend JS Bundle

## Summary
The publicly accessible CT frontend JavaScript bundle (`main-CKcUDCIe.js`, served from `ct-frontend.corporatetools.com`) contains hard-coded URLs to 20+ internal services and staging environments. These services are not documented anywhere in the HackerOne program scope and include admin panels, an IAM service with exposed API endpoints, an AI agent runtime, monitoring APIs, workflow engines, and staging environments. This constitutes a significant attack surface disclosure.

## Affected Asset
- **Asset**: `corporatetools.com` / `ct-frontend.corporatetools.com`
- **JS Bundle**: `https://ct-frontend.corporatetools.com/builds/2.56.109/23e47ba100ef2cec22748193acc8008ce96e10b3/assets/main-CKcUDCIe.js`
- **Scope**: In-scope (corporatetools.com)

## Proof of Concept

### Extracting internal service URLs from the public bundle

```python
import re, urllib.request

bundle_url = "https://ct-frontend.corporatetools.com/builds/2.56.109/.../assets/main-CKcUDCIe.js"
# (fetch with appropriate headers)

content = ...  # bundle contents
domains = re.findall(r'https://[a-z0-9.-]+\.corporatetools\.com', content)
print(sorted(set(domains)))
```

**Resulting in the following undisclosed internal services:**

| Subdomain | HTTP Response | Server | Purpose (inferred) |
|-----------|--------------|--------|---------------------|
| `admin.corporatetools.com` | 403 (CloudFront) | CloudFront/S3 | Admin panel (staging) |
| `admin-staging.corporatetools.com` | 403 (CloudFront) | CloudFront/S3 | Admin panel staging |
| `monitoring-api.corporatetools.com` | 404 | (no server hdr) | Business monitoring/alerts API |
| `iam.corporatetools.com` | 404/200 | Rails | Identity & Access Management service |
| `chat-agent.corporatetools.com` | 401 | uvicorn (Python) | AI agent chat runtime |
| `legal-api.corporatetools.com` | 404 | (custom) | LawOnCall legal services API |
| `industry-insights-api.corporatetools.com` | 404 | (no server hdr) | Industry insights data API |
| `v2-workflows-public.corporatetools.com` | No response | — | Workflow engine (public?) |
| `workflows.corporatetools.com` | No response | — | Workflow engine (production) |
| `workflows-staging.corporatetools.com` | No response | — | Workflow engine (staging) |
| `comms.corporatetools.com` | No response | — | Communications service |
| `comms-livechat.corporatetools.com` | 404 | awselb/2.0 | Live chat integration |
| `notifications.corporatetools.com` | 403 (CloudFront) | CloudFront | Notification service |
| `notifications-staging.corporatetools.com` | 403 (CloudFront) | CloudFront | Notification staging |
| `ct-reports.corporatetools.com` | 403 (CloudFront) | CloudFront | Reports service |
| `ct-reports.staging.corporatetools.com` | 403 (CloudFront) | CloudFront | Reports staging |
| `builder.corporatetools.com` | **200 OK** | nginx | Site builder tool (publicly reachable HTML) |
| `v2.corporatetools.com` | 403 (CloudFront) | CloudFront | V2 CT environment |
| `v2-staging.corporatetools.com` | 403 (CloudFront) | CloudFront | V2 staging |
| `one.staging.corporatetools.com` | No response | — | Staging environment |
| `stageline-staging.corporatetools.com` | (exists) | — | Stageline CRM staging |

### IAM Service API Endpoints (from subdomain `iam.corporatetools.com`)

The IAM service is a Rails application (`x-trace-id: iam-rails_...`) with accessible API surface:

```
$ curl -si https://iam.corporatetools.com/api/v1/users
HTTP/2 401
x-trace-id: iam-rails_2239b2eb8d659094c55311f60edaa52e
{"response":"authentication required","status":401,"success":false,"timestamp":"..."}

$ curl -si https://iam.corporatetools.com/api/v1/accounts
HTTP/2 401 (confirmed)

$ curl -si https://iam.corporatetools.com/api/v1/roles
HTTP/2 401 (confirmed)

$ curl -si https://iam.corporatetools.com/api/v2/users
HTTP/2 401 (confirmed — v2 also exists)

$ curl -si https://iam.corporatetools.com/api/v2/accounts
HTTP/2 401 (confirmed)
```

The IAM service:
- Returns 401 for API endpoints (exists but requires auth)
- Returns 404 for non-existent paths (enumerable)
- Discloses service name via `x-trace-id: iam-rails_*`
- Has `/health` endpoint returning "All gud" (confirmed operational status accessible without auth)

### Chat-agent Service OAuth Metadata (from `chat-agent.corporatetools.com`)

```
$ curl -s https://chat-agent.corporatetools.com/.well-known/oauth-protected-resource

{
  "resource": "https://chat-agent.corporatetools.com/",
  "authorization_servers": ["https://id.corporatetools.com/auth/realms/corptools"],
  "bearer_methods_supported": ["header"],
  "scopes_supported": ["openid","profile","email"]
}
```

This discloses the full OAuth2 architecture including the KC realm name.

### Builder Site Tool (from `builder.corporatetools.com`)

The builder is publicly accessible (200 OK, full HTML served):
```
$ curl -s https://builder.corporatetools.com/
<!doctype html>
<html lang="en">
  <head><title>Site Builder</title>
  ...
  <script type="module" src="/assets/index-CyRLUrlv.js"></script>
```

This tool is a React SPA for building customer websites. While it requires authentication to function, the application shell is publicly reachable.

## Impact

1. **Reconnaissance value**: Complete internal service architecture is disclosed, revealing:
   - Staging vs production environments
   - Technology stack (Rails IAM, Python AI agent, nginx builder, ELB-backed services)
   - Internal service names and URL patterns

2. **Targeted attack facilitation**: An attacker planning a targeted attack on NWRA/CT infrastructure can focus on specific services (IAM, workflows, monitoring, admin panels) rather than blind guessing.

3. **IAM service targeted attacks**: With the IAM API surface disclosed, attackers can focus enumeration and credential brute-force attempts at known endpoints (`/api/v1/users`, `/api/v1/accounts`).

4. **Staging environment exposure**: Staging environments typically have weaker security controls. `admin-staging.corporatetools.com`, `notifications-staging.corporatetools.com`, `stageline-staging.corporatetools.com` are confirmed to exist.

5. **Chain with CORS finding (report 83)**: The discovery of `chat-agent.corporatetools.com` from this bundle directly led to discovery of the CORS vulnerability on that service.

## CVSS Score
**5.3 (Medium)** — CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N

## Remediation
1. Remove hard-coded internal service URLs from the public frontend JS bundle; load them at runtime from a configuration endpoint that respects the user's authentication state
2. Restrict the publicly accessible JS bundle to serve only production URLs necessary for the application to function
3. Consider deploying the CT frontend behind authentication so the full bundle is not accessible to unauthenticated users
4. For the IAM service: add path obfuscation or ensure all paths return 404 for unauthenticated requests (not just 401) to prevent API surface enumeration
5. Remove the IAM `/health` endpoint from public access or return a minimal response without operational details
