# Report 45: Employee KC Realm OIDC Endpoint Discloses Full Internal Infrastructure Stack (50+ Service Names)

**Target:** `id.corporatetools.com` — `corptools` realm  
**Program:** Northwest Registered Agent / Corporate Tools — HackerOne (handle: `peytonnafziger`)  
**Date:** 2026-12-09  
**CVSS:** 5.3 Medium (AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N)  
**CWE:** CWE-200 (Exposure of Sensitive Information), CWE-16 (Configuration)  

---

## Summary

The Keycloak `corptools` realm — the **employee/internal identity provider** on `id.corporatetools.com` — has its OIDC discovery endpoint (`/.well-known/openid-configuration`) publicly accessible without authentication. The `scopes_supported` array in the discovery document lists **50+ custom scope names** that expose the complete internal infrastructure stack of Corporate Tools/NWRA, including:

- Internal cluster codenames (**Cornfield**, **Hyrule**)
- **HashiCorp Vault** (secrets management)
- **Harbor** (container registry)
- **Apache Trino** (data warehouse)
- **JupyterHub** (data science notebooks)
- **Kafbat** (Apache Kafka management UI)
- **Apache Superset** (business analytics)
- Internal tooling systems (**Dagster**, **Temporal**, **OpenMetadata**, **Outline**, **DeployHub**, **TurboFlows**)
- IT service names (**Bronkra**, **Bronkhog**, **Cursor Gateway**)
- Production vs staging vs test environment existence

This is the employee SSO realm. Customer-facing services use separate realms (`northwestregisteredagent.com`, `nwra`, `formed.com`). The `corptools` realm's public OIDC discovery leaks the complete internal technology stack to any unauthenticated requester.

---

## Technical Details

### Endpoint

```
GET https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration
```

No authentication required. Returns HTTP 200.

### Sensitive Scopes Exposed (Extracted from `scopes_supported`)

**Production Infrastructure:**

| Scope | Revealed Service |
|-------|-----------------|
| `devops-production-kubernetes-mcp-cornfield-production-roles` | Production Kubernetes cluster named "Cornfield" |
| `devops-production-kubernetes-mcp-cornfield-staging-roles` | Staging variant of Cornfield cluster |
| `devops-production-kubernetes-mcp-cornfield-test-roles` | Test variant of Cornfield cluster |
| `devops-production-kubernetes-mcp-hyrule-production-roles` | Production Kubernetes cluster named "Hyrule" |
| `devops-production-kubernetes-mcp-hyrule-staging-roles` | Staging variant of Hyrule cluster |
| `devops-production-vault-roles` | **HashiCorp Vault** (secrets management) |
| `devops-production-harbor-roles` | **Harbor** container registry |
| `devops-production-apache-trino-roles` | **Apache Trino** (distributed SQL query engine) |
| `devops-production-jupyterhub-roles` | **JupyterHub** (data science notebooks) |
| `devops-production-open-webui-roles` | **Open WebUI** (AI LLM chat interface) |
| `devops-production-kafbat-roles` | **Kafbat** (Kafka management UI) |
| `devops-production-apache-superset-roles` | **Apache Superset** (analytics dashboard) |
| `devops-production-cornfield-production-roles` | Cornfield application (production) |
| `devops-production-cornfield-staging-roles` | Cornfield application (staging) |
| `devops-production-cornfield-test-roles` | Cornfield application (test) |
| `devops-production-spectra-roles` | Spectra application (see spectra.corporatetools.com) |
| `devops-production-comms-roles` | Internal communications service |
| `devops-production-outline-roles` | **Outline** (knowledge base / internal docs) |

**Internal Tools:**

