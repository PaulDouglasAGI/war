# Report 22: OAP White-Label Subdomain Disclosure and Additional Attack Surface

## Summary

Multiple previously undisclosed subdomains on `onlineaccount.net` are publicly accessible and expose the same unauthenticated API endpoints as the primary NWRA portal. These include white-label branded instances (`nch.onlineaccount.net`, `singlefiletechnologies.onlineaccount.net`), an OAP customer portal variant (`accounts.onlineaccount.net`), and the OAP API backend (`api.onlineaccount.net`). The OAP API backend additionally exposes the legacy session authentication endpoint and admin API paths (returning 403, confirming existence).

## Affected Hosts

- `https://nch.onlineaccount.net`
- `https://singlefiletechnologies.onlineaccount.net`
- `https://accounts.onlineaccount.net`
- `https://api.onlineaccount.net`

## Discovery Method

Subdomain enumeration via the CT frontend JavaScript bundle (`index.js`) which contained these hostnames in VITE configuration variables. These were NOT previously known or documented publicly.

## Vulnerability Details

### 1. White-Label Portal Instances Expose Feature Flags (All Hosts)

All four newly discovered subdomains expose the unauthenticated `/api/v1/features` endpoint:

```bash
curl https://nch.onlineaccount.net/api/v1/features
→ HTTP 200, 270 internal feature flags

curl https://api.onlineaccount.net/api/v1/features  
→ HTTP 200, 270 internal feature flags

curl https://accounts.onlineaccount.net/api/v1/features
→ HTTP 200, 270 internal feature flags
```

This extends the scope of Finding 13 (unauthenticated feature flag disclosure) to multiple OAP subdomains. The same 270 internal feature flags are exposed, including tokenizer architecture details, MCP admin capabilities, and payment provider integrations.

### 2. Legacy Session Authentication Endpoint Active on OAP API

`api.onlineaccount.net/api/v1/session` accepts POST requests and processes authentication:

```bash
curl -X POST https://api.onlineaccount.net/api/v1/session \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com","password":"wrongpassword"}'
→ HTTP 200, {"success":false,"messages":"incorrect credentials"}
```

This is distinct from the NWRA legacy session endpoint (Finding 15) — the OAP legacy authentication system appears to be on a separate backend (`api.onlineaccount.net`). The OAP uses a different response format (`{"success":false,"messages":"..."}`) from the NWRA backend (`{"errors":["..."]}`), suggesting a different codebase.

The endpoint processes credentials and returns a different response for invalid credentials vs. nonexistent accounts — this warrants testing for user enumeration (testing confirmed both return "incorrect credentials," suggesting no enumeration; however, the OAP user database may differ from NWRA's KC-based database and legacy OAP accounts may still exist).

### 3. OAP Admin API Paths Confirmed Active (via 403)

`api.onlineaccount.net` returns HTTP 403 (not 404) for admin API paths, confirming they exist:

```
GET  /api/v1/admin               → HTTP 403
GET  /api/v1/admin/reports       → HTTP 403
GET  /api/v1/admin/financial_report → HTTP 403
GET  /api/v1/admin/account       → HTTP 403
GET  /api/v1/reset_password      → HTTP 403
GET  /api/v1/account             → HTTP 403
```

This extends Finding 16 (admin financial endpoint disclosure) to the OAP (`onlineaccount.net`) infrastructure.

### 4. White-Label Brand Names Disclosed

The subdomains themselves reveal white-label partner names:
- `nch.onlineaccount.net` — NCH (Nevada Corporate Headquarters) — a white-label partner
- `singlefiletechnologies.onlineaccount.net` — Single File Technologies — a white-label partner

Both serve identical OAP portal instances (same HTML content-length: 9131, same nginx Last-Modified timestamp), confirming they share the same NWRA OAP backend infrastructure. These white-label partnerships were not previously publicly known from official sources.

### 5. Guest Compliance Filings Endpoint Active on OAP

The unauthenticated guest endpoint from Finding (unauthenticated API access) is also active on the OAP:

```bash
curl https://api.onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings
→ HTTP 200
```

## Steps to Reproduce

```bash
# White-label subdomain feature flag disclosure
curl https://nch.onlineaccount.net/api/v1/features | jq 'length'
# → 270

# OAP legacy auth endpoint
curl -X POST https://api.onlineaccount.net/api/v1/session \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com","password":"test"}'
# → {"success":false,"messages":"incorrect credentials"}

# OAP admin API path existence confirmation
curl -D - https://api.onlineaccount.net/api/v1/admin
# → HTTP 403 (not 404 — endpoint exists but requires auth)

# White-label brand disclosure
curl -D - https://nch.onlineaccount.net/
curl -D - https://singlefiletechnologies.onlineaccount.net/
# → HTTP 200, identical OAP portals
```

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N**
**Score: 5.3 (Medium)**

For the white-label brand disclosure and subdomain enumeration: Low severity.
For the OAP legacy auth endpoint: Medium (see Finding 15 for CVSS rationale).

## Recommendations

1. Restrict `/api/v1/features` to authenticated requests across ALL subdomains and OAP portal variants
2. Apply consistent access controls across NWRA, CT, and OAP API backends
3. Remove OAP admin paths from internet-accessible endpoints or add authentication at the CDN/proxy layer
4. Restrict white-label subdomain enumeration — consider wildcard DNS with identical responses rather than branded subdomains

## Related Findings

- Finding 13: `/api/v1/features` unauthenticated disclosure (original finding)
- Finding 15: Legacy auth endpoint `POST /api/v1/session` (extended to OAP here)
- Finding 16: Admin financial endpoints disclosed (extended to OAP here)
- Finding 20: Tokenizer subdomain exposure
