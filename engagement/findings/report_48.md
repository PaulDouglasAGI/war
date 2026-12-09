# Report 48: VITE Build Config Disclosure — Internal Service URLs, Sentry DSN, 100+ KC Realms, and Build Version Leaked in Frontend Bundle

## Severity
**Medium** (CVSS ~5.3 — information disclosure; maps internal infrastructure and extends attack surface of other findings)

## Target
- `accounts.northwestregisteredagent.com` (and all ONA hosts serving the CT frontend bundle)

## Summary
The publicly accessible CT frontend JavaScript bundle (`ct_main_app.js`, ~3.9MB) contains the full VITE build-time configuration, exposing:
1. **100+ white-label KC realm domains** — the complete list of registered agent brands sharing the KC authentication infrastructure
2. **Internal microservice URLs** not documented in any public API
3. **Sentry DSN** — the production error monitoring DSN with organization ID
4. **Build version and git hash** — `2.56.99` / `4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b`
5. **KC impersonation origin** — reveals the admin impersonation relay hostname

## Steps to Reproduce

Download the main app bundle:
```bash
curl -s "https://accounts.northwestregisteredagent.com/assets/ct_main_app.js" | \
  grep -oP 'VITE_[A-Z_]+:"[^"]+"'
```

## Evidence

**Previously unknown internal services revealed:**
```
VITE_EMBED_SERVICE_URL:    "https://embed.securepay.onlineaccount-payments.com"
VITE_IAM_SERVICE_DOMAIN:   "https://iam.corporatetools.com"
VITE_CHATBOT_AGENT_RUNTIME:"https://chat-agent.corporatetools.com"
VITE_COMMS_API_URL:        "https://comms.corporatetools.com"
VITE_COMMS_API_WS_URL:     "wss://comms.corporatetools.com/cable"
VITE_LEGAL_API_URL:        "https://legal-api.corporatetools.com"
VITE_LIVECHAT_SESSION_URL: "https://v2-workflows-public.corporatetools.com"
VITE_LIVECHAT_WS_URL:      "wss://v2-workflows-public.corporatetools.com"
VITE_MATOMO_HOST_URL:      "https://matomo.corporatetools.com"
VITE_MONITORING_URL:       "https://monitoring-api.corporatetools.com"
VITE_INDUSTRY_INSIGHTS_API:"https://industry-insights-api.corporatetools.com"
VITE_AGENT_RUNTIME_URL:    "/api/v3/client/agent_chat"
```

**KC impersonation origin:**
```
VITE_KC_IMPERSONATION_ORIGIN: "https://oauth.at.two.onlineaccount.net"
```
This reveals where NWRA admins are redirected when they impersonate a customer account.

**Build disclosure (via `oauth.at.two.onlineaccount.net` redirects):**
```
Build version: 2.56.99
Build hash:    4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b
CDN path:      https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/
```
Matches the Sentry release ID: `SENTRY_RELEASE: {id: "4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b"}`.

**Sentry DSN:**
```
SENTRY_DSN: "https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144"
```
Reveals: Sentry organization ID (`o209361`) and project ID (`4510801568006144`). An attacker could send fake error events to pollute NWRA's error monitoring.

**100+ white-label KC realm domains (sample):**
```
VITE_KC_ENABLED_REALMS: "northwestregisteredagent.com;corporatetools.com;formed.com;
  delawareregisteredagent.com;texasregisteredagent.com;californiaregisteredagent.com;
  wyomingregisteredagent.com;...100+ more"
```
All these domains share the same `id.{host}/auth/` KC instance. This amplifies the scope of:
- Report 39 (CORS suffix match bug): all 100+ domain suffixes match the vulnerable pattern
- Any KC security finding: affects all 100+ brands simultaneously

**Disabled KC realm:**
```
VITE_KC_DISABLED_REALMS: "formed.com"
```
Reveals `formed.com` realm is explicitly disabled in the CT frontend.

## Impact

1. **Attack surface mapping**: The internal service list (`iam.corporatetools.com`, `embed.securepay.onlineaccount-payments.com`, etc.) was directly used to discover new vulnerabilities (Reports 47 and others).
2. **KC realm enumeration**: The complete list of 100+ white-label KC realms reveals the full scale of the NWRA service. Cross-realm attacks, realm confusion, or KC misconfigurations on any realm affect all brands.
3. **Error monitoring pollution**: The Sentry DSN allows anyone to submit fake error events to production monitoring, potentially masking real errors or causing alert fatigue.
4. **Build fingerprinting**: The build version and hash allow precise targeting of known CVEs in the specific Vite/dependency versions used.

## Recommended Fix

1. Remove internal service URLs from the public bundle using server-side configuration injection instead of VITE build-time embedding.
2. The KC realm list should be fetched from a backend API, not embedded in the bundle.
3. The Sentry DSN, while standard to include in frontends, should use a scope-limited project DSN that cannot write to the main error queue.
4. The KC impersonation origin should not be revealed in the public bundle.
