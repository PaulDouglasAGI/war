# Report 21: Admin Portal Subdomain Publicly Exposed at admin.corporatetools.com

## Summary

The Corporate Tools admin portal (`admin.corporatetools.com`) is publicly reachable from the internet and responds with structured error messages from CloudFront. While the service is currently restricted by a CloudFront IP allowlist (returning 403 `{"error":"access Denied"}` for all paths), the subdomain is internet-resolvable and reveals the existence of a privileged administrative interface. This represents an unnecessary attack surface reduction opportunity — an internal-only service should not have an internet-facing DNS record or CDN distribution.

## Affected Host

- `https://admin.corporatetools.com`

## Vulnerability Details

### Service Accessibility

The admin portal subdomain resolves publicly and responds via CloudFront CDN:

```
GET https://admin.corporatetools.com/
→ HTTP 403
  server: CloudFront
  x-cache: Error from cloudfront
  Content-Type: application/json
  Body: {"error":"access Denied"}

GET https://admin.corporatetools.com/login → HTTP 403 {"error":"access Denied"}
GET https://admin.corporatetools.com/health → HTTP 403 {"error":"access Denied"}
GET https://admin.corporatetools.com/api → HTTP 403 {"error":"access Denied"}
GET https://admin.corporatetools.com/swagger → HTTP 403 {"error":"access Denied"}
GET https://admin.corporatetools.com/.well-known/openid-configuration → HTTP 403 {"error":"access Denied"}
```

All paths return identical 403 responses with `{"error":"access Denied"}` — CloudFront is enforcing IP-based restrictions. The consistent JSON error format rather than CloudFront's default HTML error page indicates custom origin-level restrictions.

### Context

From the CT frontend JavaScript bundle (Finding 19), `admin-staging.corporatetools.com` was also identified as a known admin subdomain. The existence of both production (`admin.corporatetools.com`) and staging (`admin-staging.corporatetools.com`) admin subdomains on public DNS confirms a pattern of admin infrastructure being internet-accessible.

Feature flags from Finding 13 reveal admin-level MCP tools:
```json
"mcp_admin_company_tools": true,
"mcp_admin_phone_tools": true,
"mcp_admin_pod_tools": true
```

This confirms a privileged admin interface exists with capabilities beyond the customer-facing MCP server.

### Impact

1. **Subdomain enumeration confirms admin portal existence** — attackers can enumerate and monitor this subdomain
2. **CloudFront IP restriction is a single-layer control** — if misconfigured or if CloudFront origin is reachable via IP directly, the admin portal would be exposed
3. **If bypassed**, access to admin capabilities including company management, phone tools, and pod (agent) tools for all customers
4. **Staging admin portal** (`admin-staging.corporatetools.com`) may have weaker access controls than production

## Steps to Reproduce

```bash
# Admin portal is publicly reachable
curl -v https://admin.corporatetools.com/
# → HTTP 403, server: CloudFront, Body: {"error":"access Denied"}

# Staging variant (from JS bundle disclosure)
curl -v https://admin-staging.corporatetools.com/
```

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N**
**Score: 5.3 (Medium)**

Rationale: Admin portal is internet-accessible and discoverable. Current IP restriction mitigates direct exploitation but represents a single point of failure. Access would provide full administrative control over customer accounts.

## Recommendations

1. Remove the public DNS record for `admin.corporatetools.com` — admin portals should be on internal/VPN-only DNS
2. If CloudFront must be used, configure origin access with private VPC or CloudFront Functions for authentication before the IP check
3. Consider moving the admin portal to a non-guessable subdomain or completely private networking
4. Audit `admin-staging.corporatetools.com` for potentially weaker access controls

## Related Findings

- Finding 19: Internal architecture disclosure via VITE config (reveals admin-staging subdomain)
- Finding 13: Feature flags disclose admin MCP tool capabilities
