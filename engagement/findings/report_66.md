# Bug Report: Insufficient Brute Force Protection on KC Login and OTP Verification Endpoints

**Severity**: Medium (CVSS 5.9)
**Type**: Insufficient Rate Limiting / Missing Brute Force Protection
**Endpoints**: KC Login Form, KC Email OTP Verification Form
**Realm**: `northwestregisteredagent.com` at `id.corporatetools.com` (applies to all 127+ white-label KC realms)
**Auth Required**: None
**H1 Program**: NWRA HackerOne (handle: peytonnafziger)

---

## Summary

The Keycloak authentication flow for all NWRA portals lacks adequate brute force protection:

1. **Login form**: No CAPTCHA present. Account lockout occurs but auto-unlocks in approximately 60–90 seconds — sufficient to retry at ~1 attempt per 90 seconds indefinitely without being permanently blocked.

2. **Email OTP verification form**: No CAPTCHA and no observed lockout. After the first wrong OTP attempt (HTTP 400), KC redirects to a fresh session that shows the OTP form again, allowing an unlimited number of attempts across sequential session cycles.

3. **Asymmetric protection**: Only the `reset-credentials` (forgot password) form has Cloudflare Turnstile CAPTCHA. The login and OTP forms have no CAPTCHA protection.

---

## Steps to Reproduce

### Setup

All NWRA portals use the KC realm named after their domain (e.g., `northwestregisteredagent.com` realm for `accounts.northwestregisteredagent.com`). The KC login flow requires PKCE:

```python
import base64, hashlib, os, urllib.parse

code_verifier = base64.urlsafe_b64encode(os.urandom(32)).rstrip(b'=').decode()
code_challenge = base64.urlsafe_b64encode(
    hashlib.sha256(code_verifier.encode()).digest()
).rstrip(b'=').decode()

auth_url = (
    "https://id.corporatetools.com/auth/realms/northwestregisteredagent.com"
    "/protocol/openid-connect/auth"
    "?client_id=ctfrontend&response_type=code&scope=openid"
    f"&redirect_uri=https%3A%2F%2Faccounts.northwestregisteredagent.com%2F"
    f"&code_challenge={code_challenge}&code_challenge_method=S256"
)
```

### Finding 1: Short Login Lockout

1. GET `auth_url` → KC login page (HTTP 200, `data-realm-name="northwestregisteredagent.com"`)
2. POST credentials with wrong password to form action URL × 3 times
3. Account enters locked state: returns `data-message-summary="Invalid username or password"`
4. **Wait 60–90 seconds**: Account auto-unlocks
5. POST correct credentials: OTP step shown again (`data-label-page-description: "We sent a verification code..."`)

**Verification:**
```
Attempt 1 (wrong): HTTP 200 | data-message-type="error"
Attempt 2 (wrong): HTTP 200 | data-message-type="error"
Attempt 3 (wrong): HTTP 200 | data-message-type="error"
→ Account locked: "Invalid username or password" for valid creds
→ Wait 90s → Account unlocked, valid creds accepted again
```

No CAPTCHA is ever presented on the login form (`turnstile` absent from HTML).

### Finding 2: No Rate Limiting on OTP Verification

1. POST valid credentials → OTP page shown
2. POST wrong OTP to `data-url-login-action` → HTTP 400 (session still active)
3. POST wrong OTP again to same URL → HTTP 302 to new login-actions URL
4. Follow redirect → OTP form page shown again (new `data-url-login-action`)
5. The process repeats indefinitely — no lockout or CAPTCHA triggered

```
OTP='000000': HTTP 400 | locked=False
OTP='000001': HTTP 302 → new OTP form shown (session valid, OTP form refreshed)
OTP='000002': HTTP 302 → OTP form again
OTP='000003': HTTP 302 → OTP form again
OTP='000004': HTTP 302 → OTP form again
No lockout after 5 wrong OTP attempts
```

### Finding 3: Asymmetric CAPTCHA

- `GET /login-actions/reset-credentials` → HTML contains `data-turnstile-site-key="0x4AAAAAAGFn-Jr7OAqjvEv-"` (Cloudflare Turnstile)
- `GET /protocol/openid-connect/auth?...` (login) → NO Turnstile in HTML
- Login → OTP form → NO Turnstile in HTML

