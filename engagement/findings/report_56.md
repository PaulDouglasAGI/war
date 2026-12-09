# Finding Report 56: Sensitive UUIDs in Legal API URL Query Parameters

**Date:** 2024-12-09  
**Target:** legal-api.corporatetools.com  
**Severity:** Low / Informational  
**CVSS v3.1:** 3.7 (AV:N/AC:H/PR:L/UI:N/S:U/C:L/I:N/A:N)  
**CWE:** CWE-598: Use of GET Request Method With Sensitive Query Strings  

---

## Summary

The Legal API service on `legal-api.corporatetools.com` passes sensitive identifiers—including `account_id`, `company_ids`, and `jwks_token`—as URL query parameters in GET requests. These identifiers appear in server-side access logs, browser history, Referer headers forwarded to third-party resources, and any HTTP intermediary that logs full request URIs. This violates OWASP best practices which recommend placing sensitive session identifiers in request bodies or headers rather than URLs.

---

## Affected Endpoints

```
GET /api/v1/legal-requests-account?session=true&jwks_token=true&account_id={UUID}&company_ids={UUID1},{UUID2}
GET /api/v1/legal-specs-mapped?account_id={UUID}
GET /api/v1/can-cancel-trademark-application?account_id={UUID}&company_id={UUID}
GET /api/v1/unlock-completed-legal-requests?account_id={UUID}
```

Identified via static analysis of the CT frontend JavaScript bundle (`ct_main_app.js`), specifically the `storeSessionToken` and `fetchLegalRequests` functions:

```javascript
// legal_requests.js (from decompiled frontend bundle)
storeSessionToken(e) {
  await R.post("client/legal_requests/store_session", {
    token: he.getters["session/getToken"]  // JWT sent in POST body ✓
  })
}

// But subsequent data fetches use GET with query params:
db.get(`/api/v1/legal-requests-account?session=true&jwks_token=true&account_id=${accountId}&company_ids=${companyIds.join(',')}`)
```

---

## Technical Details

### Verification

The endpoint pattern was confirmed by:

1. **Bundle analysis**: The frontend JavaScript bundle contains the full URL construction logic showing `account_id` and `company_ids` as query parameters.

2. **Endpoint accessibility**: Authentication is required (via Rails `_interslice_session` cookie set by the `store_session` POST endpoint), so the GET endpoints were not fully tested with live data.

3. **URL parameter presence**: The pattern `?session=true&jwks_token=true&account_id=UUID` is clearly constructed in the client code.

### Why This Is a Risk

1. **Server-side log exposure**: Web server access logs (Nginx, Apache, reverse proxies, load balancers, WAFs, CDNs) typically log full request URIs including query strings. This means every legal request lookup is logged with the customer's `account_id` and `company_ids`.

2. **Third-party log exposure**: If the page includes any third-party resources (analytics scripts, CDN assets, fonts), the browser sends a `Referer` header containing the full URL with query parameters on each request. This leaks `account_id` to those third parties.

3. **Browser history**: Query parameters are stored in browser history, bookmarks, and browser sync. A shared computer or family device could expose customer account identifiers.

4. **URL sharing**: Users may accidentally share URLs containing their `account_id` when seeking support or demonstrating a problem.

---

## Impact

- **Account ID leakage** to log aggregation systems, monitoring tools, and infrastructure operators
- **Company ID leakage** in the same vectors
- Potential for account enumeration or correlation attacks if logs are accessed by an attacker
- Violation of privacy best practices for customer data handling

The `account_id` UUID is a stable, persistent identifier. Combined with other information from the CORS vulnerability (finding report_1), guest endpoint bypasses (reports report_2, report_51, report_53), or other findings, leaked account IDs provide useful reconnaissance data to an attacker.

---

## Recommendation

Move sensitive identifiers out of URL query parameters:

1. **For read operations**: Use POST requests with identifiers in the JSON body, or pass them as custom HTTP headers (e.g., `X-Account-Id`).
2. **Alternatively**: Store `account_id` server-side in the `_interslice_session` cookie (which is already established by `store_session`) and retrieve it from the session rather than passing it on every request.
3. **Short-term**: Configure log redaction rules at the web server and WAF level to suppress `account_id` and `company_ids` parameter values from access logs.

---

## References

- OWASP Testing Guide: OTG-SESS-004 (Testing for Exposed Session Variables)
- CWE-598: Use of GET Request Method With Sensitive Query Strings
- RFC 7231 §5.5.2: Referer header security considerations

---

*Found during static analysis of CT frontend JavaScript bundle as part of authorized HackerOne engagement (handle: peytonnafziger)*
