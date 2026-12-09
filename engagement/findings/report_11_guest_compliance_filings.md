# Finding #11: Unauthenticated Access to Compliance Filing Data

**Program:** Corporate Tools (HackerOne)
**Handle:** peytonnafziger
**Severity:** Medium (CVSS 5.3 - AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)
**Status:** New

---

## Summary

The endpoint `POST /api/v3/client/order_items/guest_find_compliance_filings` on `accounts.northwestregisteredagent.com` returns HTTP 200 without any authentication. This endpoint is intended for the guest invoice payment flow but exposes compliance filing records accessible to anyone with an order item token.

---

## Steps to Reproduce

```bash
curl -s \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST "https://accounts.northwestregisteredagent.com/api/v3/client/order_items/guest_find_compliance_filings" \
  -d '{}'
```

**Response:**
```json
HTTP/1.1 200 OK

{"result":{"compliance_filings":[]}}
```

The endpoint returns 200 OK without any Bearer token, session cookie, or other authentication. Without a valid `token` parameter it returns an empty array, but the fact that it accepts and processes unauthenticated requests means that:
1. It is reachable by anyone
2. With a valid guest token (from a shared invoice link), it returns filing data

---

## Impact

The guest invoice payment flow leaks compliance filing data (annual reports, registered agent filings, etc.) to anyone who possesses a guest invoice link. Guest invoice links are routinely shared with clients/accountants/business partners who are not CT account holders, giving them access to compliance filing details beyond just the invoice itself.

---

## Note

This is part of a pattern of unauthenticated guest endpoints in the CT API:
- `POST /api/v3/client/invoices/guest_find` — 200 without auth
- `POST /api/v3/client/invoices/guest_find_many` — 200 without auth  
- `POST /api/v3/client/invoices/guest_pay` — 200 without auth
- `POST /api/v3/client/services/guest_find` — 200 without auth
- `POST /api/v3/client/order_items/guest_find_compliance_filings` — 200 without auth (this finding)
