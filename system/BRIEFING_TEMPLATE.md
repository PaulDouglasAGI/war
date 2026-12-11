# {PROGRAM_NAME} — Engagement Briefing
**Last updated:** {DATE}
**Branch:** `{BRANCH}`
**Trigger ID:** `{TRIGGER_ID}`  ← needed for self-delete on queue exhaustion

---

## CRITICAL CONSTRAINTS — READ FIRST

- Add `X-HackerOne-Handle: {HANDLE}` to **every** request to in-scope targets
- CACERT: `/root/.ccr/ca-bundle.crt` on all curl requests
- Use `curl` subprocess only (urllib fails through proxy)
- **Maximum {N} test accounts** — DO NOT create more
- Test cards only — STOP before final submit/pay step on any checkout
- Never run stored XSS payloads unsupervised — flag and skip
- No destructive operations (no DELETE on other users' data, no mass writes)
- {PROGRAM-SPECIFIC CONSTRAINTS}

---

## Program Info

**Program:** {PROGRAM_NAME}
**Handle:** {HANDLE}
**Platform:** HackerOne / Bugcrowd / {PLATFORM}
**In-scope:**
- {DOMAIN_1}
- {DOMAIN_2}

**Out-of-scope:**
- {EXCLUDED_DOMAIN}
- Third-party services, payment processors

---

## Test Accounts

| Account | Email | Password | Account ID | Company ID |
|---------|-------|----------|------------|------------|
| ACCT1   |       |          |            |            |
| ACCT2   |       |          |            |            |

**Key IDs discovered during testing:**
- Filing ID: 
- Registration ID: 
- Compliance event ID: 

---

## Token Setup

KC tokens expire ~1 hour. Fresh-session fires start with no token — always refresh.

```bash
mkdir -p /tmp/{SLUG}_engagement
node /home/user/war/engagements/{SLUG}/scripts/refresh_token.js   # writes /tmp/{SLUG}_engagement/token.txt
node /home/user/war/engagements/{SLUG}/scripts/refresh_token2.js  # writes /tmp/{SLUG}_engagement/token2.txt

TOKEN=$(cat /tmp/{SLUG}_engagement/token.txt)
TOKEN2=$(cat /tmp/{SLUG}_engagement/token2.txt)
```

---

## Architecture Map

Update this as recon reveals new services.

| Service | URL | Auth Type | Notes |
|---------|-----|-----------|-------|
|         |     |           |       |

**Internal subdomains discovered:**
- 

**Key endpoints confirmed:**
- `GET {URL}` — unauthenticated, returns {WHAT}

---

## Known Findings Summary

| # | Title | Severity | CVSS | Status |
|---|-------|----------|------|--------|
|   |       |          |      | written / pending |

---

## Blockers

- {BLOCKER}: {REASON} — do not retry
- KC OTP: mailinator blocks delivery from {PROVIDER} — all KC-auth-required testing blocked
