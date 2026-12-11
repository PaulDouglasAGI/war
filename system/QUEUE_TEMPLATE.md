# {PROGRAM_NAME} — Work Queue
# Agent picks the FIRST unchecked [ ] item, works it, marks done with result, commits, exits.
# Keep items specific and completable in a single session fire (< 20 tool calls).

---

## Phase 1 — Recon

[ ] Enumerate subdomains: check crt.sh for *.{domain1} and *.{domain2}
[ ] Port scan discovered subdomains: check for non-standard HTTP ports
[ ] Check CORS on all discovered hosts: test Origin reflection + ACAC header
[ ] Enumerate HTTP security headers on main domains (CSP, HSTS, X-Frame-Options)
[ ] Check robots.txt, sitemap.xml, .well-known/ on all main domains
[ ] Enumerate WP REST API if WordPress detected: GET /wp-json/
[ ] Check for exposed dev endpoints: /debug, /metrics, /health, /env, /.env, /.git
[ ] Pull JavaScript bundles and extract: internal URLs, API keys, hardcoded credentials, internal service names

## Phase 2 — Authentication

[ ] Map unauthenticated API endpoints: document all routes returning 200 without auth
[ ] Test for guest/anonymous escalation: can unauthenticated callers access user data?
[ ] Test OTP/2FA bypass: check legacy auth endpoints that may skip second factor
[ ] Test password reset flow: check for token leakage, host header injection, weak tokens
[ ] Check for auth headers in JS source: Keycloak realm/client config, OAuth client IDs

## Phase 3 — Authorization

[ ] Test horizontal privilege escalation: ACCT2 reading ACCT1 resources via IDs
[ ] Test IDOR on key resources: invoices, filings, documents, orders
[ ] Test admin endpoint access: /admin/*, /api/admin/*, /api/v*/admin/*
[ ] Check for missing object-level auth on bulk/list endpoints

## Phase 4 — Injection / Logic

[ ] Test CORS-chained credential theft: build PoC for highest-impact CORS finding
[ ] Test stored XSS vectors: comment fields, profile fields, file names (FLAG — do not trigger unsupervised)
[ ] Test SSRF candidates: URL parameters, webhook endpoints, file fetch endpoints
[ ] Test SQLi on search/filter parameters
[ ] Check file upload endpoints: type confusion, path traversal on filename

## Phase 5 — Cleanup / Master Report

[ ] Write master report consolidating all findings
[ ] Review all findings for missed CVSS escalation opportunities
[ ] Check for duplicate/overlapping findings to consolidate

---

## Completed

(Items move here as [x] when done)
