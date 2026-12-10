# Report 94: Unauthenticated Feedback Submission with No Rate Limiting and Account ID Injection

## Target
- `v2.onlineaccount.net`
- `v3.onlineaccount.net`
- `two.onlineaccount.net`

## Endpoint
`POST /api/v3/client/feedback`

## Severity
**Medium** (CVSS 3.1: 5.3) — upgrades to **High (7.3+)** if comment field vulnerable to stored XSS in admin rendering (untested; requires authorized supervision per engagement constraints)

## CWE
- CWE-306: Missing Authentication for Critical Function
- CWE-770: Allocation of Resources Without Limits or Throttling

## Summary
The ONA v3 feedback submission endpoint accepts POST requests **completely unauthenticated**, with **no rate limiting**, and accepts an arbitrary `company_id` parameter allowing an attacker to inject fake feedback records associated with any customer's account. A `comment` free-text field is also accepted and stored, creating a stored XSS risk in any admin interface that renders feedback without sanitization.

## Proof of Concept

### 1. Unauthenticated submission with company ID injection
```bash
# No auth headers. company_id is ACCT1's real company UUID.
curl -s -H "Content-Type: application/json" -X POST \
  "https://v3.onlineaccount.net/api/v3/client/feedback" \
  -d '{"rating":5,"page_url":"/dashboard","comment":"Bug bounty test","company_id":"1496f2e7-47de-41d5-9c06-4f6dd618041f"}'
# Response:
# {"result":{"id":"9ba157c4-9e24-487b-8173-91ac76c22800","status":"new"}}
```

### 2. No rate limiting — 5 rapid-fire submissions all succeed
```
1: {"result":{"id":"428823dc-75b3-496e-b3c2-ca429fa44edf","status":"new"}}
2: {"result":{"id":"e798d532-72cd-4c13-8e7f-1ea134b8c2fb","status":"new"}}
3: {"result":{"id":"c19a36c2-7148-4ecc-a7ce-10f742882cfa","status":"new"}}
4: {"result":{"id":"8f227a8e-6680-469e-8bcc-7bb9cbdf7556","status":"new"}}
5: {"result":{"id":"8f1e5d93-daf2-4e91-8dd5-faca488a54e9","status":"new"}}
```

### 3. Companion unauthenticated endpoint reveals configured feedback sites
```bash
curl "https://v3.onlineaccount.net/api/v3/client/feedback/sites"
# {"result":["formed.com","northwestregisteredagent.com"]}
```

### 4. Affected instances (all confirmed)
| Host | Status |
|------|--------|
| `v2.onlineaccount.net` | Vulnerable — creates records |
| `v3.onlineaccount.net` | Vulnerable — creates records |
| `two.onlineaccount.net` | Vulnerable — creates records |

### 5. Accepted payload fields (all unauthenticated)
| Field | Type | Accepted | Notes |
|-------|------|----------|-------|
| `rating` | integer | Yes | Required |
| `page_url` | relative path | Yes | Required; must start with `/` |
| `comment` | string | Yes | Optional free-text |
| `company_id` | UUID | Yes | Optional; associates feedback with any company |
| `metadata` | object | Yes | `{route_name, host}` |
| `account_id` | UUID | Yes | Optional; associates feedback with any account |

## Validation Results

**Confirm unauthenticated access**: Both `rating` and `page_url` are required; omitting either returns a 422 with field errors — confirming the endpoint's validation logic runs without any authentication gate.

**Rate limiting**: Zero. Sequential submissions from the same IP create distinct UUID records every time with no throttle or 429 response observed.

**`company_id` injection**: Supplying a real customer UUID in `company_id` creates a feedback record associated with that customer. If the admin dashboard filters feedback by company (likely), an attacker can inject fabricated negative ratings or comment content into any customer's feedback history.

**XSS risk (untested — supervision required)**: The `comment` field accepts arbitrary strings and is stored server-side. If the admin panel renders comments without sanitization, a payload like `<script>...</script>` or `<img src=x onerror=...>` in `comment` would execute in any admin browser that opens the feedback record. This was NOT tested to avoid unauthorized impact on production data.

## Impact
1. **Feedback spam / queue flooding**: Attackers can create unlimited fake feedback records with no authentication or rate limit, flooding the internal feedback review queue.
2. **Account-targeted defamation**: By injecting a real customer's `company_id`, an attacker can associate fake 1-star ratings and false comments with any specific customer account, potentially affecting account management workflows.
3. **Potential Stored XSS** (requires supervision to confirm): If the `comment` field is rendered unsanitized in any admin or customer-facing view, a stored XSS payload could achieve session hijacking, admin credential theft, or customer account takeover.

## Recommendation
1. Require KC Bearer token authentication on `POST /api/v3/client/feedback`.
2. Add rate limiting (e.g., 10 requests/hour per IP via Rack::Attack).
3. Ignore or server-side validate `company_id` / `account_id` against the authenticated session's companies.
4. Sanitize `comment` field output in all admin and client-facing views.
5. Restrict `page_url` to a validated allowlist of known routes (endpoint already fetches `/feedback/sites` — enforce it server-side).

## Notes
- Test feedback records created during this engagement should be cleaned up by NWRA (IDs listed above plus several earlier test records).
- The XSS portion requires supervisor presence to test per engagement protocol; consider scheduling a supervised test session.
