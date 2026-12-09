# Report 64: Sentry DSN Hardcoded in Public JavaScript Bundle Enables Monitoring Poisoning

**Target:** `accounts.northwestregisteredagent.com` (CT frontend application)  
**Date:** 2026-12-09  
**Severity:** Low (CVSS 4.3)  
**Type:** Information Disclosure / Sensitive Key Exposure  

## CVSS v3.1 Score: 4.3 Low

```
AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N
```

## Summary

The CT frontend JavaScript bundle at `accounts.northwestregisteredagent.com` contains a hardcoded Sentry DSN (Data Source Name) in the publicly accessible JavaScript bundle. This DSN enables any external party to submit fake error events to Corporate Tools' Sentry error monitoring project, potentially poisoning incident alerts, flooding error queues, and obscuring real application errors.

## Technical Details

The Sentry DSN is embedded as a VITE build variable in the production JavaScript bundle:

**Bundle path:** `https://ct-frontend.corporatetools.com/builds/2.56.106/5e108a7f890ece45ff24ed307473b811702e3369/assets/main-*.js`

**Exposed DSN:**
```
VITE_SENTRY_DSN:"https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144"
```

**Parsed components:**
- Public Key: `19ecbe5465046189617cfe92bbf62d3d`
- Ingest Host: `o209361.ingest.us.sentry.io`
- Project ID: `4510801568006144`

This DSN allows unauthenticated HTTP POST requests to Sentry's ingest endpoint to submit error events under CT's project.

### Proof of Concept

An attacker can submit fake Sentry events to CT's monitoring:

```bash
curl -X POST "https://o209361.ingest.us.sentry.io/api/4510801568006144/store/" \
  -H "X-Sentry-Auth: Sentry sentry_version=7, sentry_key=19ecbe5465046189617cfe92bbf62d3d" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "FAKE: Critical payment processing failure",
    "level": "fatal",
    "timestamp": "2026-12-09T23:00:00.000Z",
    "platform": "javascript",
    "exception": {
      "values": [{
        "type": "PaymentError",
        "value": "Injected fake critical error to test monitoring"
      }]
    }
  }'
```

## Impact

1. **Alert Flooding**: An attacker can submit thousands of fake error events to CT's Sentry project, overwhelming error dashboards and obscuring legitimate production incidents.

2. **Alert Fatigue**: Engineering teams may begin ignoring alerts if they appear as duplicates or noise from injected events.

3. **Incident Response Confusion**: During a real incident, injected fake errors could mislead engineers about the nature or source of an issue.

4. **Competitive Intelligence**: While the DSN itself is write-only, it confirms CT uses Sentry for error monitoring with project ID `4510801568006144`, which reveals their monitoring infrastructure.

5. **Build Fingerprinting**: The bundle path reveals the current deployed build version (`2.56.106`) and commit hash (`5e108a7f890ece45ff24ed307473b811702e3369`), useful for version-specific vulnerability targeting.

**Note:** Standard Sentry DSNs are write-only by design — they do NOT allow reading other users' session data or existing error events. This is a known Sentry architecture design. However, the monitoring poisoning attack remains a valid concern.

## Context: Multiple Bundles Affected

The Sentry DSN appears in multiple CT frontend JS bundles:
- Main CT application bundle (`main-*.js`)
- MCP Signup bundle (`McpSignup-d1CI57mK.js`, via `SENTRY_RELEASE` debug id)
- GuestPay bundle (`GuestPay-BYQ33I6M.js`, via `SENTRY_RELEASE` debug id)

All use the same Sentry project, suggesting a shared DSN across the entire CT frontend platform.

## Remediation

1. **Rotate the DSN**: Invalidate the current Sentry DSN and generate a new one. CT can do this in Sentry's project settings.

2. **Implement Sentry allowlisting**: Configure the Sentry project to only accept events from verified CT domains via Sentry's "Allowed Domains" setting, which rejects events from unauthorized origins.

3. **Consider server-side Sentry relay**: Route Sentry events through CT's own backend proxy rather than directly to Sentry's ingestion endpoint, keeping the actual DSN server-side only.

**Note:** While this vulnerability has limited impact (write-only Sentry access), it represents a configuration hardening opportunity. The DSN rotation recommendation is straightforward and low-risk.
