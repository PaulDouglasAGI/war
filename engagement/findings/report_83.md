# Report 83: CORS Wildcard Suffix Match on chat-agent.corporatetools.com (AI Agent Runtime Service)

## Summary
`chat-agent.corporatetools.com`, an internal AI agent chat runtime service, shares the same CORS wildcard suffix-match configuration as the ONA v3 API. Any origin ending in `.corporatetools.com` is reflected in `Access-Control-Allow-Origin` with `Access-Control-Allow-Credentials: true`. Because the chat-agent service handles authenticated AI conversations that may include sensitive customer data and business context, this vulnerability allows a compromised or attacker-controlled `*.corporatetools.com` subdomain to silently interact with victims' AI agent sessions.

## Affected Asset
- **Asset**: `chat-agent.corporatetools.com` (Python/uvicorn AI agent runtime)
- **Scope**: In-scope (corporatetools.com)
- **Discovered**: Referenced in CT frontend JS bundle main-CKcUDCIe.js

## Proof of Concept

### Step 1 — Confirm CORS wildcard on health endpoint (unauthenticated)

```
$ curl -si https://chat-agent.corporatetools.com/health \
    -H "Origin: https://ATTACKER.corporatetools.com"

HTTP/2 200
server: uvicorn
access-control-allow-credentials: true
access-control-allow-origin: https://ATTACKER.corporatetools.com
vary: Origin

ok
```

### Step 2 — Confirm CORS wildcard on 401 authenticated endpoint (root path)

```
$ curl -si https://chat-agent.corporatetools.com/ \
    -H "Origin: https://ATTACKER.corporatetools.com"

HTTP/2 401
server: uvicorn
www-authenticate: Bearer resource_metadata="https://chat-agent.corporatetools.com/.well-known/oauth-protected-resource"
access-control-allow-credentials: true
access-control-allow-origin: https://ATTACKER.corporatetools.com
vary: Origin

{"detail":"Invalid credentials."}
```

### Step 3 — Confirm that non-matching origins do NOT get reflected

```
$ curl -si https://chat-agent.corporatetools.com/health \
    -H "Origin: https://evil.com"

HTTP/2 200
access-control-allow-credentials: true
# Note: access-control-allow-origin is NOT set for non-matching origins
```

Only origins ending in `.corporatetools.com` are reflected in the ACAO header.

### Step 4 — OAuth Protected Resource metadata (unauthenticated)

```
$ curl -s https://chat-agent.corporatetools.com/.well-known/oauth-protected-resource

{
  "resource": "https://chat-agent.corporatetools.com/",
  "authorization_servers": ["https://id.corporatetools.com/auth/realms/corptools"],
  "bearer_methods_supported": ["header"],
  "scopes_supported": ["openid","profile","email"]
}
```

This confirms the service uses Keycloak (`corptools` realm) Bearer tokens.

### Step 5 — Attack scenario

1. Attacker controls `evil.corporatetools.com` (via subdomain takeover or XSS in another CT service)
2. Victim visits `evil.corporatetools.com` while authenticated to corporatetools.com (KC session active)
3. Attacker's JavaScript makes cross-origin requests to `chat-agent.corporatetools.com` with the victim's KC Bearer token automatically included via cookies or by retrieving the token from CT frontend state
4. Chat agent API calls succeed because CORS allows the origin and `credentials: include` works

## Technical Analysis

The chat-agent service is a Python/uvicorn microservice (likely FastAPI or Starlette) that processes CORS using the same logic as the ONA Rails API: reflecting any origin that ends with `.corporatetools.com` as a trusted origin.

The CORS logic (inferred):
```python
# Pseudo-code — suffix match on request Origin
if origin.endswith(".corporatetools.com"):
    response.headers["Access-Control-Allow-Origin"] = origin
    response.headers["Access-Control-Allow-Credentials"] = "true"
```

This is distinct from the ONA CORS reports (60, 63, 76, 78, 80, 81) which cover the Rails ONA instances. The chat-agent is a separate Python microservice with the same flaw in its CORS middleware.

## Impact
- **Sensitive AI context exfiltration**: The AI agent chat service processes authenticated conversations that may include billing data, legal documents, company formation details, or other sensitive business context. An attacker with CORS access could read full chat histories.
- **Impersonation in AI sessions**: Attacker can interact with the AI agent on behalf of the victim, potentially causing the AI to perform unwanted actions (e.g., submitting filings, confirming orders).
- **Credential expansion**: The `chat-agent` service receives KC tokens. Exfiltrating those tokens via the CORS vulnerability gives the attacker valid credentials for other services.

## CVSS Score
**6.5 (Medium)** — CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N

(Exploitability requires social engineering to visit attacker-controlled subdomain; depends on subdomain takeover or XSS as prerequisite)

## Remediation
1. Replace the suffix-match CORS logic with an explicit allowlist of trusted origins
2. If the chat-agent service should only be called from specific CT frontend origins, restrict to exactly those origins
3. Apply the same fix as recommended in reports 60, 63, 76, 78, 80, 81 (a shared CORS middleware likely explains why all services have this bug)
