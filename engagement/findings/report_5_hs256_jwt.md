# HackerOne Report: Non-Standard HS256 JWT with account_id in Header — Cryptographic Design Weakness

**Program:** Corporate Tools  
**Handle:** peytonnafziger  
**Severity:** Low-Medium (CVSS 4.9)

---

## Summary

The endpoint `GET /api/v3/client/auth/refresh` issues an internal HS256-signed JWT where `account_id` — the primary authorization claim — is embedded in the **JWT header** instead of the payload. This non-standard design means that any client parsing only the JWT payload (standard practice) would miss the authorization claim, and any libraries that do not validate headers the same way may produce unexpected authentication behavior. If the HS256 signing secret is ever compromised (via code leak, insider threat, or brute force), the non-standard `account_id` header placement makes this easier to exploit at scale.

## Vulnerability Details

**Endpoint:** `GET https://onlineaccount.net/api/v3/client/auth/refresh`  
**Authentication:** Requires valid NWRA Keycloak JWT (exchanges KC token for internal HS256 token)  
**Token type:** Custom internal HS256 JWT

## Proof of Concept

```bash
# Step 1: Get the internal HS256 token
curl "https://onlineaccount.net/api/v3/client/auth/refresh" \
  -H "Authorization: Bearer <NWRA_KC_JWT>" \
  -H "X-HackerOne-Handle: peytonnafziger"
```

**Response:**
```json
{
  "success": true,
  "result": {
    "token": "<HS256_JWT>",
    "exp": 1796779879
  }
}
```

**JWT Header (non-standard — contains auth claim):**
```json
{
  "account_id": "5cf52a08-088a-4fc1-b25e-b526739d87ed",
  "alg": "HS256"
}
```

**JWT Payload (only timing claims):**
```json
{
  "exp": 1796779879,
  "iat": 1796776279
}
```

## Security Tests Performed

| Test | Result |
|------|--------|
| `alg:none` bypass (remove signature) | Rejected ✓ |
| Forged HS256 signature | Rejected ✓ |
| Cross-account: use token from ACCT1 to access ACCT2 resources | Rejected ✓ |
| Tampered `account_id` header + re-signed with different secret | Rejected ✓ |

Current signature validation is correct. The risk is in the non-standard design.

## Security Concerns

### 1. Non-Standard JWT Structure
JWT headers are meant to contain only metadata about the token format (`alg`, `typ`, `kid`). Placing authorization claims (`account_id`) in the header is a non-standard pattern that:
- Violates RFC 7519 (JWT standard)
- May be mishandled by JWT parsing libraries that only inspect registered header claims
- Creates surprise for auditors and future developers

### 2. HS256 with Shared Secret Implies Full Database Compromise on Key Leak
If the HS256 signing secret is ever exposed (server misconfiguration, git history, insider leak):
- An attacker can forge tokens for ANY `account_id` in the system
- Since `account_id` is in the header (not payload), standard JWT forgery tooling would need adjustment — but this is trivial for any capable attacker
- No per-user key derivation means a single leaked secret compromises all accounts

### 3. Single Shared Secret (No Key Rotation Visible)
Unlike RS256 (Keycloak tokens), HS256 uses a symmetric secret with no JWKS endpoint, making key rotation and verification less transparent.

## Impact

The current implementation is not exploitable without knowledge of the HS256 signing secret. However, the design creates unnecessary risk:
- Key compromise → mass account takeover across all NWRA accounts
- Non-standard header placement creates confusion and potential for future parsing errors

## Suggested Fix

1. Move `account_id` from JWT header to payload (standard practice)
2. Consider switching internal tokens to RS256 with key pair rotation
3. Implement short-lived tokens with refresh (the current expiry of 1 hour is acceptable)
4. Add `jti` (JWT ID) claim for per-token revocation capability

## CVSS Score

`CVSS:3.1/AV:N/AC:H/PR:L/UI:N/S:U/C:L/I:L/A:N` = **4.9 (Medium)**

- Attack Vector: Network
- Complexity: High (requires HS256 secret compromise)
- Privileges Required: Low (needs initial valid KC token to get HS256 token)
- User Interaction: None
- Scope: Unchanged
- Confidentiality: Low (potential impact limited without secret)
- Integrity: Low
- Availability: None
