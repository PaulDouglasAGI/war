# Report 34: CT Keycloak `corptools` Realm OIDC Metadata Exposes Full Internal Infrastructure Inventory

**Severity:** Medium (CVSS 5.3)
**CWE:** CWE-200 – Exposure of Sensitive Information to an Unauthorized Actor
**Target:** id.corporatetools.com (in-scope)
**Date:** 2026-12-09
**Status:** New

---

## Summary

The Keycloak (KC) OIDC well-known discovery endpoint for the `corptools` realm is publicly accessible without authentication and returns a `scopes_supported` array containing 47 entries. Among these are 30+ role-scopes that name every internal application, platform service, Kubernetes cluster, and DevOps tool integrated with Corporate Tools' single sign-on system. This disclosure allows an external attacker to enumerate the full internal infrastructure stack — including production cluster names, internal tooling codenames, and the existence of an AI-agent MCP Kubernetes integration — without any credentials.

---

## Vulnerable Endpoint

```
GET https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration
```

No authentication required. Returns HTTP 200 with full OIDC metadata.

---

## Technical Details

### Proof of Concept

```bash
curl -s "https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); [print(s) for s in sorted(d['scopes_supported'])]"
```

### Disclosed Scopes (47 total)

The following `*-roles` scopes are KC role-scopes: each one maps to a registered OAuth2 client for an internal application. Their names reveal the internal infrastructure:

#### Kubernetes Infrastructure (Two Clusters: "cornfield" and "hyrule")
```
devops-production-kubernetes-mcp-cornfield-production-roles
devops-production-kubernetes-mcp-cornfield-staging-roles
devops-production-kubernetes-mcp-cornfield-test-roles
devops-production-kubernetes-mcp-hyrule-production-roles
devops-production-kubernetes-mcp-hyrule-staging-roles
devops-production-cornfield-production-roles
devops-production-cornfield-staging-roles
devops-production-cornfield-test-roles
devops-production-spectra-roles
```

This reveals:
- Two distinct Kubernetes clusters: `cornfield` and `hyrule`
- Each cluster has separate MCP (Model Context Protocol) integrations
- Three environments are confirmed: production, staging, test

#### Data Infrastructure
```
devops-production-apache-trino-roles    (SQL query engine — implies a data warehouse)
devops-production-apache-superset-roles (data visualization/BI)
devops-production-jupyterhub-roles      (data science platform)
dagster-roles                           (data pipeline orchestrator)
openmetadata-roles                      (data catalog/metadata management)
```

#### Platform & Security Infrastructure
```
devops-production-harbor-roles          (private container registry)
devops-production-vault-roles           (HashiCorp Vault — secrets management)
devops-production-kafbat-roles          (Kafka/Kafbat — message broker)
devops-production-comms-roles           (internal communications)
devops-production-outline-roles         (Outline team wiki)
```

#### Deployment & Workflow
```
deployhub-roles                         (deployment management)
deployhub-agent-roles                   (DeployHub agent)
turboflows-roles                        (custom deployment/workflow tool)
temporal-ui-roles                       (Temporal workflow engine)
```

#### AI Agent Integration
```
ct-agent                                (Corporate Tools AI agent scope)
ct-agent-keycloak-mcp-roles             (CT Agent Keycloak MCP — AI agent managing KC via MCP)
```

#### Internal Collaboration & IT
```
vibe-kanban-roles                       (internal project management)
vibe-apps-platform-roles               (custom internal apps platform)
ticket-tracer-roles                    (internal ticketing)
it-bronkra-roles                       (custom IT tool "Bronkra")
it-bronkhog-roles                      (custom IT tool "Bronkhog")
it-cursor-gateway-roles                (Cursor AI coding assistant gateway)
it-tickets-roles                       (IT ticketing)
```

#### Admin Frontends
```
domains-admin-frontend-roles
v1-admin-frontend-roles
```

### Additional Finding: Dynamic Client Registration Endpoint Exposed

The OIDC metadata also reveals an open client registration endpoint:

```
"registration_endpoint": "https://id.corporatetools.com/auth/realms/corptools/clients-registrations/openid-connect"
```

If the `corptools` realm permits initial access token issuance or unauthenticated dynamic client registration, an attacker could register their own OIDC client, potentially enabling authorization_code flows that issue tokens with any registered scope including `ct-agent-keycloak-mcp-roles`.

---

## Impact

1. **Complete internal infrastructure inventory**: An attacker learns the names of all production clusters, internal tools, and their environments without any credentials. This dramatically reduces reconnaissance effort for targeted attacks.

2. **Kubernetes cluster enumeration**: Cluster names `cornfield` and `hyrule` and their associated MCP endpoints are revealed. If Kubernetes MCP servers exist publicly (as demonstrated in Report 32 and Report 30), an attacker now knows the cluster topology.

3. **AI agent attack surface**: The `ct-agent-keycloak-mcp-roles` scope reveals that an AI agent has MCP-based administrative access to Keycloak itself. This is a high-value target — an AI agent that can manage KC has the potential to modify users, roles, and authentication policies.

4. **HashiCorp Vault disclosed**: The existence of `devops-production-vault-roles` confirms Vault is used for secrets management. Combined with other disclosed endpoints, this helps map the attack surface.

5. **Cursor AI gateway**: `it-cursor-gateway-roles` suggests employees use Cursor AI coding assistant routed through an internal gateway, implying code and potentially secrets flow through it.

---

## Comparison with NWRA Realm

For contrast, the publicly accessible NWRA KC realm (`northwestregisteredagent.com` at `id.northwestregisteredagent.com`) exposes only 13 scopes — the standard KC set plus `claudeai` and `ctaccount`. The CT `corptools` realm exposes 47 scopes including the full internal devops stack. This suggests the `corptools` realm co-hosts both customer-facing and employee-facing application SSO, violating the principle of scope separation.

---

## Root Cause

OIDC well-known discovery endpoints (`/.well-known/openid-configuration`) are part of the OpenID Connect specification and are intentionally public. However, the `scopes_supported` field should contain only the minimum scopes needed for external/public clients. Internal role-mapping scopes for internal applications should be managed in a separate realm (or removed from the discovery document) to prevent this disclosure.

---

## Remediation

1. **Separate internal and external realms**: Move internal devops/tooling OIDC clients to a separate KC realm (e.g., `corptools-internal`) that is not accessible from the public internet, or restrict its `/.well-known/openid-configuration` to internal IP ranges.

2. **Minimize `scopes_supported`**: Remove internal role-scopes from the discovery document. These scopes do not need to be advertised to external clients.

3. **Restrict `registration_endpoint`**: If dynamic client registration is not needed publicly, disable it or require an initial access token obtained through a separate secure channel.

4. **Realm segregation audit**: Audit which KC clients in `corptools` realm are accessible from the public internet versus those intended only for internal use.

---

## CVSS 3.1 Score: 5.3 (Medium)

```
AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N
```

Network / Low complexity / No privileges / No user interaction / Low confidentiality impact (architecture metadata, not user data)
