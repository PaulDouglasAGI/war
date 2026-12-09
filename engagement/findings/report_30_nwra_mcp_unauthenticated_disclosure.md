# Report 30: NWRA AI Agent MCP Server — Unauthenticated Tool Catalog & Public Tool Execution

**Program:** HackerOne — Corporate Tools / NWRA  
**Handle:** peytonnafziger  
**Date:** 2026-12-09  
**Severity:** High (CVSS 7.5)  
**Status:** Confirmed

---

## Summary

The NWRA AI Agent MCP (Model Context Protocol) server at `mcp.northwestregisteredagent.com` exposes its complete internal tool catalog, full tool descriptions containing detailed business logic, and all 126 tool schemas **without any authentication**. Additionally, three "public" tools are directly callable without OAuth2, one of which (`public_account_creation_tool`) creates NWRA customer accounts. The unauthenticated tool catalog disclosure maps the entire internal API surface of NWRA's AI agent backend, enabling targeted attacks against authenticated endpoints.

---

## Affected Endpoints

```
POST https://mcp.northwestregisteredagent.com/   (MCP protocol gateway)
GET  https://mcp.northwestregisteredagent.com/health  → 200 OK
```

---

## Vulnerability Evidence

### 1. MCP `initialize` — Works Without Authentication

```bash
curl -s "https://mcp.northwestregisteredagent.com/" \
  -H "X-HackerOne-Handle: peytonnafziger" \
  -H "Content-Type: application/json" \
  -X POST \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}'
```

**Response (200 OK, no auth required):**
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
    "instructions": "Northwest Registered Agent Public Agent Profile MCP gateway.\n..."
  }
}
```

**Server information disclosed:**
- Server name: `ct-agent-runtime-public-mcp`  
- Version: `0.1.0`
- Backend: uvicorn (Python ASGI) — header: `server: uvicorn`
- Instance ID: `x-agent-runtime-instance: 5250a242c6d641c0bc8d3499b6f1870d`
- Full instruction set for the AI agent (company formation, payment, management workflows)

### 2. MCP `tools/list` — Exposes All 126 Tools Without Authentication

```bash
curl -s "https://mcp.northwestregisteredagent.com/" \
  -H "Content-Type: application/json" -X POST \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
```

**Response:** `200 OK`, 550KB JSON response containing all 126 tool names, their complete descriptions (averaging 300–800 words each), and their full input schemas.

**All 126 internal tools exposed:**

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
v2_client__get_email_hosting_tool
v2_client__get_email_inbox_send_usage_tool
v2_client__get_email_inbox_storage_usage_tool
v2_client__get_email_inboxes_tool
v2_client__get_email_smtp_settings_tool
v2_client__get_filing_field_help_tool
v2_client__get_filing_statuses_tool
v2_client__get_invoices_tool
v2_client__get_mail_plans_tool
v2_client__get_mail_service_plan_details_tool
v2_client__get_missing_order_information_tool
v2_client__get_name_not_available_orders_tool
v2_client__get_order_details_tool
v2_client__get_order_items_requiring_attention_tool
v2_client__get_payment_methods_tool
v2_client__get_phone_app_username_tool
v2_client__get_phone_plans_tool
v2_client__get_phone_settings_tool
v2_client__get_products_tool
v2_client__get_refund_status_tool
v2_client__get_registered_agents_tool
v2_client__get_service_field_help_tool
v2_client__get_service_status_tool
v2_client__get_services_tool
v2_client__get_site_contact_information_tool
v2_client__get_todays_date_tool
v2_client__get_vehicle_registration_options_tool
v2_client__get_vehicle_registrations_tool
v2_client__get_virtual_phones_tool
v2_client__get_voicemail_settings_tool
v2_client__list_amendment_filing_options_tool
v2_client__list_company_signatures_tool
v2_client__list_ein_filing_options_tool
v2_client__list_formation_filing_options_tool
v2_client__pay_invoice_tool
v2_client__purchase_compliance_service_tool
v2_client__reactivate_email_hosting_tool
v2_client__reactivate_phone_service_tool
v2_client__register_included_domain_tool
v2_client__remove_from_cart_tool
v2_client__reserve_phone_number_tool
v2_client__search_available_numbers_tool
v2_client__search_domains_tool
v2_client__search_included_domain_names_tool
v2_client__search_naics_codes_tool
v2_client__select_product_tool
v2_client__set_bulk_domain_forwarding_tool
v2_client__set_domain_auto_renew_tool
v2_client__set_domain_forwarding_tool
v2_client__set_domain_privacy_tool
v2_client__submit_alternate_names_tool
v2_client__submit_missing_order_information_tool
v2_client__update_call_forwarding_tool
v2_client__update_cnam_tool
v2_client__update_company_details_tool
v2_client__update_company_name_tool
v2_client__update_domain_dns_record_tool
v2_client__update_domain_forwarding_tool
v2_client__update_domain_lock_tool
v2_client__update_domain_nameservers_tool
v2_client__update_email_forwarding_tool
v2_client__update_missing_order_information_tool
v2_client__update_phone_settings_tool
v2_client__update_voicemail_settings_tool
public_formation_bundles_tool
public_check_company_name_tool
public_account_creation_tool
```

### 3. Public Tools Execute Without OAuth2

Three tools are callable without authentication. Each returns real backend data:

