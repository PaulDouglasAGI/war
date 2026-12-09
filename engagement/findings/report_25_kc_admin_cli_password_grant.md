# Report 25: Keycloak admin-cli Client Enables Silent Password Grant on CT KC nwra Realm

## Summary

The `admin-cli` Keycloak client in the `nwra` realm on `id.corporatetools.com` accepts password grant (`grant_type=password`) from the public internet. This allows an attacker to silently authenticate as any user in the `nwra` realm using just their email/username and password, bypassing the normal OAuth authorization code flow with browser redirect. This enables automated credential brute-force attacks against CT/NWRA employee accounts without triggering browser-visible OAuth flows.

## Affected Host

- `https://id.corporatetools.com/auth/realms/nwra/protocol/openid-connect/token`
- Client: `admin-cli`

## Vulnerability Details

### admin-cli Password Grant Enabled

```bash
POST /auth/realms/nwra/protocol/openid-connect/token
Host: id.corporatetools.com
Content-Type: application/x-www-form-urlencoded

grant_type=password&client_id=admin-cli&username=VICTIM_EMAIL&password=VICTIM_PASSWORD
```

**Response for wrong credentials:**
```json
{"error":"invalid_grant","error_description":"Invalid user credentials"}
```

**Response for correct credentials would be:**
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR...",
  "expires_in": 60,
  "refresh_expires_in": 1800,
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR...",
  "token_type": "Bearer",
  "scope": "..."
}
```

The `invalid_grant - Invalid user credentials` response (not `unauthorized_client`) confirms that:
1. The `admin-cli` client IS allowed for password grant in this realm
2. The endpoint processes the request and validates credentials
3. This is the correct attack surface for a credential attack

### Comparison with Other Realms

| Realm / KC Instance | admin-cli password grant |
|---|---|
| `id.northwestregisteredagent.com` / `northwestregisteredagent.com` realm | `unauthorized_client` (BLOCKED) |
| `id.corporatetools.com` / `corptools` realm | `unauthorized_client` (BLOCKED) |
| `id.corporatetools.com` / `nwra` realm | `invalid_grant` (ALLOWED!) |
| `id.corporatetools.com` / `northwestregisteredagent.com` realm | (untested) |

The `nwra` realm on CT KC is uniquely misconfigured — it allows password grant via `admin-cli` while other realms properly disable it.

### What admin-cli Password Grant Enables

1. **Silent credential brute-force**: An attacker with a list of employee email addresses (from LinkedIn, data breaches, etc.) can silently test passwords against the CT `nwra` realm without any browser interaction or OAuth redirect that might alert the user
2. **No MFA bypass required for initial enumeration**: The attacker first identifies valid credentials, then determines if MFA needs to be bypassed separately
3. **If the nwra realm has weak credentials**: An attacker with valid credentials obtains a KC access token for the `nwra` realm, potentially accessing internal services that accept `id.corporatetools.com/nwra` realm tokens
4. **Automated password spray attacks**: Can be automated without CAPTCHA or browser automation

### What admin-cli Token Would Grant Access To

Tokens obtained via `admin-cli` from the `nwra` realm would be accepted by any service configured to trust `id.corporatetools.com/auth/realms/nwra` as an issuer, including:
- The KC Account Console at `id.corporatetools.com/auth/realms/nwra/account`
- Any internal service using the `nwra` realm for authentication
- Potentially the stageline app or IAM service if they accept `nwra` realm tokens

### Context: What is the nwra Realm on CT KC?

The `nwra` realm at `id.corporatetools.com` appears to be a separate realm for NWRA employees or partners, distinct from:
- The customer-facing `northwestregisteredagent.com` realm on `id.northwestregisteredagent.com`
- The CT employee `corptools` realm on `id.corporatetools.com`

The `nwra` realm supports password grant via `admin-cli`, suggesting it may be an older or less-hardened realm that wasn't updated when other realms had password grant disabled.

## Steps to Reproduce

```bash
# Confirm admin-cli allows password grant (wrong credentials → invalid_grant not unauthorized_client)
curl -X POST https://id.corporatetools.com/auth/realms/nwra/protocol/openid-connect/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=password&client_id=admin-cli&username=testuser&password=testpass'
# → {"error":"invalid_grant","error_description":"Invalid user credentials"}

# Compare: corptools realm correctly blocks password grant
curl -X POST https://id.corporatetools.com/auth/realms/corptools/protocol/openid-connect/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=password&client_id=admin-cli&username=testuser&password=testpass'
# → {"error":"unauthorized_client","error_description":"Client not allowed for direct access grants"}
```

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:N**
**Score: 9.3 (Critical)**

The base score reflects that:
- This enables remote password-based attacks against internal accounts
- Successful exploitation would compromise CT employee/partner accounts
- Those accounts access sensitive customer data, business registrations, and financial records

## Recommendations

1. **Disable password grant on `admin-cli`** in the `nwra` realm: In KC admin console, go to `nwra` realm → Clients → admin-cli → Authentication Flow Overrides → disable "Direct Access Grants"
2. **Disable `admin-cli` direct access grants globally** as a Keycloak security best practice — the admin CLI should use device flow or authorization code for user-facing logins
3. **Audit the `nwra` realm** for other misconfigurations: check which other clients have password grant enabled, and what users/service accounts exist
4. **Enable brute-force protection** in KC realm settings → Security Defenses → Brute Force Detection

## Related Findings

- Finding 15: Legacy auth `POST /api/v1/session` active on NWRA backend
- Finding 17: KC OAuth redirect_uri wildcard matching
- Finding 23: IAM service publicly accessible
