# Ghazanfar Bank — Testing Queue

## Status: ACTIVE

## Completed
- [x] Initial recon — tech stack fingerprint
- [x] DNS enumeration — Cloudflare (main), Oracle hosting (ebanking)
- [x] Main site API surface mapping (`/api/exchange-rates/`, `/api/health/`, `/api/account-deletion/`)
- [x] ebanking JS bundle analysis — 23 DiGX API endpoints identified
- [x] Oracle OBDX authentication flow analysis
- [x] SWIFT GPI endpoint auth bypass confirmation (CRITICAL)
- [x] Enumeration endpoint auth bypass discovery
- [x] Admin panel path enumeration
- [x] Version disclosure documentation (Oracle-HTTP-Server-11g)
- [x] CORS analysis on SWIFT GPI endpoint

## In Progress
- [ ] Additional main site JS chunk analysis (look for more unauthenticated endpoints)
- [ ] Test POST to SWIFT GPI with crafted UETR payloads
- [ ] Subdomain enumeration (certificate transparency)
- [ ] Check for exposed S3 buckets (s3.amazonaws.com in CSP)

## Pending
- [ ] ebanking login flow testing (once backend recovers)
- [ ] Session management testing (JSESSIONID cookie attributes)
- [ ] Additional custom zone cz/v1 endpoint discovery
