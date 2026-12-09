# Report 59: Site Builder env-config.js Discloses Internal SSO Server, Employee KC Realm, and Full White-Label Domain Portfolio

## Summary

`builder.corporatetools.com` is a publicly accessible Site Builder SPA. Its runtime configuration file at `/env-config.js` is unauthenticated and discloses the internal SSO server (`sso.corporatetools.com`), the name of the employee-facing Keycloak realm and client ID, an analytics service key (`BRONKHOG_KEY`), and the complete list of 126 white-label partner domains (business-sensitive). This represents significant reconnaissance value and potentially enables targeted attacks against internal employee authentication.

## Affected Assets

- `builder.corporatetools.com` (in-scope: `corporatetools.com`)
- `builder-api.corporatetools.com` (backend API, unauthenticated health endpoint)
- `sso.corporatetools.com` (newly disclosed internal SSO endpoint)

## Steps to Reproduce

**1. Confirm builder SPA is publicly accessible:**
```
GET https://builder.corporatetools.com/
→ HTTP 200 — "Site Builder" application HTML
```

**2. Retrieve the runtime config file (unauthenticated):**
```
GET https://builder.corporatetools.com/env-config.js
→ HTTP 200
```

Response:
```javascript
(function(window){window.env=window.env||{};
  window.env['API_URL']='https://builder-api.corporatetools.com';
  window.env['APP_ENVIRONMENT']='production';
  window.env['DEFAULT_KEYCLOAK_REALM']='employee';
  window.env['DEFAULT_KEYCLOAK_CLIENT_ID']='bronk-builder';
  window.env['DEFAULT_KEYCLOAK_URL']='https://sso.corporatetools.com/';
  window.env['TRUSTED_ISSUER_DOMAINS']='17thandcentral.com,49dollaridahoregisteredagent.com,...[126 domains]...';
  window.env['APP_VERSION']='';
  window.env['BRONKHOG_KEY']='bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_';
  window.env['BRONKHOG_HOST']='/api/_bh';
  window.env['BRAND_HOSTS']='';
})(this);
```

**3. Confirm backend API health endpoint is publicly accessible:**
```
GET https://builder-api.corporatetools.com/
→ HTTP 200
{"health":"ok","version":"2.1.6"}
```

**4. All API paths require authentication:**
```
GET https://builder-api.corporatetools.com/api/v1/sites
→ HTTP 401 {"detail":"Invalid credentials.","code":"authenticationError"}
```

## Sensitive Information Disclosed

### Internal SSO Server
- **URL**: `https://sso.corporatetools.com/`
- **Realm**: `employee`
- **Client ID**: `bronk-builder`

This is a Keycloak instance distinct from the customer-facing `id.corporatetools.com`. The realm name `employee` strongly indicates this hosts corporate employee accounts. This endpoint and realm name are not disclosed anywhere in the public-facing applications.

### Full White-Label Domain Portfolio (126 domains)
The `TRUSTED_ISSUER_DOMAINS` field enumerates the complete list of 126 white-label partner domains operated through Corporate Tools' platform. Sample:

```
17thandcentral.com, 49dollaridahoregisteredagent.com, activefilings.com,
aregisteredagent.com, beneficialowner.com, corporatetools.com,
dashincorporators.com, delawareregisteredagent.com, domainregistry.com,
filingsmadeeasy.com, fincenfiling.com, formed.com, incorporate.me,
lawoncall.com, northwestregisteredagent.com, offices.com, 
processagent.com, registered-agent.net, rvmail.com, sasquatchmail.com,
voip.com, ... (107 more)
```

This discloses business relationships and the full scope of partner brands, constituting business-sensitive information that could aid competitive intelligence or targeted phishing campaigns against partner brands.

### API Key
- `BRONKHOG_KEY: bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` — analytics/error-tracking service key hardcoded in client-side config

### Version Disclosure
- `builder-api.corporatetools.com` root returns `{"health":"ok","version":"2.1.6"}` without authentication

## Impact

1. **Internal SSO discovery**: An attacker now knows `sso.corporatetools.com` exists with an `employee` realm. This enables:
   - Targeted phishing campaigns against employees (impersonate the SSO login page)
   - Enumeration of the employee KC realm for valid usernames
   - Brute-force attacks against the `bronk-builder` client on the employee realm

2. **Domain portfolio intelligence**: The 126-domain list reveals the full scope of Northwest Registered Agent's white-label business relationships. Many of these domains are separately vulnerable to CORS attacks (as shown in prior reports), and this list makes it trivial to enumerate additional attack surfaces.

3. **Unauthenticated Site Builder access**: The `builder.corporatetools.com` SPA is publicly accessible with no authentication wall. While the backend API enforces auth, the front-end itself reveals the internal infrastructure described above.

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N — 5.3 (Medium)**

- **AV:N** — Remotely accessible, no special positioning required
- **AC:L** — Single unauthenticated HTTP GET
- **PR:N** — No privileges required
- **UI:N** — No user interaction needed
- **S:U** — Limited scope
- **C:L** — Low confidentiality impact (config/infrastructure disclosure, not user data)

The score increases to **High** when chained with the disclosed SSO server for credential attacks against employee accounts.

## Recommended Remediation

1. Remove `env-config.js` from public serving or require authentication
2. Remove `TRUSTED_ISSUER_DOMAINS` from client-side config (use server-side validation)
3. Remove `BRONKHOG_KEY` from client-exposed config (proxy it server-side)
4. Add authentication to `builder.corporatetools.com` (IP allowlist or VPN requirement)
5. Remove version from the `builder-api.corporatetools.com/` health endpoint

## Related Findings

- Report 58: `stageline.corporatetools.com` publicly accessible (similar pattern)
- Report 57: Live chat CORS + subdomain disclosure
