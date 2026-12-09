# HackerOne Report: OIDC Well-Known Configuration Leaks Entire Internal Infrastructure Tech Stack

**Program:** Corporate Tools  
**Handle:** peytonnafziger  
**Severity:** Medium (CVSS 5.3)

---

## Summary

The Corporate Tools Keycloak realm (`id.corporatetools.com`, realm: `corptools`) publicly exposes 47 OAuth 2.0 scopes in its unauthenticated OIDC well-known configuration endpoint. These scopes reveal the complete internal technology stack, internal infrastructure naming conventions, Kubernetes cluster names, DevOps tooling, data infrastructure, and internal service identifiers — all without any authentication.

## Affected Endpoint

**URL:** `https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration`  
**Authentication required:** None  
**Method:** GET

## Proof of Concept

```bash
curl -s "https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration" \
  -H "X-HackerOne-Handle: peytonnafziger" | python3 -c "
import sys,json
d=json.load(sys.stdin)
print('Total scopes:', len(d['scopes_supported']))
for s in d['scopes_supported']:
    print(' ', s)
"
```

**Output (47 scopes):**
```
acr
address
basic
ct-agent
ct-agent-keycloak-mcp-roles
ctaccount
dagster-roles
deployhub-agent-roles
deployhub-roles
devops-production-apache-superset-roles
devops-production-apache-trino-roles
devops-production-comms-roles
devops-production-cornfield-production-roles
devops-production-cornfield-staging-roles
devops-production-cornfield-test-roles
devops-production-harbor-roles
devops-production-jupyterhub-roles
devops-production-kafbat-roles
devops-production-kubernetes-mcp-cornfield-production-roles
devops-production-kubernetes-mcp-cornfield-staging-roles
devops-production-kubernetes-mcp-cornfield-test-roles
devops-production-kubernetes-mcp-hyrule-production-roles
devops-production-kubernetes-mcp-hyrule-staging-roles
devops-production-open-webui-roles
devops-production-outline-roles
devops-production-spectra-roles
devops-production-vault-roles
domains-admin-frontend-roles
email
it-bronkhog-roles
it-bronkra-roles
it-cursor-gateway-roles
it-tickets-roles
microprofile-jwt
offline_access
openmetadata-roles
openid
phone
profile
roles
temporal-ui-roles
ticket-tracer-roles
turboflows-roles
v1-admin-frontend-roles
vibe-apps-platform-roles
vibe-kanban-roles
web-origins
```

## Sensitive Information Disclosed

### Infrastructure and Cluster Names
- **Kubernetes clusters:** `cornfield` (prod/staging/test) and `hyrule` (prod/staging) — full cluster naming convention exposed
- **Internal project codenames:** "cornfield", "hyrule", "spectra", "bronkhog", "bronkra"

### DevOps Tooling (attackers can target these services)
| Service | Scope | Significance |
|---------|-------|--------------|
| HashiCorp Vault | `devops-production-vault-roles` | Secrets management — high-value target |
| Apache Kafka (Kafbat UI) | `devops-production-kafbat-roles` | Message queue infrastructure |
| Harbor Container Registry | `devops-production-harbor-roles` | Container images — supply chain risk |
| DeployHub | `deployhub-roles`, `deployhub-agent-roles` | CD pipeline — high-value target |
| JupyterHub | `devops-production-jupyterhub-roles` | Data science notebooks |
| Apache Superset | `devops-production-apache-superset-roles` | BI dashboards with database access |
| Apache Trino | `devops-production-apache-trino-roles` | Distributed SQL query engine over data lakes |
| OpenMetadata | `openmetadata-roles` | Data catalog with schema visibility |

### AI/Automation Tooling
| Service | Scope |
|---------|-------|
| Open WebUI | `devops-production-open-webui-roles` |
| Cursor AI gateway | `it-cursor-gateway-roles` |
| CT Agent (MCP) | `ct-agent`, `ct-agent-keycloak-mcp-roles` |

### Internal Admin Surfaces
| Service | Scope |
|---------|-------|
| Outline (wiki/docs) | `devops-production-outline-roles` |
| Temporal.io (workflow) | `temporal-ui-roles` |
| TurboFlows | `turboflows-roles` |
| Vibe Platform | `vibe-apps-platform-roles`, `vibe-kanban-roles` |
| Admin frontend v1 | `v1-admin-frontend-roles` |
| Domains admin | `domains-admin-frontend-roles` |
| IT tickets | `it-tickets-roles`, `ticket-tracer-roles` |
| Internal comms | `devops-production-comms-roles` |

## Impact

An attacker conducting reconnaissance against Corporate Tools can:

1. **Target specific services**: Knowing HashiCorp Vault, Harbor, and DeployHub exist allows targeted attacks against those systems
2. **Enumerate attack surface**: Two distinct Kubernetes clusters ("cornfield" and "hyrule") with known environment names
3. **Understand data infrastructure**: Trino + Superset + OpenMetadata reveals a data lake with business intelligence dashboards
4. **Social engineering**: Knowing internal project names (cornfield, hyrule, spectra) enables more convincing phishing attacks against employees
5. **Supply chain targeting**: Harbor registry exposure means container image poisoning attacks are more feasible once credentials are obtained

## Comparison

The NWRA realm (`id.northwestregisteredagent.com`) only exposes 13 standard scopes (`openid`, `profile`, `email`, `phone`, etc.) — the CT realm exposure is anomalous and exceeds what any public-facing OIDC configuration should reveal.

**Note:** The NWRA realm unexpectedly contains a `claudeai` scope (not standard OIDC), which may indicate Claude AI integration with internal MCP tooling — a separate area of investigation.

## Recommended Fix

1. **Remove internal infrastructure scopes from the discovery endpoint** — Keycloak supports scope filtering; customer-facing applications should not see internal DevOps scopes
2. **Separate realms** — Employee/DevOps realm should be on a non-public-facing subdomain (e.g., `sso-internal.corporatetools.com`) rather than exposed at the main `id.corporatetools.com` endpoint
3. **Review `scopes_supported` exposure** — This field is populated from all defined scopes in the realm; scope definitions should only include what public clients need

## CVSS Score

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **5.3 (Medium)**

- Attack Vector: Network
- Attack Complexity: Low
- Privileges Required: None
- User Interaction: None
- Scope: Unchanged
- Confidentiality: Low (metadata/naming disclosure, not data)
- Integrity: None
- Availability: None