| Scope | Revealed Service |
|-------|-----------------|
| `dagster-roles` | **Dagster** (data pipeline orchestration) |
| `openmetadata-roles` | **OpenMetadata** (data catalog) |
| `temporal-ui-roles` | **Temporal.io** UI (workflow orchestration) |
| `vibe-kanban-roles` | Vibe Kanban board |
| `vibe-apps-platform-roles` | Vibe apps platform |
| `deployhub-roles` | **DeployHub** (deployment automation) |
| `deployhub-agent-roles` | DeployHub agent |
| `turboflows-roles` | TurboFlows (workflow engine) |
| `ticket-tracer-roles` | Internal ticket tracking system |
| `domains-admin-frontend-roles` | Domain administration UI |
| `v1-admin-frontend-roles` | V1 API admin frontend |
| `it-bronkra-roles` | IT tool "Bronkra" |
| `it-bronkhog-roles` | IT tool "Bronkhog" |
| `it-cursor-gateway-roles` | Cursor AI coding tool gateway |
| `it-tickets-roles` | IT ticketing system |
| `ct-agent` | Corporate Tools internal agent scope |
| `ct-agent-keycloak-mcp-roles` | CT Agent + KC + MCP integration |

### Additional Realm Information Leaked

The `corptools` realm base endpoint (`/auth/realms/corptools`) also returns the **realm's RSA public key** without authentication:

```
GET https://id.corporatetools.com/auth/realms/corptools
→ {"realm":"corptools","public_key":"MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8...","token-service":"...","account-service":"..."}
```

---

## Security Impact

### Reconnaissance Value for Attackers

1. **Cluster Architecture**: Reveals two Kubernetes clusters ("Cornfield" and "Hyrule") with separate production/staging/test environments. An attacker knows exactly what to target for lateral movement.

2. **HashiCorp Vault**: Confirms the existence of a central secrets store. Any path traversal, SSRF, or misconfigured Vault policy attack would be specifically targeted here.

3. **Harbor Container Registry**: Reveals a private container registry. Attackers can target this for image poisoning or secrets extraction from container layers.

4. **Apache Trino**: Exposes the data warehouse query engine. This system likely has access to customer PII for analytics. Its existence enables targeted attacks on data infrastructure.

5. **JupyterHub**: Data science notebook server. These environments often store API keys, database credentials, and analysis code with sensitive business logic.

6. **Kafka (Kafbat)**: Reveals event streaming infrastructure. Access would provide real-time visibility into all business events.

7. **OpenMetadata + Superset**: Data catalog and analytics, revealing what data the company catalogs and analyzes.

8. **Spectra**: An application hosted at `spectra.corporatetools.com` (confirmed CloudFront 403 — meaning it's deployed but restricted). The scope name confirms this is a production internal application.

9. **Cursor Gateway**: Suggests employees use Cursor AI coding assistant with an internal gateway/proxy. This may have access to internal codebases.

10. **Environment Enumeration**: Three environments (production/staging/test) are confirmed for Cornfield cluster, two (production/staging) for Hyrule.

### OIDC Standards and KC Configuration

KC's OIDC discovery document is designed to be public per RFC 8414. However, that specification is intended for the **authorization server metadata** (issuer, endpoints, supported flows). Custom scope names in a production employee identity provider constitute internal infrastructure disclosure that goes beyond the intended purpose of this endpoint.

**Recommended Fix**: Remove internal service-specific scope names from the OIDC discovery response, or create an overlay configuration that returns only standard scopes (`openid`, `email`, `profile`, etc.) in the publicly accessible discovery document. Internal application scopes should be documented out-of-band, not broadcast in a public OIDC discovery endpoint.

---

## Reproduction

```bash
curl -s "https://id.corporatetools.com/auth/realms/corptools/.well-known/openid-configuration" | \
  python3 -c "import json,sys; d=json.load(sys.stdin); [print(s) for s in d['scopes_supported']]"
```

Output: 50+ scope names including all internal service names listed above.

---

## Related Reports

- Report 40: Feature flag disclosure — another pattern of internal configuration exposed without auth
- Report 41: Undisclosed CT frontend instances — `spectra.corporatetools.com` confirmed by this finding

---

## CVSS Vector

`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N` = **5.3 Medium**

Note: While scored as Medium, the reconnaissance value is disproportionately high. Knowing the exact names of Vault, Harbor, Trino, and Kubernetes clusters significantly reduces the effort required for targeted attacks on those systems if any other vulnerability provides access.
