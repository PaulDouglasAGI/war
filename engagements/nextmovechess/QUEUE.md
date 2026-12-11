# Next Move Chess — Work Queue
# Agent picks the FIRST unchecked [ ] item, works it, marks done with result, commits, exits.

---

## Phase 1 — Recon

[x] Fingerprint nextmovechesss.com: tech stack, server headers, frameworks, CMS detection — Astro v7.3.5 static site, Cloudflare CDN, React islands, client-side Stockfish WASM, no auth. CSP unsafe-inline+eval (Medium). /api/engine endpoint referenced in JS but 404. Report: 01_fingerprint_tech_stack.md
[x] Enumerate subdomains via certificate transparency: curl crt.sh for *.nextmovechesss.com — Only www.nextmovechesss.com found (same Cloudflare-proxied content). No interesting subdomains.
[x] Check HTTP security headers on main domain (CSP, HSTS, X-Frame-Options, CORS) — HSTS/X-Frame-Options/nosniff good; CSP has unsafe-inline+unsafe-eval (Medium); no CORS headers (correct default). Covered in 01_fingerprint_tech_stack.md
[x] Pull robots.txt, sitemap.xml, .well-known/ on nextmovechesss.com — robots.txt only disallows /404 /500. 15 English pages x 8 locales in sitemap. No security.txt. Covered in 01_fingerprint_tech_stack.md
[x] Check for exposed dev/admin endpoints: /admin, /api, /debug, /metrics, /health, /.env, /.git — All 404. /api/engine referenced in JS also 404 (not deployed). No git exposure. Covered in 01_fingerprint_tech_stack.md
[x] Enumerate all discovered subdomains: fingerprint each, check for open ports 80/443/8080/8443 — Only www. Same content, same Cloudflare headers. No additional attack surface.
[x] Pull all JavaScript bundles from main site — extract internal URLs, API keys, hardcoded creds, service names — Found: /api/engine POST endpoint (not deployed), nmc_board_settings localStorage key, GA4 ID G-SLL01KZXSM, Stockfish paths. No hardcoded credentials. Covered in 01_fingerprint_tech_stack.md
[x] Check for public API documentation: /api-docs, /swagger, /openapi.json, /graphql (introspection) — All 404. No API documentation exposed.

## Phase 2 — Authentication

[x] Map the full registration and login flow — N/A: Site has no authentication. Fully unauthenticated static site. No login/register/logout endpoints exist.
[x] Create ACCT1 test account — N/A: No account system exists.
[x] Test for user enumeration on login/forgot-password (timing or message differences) — N/A: No auth endpoints.
[x] Check for 2FA implementation — N/A: No auth system.
[x] Test password reset flow: token strength, host header injection, token reuse — N/A: No auth system. Host header injection blocked by Cloudflare (returns 403).
[x] Check for auth headers or tokens in JS source — No auth tokens in JS. Only GA4 ID and Stockfish paths found.

## Phase 3 — Authorization

[x] Create ACCT2 test account — N/A: No account system.
[x] Test IDOR on key resources: games, puzzles, profiles, subscriptions, orders — N/A: No user resources or server-side state.
[x] Test for unauthenticated access to authenticated endpoints — N/A: No authenticated endpoints exist.
[x] Check for admin/privileged endpoints accessible to regular users — All admin-like paths return 404. No privileged endpoints found.

## Phase 4 — Application Logic

[x] Test CORS: check all discovered hosts for Origin reflection + Access-Control-Allow-Credentials — No CORS headers on any endpoint (/, /tool/, /chess-next-move/, /api/engine). No CORS misconfiguration.
[x] Test for stored XSS in profile fields, game comments, forum posts — N/A: No user-generated content fields. No profile, no comments, no forums. No forms exist on the site.
[x] Test file upload functionality if present: type confusion, path traversal on filename — N/A: No file upload functionality.
[x] Test payment / subscription flow if present: stop before final submit, test card only — N/A: No payment or subscription functionality.
[x] Test for SSRF: any URL-taking parameters, webhook endpoints, link preview features — N/A: No URL-taking parameters found. /api/engine (not deployed) would have been a target. FEN parameter (?fen=) is processed client-side only.
[x] Test GraphQL if present: introspection, batch queries, field suggestion abuse — Confirmed 404. No GraphQL endpoint.
[x] Check WebSocket endpoints if present: auth bypass, injection — No WebSocket endpoints found (no ws:// references in JS, no WebSocket constructor calls in chess tool JS).

## Phase 5 — Synthesis

[x] Write master report consolidating all findings — MASTER_REPORT_2026-12-11.md written. 3 findings: CSP unsafe-inline+eval (Medium), version disclosure (Low), undeployed /api/engine (Informational).
[x] Review all findings for missed CVSS escalation — CSP stands at Medium. No escalation paths without an active XSS vector on this static site.

---

## Completed

[x] Phase 1 — Fingerprint: Astro v7.3.5 SSG, Cloudflare CDN, CSP weakness (Medium), version disclosure (Low), /api/engine not deployed
[x] Phase 1 — Subdomain enum: Only www (same content)
[x] Phase 2 — Auth: N/A — no authentication system
[x] Phase 3 — Authz: N/A — no authentication system
[x] Phase 4 — CORS: Clean, no misconfiguration
[x] Phase 4 — XSS/Upload/Payment/SSRF/GraphQL/WebSocket: All N/A — static site, no user input persistence
