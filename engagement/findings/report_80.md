# Report 80: Undisclosed ONA Instance on `accounts.northwestregisteredagent.com` — CORS Wildcard with Credentials

**Date:** 2026-12-10  
**Severity:** Medium (CVSS 5.3)  
**Status:** New  
**Affects:** `accounts.northwestregisteredagent.com`  
**Program:** Corporate Tools / NWRA — HackerOne (handle: `peytonnafziger`)

---

## Summary

`accounts.northwestregisteredagent.com` is an undisclosed customer portal for Northwest Registered Agent users. It runs the same ONA v3 Rails API as `www.onlineaccount.net` and carries the same system-wide CORS wildcard misconfiguration: any origin whose hostname ends with `.onlineaccount.net` or `.corporatetools.com` is reflected in `Access-Control-Allow-Origin` with `Access-Control-Allow-Credentials: true`.

This subdomain is not referenced in any public HackerOne scope listing or marketing material. Because it serves real NWRA customer sessions, the CORS wildcard here directly exposes NWRA account holders' authenticated API access to any attacker who controls a subdomain of `onlineaccount.net` or `corporatetools.com`.

---

## Discovery

Discovered by bruteforcing common subdomain prefixes (`accounts`, `app`, `portal`, `api`, etc.) on `northwestregisteredagent.com` and checking each for the ONA feature-flag endpoint `/api/v1/features` (HTTP 200 without authentication). The site at the root path serves the same CT frontend SPA (identical HTML structure to `www.onlineaccount.net`), confirming it is a production ONA instance.

---

## Proof of Concept

### 1. Confirm domain is an ONA instance

```
GET /api/v1/features HTTP/1.1
Host: accounts.northwestregisteredagent.com
X-HackerOne-Handle: peytonnafziger
```

**Response (HTTP 200):** 274 feature flags (identical JSON to `www.onlineaccount.net`)

### 2. CORS wildcard — `onlineaccount.net` suffix accepted with credentials

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://accounts.northwestregisteredagent.com/api/v3/client/payment_methods"
```

**Response headers (HTTP 401 — authenticated endpoint, auth error normal):**
```
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-credentials: true
```

### 3. CORS wildcard — `corporatetools.com` suffix accepted with credentials

```bash
curl -si --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.corporatetools.com" \
  "https://accounts.northwestregisteredagent.com/api/v3/client/payment_methods"
```

**Response headers:**
```
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-credentials: true
```

### 4. NWRA-origin suffixes are NOT reflected (no cross-brand amplification)

```bash
curl -si -H "Origin: https://evil.northwestregisteredagent.com" \
  "https://accounts.northwestregisteredagent.com/api/v3/client/payment_methods"
# → HTTP 401, no access-control-allow-origin header
```

---

## Impact

An attacker who compromises any subdomain of `onlineaccount.net` or `corporatetools.com` (or who registers a subdomain such as `evil.onlineaccount.net` via subdomain takeover / dangling CNAME) can:

1. Host a malicious page at `https://evil.onlineaccount.net/steal.html`
2. Lure an authenticated NWRA user to that page (phishing, ad, link)
3. Issue authenticated cross-origin API requests to `accounts.northwestregisteredagent.com` with the victim's browser cookies
4. Read the response body (permitted by the wildcard CORS policy)
5. Exfiltrate: account data, company filings, payment method summaries, compliance events, documents, and any other data the authenticated ONA v3 API exposes

This extends the CORS wildcard impact (originally documented in reports 60, 63, 76, 78 for `onlineaccount.net` instances) to the NWRA brand's customer base. The NWRA portal is the primary interface for clients of a registered-agent business — it holds business-formation documents, compliance deadlines, and billing information.

---

## Root Cause

The ONA API's CORS middleware performs a **suffix match** on the `Origin` header:

```ruby
# (inferred from behavior across all ONA instances)
if origin.end_with?(".onlineaccount.net") || origin.end_with?(".corporatetools.com")
  response.headers["Access-Control-Allow-Origin"] = origin
  response.headers["Access-Control-Allow-Credentials"] = "true"
end
```

This policy is applied globally across all ONA deployments, including undisclosed instances and cross-brand portals.

---

## Affected Endpoints

All authenticated endpoints on `accounts.northwestregisteredagent.com/api/v3/client/*` are exposed. Confirmed:

| Endpoint | HTTP (no auth) | CORS status |
|---|---|---|
| `/api/v3/client/payment_methods` | 401 | CORS wildcard reflected |
| `/api/v3/client/invoices/guest_find` | 404 | Guest endpoint, no CORS needed |
| `/api/v1/features` | 200 | Public, 274 flags exposed |

---

## Remediation

1. Remove `accounts.northwestregisteredagent.com` from the global ONA CORS allowlist, or restrict CORS to only the specific origins that legitimately embed this portal.
2. Apply CORS only to explicitly allowlisted origins, not via suffix matching.
3. Conduct a full audit to enumerate all ONA deployments; ensure each has a narrowly-scoped CORS policy appropriate to its brand and user base.
4. See the system-wide remediation recommendation in reports 60, 63, 76, 78.

---

## CVSS 3.1

**CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N**  
**Base Score: 6.5 (Medium)**

> UI:R because a user must visit an attacker-controlled page. The score is higher than other CORS-wildcard reports here because this instance is a cross-brand portal (NWRA users) rather than a secondary ONA instance.
