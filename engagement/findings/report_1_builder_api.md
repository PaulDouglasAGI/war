# HackerOne Report: Customer JWTs Accepted by Internal Builder API — Unauthorized Lateral Movement

**Program:** Corporate Tools  
**Handle:** peytonnafziger  
**Severity:** Medium (CVSS 6.3)

---

## Summary

`builder-api.corporatetools.com` is an internal service intended for employee/agent use only. However, it accepts and authenticates standard NWRA customer JWTs (issued by `id.northwestregisteredagent.com`), allowing any registered NWRA customer to directly interact with this internal API — bypassing the intended access model.

## Vulnerability Details

**Endpoint:** `https://builder-api.corporatetools.com`  
**Auth bypass:** NWRA customer JWT (`Authorization: Bearer <nwra_customer_token>`) is accepted as valid authentication  
**Expected auth:** Employee/agent Keycloak JWT from CT realm (Keycloak client: `bronkbuilder`)

## Proof of Concept

**Prerequisites:** Valid NWRA customer account JWT (e.g., from `id.northwestregisteredagent.com`)

```bash
# Step 1: Get a fresh NWRA JWT (via normal customer login)
NWRA_TOKEN="<customer_token_from_id.northwestregisteredagent.com>"

# Step 2: Create a website object via the internal API
curl -X POST "https://builder-api.corporatetools.com/websites" \
  -H "Authorization: Bearer $NWRA_TOKEN" \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Expected (should be):** `401 Unauthorized` or `403 Forbidden`  
**Actual:** `HTTP 201 Created` with website object

Additional confirmed endpoints accepting customer JWTs:
```bash
# Read own websites
GET  /websites/{id}        → 200 OK

# Update own website
PUT  /websites/{id}        → 200 OK

# Delete own website
DELETE /websites/{id}      → 204 No Content

# Version disclosure (unauthenticated)
GET  /health               → 200 {"health":"ok","version":"2.1.6"}
```

## Impact

1. **Unauthorized internal API access**: Customer-facing tokens should not authenticate against internal services. Any NWRA customer can directly read, write, and delete website objects through an API channel not intended for them.

2. **Attack surface expansion**: Even though company-level IDOR is properly blocked (cross-account reads return 404), the unexpected token compatibility creates an unintended attack surface. Future endpoints added to `builder-api` may not have the same IDOR protections.

3. **Sensitive feature discovery**: The builder API exposes impersonation headers (`X-SB-IMPERSONATE`, `X-SB-SUPPORT-SESSION`) that could be used in social engineering attacks to target employees.

4. **Version disclosure**: Unauthenticated `/health` endpoint exposes `version:"2.1.6"` without authentication.

## Root Cause

The builder API's authentication middleware appears to validate Keycloak JWT signature and realm membership without verifying that the token was issued for the `bronkbuilder` client. NWRA customer tokens from the `northwestregisteredagent.com` realm are being accepted when they should be rejected.

## What Works / What Doesn't

**Confirmed accessible with customer JWT:**
- POST /websites (create)
- GET /websites/{id} (read own)
- PUT /websites/{id} (update own)
- DELETE /websites/{id} (delete own)

**Properly restricted:**
- POST /domains → 403 "Admin access required"
- GET /admin/users → 403 "Admin access required"
- POST /support/sessions → 403 "No support permissions"
- X-SB-IMPERSONATE header → 403 (admin role required)
- Cross-account website access → 404

## Suggested Fix

The builder API's authentication middleware should validate that the JWT `azp` (authorized party) or `aud` (audience) claim matches the expected `bronkbuilder` client, rejecting tokens from the `northwestregisteredagent.com` realm. Alternatively, only accept tokens from the `corptools` Keycloak realm.

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:N` = **6.3 (Medium)**

- Attack Vector: Network
- Complexity: Low
- Privileges Required: Low (valid NWRA customer account)
- User Interaction: None
- Scope: Unchanged
- Confidentiality: Low (can read own website data via unintended channel)
- Integrity: Low (can modify own website data via unintended channel)
- Availability: None
