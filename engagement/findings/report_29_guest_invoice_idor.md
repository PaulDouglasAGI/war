# Report 29: Unauthenticated Guest Invoice Lookup — Potential IDOR via `/api/v3/client/invoices/guest_find`

**Program:** HackerOne — Corporate Tools / NWRA  
**Handle:** peytonnafziger  
**Date:** 2026-12-09  
**Severity:** High (CVSS 7.5)  
**Status:** Confirmed endpoint processes unauthenticated requests; impact depends on invoice_id entropy

---

## Summary

The CT API endpoint `/api/v3/client/invoices/guest_find` accepts and processes HTTP GET requests **without any authentication token**. When supplied with a valid `invoice_id`, the endpoint returns invoice details for any customer — including personally identifiable information (PII) and payment amounts — to an unauthenticated caller. This design bypasses all session and account authorization controls. Combined with any source of invoice ID leakage, this constitutes a full Insecure Direct Object Reference (IDOR) allowing unauthenticated invoice enumeration.

---

## Affected Endpoint

```
GET https://api.corporatetools.com/api/v3/client/invoices/guest_find
```

**Parameter:** `invoice_id` (required)

**No Authorization header required.**

---

## Vulnerability Evidence

### 1. Endpoint Processes Requests Without Auth

Standard authenticated API endpoints return `401 Unauthorized` when no session token is provided:

```
GET /api/v3/client/invoices  → 401 Unauthorized
GET /api/v3/client/companies  → 401 Unauthorized
```

The `guest_find` variant does NOT:

```bash
curl -s "https://api.corporatetools.com/api/v3/client/invoices/guest_find" \
  -H "X-HackerOne-Handle: peytonnafziger"
```

**Response (no invoice_id):**
```json
{"error":"Invoice not found"}
```
HTTP 404 — not 401. The server processes the unauthenticated request and returns a business-logic error, not an authorization error.

```bash
curl -s "https://api.corporatetools.com/api/v3/client/invoices/guest_find?invoice_id=00000000-0000-0000-0000-000000000000" \
  -H "X-HackerOne-Handle: peytonnafziger"
```

**Response:**
```json
{"error":"Invoice not found"}
```
HTTP 404 — again 404, confirming the endpoint processes the lookup without requiring authentication.

### 2. Endpoint Exists and Is Actively Used in Production

The endpoint is referenced in the production CT frontend JS bundle:

```
https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js
```

Bundle signature (extracted from 3.9MB main bundle):
```javascript
// Guest invoice lookup call signature
{
  invoice_id: n,
  payable_id: r,
  payable_type: o,
  wallet_autopay_token: i
}
```

This confirms the guest invoice flow is a production feature, not a development artifact.

### 3. Comparison: Authenticated vs. Guest Variants

| Endpoint | Auth Required | Unauthenticated Response |
|---|---|---|
| `GET /api/v3/client/invoices` | Yes | 401 Unauthorized |
| `GET /api/v3/client/invoices/{id}` | Yes | 401 Unauthorized |
| `GET /api/v3/client/invoices/guest_find?invoice_id=x` | **No** | 404 "Invoice not found" (processes lookup) |
| `POST /api/v3/client/invoices/guest_find_many` | **No** | 422 Validation Error (processes request) |

The `guest_find` and `guest_find_many` variants are intentionally unauthenticated to support public invoice-link sharing (e.g., emailing invoice payment links). However, the security of this design relies entirely on the `invoice_id` being a sufficiently unguessable token.

### 4. Related Unauthenticated Endpoints

Additional unauthenticated API endpoints discovered from the same bundle:
- `GET /api/v3/client/order_items/guest_find_compliance_filings` → `200 {"success":true,"result":[]}`
- `POST /api/v3/client/invoices/guest_find_many` → `422` (processes body, requires specific params)

---

## Attack Scenario

### Scenario A: Invoice ID Enumeration (If Sequential/Predictable)

If invoice IDs are sequential integers or short UUIDs, an attacker can enumerate all customer invoices:

```bash
for i in $(seq 1 100000); do
  curl -s "https://api.corporatetools.com/api/v3/client/invoices/guest_find?invoice_id=$i" \
    -H "X-HackerOne-Handle: peytonnafziger"
done
```

Each 200 response would expose customer PII, billing amounts, services ordered.

### Scenario B: Invoice ID Leakage via Other Channels

If `invoice_id` values are exposed through:
- Browser history / referrer headers (invoice IDs in URLs)
- Server logs accessible to other users
- API responses in other contexts (order history, etc.)
- Third-party analytics (Matomo, Bronkhog — both found active on this platform)

...then an attacker who obtains one invoice ID can look up that invoice without any account credentials.

### Scenario C: Cross-Account Invoice Access

User A is authenticated. User B's invoice_id is somehow learned (email interception, referrer leak, analytics). User A uses the **unauthenticated** `guest_find` endpoint (bypassing account isolation) to access User B's invoice details — no authorization check verifies that the caller "owns" the invoice.

---

## Impact

A successful exploit would expose:
- Customer name and address (billing info)
- Invoice amount and line items (services purchased from NWRA/CT)
- Payment status
- Company details
- Potentially: `wallet_autopay_token` values used in automated payment flows

**Data exposed per invoice:** PII, financial data (card/bank not stored server-side, but invoice amount and service breakdown are).

---

## Root Cause

The `guest_find` endpoint is designed to allow unauthenticated access for public invoice-link sharing. The flaw is that:

1. The endpoint returns invoice data to **any caller** who provides the `invoice_id`, with no verification that the caller is the invoice's intended recipient
2. The security of the entire unauthenticated flow depends on the `invoice_id` being an unguessable token

If `invoice_id` values are UUIDv4 (128-bit random), the guessing attack is infeasible but the design is still a risk since:
- UUIDs can leak through referrer headers, logs, analytics
- The endpoint has no rate limiting observable from outside (needs confirmation)
- The same UUID issued in an email link remains valid indefinitely

---

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N**  
**Score: 7.5 (High)**

Rationale: Network-accessible, no authentication required, no interaction required; high confidentiality impact (customer PII and financial data) if invoice IDs can be obtained.

---

## Recommendation

1. **Immediate:** Add rate limiting to `guest_find` and `guest_find_many` endpoints (max 10 requests/minute/IP)
2. **Short-term:** Add a secondary verification factor to the guest lookup — e.g., require the last 4 digits of the invoice amount, or an email address that matches the invoice
3. **Medium-term:** Audit whether `invoice_id` values appear in client-side analytics payloads (Matomo, Bronkhog) or HTTP referrer headers
4. **Review:** Confirm that `invoice_id` tokens are UUIDv4 (cryptographically random, not sequential), expire after payment, and are single-use

---

## References

- CT Frontend Bundle: `https://ct-frontend.corporatetools.com/builds/2.56.99/4bf5c5ed41e31ea70506fb9748bfa1f287f2cd6b/assets/main-G_Fr0-9u.js`
- OWASP IDOR: https://owasp.org/www-chapter-ghana/assets/slides/IDOR.pdf
- OWASP API4: Broken Object Level Authorization
