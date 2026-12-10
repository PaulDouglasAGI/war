# Report 89: Session Cookie Missing `Secure` Flag on ONA Rails Backend

## Summary
The ONA (Online Account) Rails backend sets the primary session cookie `_interslice_session` without the `Secure` attribute. Although the server redirects HTTP to HTTPS, the missing flag means browsers will transmit the session cookie over unencrypted HTTP connections before the redirect occurs, exposing it to network interception.

## Severity
**Low** (CVSS 3.1: 3.7)

**CVSS Vector**: AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:N/A:N

## Affected Endpoints
- All `*.onlineaccount.net` ONA instances (e.g. `app.onlineaccount.net`, `ct-nw.onlineaccount.net`, `northwestregisteredagent.onlineaccount.net`)
- Applies to all ONA backend instances serving the `_interslice_session` cookie

## Technical Details

### Observed Cookie Header
```
Set-Cookie: _interslice_session=<value>; path=/; HttpOnly; SameSite=Lax
```

The cookie is missing the `Secure` attribute. The correct value should be:
```
Set-Cookie: _interslice_session=<value>; path=/; HttpOnly; Secure; SameSite=Lax
```

### Impact
1. **HTTP Redirect Window**: When a user first navigates to `http://app.onlineaccount.net/`, the server issues a 301 redirect to HTTPS. However, any cookie already set without `Secure` will be sent in the initial HTTP request if the user's browser has a cookie set from a prior HTTP interaction or if HSTS is not enforced (see note below).

2. **No HSTS**: The ONA backends do not set the `Strict-Transport-Security` header (see Report 90 / HTTP security headers). Without HSTS, browsers are not guaranteed to upgrade future connections to HTTPS, allowing the HTTP redirect window to persist on every fresh navigation.

3. **Network Position**: An attacker with network access (e.g., same Wi-Fi network) could intercept the cookie from HTTP traffic before the redirect completes, hijacking the authenticated session.

### Verification
```bash
curl -si https://app.onlineaccount.net/api/v3/client/feature_flags \
  -H "X-HackerOne-Handle: peytonnafziger" | grep -i set-cookie
```

**Response excerpt**:
```
set-cookie: _interslice_session=...; path=/; HttpOnly; SameSite=Lax
```

Note: The `Secure` flag is absent.

## Steps to Reproduce
1. Clear cookies and navigate to `http://app.onlineaccount.net` over HTTP
2. Observe the 301 redirect — browser sends session cookie over HTTP before redirect
3. Inspect network traffic to see the unencrypted cookie transmission

## Recommended Fix
Add the `Secure` flag to the Rails session cookie configuration:

```ruby
# config/initializers/session_store.rb
Rails.application.config.session_store :cookie_store,
  key: '_interslice_session',
  secure: Rails.env.production?,
  httponly: true,
  same_site: :lax
```

Additionally, enable HSTS to prevent future downgrade opportunities:
```ruby
config.force_ssl = true  # enables HSTS + HTTP→HTTPS redirect
```

## References
- [OWASP: Testing for Cookies Attributes](https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/06-Session_Management_Testing/02-Testing_for_Cookies_Attributes)
- [RFC 6265 Section 4.1.2.5 - Secure Attribute](https://tools.ietf.org/html/rfc6265#section-4.1.2.5)
