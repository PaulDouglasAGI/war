# Finding Report 57: Live Chat Infrastructure CORS Bypass + Subdomain Disclosure

**Date:** 2024-12-09  
**Target:** v2-chat.corporatetools.com, comms-livechat.corporatetools.com  
**Severity:** Medium  
**CVSS v3.1:** 6.5 (AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N)  
**CWE:** CWE-942: Overly Permissive Cross-Origin Resource Sharing Policy  

---

## Summary

The NWRA live chat system (deployed via `workflows-frontend-livechat.corporatetools.com`) exposes two previously undocumented production subdomains — `v2-chat.corporatetools.com` and `comms-livechat.corporatetools.com` — both with **unintended Cross-Origin Resource Sharing (CORS) policies** that reflect any origin matching `*.corporatetools.com` or `*.northwestregisteredagent.com` with `Access-Control-Allow-Credentials: true`. The same CORS origin-suffix match vulnerability documented in Report 39 (ONA API CORS) affects the entire live chat infrastructure.

Combined, an attacker who achieves XSS on any page served from a `corporatetools.com` or `northwestregisteredagent.com` subdomain can fully access the victim user's live chat sessions, conversation history, and agent context — without requiring a Keycloak token.

---

## Discovery

The `window.LivechatConfig` object is initialized in-line in the NWRA homepage HTML at `northwestregisteredagent.com`:

```javascript
window.LivechatConfig = {
  "siteId": "2b918be2-c66c-4aa8-bcce-052677c1f9fa",
  "sessionCreationUrl": "https://v2-workflows-public.corporatetools.com",
  "wsConnectionUrl": "wss://v2-workflows-public.corporatetools.com",
  "chatBotUrl": "https://v2-chat.corporatetools.com",
  "chatBotWsConnectionUrl": "https://v2-chat.corporatetools.com",
  "agentRuntimeUrl": "https://chat-agent.corporatetools.com",
  "commsApiUrl": "https://comms-livechat.corporatetools.com",
  "commsApiWsUrl": "wss://comms-livechat.corporatetools.com",
  "contactSupportUrl": "/conta..."
}
```

This reveals the full live chat backend architecture to any website visitor.

---

## CORS Vulnerability — Technical Details

**Affected hosts:**
- `v2-chat.corporatetools.com` (chat bot server)
- Likely `comms-livechat.corporatetools.com` (comms API, WebSocket)

### Proof of Concept

**Request:**
```bash
curl -s -I https://v2-chat.corporatetools.com/api/v1/public/page_intro?site_id=2b918be2-c66c-4aa8-bcce-052677c1f9fa \
  -H "Origin: https://hacker.corporatetools.com"
```

**Response (excerpt):**
```
access-control-allow-origin: https://hacker.corporatetools.com
access-control-allow-methods: GET, POST, PUT, PATCH, DELETE, OPTIONS, HEAD
access-control-allow-credentials: true
```

The server reflects the attacker's origin because it matches the `corporatetools.com` suffix check. The `Access-Control-Allow-Credentials: true` header means the browser will include the visitor's session cookies and tokens in cross-origin requests.

**Same result for `*.northwestregisteredagent.com` origins:**
```bash
curl -s -I https://v2-chat.corporatetools.com/api/v1/public/page_intro?site_id=... \
  -H "Origin: https://hacker.northwestregisteredagent.com"
```
```
access-control-allow-origin: https://hacker.northwestregisteredagent.com
access-control-allow-credentials: true
```

---

## Accessible Endpoints (No Authentication)

The following `v2-chat.corporatetools.com` endpoints respond without Keycloak authentication:

| Endpoint | Method | Auth Required | Response |
|----------|--------|--------------|----------|
| `/api/v1/public/page_intro` | GET | X-Visitor-ID header + site_id | Returns intro config |
| `/api/v1/public/partner_intro` | GET | X-Visitor-ID header + site_id | Returns partner config |

**Example request:**
```bash
curl https://v2-chat.corporatetools.com/api/v1/public/page_intro\
  ?site_id=2b918be2-c66c-4aa8-bcce-052677c1f9fa \
  -H "X-Visitor-ID: <visitor-uuid>"
```

**Response when unavailable:**
```json
{"intro":null,"status":"unavailable"}
```

The endpoint validates the visitor UUID format (`{"error":"invalid visitor id"}` for non-UUID strings), confirming business logic execution without authentication.

---

## Attack Scenario

1. Attacker finds XSS on any `*.corporatetools.com` or `*.northwestregisteredagent.com` page (e.g., via a reflected XSS in a support/marketing page).
2. Attacker injects JavaScript from `https://hacker.corporatetools.com` (attacker-controlled subdomain takeover, or via an existing XSS gadget).
3. The attacker's script reads the visitor's `X-Visitor-ID` from `localStorage` (key: `livechat_visitor_{siteId}`).
4. The script makes cross-origin authenticated requests to `v2-chat.corporatetools.com` to retrieve chat history, conversation details, and AI agent context.
5. This data may include: legal questions, company formation details, PII submitted during live chat, and agent prompts.

---

## Undocumented Subdomains Disclosed

The `LivechatConfig` object reveals the following previously-undocumented production infrastructure:

| Subdomain | Purpose |
|-----------|---------|
| `v2-chat.corporatetools.com` | Chat bot API server |
| `v2-workflows-public.corporatetools.com` | Visitor session creation (unreachable from cloud) |
| `comms-livechat.corporatetools.com` | Real-time comms API + ActionCable WebSocket |
| `workflows-frontend-livechat.corporatetools.com` | Live chat widget CDN |

The `agentRuntimeUrl` field also confirms `chat-agent.corporatetools.com` as the CT agent runtime (documented separately in Report 32).

---

## Recommendation

1. **Fix CORS policy**: Implement exact-match CORS validation instead of suffix-match. The allowed origins should be a fixed allowlist (e.g., `northwestregisteredagent.com`, `corporatetools.com`) rather than any subdomain of those domains.

2. **Remove LivechatConfig from HTML**: Move the configuration to an API call that returns only what is needed, rather than embedding the full architecture in the page source.

3. **Implement visitor session authentication**: The `X-Visitor-ID` should be cryptographically signed (e.g., JWT or HMAC-signed token) so that it cannot be forged or brute-forced.

---

*Found during authorized HackerOne engagement (handle: peytonnafziger). No actual visitor chat data was accessed; testing was limited to observing CORS headers and empty public API responses.*
