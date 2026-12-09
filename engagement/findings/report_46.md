# Report 46: Unauthenticated Feature Flag Disclosure Leaks Internal Architecture and Security Configuration

## Severity
**Medium** (CVSS ~5.3 — unauthenticated information disclosure; no direct exploitation without chaining)

## Target
- `accounts.northwestregisteredagent.com`
- `one.onlineaccount.net`
- `two.onlineaccount.net`
- `accounts.onlineaccount.net`
- `api.onlineaccount.net`
- `formed.onlineaccount.net`
- `quickpay.corporatetools.com`
- `quickpay.northwestregisteredagent.com`
- (and presumably all ONA hosts)

## Summary
The `/api/v1/features` endpoint returns a comprehensive JSON object containing ~270 internal feature flags without any authentication requirement. This endpoint is served by the v1 Rails API (confirmed via `x-trace-id: v1-api_...`) and returns an identical 10,586-byte response across all tested hosts, indicating it is a global, unauthenticated configuration disclosure endpoint.

The disclosed flags reveal internal architecture details, security control states, payment processor integrations, AI/LLM provider configurations, and rate-limiting bypass states.

## Steps to Reproduce

```
curl -s "https://accounts.northwestregisteredagent.com/api/v1/features"
```

Returns 270 feature flags. All eight tested hosts return the identical response.

## Evidence

Tested hosts — all return HTTP 200 / 10,586 bytes:
```
accounts.northwestregisteredagent.com
one.onlineaccount.net
two.onlineaccount.net
accounts.onlineaccount.net
api.onlineaccount.net
formed.onlineaccount.net
quickpay.corporatetools.com
quickpay.northwestregisteredagent.com
```

Subset of sensitive flags disclosed without authentication:

**Security control state:**
```json
"security_signup_caller_auth_enforce": false
"security_signup_caller_signing_disabled": false
"rate_limit_embed_token_bypass": false
"rate_limit_guest_mint_bypass": false
"rate_limit_signup_mint_bypass": false
"tokenless_signup_disabled": false
"2fa_disable_legacy_logins": true
"2fa_disable_lowtraffic_v1auth_endpoints": true
"free_signup_risk_scoring_enabled": true
```

**Payment processor / tokenizer internals:**
```json
"tokenizer_api": true
"tokenizer_mtls_degraded": false
"tokenizer_credential_swap": false
"tokenizer_origin_diagnostics": true
"tokenizer_projection_consume_cards": true
"tokenizer_projection_consume_payment_methods": true
"venmo_enabled": true
"payments_iframe_enabled": true
```

**AI/LLM provider disclosure:**
```json
"llm_glm_deepseek_split": false
"mcp_client_ai_formation_checkout": true
"ai_chat_generated_ui": false
"ai_chat_memory_summary": true
```

**MCP admin tool surface:**
```json
"mcp_admin_company_tools": true
"mcp_admin_phone_tools": true
"mcp_admin_pod_tools": true
"mcp_client_account_contact_write_tools": true
"mcp_client_company_details_write_tools": true
"mcp_client_document_upload": true
"mcp_client_monitoring_tools": true
```

**Internal workflow services:**
```json
"autodoc_arizona_documents": true
"autodoc_california_documents": true
"autodoc_srfax_filingsupport_ingestion": true
"caller_verification": true
"card_block_risk_check": true
"digital_mail_config_tasks": true
"filing_task_ingest": true
```

## Impact

An attacker mapping the system learns:
1. **Which rate-limit bypass flags exist** (`rate_limit_*_bypass`), confirming rate limiting is implemented and naming specific bypass mechanisms for fuzzing/targeting.
2. **Security enforcement state** — `security_signup_caller_auth_enforce: false` reveals that signup caller auth is in advisory (not blocking) mode, which may lower the effective security of the signup flow.
3. **Tokenizer service configuration** — reveals existence of a separate tokenizer service with mTLS, credential swap, and projection consumers, providing an attack surface map for PCI-scoped components.
4. **LLM provider leak** — `llm_glm_deepseek_split` discloses DeepSeek GLM is under evaluation/integration, which could inform prompt injection targeting.
5. **MCP admin write tools** — reveals which Claude MCP tools exist and have write access to customer data (company details, account contacts, documents), useful for targeting AI-assisted customer service flows.
6. **Internal service names** — `autodoc_srfax`, `autodoc_florida_ingestion`, `stageline_*`, `caller_verification`, `cpe_fulfillment_corpid` name internal microservices.

## Recommended Fix

Apply authentication (at minimum, an API key or IP allowlist) to the `/api/v1/features` endpoint. Feature flags that need to be visible to unauthenticated users (e.g., frontend feature toggles) should be served from a filtered endpoint that exposes only client-side UI flags, not security/infrastructure flags.
