# Report 70: Builder SPA env-config.js Sensitive Configuration Disclosure

**Program:** NW Registered Agent / Corporate Tools (HackerOne)  
**Asset:** builder.corporatetools.com  
**Severity:** Medium  
**CVSS Score:** 5.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**Status:** New  

---

## Summary

The website builder SPA at `builder.corporatetools.com` serves a publicly accessible `env-config.js` runtime configuration file that exposes internal backend service URLs, authentication configuration, a public API key, and a list of 126 brand domains operated by the company. This information provides an attacker with a complete map of the builder infrastructure with no authentication required.

---

## Vulnerability Details

**Endpoint:** `GET https://builder.corporatetools.com/env-config.js`  
**Authentication Required:** None  
**Response:** 200 OK, `Content-Type: application/javascript`

### Exposed Configuration Values

| Key | Value | Sensitivity |
|-----|-------|-------------|
| `API_URL` | `https://builder-api.corporatetools.com` | High — internal API server URL |
| `APP_ENVIRONMENT` | `production` | Low |
| `DEFAULT_KEYCLOAK_REALM` | `employee` | Medium — undocumented realm |
| `DEFAULT_KEYCLOAK_CLIENT_ID` | `bronk-builder` | Medium — internal client ID |
| `DEFAULT_KEYCLOAK_URL` | `https://sso.corporatetools.com/` | High — undisclosed SSO instance |
| `BRONKHOG_KEY` | `bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` | Medium — public API key (scope unknown) |
| `BRONKHOG_HOST` | `/api/_bh` | Low |
| `TRUSTED_ISSUER_DOMAINS` | 126 brand domains | Medium — full brand portfolio exposure |

---

## Proof of Concept

```bash
curl -s https://builder.corporatetools.com/env-config.js
```

**Response (truncated):**
```javascript
(function(window){
  window.env['API_URL']='https://builder-api.corporatetools.com';
  window.env['APP_ENVIRONMENT']='production';
  window.env['DEFAULT_KEYCLOAK_REALM']='employee';
  window.env['DEFAULT_KEYCLOAK_CLIENT_ID']='bronk-builder';
  window.env['DEFAULT_KEYCLOAK_URL']='https://sso.corporatetools.com/';
  window.env['TRUSTED_ISSUER_DOMAINS']='17thandcentral.com,49dollaridahoregisteredagent.com,...[126 domains]...';
  window.env['BRONKHOG_KEY']='bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_';
  window.env['BRONKHOG_HOST']='/api/_bh';
  window.env['BRAND_HOSTS']='';
})(this);
```

---

## Impact Analysis

### 1. Previously Undisclosed Internal Services Exposed

**`https://builder-api.corporatetools.com`** (FastAPI/uvicorn v3.0.0) — the backend API for the website builder, not publicly documented. Its endpoint surface was confirmed via downloaded JS SDK chunks:

- `GET /admin/support/events` — admin-level support event listing
- `GET /admin/support/sessions` — admin-level support session management
- `POST /websites/agent/onboarding/start` — AI agent onboarding
- `GET /websites/{websiteId}/agent/tasks` — AI task queue
- Multiple `/websites/{websiteId}/agent/*` AI endpoints

**`https://sso.corporatetools.com`** — a separate Keycloak SSO instance using the `employee` realm, not previously documented in security scope listings. This is distinct from `id.northwestregisteredagent.com` and `id.corporatetools.com`.

### 2. BRONKHOG Public Key

`BRONKHOG_KEY=bh_pub_KuKWeLX4-w6yEzM0OEt8kiQ_` is exposed. While labeled as a "pub" (public) key, the scope of what this key permits against the BronkHog analytics/tracking service is unknown. If the service conflates read and write permissions on a shared key, this could allow unauthorized event injection or data access.

### 3. Full Brand Portfolio Disclosure

The `TRUSTED_ISSUER_DOMAINS` field enumerates 126 domains operated under the NW Registered Agent umbrella. This comprehensive brand map enables:
- Targeted attacks against less-hardened secondary domains
- Understanding of full corporate attack surface
- Social engineering leveraging obscure affiliated brands

**Sample of 126 exposed domains:** `17thandcentral.com`, `cowboyhosting.com`, `domainregistry.com`, `formed.com`, `lawoncall.com`, `offices.com`, `rvmail.com`, `sasquatchmail.com`, `voip.com`, plus 100+ state registered agent domains.

### 4. Keycloak `employee` Realm

The `employee` realm on `sso.corporatetools.com` serves internal employee authentication. While direct exploitation of this requires employee credentials, knowing the realm name and client ID (`bronk-builder`) enables:
- Targeted credential stuffing against the employee SSO
- OIDC client enumeration on the SSO instance
- PKCE flow analysis for the `bronk-builder` client

---

## Steps to Reproduce

1. Visit `https://builder.corporatetools.com/` in a browser or with curl
2. Observe `<script src="/env-config.js">` in the page source
3. Fetch `https://builder.corporatetools.com/env-config.js` directly
4. Full configuration including backend URLs, SSO details, and 126 domain list is returned with no authentication

---

## Affected Endpoints / Assets

- `https://builder.corporatetools.com/env-config.js` (primary)
- `https://builder-api.corporatetools.com` (discovered via disclosure)
- `https://sso.corporatetools.com` (discovered via disclosure)

---

## Recommendations

1. **Remove sensitive values from the runtime config file.** `env-config.js` is designed for client-side runtime injection of non-sensitive config. Backend service URLs, Keycloak realm/client details, and API keys should not be included.
2. **Use build-time environment variables** (Vite `import.meta.env`) for values that do not change at runtime, so they are bundled into the JS and never separately fetchable.
3. **If runtime injection is required**, serve the config from an authenticated endpoint or strip all sensitive keys.
4. **Rotate the BRONKHOG_KEY** after removing it from the runtime config, as it has been publicly accessible.
5. **Restrict `TRUSTED_ISSUER_DOMAINS`** from public exposure — this brand portfolio should not be enumerable by anonymous users.

---

## Researcher Notes

- Discovered while enumerating `builder.corporatetools.com` SPA assets
- The JS bundle at `/assets/index-CyRLUrlv.js` explicitly requires `window.env.API_URL` from this file at startup
- Builder-api FastAPI version 3.0.0 responds to `GET /` with `{"health":"ok","version":"3.0.0"}` unauthenticated
- `sso.corporatetools.com` connects but responses timed out through the testing proxy — not fully probed
- All 126 trusted issuer domains confirmed verbatim from the env-config response
