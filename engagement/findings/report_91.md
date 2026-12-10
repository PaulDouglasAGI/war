# Report 91: Internal Container Instance ID Leaked via `x-agent-runtime-instance` Header

## Summary
The `chat-agent.corporatetools.com` AI agent service leaks internal container/pod instance identifiers on every HTTP response via a custom `x-agent-runtime-instance` header. This header exposes 32-character hexadecimal identifiers that reveal the internal infrastructure deployment pattern (multiple instances behind a load balancer) and can aid attackers in fingerprinting, targeted session fixation, or exploiting instance-specific state.

## Severity
**Low** (CVSS 3.1: 3.5)

**CVSS Vector**: AV:N/AC:L/PR:N/UI:R/S:U/C:L/I:N/A:N

## Affected Endpoint
- `https://chat-agent.corporatetools.com` — all paths

## Technical Details

### Observed Header
Every response from `chat-agent.corporatetools.com` includes:
```
x-agent-runtime-instance: c77d819a8adc46e5922136c73ea3ce73
```

The value is a 32-character lowercase hex string (128-bit identifier). By making several requests, different instance IDs are observed, confirming multiple containers behind a load balancer:

```
x-agent-runtime-instance: c77d819a8adc46e5922136c73ea3ce73
x-agent-runtime-instance: e2d76cc1d5a9407c8b02a62d7349b003
x-agent-runtime-instance: 1449dbc072a14cc5b0c01fc94a5dc423
x-agent-runtime-instance: 866a3bf491c34c74aa6f2cfb264a915d
x-agent-runtime-instance: 6cbdddf22f074bca80bad201dc716cb7
```

### Additional Information Disclosed
The `/health` endpoint (unauthenticated) returns `ok` and includes the instance header, confirming at least 5 running instances at time of testing.

The root path returns a `401` with `www-authenticate: Bearer resource_metadata="https://chat-agent.corporatetools.com/.well-known/oauth-protected-resource"`, exposing:
1. That the service uses OAuth 2.0 Protected Resource Metadata (RFC 9728)
2. The authorization server: `https://id.corporatetools.com/auth/realms/corptools` — a KC realm not documented publicly

### Security Impact
1. **Instance Fingerprinting**: An attacker can track which physical instance processes their requests, enabling instance-specific attacks (e.g., exploiting instance-local state, cache poisoning against a specific instance)
2. **Infrastructure Disclosure**: Reveals the deployment topology (5+ container instances), technology stack (uvicorn/Python), and internal naming convention
3. **Session Affinity Attacks**: If session state is instance-specific (a common FastAPI/uvicorn pattern), knowledge of instance IDs could aid in session fixation or replay attacks targeting a specific backend

### Verification
```bash
# Multiple requests show different instance IDs
for i in 1 2 3 4 5; do
  curl -si https://chat-agent.corporatetools.com/health \
    -H "X-HackerOne-Handle: peytonnafziger" | grep x-agent-runtime-instance
done
```

**Sample output**:
```
x-agent-runtime-instance: c77d819a8adc46e5922136c73ea3ce73
x-agent-runtime-instance: e2d76cc1d5a9407c8b02a62d7349b003
x-agent-runtime-instance: 1449dbc072a14cc5b0c01fc94a5dc423
...
```

### Additional Finding: Undisclosed KC Realm `corptools`
The `/.well-known/oauth-protected-resource` endpoint (unauthenticated, returns 200) discloses:
```json
{
  "resource": "https://chat-agent.corporatetools.com/",
  "authorization_servers": ["https://id.corporatetools.com/auth/realms/corptools"],
  "bearer_methods_supported": ["header"],
  "scopes_supported": ["openid","profile","email"]
}
```
This reveals the existence of the `corptools` realm on `id.corporatetools.com` — a realm not referenced in any public-facing documentation or the main CT frontend bundle (which references the `nwra` realm). The existence of this additional realm expands the internal authentication surface.

## Recommended Fix
1. **Remove the `x-agent-runtime-instance` header** from production responses, or gate it behind authentication
2. **Restrict `/.well-known/oauth-protected-resource`** to authenticated clients only, or at minimum remove instance-identifying headers from that endpoint

```python
# FastAPI middleware example to strip the header
@app.middleware("http")
async def remove_internal_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.pop("x-agent-runtime-instance", None)
    return response
```

## References
- [RFC 9728: OAuth 2.0 Protected Resource Metadata](https://datatracker.ietf.org/doc/html/rfc9728)
- [OWASP: Information Leakage](https://owasp.org/www-community/Improper_Error_Handling)
