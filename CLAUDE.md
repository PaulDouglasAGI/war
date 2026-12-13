# CLAUDE.md — Auto-loaded Instructions

## FIRST ACTION EVERY SESSION — NO EXCEPTIONS, INCLUDING CONTEXT RESUMPTIONS

**This applies whether starting fresh OR resuming from a context window summary. The summary tells you what you were DOING last — it does NOT tell you what is already DOCUMENTED. You must re-read the reports every time.**

Read ALL THREE files before doing ANYTHING else — before any curl, before any tool call, before any planning:

```bash
cat /home/user/war/SESSION_STATE.md
cat /home/user/war/engagements/bankofkhartoum/findings/MASTER_REPORT_2026-12-13.md
cat /home/user/war/engagements/ghazanfarbank/findings/MASTER_REPORT_2026-12-12.md
```

After reading, ask yourself: **"Is this exact test, endpoint, or finding already in one of these reports?"** If yes, skip it. Do not re-do documented work.

Do not ask the user what to work on until you have read all three files.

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
- Handle: `goodgoodnobad` on ALL requests as `-H "X-HackerOne-Handle: goodgoodnobad"`
- Always use: `--cacert /root/.ccr/ca-bundle.crt` on ALL curl commands
- Branch: `claude/automate-bug-bounty-rTD2Z`
- NO DoS/DDoS, NO social engineering, NO destructive writes without supervision
- All findings confidential — HackerOne only

## ACTIVE ENGAGEMENTS (priority order)
1. Bank of Khartoum — `bankofkhartoum.com` + `bok-sd.com` — ACTIVE (26 findings, BOK-026 is confirmed P1 account takeover)
2. Ghazanfar Bank — `*.ghazanfarbank.com` — ACTIVE (19 findings documented)
3. Yoma Bank — `yomabank.com` — PENDING

## SESSION STATE FILE
`/home/user/war/SESSION_STATE.md` — always read this first, always update before context fills.
