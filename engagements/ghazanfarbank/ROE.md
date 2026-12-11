# Rules of Engagement — Ghazanfar Bank

**Target:** https://www.ghazanfarbank.com/ and *.ghazanfarbank.com  
**Platform:** HackerOne  
**Handle:** `goodgoodnobad`  
**Date:** 2026-12-11  
**Scope:** OPEN  

## Required Headers
All requests must include:
```
X-HackerOne-Handle: goodgoodnobad
```
All curl commands must include:
```
--cacert /root/.ccr/ca-bundle.crt
```

## Prohibitions
- NO DoS / DDoS of any kind
- NO social engineering
- NO physical / in-person attacks
- NO destructive writes to production data
- NO triggering stored XSS unsupervised — flag only, report via HackerOne

## Priorities (high bonus)
- Authentication bypass / Account Takeover (ATO)
- Remote Code Execution (RCE)
- SQL Injection
- Privilege escalation
- SSRF
- Sensitive data exposure (PII, financial data, credentials)
- Business logic flaws (financial transactions)

## Confidentiality
All findings are confidential. Report via HackerOne only. Do not share externally.

## Notes
- Financial institution — treat customer data with extreme care
- Use only test accounts created for testing
- Do not access, copy, or exfiltrate real customer financial data
