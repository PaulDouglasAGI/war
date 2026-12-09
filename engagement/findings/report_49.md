# Report 49: Development Configuration Leaked in Production Bundle — Localhost Tokenizer Port, Internal Service Names, and Test URLs

## Severity
**Medium** (CVSS ~5.3 — information disclosure of internal infrastructure; amplifies SSRF impact if any SSRF is found elsewhere)

## Target
- `accounts.northwestregisteredagent.com/assets/ct_main_app.js` (production frontend bundle)

## Summary
The production CT frontend bundle contains a hardcoded development configuration object with:
1. **Localhost tokenizer URL** revealing the PCI tokenizer's internal port and API path
2. **Internal `mediator` service URL** revealing an undocumented microservice name and API path
3. **JSONPlaceholder test URLs** (`jsonplaceholder.typicode.com`) indicating test/sample data left in production

## Steps to Reproduce

Download the main app bundle and extract the leaked config:
```bash
curl -s "https://accounts.northwestregisteredagent.com/assets/ct_main_app.js" | \
  grep -oP '.{0,500}tokenizerUrl.{0,500}'
```

## Evidence

Found in the production bundle at the IAM SDK configuration block (`zce` object):

```javascript
let zce = {
  authentication: {
    url: "https://iam.corporatetools.com/api/v1",
    tokenizerUrl: "http://localhost:3501/api/v1/payments/token",  // DEV URL
    portalId: "606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1",
    kcRoute: "https://id.corporatetools.com/auth"
  },
  collections: {
    todos:  { url: "https://jsonplaceholder.typicode.com/todos",  ... },  // TEST
    posts:  { url: "https://jsonplaceholder.typicode.com/posts",  ... },  // TEST
    users:  { url: "https://jsonplaceholder.typicode.com/users",  ... },  // TEST
    cart: {
      url: "http://mediator.localhost/api/v1/cart/shopping-cart-items",   // DEV URL
      ...
    }
  },
  models: {
    todos:  { url: "https://jsonplaceholder.typicode.com/todos/:id",  ... },
    posts:  { url: "https://jsonplaceholder.typicode.com/posts/:id",  ... },
    users:  { url: "https://jsonplaceholder.typicode.com/users/:id",  ... }
  }
}
```

## Sensitive Information Revealed

| Item | Value | Significance |
|------|-------|--------------|
| Tokenizer port | `localhost:3501` | PCI-critical service internal port |
| Tokenizer API path | `/api/v1/payments/token` | Internal API path for payment tokenization |
| Internal service name | `mediator.localhost` | Undocumented microservice name ("mediator") |
| Mediator API path | `/api/v1/cart/shopping-cart-items` | Internal shopping cart API |
| Portal ID | `606ebdf1-1b9a-4e42-86f4-453ddf4c1aa1` | MCP portal/workspace identifier |
| Test data source | `jsonplaceholder.typicode.com` | External test API left in production config |

## Impact

1. **SSRF amplification**: If any SSRF vulnerability exists in the CT platform (e.g., via webhooks, redirects, or server-side API calls), the attacker now knows to target `localhost:3501` to reach the payment tokenizer, the most sensitive service in the PCI environment.

2. **Internal service enumeration**: The `mediator` service name and its API paths are exposed. Combined with the IAM service URLs from the VITE config (Report 48), this provides a detailed map of internal microservices.

3. **Cardholder Data Environment mapping**: `http://localhost:3501/api/v1/payments/token` reveals the tokenizer is exposed on port 3501 inside the application server network. This is actionable for internal attackers (compromised employee, server SSRF, container escape).

4. **Test/dev configurations in production**: Presence of JSONPlaceholder URLs and localhost references indicates the production build may not be isolated from development configurations, raising the risk of other development-only credentials or endpoints being present.

## Recommended Fix

1. Remove the `tokenizerUrl` from the client-side bundle entirely; the tokenizer URL should only be known to server-side components.
2. Replace test/placeholder URLs with production-ready values before bundling.
3. Use VITE's environment-specific build configuration to prevent dev values from reaching production builds.
4. The portal ID should be fetched from the IAM API at runtime, not embedded in the bundle.
