# Report 72: Stageline SPA JS Bundle Discloses Internal Service Architecture (12+ Internal Services)

**Program:** NW Registered Agent / Corporate Tools (HackerOne)  
**Asset:** stageline.corporatetools.com  
**Severity:** Low  
**CVSS Score:** 5.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**Status:** New  

---

## Summary

The internal Stageline application at `stageline.corporatetools.com` serves a publicly accessible JavaScript bundle containing hardcoded URLs for 12+ internal production services, their corresponding staging variants, and two internal test/lab environments (`testlab.corporatetools.com`). An unauthenticated attacker can retrieve the full internal service map by downloading the SPA bundle with no credentials.

---

## Vulnerability Details

**Endpoint:** `GET https://stageline.corporatetools.com/assets/index-Czklp35x.js`  
**Authentication Required:** None  
**Bundle Size:** 2,533,380 bytes (2.4 MB)

---

## Proof of Concept

```bash
# Discover the bundle path from the SPA index
curl -s https://stageline.corporatetools.com/ | grep -o 'src="[^"]*"'
# Returns: src="/assets/index-Czklp35x.js"

# Download and extract internal URLs
curl -s https://stageline.corporatetools.com/assets/index-Czklp35x.js | \
  grep -oP '"https?://[^"]+(?:corporatetools|northwestregisteredagent|onlineaccount)[^"]*"' | sort -u
```

---

## Internal Services Disclosed

### Production Services

| Service URL | Description |
|-------------|-------------|
| `https://stageline-api.corporatetools.com` | Stageline Rails backend API |
| `https://notifications.corporatetools.com` | Notification delivery service |
| `https://admin.corporatetools.com` | Admin application |
| `https://ct-reports.corporatetools.com/reports` | Reporting service |
| `https://matomo.corporatetools.com` | Matomo analytics platform |
| `https://v2.corporatetools.com` | V2 application |
| `https://workflows.corporatetools.com` | Workflow automation service |
| `https://iam.corporatetools.com` | IAM/authorization service |
| `https://id.corporatetools.com/auth` | Keycloak SSO |
| `https://two.onlineaccount.net` | ONA instance (confirmed in-scope) |
| `https://onlineaccount.net` | Main ONA domain |

### Staging Environments

| URL | Notes |
|-----|-------|
| `https://stageline-staging.corporatetools.com` | Stageline staging |
| `https://admin-staging.corporatetools.com` | Admin staging |
| `https://notifications-staging.corporatetools.com` | Notifications staging |
| `https://ct-reports.staging.corporatetools.com` | Reports staging |
| `https://v2-staging.corporatetools.com` | V2 staging |
| `https://workflows-staging.corporatetools.com` | Workflows staging |
| `https://one.staging.corporatetools.com` | ONA staging instance 1 |
| `https://two.staging.corporatetools.com` | ONA staging instance 2 |

### Test/Lab Environments

| URL | Notes |
|-----|-------|
| `https://two.test-6.testlab.corporatetools.com` | Test environment (IP restricted) |
| `https://two.test-risingwave.testlab.corporatetools.com` | RisingWave test environment |

---

## Internal Role Names Disclosed

The bundle also exposes internal role/permission names used in the stageline access control system:

```javascript
hasRole("stageline_admin")
hasRole("stageline_agent")
hasRole("stageline_dataset_builder")
hasRole("stageline_dev")
hasRole("access_manager")
```

These role names enable targeted privilege escalation attempts if authentication is ever compromised.

---

## Additional Findings from Bundle

1. **`stageline_dataset_builder` role** — References to "Rising Wave" (RisingWave DB), suggesting use of a streaming database for analytics
2. **`/api/v1/stage_manager`** — Internal stage manager API endpoint in the SPA
3. **`/chat/stream`** — SSE streaming AI chat endpoint served by stageline-api
4. **Internal AI chat feature** — The SPA references `/chat`, `/chat/threads`, `/chat/attachments`, `/chat/transcriptions`, `/chat/runs` — an internal AI-powered customer support chat system

---

## Impact

An attacker who discovers `stageline.corporatetools.com` obtains:
1. **Complete service map** — 12+ production hostnames not publicly documented
2. **Staging environment URLs** — Staging environments often have weaker WAF rules, different auth requirements, or test data
3. **Test environment hostnames** — `testlab.corporatetools.com` subdomain and naming patterns confirmed
4. **Role enumeration** — Internal RBAC role names for targeted privilege escalation

---

## Steps to Reproduce

1. Visit `https://stageline.corporatetools.com/`
2. Observe `<script type="module" src="/assets/index-Czklp35x.js">` in page source
3. Download the bundle: `curl https://stageline.corporatetools.com/assets/index-Czklp35x.js`
4. Extract URLs: `grep -oP '"https://[^"]+(corporatetools|northwestregisteredagent)[^"]*"' bundle.js | sort -u`

---

## Affected Assets

- `stageline.corporatetools.com` (primary — serves the bundle)
- All 12 internal service URLs exposed by the bundle

---

## Recommendations

1. **Do not hardcode internal service URLs in client-side JavaScript bundles.** Use runtime configuration injection (server-side rendered variables or authenticated config endpoints) for internal service locations.
2. **Audit staging and testlab environments** for weaker security postures than production.
3. **Consider whether `stageline.corporatetools.com` should be publicly accessible** at all — if it is an internal tool, restrict access by IP allowlist or require VPN.
4. **Role names** should not be client-side strings — use opaque permission IDs if roles must be referenced in JS.

---

## Researcher Notes

- `stageline.corporatetools.com` is served by nginx (not behind CloudFront), making the bundle directly accessible
- `two.test-6.testlab.corporatetools.com` and `two.test-risingwave.testlab.corporatetools.com` both resolve and return HTTP 403 (IP-restricted, confirming they exist)
- This is a companion finding to Report 70 (`builder.corporatetools.com` env-config disclosure) — both SPAs expose their internal service maps with no authentication
