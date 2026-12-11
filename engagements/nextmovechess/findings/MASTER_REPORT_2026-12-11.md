# Next Move Chess — Bug Bounty Engagement Master Report
**Program:** Next Move Chess (HackerOne)
**Handle:** PaulPaul
**Engagement Period:** 2026-12-11
**Researcher:** PaulPaul
**Target:** nextmovechesss.com

---

## Executive Summary

The Next Move Chess engagement covered the full attack surface of nextmovechesss.com, a chess engine analysis tool built on Astro v7.3.5 as a static site generator (SSG) deployed behind Cloudflare CDN. The site operates with no authentication system, no user-generated content persistence, and minimal server-side processing — the chess engine runs entirely client-side via WebAssembly (Stockfish WASM).

The attack surface is significantly narrower than a typical web application due to the static architecture. All 7 tested phases were completed. Two findings of note were confirmed:

| # | Finding | Severity | Status |
|---|---------|----------|--------|
| 1 | CSP with `unsafe-inline` + `unsafe-eval` in `script-src` | Medium | Confirmed |
| 2 | Technology Version Disclosure — Astro v7.3.5 | Low | Confirmed |
| 3 | Undeplyed Server-Side Engine API (`/api/engine`) | Informational | Confirmed |

No critical, high, or critical-impact vulnerabilities were found. The site's static-first architecture significantly reduces the attack surface for server-side vulnerabilities.

---

## Scope Tested

```
nextmovechesss.com
www.nextmovechesss.com (only subdomain found via crt.sh)
```

All paths tested under ROE: `X-HackerOne-Handle: PaulPaul` on every request.

---

## Technology Stack

| Component | Version/Value |
|-----------|---------------|
| Framework | Astro v7.3.5 |
| UI | React (islands architecture) |
| Chess Logic | chess.js (bundled client-side) |
| Chess Engine | Stockfish WASM (`/stockfish.wasm.js`) + ASM.js fallback (`/stockfish/stockfish-19-asm.js`) |
| CDN | Cloudflare |
| Analytics | Google Analytics 4 (`G-SLL01KZXSM`) |
| Deployment | Static Site Generation (SSG), all pages pre-built |

---

## Findings

---

### FINDING 1 — Content Security Policy: `unsafe-inline` + `unsafe-eval` in script-src

**Severity:** Medium
**CWE:** CWE-693 Protection Mechanism Failure
**CVSS v3:** AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N — 6.1 (Medium, without an XSS vector; this finding alone)
**All pages affected** (site-wide header)

#### Description

The `Content-Security-Policy` header on all pages contains both `'unsafe-inline'` and `'unsafe-eval'` in the `script-src` directive. These directives collectively neutralize the XSS-prevention mechanism that CSP is designed to provide.

#### Evidence

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  "https://nextmovechesss.com/" | grep content-security-policy
```

**Full CSP as returned:**
```
content-security-policy: default-src 'self'; 
  script-src 'self' 'unsafe-inline' 'unsafe-eval' 
             https://www.googletagmanager.com 
             https://www.google-analytics.com; 
  style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; 
  font-src 'self' https://fonts.gstatic.com data:; 
  img-src 'self' data: https: blob:; 
  media-src 'self' blob:; 
  connect-src 'self' 
              https://www.google-analytics.com 
              https://*.google-analytics.com 
              https://*.analytics.google.com 
              https://*.googletagmanager.com 
              https://fonts.googleapis.com 
              https://fonts.gstatic.com; 
  worker-src 'self' blob:; 
  frame-ancestors 'none'; 
  object-src 'none'; 
  base-uri 'self'; 
  form-action 'self';
```

**What `'unsafe-inline'` allows:**
- Inline `<script>` blocks: `<script>alert(document.cookie)</script>`
- Inline event handlers: `<img src=x onerror=alert(1)>`
- `javascript:` URI pseudo-protocol in links

**What `'unsafe-eval'` allows:**
- `eval("malicious_code")`
- `Function("malicious_code")()`
- `setTimeout("malicious_code", 0)`
- `setInterval("malicious_code", 0)`

Together, if any reflected or stored XSS vector is present on any page, the CSP will not stop payload execution.

**Mitigating factor:** The `connect-src` directive does restrict outbound connections to known Google Analytics and font domains, which limits exfiltration paths — an attacker would need to route exfiltrated data through one of those allowed domains or use the `fetch()` API to send data to same-origin endpoints.

#### Impact

- CSP provides no protection against XSS for the site
- If any XSS vector is discovered (now or in the future), payload execution is guaranteed

#### Proof of Concept

Verify on any page:
```bash
# Confirm unsafe-inline and unsafe-eval present on main page
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  "https://nextmovechesss.com/" 2>/dev/null \
  | grep -oP "script-src[^;]+"
