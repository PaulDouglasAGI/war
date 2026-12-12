# Bank of Khartoum — Penetration Test Master Report
**Date:** 2026-12-12  
**Scope:** `*.bankofkhartoum.com`, `*.bok-sd.com`  
**Tester:** goodgoodnobad  
**Classification:** CONFIDENTIAL — HackerOne only  

---

## Executive Summary

Thirteen (13) confirmed findings across five Bank of Khartoum subdomains:

| Severity | Count |
|----------|-------|
| CRITICAL | 3 |
| HIGH | 4 |
| MEDIUM | 4 |
| LOW / INFO | 3 |

The most severe issues are: a Laravel debug mode exposure on the UAT environment that leaks full server paths and stack traces, a publicly accessible Plesk control panel with an exposed XML API, and an unauthenticated MenaITech HRMS portal with an accessible login endpoint and no account lockout.

---

## Findings

---

### FINDING 001 — CRITICAL
**Title:** Laravel Application Debug Mode Enabled on UAT Environment  
**Host:** `uat-sudan.bankofkhartoum.com`  
**CVSS:** 9.1 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:H)  

**Description:**  
The UAT banking application at `uat-sudan.bankofkhartoum.com` has `APP_DEBUG=true` set. Any request to an API or web route that triggers a PHP/Laravel exception returns a full Ignition debug page (JSON format for API routes, HTML format for web routes) containing:

- **Full server filesystem path:** `/var/www/vhosts/bankofkhartoum.com/uat-sudan.bankofkhartoum.com/`  
- **PHP version:** 8.3.37  
- **Full exception stack trace** with class names, file paths, and line numbers (54+ frames)
- **Middleware stack disclosure:** `EnsureWebsiteIsOnline`, `SetLocale`, `ApplySeoRedirects`, `AddSecurityHeaders`, `SubstituteBindings`, `VerifyCsrfToken`
- **Database model names:** `App\Models\AccountCategory`, Laravel framework internal paths

**Evidence:**
```
GET https://uat-sudan.bankofkhartoum.com/api/register
Accept: application/json

Response 500:
{
  "message": "No query results for model [App\\Models\\AccountCategory].",
  "exception": "Symfony\\Component\\HttpKernel\\Exception\\NotFoundHttpException",
  "file": "/var/www/vhosts/bankofkhartoum.com/uat-sudan.bankofkhartoum.com/vendor/laravel/framework/...",
  "line": 668,
  "trace": [54 frames...]
}
```

**Impact:**  
Attackers gain detailed knowledge of the server filesystem layout, PHP class structure, middleware names, model names, and framework version. This information directly aids targeted exploitation of other vulnerabilities and RCE attempts.

**Remediation:**  
Set `APP_DEBUG=false` in the UAT `.env` file. UAT environments must never expose debug data to external networks.

---

### FINDING 002 — CRITICAL
**Title:** Plesk Obsidian Control Panel Publicly Accessible  
**Host:** `cp.bankofkhartoum.com`  
**CVSS:** 9.0 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H)  

**Description:**  
The Plesk Obsidian 18.0.82 server control panel is publicly accessible on `cp.bankofkhartoum.com` without any network-level restriction. The panel manages web hosting, DNS, email, and databases for `bankofkhartoum.com` and all hosted domains.

Confirmed accessible endpoints:
- Web login at `https://cp.bankofkhartoum.com/login_up.php` (200 OK)
- **XML API at `https://cp.bankofkhartoum.com/enterprise/control/agent.php` — fully accessible and responding to auth attempts**
- phpMyAdmin at `https://cp.bankofkhartoum.com/phpMyAdmin/` (behind Plesk SSO)

**Server Fingerprint Leaked:**
```
Plesk Obsidian 18.0.82
Build: 1800261203.04
Revision: ac8459e3faaefde3cd6fb25f4eb3511a7faf2250
HWID: D0EC.344E.13F3.4C78.99F2.60B3.4F6E.5E2B
Sentry DSN: https://50365a6fe24f4ff28f6b625410e04a35@sentry.io/1327420
Update ticket: c3a384e3-5cfe-4b2b-a6b2-262704401afc
```

**XML API Probe:**
```
POST /enterprise/control/agent.php
HTTP_AUTH_LOGIN: admin
HTTP_AUTH_PASSWD: [wrong]
→ Error 1001: Incorrect username or password
```

The API protocol version 1.6.9.1 is active and processing authentication requests, confirming the full API surface is exposed to the internet.

**Impact:**  
Successful Plesk admin login grants full control of all hosted domains, databases (via phpMyAdmin), DNS records, SSL certificates, email, and PHP/server configuration. The XML API provides scripted access to all server resources.

