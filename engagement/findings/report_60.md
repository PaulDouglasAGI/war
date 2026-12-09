# Report 60: CORS Wildcard-Suffix Bypass Extends to two.onlineaccount.net

## Summary

The CORS Origin reflection vulnerability previously documented on `accounts.northwestregisteredagent.com` (ONA v3 API) also affects `two.onlineaccount.net`, a second live ONA v2 instance. The affected host reflects any `Origin` ending in `.onlineaccount.net` or `.corporatetools.com` with `Access-Control-Allow-Credentials: true`, allowing attacker-controlled subdomains to make cross-origin credentialed requests to the API. This confirms the issue is systemic across the ONA infrastructure rather than isolated to a single host.

## Affected Assets

- `two.onlineaccount.net` (in-scope: `onlineaccount.net`)
- `accounts.northwestregisteredagent.com` (confirmed affected — previously documented)

## Steps to Reproduce

```bash
# Arbitrary subdomain of .onlineaccount.net reflects with credentials: true
curl -si \
  -H "Origin: https://evil.onlineaccount.net" \
  "https://two.onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings"
```

Response headers:
```
access-control-allow-origin: https://evil.onlineaccount.net
access-control-allow-methods: GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS
access-control-allow-credentials: true
access-control-max-age: 7200
vary: Origin
```

```bash
# .corporatetools.com suffix also reflected
curl -si \
  -H "Origin: https://evil.corporatetools.com" \
  "https://two.onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings"
```

Response headers:
```
access-control-allow-origin: https://evil.corporatetools.com
access-control-allow-credentials: true
```

```bash
# Preflight (OPTIONS) also returns the bypass
curl -si \
  -H "Origin: https://evil.onlineaccount.net" \
  -H "Access-Control-Request-Method: GET" \
  -X OPTIONS \
  "https://two.onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings"
```

## Confirmed Reflected Origins on two.onlineaccount.net

| Origin pattern | Reflected | With credentials |
|---|---|---|
| `https://evil.onlineaccount.net` | ✅ YES | ✅ YES |
| `https://evil.corporatetools.com` | ✅ YES | ✅ YES |
| `https://evil.northwestregisteredagent.com` | ❌ NO | — |
| `https://evil.onlineaccount-payments.com` | ❌ NO | — |
| `https://onlineaccount.net.evil.com` (subdomain takeover bypass) | ❌ NO | — |

**Note**: `two.onlineaccount.net` reflects slightly fewer origins than `accounts.northwestregisteredagent.com` (which also reflects `*.northwestregisteredagent.com`), confirming each host has its own misconfigured allowlist.

## Confirmed Unauthenticated Endpoint on two.onlineaccount.net

```bash
GET https://two.onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings
→ {"success":true,"result":[]}  (HTTP 200, no authentication required)
```

The same unauthenticated compliance filings endpoint that exists on `accounts.northwestregisteredagent.com` is also present on `two.onlineaccount.net`.

## Impact

An attacker who can serve JavaScript from any subdomain of `onlineaccount.net` or `corporatetools.com` (e.g., via subdomain takeover, XSS on a subdomain, or a misconfigured developer/staging subdomain) can:

1. Use the CORS bypass to make authenticated credentialed API requests to `two.onlineaccount.net` on behalf of a logged-in victim visiting the attacker-controlled subdomain
2. Exfiltrate all ONA v2 account data accessible to the victim's session (invoices, registrations, compliance filings, company data, payment methods)

The 126 white-label domains disclosed in Report 59 (`TRUSTED_ISSUER_DOMAINS`) include many subdomains that could be targets for takeover or XSS, expanding the realistic attack surface for this CORS bypass.

## CVSS Score

**CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:C/C:H/I:L/A:N — 7.1 (High)**

Same scoring as the base CORS suffix match report, confirming the systemic nature of the issue.

## Recommended Remediation

Same as the base finding: replace suffix-match CORS logic with an explicit, static allowlist of trusted origins. Apply the fix consistently to all ONA instances including `two.onlineaccount.net`.

## Related Findings

- Original CORS suffix match (previously documented on `accounts.northwestregisteredagent.com`)
- Report 57: Live chat `v2-chat.corporatetools.com` CORS bypass (same pattern on CT infrastructure)
