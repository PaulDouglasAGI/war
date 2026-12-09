# Report 33: Corporate Tools Frontend JS Bundle Full Environment Configuration Disclosure

**Severity:** Medium (CVSS 5.3)
**CWE:** CWE-200 – Exposure of Sensitive Information to an Unauthorized Actor
**Target:** ct-frontend.corporatetools.com (in-scope)
**Date:** 2026-12-09
**Status:** New

---

## Summary

The Corporate Tools frontend JavaScript bundle at `ct-frontend.corporatetools.com` is served publicly without authentication and contains the full Vite build-time configuration embedded as plaintext strings. This includes internal service URLs for 14 backend APIs, the PayPal production client ID, a Sentry error-reporting DSN (which grants read access to production error events), the Keycloak (KC) authentication configuration, an internal portal UUID, and a semicolon-delimited list of 123 white-label partner domains that map to KC-enabled realms. All values are readable from the minified bundle by anyone who fetches it.

---

## Vulnerable Asset

```
https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js
```

The build path (`/builds/{version}/{commit-hash}/assets/`) is itself embedded in the bundle at `VITE_PUBLIC_PATH`, making it trivially discoverable from the application's HTML `<script>` tags.

---

## Technical Details

The following configuration variables were extracted verbatim from the production minified JS bundle by fetching the URL above and searching for the `VITE_` key pattern:

### Internal Service URLs

| Variable | Value |
|---|---|
| `VITE_AGENT_RUNTIME_URL` | `/api/v3/client/agent_chat` |
| `VITE_CHATBOT_AGENT_RUNTIME_URL` | `https://chat-agent.corporatetools.com` |
| `VITE_COMMS_API_URL` | `https://comms.corporatetools.com` |
| `VITE_COMMS_API_WS_URL` | `wss://comms.corporatetools.com/cable` |
| `VITE_EMBED_SERVICE_URL` | `https://embed.securepay.onlineaccount-payments.com` |
| `VITE_IAM_SERVICE_DOMAIN` | `https://iam.corporatetools.com` |
| `VITE_INDUSTRY_INSIGHTS_API_URL` | `https://industry-insights-api.corporatetools.com` |
| `VITE_LEGAL_API_URL` | `https://legal-api.corporatetools.com` |
| `VITE_LIVECHAT_SESSION_URL` | `https://v2-workflows-public.corporatetools.com` |
| `VITE_LIVECHAT_WS_URL` | `wss://v2-workflows-public.corporatetools.com` |
| `VITE_MATOMO_HOST_URL` | `https://matomo.corporatetools.com` |
| `VITE_MONITORING_URL` | `https://monitoring-api.corporatetools.com` |
| `VITE_SITEBUILDER_URL` | `https://builder.corporatetools.com` |
| `VITE_STAGELINE_API_URL` | `https://stageline-api.corporatetools.com/` |

### Sensitive Credentials and Identifiers

| Variable | Value | Risk |
|---|---|---|
| `VITE_PAYPAL_CLIENT_ID` | `AfqJAG2r2gua-4xY1kqevB2pSgFx6SdRatldM_QU-UFRkR2djQSVJhu67U-Rtz_3u_KQ3zavDkDwTvI1` | Enables unauthorized PayPal payment flows impersonating CT |
| `VITE_SENTRY_DSN` | `https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144` | DSN grants access to ingest and **read** production error events at Sentry project `4510801568006144` |
| `VITE_PORTAL_ID` | `606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1` | Internal portal/company UUID; scope unclear but could enable IDOR |

### Keycloak Authentication Configuration

| Variable | Value |
|---|---|
| `VITE_KC_CLIENT_ID` | `ctfrontend` |
| `VITE_KC_URL` | `https://id.corporatetools.com/auth/` |
| `VITE_KC_URL_REALM` | `https://id.{host}/auth/` (dynamic per host — reveals multi-tenant KC architecture) |
| `VITE_KC_ROUTE` | `https://id.corporatetools.com/auth` |
| `VITE_KC_IMPERSONATION_ORIGIN` | `https://oauth.at.two.onlineaccount.net` |
| `VITE_KC_DISABLED_REALMS` | `formed.com` (reveals a partner that was disabled/removed) |
| `VITE_KC_ENABLED_REALMS` | 123 white-label partner domains (see below) |

### 123 White-Label Partner Domains (VITE_KC_ENABLED_REALMS)

The bundle embeds the complete list of 123 KC-enabled white-label partner realms. Sample entries:

