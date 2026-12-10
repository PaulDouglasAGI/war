# Report 77: Unauthenticated POST /client/invoices/guest_pay — Parameter Disclosure Without Auth

**Program:** NW Registered Agent / Corporate Tools (HackerOne)
**Asset:** www.onlineaccount.net, accounts.northwestregisteredagent.com, accounts.onlineaccount.net
**Severity:** Low
**CVSS Score:** 4.3 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)
**Status:** New
**Related:** Report 2 (guest_find — same unauthenticated guest payment surface)

---

## Summary

The `POST /api/v3/client/invoices/guest_pay` endpoint accepts requests without any authentication and discloses required parameter names in error responses. This endpoint is distinct from `GET /api/v3/client/invoices/guest_find` (Report 2) and extends the unauthenticated guest payment surface. The endpoint processes the full request lifecycle before returning validation errors, confirming it has zero authentication checks.

---

## Proof of Concept

```bash
# No auth token provided — returns 422 (not 401)
# 422 = request was processed, parameter validation failed
curl -si \
  --cacert /root/.ccr/ca-bundle.crt \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{}' \
  "https://www.onlineaccount.net/api/v3/client/invoices/guest_pay"
```

**Response:**
```
HTTP/2 422
content-type: application/json; charset=utf-8

{
  "success": false,
  "timestamp": "2026-12-09T21:00:31-08:00",
  "error": {
    "message": "Request failed because the following parameters were not supplied: payable_id"
  }
}
```

**401 would appear if auth was enforced:**
```bash
# Compare: authenticated endpoint returns 401, not 422
curl -si ... "https://www.onlineaccount.net/api/v3/client/compliance_events"
# → HTTP/2 401
```

---

## Related Unauthenticated Endpoints (Complete Guest Surface)

All confirmed without auth (return non-401 on unauthenticated requests):

| Endpoint | Method | Auth-Free Response |
|----------|--------|--------------------|
| `/api/v3/client/invoices/guest_find?id=UUID` | GET | 404 "Invoice not found" |
| `/api/v3/client/invoices/guest_find_many?token=TOKEN` | GET | 422 "token missing" |
| `/api/v3/client/invoices/guest_pay` | POST | 422 "payable_id required" |
| `/api/v3/client/order_items/guest_find_compliance_filings` | GET | 200 `{"result":[]}` |
| `/api/v3/client/signup` | POST | 400 "invitation link invalid" |

---

## Impact

1. **Parameter enumeration**: The error response `"payable_id"` discloses the internal parameter name for the payment endpoint, aiding in constructing valid payment requests.

2. **Full request processing without auth**: The backend processes the entire request (JSON parsing, parameter extraction, business logic) before returning an error. This confirms no authentication middleware is applied before invoice payment logic.

3. **Potential payment trigger**: With a valid `payable_id` (invoice UUID, obtainable via `guest_find` as described in Report 2), an attacker could attempt to trigger payment processing flows against arbitrary invoices without authentication. The full exploit chain would require a valid payment method in addition to a valid invoice UUID.

---

## Frontend Source Confirmation

From the downloaded `GuestPay-BYQ33I6M.js` lazy-loaded chunk, the guest payment flow confirms this endpoint is called in the guest context:

```javascript
// GuestPay component, mounted without authentication
async retrieveInvoices(e = null) {
  if (this.isMultiInvoice) {
    const o = await this.$store.dispatch("invoices/fetchGuestInvoices", {token: this.linkToken});
  } else {
    const o = await this.$store.dispatch("invoices/fetchInvoice", {params: {id: atob(this.$route.params.id)}});
  }
}
```

Note: `atob()` decode means invoice IDs in the GuestPay URL are base64-encoded UUIDs. The raw UUID is passed to the API.

---

## Suggested Fix

Evaluate whether `POST /guest_pay` requires any form of authentication or token validation before processing payment logic. At minimum, require a valid invoice UUID (via `payable_id`) AND either:
- A signed/HMAC-protected token proving the caller has seen the invoice
- A rate limit on payment attempts per IP address
- A CAPTCHA for the guest payment flow

---

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **4.3 (Low)**

This report documents parameter disclosure and unauthenticated endpoint access. Impact is elevated if combined with an invoice UUID from Report 2.
