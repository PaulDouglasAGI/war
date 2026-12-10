# Report 75: Undisclosed QuickPay Subdomain Family — Keycloak Bypass and CORS Wildcard

**Program:** NW Registered Agent / Corporate Tools (HackerOne)
**Asset:** quickpay.corporatetools.com, quickpay.onlineaccount.net, quickpay.northwestregisteredagent.com
**Severity:** Medium
**CVSS Score:** 5.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)
**Status:** New
**Related:** Reports 60, 63, 74 (CORS wildcard — same underlying misconfiguration extended to new subdomains)

---

## Summary

Three live QuickPay subdomains exist across all in-scope brands and are not disclosed in public documentation, security.txt, or the program scope. The CT frontend JavaScript source explicitly confirms that these subdomains skip Keycloak authentication entirely ("Quickpay guest pay detected, skipping Keycloak"). All three share the CORS wildcard misconfiguration from Reports 60/63, expanding the credentialed cross-origin request attack surface to these subdomains as well.

---

## Affected Endpoints

```
https://quickpay.corporatetools.com/      → HTTP 200
https://quickpay.onlineaccount.net/       → HTTP 200
https://quickpay.northwestregisteredagent.com/ → HTTP 200
```

---

## Vulnerability Details

### 1. Keycloak Authentication Bypass (by Design, Undisclosed Surface)

The CT frontend JS at `ct-frontend.corporatetools.com/builds/2.56.109/.../assets/index-mZQd5A4c.js` contains:

```javascript
const Qe = xs(window.location);  // xs() = starts with "quickpay."
// ...
Qe
  ? (console.info("Quickpay guest pay detected, skipping Keycloak"), D = false)
  : ...
```

When the hostname starts with `quickpay.`, Keycloak initialization is entirely skipped (`D = false` = KC disabled). The application loads in an unauthenticated guest payment mode.

This is intentional for the guest payment use case. However, the existence of these three live subdomains is undisclosed, expanding the unauthenticated attack surface of the platform.

### 2. CORS Wildcard on QuickPay Subdomains

All three QuickPay subdomains reflect any origin ending in `.corporatetools.com` or `.onlineaccount.net` with `Access-Control-Allow-Credentials: true`.

**Proof (quickpay.onlineaccount.net):**

```bash
# Origin ending in .corporatetools.com → reflected with credentials
curl -si \
  --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.corporatetools.com" \
  "https://quickpay.onlineaccount.net/api/v3/health"
```

**Response:**
```
HTTP/2 200
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-methods: GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS
access-control-allow-credentials: true
```

```bash
# Origin ending in .onlineaccount.net → also reflected with credentials
curl -si \
  --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://quickpay.onlineaccount.net/api/v3/health"
```

**Response:**
```
HTTP/2 200
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-methods: GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS
access-control-allow-credentials: true
```

### 3. Unauthenticated Guest API Endpoints

The following endpoints respond without authentication on quickpay subdomains:

```bash
# Returns 422 (not 401) — no auth required
GET /api/v3/client/invoices/guest_find_many?token=TOKEN

# Returns 200 — no auth required
GET /api/v3/client/order_items/guest_find_compliance_filings

# Returns 200 — full feature flag disclosure without auth
GET /api/v1/features
GET /api/v1/features/all
```

---

## Discovery Method

Discovered via reverse engineering the CT frontend entry point JS bundle (`ct-frontend.corporatetools.com`, build 2.56.109), which contains:

```javascript
function xs({hostname:t="",hash:e=""}={}) {
  return t.startsWith("quickpay.") && Os.test(e)  // Os = /^#\/guest-pay/
}
const Qe = xs(window.location);
// ...
Ks = /^#\/cancel-compliance\/[^/?#]+$/;
function Ms({hostname, hash}) {
  if (!hostname.startsWith("quickpay.") || !Ks.test(hash)) return null;
  const n = hostname.slice(9);  // strips "quickpay."
  return Object.values(oe).includes(n)
    ? `https://accounts.${n}/${hash}`
    : null;
}
```

The cancel-compliance redirect logic also reveals `accounts.onlineaccount.net` and `accounts.northwestregisteredagent.com` subdomains (covered in Report 76).

---

## Impact

1. **Expanded CORS attack surface**: An attacker who registers any subdomain-like domain ending in `.corporatetools.com` cannot directly exploit this (suffix match, not substring), but XSS on any legitimate `*.corporatetools.com` or `*.onlineaccount.net` subdomain can make credentialed cross-origin requests to all QuickPay instances.

2. **Undisclosed attack surface**: Three live subdomains serve the ONA SPA in an unauthenticated mode, increasing the total attack surface of the platform without being disclosed.

3. **Feature flag disclosure**: `/api/v1/features` returns 274 feature flags with internal infrastructure details without any authentication on the QuickPay subdomains, the same as reported in Report 71.

---

## Suggested Fix

1. Add all `quickpay.*` subdomains to the program's scope disclosure and security.txt.
2. Apply the same CORS fix as recommended in Reports 60/63: validate that origin is an exact allowlisted value, not a suffix match.
3. Evaluate whether the QuickPay subdomains need access to all ONA API endpoints, or if a scope-restricted configuration is appropriate.

---

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **5.3 (Medium)**

Combined with an XSS on any `*.corporatetools.com` subdomain, this enables credentialed cross-origin requests (high impact chain — see Reports 60, 63).