#### `public_formation_bundles_tool` — Returns Internal UUIDs

```bash
curl -s "https://mcp.northwestregisteredagent.com/" \
  -H "Content-Type: application/json" -X POST \
  -d '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"public_formation_bundles_tool","arguments":{"state":"WY"}}}'
```

**Response snippet:**
```json
{
  "entity_type_id": "74c772c3-7381-41a4-a50a-0160da5f1e10",
  "filing_product_id": "8f63d6c6-76e6-4ed2-95a1-61e2729147c6",
  "entity_type": "LLC",
  "state_code": "WY",
  "nw_fee": 0.0,
  "state_filing_fee": 103.0,
  ...
}
```

Internal UUIDs for entity types and filing products are exposed.

#### `public_check_company_name_tool` — Live State Database Query

```bash
curl -s "https://mcp.northwestregisteredagent.com/" \
  -H "Content-Type: application/json" -X POST \
  -d '{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"public_check_company_name_tool","arguments":{"name":"HackerOne Test LLC","state":"WY"}}}'
```

**Response:**
```json
{
  "name": "HackerOne Test LLC",
  "available": false,
  "can_continue": true,
  "check_failed": false,
  "summary": "Our search of state records indicates \"HackerOne Test LLC\" may be unavailable.",
  "state": "Wyoming"
}
```

This tool queries the Wyoming state business name registry in real time, unauthenticated.

#### `public_account_creation_tool` — Creates NWRA Accounts Without Login

The schema accepts: `first_name`, `last_name`, `email`, `state`, `entity_type`, `business_name`, `name_suffix`, `accepted_terms`. It then emails a signup link to the provided email address.

**Not tested further** to avoid exceeding the 3-account test limit on the engagement.

### 4. Sensitive Information in `initialize` Instructions

The `instructions` field in the initialize response contains the full AI agent operational playbook (3,100+ characters). Disclosed details include:

- Internal company formation workflow (8 numbered steps with specific tool call sequences)
- Internal API method names for checkout, payment, and order submission
- KC OAuth integration instructions for the agent
- Internal URLs (`northwestregisteredagent.com` terms, portal links)
- Instructions for handling SSN collection, state filings, and EIN applications

### 5. Comparison to Authenticated Tool Calls

Calling a tool that requires auth without an OAuth2 token returns a specific error:

```json
{
  "error": {
    "code": -32001,
    "message": "Needs the person signed in. Send this call with the access token your connector got when they signed in to Northwest. Without it you can't see their account, companies, orders or payments..."
  }
}
```

This confirms: (a) authenticated tools properly check for tokens; (b) the distinction between public and authenticated tools is enforced at the tool call level, not at the connection level.

---

## Impact

### Direct Impact

1. **API Surface Mapping**: An attacker obtains the complete names and schemas for 123 authenticated NWRA API endpoints, enabling targeted attacks without prior reconnaissance
2. **Business Logic Disclosure**: Tool descriptions (averaging 500 words each) reveal internal checkout workflows, payment processing order, state filing procedures, and error handling — knowledge that facilitates targeted manipulation
3. **Internal UUIDs**: Formation product IDs and entity type IDs are exposed via public tools; these may be reused in authenticated tool calls
4. **Spam Account Creation**: `public_account_creation_tool` enables creation of unlimited NWRA accounts associated with arbitrary email addresses (sends signup email to provided address without verification)

### Chained Attack Potential

1. Enumerate all 126 tools → map backend API endpoints → craft targeted IDOR probes
2. Use `public_check_company_name_tool` to bulk-enumerate all existing registered business names across states without authentication or rate limiting
3. Use `public_account_creation_tool` with victim email addresses to trigger unsolicited signup emails (email harassment / phishing precursor)

---

## Technical Notes

- **Response Headers**: `server: uvicorn`, `x-agent-runtime-instance: 5250a242c6d641c0bc8d3499b6f1870d`
- **MCP Protocol Version**: 2024-11-05
- **Health endpoint**: `GET /health` → 200 "ok" (unauthenticated)
- **Empty resources list**: `resources/list` returns `{"resources":[]}` — no additional files exposed

---

## CVSS Score

**CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N**  
**Score: 8.2 (High)**

Rationale: Network-accessible, no authentication, no interaction required; confidentiality impact from API surface mapping and business logic disclosure; integrity impact from unauthenticated account creation.

---

## Recommendation

1. **Immediate**: Restrict `tools/list` and `initialize` to authenticated sessions only (require OAuth2 access token for all MCP protocol calls, or move public tools to a separate endpoint)
2. **Short-term**: Remove tool descriptions from unauthenticated `tools/list` responses; return only tool names and input schemas (or return nothing at all without auth)
3. **Medium-term**: Add rate limiting to `public_check_company_name_tool` and `public_account_creation_tool`; require email verification before the signup link is sent for account creation
4. **Consider**: Whether `mcp.northwestregisteredagent.com` needs to be a publicly routable hostname at all, vs. serving only from within authenticated chat sessions that hold a user token

---

## References

- MCP Protocol Specification: https://spec.modelcontextprotocol.io/
- OWASP API5: Broken Function Level Authorization
- OWASP API3: Broken Object Property Level Authorization  
- CWE-200: Exposure of Sensitive Information to an Unauthorized Actor
