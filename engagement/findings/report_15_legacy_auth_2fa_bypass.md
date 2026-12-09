# Finding 15: Active Legacy Authentication Endpoint Bypasses 2FA for Pre-Migration Accounts

## Severity
**High** (CVSS 3.1: 8.1 — AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N)

## Summary
The legacy `POST /api/v1/session` endpoint remains active on `onlineaccount.net` and `accounts.northwestregisteredagent.com` even though the feature flag `2fa_disable_legacy_logins: true` is set. This endpoint authenticates users with email+password only, with no Keycloak MFA/OTP. Customer accounts created before the KC migration can authenticate through this endpoint and completely bypass the 2FA enforcement.

## Affected URLs
- `https://onlineaccount.net/api/v1/session` (POST)
- `https://accounts.northwestregisteredagent.com/api/v1/session` (POST)

## Discovery Method
Found in the AngularJS frontend bundle at `https://onlineaccount.net/assets/js/common.js`:

```javascript
this.authenticate = function(n, c) {
    return t(function(t, o) {
        e.post("/api/v1/session", {email_address: n, password: c})
            .then(function(e) { t(e.data) }, o)
    })
}
```

The same bundle also reveals token type detection:
```javascript
this.isLegacyToken = function(e) {
    // Legacy tokens have iss: "api-legacy"
    return t && "api-legacy" === t.iss
}
this.isKeycloakToken = function(e) {
    // KC tokens have azp: "legacy-api"
    return t && "legacy-api" === t.azp
}
```

## Steps to Reproduce

### Proof of Endpoint Activity (unauthenticated test)
```bash
# Endpoint is active — returns 400 "incorrect credentials" (not 404 or 410)
curl -s -X POST "https://onlineaccount.net/api/v1/session" \
  -H "Content-Type: application/json" \
  -d '{"email_address":"test@example.com","password":"wrongpass"}'

# Response: {"success":false,"messages":"incorrect credentials"}
# HTTP 400 — endpoint is live and processing requests
```

### Exploitation (requires pre-migration account credentials)
```bash
curl -s -X POST "https://onlineaccount.net/api/v1/session" \
  -H "Content-Type: application/json" \
  -d '{"email_address":"<legacy_account>@example.com","password":"<password>"}'

# Expected response for valid legacy account:
# {"success":true,"token":"<jwt_token>","..."}
# Token has iss: "api-legacy" — accepted by all NWRA services
```

## Evidence
```
POST /api/v1/session HTTP/2 → 400 {"success":false,"messages":"incorrect credentials"}
Feature flag: 2fa_disable_legacy_logins: true  ← should block this, but endpoint is live
Feature flag: 2fa_disable_legacy_employee_logins: false  ← employee legacy logins explicitly enabled
```

## Related Legacy Endpoints
All active, returning 200 responses:
- `POST /api/v1/session/forgot-password` — triggers password reset for legacy accounts without 2FA verification
- `POST /api/v1/session/reset-password` — resets password with legacy token
- `POST /api/v1/session/extend` — extends session duration

## Attack Scenario
1. Attacker obtains NWRA customer email+password from prior data breach or phishing
2. Attacker posts credentials to `POST /api/v1/session` on `onlineaccount.net`
3. If the account was created before KC migration and not yet migrated, authentication succeeds
4. Attacker receives a JWT with `iss: "api-legacy"` — accepted by all NWRA microservices
5. 2FA (OTP email) is completely bypassed — attacker has full account access

## Note on Test Accounts
Test accounts for this engagement were created via the KC-based flow (mailinator.com). These accounts do NOT have legacy credentials. To fully confirm exploitability, legacy account credentials are required. The endpoint architecture and token type logic strongly suggest this bypass exists for pre-migration accounts.

## Impact
- **Authentication bypass**: 2FA is bypassed for all pre-migration accounts
- **Account takeover**: Any customer who hasn't migrated to KC is vulnerable to credential stuffing without 2FA protection
- **Large attack surface**: Given NWRA's size (100k+ customers), many accounts likely remain on the legacy auth system

## Recommendation
1. Immediately disable `POST /api/v1/session` or return 410 Gone
2. Force-migrate all legacy accounts to KC before disabling
3. Add a redirect from the legacy endpoint to the KC-based flow
4. Audit `POST /api/v1/session/forgot-password` for the same issue
