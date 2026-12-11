# Next Move Chess — Engagement Briefing
**Last updated:** 2026-12-11
**Branch:** `claude/nextmovechess-engagement`
**Trigger ID:** `trig_011xxew9EQTSiXMvrwyoecLk`

---

## CRITICAL CONSTRAINTS — READ FIRST

- Add `X-HackerOne-Handle: PaulPaul` to **every** request to in-scope targets
- `--cacert /root/.ccr/ca-bundle.crt` on all curl commands
- Use `curl` subprocess only (urllib fails through proxy)
- **No DoS / DDoS** — do not flood endpoints, no large crash payloads
- **No social engineering** of any kind
- Stored XSS: **flag only, do NOT trigger unsupervised** — requires researcher present
- All findings confidential — HackerOne program only
- See ROE.md for full constraints

---

## Program Info

**Program:** Next Move Chess (HackerOne)
**Handle:** PaulPaul
**Scope:** Fully open — all of nextmovechesss.com and subdomains
**Out-of-scope:** Third-party services, DoS, social engineering

---

## Test Accounts

| Account | Email | Password | Account ID |
|---------|-------|----------|------------|
| ACCT1   | (create during recon) | | |

**Account limit:** Not specified — create as needed, use dedicated test accounts only.

---

## Token / Auth Setup

TBD — populate after initial recon reveals auth mechanism.

```bash
# Template — update once auth flow is known:
# TOKEN=$(cat /tmp/nextmovechess_engagement/token.txt)
```

---

## Architecture Map

| Service | URL | Auth | Notes |
|---------|-----|------|-------|
| Main site | nextmovechesss.com | None | Astro v7.3.5 SSG, Cloudflare CDN |
| Stockfish WASM | nextmovechesss.com/stockfish.wasm.js | None | Client-side chess engine |
| Stockfish ASM.js fallback | nextmovechesss.com/stockfish/stockfish-19-asm.js | None | Client-side fallback |
| Engine API (not deployed) | nextmovechesss.com/api/engine | None (expected) | POST {fen,depth,limit,includeWorst} — 404 |

**Subdomains discovered:** (run crt.sh enum — next queue item)

**Key endpoints confirmed:**
- `/` — home
- `/tool/` — chess engine (React island)
- `/chess-next-move/` — landing page
- `/contact/` — email only, no form
- 15 English pages × 8 locales

**Tech stack:**
- Framework: Astro v7.3.5
- UI: React (islands)
- Chess: chess.js + Stockfish WASM
- CDN: Cloudflare
- Analytics: GA4 G-SLL01KZXSM

---

## Known Findings Summary

| # | Title | Severity | CVSS | Report File |
|---|-------|----------|------|-------------|
| — | none yet | — | — | — |

---

## Blockers

(populate as discovered)
