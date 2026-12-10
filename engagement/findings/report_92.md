# Report 92 — WordPress REST API Information Disclosure & Plugin Fingerprinting

**Target:** northwestregisteredagent.com  
**Component:** WordPress REST API (`/wp-json/`)  
**Severity:** Low (CVSS 3.1: 5.3 — AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**CWE:** CWE-200 (Exposure of Sensitive Information to an Unauthorized Actor)

---

## Summary

The WordPress installation at `northwestregisteredagent.com` exposes its full REST API namespace and route catalogue to unauthenticated requests. This reveals 19 internal plugin namespaces, 272 routes, custom plugin names and versions, and the existence of an AI content agent MCP (Model Context Protocol) server. Among the discovered endpoints, a cookie-introspection endpoint and a file-serving endpoint with non-standard authentication require additional attention.

---

## Technical Details

### 1. Full REST API Enumeration

**Request:**
```
GET https://www.northwestregisteredagent.com/wp-json/
```

**Response (excerpt):**
```json
{
  "namespaces": [
    "content-agent/mcp",
    "content-agent/v1",
    "capture-monster/v1",
    "fe-toolbox-link-checker/v1",
    "frontend-toolbox-plugin/v1",
    "nwra/v1",
    "vueforms/v1",
    ...19 total namespaces...
  ]
}
```

**Route count:** 272 routes enumerated across all namespaces.

**Key plugin namespaces exposed:**
| Namespace | Plugin | Notes |
|-----------|--------|-------|
| `content-agent/mcp` | AI Content Agent | MCP server endpoint (Cloudflare WAF-blocked) |
| `content-agent/v1` | AI Content Agent | AI content generation agent |
| `fe-toolbox-link-checker/v1` | Link Checker | Has `map-data?filename=` endpoint |
| `frontend-toolbox-plugin/v1` | Frontend Toolbox | Has `server-text-files` file-serving endpoint |
| `vueforms/v1` | Vue Forms | Has `get_cookie` introspection endpoint |
| `capture-monster/v1` | Capture Monster | Lead/form capture plugin |
| `nwra/v1` | NWRA Custom | Internal custom namespace |

---

### 2. AI Content Agent MCP Server (`content-agent/mcp`)

The namespace `content-agent/mcp` appears in the REST API namespace list. Attempting to access the endpoint returns a Cloudflare WAF 403, but its existence is disclosed via `/wp-json/`.

```
GET /wp-json/content-agent/mcp → 403 Forbidden (Cloudflare WAF)
```

The presence of an MCP (Model Context Protocol) server on a public-facing WordPress site is architecturally significant. MCP servers typically expose tools and resources to AI agents. If this endpoint were accessible, it could potentially expose internal site operations, content management capabilities, or admin-level WordPress actions to unauthorized parties.

---

### 3. File-Serving Endpoint with Non-Standard Auth (`server-text-files`)

**Route discovered:**
```
POST /wp-json/frontend-toolbox-plugin/v1/server-text-files/{file}
```
(where `{file}` matches `[a-z0-9.\-]+`)

This endpoint is intended to serve text files from the server filesystem. It uses a **non-standard token-based authentication** mechanism rather than WordPress's standard cookie+nonce or Application Password auth:

```
POST /wp-json/frontend-toolbox-plugin/v1/server-text-files/robots.txt
→ 401: {"code":"rest_forbidden","message":"Invalid or missing token."}
```

The custom `token` parameter is distinct from WordPress REST API nonces. The token format and generation mechanism are unknown. If the token can be predicted, brute-forced, or is shared across users, server files matching the regex pattern `[a-z0-9.\-]+` (e.g., `robots.txt`, `readme.html`, configuration files) could be read remotely.

---

### 4. Cookie Introspection Endpoint (`vueforms/get_cookie`)

**Route discovered:**
```
GET /wp-json/vueforms/v1/get_cookie?names={cookie_name}
```

This endpoint reads named cookies from the requesting client and returns their existence/value:

```
GET /wp-json/vueforms/v1/get_cookie?names=wordpress_logged_in
→ 200: {"wordpress_logged_in":{"exists":false,"cookieName":"wordpress_logged_in","cookieValue":null}}
```

**Security consideration:** If a stored XSS vulnerability exists on `northwestregisteredagent.com` (outside the current scope of confirmed findings), an attacker could use this endpoint to introspect the victim's cookies through JavaScript. However, as WordPress's `wordpress_logged_in_*` cookies are not marked HttpOnly in some configurations, direct `document.cookie` access may already be sufficient without this endpoint.

---

### 5. Link Checker Endpoint with Admin-Only File Access

```
GET /wp-json/fe-toolbox-link-checker/v1/map-data?filename={file}
→ 403: {"code":"rest_forbidden","message":"Insufficient permissions"}
```

This endpoint reads link map data files but requires admin authentication. Its existence (and the `filename` parameter that accepts arbitrary input) is disclosed to unauthenticated users. Potential for path traversal if the filename parameter is not properly sanitized server-side — though admin credentials would be required to test.

---

## Impact

1. **Plugin fingerprinting:** 19 custom/third-party plugins identified, enabling targeted vulnerability research against specific plugin versions
2. **Architecture disclosure:** Reveals NWRA operates a custom AI content agent with an MCP server on the marketing WordPress site
3. **Custom authentication scheme:** Non-standard token auth on `server-text-files` could have implementation flaws not present in WordPress's standard auth
4. **Attack surface mapping:** 272 REST API routes provide a comprehensive map of WordPress functionality for further targeted testing

---

## Proof of Concept

```bash
# Enumerate all namespaces and route count
curl "https://www.northwestregisteredagent.com/wp-json/" | jq '.namespaces'

# Confirm content-agent/mcp existence
curl "https://www.northwestregisteredagent.com/wp-json/" | jq '.namespaces | map(select(startswith("content-agent")))'

# Test cookie introspection
curl "https://www.northwestregisteredagent.com/wp-json/vueforms/v1/get_cookie?names=wordpress_logged_in"

# Confirm server-text-files non-standard auth
curl -X POST "https://www.northwestregisteredagent.com/wp-json/frontend-toolbox-plugin/v1/server-text-files/robots.txt"
```

---

## Remediation

1. **Restrict REST API namespace enumeration:** Add `remove_action('rest_api_init', 'create_initial_rest_routes');` or filter the `rest_endpoints` hook to remove namespace listings for internal plugins.
2. **Disable unauthenticated namespace discovery:** Use `rest_authentication_errors` filter to require authentication for `GET /wp-json/` root discovery on internal/custom namespaces.
3. **Review `server-text-files` token generation:** Ensure the custom token is cryptographically random, single-use, and cannot be brute-forced.
4. **Evaluate `content-agent/mcp` WAF rule:** Confirm the WAF rule is comprehensive and handles all HTTP methods, headers, and bypass attempts.

---

## References

- WordPress REST API Handbook: https://developer.wordpress.org/rest-api/
- MCP Protocol: https://modelcontextprotocol.io/
- CWE-200: https://cwe.mitre.org/data/definitions/200.html
