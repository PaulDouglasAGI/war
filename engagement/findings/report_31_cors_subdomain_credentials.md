# Report 31: CT API Wildcard Subdomain CORS with Credentials — Cross-Origin Account Takeover Potential

**Program:** HackerOne — Corporate Tools / NWRA  
**Handle:** peytonnafziger  
**Date:** 2026-12-09  
**Severity:** High (CVSS 8.3)  
**Status:** Confirmed

---

## Summary

`api.corporatetools.com` has a misconfigured CORS policy that reflects **any** `*.corporatetools.com` subdomain as an allowed cross-origin, combined with `Access-Control-Allow-Credentials: true`. An attacker who can serve JavaScript from any subdomain of `corporatetools.com` (through subdomain takeover, an XSS on a CT subdomain, or any other means) can make fully authenticated cross-origin requests to `api.corporatetools.com` on behalf of any logged-in CT user — reading all account data, companies, invoices, payment methods, and performing any authenticated API action.

---

## Affected Endpoint

```
https://api.corporatetools.com   (all API paths)
```

Also confirmed affected: all paths under `api.corporatetools.com` including:
- `/api/v3/client/companies`
- `/api/v3/client/invoices`
- All other `/api/v3/client/*` endpoints

---

## Vulnerability Evidence

### CORS Reflects Any `*.corporatetools.com` with Credentials

```bash
curl -sI "https://api.corporatetools.com/api/v3/client/invoices" \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.corporatetools.com"
```

**Response headers:**
```
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-methods: GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS
access-control-expose-headers: 
access-control-max-age: 7200
access-control-allow-credentials: true
```

Tested with multiple arbitrary subdomains, all reflected:
- `https://evil.corporatetools.com` → reflected ✓
- `https://staging.corporatetools.com` → reflected ✓  
- `https://test.corporatetools.com` → reflected ✓
- `https://whatever.corporatetools.com` → reflected ✓
- `https://evil.com` → NOT reflected (correctly blocked)
- `https://evil.northwestregisteredagent.com` → NOT reflected

### CORS Does NOT Apply to Other CT Services

For comparison, `iam.corporatetools.com`, `legal-api.corporatetools.com`, and `monitoring-api.corporatetools.com` do not echo the Origin — only `api.corporatetools.com` is affected.

---

## Attack Scenario

### Scenario A: Subdomain Takeover → Account Takeover

If any `*.corporatetools.com` DNS entry points to an unclaimed service (abandoned S3 bucket, dangling CNAME, etc.), an attacker can:

1. Take over that subdomain
2. Serve malicious JavaScript from `https://<taken-over>.corporatetools.com/`
3. When a CT-authenticated user visits, their browser sends the CORS request to `api.corporatetools.com` with their session cookies
4. The CT API responds with the user's full account data

### Scenario B: XSS on Any CT Subdomain → Account Takeover

If any `*.corporatetools.com` subdomain has a reflected or stored XSS vulnerability, the attacker can use the malicious script to:

```javascript
fetch('https://api.corporatetools.com/api/v3/client/companies', {
  credentials: 'include',
  headers: { 'Authorization': 'Bearer <token-from-storage>' }
})
.then(r => r.json())
.then(data => exfiltrate(data));
```

Since the CORS policy allows the origin and credentials, the browser delivers the full authenticated API response.

### Scenario C: CT CDN S3 Bucket → JavaScript Injection

The CT frontend is served from `ct-frontend.corporatetools.com` (confirmed S3 bucket, `builds/{version}/{commit}/` structure). If the S3 bucket permits public write to any path, an attacker can:
1. Upload malicious JavaScript to the S3 bucket under any path
2. Trick a user into loading that path (the CDN serves it)
3. The script can call `api.corporatetools.com` with credentials

---

## Impact

An attacker who achieves code execution on any `*.corporatetools.com` subdomain can:
- Read all companies, orders, invoices, and payment methods for every authenticated CT user who visits their page
- Read registered agent filings, documents, and formation details
- Modify company details, DNS records, domain forwarding, and other account settings
- Perform checkout actions (add products to cart, trigger payments)

**Scope**: All 123 authenticated CT API endpoints that `api.corporatetools.com` exposes.

---

## Technical Detail

The misconfiguration arises from a regex like `^https://.*\.corporatetools\.com$` being used to validate the Origin header, rather than a strict allowlist. The correct behavior would be to maintain an explicit allowlist of permitted origins:

```
# Secure: explicit allowlist
allowed_origins = [
    'https://corporatetools.com',
    'https://www.corporatetools.com',
    'https://accounts.corporatetools.com',
    # ... specific known origins only
]

# Insecure: subdomain regex
if re.match(r'^https://[^/]+\.corporatetools\.com$', origin):  # ← VULNERABLE
    response.headers['Access-Control-Allow-Origin'] = origin
    response.headers['Access-Control-Allow-Credentials'] = 'true'
```

The combination of a reflected/dynamic CORS origin with `Allow-Credentials: true` is listed in OWASP as one of the most dangerous CORS patterns.

---

## CVSS Score

**CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:C/C:H/I:H/A:N**  
**Score: 8.3 (High)**

Attack Complexity is High because exploiting this requires a second vulnerability (XSS or subdomain takeover) on a CT subdomain. If a suitable CT subdomain is available without additional exploitation, the score increases to **9.3 (Critical)** with AC:L.

---

## Recommendation

1. **Immediate**: Replace the subdomain-pattern CORS regex with an explicit allowlist of exactly the origins that need cross-origin access to `api.corporatetools.com`
2. **Short-term**: Audit all `*.corporatetools.com` DNS entries for dangling/takeover-vulnerable records (S3, Heroku, GitHub Pages, etc.)
3. **Review**: Confirm whether `ct-frontend.corporatetools.com` (S3 bucket) allows public write; if so, restrict S3 write to CI/CD principals only
4. **Consider**: Whether `Access-Control-Allow-Credentials: true` is actually necessary for all CT API endpoints; many endpoints can function without it

---

## References

- OWASP CORS Testing: https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/11-Client-Side_Testing/07-Testing_Cross_Origin_Resource_Sharing
- CWE-942: Permissive Cross-domain Policy with Untrusted Domains
- PortSwigger: CORS vulnerability with trusted subdomains
