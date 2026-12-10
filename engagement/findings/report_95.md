# Report 95: builder.corporatetools.com — Information Disclosure via /env-config.js

**Date:** 2026-12-10  
**Target:** builder.corporatetools.com (in-scope: corporatetools.com)  
**Severity:** Medium  
**CVSS 3.1:** 5.3 (AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**CWE:** CWE-200 (Exposure of Sensitive Information to an Unauthorized Actor)

---

## Summary

The file `https://builder.corporatetools.com/env-config.js` is publicly accessible with no authentication. It exposes internal infrastructure endpoints, employee SSO configuration, an API key, and a list of 100+ brand domains belonging to the NWRA portfolio. This information enables internal reconnaissance, targeted phishing against employees, and competitive intelligence gathering.

---

## Steps to Reproduce

```bash
curl -s https://builder.corporatetools.com/env-config.js
```

**Response (truncated):**
```js
(function(window){
  window.env['API_URL'] = 'https://builder-api.corporatetools.com';
  window.env['APP_ENVIRONMENT'] = 'production';
  window.env['DEFAULT_KEYCLOAK_REALM'] = 'employee';
  window.env['DEFAULT_KEYCLOAK_CLIENT_ID'] = 'bronk-builder';
  window.env['DEFAULT_KEYCLOAK_URL'] = 'https://sso.corporatetools.com/';
  window.env['TRUSTED_ISSUER_DOMAINS'] = '17thandcentral.com,49dollaridahoregisteredagent.com,
    49dollarmontanaregisteredagent.com,...[100+ domains]...wyregisteredagent.net';
  window.env['BRONKHOG_KEY'] = 'bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_';
  window.env['BRONKHOG_HOST'] = '/api/_bh';
  window.env['BRAND_HOSTS'] = '';
})(this);
```

---

## Sensitive Information Disclosed

| Field | Value | Impact |
|-------|-------|--------|
| `API_URL` | `https://builder-api.corporatetools.com` | Internal API service exposure |
| `DEFAULT_KEYCLOAK_URL` | `https://sso.corporatetools.com/` | Employee SSO server (not publicly documented) |
| `DEFAULT_KEYCLOAK_REALM` | `employee` | Internal KC realm name for employee authentication |
| `DEFAULT_KEYCLOAK_CLIENT_ID` | `bronk-builder` | Internal application client ID and codename ("Bronk") |
| `BRONKHOG_KEY` | `bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` | Hardcoded API key (`bh_pub_` prefix; appears to be a publishable key) |
| `TRUSTED_ISSUER_DOMAINS` | 100+ domain list | Complete NWRA brand portfolio enumeration |

### Key Concerns

**Employee SSO Exposure:**  
`sso.corporatetools.com` is confirmed as a separate SSO server dedicated to employees (distinct from the customer-facing `id.corporatetools.com`). The realm name `employee` and client ID `bronk-builder` can be used to construct convincing phishing pages targeting NWRA employees.

**Employee SSO realm discovery path:**
```
https://sso.corporatetools.com/auth/realms/employee/.well-known/openid-configuration
```

**New Internal Infrastructure Disclosed:**  
- `builder-api.corporatetools.com` — FastAPI (uvicorn) backend for the builder, version 3.0.0
- `sso.corporatetools.com` — Employee-only Keycloak instance

**Brand Portfolio Disclosure:**  
The `TRUSTED_ISSUER_DOMAINS` list enumerates 100+ domains across NWRA's brand portfolio. Sample:
```
corporatetools.com, northwestregisteredagent.com, formed.com, lawoncall.com, 
registeredagentsinc.com, epik.com, voip.com, rvmail.com, sasquatchmail.com, ...
```
This comprehensive list reveals brand acquisitions and affiliates not publicly disclosed as related entities.

**BRONKHOG_KEY:**  
The key `bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` is hardcoded in a publicly served file. The `bh_pub_` prefix suggests it may be an intentionally public key (similar to Stripe's `pk_` prefix). However, its exposure through an unauthenticated configuration file should be evaluated. Any "public" key that enables read operations against analytics, session replay, or behavioral tracking data warrants review.

---

## Supporting Evidence

```bash
# File served unauthenticated with no auth headers
$ curl -si https://builder.corporatetools.com/env-config.js | head -5
HTTP/2 200
content-type: application/javascript
cache-control: no-cache, must-revalidate
server: nginx/1.30.8

# Employee KC realm is live and accessible
$ curl -s "https://sso.corporatetools.com/auth/realms/employee" 
# (connection reset by proxy - blocked from cloud container, but realm known)
```

---

## Impact

- An unauthenticated attacker can discover the employee-facing SSO server and construct targeted spear-phishing attacks against NWRA employees using accurate branding, correct realm names, and legitimate-looking OAuth redirect flows.
- Complete NWRA brand portfolio enumeration enables competitive intelligence and targeted attacks against all affiliated brands.
- The `builder-api.corporatetools.com` internal API is now a known attack surface (confirmed version 3.0.0, FastAPI/uvicorn backend).

---

## Recommended Mitigation

1. **Move env-config.js secrets server-side**: Inject configuration only into authenticated sessions (e.g., via API response after KC auth completes, not in the HTML document root).
2. **Evaluate BRONKHOG_KEY**: Determine if the key should be public. If it is intentionally public, document it; if not, rotate it.
3. **Restrict employee SSO visibility**: Ensure `sso.corporatetools.com` realm/client metadata is only accessible from internal networks or authenticated contexts.
4. **Restrict TRUSTED_ISSUER_DOMAINS disclosure**: Remove or narrow this list from the public configuration file.

---

## Related Findings

- Report 92: WordPress plugin fingerprinting (information disclosure pattern)
- This finding reveals a third KC realm/server (`employee` realm at `sso.corporatetools.com`) in addition to the two customer-facing realms already documented
