# Finding 19: Internal Architecture Disclosure via Frontend JavaScript Bundle

**Date**: 2026-12-09
**Target**: ct-frontend.corporatetools.com (via accounts.northwestregisteredagent.com)
**Severity**: Low-Medium
**CVSS Score**: 5.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)
**CWE**: CWE-200 (Exposure of Sensitive Information to an Unauthorized Actor)

## Summary

The public-facing Corporate Tools frontend JavaScript bundle exposes detailed internal architecture including 20+ internal service hostnames, full KC configuration, 70+ white-label partner domains, an impersonation origin, and payment processing endpoints. This information provides significant reconnaissance value for targeted attacks.

## Technical Details

**Bundle**: `ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js`

### Internal Service Hostnames Exposed (VITE_ config vars)

```javascript
VITE_CHATBOT_AGENT_RUNTIME_URL: "https://chat-agent.corporatetools.com"
VITE_COMMS_API_URL: "https://comms.corporatetools.com"
VITE_COMMS_API_WS_URL: "wss://comms.corporatetools.com/cable"
VITE_EMBED_SERVICE_URL: "https://embed.securepay.onlineaccount-payments.com"
VITE_IAM_SERVICE_DOMAIN: "https://iam.corporatetools.com"
VITE_INDUSTRY_INSIGHTS_API_URL: "https://industry-insights-api.corporatetools.com"
VITE_KC_ROUTE: "https://id.corporatetools.com/auth"
VITE_LEGAL_API_URL: "https://legal-api.corporatetools.com"
VITE_LIVECHAT_SESSION_URL: "https://v2-workflows-public.corporatetools.com"
VITE_LIVECHAT_WS_URL: "wss://v2-workflows-public.corporatetools.com"
VITE_MATOMO_HOST_URL: "https://matomo.corporatetools.com"
VITE_MONITORING_URL: "https://monitoring-api.corporatetools.com"
VITE_PUBLIC_HOST: "https://ct-frontend.corporatetools.com"
VITE_SITEBUILDER_URL: "https://builder.corporatetools.com"
VITE_STAGELINE_API_URL: "https://stageline-api.corporatetools.com/"
```

### Additional Hostnames Found in Bundle

```
admin-staging.corporatetools.com
admin.corporatetools.com
chat-agent.corporatetools.com
comms-livechat.corporatetools.com
ct-reports.corporatetools.com (and staging)
ct-reports.staging.corporatetools.com
notifications-staging.corporatetools.com
notifications.corporatetools.com
one.staging.corporatetools.com
stageline-staging.corporatetools.com
v2-staging.corporatetools.com
v2.corporatetools.com
```

### KC Configuration Details

```javascript
VITE_KC_CLIENT_ID: "ctfrontend"
VITE_KC_URL: "https://id.corporatetools.com/auth/"
VITE_KC_URL_REALM: "https://id.{host}/auth/"
VITE_KC_IMPERSONATION_ORIGIN: "https://oauth.at.two.onlineaccount.net"
VITE_PORTAL_ID: "606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1"
```

The `KC_IMPERSONATION_ORIGIN` reveals the KC admin impersonation flow origin — where impersonation tokens are issued. This confirms the platform uses KC's user impersonation feature for support/admin purposes.

### White-Label Partner Domain List (70+ domains)

`VITE_KC_ENABLED_REALMS` discloses 70+ domains operated by NWRA's white-label partners:
- northwestregisteredagent.com
- corporatetools.com
- formed.com (disabled)
- 17thandcentral.com, 49dollaridahoregisteredagent.com, activefilings.com, alabamaregisteredagent.com, ...
*(full list of 70+ omitted for brevity — available in bundle)*

This reveals NWRA's entire white-label partner ecosystem, which is likely business-sensitive information.

### Payment Processor Configuration

```javascript
VITE_PAYPAL_CLIENT_ID: "AfqJAG2r2gua-4xY1kqevB2pSgFx6SdRatldM_QU-UFRkR2djQSVJhu67U-Rtz_3u_KQ3zavDkDwTvI1"
```

## Risk Assessment

1. **Attack Surface Mapping**: The exposed internal hostnames allow targeted reconnaissance against 20+ internal services, some of which are unauthenticated or have weaker security than customer-facing endpoints.

2. **KC Impersonation Feature Discovery**: The `IMPERSONATION_ORIGIN` hints at a support tool that allows admins to impersonate users. If this feature is accessible with standard CS credentials, it represents a privilege escalation path.

3. **Partner Network Exposure**: The 70+ partner domains provide business intelligence about NWRA's white-label operations.

4. **Build Path Disclosure**: The full build hash and version path `builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b` is exposed, allowing historical bundle retrieval.

## Remediation

1. Move internal service URLs to backend-proxied configuration or environment-specific secrets management
2. Remove `VITE_KC_IMPERSONATION_ORIGIN` from client-side config
3. Consider obfuscating partner domain lists or serving them via authenticated API
4. Use build-time injection for environment-specific variables that shouldn't be public