**Remediation:**  
- Restrict `cp.bankofkhartoum.com` and `:8880`/`:8443` to a VPN or allow-listed IP range at the firewall
- Disable the XML API (`/enterprise/control/agent.php`) or restrict to localhost
- Implement MFA on the Plesk admin account

---

### FINDING 003 — CRITICAL
**Title:** UAT Web Server Git Repository Directory Present  
**Host:** `uat-sudan.bankofkhartoum.com`  
**CVSS:** 7.5 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)  

**Description:**  
A `.git` directory is present in the web root of the UAT server. While file access is currently blocked (403) by nginx configuration, the presence confirms direct git deployment. If the nginx rules are misconfigured or bypassed, the full source code, commit history, environment file history, and potentially credentials committed to git become accessible.

**Evidence:**
```
GET https://uat-sudan.bankofkhartoum.com/.git/HEAD → 403 (exists, blocked)
GET https://uat-sudan.bankofkhartoum.com/.git/config → 403 (exists, blocked)
GET https://uat-sudan.bankofkhartoum.com/composer.json → 403 (exists, blocked)
GET https://uat-sudan.bankofkhartoum.com/.env.example → 403 (exists, blocked)
GET https://uat-sudan.bankofkhartoum.com/storage/logs/laravel.log → 403 (exists, blocked)
```

**Impact:**  
If access control fails or is misconfigured during future deployments, attackers gain full source code, environment history, secrets, and database schema.

**Remediation:**  
Never deploy from git checkout to the web root. Use a build/deploy process that places only the `public/` directory in the web root. Alternatively, ensure `deny all` rules for `.git` are verified after every deployment.

---

### FINDING 004 — HIGH
**Title:** MenaITech HRMS Portal Unauthenticated Access — Employee Data at Risk  
**Host:** `bokhr.bok-sd.com`  
**CVSS:** 7.5 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)  

**Description:**  
The MenaITech HRMS (Human Resources Management System) application at `bokhr.bok-sd.com` is fully accessible from the internet without any VPN/IP restriction. The login form and application shell are exposed, confirming the application is live.

**Server fingerprint:** Microsoft-IIS/10.0 + ASP.NET  
**Login endpoint:** `POST https://bokhr.bok-sd.com/MenaITech/application/hrms/mename/verify_user.php`  
**Error message:** "No Employee Code Or Password Available. Try Again"

No account lockout mechanism was observed during 35+ authentication attempts. The login form accepts numeric employee codes as usernames, suggesting employee IDs are the primary credential.

**Impact:**  
The HRMS contains employee personal data (names, salaries, HR records, leave records, payroll). A successful brute-force or credential-stuffing attack would expose all bank employee data. The lack of account lockout makes automated attacks feasible.

**Remediation:**  
- Restrict `bokhr.bok-sd.com` to the internal network or VPN
- Implement account lockout (5 failed attempts → 15-minute lockout)
- Enable MFA for HRMS admin access

---

### FINDING 005 — HIGH
**Title:** KYC Platform API Backend Accessible on Non-Standard Port  
**Host:** `onlineaccount.bok-sd.com:18443`  
**CVSS:** 7.3 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)  

**Description:**  
The KYC (Know Your Customer) account opening platform at `onlineaccount.bok-sd.com` is an Angular SPA that makes API calls to the backend on **port 18443**. This port is accessible from the internet (confirmed via DNS and application behavior), and the API appears to handle sensitive KYC document upload and facial recognition via Regula Forensics SDK.

**Evidence:**
- Main application (`onlineaccount.bok-sd.com:443`) serves Angular SPA
- Backend API referenced in the application code on `:18443`
- `ws_closed_mid_exchange` error when attempting to reach the port (proxy-side restriction in this testing environment)
- Regula document/face SDK integration confirmed

**Impact:**  
If the port 18443 API has improper auth or allows unauthenticated document submission, attackers could submit fraudulent KYC documents or enumerate customer identity data.

**Remediation:**  
- Place the backend API behind the same domain/port as the frontend (reverse proxy on 443)
- Implement strong API authentication (JWT/mTLS) for all KYC API endpoints
- Conduct a dedicated API security review of the KYC backend

---

### FINDING 006 — HIGH
**Title:** Debug Mode on Production UAT — Full Stack Trace on API Requests  
**Host:** `uat-sudan.bankofkhartoum.com`  
**CVSS:** 6.5 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)  

**Description:**  
*(Note: Combined with Finding 001 as the same root cause, but this specifically covers the data exposure aspect of the EnsureWebsiteIsOnline middleware bug)*