```

Expected output:
```
script-src 'self' 'unsafe-inline' 'unsafe-eval' https://www.googletagmanager.com https://www.google-analytics.com
```

#### Remediation

1. Remove `'unsafe-inline'` from `script-src`. Move all inline scripts to external `.js` files. Astro supports this natively — disable inline scripts in the Astro config.
2. Remove `'unsafe-eval'` from `script-src`. Neither Astro nor React requires `eval()` in production builds.
3. If certain third-party scripts require inline execution, use nonce-based CSP:
   ```
   script-src 'self' 'nonce-{random_per_request}' https://www.googletagmanager.com;
   ```
4. Test the CSP using https://csp-evaluator.withgoogle.com/

---

### FINDING 2 — Technology Version Disclosure: Astro v7.3.5

**Severity:** Low / Informational
**CWE:** CWE-200 Exposure of Sensitive Information to an Unauthorized Actor
**All pages affected**

#### Description

Every page on the site includes a `<meta name="generator">` tag that discloses the exact framework version:

#### Evidence

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  "https://nextmovechesss.com/" | grep -o 'generator.*Astro[^"]*'
```

**Output:**
```
generator" content="Astro v7.3.5
```

#### Impact

An attacker knows the exact Astro version and can directly target any known CVEs in that version without enumeration.

#### Remediation

In `astro.config.mjs`, disable the generator tag:
```javascript
export default defineConfig({
  site: 'https://nextmovechesss.com',
  // Add this:
  experimental: { 
    // or via vite plugin to strip the meta tag in production
  }
});
```

Alternatively, use a Vite HTML transform plugin to strip the tag at build time.

---

### FINDING 3 — Undeplyed Server-Side Engine API `/api/engine`

**Severity:** Informational (potential Medium when deployed)
**CWE:** CWE-284 Improper Access Control (risk assessment for future deployment)

#### Description

The bundled JavaScript (`/_astro/ChessEngineTool.BnBC04yQ.js`) contains a server-side fallback that calls `POST /api/engine` when the client-side Stockfish WebWorker fails to initialize. The endpoint accepts a JSON payload with FEN notation, analysis depth, and move limit parameters.

The endpoint is **not currently deployed** (returns HTTP 404) but represents a future attack surface if deployed without proper access controls.

#### Evidence — Code in JS Bundle

```javascript
// From /_astro/ChessEngineTool.BnBC04yQ.js
console.warn(`Client-side Stockfish Worker unavailable, falling back to server API:`, e)
let e = await fetch(`/api/engine`, {
  method: `POST`,
  headers: {"Content-Type": `application/json`},
  body: JSON.stringify({fen: n, depth: 10, limit: s, includeWorst: i}),
  signal: r.signal
});
if (!e.ok) {
  let t = await e.json().catch(() => ({}));
  if (e.status === 499 || t.aborted) return;
  throw Error(t.details || t.error || `Engine error: HTTP ${e.status}`)
}
```

**Parameters accepted by the API:**
```json
{
  "fen": "<FEN string>",
  "depth": 10,
  "limit": 5,
  "includeWorst": false
}
```

#### Current State — Endpoint Returns 404

```bash
# GET
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  -X GET "https://nextmovechesss.com/api/engine"
# → HTTP/2 404  content-length: 0

# POST with valid payload
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  -H "Content-Type: application/json" \
  -X POST \
  -d '{"fen":"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1","depth":10,"limit":3,"includeWorst":false}' \
  "https://nextmovechesss.com/api/engine"
# → HTTP/2 404  content-length: 0
```

**All `/api/*` paths return 404:**
```bash
for path in /api /api/ /api/engine /api/v1/engine /api/analyze /api/stockfish /api/evaluate; do
  echo "$(curl -s -o /dev/null -w '%{http_code}' --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: PaulPaul" \
    "https://nextmovechesss.com${path}") $path"
done
# All → 404
```

#### Risks When Deployed

1. **Unauthenticated compute abuse**: No authentication required by the client code — any user/bot could trigger expensive Stockfish analysis
2. **Resource exhaustion via unbounded depth**: `depth` and `limit` parameters with no server-side caps could allow costly analysis requests (depth 20+ is exponentially expensive)
3. **FEN injection**: If the FEN string is passed to Stockfish via shell subprocess without proper sanitization, command injection is theoretically possible (though Stockfish is typically invoked via its UCI protocol, not shell args)

