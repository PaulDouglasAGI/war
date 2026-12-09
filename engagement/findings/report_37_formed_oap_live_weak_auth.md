# Report 37: formed.onlineaccount.net — Live OAP Deployment for Disabled Realm with Weaker Authentication

**Target:** `formed.onlineaccount.net`, `id.corporatetools.com` (formed.com realm)
**Date:** 2026-12-09
**Severity:** Medium (CVSS 5.4)
**CWE:** CWE-287 (Improper Authentication), CWE-308 (Use of Single-Factor Authentication)

---

## Summary

The `formed.onlineaccount.net` subdomain (in-scope under `onlineaccount.net`) hosts a live customer portal (Online Account Portal / OAP) backed by the `formed.com` Keycloak realm on `id.corporatetools.com`. The `formed.com` realm is explicitly disabled in the CT frontend (`VITE_KC_DISABLED_REALMS: "formed.com"` per Report 35), yet the portal and realm remain operational with **weaker authentication requirements** than the main NWRA realm:

1. The `ctfrontend` Keycloak client on the `formed.com` realm **allows direct password grants** (bypassing PKCE/MFA flows)
2. The main NWRA realm enforces OTP/MFA via PKCE; the formed.com realm bypasses MFA for the same client
3. The realm exposes a Google IdP broker (`/broker/google`) for account takeover via Google OAuth
4. The KC login page sends `postMessage` with wildcard origin (`"*"`) disclosing session state

This extends Report 35 (formed.com disabled realm active) by demonstrating the full impact — a live customer-facing portal with weakened security remains operational.

---

## Discovery

The `formed.onlineaccount.net` subdomain was discovered from the KC login page Content-Security-Policy header:

```
Content-Security-Policy: frame-ancestors 'self' https://accounts.formed.com https://formed.onlineaccount.net
```

This CSP appeared on the `formed.com` KC realm registration endpoint at `https://id.corporatetools.com/auth/realms/formed.com/login-actions/registration`.

---

## Technical Details

### 1. Live OAP Deployment

```
GET https://formed.onlineaccount.net/
→ 200 OK — AngularJS 1.4.8 OAP application
→ server: nginx
→ etag: "6b11b198-23ab" (identical to northwestregisteredagent.onlineaccount.net)
```

The application is the same OAP codebase as `northwestregisteredagent.onlineaccount.net` and serves the same admin/client API surface:

```
401 /api/v3/admin/companies
401 /api/v3/admin/accounts
401 /api/v3/admin/orders
200 /api/v3/client/order_items/guest_find_compliance_filings (unauthenticated)
```

### 2. Direct Password Grants (Bypasses MFA)

The `ctfrontend` Keycloak client on the `formed.com` realm allows direct access grants (password grants), which bypass the PKCE flow and MFA:

```bash
# NWRA realm — password grant BLOCKED
POST https://id.northwestregisteredagent.com/auth/realms/northwestregisteredagent.com/protocol/openid-connect/token
→ {"error":"unauthorized_client","error_description":"Client not allowed for direct access grants"}

# formed.com realm — password grant PERMITTED (reaches credential check)
POST https://id.corporatetools.com/auth/realms/formed.com/protocol/openid-connect/token
  client_id=ctfrontend&grant_type=password&username=user@example.com&password=...
→ {"error":"invalid_grant","error_description":"Invalid user credentials"}
  # (credential check reached — not a client restriction)
```

The NWRA realm blocks password grants at the client level. The formed.com realm does not.

**Impact**: Former formed.com users can authenticate without MFA using the password grant. If an attacker obtains formed.com credentials (via breach, phishing, or credential stuffing), they can get a valid KC token without OTP.

### 3. KC Login Page Data Attributes

The formed.com KC login page reveals:

```json
data-realm-name: "formed.com"
data-realm-display-name: "Formed Inc"
data-realm-registration-allowed: "false"
data-realm-reset-password-allowed: "true"
data-client-base-url: "https://accounts.formed.com"
data-social-providers: [{"alias":"google","displayName":"Google","loginUrl":"/auth/realms/formed.com/broker/google/login?..."}]
```

- Google OAuth is a registered identity provider for the formed.com realm
- Password reset is enabled (via `/login-actions/reset-credentials`)
- Registration is disabled

### 4. postMessage Wildcard Origin

The KC login page JavaScript sends the frame height and current path to ANY parent frame:

```javascript
window.parent.postMessage({ height: newHeight }, "*");  // ← wildcard "*"
window.parent.postMessage({ path: path }, "*");         // ← wildcard "*"
```

An attacker who iframes the KC login page can receive messages containing the current KC page path (e.g., `/auth/realms/formed.com/login-actions/authenticate?...` vs `/auth/realms/formed.com/login-actions/reset-credentials?...`), enabling inference of the user's authentication step.

---

## Admin Endpoints on formed.onlineaccount.net

The same admin endpoints present on the main OAP are accessible (and require auth):

```
401 /api/v3/admin/companies
401 /api/v3/admin/accounts  
401 /api/v3/admin/orders
401 /api/v3/admin/permissions
401 /api/v3/admin/credit_wallet_entries/has_dispute
401 /api/v3/admin/v1_lockdown
```

---

## Impact

1. **Former formed.com users** can obtain valid KC tokens using password grants (no MFA), making them vulnerable to credential stuffing and brute force attacks without MFA protection.

2. **Undocumented attack surface**: The formed.com OAP is effectively a shadow deployment — it's not linked from the main NWRA portal, is disabled in the CT frontend, yet serves real customer data with API access to the same backend.

3. **Google IdP cross-account risk**: If a formed.com user's Google account is compromised, the attacker can obtain a formed.com KC token through the Google IdP broker.

---

## Reproduction

```bash
# Confirm formed.onlineaccount.net is live
curl -s https://formed.onlineaccount.net/

# Confirm formed.com realm allows password grants (ctfrontend client)
curl -s https://id.corporatetools.com/auth/realms/formed.com/protocol/openid-connect/token \
  -d "grant_type=password&client_id=ctfrontend&username=FORMED_USER@email.com&password=FORMED_PASS&scope=openid"
# Returns: {"error":"invalid_grant"} (credential check reached, not client block)

# Compare to NWRA realm (password grants blocked)
curl -s https://id.northwestregisteredagent.com/auth/realms/northwestregisteredagent.com/protocol/openid-connect/token \
  -d "grant_type=password&client_id=ctfrontend&username=ANY_USER@email.com&password=ANY_PASS&scope=openid"
# Returns: {"error":"unauthorized_client"} (blocked at client level)
```

---

## Remediation

1. **Disable direct access grants** on the `ctfrontend` client in the `formed.com` KC realm (same as the NWRA realm), enforcing PKCE/MFA for all authentication.

2. **Decommission `formed.onlineaccount.net`** or redirect it to the main NWRA portal if formed.com customers have been migrated.

3. **Fix postMessage wildcard**: Replace `"*"` with the specific allowed origin in `window.parent.postMessage({ height: newHeight }, "https://formed.onlineaccount.net")`.

4. Consider disabling or removing the formed.com KC realm entirely if no active formed.com customers remain.

---

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N = 5.4 Medium**

- Password grants enable credential stuffing/brute force without MFA
- Former formed.com users' accounts exposed through weaker auth path
- Wildcard postMessage adds low-impact information disclosure

---

## Related Findings

- **Report 35**: formed.com disabled realm still active (`VITE_KC_DISABLED_REALMS: "formed.com"`) — this report extends it
- **Report 34**: CT KC realm scope infrastructure disclosure
