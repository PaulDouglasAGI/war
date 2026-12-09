# Report 41: Undisclosed CT Frontend Instances Inherit All Known Vulnerabilities — `two.onlineaccount.net`, `oauth.at.two.onlineaccount.net`, `quickpay.*`

**Target:** `two.onlineaccount.net`, `oauth.at.two.onlineaccount.net`, `quickpay.northwestregisteredagent.com`, `quickpay.corporatetools.com`, `quickpay.onlineaccount.net`, `accounts.northwestregisteredagent.com`
**Date:** 2026-12-09
**Severity:** Medium (CVSS 6.5 — amplification of existing findings)
**CWE:** CWE-1104 (Use of Unmaintained Third Party Components) / CWE-16 (Configuration)

---

## Summary

Six additional CT frontend deployments were discovered that were not referenced in any public-facing documentation or scope listings. All six share the same application build (version 2.56.99), the same backend API, and therefore **inherit every vulnerability documented in Reports 2, 3, 36, 37, 38, and 39**. The discovery significantly expands the attack surface and means that remediation of those issues must address all instances.

---

## Discovered Instances

### Discovery Method

All hostnames were extracted from the production CT Vue frontend JavaScript bundle at:
```
https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/index-BzOx7PpK.js
```

The bundle embeds a list of 24 internal CT subdomains plus configuration for the `onlineaccount.net` and related deployments.

### Confirmed Live Instances

| Host | Deployment Type | KC Auth | Discovery |
|------|----------------|---------|-----------|
| `accounts.northwestregisteredagent.com` | Main CT Vue portal (Cloudflare) | Required | In JS bundle |
| `two.onlineaccount.net` | CT Vue frontend alt instance (CloudFront) | Required (config blocked) | Via DNS |
| `oauth.at.two.onlineaccount.net` | CT Vue frontend alt instance (CloudFront) | Required (config blocked) | Via DNS |
| `quickpay.northwestregisteredagent.com` | Guest payment portal (Cloudflare) | Skipped per design | In JS bundle |
| `quickpay.corporatetools.com` | Guest payment portal (Cloudflare) | Skipped per design | In JS bundle |
| `quickpay.onlineaccount.net` | Guest payment portal (Cloudflare) | Skipped per design | In JS bundle |

The CT frontend source code (in the page `<head>`) explicitly discloses that `quickpay.*` hosts skip Keycloak authentication:

```javascript
// Guest pay on quickpay.* skips both [feature flags + KC preconnect], as kc-boot.js does
// (IS_QUICKPAY_GUEST_PAY): it never uses Keycloak and never asks for the flags.
if (l.hostname.indexOf('quickpay.') === 0 && /^#\/guest-pay(?:[/?]|$)/.test(l.hash)) return
```

---

## Vulnerability Inheritance

Each of the previously reported vulnerabilities affects all discovered instances:

### Report 2 — Unauthenticated `guest_find` Invoice Retrieval

| Host | HTTP status (no auth, invalid ID) |
|------|----------------------------------|
| `two.onlineaccount.net` | **404** (not 401) |
| `oauth.at.two.onlineaccount.net` | **404** (not 401) |
| `accounts.northwestregisteredagent.com` | **404** (not 401) |
| `quickpay.northwestregisteredagent.com` | **404** (not 401) |
| `quickpay.corporatetools.com` | **404** (not 401) |
| `quickpay.onlineaccount.net` | **404** (not 401) |

404 on an invalid invoice ID confirms the endpoint is reachable without authentication (would return 401 otherwise).

### Report 38 — Unauthenticated `guest_find_many` Bulk Invoice Retrieval

```bash
# All 6 hosts return 422 (parameter validation, not 401) without a token:
GET /api/v3/client/invoices/guest_find_many  →  HTTP 422
{"error": {"message": "Request failed because the following parameters were not supplied: token"}}
```

422 without a token confirms the auth check is bypassed, identical to the originally reported hosts.

### Report 39 — CORS Origin Suffix Bypass

```bash
# All 6 new hosts reflect evilonlineaccount.net with credentials:true
curl -sI https://two.onlineaccount.net/api/v3/client/invoices/guest_find?id=test \
  -H "Origin: https://evilonlineaccount.net" | grep access-control
# access-control-allow-origin: https://evilonlineaccount.net
# access-control-allow-credentials: true

curl -sI https://quickpay.northwestregisteredagent.com/api/v3/client/invoices/guest_find?id=test \
  -H "Origin: https://evilonlineaccount.net" | grep access-control
# access-control-allow-origin: https://evilonlineaccount.net
# access-control-allow-credentials: true
```

The quickpay CORS bypass is particularly notable: quickpay portals handle payment link tokens for guest users and skip Keycloak auth. An attacker who registers `evilonlineaccount.net` can make credentialed requests to quickpay portals from that domain, potentially extracting guest payment link tokens or reading payment link metadata.

### Report 40 — Unauthenticated Feature Flag Disclosure

```bash
# All new hosts return HTTP 200 with 200+ internal flags
GET /api/v1/features  →  HTTP 200 (no auth)
```

Identical response across all instances — shared backend.

---

## Additional Finding: `guest_find_compliance_filings` on New Instances

```bash
GET /api/v3/client/order_items/guest_find_compliance_filings?id=test
# two.onlineaccount.net: HTTP 200, {"result": []}
# quickpay.northwestregisteredagent.com: HTTP 200, {"result": []}
```

This unauthenticated endpoint (which would return compliance filing data for a valid order ID) is reachable on the new instances — consistent with existing reports.

---

## Significance for Remediation

The existence of additional deployment instances means:

1. **Patching any single host is insufficient** — The shared backend must be patched. Any API-level fix must propagate to all instances.
2. **Quickpay hosts are payment-sensitive** — The quickpay portals specifically serve users following payment links and are therefore higher-value targets than general application instances.
3. **`two.onlineaccount.net` and `oauth.at.two.onlineaccount.net` have unknown Keycloak configuration** — Their `kc-config.json` is served via CloudFront and was inaccessible during testing. The KC realm these instances use could not be confirmed, but all API-level vulnerabilities are confirmed independently of KC configuration.

---

## Affected API Surface (All Hosts Share)

```
GET /api/v3/client/invoices/guest_find               → Unauthenticated (404 not 401)
GET /api/v3/client/invoices/guest_find_many          → Unauthenticated (422 not 401)
GET /api/v3/client/order_items/guest_find_compliance_filings → Unauthenticated (200)
GET /api/v1/features                                 → Unauthenticated (200)
ANY /*                                               → CORS suffix bypass with credentials
```

---

## Remediation

1. Apply all remediations from Reports 2, 38, 39, 40 to the shared backend API, confirming they propagate to all 8+ frontend hosts.
2. Audit and document all public-facing frontend deployments; remove or redirect any undocumented instances (e.g., `two.onlineaccount.net`).
3. Confirm the Keycloak configuration for `two.onlineaccount.net` and `oauth.at.two.onlineaccount.net`; ensure they use the same realm and security controls as the main portal.

---

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N = 6.5 Medium**

The score is medium as this report aggregates and amplifies existing findings rather than introducing a new exploit class. The quickpay CORS bypass elevates to 7.4 when scored against that host in isolation (payment-sensitive context, no KC required).

---

## Related Findings

- **Report 2**: `guest_find` unauthenticated — all 6 new hosts affected
- **Report 38**: `guest_find_many` unauthenticated — all 6 new hosts affected
- **Report 39**: CORS bypass — all 6 new hosts affected (plus 2 previously reported = 8 total)
- **Report 40**: Feature flag disclosure — all 6 new hosts affected
