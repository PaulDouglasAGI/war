# Finding #68: ONA v1 Session Endpoint Discloses Client IP Address and VPN Status Without Authentication

**Program:** NWRA / Corporate Tools HackerOne  
**Handle:** peytonnafziger  
**Date:** 2026-12-09  
**Severity:** Low (CVSS 3.7)

---

## Summary

The `/api/v1/session` endpoint on ONA (Online Account) instances returns the client's real IP address and VPN detection status without requiring authentication. This information is disclosed to any unauthenticated HTTP client in a JSON response alongside a standard 401 unauthorized error. The endpoint is confirmed on both the production instance (`accounts.northwestregisteredagent.com`) and the staging instance (`oauth.at.two.onlineaccount.net`).

---

## Technical Details

### Request

```
GET /api/v1/session HTTP/2
Host: accounts.northwestregisteredagent.com
X-HackerOne-Handle: peytonnafziger
```

### Response

```json
{
  "success": false,
  "is_vpn_session": false,
  "ip": "160.79.106.152",
  "messages": {
    "error": "unauthorized"
  }
}
```

**HTTP status code:** `200 OK`  
**Note:** The endpoint returns HTTP 200 even on unauthorized access, with the error in the response body rather than in the HTTP status.

### Confirmed on Multiple Instances

| Instance | Endpoint | IP Leaked |
|----------|----------|-----------|
| Production NWA | `https://accounts.northwestregisteredagent.com/api/v1/session` | ✅ Yes |
| Staging ONA | `https://oauth.at.two.onlineaccount.net/api/v1/session` | ✅ Yes (`160.79.106.154`) |
| `one.onlineaccount.net` | `https://one.onlineaccount.net/api/v1/session` | ✅ Yes (`160.79.106.146`) |
| `two.onlineaccount.net` | `https://two.onlineaccount.net/api/v1/session` | ✅ Yes (`160.79.106.152`) |
| `accounts.onlineaccount.net` | `https://accounts.onlineaccount.net/api/v1/session` | ✅ Yes (`160.79.106.152`) |

### Response Fields

| Field | Value (observed) | Sensitivity |
|-------|-----------------|-------------|
| `ip` | `160.79.106.152` | Client's real IP address |
| `is_vpn_session` | `false` | Whether client is behind a VPN |
| `success` | `false` | Auth failure indicator |
| `messages.error` | `"unauthorized"` | Standard error |

---

## Impact

1. **IP Address Leakage:** The endpoint exposes the client's real IP address to any unauthenticated request. For customers using VPNs for privacy, this could reveal their actual IP if the VPN client makes a request to this endpoint.

2. **VPN Detection Disclosure:** The `is_vpn_session` field reveals the platform's VPN detection capability. An attacker can probe this endpoint to determine whether their current IP is flagged as a VPN/proxy before attempting other attacks, allowing them to avoid detection controls.

3. **Information Gathering:** Combining the IP and VPN status allows an attacker to verify their anonymization posture against NWRA's detection logic before proceeding with other attacks.

4. **HTTP 200 on Unauthorized:** The endpoint returning HTTP 200 with auth error in the body is a minor inconsistency that may confuse client-side error handling.

---

## Attack Scenario

```bash
# Probe VPN detection without authenticating
curl -s https://accounts.northwestregisteredagent.com/api/v1/session
# Response: {"success":false,"is_vpn_session":false,"ip":"X.X.X.X","messages":{"error":"unauthorized"}}

# Attacker learns: (1) their real IP as seen by NWRA, (2) whether their VPN is detected
# Attacker can switch VPN providers until is_vpn_session=false before attacking
```

---

## Recommended Remediation

1. **Remove IP/VPN fields from unauthenticated responses.** The session endpoint should not return client IP or VPN status to unauthenticated requests.
2. **Return HTTP 401** (not 200) when authentication is required, following HTTP standards.
3. If VPN detection is needed for the authenticated session experience, only expose this data after authentication.

---

## CVSS 3.1

**Vector:** `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`  
**Score:** 3.7 (Low)

| Metric | Value |
|--------|-------|
| Attack Vector | Network |
| Attack Complexity | Low |
| Privileges Required | None |
| User Interaction | None |
| Scope | Unchanged |
| Confidentiality | Low |
| Integrity | None |
| Availability | None |
