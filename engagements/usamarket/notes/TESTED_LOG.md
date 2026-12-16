# USAMarket.fo — Tested Items Log
*Everything attempted — avoids repeating work*

## Auth & Registration
- [x] GET /api/public/users/v1/text-captcha → 200, returns token+base64 image
- [x] POST /api/public/users/v1/generate-anonymous-account → 201 (after solving signing+captcha)
- [x] POST /api/public/users/v1/generate-anonymous-account with captchaSolution field → 500 (wrong field, correct is captchaAnswer)
- [x] Sign with actual body → "Invalid signature" (must sign with "{}")
- [x] Sign with "{}" → 201 success (server bug: always hashes "{}")
- [x] Decoded captcha token → plaintext solution in field 2 of base64-decoded token

## Profile / Account
- [x] GET /api/public/users/v1/get-info → 200, full profile
- [x] GET /api/public/users/v1/get-info?accountNumber=X → ignores param, returns own account
- [x] GET /api/public/users/v1/get-admin → 200, roles object
- [x] POST /api/public/users/v1/refresh-token → works
- [x] POST /api/public/users/v1/logout-from-the-app → works
- [x] POST /api/public/users/v1/acknowledge-balance-restore → 200 no-op
- [x] POST /api/public/users/v1/vip-access → 410 disabled
- [x] GET /api/public/users/v1/credit-line → 410 disabled
- [x] GET /api/public/users/v1/list → 410 disabled (was user enumeration)
- [x] GET /api/public/users/v1/orders → 410 disabled
- [x] GET /api/public/users/v1/transaction-history → 410 disabled
- [x] GET /api/public/users/v1/transactions → 410 disabled
- [x] GET /api/public/users/v1/deposits → 410 disabled
- [x] GET /api/public/users/v1/deposit-history → 410 disabled
- [x] GET /api/public/users/v1/wallet → 410 disabled
- [x] GET /api/public/users/v1/wallet-address → 410 disabled
- [x] GET /api/public/users/v1/crypto-address → 410 disabled
- [x] GET /api/public/users/v1/sellers → 410 disabled

## Card Shop
- [x] GET /api/public/purchase/v1/cards?page=1&limit=5 → 200, confirmed 50,648 total
- [x] GET /api/public/purchase/v1/cards?hasSsn=true → 0 results (flag exists but no cards with SSN)
- [x] GET /api/public/purchase/v1/cards?hasDob=true → 0 results
- [x] GET /api/public/purchase/v1/bases → 200, 3 bases (CLOVER BREACH 47080, FOOD/SHOPPING 548, USA TOP SELLER 3021)
- [x] GET /api/public/purchase/v1/cards/filter-options → 200, US states + banks
- [x] GET /api/public/purchase/v1/orders → 200, empty for new account
- [x] POST /api/public/purchase/v1/buy {"baseId":X,"quantity":0} → 400 "Either provide..."
- [x] POST /api/public/purchase/v1/buy {"baseId":X,"quantity":-1} → 400 "Either provide quantity or cardIndices..."
- [x] POST /api/public/purchase/v1/buy {"baseId":X,"quantity":1} → 400 "Insufficient balance. currentBalance:0, requiredAmount:1"
- [x] POST /api/public/purchase/v1/buy {"baseId":X,"cardIndices":[423]} → 400 "Insufficient balance"
- [x] POST /api/public/purchase/v1/verify-coupon → 410 disabled
- [x] Card ID IDOR (GET /purchase/v1/cards/{id}) → 404 no route
- [x] Card detail endpoints (detail/full/preview) → 404 no routes

