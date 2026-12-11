# Autonomous Bug Bounty Run — System Guide

## Overview

Each engagement gets its own directory under `engagements/<slug>/`:

```
engagements/
└── nwra-ct-2026/           ← completed
    ├── ROE.md              ← rules of engagement: scope, hard limits, authorization — read every fire
    ├── BRIEFING.md         ← technical context: targets, creds, architecture, known findings
    ├── QUEUE.md            ← work items; agent picks top unchecked, marks done, commits, exits
    ├── STATUS              ← controls the trigger: empty=run, PAUSED=skip, DONE=self-delete
    ├── findings/           ← one .md per finding, named report_N_title.md
    └── scripts/            ← token refresh and any reusable test helpers
```

**ROE.md is the authorization anchor.** The agent reads it every fire before doing anything.
It answers: what am I allowed to test, what are the hard limits, what do I do if something unexpected happens.
Keep it concise and unambiguous — the agent will follow it literally.

The trigger fires every N hours into a **fresh session** (not persistent). Each fire:
1. Checks STATUS — stops if DONE/PAUSED
2. Reads BRIEFING.md
3. Picks the top unchecked QUEUE item
4. Does that one item
5. Marks it done and commits
6. Exits (next fire picks the next item)

When the queue empties, the agent writes DONE to STATUS and self-deletes the trigger.

---

## Starting a New Engagement

### 1. Initialize the directory

```bash
cd /home/user/war
./system/init_engagement.sh <slug> "<Program Name>" <handle>
# e.g.: ./system/init_engagement.sh nwra-ct "Corporate Tools" peytonnafziger
```

This creates `engagements/<slug>/` with blank BRIEFING.md, QUEUE.md, and STATUS.

### 2. Fill in ROE.md first

This is the most important file. Required:
- Exact in-scope domains (copy from program policy verbatim)
- Exact out-of-scope exclusions
- Hard limits (account cap, payment rules, XSS supervision requirement)
- Required headers (e.g. `X-HackerOne-Handle`)
- Scope ambiguity rule (the agent defaults to "skip if unsure")

The agent reads this every fire. Keep it unambiguous — it follows it literally.

### 3. Fill in BRIEFING.md

Required sections:
- Program info (name, handle, platform)
- Test accounts (email, password, IDs — add as you create them)
- Token setup (how to refresh, where files land)
- Architecture map (discovered services — update as recon progresses)
- Known findings summary (update as reports are written)

### 3. Populate QUEUE.md

Add initial recon items. Format:
```
[ ] Enumerate subdomains via cert transparency
[ ] Check all discovered hosts for CORS misconfiguration
[ ] Map WordPress REST API routes on main domain
```

Each item is ONE testable task, not a broad goal.

### 4. Create the trigger

```bash
# Get your session's environment ID first
# Then create via Claude Code's create_trigger tool:

create_trigger(
  name: "<Program> Autonomous Run",
  cron_expression: "0 */2 * * *",   # every 2 hours
  create_new_session_on_fire: true,  # fresh session each time — no context drift
  prompt: <contents of system/trigger_prompt_template.txt, with SLUG filled in>,
  notifications: { push: true }     # notify on completion
)
```

The trigger returns a `trig_XXXX` ID. Write it into the trigger prompt (the self-delete step needs it).

### 5. Pause / stop

```bash
# Pause (agent skips fire, trigger stays):
echo "PAUSED" > engagements/<slug>/STATUS && git add -A && git commit -m "engagement: pause" && git push

# Resume:
echo "" > engagements/<slug>/STATUS && git add -A && git commit -m "engagement: resume" && git push

# Stop (agent will self-delete on next fire):
echo "DONE" > engagements/<slug>/STATUS && git add -A && git commit -m "engagement: mark done" && git push

# Or delete immediately:
delete_trigger(trigger_id: "trig_XXXX")
```

---

## Trigger Cadence

| Interval | Use case |
|----------|----------|
| `0 */2 * * *` | Active engagement — fast iteration |
| `0 */4 * * *` | Slower engagement / preserve tokens |
| `0 9,21 * * *` | Twice daily — low-priority program |

Avoid firing between 06:00–09:00 UTC (high server load).

---

## Writing Good QUEUE Items

**Bad** (too broad — agent spins, re-covers ground):
```
[ ] Test all API endpoints for auth issues
```

**Good** (specific — one test, clear done condition):
```
[ ] Test /api/v3/admin/* endpoints for horizontal privilege escalation using ACCT2 token against ACCT1 resources
[ ] Check if /api/v3/client/feedback accepts stored XSS in `body` field (unauthenticated POST) — flag only, do not confirm without user present
[ ] Enumerate builder-api.corporatetools.com OpenAPI spec at /docs or /openapi.json
```

Each item should be completable in one session fire (under 20 tool calls ideally).

---

## Writing Good Findings

Each finding at `findings/report_N_title.md` must include:
- Title, Severity (CVSS score + rating), CWE
- Affected URL(s)
- Description
- Exact reproduction steps with verbatim curl commands
- Full HTTP response (headers + relevant body)
- Impact
- Remediation

The master report is generated from these individual files at engagement end.

---

## Token Efficiency Tips

- BRIEFING.md should be under 200 lines — the agent reads it every fire
- QUEUE.md should be under 100 lines — archive completed items to QUEUE_ARCHIVE.md monthly
- Keep findings/ files focused — no padding or speculation
- One finding per file, named `report_N_title.md` where N is sequential