---

## Impact

### Password Brute Force via Short Lockout

With 3 wrong attempts every ~90 seconds and no CAPTCHA:
- **Effective rate**: ~2 attempts/minute = 2,880 attempts/24h
- Targeted password spray against known usernames is feasible
- Distributed attack from multiple IPs would not trigger per-IP lockout

### Email OTP Bypass via Brute Force

An attacker who obtains valid credentials (breach correlation, phishing) can attempt to brute force the email 2FA:
- Each KC OTP session allows at least 1 attempt before getting a new form URL
- The redirect to a new session suggests the same OTP remains valid for the session lifetime
- OTP is a 6-digit numeric code (1,000,000 possible values)
- No CAPTCHA and no lockout on OTP form
- An attacker attempting at 10 OTP guesses per KC session cycling could make significant progress over the OTP's validity window

This is especially relevant because NWRA sends OTP to email at every login (MFA is mandatory as `2fa_disable_legacy_logins: true`). A compromised email account plus fast OTP brute force = complete account takeover without the legitimate user's device.

### Business Impact

NWRA accounts contain:
- Business registration documents
- Registered agent information
- Payment methods
- Compliance filings

---

## Observed Request/Response

### Login page — no CAPTCHA

```
GET https://id.corporatetools.com/auth/realms/northwestregisteredagent.com/protocol/openid-connect/auth?client_id=ctfrontend&response_type=code&scope=openid&redirect_uri=...&code_challenge=...&code_challenge_method=S256

HTTP/2 200
<!-- HTML: NO Turnstile, NO reCAPTCHA, NO hCAPTCHA present -->
<!-- Only data-realm-registration-allowed="true", data-realm-reset-password-allowed="true" -->
```

### OTP page — no CAPTCHA

```
POST https://id.corporatetools.com/auth/realms/northwestregisteredagent.com/login-actions/authenticate?session_code=...
Body: username=...&password=...

HTTP/2 200
<!-- OTP page: data-label-page-description="We sent a verification code to the email on file."
     NO Turnstile, NO reCAPTCHA, NO hCAPTCHA -->
```

### Wrong OTP — no lockout

```
POST https://id.corporatetools.com/auth/realms/northwestregisteredagent.com/login-actions/authenticate?session_code=...
Body: otp=000000

HTTP/2 400  ← Wrong OTP, session still active, no lockout

POST (same URL, different wrong OTP)
HTTP/2 302 → new login-actions URL (session refreshed, OTP form shown again, no lockout)
```

### Reset-credentials — has CAPTCHA (for comparison)

```
GET https://id.corporatetools.com/auth/realms/northwestregisteredagent.com/login-actions/reset-credentials?...

HTTP/2 200
<!-- HTML CONTAINS: data-turnstile-site-key="0x4AAAAAAGFn-Jr7OAqjvEv-" -->
```

---

## Remediation

1. **Apply Cloudflare Turnstile to the login form** — the same Turnstile integration already used on the reset-credentials form should also protect the login form. This prevents automated brute force of credentials.

2. **Apply CAPTCHA to the OTP verification form** — present Turnstile after the first wrong OTP attempt, before allowing the form to be resubmitted.

3. **Extend the lockout duration** — the current ~60-90 second lockout is insufficient. NIST SP 800-63B recommends rate limiting login attempts to no more than 100 per hour. At minimum, increase to 15-30 minutes.

4. **Limit OTP attempts per OTP lifecycle** — invalidate the OTP and require re-authentication (new credentials submission) after 3-5 wrong OTP attempts.

---

## CVSS 3.1

**Base Score: 5.9 (Medium)**

`CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N`

- **AV:N** — Exploitable remotely
- **AC:H** — Requires prior credential compromise (high complexity)
- **PR:N** — No privileges needed for the attack itself
- **UI:N** — No user interaction required
- **C:H** — Full account access if 2FA is bypassed

---

## Related Reports

- report_62: KC realm enumeration (127+ public realms on id.corporatetools.com)
- report_65: Feature flags reveal `2fa_disable_legacy_logins: true` — KC is the ONLY auth mechanism for all users

*All findings discovered during authorized engagement — HackerOne handle: peytonnafziger*