## Payments
- [x] POST /api/public/users/v1/create-invoice {"pay_currency":"ETH","network":"ETH","amount":10} → 201 address: 0x3fb0A1864569d0dA8e326C167b0Bf48cD4d1E6b9
- [x] POST /api/public/users/v1/create-invoice {"pay_currency":"BTC","network":"BTC","amount":10} → 201 address: bc1qnmjnncvldgf3lfypt6w54amwzss80yhfshamhp
- [x] POST /api/public/users/v1/create-invoice BTC again → different address (HD wallet)
- [x] POST /api/public/users/v1/create-invoice XMR → 201 address: 83s8cT6ox...
- [x] POST /api/public/users/v1/create-invoice SOL → 201 address: bzoD9o6g...
- [x] POST /api/public/users/v1/create-invoice LTC → 201 address: ltc1qt947y...
- [x] POST /api/public/users/v1/manual-deposit-request {} → 400 "Amount must be between $5 and $10000"
- [x] POST /api/public/users/v1/create-invoice BTC network="mainnet" → 400 "Unsupported network"
- [x] GET /api/public/users/v1/wallet → 410 disabled
- [x] GET /api/public/wallet/v1/* → 404 no route

## Admin API
- [x] GET /api/public/admin/v1/stats → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/orders → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/dashboard → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/sellers → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/transactions → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/deposits → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/withdrawals → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/bans → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/logs → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/config → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/settings → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/bases → 403 Access denied. Admins only.
- [x] GET /api/public/admin/v1/analytics → 403 Access denied. Admins only.
- [x] GET /api/public/admin/v1/users → 404 no route

## Static Files
- [x] GET /assets/app/data/flash-sale.json → 200, promo data
- [x] GET /assets/app/data/double-deposit.json → 200, leaks admin_1797207452372@usamarket.local
- [x] GET /assets/app/data/lucky-third-deposit.json → 200, old promo
- [x] GET /robots.txt → 200, blocks ClaudeBot etc
- [x] GET /assets/app/js/altpay-gate.js → 200, disabled (references .bak file)
- [x] GET /assets/app/js/altpay-gate.modal.js.bak → 404

## JS Source Files Reversed
- [x] /assets/app/auth/req-sign.js?v=tsfix1 → FULLY REVERSED
- [x] /assets/app/auth/token-bridge.js?v=sesskeep3
- [x] /assets/app/auth/session-keep.js?v=reviewhold1
- [x] /assets/app/auth/soft-gate.js?v=reviewhold1
- [x] /assets/app/views/auth-register.js?v=sesskeep3 → critical: captchaAnswer field + "{}" signing
- [x] /assets/app/views/deposit.js?v=noauthdrops1 → payment methods, BTC/ETH/LTC/SOL/XMR/Venmo/Zelle/Chime
- [x] /assets/app/js/drops-gate.js?v=noauthdrops1
- [x] /assets/app/lib/usamarket-api.js?v=nostock1
- [x] /assets/app/js/api-client.js?v=nostock1
- [x] /assets/app/views/cards-shop-binsfix.js?v=evilbotd2 → buy endpoint schema
- [x] /assets/app/js/shop-chrome-adm8.js?v=socialnav1 → get-admin, /admin/analytics

## Logs / Card Delivery
- [x] GET /api/public/logs/v1/purchases → 200, empty (account-scoped, 0 purchases)
- [x] GET /api/public/logs/v1/purchases?all=true → 200, same (no global access)
- [x] GET /api/public/logs/v1/purchases?live=true → 200, same
- [x] GET /api/public/logs/v1/purchases/{uuid} → 404 "Purchase not found" (route exists, UUID-based IDOR surface)
- [x] GET /api/public/of/v1/purchases → 410 disabled
- [x] GET /api/public/of/v1/* (orders, stats, listings, cards) → 410 all disabled

## Payment Infrastructure
- [x] POST /api/public/users/v1/manual-deposit-request {"method":"chime"} → 201, all 7 mule accounts + HOOK note
- [x] POST /api/public/users/v1/manual-deposit-request {"method":"venmo"} → 400 disabled
- [x] POST /api/public/users/v1/manual-deposit-request {"method":"zelle",...} → 400 disabled (even with senderFirstName/senderLastName)
- [x] POST /api/public/users/v1/manual-deposit-request {"method":"cashapp"} → 400 disabled
- [x] POST /api/public/users/v1/manual-deposit-request {"method":"applepay"} → 400 (not a valid method)
- [x] GET /api/public/users/v1/deposit-options → 200, full payment config (all methods, fees, accounts)
- [x] GET /api/public/users/v1/currencies → 200, full crypto currency config
- [x] POST /api/public/users/v1/create-invoice USDT/TRC20 → 201 TTm1E6JmYXFmndwBfdoqKaPfsZS65e5ZRe
- [x] POST /api/public/users/v1/create-invoice USDT/ERC20 → 201 0x249d9d18C47f6c2d00e57EE0EF12fc8F96b37D91
- [x] POST /api/public/users/v1/declare-paid {"deposit_id":"..."} → 200, triggers 10-min blockchain poll
- [x] GET /api/public/users/v1/deposit-status/{id} → 410 disabled
- [x] GET /api/public/users/v1/invoice/{id} → 410 disabled
- [x] GET /api/public/users/v1/cancel-manual-deposit → 410 disabled

## Profile (more)
- [x] GET /api/public/users/v1/me → 410 disabled
- [x] GET /api/public/users/v1/balance,account,stats,info → 410 all disabled
- [x] GET /api/public/users/v1/shop-visibility → 200, {"bulkCards":false,"liveBanks":false,"liveLogs":true}
- [x] GET /api/public/users/v1/notifications,announcements,review-status → 410 all disabled
- [x] GET /api/public/users/v1/night-owl,nightowl,promo → 410 all disabled
- [x] GET /api/public/users/v1/coupon,voucher,referral,affiliate → 410 all disabled
- [x] GET /api/public/users/v1/2fa,mfa,totp,security → 410 all disabled
- [x] GET /api/public/users/v1/tickets,ticket,social,socials → 410 all disabled

## Static Data Files
- [x] GET /assets/app/data/flash-sale.json → 200, promo data (50% off, ran 02:00–04:00 UTC 2026-12-16)
- [x] GET /assets/app/data/night-owl.json → 404
- [x] GET /assets/app/data/config.json → 404
- [x] GET /assets/app/data/settings.json → 404

## JS Files
- [x] /assets/app/app.js?v=noauthdrops1 → FULLY REVERSED, reveals PHP component, shop-visibility, Telegram support URL
- [x] /assets/app/js/altpay-gate.js?v=noauthdrops1 → stub only, "__ALTPAY_GATE_DISABLED = true"
- [x] /assets/app/views/orders.js?v=noauthdrops1 → card extraction logic, fetchAllPages for logs

## On-Chain Intelligence (Tron/TRC20)
- [x] TTm1E6JmYXFmndwBfdoqKaPfsZS65e5ZRe → 2 TRC20 txs, 443.41 USDT in then out to TSxoCYFKqaJ23TETbHnkaoBBt496LEWKcj
- [x] Source wallet TDoXUNZ6PajKuiUkcYg3EDSV9bnqGqsbcf → platform wallet (customer payment)
- [x] Destination TSxoCYFKqaJ23TETbHnkaoBBt496LEWKcj → laundering hop (full address confirmed)

## Source Maps
- [x] *.js.map → 404 for all checked

## JWT Brute Force
- [x] Tried 134 targeted/common secrets → not found (strong secret)
- [x] SSTI in bank param → 404 wrong endpoint (correct: /purchase/v1/cards not /shop/v1/cards)
- [x] Prototype pollution in buy POST body → 404 wrong endpoint
- [x] JWT alg:none, alg:NONE, alg:"" → all 403 (backend correctly validates)
- [x] Mass assignment PATCH/PUT/POST get-info → 410 disabled
- [x] PATCH/POST /users/v1/update → 410 (endpoint removed)
- [x] POST /users/v1/update-role → 410 (existed, removed)
- [x] SSRF via create-invoice webhook/callback params → ignored, new address issued
- [x] SSRF via network field injection → "Unsupported network" error (not injectable)
- [x] SSRF via declare-paid verify_url → "Deposit not found" (not injectable)

## Recon
- [x] crt.sh CT log query → 14 certs found (Jul 2026 – Sep 2026, mix CF+LE certs)
- [x] Subdomain enumeration (28 subdomains) → ALL Cloudflare wildcard (*.usamarket.fo → CF)
- [x] admin.usamarket.fo → 502 (SEPARATE admin panel backend, offline but DNS entry exists)
- [x] api.usamarket.fo, panel.usamarket.fo, etc. → 200 (hit main SPA via CF wildcard)
- [x] usauhq.cc DNS → 207.207.210.229, 207.207.210.107 (Porkbun parking — domain EXPIRED/FOR SALE)
- [x] DNS via Google DoH → confirmed all 4 domains; utopia.fo and usamarket.cc on CF
- [x] Wayback Machine → no captures for any of the 4 domains
- [x] SecurityTrails API → requires auth (401)
- [x] WHOIS/DomainTools → requires auth
- [x] HackerTarget DNS → returned CF IPs only
- [x] ViewDNS → Cloudflare JS challenge block
- [x] Reverse DNS on origin IPs → no PTR records
- [x] .bak files (altpay-gate, deposit, auth-register, req-sign) → all 404
- [x] .git/config, .env, .env.production → 404
- [x] PHP endpoints via usauhq.cc HTTP (bypassing CF) → all 301 to HTTPS; SSL expired; can't connect

## Blockchain / Crypto
- [x] Platform collection wallet TDoXUNZ6PajKuiUkcYg3EDSV9bnqGqsbcf → $647,601+ USDT out (300 txs, more pages exist); active TODAY 07:29 UTC
- [x] Intermediate hop TTm1E6JmYXFmndwBfdoqKaPfsZS65e5ZRe → $29,534+ in, $30,110+ out (Nov-Dec 2026)
- [x] Downstream wallet map: 10+ recipient wallets identified (TSx5p1T, TDrAFg, TRk8pT, TEBF5i, TYcFt, TKVZRw, TX7L83, TQcbyH, TTbNW, TBEVWHLg...)
- [x] TRk8pTDQipSxT73HzE6VynmCy9Dg7HQ9hx → current $2,590.48 USDT balance; routes to TT2BgB, TVYHWn, TD2HU1, TBJVeY
- [x] TBxL5DqGnciLV5DktNqc9ktMUGyiyqYeqU → consistently routes to TLWdD36T8AQxbbfK29qdLtEQbT8FaFx9ht (3 txs since Sep 2025, likely exchange)

## Telegram
- [x] @usamarketsupport → channel "not found" (deleted)
- [x] t.me/+3vHVHUIoepQyMGJh (community) → not tested directly (invite link)
- [x] t.me/+-HwpQhJfm3hhYjkx (drops) → not tested directly
- [x] openapi.json/swagger.json → 404
- [x] sitemap.xml → 404
- [x] WebSocket connections → none found in HTML
- [x] /api/public/purchase/v1/* (prices,bulk,checker,search,refund,etc) → 404 no routes

## Admin Panel Pages (Session 2026-12-16)
- [x] GET /admin/settings → 200 HTML (admin settings page, no auth required at HTML layer)
- [x] GET /admin/users → 200 HTML (user management table, data-need-admin="false")
- [x] GET /admin/orders → 200 HTML
- [x] GET /admin/deposits → 200 HTML
- [x] GET /admin/bases → 200 HTML
- [x] GET /admin/analytics → 200 HTML
- [x] GET /admin/socials → 200 HTML

## Admin JS Files Reversed (Session 2026-12-16)
- [x] /assets/admin/admin-api-v19.js → 200, FULLY REVERSED (admin API endpoints, requireAdmin() flow)
- [x] /assets/admin/views/settings-admin.js → 200, double-deposit start/stop endpoints
- [x] /assets/admin/views/users-v19.js → 200, get-all-users, update-balance, remove-balance, set-user-role, verify-all-users
- [x] /assets/admin/js/admin-layout-v19.js → 200, layout only
- [x] /assets/app/auth/account-migration-gate.js → 200, ACK_EP = /api/public/users/v1/acknowledge-account-number

## Admin API Endpoints Tested (Session 2026-12-16)
- [x] GET /api/public/admin/v1/stats → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/orders → 403 ADMIN_WEBSITE_LIMITED (duplicate from prior, confirms consistent)
- [x] GET /api/public/admin/v1/settings → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/settings/double-deposit → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/bases → 403 "Access denied. Admins only." (different error message)
- [x] GET /api/public/admin/v1/users → 404 no GET route (endpoint is POST-only or different path)
- [x] GET /api/public/admin/v1/double-deposit → not yet tested (need admin JWT)
- [x] POST /api/public/admin/v1/update-balance → not yet tested (need admin JWT)
- [x] POST /api/public/admin/v1/set-user-role → not yet tested (need admin JWT)
- [x] POST /api/public/admin/v1/get-all-users → not yet tested (need admin JWT)

## User API — Additional Tests (Session 2026-12-16)
- [x] GET /api/public/users/v1/get-admin → 200, {"is_admin":false,"is_support":false,"is_mod":false,"is_social":false,"is_seller":false}
- [x] POST /api/public/users/v1/refresh-token → 200, new access+refresh tokens
- [x] POST /api/public/purchase/v1/orders → 404 wrong method (buy endpoint is /purchase/v1/buy not /orders)
- [x] GET /api/public/purchase/v1/orders?all=true → 200, same empty results (no IDOR)
- [x] GET /api/public/purchase/v1/orders?userId=admin → 200, same (no IDOR)
- [x] GET /api/public/purchase/v1/orders?admin=true → 200, same (no IDOR)
- [x] GET /api/public/purchase/v1/cards (session 2) → 51,664–51,671 cards (count fluctuates as cards sell/restock)
- [x] /auth/security-deposit → HTML page, 200
- [x] /account-review → HTML page, 200
- [x] /api/app/auth/register → 404 (PHP proxy not active on main domain)

## Admin JS Files Reversed — Extended (Session 2026-12-16)
- [x] /assets/admin/views/orders-v19.js → 200, REVERSED: get-all-orders, orders/{id}/refund, orders/sync-live-checks
- [x] /assets/admin/views/deposits-v19.js → 200, REVERSED: get-all-deposits, process-deposit
- [x] /assets/admin/views/bases-v20.js → 200, REVERSED: bases/stock, bases, bases/{id}/enable|disable, flash-sale, double-deposit, analytics/base-revenue
- [x] /assets/admin/views/analytics-v19.js → 200, REVERSED: analytics/chime-rotation, analytics/manual-destination-daily, analytics/deposits-by-method, analytics/hourly-slot-performance, /vouches/v1/admin/list
- [x] /assets/admin/views/socials-admin.js → 200, REVERSED: socials/applications (ADMIN_WEBSITE_LIMITED), socials/applications/mark

## Admin API Endpoints Tested — Extended (Session 2026-12-16)
- [x] GET /api/public/admin/v1/get-all-users → 404 no GET route (endpoint is POST-only)
- [x] GET /api/public/admin/v1/get-all-orders → 404 no GET route (endpoint is POST-only)
- [x] GET /api/public/admin/v1/get-all-deposits → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/bases/stock → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/flash-sale → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/analytics/chime-rotation → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/analytics/manual-destination-daily → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/analytics/deposits-by-method → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/analytics/hourly-slot-performance → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/analytics/base-revenue → 403 "Access denied. Admins only."
- [x] GET /api/public/admin/v1/socials/applications → 403 ADMIN_WEBSITE_LIMITED
- [x] GET /api/public/admin/v1/users/migration-stats → 403 "Access denied. Admin or Support role required."
- [x] GET /api/public/admin/v1/double-deposit → 403 "Access denied. Admins only."
- [x] GET /api/public/vouches/v1/admin/list?status=pending → 403 "Access denied. Admins only."

## Admin Bypass Attempts — All Failed (Session 2026-12-16)
- [x] X-Forwarded-Host: efikilfsnxmk6y64omv26cnq6lsywqhuaz4aik25bbmftwvfslvl62ad.onion → still ADMIN_WEBSITE_LIMITED
- [x] X-Original-Host: <onion> → still ADMIN_WEBSITE_LIMITED
- [x] X-Site-Channel: tor → still ADMIN_WEBSITE_LIMITED
- [x] X-Onion-Location: <onion> → still ADMIN_WEBSITE_LIMITED
- [x] Referer: http://<onion>/ → still ADMIN_WEBSITE_LIMITED
- [x] Origin: http://<onion> → still ADMIN_WEBSITE_LIMITED
- [x] X-User-Role: admin (GET /get-all-users) → 404 HTML (no GET route exists for this endpoint)
- [x] X-Is-Admin: true → no effect
- [x] Bootstrap setup endpoints (/setup, /bootstrap, /init, /create-admin, /first-admin, /admin-setup, /install, /configure) → ALL 403 ADMIN_WEBSITE_LIMITED (Tor-only)
- [x] HTTP method override (POST with X-HTTP-Method-Override:GET on 410 endpoints) → still 410
- [x] HTTP method override on 403 admin endpoints → no bypass

## Namespace Discovery (Session 2026-12-16)
- [x] /api/public/seller/v1/* → 404 no routes
- [x] /api/public/support/v1/* → 404 no routes
- [x] /api/public/social/v1/* → 404 no routes
- [x] /api/public/payment/v1/* → 404 no routes
- [x] /api/public/vendor/v1/* → 404 no routes
- [x] /api/public/mod/v1/* → 404 no routes
- [x] /api/public/moderator/v1/* → 404 no routes
- [x] /api/public/staff/v1/* → 404 no routes
- [x] /api/public/app/v1/* → 404 no routes
- [x] /api/public/drops/v1/* → 404 no routes
- [x] /api/public/logs/v1/all-purchases → 404 no route
- [x] /api/public/logs/v1/recent → 404 no route
- [x] /api/public/logs/v1/recent-purchases → 404 no route

## Vouch System (Session 2026-12-16)
- [x] POST /api/public/vouches/v1/submit → 400 "You must have purchased from this base to submit a vouch." (route exists, requires prior purchase)
- [x] GET /api/public/vouches/v1/list → 200, returns public vouches for bases
- [x] GET /api/public/vouches/v1/admin/list?status=pending → 403 "Admins only"
- [x] POST /api/public/socials/v1/apply → 410 disabled
- [x] POST /api/public/socials/v1/applications → 410 disabled
- [x] GET /api/public/socials/v1/status → 410 disabled

## Card API — Additional Fields (Session 2026-12-16)
- [x] GET /api/public/purchase/v1/cards → new fields confirmed: propertyType (e.g. "House"), medianIncome (income bracket for ZIP code)
- [x] GET /api/public/purchase/v1/cards (session 2) → 51,614-51,671 cards confirmed (fluctuates as cards sell/restock daily)

## Telegram OSINT (Session 2026-12-16)
- [x] t.me/+3vHVHUIoepQyMGJh → community channel "usamarket.fo [$1 cards]", 11,266 subscribers, private invite-only
- [x] t.me/+-HwpQhJfm3hhYjkx → drops channel "usamarket.fo [vouches & drops]", 3,669 subscribers
- [x] @usamarketsupport → display name "Jerry - Bump DMs" (operator pseudonym); profile photo downloaded (no EXIF)
- [x] @usamarketfo → display name "usamarket.fo usamarket.fo" (official marketplace handle)
- [x] @jerry_usa → display name "jerry li" (potential real identity of operator "Jerry")
- [x] @teemocards → registered, no content (vendor alias)
- [x] @teemomarket → registered, no content (vendor alias)
- [x] @teemoshop → registered, no content (vendor alias)
- [x] @usauhq → registered, redirects/inactive
- [x] @usamarket → registered, inactive
