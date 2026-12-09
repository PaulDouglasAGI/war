# Finding 18: Sentry DSN Exposed in Public Frontend JavaScript Bundle

**Date**: 2026-12-09
**Target**: ct-frontend.corporatetools.com (via accounts.northwestregisteredagent.com)
**Severity**: Medium
**CVSS Score**: 5.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N)
**CWE**: CWE-312 (Cleartext Storage of Sensitive Information)

## Summary

The production Sentry DSN (Data Source Name) for Corporate Tools' error monitoring platform is hardcoded in the publicly accessible frontend JavaScript bundle. This DSN contains a secret key and allows unauthenticated submission of arbitrary error events to their Sentry project, enabling alert flooding, signal-to-noise attacks against their security monitoring, and potential access to the Sentry project's error data.

## Technical Details

### Exposed Secret

Found in: `ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js`

```javascript
VITE_SENTRY_DSN:"https://19ecbe5465046189617cfe92bbf62d3d@o209361.ingest.us.sentry.io/4510801568006144"
```

**DSN Breakdown:**
- Sentry Key: `19ecbe5465046189617cfe92bbf62d3d` (secret token)
- Sentry Organization: `o209361`
- Sentry Project: `4510801568006144`
- Ingest URL: `sentry.io` (Sentry's cloud)

### Impact of Exposed DSN

1. **Error Event Injection**: The DSN is used to authenticate error submissions. Anyone with the DSN can submit arbitrary `{"message":"...", "extra":{...}}` error payloads to CT's Sentry project, potentially:
   - Flooding their error queue to mask real errors
   - Injecting misleading error messages that consume engineering time
   - Creating noise in security alerts

2. **Issue Enumeration (some DSN permission levels)**: Certain Sentry versions allow DSN tokens to be used to call the Sentry API's `GET /api/0/projects/{org}/{project}/issues/` endpoint. If this DSN has non-write-only scope, it could allow reading error messages that may contain sensitive data (stack traces, user IDs, session tokens, internal paths).

3. **Alert Fatigue Attack**: Injecting thousands of artificial errors could desensitize the team to real critical alerts.

### Proof of Concept

```bash
# Submit a fake error event using the exposed DSN
curl -s https://sentry.io/api/4510801568006144/store/ \
  -H "Content-Type: application/json" \
  -H "X-Sentry-Auth: Sentry sentry_version=7, sentry_client=sentry-javascript/7.0.0, sentry_key=19ecbe5465046189617cfe92bbf62d3d" \
  -d '{
    "event_id": "00000000000000000000000000000001",
    "timestamp": "2026-12-09T00:00:00Z",
    "message": "Security test - Sentry DSN exposure verification",
    "level": "error",
    "logger": "javascript",
    "tags": {"security_test": "true"}
  }'
```
*(PoC described but NOT executed to avoid interference with production monitoring)*

## Additional Information Disclosed in Bundle

The same bundle also exposes:
- **PayPal Client ID**: `AfqJAG2r2gua-4xY1kqevB2pSgFx6SdRatldM_QU-UFRkR2djQSVJhu67U-Rtz_3u_KQ3zavDkDwTvI1`
- **Internal service URLs** (see Finding 19)
- **KC_PORTAL_ID**: `606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1`

## Remediation

1. **Immediate**: Rotate/invalidate the exposed Sentry DSN and generate a new one
2. Configure Sentry DSN as server-side only or use a Sentry relay/tunnel that proxies events (hides the real DSN from clients)
3. Remove the DSN from frontend build artifacts; instead use Sentry's [Tunnel feature](https://docs.sentry.io/platforms/javascript/troubleshooting/#using-the-tunnel-option) to proxy events through your own server
4. Conduct a 90-day review of Sentry errors for any anomalous/injected events