```
17thandcentral.com; 49dollaridahoregisteredagent.com; 49dollarmontanaregisteredagent.com;
abestregisteredagent.com; activefilings.com; alabamaregisteredagent.com;
alaskaregisteredagent.com; aregisteredagent.com; arizonaregisteredagent.com;
arizonastatutoryagent.net; arkansasregisteredagent.com; beneficialowner.com;
bestdelawareregisteredagents.com; bestwyomingregisteredagent.com; cacorporateagents.com;
californiaregisteredagent.com; coloradobusinessregistrations.com; delawarebusinessincorporations.com;
epik.com; floridaregisteredagent.com; georgiaregisteredagent.com; idahoregisteredagent.com;
illinoisregisteredagent.com; kansasregisteredagent.com; legalzoomregisteredagent.net;
marylandregisteredagent.com; minnesotaregisteredagent.com; montanaagent.com;
nebraskaregisteredagent.com; nevadaregisteredagent.com; newmexicoregisteredagent.com;
northwestregisteredagent.com; ohioregisteredagent.com; oregonregisteredagent.com;
pennsylvaniaregisteredagent.com; rhodeislandregisteredagent.com; texasregisteredagent.com;
utahregisteredagent.com; virginiaregisteredagent.com; washingtonstateregisteredagent.com;
wyomingregisteredagent.com [and 82 more...]
```

This list reveals the full scope of NWRA's white-label partner network including competitor and channel-partner relationships.

---

## Proof of Concept

```bash
# 1. Fetch the CT frontend to discover the bundle URL
curl -s -H "X-HackerOne-Handle: peytonnafziger" \
  https://ct-frontend.corporatetools.com/ | grep -oE '/builds/[^"]+\.js' | head -5

# 2. Fetch the main bundle (3.9MB) and extract all VITE_ config
curl -s -H "X-HackerOne-Handle: peytonnafziger" \
  "https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js" \
  | grep -oP 'VITE_[A-Z_0-9]+:"[^"]{1,400}"'
```

**Sample output:**
```
VITE_PAYPAL_CLIENT_ID:"AfqJAG2r2gua-4xY1kqevB2pSgFx6SdRatldM_QU-UFRkR2djQSVJhu67U-Rtz_3u_KQ3zavDkDwTvI1"
VITE_SENTRY_DSN:"https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144"
VITE_PORTAL_ID:"606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1"
VITE_KC_CLIENT_ID:"ctfrontend"
VITE_KC_URL:"https://id.corporatetools.com/auth/"
VITE_KC_IMPERSONATION_ORIGIN:"https://oauth.at.two.onlineaccount.net"
VITE_COMMS_API_URL:"https://comms.corporatetools.com"
VITE_STAGELINE_API_URL:"https://stageline-api.corporatetools.com/"
... [29 total VITE_ variables]
```

---

## Impact

1. **Internal architecture mapping** — All 14 backend service URLs are revealed, reducing reconnaissance effort for an attacker.
2. **Sentry DSN abuse** — The Sentry DSN contains both a project key and project ID. It can be used to query the Sentry API for production error events (stack traces, user data, request parameters). It can also be used to send crafted error events, polluting production monitoring.
3. **PayPal client ID** — While PayPal client IDs are semi-public, their exposure enables attackers to craft PayPal payment flows that appear to originate from Corporate Tools, potentially used in phishing or payment redirection attacks.
4. **KC impersonation origin disclosure** — `VITE_KC_IMPERSONATION_ORIGIN: https://oauth.at.two.onlineaccount.net` reveals the staging/impersonation SSO origin, a non-obvious internal endpoint.
5. **Partner network enumeration** — The 123 white-label KC realm domains expose the complete partner network, which is likely business-sensitive.
6. **Internal portal UUID** — `VITE_PORTAL_ID: 606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1` could be used in combination with IDOR vulnerabilities to access internal company data.

---

## Root Cause

Vite embeds all `VITE_`-prefixed environment variables into the production bundle at build time by design, as these are intended to configure the browser-side app. The issue is that secrets and internal infrastructure details are being stored in `VITE_*` variables rather than in server-side configuration, causing them to be published to anyone who downloads the frontend bundle.

---

## Remediation

1. **Immediate**: Rotate the Sentry DSN to revoke unauthorized ingest/read access.
2. **Short-term**: Move all backend API URLs to a server-rendered configuration endpoint (e.g., `/api/v1/config`) served with appropriate authentication or rate limiting, rather than embedding them in the frontend bundle.
3. **Never store in VITE_ vars**: Third-party credentials (PayPal client ID, Sentry DSN), internal UUIDs, KC impersonation origins, and the full partner realm list should not be embedded in public frontend bundles. 
4. **Vite review**: Audit all `VITE_*` environment variables and determine which are genuinely needed client-side versus which can be moved server-side.

---

## CVSS 3.1 Score: 5.3 (Medium)

```
AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N
```

- **Network** attack vector — accessible from the internet
- **Low** attack complexity — simple HTTPS fetch
- **No** privileges or user interaction required
- **Confidentiality** impact is Low (internal architecture and partner data) rather than High (no direct user data exposure from this finding alone)
