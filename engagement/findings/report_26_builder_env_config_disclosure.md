# Report 26: builder.corporatetools.com env-config.js Exposes SSO Config, API Endpoints, and Domain Portfolio

## Summary

`https://builder.corporatetools.com/env-config.js` is publicly accessible without authentication and discloses the production runtime configuration for the CT Site Builder application. The file reveals internal service URLs, Keycloak SSO configuration (realm, client ID, SSO host), a public analytics key, and an exhaustive list of 100+ NWRA-owned domains used as trusted issuers. This constitutes a significant information disclosure vulnerability.

## Affected Host

- `https://builder.corporatetools.com/env-config.js`

## Vulnerability Details

### env-config.js Contents

The file at `https://builder.corporatetools.com/env-config.js` is unauthenticated and returns:

```javascript
(function(window){window.env=window.env||{};
  window.env['API_URL']='https://builder-api.corporatetools.com';
  window.env['APP_ENVIRONMENT']='production';
  window.env['DEFAULT_KEYCLOAK_REALM']='employee';
  window.env['DEFAULT_KEYCLOAK_CLIENT_ID']='bronk-builder';
  window.env['DEFAULT_KEYCLOAK_URL']='https://sso.corporatetools.com/';
  window.env['TRUSTED_ISSUER_DOMAINS']='17thandcentral.com,49dollaridahoregisteredagent.com,
    49dollarmontanaregisteredagent.com,...[100+ domains]...wyregisteredagent.net';
  window.env['APP_VERSION']='';
  window.env['BRONKHOG_KEY']='bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_';
  window.env['BRONKHOG_HOST']='/api/_bh';
  window.env['BRAND_HOSTS']='';
})(this);
```

### Information Disclosed

1. **Internal API endpoint**: `builder-api.corporatetools.com` — a production API service for the Site Builder
2. **Internal SSO host**: `sso.corporatetools.com` — a separate Keycloak instance for CT employees (not publicly reachable, used internally only)
3. **Keycloak realm**: `employee` — the KC realm name on `sso.corporatetools.com`
4. **Keycloak client ID**: `bronk-builder` — the OAuth client used for the Site Builder
5. **Application environment**: `production` — confirms this is the live production deployment
6. **Analytics API key**: `bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` — a public key for the Bronkhog analytics service
7. **Full domain portfolio**: 100+ NWRA-owned domains listed as trusted issuers, including all registered agent websites, state-specific domains, and product domains

### Complete TRUSTED_ISSUER_DOMAINS List (100+ NWRA domains disclosed)

Domains include: `17thandcentral.com`, `49dollaridahoregisteredagent.com`, `northwestregisteredagent.com`, `corporatetools.com`, `incorporatefast.com`, `formed.com`, `lawoncall.com`, `offices.com`, and 90+ more state-specific registered agent domains.

This reveals the complete scope of NWRA's domain acquisition strategy and business operations.

### builder.corporatetools.com - Internal Tool Publicly Accessible

The Site Builder itself is publicly accessible from the internet:
- **URL**: `https://builder.corporatetools.com/`
- **Server**: nginx/1.30.8
- **Function**: An AI-powered site builder (uses React, TanStack Query, `site-agent-events` module) for creating customer-facing websites
- **Authentication**: Requires Keycloak login via `sso.corporatetools.com` (employee realm)
- **Risk**: Internal employee tool exposed to public internet; anyone can reach the login page

### builder-api.corporatetools.com - Version Disclosure

The Site Builder API is accessible and returns version information without authentication:
```
GET https://builder-api.corporatetools.com/
→ {"health":"ok","version":"2.1.6"}
```
All other paths require authentication (401 `{"detail":"Invalid credentials."}`).

## Steps to Reproduce

```bash
# 1. Retrieve env-config.js without authentication
curl https://builder.corporatetools.com/env-config.js

# 2. Retrieve version from builder API without authentication
curl https://builder-api.corporatetools.com/

# 3. Access the internal Site Builder tool
curl -I https://builder.corporatetools.com/
```

## Impact

- **SSO architecture exposure**: An attacker now knows CT has a separate `sso.corporatetools.com` for employees on the `employee` Keycloak realm. If `sso.corporatetools.com` is ever exposed (misconfiguration, VPN breach), the attacker knows exactly what realm/client to target.
- **Domain portfolio disclosure**: 100+ NWRA-owned domains revealed, mapping their complete brand acquisition strategy
- **Internal tool exposure**: The Site Builder application is an internal CT employee tool (site creation for NWRA brands), giving an attacker reconnaissance data about CT's internal product stack

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:M/I:N/A:N**
**Score: 5.3 (Medium)**

## Recommendations

1. Move `env-config.js` behind authentication, or only include it in the served HTML after login
2. Use Keycloak environment variables that are only set server-side rather than exposed in a public JS file
3. Remove `sso.corporatetools.com` and `employee` realm from public-facing config — these should be opaque to external parties
4. Keep the full trusted domain list server-side only
5. Restrict `builder.corporatetools.com` to employee IP ranges or VPN access

## Related Findings

- Finding 23: IAM service (`iam.corporatetools.com`) publicly accessible
- Finding 24: Stageline tool (`stageline.corporatetools.com`) publicly accessible with similar VITE config disclosure
