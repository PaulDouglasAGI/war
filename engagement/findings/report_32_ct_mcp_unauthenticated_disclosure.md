# Report 32: CT Chat-Agent MCP Server — Unauthenticated Tool Catalog Disclosure

**Program:** Corporate Tools / NWRA (HackerOne)
**Severity:** High (CVSS 8.2)
**Status:** New
**Researcher:** peytonnafziger

---

## Summary

`chat-agent.corporatetools.com` hosts a Model Context Protocol (MCP) server instance that exposes its full tool catalog of 123 tools without any authentication. The server is the **Corporate Tools (CT) deployment** of the same `ct-agent-runtime-public-mcp v0.1.0` codebase documented in Report 30 (NWRA MCP). Together, two separate MCP gateway instances serve a combined 246 tool definitions — all of which reveal internal API schemas, parameter structures, and implementation details — to any unauthenticated requester.

This report documents the CT-specific deployment and its unique characteristics compared to the NWRA deployment covered in Report 30.

---

## Vulnerability Details

### Affected Endpoint
```
https://chat-agent.corporatetools.com/
```

### Authentication Bypass

Both `initialize` and `tools/list` JSON-RPC methods succeed with no authentication:

**Request — initialize (server info disclosure):**
```bash
curl -s -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}' \
  https://chat-agent.corporatetools.com
```