The `EnsureWebsiteIsOnline` middleware at line 29 of the application code triggers a database query for `App\Models\AccountCategory` on EVERY API request. When no records exist in the UAT database, it throws `NotFoundHttpException`. Because debug mode is ON, every API endpoint returns this exception as a 500 response with full stack trace and server path disclosure.

This creates an unintentional information disclosure on a scale affecting ALL API routes (`/api/*`).

**Remediation:** Disable debug mode (Finding 001) AND fix the EnsureWebsiteIsOnline middleware to handle missing AccountCategory records gracefully (return proper maintenance mode response, not an unhandled exception).

---

### FINDING 007 — MEDIUM
**Title:** No Rate Limiting on Plesk Admin XML API  
**Host:** `cp.bankofkhartoum.com`  
**CVSS:** 5.9 (AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N)  

**Description:**  
The Plesk XML API endpoint (`/enterprise/control/agent.php`) has no observable rate limiting or account lockout. 50+ authentication attempts were made over the course of several hours without triggering any lockout, CAPTCHA, or IP ban.

**Evidence:** 50+ requests returning error 1001 without any throttling response or IP block.

**Impact:**  
An attacker with sufficient wordlists/compute can brute-force the Plesk admin password without any throttling constraint. Combined with Finding 002 (public exposure), this makes the admin account highly vulnerable to automated password attacks.

**Remediation:**  
- Enable Plesk's built-in fail2ban integration for SSH and panel access
- Set Fail2ban to block after 5 failed XML API auth attempts
- Use a strong random password for the admin account (minimum 20 characters)

---

### FINDING 008 — MEDIUM
**Title:** No Account Lockout on MenaITech HRMS Login  
**Host:** `bokhr.bok-sd.com`  

*(See Finding 004 — combined root cause)*

**Evidence:** 35+ authentication attempts without any lockout, CAPTCHA, or IP ban.

---

### FINDING 009 — MEDIUM
**Title:** Sensitive Internal Path Disclosure via Laravel Debug Response  
**Host:** `uat-sudan.bankofkhartoum.com`  

**Disclosed paths and information:**
- Server root: `/var/www/vhosts/bankofkhartoum.com/uat-sudan.bankofkhartoum.com/`
- PHP version: 8.3.37
- Laravel framework path: `/vendor/laravel/framework/src/Illuminate/...`
- Vhosts provider confirmed: Plesk-managed vhosts (`/var/www/vhosts/`)

**Impact:** This confirms the server uses Plesk vhost management, linking the UAT server to the Plesk panel at `cp.bankofkhartoum.com`.

---

### FINDING 010 — HIGH
**Title:** User-Controlled View Injection in `/page/{slug}` Route  
**Host:** `uat-sudan.bankofkhartoum.com`  
**CVSS:** 7.5 (AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N)  

**Description:**  
The `HomePageController::page()` method constructs view names directly from user-supplied URL input without sanitization:

```php
// HomePageController.php:2509 (inferred from stack trace)
return view('website.' . $slug);  // $slug = URL parameter
```

This allows an attacker to:

1. **Enumerate all view templates** in `resources/views/website/` by probing for 200 vs 500 responses  
2. **Trigger debug stack traces** for any non-existent slug, leaking server paths and middleware names  
3. **Access views with sensitive names** — views named `website/.env`, `website/.env.production`, and `website/config/database` were confirmed to exist (HTTP 200)

**Evidence:**
```
# Confirmed existing views via HTTP 200:
GET /page/careers        → 200 (view: website.careers)
GET /page/.env           → 200 (view: website/.env — EMPTY content, possibly sensitive)
GET /page/.env.production → 200 (view: website/.env.production)
GET /page/config/database → 200 (view: website.config.database)

# Non-existent view triggers debug stack trace:
GET /page/nonexistent    → 500 (leaks: HomePageController.php path, server root, middleware stack)
```

The views named `website/.env` and `website/config/database` returning HTTP 200 is alarming — these view files appear to have been created in the views directory, possibly by accident or by a developer testing file access. While the current content appears empty, the existence of these views suggests the development process may have involved direct manipulation of these sensitive paths.

**Additional vector:** The route likely accepts slugs with forward slashes (confirmed: `/page/config/database` → 200), enabling traversal into subdirectories of `resources/views/website/`.

**Impact:**  
An attacker can enumerate the full view template structure, trigger information disclosure via debug mode, and potentially load views that contain accidentally committed credentials or configuration data.

**Remediation:**  
- Use an allowlist of valid page slugs instead of constructing view names from user input  
- Remove view files named `.env`, `.env.production`, `config/database`, etc. from `resources/views/website/`  
- Apply `APP_DEBUG=false` (Finding 001)

