# Report 55: `claudeai` Scope Disclosed in NWRA Customer KC Realm

**Date:** 2026-12-09  
**Severity:** Low  
**CVSS:** 3.7 (AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**Component:** Keycloak — `northwestregisteredagent.com` realm  
**CWE:** CWE-200 (Exposure of Sensitive Information)

## Summary

The NWRA customer Keycloak realm's public OIDC discovery endpoint discloses a custom `claudeai` OAuth scope, confirming that an AI assistant integration is wired into the customer authentication system. This extends the infrastructure disclosure from report_50 (which applied to the `corptools` employee realm) to the customer-facing realm.

## Proof of Concept

```bash
curl -s "https://id.northwestregisteredagent.com/auth/realms/northwestregisteredagent.com/.well-known/openid-configuration" | jq '.scopes_supported'
```

**Response:**
```json
[
  "acr",
  "address",
  "basic",
  "claudeai",
  "ctaccount",
  "email",
  "microprofile-jwt",
  "offline_access",
  "openid",
  "phone",
  "profile",
  "roles",
  "web-origins"
]
```

Additionally, the realm supports:
- `urn:ietf:params:oauth:grant-type:token-exchange` — allows cross-realm/cross-client token exchange
- `urn:openid:params:grant-type:ciba` — Client-Initiated Backchannel Authentication
- `urn:ietf:params:oauth:grant-type:device_code` — Device Authorization Grant

## Technical Analysis

The `claudeai` scope in the customer realm indicates:
1. Customer accounts can request access tokens with Claude AI claims
2. The AI assistant can act on behalf of authenticated customers with this scope
3. The existence of this scope confirms the AI integration architecture at the customer tier

The `ctaccount` scope is also non-standard — likely used to verify CT account association.

The `token-exchange` grant type could allow customers with valid tokens to exchange for tokens in other realms or with elevated scopes, though this would require additional client-level permissions.

## Impact

Attackers gain:
- Confirmation of AI assistant product integration at the customer level
- Awareness that AI agents can operate on customer accounts via `claudeai` scope
- Knowledge of supported grant types (CIBA, device_code, token-exchange) that may have different security controls than standard PKCE

## Comparison

The `corptools` employee realm (report_50/report_45) exposed 47 internal infrastructure scopes. The customer realm exposes 13 scopes with `claudeai` as the notable custom addition.

## Remediation

Remove custom scope names from the public OIDC discovery document or restrict the discovery endpoint to authorized clients only.
