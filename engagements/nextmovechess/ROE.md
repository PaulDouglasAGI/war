# Rules of Engagement — Next Move Chess
**Researcher:** PaulPaul
**Platform:** HackerOne
**Authorization date:** 2026-12-11
**Target:** nextmovechesss.com

---

## Authorization

This engagement is conducted under an authorized HackerOne bug bounty program.
All testing is against nextmovechesss.com infrastructure only.
No production user data to be exfiltrated beyond minimal proof-of-concept.
All findings are confidential — do not share with any third party outside this platform.

---

## In-Scope Targets

The program is fully open scope across nextmovechesss.com infrastructure:

```
nextmovechesss.com
*.nextmovechesss.com        ← all subdomains
```

Any host, endpoint, or service operated by Next Move Chess is in scope.
When in doubt whether a host belongs to Next Move Chess: enumerate first, confirm ownership, then test.

---

## Out-of-Scope — DO NOT TEST

```
Third-party services (payment processors, CDNs, DNS providers, hosting infrastructure)
Any domain not operated by Next Move Chess
```

**Explicitly prohibited by program policy:**
- DoS / DDoS of any kind — do NOT send high-volume requests that could degrade service
- Social engineering of any kind
- Physical security

---

## Hard Limits — Never Cross These

| Constraint | Detail |
|------------|--------|
| No DoS / DDoS | Do not send request floods, large payloads designed to crash, or anything that could take systems offline |
| No social engineering | No phishing, pretexting, or contacting employees |
| No data exfiltration | Prove access with minimal data only — do not download user databases |
| Stored XSS | Flag the finding, do NOT trigger the payload unsupervised — requires researcher present |
| Test accounts only | Use only accounts you created for testing — do not access other users' data |
| No destructive writes | No mass deletes, no corrupting other users' data |
| Confidentiality | All findings confidential — do not share outside HackerOne program |

---

## Required Attribution

Add to every HTTP request to in-scope targets:
```
X-HackerOne-Handle: PaulPaul
```

Also use: `--cacert /root/.ccr/ca-bundle.crt` on all curl commands.

---

## Scope Ambiguity

If a host is not clearly operated by Next Move Chess:
- Do NOT test it
- Add to QUEUE.md: `[ ] SCOPE CHECK: is {HOST} owned by Next Move Chess? — confirm before testing`
- Continue to next queue item

---

## Unexpected Findings

If you discover evidence of active exploitation, real user PII exposure, or credentials for real users:
Stop immediately. Write `engagements/nextmovechess/findings/URGENT_STOP_REASON.md` and exit.
