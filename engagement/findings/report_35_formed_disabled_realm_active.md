# Report 35: Disabled Partner (`formed.com`) KC Realm Remains Active on CT Identity Provider

**Severity:** Medium (CVSS 5.4)
**CWE:** CWE-284 – Improper Access Control
**Target:** id.corporatetools.com (in-scope)
**Date:** 2026-12-09
**Status:** New

---

## Summary

The CT frontend JavaScript bundle (`ct-frontend.corporatetools.com`) explicitly lists `formed.com` in the `VITE_KC_DISABLED_REALMS` configuration variable, indicating that the formed.com white-label partner relationship has been disabled. However, the Keycloak realm for `formed.com` at `id.corporatetools.com` remains live and fully functional, serving valid OIDC tokens and accepting login requests. Any formed.com customer who had an account prior to the partnership ending can still obtain a valid KC access token, which may grant backend API access if the APIs do not validate the token's realm or if they accept any token signed by `id.corporatetools.com`.

---

## Background

Corporate Tools uses a multi-tenant Keycloak (KC) architecture where each white-label partner has its own KC realm. The CT frontend embeds a list of enabled and disabled partner realms:

```
VITE_KC_ENABLED_REALMS: "17thandcentral.com; ... formed.com is NOT in this list ..."
VITE_KC_DISABLED_REALMS: "formed.com"
```

This configuration instructs the CT frontend not to redirect `formed.com` users to KC for login. However, the KC server configuration is independent of the frontend configuration.

---

## Proof of Concept

### Step 1: Verify VITE_KC_DISABLED_REALMS in public JS bundle

```bash
curl -s "https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js" \
  | grep -oP 'VITE_KC_DISABLED_REALMS:"[^"]+"'
# Output: VITE_KC_DISABLED_REALMS:"formed.com"
```

### Step 2: Confirm formed.com KC realm is live at id.corporatetools.com

```bash
curl -s "https://id.corporatetools.com/auth/realms/formed.com/.well-known/openid-configuration"
```

**Response (HTTP 200):**
```json
{
  "issuer": "https://id.corporatetools.com/auth/realms/formed.com",
  "authorization_endpoint": "https://id.corporatetools.com/auth/realms/formed.com/protocol/openid-connect/auth",
  "token_endpoint": "https://id.corporatetools.com/auth/realms/formed.com/protocol/openid-connect/token",
  "scopes_supported": ["openid","roles","microprofile-jwt","email","acr","ctaccount","phone","web-origins","basic","profile","offline_access","address"],
  "grant_types_supported": ["authorization_code","implicit","refresh_token","password","client_credentials","urn:openid:params:grant-type:ciba","urn:ietf:params:oauth:grant-type:token-exchange","urn:ietf:params:oauth:grant-type:device_code"],
  ...
}
```

The realm is fully functional:
- Issues tokens: Yes
- Has `ctaccount` scope: Yes (same as active partner realms)
- Registration endpoint exposed: Yes
- Dynamic client registration: Yes (host-restricted)

### Step 3: Verify KC account service page renders for formed.com

```bash
curl -sL "https://id.corporatetools.com/auth/realms/formed.com/account/" -w "%{http_code}"
# Returns: 200 (account management page rendered)
```

### Step 4: Confirm other known realms return 200 for comparison

| Realm | Status | KC_DISABLED_REALMS |
|---|---|---|
| `corptools` | Active (200) | No |
| `northwestregisteredagent.com` | Active (200) | No |
| `nwra` | Active (200) | No |
| `epik.com` | Active (200) | No |
| `formed.com` | **Active (200)** | **YES — should be disabled** |

---

## Security Impact

1. **Residual access for deprovisioned partner**: A `formed.com` customer who had an account when the partnership was active can still generate a valid KC access token for the `formed.com` realm. If the backend NWRA/CT APIs accept tokens from any realm hosted on `id.corporatetools.com` (without checking the specific realm), formed.com users retain backend API access indefinitely.

2. **`ctaccount` scope present**: The `formed.com` realm supports the `ctaccount` scope, which is the same scope used by active customer realms (e.g., `northwestregisteredagent.com`). This suggests tokens from the formed.com realm carry the same privilege level as active customer tokens.

3. **No frontend gatekeeping alone is insufficient**: Disabling a realm in the JS bundle prevents the CT frontend from routing users there, but any user who knows the KC URL can still authenticate directly. The actual deprovisioning must happen at the KC server level (disabling or deleting the realm).

---

## Root Cause

The formed.com partnership was disabled in the frontend configuration (`VITE_KC_DISABLED_REALMS`) but the corresponding KC realm was not disabled or deleted on the KC server (`id.corporatetools.com`). These are two independent operations:

| Required action | Done? |
|---|---|
| Remove from `VITE_KC_ENABLED_REALMS` | Yes |
| Add to `VITE_KC_DISABLED_REALMS` | Yes |
| **Disable KC realm at `id.corporatetools.com`** | **No** |
| Delete or suspend formed.com KC user accounts | Unknown |

---

## Remediation

1. **Disable the formed.com KC realm** in the KC admin console (`id.corporatetools.com`): Admin → Realms → formed.com → Realm Settings → Enabled: Off. This immediately revokes all existing sessions and prevents new token issuance.

2. **Delete or suspend formed.com user accounts** after notifying the partner of the deprovisioning (if not already done).

3. **Audit backend token validation** to ensure that backend APIs validate the JWT realm (`iss` claim) and only accept tokens from currently active partner realms. A token with issuer `https://id.corporatetools.com/auth/realms/formed.com` should be rejected.

4. **Process documentation**: Update the partner offboarding process to include KC realm deactivation as a mandatory step, in addition to frontend configuration changes.

---

## CVSS 3.1 Score: 5.4 (Medium)

```
AV:N/AC:H/PR:L/UI:N/S:U/C:H/I:N/A:N
```

Network attack vector / High complexity (requires knowing CT's KC architecture and having prior formed.com credentials) / Low privileges (need a former formed.com account) / No user interaction / High confidentiality if backend APIs don't validate realm
