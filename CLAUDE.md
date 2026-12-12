# CLAUDE.md — Auto-loaded Instructions

## FIRST ACTION EVERY SESSION
Read the session state file before doing ANYTHING else:
```bash
cat /home/user/war/SESSION_STATE.md
```
Then read the active engagement report:
```bash
cat /home/user/war/engagements/ghazanfarbank/findings/MASTER_REPORT_2026-12-12.md
```
Do not ask the user what to work on until you have read both files.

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

## GLOBAL RULES (apply to ALL work in this repo)
- Handle: `goodgoodnobad` on ALL requests as `-H "X-HackerOne-Handle: goodgoodnobad"`
- Always use: `--cacert /root/.ccr/ca-bundle.crt` on ALL curl commands
- Branch: `claude/automate-bug-bounty-rTD2Z`
- NO DoS/DDoS, NO social engineering, NO destructive writes without supervision
- All findings confidential — HackerOne only

## ACTIVE ENGAGEMENTS (priority order)
1. Ghazanfar Bank — `*.ghazanfarbank.com` — ACTIVE (18 findings documented)
2. Bank of Khartoum — `bankofkhartoum.com` + `bok-sd.com` — ACTIVE (not started)
3. Yoma Bank — `yomabank.com` — PENDING

## SESSION STATE FILE
`/home/user/war/SESSION_STATE.md` — always read this first, always update before context fills.
