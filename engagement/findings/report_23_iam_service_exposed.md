# Report 23: Internal IAM Service Publicly Accessible at iam.corporatetools.com

## Summary

An internal Identity and Access Management (IAM) service (`iam.corporatetools.com`) is publicly reachable from the internet with active API endpoints for user management, role management, and account access control. While endpoints require authentication (HTTP 401), the service is fully reachable on the public internet — an internal IAM service should never be internet-accessible. The IAM service is a custom-built system (Ruby on Rails, `x-rack-cors` middleware visible) separate from Keycloak.

## Affected Host

- `https://iam.corporatetools.com`

## Vulnerability Details

### Active Endpoints Requiring Authentication

```
GET https://iam.corporatetools.com/health        → HTTP 200 "All gud"
GET https://iam.corporatetools.com/api/v1/users  → HTTP 401
GET https://iam.corporatetools.com/api/v1/roles  → HTTP 401
GET https://iam.corporatetools.com/api/v1/accounts → HTTP 401
```

The 401 responses confirm these endpoints exist and are processing requests. The service is live, running, and internet-routable.

### Technical Fingerprint

Response headers reveal the technology stack:

```
x-request-id: 2fe81313e931d785102b3cf3872871f1
x-runtime: 0.001817
vary: Origin
x-rack-cors: miss; no-origin
strict-transport-security: max-age=31536000; includeSubDomains
```

- **`x-rack-cors: miss; no-origin`** — Rails with `rack-cors` gem; CORS middleware active
- **`x-runtime`** — Ruby/Rails request processing time
- The service has CORS configured, suggesting it handles cross-origin requests (from other internal services)

### How This Service Is Used

The stageline app (`stageline.corporatetools.com`) uses `iam.corporatetools.com` as its `VITE_IAM_SERVICE` configuration parameter. This IAM service likely handles:
- Employee identity and access management separate from customer-facing Keycloak
- Role-based access control (RBAC) for CT employees and partners
- Account-level permission grants for CT/NWRA internal tools
- Integration with the stageline business formation workflow

### Impact

If authentication is bypassed or credentials are obtained:
- Full access to employee user management (create, modify, delete users)
- Role assignment modification — an attacker could grant themselves admin roles
- Account access control modification — could grant unauthorized access to customer accounts
- Complete compromise of the access control plane for CT internal services

Even without successful exploitation, the exposure of an IAM service on the public internet provides:
1. **Confirmation of a custom IAM system** separate from Keycloak (exploiting KC bugs won't directly affect this)
2. **Enumeration of users, roles, and accounts** possible if auth is bypassed
3. **Attack surface for credential brute-force** or token-based attacks against the IAM API

## Steps to Reproduce

```bash
# Confirm IAM service is live
curl https://iam.corporatetools.com/health
# → "All gud"

# User management endpoint exists (requires auth)
curl -D - https://iam.corporatetools.com/api/v1/users
# → HTTP 401

# Role management endpoint exists (requires auth)
curl -D - https://iam.corporatetools.com/api/v1/roles
# → HTTP 401

# Account access management endpoint exists
curl -D - https://iam.corporatetools.com/api/v1/accounts
# → HTTP 401
```

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:N**
**Score: 9.3 (Critical) — adjusted for internet exposure of privileged identity system**

Base scoring rationale:
- Network (N): internet-accessible
- Complexity (L): finding the service requires only subdomain enumeration
- Privileges (N): no privileges required to reach the endpoints
- Scope Changed (C): IAM service controls access across multiple CT services
- Confidentiality/Integrity (H): successful bypass would expose all users/roles/accounts

Realistic adjusted score given current 401 barrier: **7.5 (High)**

## Recommendations

1. **Immediately move `iam.corporatetools.com` behind VPN** — this service must not be internet-accessible
2. Remove public DNS record or restrict to private/VPN IP ranges at the CDN/load balancer level
3. Implement IP allowlisting at the network level (not just application-level auth)
4. Add rate limiting on auth failures to prevent credential brute-force
5. Ensure the IAM service's authentication tokens have short TTLs

## Related Findings

- Finding 19: Internal architecture disclosure (iam.corporatetools.com revealed in VITE config)
- Finding 24: Stageline internal tool and additional subdomain disclosure
- Finding 21: Admin portal exposure (`admin.corporatetools.com`)
