# rond.ir — Work Queue
# Format: [ ] item → [x] item\n    Result: <what was found>
# Agent picks the FIRST unchecked item, works it, marks done, commits, exits.

## Recon

[ ] Enumerate subdomains via certificate transparency (crt.sh)
[ ] Check all discovered hosts for CORS misconfiguration (Origin reflection + ACAC)
[ ] Enumerate HTTP security headers on all main domains
[ ] Check robots.txt and sitemap.xml on all main domains
[ ] Enumerate WordPress REST API routes if WP detected (/wp-json/)
[ ] Check for exposed .env, .git, /debug, /metrics, /health endpoints

## Authentication & Authorization

[ ] Map all unauthenticated API endpoints
[ ] Test for horizontal privilege escalation between test accounts
[ ] Check for auth bypass on admin/internal routes

## Application Logic

[ ] [ADD PROGRAM-SPECIFIC ITEMS HERE]

## Completed
