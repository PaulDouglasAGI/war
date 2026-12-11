# rond.ir — Engagement Briefing
**Last updated:** 2026-12-11
**Branch:** `claude/rondir-engagement`

---

## CRITICAL CONSTRAINTS — READ FIRST

- Add `X-HackerOne-Handle: badbadnogood` header to **every** request to in-scope targets
- CACERT: `/root/.ccr/ca-bundle.crt` on all curl requests
- Must use `curl` subprocess for HTTP (urllib fails through proxy)
- All findings committed to `engagements/rondir/findings/` before each session ends
- **[ADD ANY PROGRAM-SPECIFIC CONSTRAINTS HERE]**

---

## Program Info

**Program:** rond.ir
**Handle:** badbadnogood
**Platform:** HackerOne
**In-scope:**
- TODO: list domains

**Out-of-scope:**
- TODO: list exclusions

---

## Test Accounts (DO NOT EXCEED PROGRAM LIMITS)

| Account | Email | Password | Account ID |
|---------|-------|----------|------------|
| ACCT1   |       |          |            |

---

## Token Setup

**[Describe how to authenticate — KC, session cookies, API keys, etc.]**

```bash
# Example token refresh:
# node engagements/rondir/scripts/refresh_token.js
# TOKEN=$(cat /tmp/rondir_engagement/token.txt)
```

---

## Architecture Map

| Service | URL | Auth | Notes |
|---------|-----|------|-------|
| TODO    |     |      |       |

---

## Known Findings (update as reports are written)

| # | Title | Severity | Report File |
|---|-------|----------|-------------|
|   |       |          |             |
