# Report 88: matomo.corporatetools.com — Wildcard CORS with Credentials Accepts Any Origin

## Summary
The Matomo analytics instance at `matomo.corporatetools.com/matomo.php` is configured with a reflected CORS policy that accepts **any** `Origin` header and returns `Access-Control-Allow-Credentials: true`. Unlike the ONA suffix-match CORS (which only accepts `*.corporatetools.com` or `*.onlineaccount.net`), Matomo's implementation reflects **arbitrary third-party origins** with credential access — meaning any website on the internet can make authenticated cross-origin requests to this endpoint.

## Severity
**Medium** — CVSS 3.1 Score: **5.3**

`AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N`

(Lower impact than ONA CORS because `matomo.php` only serves a 1×1 tracking GIF with no sensitive body data; Matomo admin/reporting endpoints are blocked at the load balancer)

## Affected Asset
- `matomo.corporatetools.com`

## Proof of Concept

### 1. No origin header — returns `Access-Control-Allow-Origin: *`
```bash
curl -si "https://matomo.corporatetools.com/matomo.php"
# access-control-allow-origin: *
# access-control-allow-credentials: true
```

### 2. With arbitrary third-party origin — reflects it with credentials
```bash
curl -si -H "Origin: https://evil.example.com" \
  "https://matomo.corporatetools.com/matomo.php"
# access-control-allow-origin: https://evil.example.com
# access-control-allow-credentials: true
```

```bash
curl -si -H "Origin: https://attacker.io" \
  "https://matomo.corporatetools.com/matomo.php"
# access-control-allow-origin: https://attacker.io
# access-control-allow-credentials: true
```

### 3. Server fingerprint disclosed
```
server: nginx/1.25.5
x-powered-by: PHP/8.4.28
```

### 4. CORS comparison with ONA
| Service | CORS Origin Match | Credentials |
|---|---|---|
| ONA (all instances) | `*.corporatetools.com`, `*.onlineaccount.net` | Yes |
| chat-agent | `*.corporatetools.com` | Yes |
| matomo | **Any origin** | **Yes** |

## Impact
- Any website can send credentialed cross-origin requests to `matomo.corporatetools.com`, causing Matomo session cookies to be sent with attacker-initiated requests
- If Matomo admin reporting endpoints become accessible (e.g., after a routing change removing the ELB block on `index.php`), visitor tracking data, raw page-visit logs, and analytics for all NWRA sites would be readable cross-origin from any attacker-controlled domain
- The pattern indicates a misconfigured wildcard CORS middleware applied broadly across services — a systemic risk if other services use the same approach

## Steps to Reproduce
```bash
curl -si -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Origin: https://evil.example.com" \
  "https://matomo.corporatetools.com/matomo.php" | grep -i "access-control"
# access-control-allow-origin: https://evil.example.com
# access-control-allow-credentials: true
```

## Remediation
- Restrict `Access-Control-Allow-Origin` to the specific NWRA domains that legitimately send tracking data (`corporatetools.com`, `northwestregisteredagent.com`, `onlineaccount.net`)
- Remove `Access-Control-Allow-Credentials: true` from the Matomo tracking endpoint — analytics tracking does not require credentialed cross-origin requests
- Do not reflect arbitrary `Origin` headers; maintain an explicit allowlist
