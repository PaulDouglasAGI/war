# Report 73: WordPress REST API Namespace Enumeration — Internal Service Disclosure

**Target:** northwestregisteredagent.com  
**Endpoint:** `GET https://www.northwestregisteredagent.com/wp-json/`  
**CVSS:** 5.3 (Medium) — AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N  
**Type:** Information Disclosure / Attack Surface Expansion  
**Date:** 2026-12-10  

---

## Summary

The public WordPress marketing site at `www.northwestregisteredagent.com` exposes its full REST API namespace listing without authentication. This reveals:

1. All installed WordPress plugin names and their custom REST API endpoint schemas
2. An internal MCP (Model Context Protocol) endpoint integrated into WordPress (`/wp-json/content-agent/mcp`)
3. An internal ATS (Applicant Tracking System) with job application data endpoints
4. Three previously undisclosed internal WebSocket service URLs in the Content Security Policy header
5. An internal link-checker plugin with server-side URL fetching capability

---

## Evidence

### 1. Unauthenticated namespace enumeration

```
GET https://www.northwestregisteredagent.com/wp-json/
```

Response includes all installed plugin namespaces:
```json
{
  "namespaces": [
    "capture-monster/v1",
    "content-agent/v1",
    "vueforms/v1",
    "mtphrSettings/v1",
    "post-duplicator/v1",
    "redirection/v1",
    "simple-history/v1",
    "nwra/v1",
    "frontend-toolbox-plugin/v1",
    "fe-toolbox-link-checker/v1",
    "frontend-toolbox-plugin/jobs/v1",
    "content-agent",
    "yoast/v1"
  ]
}
```

### 2. Internal MCP endpoint exposed in WordPress REST API schema

```
Route: /content-agent/mcp
```

The `content-agent` namespace (without version) includes an `/mcp` route, confirming WordPress is integrated with an AI/MCP backend service. While currently returning 403 from this IP, the route schema is fully visible to any unauthenticated user.

### 3. ATS (Job Application System) endpoints

```
/frontend-toolbox-plugin/jobs/v1/jobs              [GET, POST]
/frontend-toolbox-plugin/jobs/v1/applications      [GET, POST]
/frontend-toolbox-plugin/jobs/v1/application-templates/{id}  [GET, PUT, DELETE]
/frontend-toolbox-plugin/jobs/v1/ats-publishings/{id}/overview  [GET]
/frontend-toolbox-plugin/jobs/v1/job-preferences/{id}  [GET, PUT, DELETE]
```

This confirms an internal ATS system built into WordPress for managing job postings and applications — a data-rich attack surface.

### 4. Internal WebSocket services disclosed in CSP header

Every response from `northwestregisteredagent.com` includes a CSP header revealing three internal WebSocket services:

```
Content-Security-Policy: ... connect-src 'self' https: 
  wss://v2-workflows-public.corporatetools.com 
  wss://v2-chat.corporatetools.com/cable 
  wss://comms-livechat.corporatetools.com ...
```

These services were previously undisclosed and not reachable from public documentation:
- `v2-workflows-public.corporatetools.com` — public workflow automation WebSocket
- `v2-chat.corporatetools.com/cable` — internal chat ActionCable endpoint (confirmed live Rails app)
- `comms-livechat.corporatetools.com` — live chat communication service (confirmed ActionCable)

### 5. Link-checker plugin with server-side URL fetch

```
/fe-toolbox-link-checker/v1/final-url     [GET/POST]
/fe-toolbox-link-checker/v1/bulk-fix-links [POST]
/fe-toolbox-link-checker/v1/map-data      [GET]
```

A link-checker plugin with server-side URL resolution is a potential SSRF surface. While authentication is required, its existence is disclosed.

---

## Impact

1. **Attack surface map**: Plugin names enable targeted CVE searches for each installed plugin version
2. **MCP integration path**: The `content-agent/mcp` route reveals an AI content workflow integrated with WordPress — attackers can target this endpoint
3. **ATS data risk**: Job applications contain applicant PII (names, emails, resumes) — the endpoint schema helps craft targeted requests
4. **New WebSocket services**: Three internal services discovered exclusively through this CSP disclosure, confirmed live at `v2-chat.corporatetools.com`
5. **CSP ineffective**: The CSP uses `unsafe-eval` and `unsafe-inline` throughout, providing no actual XSS protection despite the investment in configuring it

---

## Remediation

1. Disable WordPress REST API namespace listing for unauthenticated users:
   ```php
   add_filter('rest_authentication_errors', function($result) {
     if (!is_user_logged_in()) {
       return new WP_Error('rest_not_logged_in', 'You are not currently logged in.', ['status' => 401]);
     }
     return $result;
   });
   ```
2. Remove the `content-agent/mcp` route from public WordPress REST API or add auth requirement
3. Move internal WebSocket service URLs to a backend-only CSP config (not in HTML)
4. Fix the CSP to remove `'unsafe-eval'` and `'unsafe-inline'` directives
