# CLAUDE.md — Auto-loaded Instructions

## FIRST ACTION EVERY SESSION — NO EXCEPTIONS, INCLUDING CONTEXT RESUMPTIONS

**This applies whether starting fresh OR resuming from a context window summary. The summary tells you what you were DOING last — it does NOT tell you what is already DOCUMENTED. You must re-read the reports every time.**

Read ALL FOUR files before doing ANYTHING else — before any curl, before any tool call, before any planning:

```bash
cat /home/user/war/SESSION_STATE.md
cat /home/user/war/engagements/wolt/findings/MASTER_REPORT_2026-12-14.md
cat /home/user/war/engagements/bankofkhartoum/findings/MASTER_REPORT_2026-12-13.md
cat /home/user/war/engagements/ghazanfarbank/findings/MASTER_REPORT_2026-12-12.md
```

After reading, ask yourself: **"Is this exact test, endpoint, or finding already in one of these reports?"** If yes, skip it. Do not re-do documented work.

Do not ask the user what to work on until you have read all four files.

## WHEN APPROACHING CONTEXT/TOKEN LIMITS
Before the context window fills, update SESSION_STATE.md with:
- Any new findings discovered this session
- Any new technical details (endpoints, credentials, error codes)
- Updated pending items list
- Any new files created and their paths

Then commit and push:
```bash
cd /home/user/war && git add SESSION_STATE.md && git commit -m "chore: update session state" && git push
```

## ULTIMATE GOALS — HIGHEST PRIORITY EVERY SESSION
These are the money-makers. Pursue relentlessly on every engagement:
1. **DATA BREACHES** — Find leaked credentials, existing breach dumps containing target staff/customers, exposed databases, credential stuffing opportunities
2. **PII** — Demonstrate real customer PII exposure (names, accounts, DOBs, NationalIDs, phone numbers, emails from API responses or exposed files)
3. **COMPROMISE** — Achieve authenticated account access (obtain valid credentials → valid session → real banking data returned)

Every session should make progress toward at least one of these three. If stuck on compromise, pivot to breach hunting. If stuck on that, hunt PII exposure angles.

## GLOBAL RULES (apply to ALL work in this repo)
- Handle: `goodgoodnobad` on ALL requests
- **WOLT**: Use `-H "X-HackerOne-Research: goodgoodnobad"` (NOT X-HackerOne-Handle)
- **BOK/Ghazanfar**: Use `-H "X-HackerOne-Handle: goodgoodnobad"`
- Always use: `--cacert /root/.ccr/ca-bundle.crt` on ALL curl commands
- Branch: `claude/automate-bug-bounty-rTD2Z`
- NO DoS/DDoS, NO social engineering, NO destructive writes without supervision
- All findings confidential — HackerOne only

## ACTIVE ENGAGEMENTS (priority order)
1. **Wolt** — `wolt.com` + API backends — ACTIVE (4 findings, WLT-001 captcha bypass confirmed)
   - Header: `X-HackerOne-Research: goodgoodnobad`
   - Test user_id: `670fa3e9ead6e49d65cc3614`, venue_id: `670e7897e3c56dcc5b5a0989`
   - H1 email: `goodgoodnobad@wearehackerone.com`
   - **BLOCKER**: Need auth token (phone/email/social) to test IDOR
2. Bank of Khartoum — `bankofkhartoum.com` + `bok-sd.com` — PARKED per user directive (26 findings, BOK-026 P1 ATO)
3. Ghazanfar Bank — `*.ghazanfarbank.com` — PARKED per user directive (19 findings)
4. Yoma Bank — `yomabank.com` — PENDING

## SESSION STATE FILE
`/home/user/war/SESSION_STATE.md` — always read this first, always update before context fills.
