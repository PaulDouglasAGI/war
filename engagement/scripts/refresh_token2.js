const { chromium } = require('playwright');
const crypto = require('crypto');
const fs = require('fs');

const OUT_DIR = '/tmp/ct_engagement';
const OUT_FILE = OUT_DIR + '/token2.txt';

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });

  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36' });
  const mailCtx = await browser.newContext({});
  const page = await ctx.newPage();
  const mailPage = await mailCtx.newPage();

  let bearerToken = null;
  page.on('request', req => {
    const authHeader = req.headers()['authorization'];
    if (authHeader && authHeader.startsWith('Bearer ') && !bearerToken) {
      bearerToken = authHeader.replace('Bearer ', '');
    }
  });

  const verifier = crypto.randomBytes(32).toString('base64url');
  const challenge = crypto.createHash('sha256').update(verifier).digest('base64url');
  const loginParams = new URLSearchParams({
    client_id: 'ctfrontend',
    redirect_uri: 'https://accounts.northwestregisteredagent.com/',
    response_type: 'code',
    scope: 'openid',
    code_challenge: challenge,
    code_challenge_method: 'S256'
  });

  await page.goto(`https://id.northwestregisteredagent.com/auth/realms/northwestregisteredagent.com/protocol/openid-connect/auth?${loginParams}`, { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(1500);
  await page.fill('input[name="username"]', 'hackeronenwa2@mailinator.com');
  await page.fill('input[type="password"]', 'HackerOne2024!CT');
  await page.press('input[type="password"]', 'Enter');
  await page.waitForTimeout(4000);

  const bodyAfterCreds = await page.evaluate(() => document.body.innerText.substring(0, 200));
  if (bodyAfterCreds.includes('verification code')) {
    await page.waitForTimeout(4000);
    await mailPage.goto('https://www.mailinator.com/v4/public/inboxes.jsp?to=hackeronenwa2', { waitUntil: 'networkidle', timeout: 30000 });
    await mailPage.waitForTimeout(2000);
    await mailPage.reload({ waitUntil: 'networkidle' });
    await mailPage.waitForTimeout(1000);
    const emailRow = mailPage.locator('td:has-text("Your Verification Code")').first();
    if (await emailRow.isVisible()) {
      await emailRow.click();
      await mailPage.waitForTimeout(2000);
      let emailText = '';
      const iframes = await mailPage.$$('iframe');
      for (const iframe of iframes) {
        try { const f = await iframe.contentFrame(); if (f) { emailText = await f.$eval('body', el => el.innerText); break; } } catch {}
      }
      const otp = emailText.match(/\b(\d{6})\b/)?.[1];
      if (otp) {
        const otpInput = await page.$('input:not([type="hidden"]):not([type="submit"]):not([type="checkbox"]):not([type="password"])');
        if (otpInput) { await otpInput.fill(otp); await otpInput.press('Enter'); }
      }
    }
  }

  await page.waitForTimeout(10000);

  if (bearerToken) {
    fs.writeFileSync(OUT_FILE, bearerToken);
    const parts = bearerToken.split('.');
    if (parts.length === 3) {
      const payload = JSON.parse(Buffer.from(parts[1], 'base64url').toString());
      console.log('ACCT2 token saved to', OUT_FILE, '— exp:', new Date(payload.exp * 1000).toISOString());
    }
  } else {
    console.error('ERROR: No ACCT2 token captured');
    process.exit(1);
  }

  await browser.close();
})();
