# Report 20: Payment Tokenizer Service Publicly Exposed at tokenizer.onlineaccount.net

## Summary

The internal payment card tokenization service (`tokenizer.onlineaccount.net`) is reachable from the public internet. While the service itself is currently returning 503 (temporarily unavailable), the subdomain resolves, the CDN/load balancer responds, and Swagger/API documentation paths return 403 (indicating they exist and are specifically access-controlled rather than absent). Feature flags from the unauthenticated `/api/v1/features` endpoint on adjacent hosts reveal detailed internal architecture of this service.

## Affected Host

- `https://tokenizer.onlineaccount.net`

## Vulnerability Details

### Service Accessibility

The tokenizer subdomain is publicly resolvable and responds via HTTPS through an AWS Elastic Load Balancer:

```
GET https://tokenizer.onlineaccount.net/
→ HTTP 503 Service Temporarily Unavailable (via awselb/2.0)

GET https://tokenizer.onlineaccount.net/swagger
→ HTTP 403 Forbidden (via awselb/2.0)

GET https://tokenizer.onlineaccount.net/swagger/index.html
→ HTTP 403 Forbidden

GET https://tokenizer.onlineaccount.net/api/swagger.json
→ HTTP 503 (via awselb/2.0)
```

The 403 on `/swagger` and all `/swagger/*` paths (while all other paths return 503) is significant: the ELB is returning 403 specifically for swagger paths (IP allowlist or access policy), confirming Swagger documentation is configured and present on this service. The documentation is blocked only by an IP-based ACL, not by its absence.

### Feature Flags Disclose Internal Architecture

The unauthenticated `/api/v1/features` endpoint (Finding 13) exposes detailed tokenizer service configuration, confirming this is a production payment processing backend:

```json
"tokenizer_api": true,
"tokenizer_credential_swap": false,
"tokenizer_mtls_degraded": false,
"tokenizer_origin_diagnostics": true,
"tokenizer_projection_consume_automated_clearing_houses": true,
"tokenizer_projection_consume_banned_neutrino_fields": true,
"tokenizer_projection_consume_blocked_ip_addresses": true,
"tokenizer_projection_consume_blocked_ip_requests": true,
"tokenizer_projection_consume_card_banning_events": true,
"tokenizer_projection_consume_cards": true,
"tokenizer_projection_consume_clients": true,
"tokenizer_projection_consume_customers": true,
"tokenizer_projection_consume_data_hash_records": true,
"tokenizer_projection_consume_gateway_errors": true,
"tokenizer_projection_consume_maxmind_records": true,
"tokenizer_projection_consume_minfraud_settings": true,
"tokenizer_projection_consume_payment_gateways": true,
"tokenizer_projection_consume_payment_method_validations": true,
"tokenizer_projection_consume_payment_methods": true,
"tokenizer_projection_consume_payments": true,
"tokenizer_projection_consume_verified_customers": true,
"tokenizer_projection_masked_window_only": true
```

**What this reveals:**
- The tokenizer uses an **event sourcing / CQRS architecture** with named "projection consumers" for each domain object (cards, customers, payments, payment methods, gateways)
- **mTLS** is configured: `tokenizer_mtls_degraded: false` means mTLS authentication is active (when this flag is `true` = degraded, it falls back to regular TLS)
- **MaxMind/MinFraud** integration: fraud detection data is being consumed
- **Neutrino** integration: card banning and IP blocking via Neutrino API
- **Credential swap feature** exists but is disabled
- ACH (Automated Clearing House) processing is integrated
- Origin diagnostics are enabled, suggesting cross-origin payment flows are being debugged

### Impact

An attacker who discovers this subdomain gains:
1. **Confirmation of a production payment card tokenizer** accessible via internet-facing subdomain
2. **API documentation location** (`/swagger`) — obtainable if IP restriction is bypassed (e.g., from a compromised internal system or via SSRF)
3. **Detailed knowledge of the event-sourced architecture** to plan targeted attacks
4. **Third-party integrations** (MaxMind MinFraud, Neutrino) that could be targeted separately
5. **Knowledge of mTLS** — an attacker knowing mTLS is used would focus on obtaining client certificates

If the IP allowlist on the ELB is misconfigured or removed, the tokenizer's payment card APIs would be directly accessible from the internet.

## Steps to Reproduce

```bash
# Service responds (503 = temporarily down, not absent)
curl -v https://tokenizer.onlineaccount.net/
# → HTTP 503 from awselb/2.0

# Swagger docs are protected (403 = blocked by ACL, not absent)
curl -v https://tokenizer.onlineaccount.net/swagger
# → HTTP 403 from awselb/2.0

# Architecture disclosed via features endpoint
curl https://nch.onlineaccount.net/api/v1/features | jq '.tokenizer_api, .tokenizer_mtls_degraded'
# → true, false
```

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N**
**Score: 5.3 (Medium)**

Rationale: Unauthenticated network access to a payment processing subdomain with architectural disclosure. No direct data access currently due to 503 state and mTLS on the API layer.

## Recommendations

1. Move `tokenizer.onlineaccount.net` behind VPN/private networking — no internet-facing subdomain should exist for internal payment processing
2. Remove the public DNS record for `tokenizer.onlineaccount.net`
3. Restrict Swagger documentation to internal network only (currently only done via IP ACL at ELB — defense in depth requires also authentication)
4. Remove tokenizer-specific feature flag keys from the publicly accessible `/api/v1/features` endpoint

## Related Findings

- Finding 13: `/api/v1/features` unauthenticated endpoint that leaks tokenizer flags
- Finding 22: Additional OAP subdomains exposing `/api/v1/features`
