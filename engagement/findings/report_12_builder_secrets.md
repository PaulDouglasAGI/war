# Finding #12: Sensitive Keys and Employee SSO Disclosure in Builder Frontend

**Program:** Corporate Tools (HackerOne)
**Handle:** peytonnafziger
**Severity:** Low (CVSS 4.3 - AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)
**Status:** New

---

## Summary

The Site Builder frontend at `builder.corporatetools.com` exposes its entire runtime configuration in a publicly accessible `/env-config.js` file, including:
1. The `BRONKHOG_KEY` analytics/tracking API key
2. The employee SSO realm and client details (`sso.corporatetools.com`, realm `employee`, client `bronk-builder`)
3. The builder API base URL (`builder-api.corporatetools.com`)
4. 126 trusted issuer domains (full list of NWRA brand domains)

The `builder-api.corporatetools.com` service also returns its version number without authentication.

---

## Steps to Reproduce

### 1. env-config.js disclosure
```bash
curl https://builder.corporatetools.com/env-config.js
```

**Response:**
```javascript
window.env['API_URL'] = 'https://builder-api.corporatetools.com'
window.env['APP_ENVIRONMENT'] = 'production'
window.env['DEFAULT_KEYCLOAK_REALM'] = 'employee'
window.env['DEFAULT_KEYCLOAK_CLIENT_ID'] = 'bronk-builder'
window.env['DEFAULT_KEYCLOAK_URL'] = 'https://sso.corporatetools.com/'
window.env['TRUSTED_ISSUER_DOMAINS'] = '17thandcentral.com,49dollaridahoregisteredagent.com,...' // 126 domains
window.env['BRONKHOG_KEY'] = 'bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_'
window.env['BRONKHOG_HOST'] = '/api/_bh'
```

### 2. builder-api.corporatetools.com version disclosure
```bash
curl https://builder-api.corporatetools.com/
```

**Response:**
```json
{"health":"ok","version":"2.1.6"}
```

---

## Impact

1. **Employee SSO discovery**: Reveals the internal Keycloak realm (`employee`) and client ID (`bronk-builder`) at `sso.corporatetools.com` used for employee authentication to the Site Builder. An attacker who obtains employee credentials can target this specific client/realm.

2. **BRONKHOG_KEY**: API key `bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` is exposed. BRONKHOG appears to be a tracking/analytics service. If this key allows injecting tracking events or accessing analytics data, exposure represents a data integrity or confidentiality issue.

3. **Builder API version**: `version: 2.1.6` allows targeted CVE research against the specific builder API version.

4. **126 trusted domains**: Complete list of NWRA brands/subsidiaries useful for scope expansion and targeted phishing.

---

## Recommendation

- Remove `BRONKHOG_KEY` from public-facing env-config (move to server-side only)
- Suppress version information from the builder-api health endpoint
- The employee SSO details (realm, client) should be considered sensitive
