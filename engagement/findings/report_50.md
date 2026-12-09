# Report 50: Internal Infrastructure Enumeration via KC `corptools` Realm Scope Disclosure

**Program:** Northwest Registered Agent / Corporate Tools (HackerOne)
**Severity:** Medium
**CWE:** CWE-200 (Exposure of Sensitive Information to an Unauthorized Actor)
**Asset:** `id.corporatetools.com`

---

## Summary

The Keycloak `corptools` realm's OIDC discovery document is publicly accessible and its `scopes_supported` array enumerates the organization's entire internal tooling stack — including production Kubernetes cluster names, secrets management (HashiCorp Vault), AI tool gateways, MCP server infrastructure, container registries, and data platforms. No authentication is required to retrieve this information.

---

## Proof of Concept

```
GET https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration
```

HTTP 200, no authentication required.

The `scopes_supported` field in the response enumerates:

```json
"scopes_supported": [
  "devops-production-kubernetes-mcp-cornfield-production-roles",
  "devops-production-kubernetes-mcp-cornfield-staging-roles",
  "devops-production-kubernetes-mcp-hyrule-production-roles",
  "devops-production-kubernetes-mcp-hyrule-staging-roles",
  "devops-production-cornfield-production-roles",
  "devops-production-cornfield-staging-roles",
  "devops-production-cornfield-test-roles",
  "ct-agent-keycloak-mcp-roles",
  "devops-production-vault-roles",
  "devops-production-harbor-roles",
  "devops-production-jupyterhub-roles",
  "devops-production-dagster-roles",
  "devops-production-apache-trino-roles",
  "devops-production-apache-superset-roles",
  "devops-production-open-webui-roles",
  "devops-production-kafbat-roles",
  "devops-production-outline-roles",
  "devops-production-spectra-roles",
  "it-cursor-gateway-roles",
  "it-bronkra-roles",
  "it-bronkhog-roles",
  "it-tickets-roles",
  "temporal-ui-roles",
  "deployhub-roles",
  "deployhub-agent-roles",
  "turboflows-roles",
  "vibe-kanban-roles",
  "vibe-apps-platform-roles",
  "ticket-tracer-roles",
  "openmetadata-roles",
  "dagster-roles",
  "ct-agent",
  ...
]
```

**Full response excerpt (key fields):**

```
issuer: https://id.corporatetools.com/auth/realms/corptools
registration_endpoint: https://id.corporatetools.com/auth/realms/corptools/clients-registrations/openid-connect
```

This realm is used by the `chat-agent.corporatetools.com` service (Python/uvicorn), confirmed by its `/.well-known/oauth-protected-resource` endpoint:

```json
{
  "resource": "https://chat-agent.corporatetools.com/",
  "authorization_servers": ["https://id.corporatetools.com/auth/realms/corptools"],
  "bearer_methods_supported": ["header"],
  "scopes_supported": ["openid", "profile", "email"]
}
```

---

## Disclosed Infrastructure

| Scope Suffix | Technology | Significance |
|---|---|---|
| `kubernetes-mcp-cornfield-{production,staging}` | Kubernetes MCP server | Prod K8s cluster named "cornfield" with AI agent MCP interface |
| `kubernetes-mcp-hyrule-{production,staging}` | Kubernetes MCP server | Prod K8s cluster named "hyrule" with AI agent MCP interface |
| `ct-agent-keycloak-mcp-roles` | Keycloak MCP server | AI agent has MCP access to Keycloak admin APIs |
| `devops-production-vault-roles` | HashiCorp Vault | Secrets management system |
| `devops-production-harbor-roles` | Harbor | Container image registry |
| `devops-production-jupyterhub-roles` | JupyterHub | Data science notebook platform |
| `devops-production-apache-trino-roles` | Apache Trino | Distributed SQL query engine over data lakes |
| `devops-production-apache-superset-roles` | Apache Superset | Business intelligence / data visualization |
| `devops-production-kafbat-roles` | Kafbat | Apache Kafka management UI |
| `devops-production-open-webui-roles` | Open WebUI | Self-hosted LLM interface |
| `devops-production-outline-roles` | Outline | Internal team wiki / knowledge base |
| `it-cursor-gateway-roles` | Cursor AI gateway | Managed AI coding assistant for employees |
| `temporal-ui-roles` | Temporal UI | Workflow orchestration |
| `openmetadata-roles` | OpenMetadata | Data catalog and metadata management |
| `deployhub-roles` / `deployhub-agent-roles` | DeployHub | CD / release orchestration |

---

## Impact

1. **Infrastructure enumeration**: An attacker learns the complete internal tooling stack, Kubernetes cluster names, and environment topology (production/staging/test), enabling highly targeted attacks against supply chain components (Harbor registry, Vault, Trino).

2. **MCP server surface exposure**: `ct-agent-keycloak-mcp-roles` reveals that the CT Agent service has MCP tool connections to Keycloak admin APIs. If the AI agent (`chat-agent.corporatetools.com`) has prompt injection vulnerabilities, this could provide a path to Keycloak admin access.

3. **AI tooling disclosure**: `it-cursor-gateway-roles` and `devops-production-open-webui-roles` reveal that employees route AI code-generation tools through a managed Cursor gateway, which is sensitive from a security review standpoint (exfiltration risk, IP risk).

4. **Targeted phishing / social engineering**: Knowing the internal tooling stack (Outline wiki, Ticket Tracer, Temporal, DeployHub) enables highly credible spear-phishing against engineering staff.

---

## Remediation

1. **Remove scope names from public discovery**: KC `scopes_supported` in the public OIDC discovery document should use opaque identifiers or omit non-standard scopes. Infrastructure-revealing names should not appear in a public endpoint.
2. **Restrict `corptools` realm discovery**: If this realm is only used for internal tooling, restrict its `.well-known/openid-configuration` endpoint to internal network ranges.
3. **Audit AI agent MCP permissions**: Review what Keycloak admin operations the CT Agent can invoke via its `ct-agent-keycloak-mcp-roles` scope.

---

## CVSS

**Base Score: 5.3 (Medium)**
- AV:N / AC:L / PR:N / UI:N / S:U / C:L / I:N / A:N

Unauthenticated network access, low complexity, no privileges required, meaningful confidential data exposed.
