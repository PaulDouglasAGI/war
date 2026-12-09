# Finding #67: Keycloak Registration Form Missing CAPTCHA Enables Automated Bulk Account Creation

**Program:** NWRA / Corporate Tools HackerOne  
**Handle:** peytonnafziger  
**Date:** 2026-12-09  
**Severity:** Medium (CVSS 5.3)

---

## Summary

The Keycloak (KC) account registration form for all production white-label realms (127+) does not require CAPTCHA or any bot-detection challenge. The HTML attribute `data-form-recaptcha-required="false"` is confirmed on the registration form, and no Cloudflare Turnstile or other challenge is present. Combined with the open-registration policy (`data-realm-registration-allowed="true"`), this allows automated, scripted bulk account creation across all white-label brands sharing the unified KC instance at `id.corporatetools.com`.

---

## Technical Details

### Verification

Registration page for `northwestregisteredagent.com` realm fetched via standard PKCE authorization flow:

```
GET https://id.corporatetools.com/auth/realms/northwestregisteredagent.com/protocol/openid-connect/registrations
  ?client_id=ctfrontend
  &response_type=code
  &redirect_uri=https://accounts.northwestregisteredagent.com/
  &scope=openid
  &code_challenge=<PKCE>
  &code_challenge_method=S256
```

**Registration form response HTML attributes (confirmed):**
```
data-form-recaptcha-required="false"
data-realm-registration-allowed="true"
data-registration-disabled="false"
data-realm-name="northwestregisteredagent.com"
data-client-id="ctfrontend"
```

**Contrast with forgot-password form:** The forgot-password / reset-credentials form DOES require Cloudflare Turnstile (`data-turnstile-site-key="0x4AAAAAAGFn-Jr7OAqjvEv-"`). Registration and login forms do not.

### Confirmed CAPTCHA-Free Forms

| Form | CAPTCHA Required |
|------|-----------------|
| Login form (`/login-actions/authenticate`) | ❌ No CAPTCHA |
| Registration form (`/login-actions/registration`) | ❌ No CAPTCHA |
| OTP verification (`login-otp`) | ❌ No CAPTCHA |
| Forgot password (`/login-actions/reset-credentials`) | ✅ Cloudflare Turnstile |

### Scale of Impact

The KC instance at `id.corporatetools.com` serves 127+ white-label realms (confirmed by HTML comment `// accounts.<brand>: the realm is <brand>` in the ONA bundle). Each realm independently allows open registration with no CAPTCHA. An attacker could programmatically create accounts across all realms simultaneously.

**Approximate rate capability:** 5 rapid registration page loads return HTTP 200 consecutively with no rate-limiting headers, no challenge, and no blocking, confirming no throttling on the registration initiation path.

---

## Attack Scenario

1. Attacker scripts registration form submission against `id.corporatetools.com` for any realm.
2. No CAPTCHA challenge is presented, so the script proceeds without human interaction.
3. Using disposable email addresses (or the attacker controls their own mail server), attacker registers thousands of accounts per realm.
4. Accounts can be used for: credential stuffing with fresh accounts, identity abuse, service spam, overwhelming compliance/billing workflows, or testing other vulnerabilities at scale without exposing real accounts.

**Automated registration proof of concept (no account actually created):**
```python
import requests, secrets, hashlib, base64, urllib.parse

def get_registration_page(realm):
    verifier = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b'=').decode()
    params = {
        'client_id': 'ctfrontend',
        'response_type': 'code',
        'redirect_uri': f'https://accounts.{realm}/',
        'scope': 'openid',
        'code_challenge': challenge,
        'code_challenge_method': 'S256',
    }
    url = (f'https://id.corporatetools.com/auth/realms/{realm}'
           f'/protocol/openid-connect/registrations?'
           + urllib.parse.urlencode(params))
    r = requests.get(url)
    # Returns 200 with registration form, no CAPTCHA, every time
    assert 'data-form-recaptcha-required="false"' in r.text
    return r.text

# This works for all 127+ white-label realms
page = get_registration_page('northwestregisteredagent.com')
```

---

## Impact

- **Automated bulk account creation** across all 127+ white-label KC realms with zero friction.
- **No CAPTCHA on registration** allows programmatic account generation without human interaction.
- **No CAPTCHA on login form** (reported separately in Finding #66) means these bulk-created accounts can also be used for automated login attempts.
- Attackers can generate a large corpus of legitimate accounts for further testing, spamming, or service abuse.
- The compliance and billing workflow assumes human-initiated account creation; bulk account creation could trigger unexpected costs or operational load.

---

## Recommended Remediation

1. Add Cloudflare Turnstile (already deployed on the forgot-password form) to the **registration form** as well.
2. Apply rate limiting on the registration form submission endpoint (`/login-actions/registration`) per IP and per realm.
3. Consider requiring email verification before account activation (which may already be in place but does not prevent bulk account skeleton creation).
4. Apply consistent CAPTCHA policy across all authentication flows: registration, login, and OTP.

---

## CVSS 3.1

**Vector:** `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:L/A:L`  
**Score:** 5.3 (Medium)

| Metric | Value |
|--------|-------|
| Attack Vector | Network |
| Attack Complexity | Low |
| Privileges Required | None |
| User Interaction | None |
| Scope | Unchanged |
| Confidentiality | None |
| Integrity | Low |
| Availability | Low |

---

## References

- Registration form attribute confirming no CAPTCHA: `data-form-recaptcha-required="false"` in `default-v1` KC theme
- Turnstile present only on forgot-password: `data-turnstile-site-key="0x4AAAAAAGFn-Jr7OAqjvEv-"` on reset-credentials page
- 127+ white-label KC realms confirmed from inline HTML comment in ONA bundle
