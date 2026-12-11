#!/usr/bin/env bash
# init_engagement.sh — scaffold a new autonomous bug bounty engagement
# Usage: ./system/init_engagement.sh <slug> "<Program Name>" <handle> <branch>
# Example: ./system/init_engagement.sh nwra-ct "Corporate Tools" peytonnafziger claude/ct-run-2

set -e

SLUG="$1"
PROGRAM="$2"
HANDLE="$3"
BRANCH="${4:-claude/engagement-$SLUG}"
DATE=$(date +%Y-%m-%d)

if [[ -z "$SLUG" || -z "$PROGRAM" || -z "$HANDLE" ]]; then
  echo "Usage: $0 <slug> \"<Program Name>\" <handle> [branch]"
  exit 1
fi

DIR="engagements/$SLUG"

if [[ -d "$DIR" ]]; then
  echo "ERROR: $DIR already exists"
  exit 1
fi

mkdir -p "$DIR/findings" "$DIR/scripts"

# STATUS file — empty = active
touch "$DIR/STATUS"

# ROE.md
cat > "$DIR/ROE.md" <<ROE
# Rules of Engagement — $PROGRAM
**Researcher:** $HANDLE
**Platform:** HackerOne
**Authorization date:** $DATE

---

## Authorization

This engagement is conducted under an authorized bug bounty program.
All testing is against designated test accounts and test infrastructure only.

**Program URL:** TODO — add HackerOne program URL

---

## In-Scope Targets

Testing is authorized ONLY against:
\`\`\`
TODO — list exact domains
\`\`\`

When in doubt about whether a host is in scope: stop and do not test it.

---

## Out-of-Scope — DO NOT TEST

\`\`\`
TODO — list excluded domains
\`\`\`

- Third-party services and payment processors
- DoS / DDoS of any kind
- Social engineering

---

## Hard Limits

| Constraint | Detail |
|------------|--------|
| Test accounts only | DO NOT create more than the program allows |
| Payment flows | Stop before final submit — test cards only |
| Stored XSS | Flag only — do NOT trigger payload unsupervised |
| Destructive ops | No DELETE on other users' data, no mass writes |
| Rate limits | No brute force, no scanner floods |

---

## Required Headers

Add to every request to in-scope targets:
\`\`\`
X-HackerOne-Handle: $HANDLE
\`\`\`

---

## Scope Ambiguity

If a target is not listed above and you are not certain it is in scope:
- Do NOT test it
- Add to QUEUE.md: \`[ ] SCOPE CHECK: is {HOST} in scope? — do not test until confirmed\`
- Continue to the next queue item

---

## Unexpected Findings

If you discover active exploitation, real user PII, or exposed credentials:
Stop immediately. Write findings/URGENT_STOP_REASON.md and exit.
ROE

# BRIEFING.md
cat > "$DIR/BRIEFING.md" <<BRIEFING
# $PROGRAM — Engagement Briefing
**Last updated:** $DATE
**Branch:** \`$BRANCH\`

---

## CRITICAL CONSTRAINTS — READ FIRST

- Add \`X-HackerOne-Handle: $HANDLE\` header to **every** request to in-scope targets
- CACERT: \`/root/.ccr/ca-bundle.crt\` on all curl requests
- Must use \`curl\` subprocess for HTTP (urllib fails through proxy)
- All findings committed to \`$DIR/findings/\` before each session ends
- **[ADD ANY PROGRAM-SPECIFIC CONSTRAINTS HERE]**

---

## Program Info

**Program:** $PROGRAM
**Handle:** $HANDLE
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

\`\`\`bash
# Example token refresh:
# node $DIR/scripts/refresh_token.js
# TOKEN=\$(cat /tmp/${SLUG}_engagement/token.txt)
\`\`\`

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
BRIEFING

# QUEUE.md
cat > "$DIR/QUEUE.md" <<QUEUE
# $PROGRAM — Work Queue
# Format: [ ] item → [x] item\n    Result: <what was found>
# Agent picks the FIRST unchecked item, works it, marks done, commits, exits.

## Recon

[ ] Enumerate subdomains via certificate transparency (crt.sh)
[ ] Check all discovered hosts for CORS misconfiguration (Origin reflection + ACAC)
[ ] Enumerate HTTP security headers on all main domains
[ ] Check robots.txt and sitemap.xml on all main domains
[ ] Enumerate WordPress REST API routes if WP detected (/wp-json/)
[ ] Check for exposed .env, .git, /debug, /metrics, /health endpoints

## Authentication & Authorization

[ ] Map all unauthenticated API endpoints
[ ] Test for horizontal privilege escalation between test accounts
[ ] Check for auth bypass on admin/internal routes

## Application Logic

[ ] [ADD PROGRAM-SPECIFIC ITEMS HERE]

## Completed
QUEUE

echo ""
echo "✓ Created $DIR/"
echo ""
echo "Next steps:"
echo "  1. Fill in $DIR/BRIEFING.md (targets, creds, constraints)"
echo "  2. Add program-specific items to $DIR/QUEUE.md"
echo "  3. Create git branch: git checkout -b $BRANCH"
echo "  4. Commit: git add $DIR/ && git commit -m 'engagement: init $SLUG' && git push -u origin $BRANCH"
echo ""
echo "Then create the trigger using Claude's create_trigger tool with:"
echo "  - name: \"$PROGRAM Autonomous Run\""
echo "  - cron_expression: \"0 */2 * * *\"  (every 2 hours)"
echo "  - create_new_session_on_fire: true"
echo "  - prompt: contents of system/trigger_prompt_template.txt"
echo "    (replace {PROGRAM_NAME}, {HANDLE}, {TRIGGER_ID}, {SLUG}, {BRANCH})"
echo ""
echo "After creating the trigger, write its ID into:"
echo "  $DIR/BRIEFING.md and the trigger prompt itself"
