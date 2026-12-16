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

## Source Maps
- [x] *.js.map → 404 for all checked

## JWT Brute Force
- [x] Tried 50+ common secrets → not found (strong secret)

## Recon
- [x] crt.sh CT log query → error/no results
- [x] openapi.json/swagger.json → 404
- [x] sitemap.xml → 404
