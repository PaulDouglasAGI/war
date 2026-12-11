# Next Move Chess — Work Queue
# Agent picks the FIRST unchecked [ ] item, works it, marks done with result, commits, exits.

---

## Phase 1 — Recon

[x] Fingerprint nextmovechesss.com: tech stack, server headers, frameworks, CMS detection — Astro v7.3.5 static site, Cloudflare CDN, React islands, client-side Stockfish WASM, no auth. CSP unsafe-inline+eval (Medium). /api/engine endpoint referenced in JS but 404. Report: 01_fingerprint_tech_stack.md
[ ] Enumerate subdomains via certificate transparency: curl crt.sh for *.nextmovechesss.com
[ ] Check HTTP security headers on main domain (CSP, HSTS, X-Frame-Options, CORS)
[ ] Pull robots.txt, sitemap.xml, .well-known/ on nextmovechesss.com
[ ] Check for exposed dev/admin endpoints: /admin, /api, /debug, /metrics, /health, /.env, /.git
[ ] Enumerate all discovered subdomains: fingerprint each, check for open ports 80/443/8080/8443
[ ] Pull all JavaScript bundles from main site — extract internal URLs, API keys, hardcoded creds, service names
[ ] Check for public API documentation: /api-docs, /swagger, /openapi.json, /graphql (introspection)

## Phase 2 — Authentication

[ ] Map the full registration and login flow — document all endpoints, tokens, session handling
[ ] Create ACCT1 test account — document all IDs returned
[ ] Test for user enumeration on login/forgot-password (timing or message differences)
[ ] Check for 2FA implementation — is it enforced, is it bypassable?
[ ] Test password reset flow: token strength, host header injection, token reuse
[ ] Check for auth headers or tokens in JS source

## Phase 3 — Authorization

[ ] Create ACCT2 test account — test horizontal privilege escalation between accounts
[ ] Test IDOR on key resources: games, puzzles, profiles, subscriptions, orders
[ ] Test for unauthenticated access to authenticated endpoints
[ ] Check for admin/privileged endpoints accessible to regular users

## Phase 4 — Application Logic

[ ] Test CORS: check all discovered hosts for Origin reflection + Access-Control-Allow-Credentials
[ ] Test for stored XSS in profile fields, game comments, forum posts — FLAG ONLY, do not trigger unsupervised
[ ] Test file upload functionality if present: type confusion, path traversal on filename
[ ] Test payment / subscription flow if present: stop before final submit, test card only
[ ] Test for SSRF: any URL-taking parameters, webhook endpoints, link preview features
[ ] Test GraphQL if present: introspection, batch queries, field suggestion abuse
[ ] Check WebSocket endpoints if present: auth bypass, injection

## Phase 5 — Synthesis

[ ] Write master report consolidating all findings
[ ] Review all findings for missed CVSS escalation

---

## Completed

(Items move here as [x] when done — include one-line result)
