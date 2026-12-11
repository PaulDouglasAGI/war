# Finding: Technology Stack Fingerprint & Initial Attack Surface Map
**Date:** 2026-12-11
**Queue Item:** Phase 1 — Fingerprint nextmovechesss.com
**Researcher:** PaulPaul

---

## Summary

nextmovechesss.com is a static Astro v7.3.5 site with a client-side Stockfish chess engine, served via Cloudflare CDN. The site has a limited server-side attack surface but exposes a referenced-but-undeployed backend API endpoint and a weakened Content-Security-Policy that would not prevent XSS execution.

---

## Tech Stack

| Component | Value | Source |
|-----------|-------|--------|
| Framework | Astro v7.3.5 | `<meta name="generator" content="Astro v7.3.5">` in HTML |
| UI Layer | React (islands architecture) | `/_astro/client.D92qSjCW.js` — React DOM bundle |
| Chess Logic | chess.js | Bundled in `ChessEngineTool.BnBC04yQ.js` |
| Chess Engine | Stockfish WASM + ASM.js fallback | `/stockfish.wasm.js` and `/stockfish/stockfish-19-asm.js` (200 OK) |
| CDN | Cloudflare | `server: cloudflare`, `cf-ray:` headers |
| Analytics | Google Analytics 4 | `G-SLL01KZXSM` in GTM |
| Fonts | Google Fonts (Geist/Geist Mono) | Link tag in HTML |
| Deployment | Static site (SSG), likely Cloudflare Pages or Vercel | Cloudflare headers, no server-side rendering |
| Languages | 8 locales: en, pt-br, es, fr, de, ja, tr, id, ko | Hreflang + sitemap |

---

## HTTP Response Headers

```
curl -sI --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  "https://nextmovechesss.com/"
```

```http
HTTP/2 200
server: cloudflare
content-type: text/html
cf-cache-status: HIT
strict-transport-security: max-age=31536000; includeSubDomains; preload
content-security-policy: default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' ...
permissions-policy: camera=(), microphone=(), geolocation=(), payment=()
referrer-policy: strict-origin-when-cross-origin
x-content-type-options: nosniff
x-frame-options: DENY
```

---

## Finding 1: CSP Weakness — `unsafe-inline` + `unsafe-eval` in script-src

**Severity:** Medium  
**CWE:** CWE-693 (Protection Mechanism Failure)

The Content-Security-Policy includes both `'unsafe-inline'` and `'unsafe-eval'` in `script-src`:

```
content-security-policy: default-src 'self'; 
  script-src 'self' 'unsafe-inline' 'unsafe-eval' 
  https://www.googletagmanager.com https://www.google-analytics.com;
  ...
  connect-src 'self' https://www.google-analytics.com ...;
```

**Impact:**
- `'unsafe-inline'` allows execution of any `<script>` tag or event handler (`onclick=`, etc.) injected via XSS
- `'unsafe-eval'` allows `eval()`, `Function()`, `setTimeout(string)` — required for dynamic code execution attacks
- Together, these directives make the CSP ineffective as an XSS mitigation
- If any reflected/stored XSS is found, the CSP will NOT stop payload execution
- Note: `connect-src` is still restrictive, limiting exfiltration paths to Google Analytics domains

**PoC — Verify the header yourself:**
```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  "https://nextmovechesss.com/" | grep -i content-security-policy
```

**Expected output (truncated):**
```
content-security-policy: default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' ...
```

**Remediation:**
- Remove `'unsafe-inline'` from `script-src` and migrate all inline scripts to separate `.js` files
- Remove `'unsafe-eval'` from `script-src` — Astro/React do not require eval in production builds
- Use nonce-based or hash-based CSP if inline scripts are unavoidable
- Reference: https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html

---

## Finding 2: Technology Version Disclosure — Astro v7.3.5

**Severity:** Informational / Low  
**CWE:** CWE-200 (Exposure of Sensitive Information)

The HTML source exposes the exact Astro framework version:

```bash
curl -s --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  "https://nextmovechesss.com/" | grep generator
```

