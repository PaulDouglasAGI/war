# Report 76: Undisclosed `accounts.onlineaccount.net` Subdomain with CORS Wildcard

**Program:** NW Registered Agent / Corporate Tools (HackerOne)
**Asset:** accounts.onlineaccount.net
**Severity:** Medium
**CVSS Score:** 5.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)
**Status:** New
**Related:** Reports 60, 63, 75 (CORS wildcard — same underlying misconfiguration; new subdomain discovered via JS source analysis)

---

## Summary

A live ONA (Online Account) application instance exists at `accounts.onlineaccount.net`. This subdomain is not disclosed in security.txt, public documentation, or the HackerOne program scope. The instance is accessible from the public internet, serves the full ONA SPA, and shares the same CORS wildcard misconfiguration from Reports 60/63 — reflecting any origin ending in `.corporatetools.com` or `.onlineaccount.net` with `Access-Control-Allow-Credentials: true`.

---

## Discovery Method

Discovered by reverse engineering the CT frontend JS bundle (build 2.56.109). The entry point file contains a cancel-compliance redirect function:

```javascript
function Ms({hostname, hash}) {
  if (!hostname.startsWith("quickpay.") || !Ks.test(hash)) return null;
  const n = hostname.slice(9);  // strips "quickpay."
  // oe = domain allowlist (corporatetools.com, onlineaccount.net, northwestregisteredagent.com)
  return Object.values(oe).includes(n)
    ? `https://accounts.${n}/${hash}`
    : null;
}
```

This reveals that `quickpay.onlineaccount.net/#/cancel-compliance/TOKEN` redirects to `accounts.onlineaccount.net/#/cancel-compliance/TOKEN`, confirming `accounts.onlineaccount.net` is a live ONA instance.

---

## Proof of Existence

```bash
curl -sI \
  --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  "https://accounts.onlineaccount.net/"
```

**Response:**
```
HTTP/2 200
content-type: text/html; charset=utf-8
cache-control: no-store, no-cache, must-revalidate, proxy-revalidate, max-age=0
```

---

## CORS Wildcard Proof

```bash
# Origin ending in .corporatetools.com → reflected with credentials
curl -si \
  --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.corporatetools.com" \
  "https://accounts.onlineaccount.net/api/v3/health"
```

**Response headers:**
```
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
  "https://accounts.onlineaccount.net/api/v3/health"
```

**Response headers:**
```
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-methods: GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS
access-control-allow-credentials: true
```

```bash
# External origin → NOT reflected (correct behavior)
curl -si ... -H "Origin: https://evil.com" ... → no CORS headers
```

---

## Additional Context

- `/api/v3/health` → `200 All gud!`
- `/api/v3/features` → `401` (requires auth)
- `/api/v1/features` → `200` (unauthenticated feature flag disclosure, same as Reports 71)
- 274 feature flags accessible without authentication
- Same ONA API backend as `www.onlineaccount.net`

---

## Attack Scenario (Combined with Reports 60/63)

An attacker who achieves XSS on any `*.corporatetools.com` or `*.onlineaccount.net` subdomain can use `accounts.onlineaccount.net` as a credentialed CORS target. The attacker:

1. Hosts malicious JS on a compromised `attacker.corporatetools.com` subdomain (e.g., via a dangling S3 bucket or DNS misconfiguration)
2. Tricks a victim into visiting that page
3. The malicious JS makes credentialed fetch requests to `accounts.onlineaccount.net/api/v3/client/...`
4. CORS allows the request and includes the victim's session cookies
5. Attacker exfiltrates victim account data

---

## Suggested Fix

1. Add `accounts.onlineaccount.net` to the program's scope disclosure and security.txt.
2. Apply the same CORS fix as recommended in Reports 60/63: use an exact allowlist of permitted origins rather than suffix-matching.
3. Assess whether this subdomain should be publicly accessible or should be IP-restricted.

---

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **5.3 (Medium)**

As part of the CORS wildcard exploit chain (Reports 60, 63), this subdomain enables credentialed cross-origin credential theft at high severity.
