# Report 81: Four Undisclosed ONA Environments (dev/test/demo/sandbox) — CORS Wildcard with Credentials

**Date:** 2026-12-10  
**Severity:** Medium (CVSS 5.3)  
**Status:** New  
**Affects:** `dev.onlineaccount.net`, `test.onlineaccount.net`, `demo.onlineaccount.net`, `sandbox.onlineaccount.net`  
**Program:** Corporate Tools / NWRA — HackerOne (handle: `peytonnafziger`)

---

## Summary

Four undisclosed ONA instances (`dev`, `test`, `demo`, `sandbox` subdomains of `onlineaccount.net`) are publicly accessible and carry the same CORS wildcard misconfiguration as the production ONA instances. Each reflects any origin ending in `.onlineaccount.net` or `.corporatetools.com` with `Access-Control-Allow-Credentials: true`. The feature-flag endpoint (`/api/v1/features`) is unauthenticated on all four, and the v3 API is active.

If these environments hold any real user data (even seed data with real email addresses or test account information from production), the CORS misconfiguration enables cross-origin credential theft from any user browsing these environments.

---

## Discovery

Subdomain enumeration on `onlineaccount.net`. All four respond with HTTP 200 on `/api/v1/features` with the full ONA feature-flag payload (274 flags, identical to production).

```bash
for subdomain in dev test demo sandbox; do
  curl -s -o /dev/null -w "${subdomain}.onlineaccount.net => %{http_code}\n" \
    --cacert /root/.ccr/ca-bundle.crt \
    -H "X-HackerOne-Handle: peytonnafziger" \
    "https://${subdomain}.onlineaccount.net/api/v1/features"
done
```

```
dev.onlineaccount.net     => 200
test.onlineaccount.net    => 200
demo.onlineaccount.net    => 200
sandbox.onlineaccount.net => 200
```

---

## Proof of Concept

### CORS wildcard on all four instances (shown for `dev`; identical for `test`, `demo`, `sandbox`)

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://dev.onlineaccount.net/api/v3/client/payment_methods"
```

**Response (HTTP 401):**
```
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-credentials: true
```

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.corporatetools.com" \
  "https://dev.onlineaccount.net/api/v3/client/payment_methods"
```

**Response (HTTP 401):**
```
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-credentials: true
```

Confirmed on all four: `dev`, `test`, `demo`, `sandbox`.

---

## Endpoints Confirmed Active (unauthenticated)

| Endpoint | dev | test | demo | sandbox |
|---|---|---|---|---|
| `GET /api/v1/features` | 200 | 200 | 200 | 200 |
| `GET /api/v3/client/invoices/guest_find?id=X` | 404 ("Invoice not found") | ✓ | ✓ | ✓ |
| `POST /api/v3/client/invoices/guest_pay` | error (endpoint live) | ✓ | ✓ | ✓ |

---

## Impact

Non-production environments often contain:
- Seed data seeded from production exports
- Real employee test accounts
- Real customer PII used for end-to-end testing
- Payment method tokens or card metadata used in integration tests

If any real user data exists in these environments, the CORS wildcard exposes it to the same cross-origin credential theft attack as production instances.

Additionally, these subdomains increase the attack surface for the CORS wildcard: an attacker need only exploit the weakest host in the ONA ecosystem. The dev/test environments are likely to have fewer WAF rules and less monitoring than production.

---

## CVSS 3.1

**CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N**  
**Base Score: 6.5 (Medium)**

> Score based on the possibility that test/dev environments contain real data. If confirmed to hold only synthetic data, this would reduce to 4.3 (Medium).

---

## Complete CORS Wildcard Affected Instances (all reports combined)

| Instance | Brand | Report |
|---|---|---|
| `www.onlineaccount.net` | ONA | Report 60/63 |
| `accounts.onlineaccount.net` | ONA | Report 76 |
| `two.onlineaccount.net` | ONA (staging) | Report 78 |
| `quickpay.onlineaccount.net` | ONA QuickPay | Report 75 |
| `quickpay.corporatetools.com` | CT QuickPay | Report 75 |
| `quickpay.northwestregisteredagent.com` | NWRA QuickPay | Report 75 |
| `accounts.northwestregisteredagent.com` | NWRA portal | Report 80 |
| `dev.onlineaccount.net` | ONA dev | **This report** |
| `test.onlineaccount.net` | ONA test | **This report** |
| `demo.onlineaccount.net` | ONA demo | **This report** |
| `sandbox.onlineaccount.net` | ONA sandbox | **This report** |

**11 total affected ONA/QuickPay instances across all three brands.**

---

## Remediation

1. Restrict public access to dev/test/demo/sandbox environments (IP allowlist or VPN).
2. Ensure non-production environments never contain real user data.
3. Apply narrowly-scoped CORS policies on all ONA deployments (see reports 60, 63, 76, 78 for the system-wide remediation recommendation).