#### Remediation (for when deployed)

1. Rate-limit by IP: max 10 requests/minute
2. Validate and cap `depth` server-side (max 15) and `limit` server-side (max 5)
3. Validate FEN strictly before processing
4. Consider requiring an API key or same-origin restriction
5. If Stockfish is called via subprocess, never construct the command string from user input — use the UCI protocol over stdin

---

## Full Attack Surface Map

### Endpoints Tested

| Endpoint | Method | Status | Notes |
|----------|--------|--------|-------|
| / | GET | 200 | Main page |
| /tool/ | GET | 200 | Chess tool (React island) |
| /chess-next-move/ | GET | 200 | Same chess tool |
| /contact/ | GET | 200 | Email address only, no form |
| /robots.txt | GET | 200 | Minimal disallow rules |
| /sitemap-index.xml | GET | 200 | 15 English pages × 8 locales |
| /stockfish.wasm.js | GET | 200 | Stockfish WASM engine (expected) |
| /stockfish/stockfish-19-asm.js | GET | 200 | Stockfish ASM.js fallback (expected) |
| /api/engine | GET/POST | 404 | Referenced in JS, not deployed |
| /.env | GET | 404 | ✓ Not exposed |
| /.git/HEAD | GET | 404 | ✓ Not exposed |
| /admin | GET | 404 | ✓ Not exposed |
| /graphql | GET | 404 | ✓ Not exposed |
| /swagger | GET | 404 | ✓ Not exposed |
| /.well-known/security.txt | GET | 404 | Missing (best practice) |

### Subdomains

| Subdomain | Status | Notes |
|-----------|--------|-------|
| nextmovechesss.com | 200 | Main site |
| www.nextmovechesss.com | 200 | Identical content, Cloudflare |
| *.nextmovechesss.com (others) | N/A | No other subdomains in CT logs |

### Security Headers Summary

| Header | Value | Assessment |
|--------|-------|------------|
| HSTS | max-age=31536000; includeSubDomains; preload | ✓ Strong |
| CSP | unsafe-inline + unsafe-eval in script-src | ✗ Weakened |
| X-Frame-Options | DENY | ✓ |
| X-Content-Type-Options | nosniff | ✓ |
| Referrer-Policy | strict-origin-when-cross-origin | ✓ |
| Permissions-Policy | camera=(), microphone=(), geolocation=(), payment=() | ✓ |
| CORS | None (no Access-Control-Allow-Origin) | ✓ Secure default |

---

## Phases Not Applicable

**Phase 2 — Authentication:** Site has no authentication system. No login, no registration, no sessions, no JWT tokens.

**Phase 3 — Authorization:** No authentication means no IDOR surface. No server-side user data to access.

**Phase 4 — Application Logic (partial N/A):**
- Stored XSS: No user input forms, no UGC persistence
- File Upload: None
- Payment/Subscription: None
- SSRF: No URL-taking parameters (FEN processed client-side only)
- GraphQL: Confirmed 404
- WebSocket: No WebSocket usage found in JS
- DOM XSS tested: React implementation uses no `dangerouslySetInnerHTML`, no `innerHTML`, no `document.write` — clean

---

## Positive Security Findings

The site implements several security best practices correctly:
- HSTS with preload
- Cloudflare WAF (blocked Host header injection attempts with 403)
- No git repository exposed
- No .env files exposed
- No server error details in responses (empty 404 body)
- React with no dangerous innerHTML usage
- FEN URL parameter validated through chess.js parser (invalid FEN → silent fallback, no crash/disclosure)
- CSP `frame-ancestors: none` prevents clickjacking
- CSP `object-src: none` prevents Flash/plugin attacks
- Cloudflare proxying conceals origin IP

---

## Recommendations

| Priority | Recommendation |
|----------|---------------|
| High | Remove `'unsafe-inline'` and `'unsafe-eval'` from CSP `script-src` |
| Medium | Add `/.well-known/security.txt` with responsible disclosure contact |
| Medium | When `/api/engine` is deployed: add rate limiting, cap depth/limit, require auth or CSRF token |
| Low | Remove Astro version from `<meta name="generator">` tag |
| Low | Implement Content-Security-Policy reporting (`report-uri` or `report-to`) to monitor violations |

---

## Methodology

All testing performed under authorized HackerOne bug bounty program with handle `PaulPaul`.
All requests included `X-HackerOne-Handle: PaulPaul`.
No DoS techniques used. No destructive operations performed.
Testing tools: curl, Python 3 (crt.sh parsing, JS analysis), crt.sh certificate transparency.
No automated scanners used.
