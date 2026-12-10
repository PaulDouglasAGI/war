# Report 96: builder.corporatetools.com — Missing Security Headers

**Date:** 2026-12-10  
**Target:** builder.corporatetools.com (in-scope: corporatetools.com)  
**Severity:** Low  
**CVSS 3.1:** 4.3 (AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:N/A:N)  
**CWE:** CWE-693 (Protection Mechanism Failure)

---

## Summary

`builder.corporatetools.com` (the NWRA internal site-builder tool) serves its HTML frontend with no security headers. This mirrors the same finding previously reported for `stageline.corporatetools.com` (Report 93). An authenticated employee using this tool is exposed to clickjacking, MIME-type confusion, and cross-site data leakage risks.

---

## Steps to Reproduce

```bash
curl -sI https://builder.corporatetools.com/
```

**Response headers received:**
```http
HTTP/2 200
content-type: text/html
content-length: 3660
server: nginx/1.30.8
last-modified: Wed, 09 Dec 2026 23:58:22 GMT
cache-control: no-cache, must-revalidate
vary: Accept-Encoding
etag: "6b19eb1e-e4c"
```

---

## Missing Security Headers

| Header | Status | Risk |
|--------|--------|------|
| `Strict-Transport-Security` | **Missing** | Downgrade / MITM attack vector |
| `Content-Security-Policy` | **Missing** | XSS amplification, inline script execution |
| `X-Frame-Options` | **Missing** | Clickjacking — attacker can iframe the builder and steal employee actions |
| `X-Content-Type-Options` | **Missing** | MIME sniffing attacks on uploaded content |
| `Referrer-Policy` | **Missing** | Referrer leaks internal paths to third-party resources |
| `Permissions-Policy` | **Missing** | Camera/mic/geolocation access uncontrolled |

---

## Impact

This is an internal employee-facing tool. Absent X-Frame-Options, an attacker who can deliver a phishing link to an authenticated employee can embed builder.corporatetools.com in an invisible iframe and perform clickjacking attacks — for example, tricking the employee into publishing malicious content to a website, modifying DNS settings, or deleting site assets, while believing they are interacting with something else.

Combined with the information disclosure in Report 95 (which reveals employee SSO details useful for phishing), this amplifies the overall attack surface against NWRA employees.

---

## Recommended Mitigation

Add the following headers to the nginx configuration for `builder.corporatetools.com`:

```nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' https://builder-api.corporatetools.com https://sso.corporatetools.com;" always;
add_header X-Frame-Options "DENY" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
```

---

## Notes

- Same pattern as Report 93 (stageline.corporatetools.com missing security headers).
- The `builder-api.corporatetools.com` backend also returns no security headers on its responses, though as a JSON API this is less critical than the HTML frontend.
- nginx 1.30.8 is the server; header injection is straightforward.
