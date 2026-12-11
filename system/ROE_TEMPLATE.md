# Rules of Engagement — {PROGRAM_NAME}
**Researcher:** {HANDLE}
**Platform:** {PLATFORM}
**Authorization date:** {DATE}
**Engagement window:** {START_DATE} → {END_DATE or "ongoing"}

---

## Authorization

This engagement is conducted under an authorized bug bounty program. All testing is
performed against designated test accounts and test infrastructure only. No production
user data is accessed beyond what is incidentally returned by the API under test.

**Program URL:** {HACKERONE_OR_BUGCROWD_URL}
**Program policy:** Follows responsible disclosure — findings reported to program before
any public disclosure. No disclosure until triaged and resolved or 90-day deadline passed.

---

## In-Scope Targets

Testing is authorized ONLY against the following:

```
{DOMAIN_1}          ← and all subdomains unless excluded below
{DOMAIN_2}
{DOMAIN_3}
```

When in doubt about whether a host is in scope: **stop and do not test it.**

---

## Out-of-Scope — DO NOT TEST

```
{EXCLUDED_DOMAIN_1}       ← explicitly excluded by program
{EXCLUDED_DOMAIN_2}       ← third-party service
*.{THIRD_PARTY_PROVIDER}  ← infrastructure provider
```

**Additional exclusions:**
- Third-party services and payment processors
- Infrastructure providers (CDN, DNS, hosting)
- Social engineering and phishing
- Physical security
- DoS / DDoS of any kind
- Automated scanning that generates excessive load

---

## Hard Limits — Never Cross These

| Constraint | Detail |
|------------|--------|
| Test accounts only | Max {N} accounts — DO NOT create more |
| Payment flows | Stop before final submit — test card numbers only, never complete a real charge |
| Stored XSS | Flag the finding, do NOT trigger the payload unsupervised — requires researcher present |
| Data exfiltration | Do NOT exfiltrate real user PII beyond proof-of-concept minimum |
| Destructive ops | No DELETE on other users' resources, no mass writes, no account takeovers on real accounts |
| Rate limits | Respect program rate limits — no brute force, no scanner floods |
| Lateral movement | Stay within the defined scope; do not pivot to internal infrastructure |

---

## Required Headers / Attribution

Add to **every** HTTP request to in-scope targets:
```
X-HackerOne-Handle: {HANDLE}
```

This identifies traffic as authorized security research in server logs.

---

## Reporting Standards

- One finding per report
- Severity: use CVSS 3.1 scoring
- Required: exact reproduction steps, curl commands, full HTTP responses
- Required: impact statement — what can an attacker actually do?
- Do NOT include real user PII in reports beyond minimal proof (use test account IDs)
- Submit within 24 hours of finding a Critical or High severity issue

---

## What To Do If You Find Something Unexpected

If you discover evidence of:
- Active exploitation by a third party
- Exposed credentials for real users
- PII of real users (SSNs, payment cards, etc.)

**Stop immediately.** Do not proceed. Flag for the researcher to review before continuing.
Write to the findings directory: `findings/URGENT_STOP_REASON.md` and exit.

---

## Scope Ambiguity

If a target is not listed above and you are not certain it is in scope:
- Do not test it
- Add it to QUEUE.md as: `[ ] SCOPE CHECK: is {HOST} in scope? — do not test until confirmed`
- Continue to the next queue item
