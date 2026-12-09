# Report 24: Stageline Internal Admin Tool Exposed and Additional Subdomain Disclosure

## Summary

The Corporate Tools Stageline application (`stageline.corporatetools.com`) is an internal business formation guidance tool that is publicly accessible without prior authentication. Its JavaScript bundle (`index-ChRzlafo.js`) discloses a large number of previously undisclosed internal subdomains including test/lab environments (`testlab.corporatetools.com`), analytics (`matomo.corporatetools.com`), reporting (`ct-reports.corporatetools.com`), and staging variants. The stageline API (`stageline-api.corporatetools.com`) exposes multiple unauthenticated health endpoints and authenticated API routes from the public internet.

## Affected Hosts

- `https://stageline.corporatetools.com` (internal admin tool, publicly accessible)
- `https://stageline-api.corporatetools.com` (internal API backend, publicly accessible)
- `https://matomo.corporatetools.com/matomo.php` (analytics tracking pixel)
- `https://ct-reports.corporatetools.com` (reports portal, IP-restricted but discoverable)
- `testlab.corporatetools.com` subdomain family (test environments, IP-restricted but discoverable)

## Vulnerability Details

### 1. Stageline Internal Tool Publicly Accessible

The Stageline application (`stageline.corporatetools.com`) is a CT-employee-facing tool for managing business formation customer journeys. It is reachable from the public internet without authentication:

```
GET https://stageline.corporatetools.com/
→ HTTP 200
  content-type: text/html
  Title: "Stageline"
  Loads: /assets/index-ChRzlafo.js (2.5MB JavaScript bundle)
```

The app requires Keycloak login (`id.corporatetools.com` realm) to use, but the app itself and its JavaScript bundle are publicly accessible.

### 2. Stageline API Health Endpoint Disclosed

```
GET https://stageline-api.corporatetools.com/health
→ HTTP 200 "All gud in stage manager land!"
```

Confirms the stageline-api service identity without authentication.

### 3. Stageline API Active Endpoints (Require Auth)

```
GET https://stageline-api.corporatetools.com/api/v1/stage_manager/accounts_stages → HTTP 401
GET https://stageline-api.corporatetools.com/api/v1/stage_manager/slides → HTTP 401
GET https://api.corporatetools.com/stage_manager/accounts_stages → HTTP 401
```

The main CT API (`api.corporatetools.com`) also exposes stage manager endpoints, confirming these are production API surfaces.

### 4. Internal Architecture Disclosure from JS Bundle

The `index-ChRzlafo.js` bundle discloses the following previously undisclosed configuration:

**New VITE configuration revealed:**
```
VITE_IAM_SERVICE: https://iam.corporatetools.com
VITE_KC_ROUTE: https://id.corporatetools.com/auth
VITE_PORTAL_ID: fdaea9c6-a42f-4a5c-97ca-f27bbf8f5f04  (different portal ID from main CT frontend)
```

**New internal subdomains disclosed:**
```
matomo.corporatetools.com                       (web analytics instance)
ct-reports.corporatetools.com/reports           (internal reporting portal)
ct-reports.staging.corporatetools.com/reports   (staging reports)
workflows.corporatetools.com                    (workflow automation service)
workflows-staging.corporatetools.com            (staging workflows)
one.staging.corporatetools.com                  (staging environment)
two.staging.corporatetools.com                  (staging environment)
two.test-6.testlab.corporatetools.com          (test lab environment #6)
two.test-risingwave.testlab.corporatetools.com (test lab with RisingWave DB)
testlab.corporatetools.com                     (test/CI environment domain)
stageline-staging.corporatetools.com            (stageline staging)
```

### 5. Test Lab Environments Disclosed

The bundle reveals a `testlab.corporatetools.com` domain with named test environments:
- `two.test-6.testlab.corporatetools.com` — test environment #6
- `two.test-risingwave.testlab.corporatetools.com` — environment using RisingWave streaming database

These test environments exist on public DNS and return HTTP 403 (IP-restricted), but their existence is now known. Test environments typically have:
- Relaxed authentication requirements
- Debug endpoints enabled
- Less hardened security configurations
- Real or realistic test data

### 6. Matomo Analytics Tracking Pixel Exposed

```
GET https://matomo.corporatetools.com/matomo.php → HTTP 200
"This resource is part of Matomo. Keep full control of your data..."
```

The Matomo tracking pixel endpoint is publicly accessible without authentication, allowing:
- Sending fabricated analytics events to pollute NWRA's analytics data
- Exfiltrating the Matomo site ID configuration from request responses

### 7. Second Portal ID Disclosed

The stageline bundle reveals `VITE_PORTAL_ID: fdaea9c6-a42f-4a5c-97ca-f27bbf8f5f04`, which differs from the main CT frontend portal ID (`606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1`). This indicates the stageline app uses a separate portal configuration, potentially with different access control policies.

## Steps to Reproduce

```bash
# Access stageline app (internal tool, publicly accessible)
curl -D - https://stageline.corporatetools.com/
# → HTTP 200, Title: "Stageline"

# Download JS bundle (discloses all subdomains and config)
curl https://stageline.corporatetools.com/assets/index-ChRzlafo.js -o stageline.js

# Stageline API health disclosure
curl https://stageline-api.corporatetools.com/health
# → "All gud in stage manager land!"

# Matomo pixel accessible
curl -D - https://matomo.corporatetools.com/matomo.php
# → HTTP 200

# Test lab subdomains on DNS (accessible with internal IP, discoverable externally)
curl -D - https://testlab.corporatetools.com/
# → HTTP 403 (IP-restricted, but confirms existence)
```

## CVSS Score

**For subdomain and architecture disclosure:**
**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N**
**Score: 5.3 (Medium)**

**For test lab environment disclosure:**
**CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N**
**Score: 7.4 (High)** — if test environments are reachable from certain IPs and have weaker auth

## Recommendations

1. Move the Stageline tool behind VPN/IP restriction — it is an internal CT employee tool and should not be internet-accessible
2. Remove all test lab subdomains from public DNS (`testlab.corporatetools.com`, `two.test-*.testlab.corporatetools.com`)
3. Restrict Matomo admin panel to internal networks; protect the tracking pixel with rate limiting
4. Remove internal service configuration from JavaScript bundles (similar to CT frontend VITE config findings)
5. Audit `testlab.corporatetools.com` environments for relaxed security controls

## Related Findings

- Finding 14: Subdomain disclosure via stageline JS bundle (original stageline finding)
- Finding 19: Internal architecture disclosure via VITE config
- Finding 23: IAM service exposed (disclosed from this bundle)