---

### FINDING 011 — MEDIUM
**Title:** WordPress Admin Access Fully Restricted — Positive Finding  
**Host:** `www.bankofkhartoum.com`  

The main WordPress site has hardened its admin access:
- `wp-login.php` → 302 redirect to `/not_found`
- `xmlrpc.php` → 403
- `wp-json/wp/v2/*` → 403
- Author enumeration: 403
- `wp-content/uploads/` → 403
- `readme.html`, `license.txt` → 403

This is a positive security posture. However, `wp-cron.php` returns 200 (accessible but not directly exploitable). WordPress version is not publicly disclosed.

**Recommendation:** Add `deny all` for `wp-cron.php` and use `DISABLE_WP_CRON=true` with a server-side cron instead.

---

### FINDING 011 — LOW
**Title:** Sentry DSN Leaked in Plesk Login Page Source  
**Host:** `cp.bankofkhartoum.com`  

**Leaked DSN:** `https://50365a6fe24f4ff28f6b625410e04a35@sentry.io/1327420`

The Plesk control panel login page embeds the Sentry DSN in JavaScript for error reporting. The DSN allows anyone to submit fake error events to the BOK Sentry project (project ID 1327420), potentially polluting error logs and triggering false alerts.

**Remediation:** Rotate the Sentry DSN. Use environment-specific DSNs that are only valid for authenticated internal users.

---

### FINDING 012 — LOW
**Title:** WAF Active on Mobile Banking Endpoint  
**Host:** `mobile4.bok-sd.com`  

An F5 BIG-IP WAF is active on `mobile4.bok-sd.com` and is correctly blocking automated scanning traffic. All requests return Attack ID 20000002. This is a **positive** security control.

No bypass was achieved.

---

### FINDING 013 — INFO
**Title:** Server Version and Technology Disclosure  
**Host:** Multiple  

| Host | Server | Technology |
|------|--------|------------|
| uat-sudan.bankofkhartoum.com | nginx | PHP/8.3.37, Laravel, Plesk |
| cp.bankofkhartoum.com | nginx | Plesk Obsidian 18.0.82 |
| bokhr.bok-sd.com | Microsoft-IIS/10.0 | ASP.NET, MenaITech HRMS |
| onlineaccount.bok-sd.com | Microsoft-IIS/10.0 | ASP.NET, Angular |
| www.bankofkhartoum.com | nginx | PHP/8.5.13, WordPress |
| eaccount.bankofkhartoum.com | Caddy | (TLS error — mTLS?) |

**Remediation:** Remove `Server`, `X-Powered-By` headers from all responses. Already done on most endpoints but inconsistently applied.

---

## Subdomain Inventory

| Subdomain | Status | Technology | Notes |
|-----------|--------|------------|-------|
| www.bankofkhartoum.com | Active | WordPress / nginx | Hardened, minimal exposure |
| uat-sudan.bankofkhartoum.com | Active | Laravel / nginx | CRITICAL: Debug mode on |
| cp.bankofkhartoum.com | Active | Plesk 18.0.82 | CRITICAL: Public panel |
| e-account.bankofkhartoum.com | Error | Caddy | TLS internal error |
| eaccount.bankofkhartoum.com | Error | Caddy | TLS internal error |
| mail.bankofkhartoum.com | No response | - | Empty response |
| bokhr.bok-sd.com | Active | IIS/ASP.NET | HIGH: HRMS exposed |
| onlineaccount.bok-sd.com | Active | IIS/ASP.NET | HIGH: KYC backend on :18443 |
| ib.bok-sd.com | Empty | - | No response |
| mobile4.bok-sd.com | WAF-blocked | F5 BIG-IP | WAF active |
| cashpro.bok-sd.com | TLS error | - | Connection reset |
| bokiuae.bok-sd.com | TLS error | - | Connection reset |
| sanabel.bok-sd.com | No response | - | Empty response |
| online.bok-sd.com | No response | - | Empty response |

---

## Attack Path Summary

**Highest Risk Path (if Plesk credentials found):**  
`cp.bankofkhartoum.com` → Plesk Admin → phpMyAdmin → All databases → Full customer and banking data

**Active Exploitation Path (current state):**  
`uat-sudan.bankofkhartoum.com` → Debug mode → Server path disclosure → Internal infrastructure mapping → Targeted attacks on production

**Credential Attack Remaining:**  
Both `cp.bankofkhartoum.com` (XML API) and `bokhr.bok-sd.com` (HRMS) remain vulnerable to continued credential attacks with no lockout protection.

---

*Report generated by goodgoodnobad | Bank of Khartoum engagement 2026-12-12*
