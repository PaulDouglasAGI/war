# Report 93 — stageline.corporatetools.com Missing Security Headers (HSTS, CSP, X-Frame-Options)

**Target:** stageline.corporatetools.com  
**Component:** Vue SPA frontend  
**Severity:** Low (CVSS 3.1: 4.3 — AV:N/AC:L/PR:N/UI:R/S:U/C:L/I:L/A:N)  
**CWE:** CWE-693 (Protection Mechanism Failure)

---

## Summary

`stageline.corporatetools.com` is a corporate business-formation workflow tool serving authenticated NWRA/CT clients. Its HTTP responses are entirely absent of common security headers, creating cumulative risk exposure: no HSTS leaves the first connection open to SSL stripping, no X-Frame-Options permits clickjacking, and no CSP allows arbitrary script injection if an XSS is ever found.

---

## Technical Details

### Headers Present vs. Missing

**Request:**
```
GET https://stageline.corporatetools.com/ HTTP/2
```

**Response headers (actual):**
```
HTTP/2 200 OK
date: ...
content-type: text/html
content-length: 518
server: nginx
last-modified: ...
cache-control: no-store, no-cache, must-revalidate, proxy-revalidate, max-age=0
accept-ranges: bytes
```

**Missing security headers:**

| Header | Purpose | Risk of Absence |
|--------|---------|-----------------|
| `Strict-Transport-Security` | Prevents SSL stripping/HTTPS downgrade | High on first visit (HTTP redirects to HTTPS but not cached by browser) |
| `Content-Security-Policy` | Restricts script sources, prevents XSS execution | XSS findings have no mitigation |
| `X-Frame-Options` | Prevents clickjacking | Stageline actions embeddable in attacker iframe |
| `X-Content-Type-Options` | Prevents MIME sniffing | Uploaded documents could be misinterpreted |
| `Referrer-Policy` | Controls `Referer` header leakage | Internal routes leaked to external resources |

---

### HSTS Absence Detail

The domain implements HTTP→HTTPS redirection via AWS ELB:

```
HTTP GET http://stageline.corporatetools.com/
→ 301 Moved Permanently: https://stageline.corporatetools.com:443/
```

However, the HTTPS response includes no `Strict-Transport-Security` header. Without HSTS:
1. The 301 redirect from HTTP to HTTPS is NOT cached by the browser
2. On every cold visit (new browser, new device, cleared cookies), the browser sends an initial HTTP request
3. A network attacker can intercept this initial HTTP request and perform an SSL-stripping attack
4. This prevents the user from ever receiving the HTTPS redirect

**Comparison with other in-scope properties:** `two.onlineaccount.net` includes `strict-transport-security: max-age=31536000; includeSubDomains`. `stageline.corporatetools.com` does not.

---

### Clickjacking Risk

Without `X-Frame-Options: DENY/SAMEORIGIN`, stageline pages can be embedded in a cross-origin iframe:

```html
<iframe src="https://stageline.corporatetools.com/companies/ACME-Inc/stage/formation"></iframe>
```

An attacker could overlay invisible UI elements to trick authenticated users into clicking through stageline workflow steps (e.g., confirming company formation actions, authorizing filings) without realizing it.

---

## Impact

A client using the stageline tool for business formation (a legal, compliance-significant workflow) is exposed to:
1. **SSL stripping:** Network attacker intercepts the first HTTP connection before HTTPS redirect
2. **Clickjacking:** Trick user into completing stageline workflow steps under false pretenses
3. **CSP amplification:** Any future XSS in stageline would have no browser-side mitigation

---

## Proof of Concept

```bash
# Confirm missing headers
curl -v -I https://stageline.corporatetools.com/ 2>&1 | grep -iE '(strict-transport|content-security|x-frame|x-content|referrer-policy)'
# Returns: (no output — none of these headers are present)

# Confirm HTTP redirect without HSTS caching
curl -v http://stageline.corporatetools.com/ 2>&1 | grep -i "location"
# Returns: Location: https://stageline.corporatetools.com:443/
# (301, but not cached as HSTS preload)
```

---

## Remediation

Add the following headers to nginx configuration for stageline.corporatetools.com:

```nginx
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload" always;
add_header X-Frame-Options "DENY" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self' https://stageline-api.corporatetools.com; script-src 'self'; ..." always;
```

For immediate improvement: add at minimum HSTS and X-Frame-Options, which require no application changes.

---

## References

- OWASP Secure Headers Project: https://owasp.org/www-project-secure-headers/
- MDN Strict-Transport-Security: https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security
- HSTS Preload: https://hstspreload.org/