**Response:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2024-11-05",
    "capabilities": {
      "tools": {"listChanged": false},
      "resources": {"listChanged": false}
    },
    "serverInfo": {
      "name": "ct-agent-runtime-public-mcp",
      "version": "0.1.0"
    },
    "instructions": "Corporate Tools Public Agent Profile MCP gateway.\nThis versioned endpoint exposes the tools allowed by this agent."
  }
}
```

**Request — full tool catalog:**
```bash
curl -s -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  https://chat-agent.corporatetools.com
```
Response: **~550KB** JSON payload containing 123 complete tool definitions with full schemas.

---

## CT vs. NWRA Deployment Comparison

| Property | CT (`chat-agent.corporatetools.com`) | NWRA (`mcp.northwestregisteredagent.com`) |
|---|---|---|
| Server name | `ct-agent-runtime-public-mcp v0.1.0` | `ct-agent-runtime-public-mcp v0.1.0` |
| Instructions | "Corporate Tools Public Agent Profile MCP gateway." | (none returned in initialize) |
| Total tools | **123** | **126** |
| `v2_client_*` tools | 123 | 123 |
| `public_*` tools | **0** | **3** |
| Auth required for `tools/list` | No | No |

The CT deployment lacks the three `public_*` tools present on NWRA:
- `public_formation_bundles_tool` (returns internal entity_type_id UUIDs, pricing)
- `public_check_company_name_tool`
- `public_account_creation_tool`

Both deployments share the same 123 authenticated `v2_client_*` tools, confirming a single shared codebase with deployment-level feature flags controlling which tools are exposed.

---

## Full Tool Catalog (CT — 123 tools)

All tools are prefixed `v2_client__`:

```
v2_client__activate_email_hosting_addon_tool
v2_client__activate_monitoring_service_tool
v2_client__activate_website_hosting_addon_tool
v2_client__add_amendment_filing_to_cart_tool
v2_client__add_document_plan_upgrade_to_cart_tool
v2_client__add_domain_renewal_to_cart_tool
v2_client__add_ein_to_cart_tool
v2_client__add_email_hosting_to_cart_tool
v2_client__add_formation_to_cart_tool
v2_client__add_mail_plan_to_cart_tool
v2_client__add_new_domain_to_cart_tool
v2_client__add_phone_service_to_cart_tool
v2_client__add_product_to_cart_tool
v2_client__add_ra_service_to_cart
v2_client__add_vehicle_registration_to_cart_tool
v2_client__apply_filing_field_suggestions_tool
v2_client__apply_service_field_suggestions_tool
v2_client__attach_number_to_provisioned_service
v2_client__cancel_service_tool
v2_client__change_email_hosting_plan_tool
v2_client__change_phone_service_plan_tool
v2_client__check_company_name_tool
v2_client__check_webmail_server_reachability_tool
v2_client__checkout_cart_tool
v2_client__company_entity_catalog_tool
v2_client__create_company_tool
v2_client__create_document_request_tool
v2_client__create_document_unlock_invoice_tool
v2_client__create_domain_dns_record_tool
v2_client__create_domain_dns_zone_tool
v2_client__create_email_forwarding_tool
v2_client__delete_company_signature_tool
v2_client__delete_domain_dns_record_tool
v2_client__delete_domain_forwarding_tool
v2_client__delete_email_forwarding_tool
v2_client__discover_products_tool
v2_client__enable_autopay_tool
v2_client__get_account_shipping_address_tool
v2_client__get_account_summary_tool
v2_client__get_action_items_tool
v2_client__get_annual_reports_tool
v2_client__get_call_forwarding_tool
v2_client__get_cart_items_tool
v2_client__get_cnam_tool
v2_client__get_companies_tool
v2_client__get_company_details_tool
v2_client__get_company_ein_tool
v2_client__get_company_state_status_tool
v2_client__get_document_content_tool
v2_client__get_document_details_tool
v2_client__get_document_plan_upgrade_options_tool
v2_client__get_document_request_options_tool
v2_client__get_document_request_status_tool
v2_client__get_documents_tool
v2_client__get_domain_dns_records_tool
v2_client__get_domain_nameservers_tool
v2_client__get_domains_tool
v2_client__get_email_forwarding_tool
v2_client__get_email_hosting_plans_tool
v2_client__get_email_hosting_server_credentials_tool
v2_client__get_email_hosting_webmail_url_tool
v2_client__get_email_provider_mx_records_tool
v2_client__get_filing_field_suggestions_tool
v2_client__get_formation_completion_status_tool
v2_client__get_invoice_history_tool
v2_client__get_invoices_tool
v2_client__get_mail_forwarding_address_tool
v2_client__get_mail_scan_pending_actions_tool
v2_client__get_mail_scans_tool
v2_client__get_monitoring_report_tool
v2_client__get_monitoring_service_subscriptions_tool
v2_client__get_open_invoices_tool
v2_client__get_payment_method_details_tool
v2_client__get_pending_filings_tool
v2_client__get_phone_number_details_tool
v2_client__get_phone_numbers_tool
v2_client__get_plan_summary_tool
v2_client__get_service_actions_tool
v2_client__get_service_contacts_tool
v2_client__get_services_tool
v2_client__get_sms_messages_tool
v2_client__get_sms_opt_out_tool
v2_client__get_ssl_certificate_tool
v2_client__get_state_annual_report_tool
v2_client__get_subscription_summary_tool
v2_client__get_support_chat_tool
v2_client__get_upcoming_annual_reports_tool
v2_client__get_upcoming_filings_tool
v2_client__get_vehicle_registrations_tool
v2_client__get_voicemail_messages_tool
v2_client__get_website_hosting_plans_tool
v2_client__get_website_hosting_service_summary_tool
v2_client__get_wordpress_addon_plans_tool
v2_client__identify_company_signer_tool
v2_client__initiate_chat_session_tool
v2_client__list_hosted_domains_tool
v2_client__manage_domain_forwarding_tool
v2_client__manage_domain_nameservers_tool
v2_client__manage_domain_privacy_protection_tool
v2_client__manage_mail_scan_tool
v2_client__manage_phone_service_settings_tool
v2_client__manage_sms_opt_out_tool
v2_client__manage_voicemail_settings_tool
v2_client__navigate_tool
v2_client__open_add_payment_method_tool
v2_client__order_replacement_annual_report_tool
v2_client__order_state_annual_report_tool
v2_client__pay_invoice_tool
v2_client__provision_phone_number_tool
v2_client__remove_company_contact_tool
v2_client__remove_payment_method_tool
v2_client__request_refund_tool
v2_client__restart_domain_transfer_tool
v2_client__save_company_signature_tool
v2_client__save_service_contact_tool
v2_client__search_customer_memory_tool
v2_client__set_call_forwarding_tool
v2_client__set_cnam_tool
v2_client__set_domain_dns_records_bulk_tool
v2_client__set_domain_nameservers_tool
v2_client__submit_annual_report_tool
v2_client__transfer_domain_tool
v2_client__update_company_filing_tool
v2_client__update_company_signer_tool
v2_client__update_domain_registrant_tool
v2_client__update_service_field_tool
v2_client__view_customer_memory_tool
v2_client__write_customer_memory_tool
```

---

## High-Value Tool Schema Disclosures

The tool definitions reveal sensitive internal API structures. Notable examples:

**`v2_client__get_account_summary_tool`** — Reveals the account data model:
Discloses account ID fields, subscription tier structure, company association schema.

**`v2_client__get_email_hosting_server_credentials_tool`** — Implies credential retrieval:
If callable with a valid auth token, this tool would return email hosting server credentials.

**`v2_client__write_customer_memory_tool` / `v2_client__search_customer_memory_tool`** — AI memory persistence:
Customer memory is stored and retrievable via AI tools, implying persistent storage tied to account context.

**`v2_client__checkout_cart_tool` / `v2_client__pay_invoice_tool`** — Financial operations:
Full checkout and payment flows are accessible via MCP, exposing the payment API surface.

**`v2_client__get_sms_messages_tool` / `v2_client__get_voicemail_messages_tool`** — Communication data:
SMS and voicemail messages are accessible via AI tool calls, potentially enabling mass data retrieval with valid tokens.

---

## Security Impact

By combining Reports 30 and 32:

1. **Dual attack surface**: Two MCP endpoints expose the same 123 authenticated tool schemas + NWRA's 3 public tools
2. **Complete internal API mapping**: An attacker can enumerate all AI-accessible operations, their parameter schemas, and data types without credentials
3. **Targeted attack planning**: Tool names and schemas directly map to backend API routes, enabling precise exploit targeting
4. **Reconnaissance for auth bypass**: Schema knowledge aids in constructing minimal-privilege tokens or forged JWT claims
5. **Customer memory exfiltration path**: `write_customer_memory_tool` and `search_customer_memory_tool` reveal a persistent AI memory system — once auth is obtained, historical interaction data for all customers may be accessible

---

## Remediation

1. **Require authentication for `tools/list`**: Return 401 or error -32001 for unauthenticated `tools/list` requests (consistent with how authenticated tool *calls* are protected)
2. **Return minimal schemas**: For public deployments, only expose tool descriptions; omit full parameter schemas until after auth
3. **Apply consistently**: Both `mcp.northwestregisteredagent.com` and `chat-agent.corporatetools.com` require the same fix

---

## CVSS 3.1 Score: 8.2 (High)

```
AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N
```
- Network-accessible, no prerequisites, full tool catalog disclosure