**Output:**
```html
<meta name="generator" content="Astro v7.3.5">
```

**Impact:** An attacker can target known CVEs in Astro v7.3.5 specifically. If a vulnerability exists in that version, the attacker knows exactly which exploit to use.

**Remediation:** Remove the `generator` meta tag from Astro builds. Set `site.generator = false` in `astro.config.mjs`, or strip the tag post-build.

---

## Finding 3: Server-Side Engine API Endpoint Referenced But Not Deployed

**Severity:** Informational (potential Medium if deployed without auth/rate-limiting)  
**CWE:** CWE-284 (Improper Access Control)

The JavaScript bundle `ChessEngineTool.BnBC04yQ.js` contains a fallback to a server-side chess engine API:

**Exact code from `/_astro/ChessEngineTool.BnBC04yQ.js`:**
```javascript
console.warn(`Client-side Stockfish Worker unavailable, falling back to server API:`, e)
let e = await fetch(`/api/engine`, {
  method: `POST`,
  headers: {"Content-Type": `application/json`},
  body: JSON.stringify({fen: n, depth: 10, limit: s, includeWorst: i}),
  signal: r.signal
});
```

**Testing the endpoint:**
```bash
# GET request
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  -X GET \
  "https://nextmovechesss.com/api/engine"
# → HTTP/2 404

# POST request with valid FEN
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: PaulPaul" \
  -H "Content-Type: application/json" \
  -X POST \
  -d '{"fen":"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1","depth":10,"limit":3,"includeWorst":false}' \
  "https://nextmovechesss.com/api/engine"
# → HTTP/2 404
```

**Current state:** The endpoint returns 404 — not deployed. When/if deployed, this endpoint could be vulnerable to:
- **Resource exhaustion**: No rate limiting observed; `depth` and `limit` parameters accepted without server-side caps could allow expensive analysis requests
- **Injection**: If `fen` is passed directly to a Stockfish subprocess via shell, command injection is possible (though unlikely with well-implemented wrappers)
- **Unauthenticated access**: No authentication headers or tokens required by the client JS

**Remediation (for when deployed):**
- Cap `depth` at 15 and `limit` at 5 server-side regardless of client input
- Implement rate limiting (e.g., 10 requests/min per IP)
- Validate FEN strictly against the chess.js FEN parser before passing to Stockfish
- Do not pass `fen` directly to any shell command

---

## Full Site Map

Pages discovered via sitemap (English paths only):
```
/ (home)
/about/
/chess-next-move/
/contact/
/faq/
/how-it-works/
/learn/
/learn/chess-move-analyzer/
/learn/chess-opening-principles/
/learn/chess-tactics-guide/
/learn/how-chess-engines-work/
/learn/how-to-find-the-best-move-in-chess/
/privacy/
/terms/
/tool/
```

Replicated in 8 locales: de, es, fr, id, ja, ko, pt-br, tr

---

## Hidden Files Checked

| Path | Status |
|------|--------|
| /.env | 404 |
| /.git/HEAD | 404 |
| /.git/config | 404 |
| /admin | 404 |
| /api | 404 |
| /api/engine (GET) | 404 |
| /api/engine (POST) | 404 |
| /debug | 404 |
| /metrics | 404 |
| /health | 404 |
| /api-docs | 404 |
| /swagger | 404 |
| /openapi.json | 404 |
| /graphql | 404 |
| /wp-admin | 404 |
| /.well-known/security.txt | 404 |
| /stockfish.wasm.js | **200** |
| /stockfish/stockfish-19-asm.js | **200** |

---

## Attack Surface Summary

| Surface | Notes |
|---------|-------|
| Server-side API | Minimal — only `/api/engine` referenced (404 currently) |
| Authentication | None observed — no login/register flow |
| User input | Contact page (email copy only, no form) |
| File uploads | None |
| WebSockets | None |
| GraphQL | None |
| Chess engine | Runs client-side via WASM; server fallback not deployed |
| CSP | Weakened by unsafe-inline + unsafe-eval |

**Next phase:** Enumerate subdomains via certificate transparency, then check security headers on all discovered hosts.
