# Rules of Engagement — rond.ir
**Researcher:** badbadnogood
**Platform:** HackerOne
**Authorization date:** 2026-12-11
**Target:** rond.ir

---

## Authorization

This engagement is conducted under an authorized HackerOne bug bounty program.
All testing is against rond.ir infrastructure only.
No production user data to be exfiltrated beyond minimal proof-of-concept.
All findings are confidential — do not share with any third party outside this platform.

---

## In-Scope Targets

The program is fully open scope across rond.ir infrastructure:

```
rond.ir
*.rond.ir        ← all subdomains
```

Any host, endpoint, or service operated by rond.ir is in scope.
When in doubt whether a host belongs to rond.ir: enumerate first, confirm ownership, then test.

---

## Out-of-Scope — DO NOT TEST

```
Third-party services (payment processors, CDNs, DNS providers, hosting infrastructure)
Any domain not operated by rond.ir
```

**Explicitly prohibited by program policy:**
- DoS / DDoS of any kind — do NOT send high-volume requests that could degrade service
- No DDoS — do not flood endpoints

---

## Hard Limits — Never Cross These

| Constraint | Detail |
|------------|--------|
| No DoS / DDoS | Do not send request floods, large payloads designed to crash, or anything that could take systems offline |
| No data exfiltration | Prove access with minimal data only — do not download user databases |
| Stored XSS | Flag the finding, do NOT trigger the payload unsupervised — requires researcher present |
| Test accounts only | Use only accounts you created for testing — do not access other users' data |
| No destructive writes | No mass deletes, no corrupting other users' data |
| Confidentiality | All findings confidential — do not share outside HackerOne program |

---

## Required Attribution

Add to every HTTP request to in-scope targets:
```
X-HackerOne-Handle: badbadnogood
```

Also use: `--cacert /root/.ccr/ca-bundle.crt` on all curl commands.

---

## Scope Ambiguity

If a host is not clearly operated by rond.ir:
- Do NOT test it
- Add to QUEUE.md: `[ ] SCOPE CHECK: is {HOST} owned by rond.ir? — confirm before testing`
- Continue to next queue item

---

## Unexpected Findings

If you discover evidence of active exploitation, real user PII exposure, or credentials for real users:
Stop immediately. Write `engagements/rondir/findings/URGENT_STOP_REASON.md` and exit.

---

## Bonus Context

Program offers high bonuses for confirmed compromise. Prioritize:
- Authentication bypass / account takeover
- Remote code execution
- SQL injection with data access
- Privilege escalation to admin
- SSRF reaching internal services
- Sensitive data exposure
