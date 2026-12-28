import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.VH_PW_PATH || 'playwright-core');

const BASE_URL = process.env.VH_BASE_URL || 'http://127.0.0.1:8005';
const SHOTS_DIR = process.env.VH_SHOTS_DIR || path.resolve('test_screenshots');
const CHROME_PATH = process.env.VH_CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';

fs.mkdirSync(SHOTS_DIR, { recursive: true });

async function loginAs(page, usr, pwd) {
  await page.goto(`${BASE_URL}/login`, { waitUntil: 'domcontentloaded', timeout: 30000 });
  await page.waitForSelector('#login_email', { timeout: 15000 });
  await page.fill('#login_email', usr);
  await page.fill('#login_password', pwd);
  await page.click('button.btn-login');
  await page.waitForFunction(() => !window.location.pathname.includes('/login'), { timeout: 25000 });
  await page.waitForTimeout(1500);
}

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
    args: ['--no-sandbox', '--disable-gpu', '--host-resolver-rules=MAP verityhotel.local 127.0.0.1'],
  });

  const results = [];
  const check = async (name, fn) => {
    try {
      await fn();
      results.push({ name, status: 'PASS' });
      console.log(`PASS: ${name}`);
    } catch (e) {
      results.push({ name, status: 'FAIL', error: e.message });
      console.error(`FAIL: ${name} -> ${e.message}`);
    }
  };

  // 1. Administrator Full Desk & Workspace Suite
  const ctxAdmin = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctxAdmin.newPage();

  await check('Admin: Login', () => loginAs(page, 'Administrator', 'admin'));

  await check('Admin: VerityHotel Workspace & Link Cards', async () => {
    await page.goto(`${BASE_URL}/app/verityhotel`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForSelector('.shortcut-widget-box, .links-widget-box', { timeout: 25000 });
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(SHOTS_DIR, '01_workspace.png'), fullPage: true });
    const text = await page.textContent('body');
    if (!text.includes('Overview') || !text.includes('Accommodation')) {
      throw new Error('Workspace sections missing');
    }
  });

  await check('Admin: Front Desk Room Board & KPIs', async () => {
    await page.goto(`${BASE_URL}/app/front-desk`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForSelector('.vh-front-desk', { timeout: 20000 });
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(SHOTS_DIR, '02_front_desk.png'), fullPage: true });
    const text = await page.textContent('body');
    if (!text.includes('Room Board')) throw new Error('Front Desk Room Board not rendered');
  });

  await check('Admin: Hotel Reservation & Guest Folio Lists', async () => {
    await page.goto(`${BASE_URL}/app/hotel-reservation`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(SHOTS_DIR, '03_reservations_list.png'), fullPage: true });
  });

  await check('Admin: Kitchen Display System', async () => {
    await page.goto(`${BASE_URL}/app/kitchen-display`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForSelector('text=Kitchen Display System', { timeout: 20000 });
    await page.waitForTimeout(1000);
    await page.screenshot({ path: path.join(SHOTS_DIR, '04_kitchen_display.png'), fullPage: true });
  });

  await check('Admin: Event Booking & Reports', async () => {
    await page.goto(`${BASE_URL}/app/query-report/Occupancy%20and%20Revenue%20Analysis`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(3000);
    await page.screenshot({ path: path.join(SHOTS_DIR, '05_report_occupancy.png'), fullPage: true });
  });

  await check('Admin: Mobile Responsiveness (390x844)', async () => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(`${BASE_URL}/app/front-desk`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForSelector('.vh-front-desk', { timeout: 20000 });
    await page.waitForTimeout(1500);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
    await page.screenshot({ path: path.join(SHOTS_DIR, '06_mobile_front_desk.png'), fullPage: true });
    if (overflow) throw new Error('Horizontal overflow detected on mobile viewport');
  });

  await check('Admin: VerityPOS (/pos) SPA Load', async () => {
    await page.setViewportSize({ width: 1440, height: 900 });
    const resp = await page.goto(`${BASE_URL}/pos`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(3000);
    await page.screenshot({ path: path.join(SHOTS_DIR, '07_veritypos.png'), fullPage: true });
    if (resp && resp.status() >= 400) {
      throw new Error(`/pos returned HTTP ${resp.status()}`);
    }
  });

  await ctxAdmin.close();

  // 2. Role-Based Browser Checks (Receptionist, Waiter, Kitchen Staff, Housekeeping Staff, Event Coordinator, Accountant)
  for (const [roleLabel, email, targetPath] of [
    ['Receptionist', 'vh_receptionist@test.local', '/app/front-desk'],
    ['Waiter', 'vh_waiter@test.local', '/app/restaurant-order'],
    ['Kitchen Staff', 'vh_kitchen@test.local', '/app/kitchen-display'],
    ['Housekeeping Staff', 'vh_housekeeping@test.local', '/app/housekeeping-task'],
    ['Event Coordinator', 'vh_event@test.local', '/app/event-booking'],
    ['Accountant', 'vh_accountant@test.local', '/app/query-report/Hospitality%20Revenue%20by%20Stream'],
  ]) {
    const ctxRole = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const rpage = await ctxRole.newPage();
    await check(`Role ${roleLabel}: Login & Access ${targetPath}`, async () => {
      await loginAs(rpage, email, 'Verity@2026');
      await rpage.goto(`${BASE_URL}${targetPath}`, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await rpage.waitForTimeout(2500);
      await rpage.screenshot({ path: path.join(SHOTS_DIR, `role_${roleLabel.toLowerCase().replace(' ', '_')}.png`), fullPage: true });
      if (rpage.url().includes('/login')) throw new Error('Redirected to login');
    });
    await ctxRole.close();
  }

  // 3. Cashier End-to-End VerityPOS Mixed Checkout (Stock + Product Bundle + Service)
  const ctxCashier = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const cpage = await ctxCashier.newPage();
  await check('Role Cashier: VerityPOS Mixed Checkout (Stock + Bundle + Service)', async () => {
    let submitStatus = null;
    cpage.on('response', (resp) => {
      if (resp.url().includes('pos_next.api.invoices.submit_invoice')) {
        submitStatus = resp.status();
      }
    });

    await loginAs(cpage, 'vh_cashier@test.local', 'Verity@2026');
    await cpage.goto(`${BASE_URL}/pos`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await cpage.waitForTimeout(5000);

    // Open POS Shift if prompted
    const profileCard = cpage.locator('text=VH POS - VH');
    const nextBtn = cpage.locator('button:has-text("Next")');
    if ((await profileCard.count()) > 0 && (await nextBtn.count()) > 0) {
      await profileCard.first().click();
      await cpage.waitForTimeout(500);
      await nextBtn.first().click();
      await cpage.waitForTimeout(1500);
      const openShiftBtn = cpage.locator('button:has-text("Open Shift")');
      if ((await openShiftBtn.count()) > 0) {
        await openShiftBtn.last().click();
        await cpage.waitForTimeout(5000);
      }
    }

    await cpage.waitForSelector('text=Bottled Soda 330ml', { timeout: 20000 });
    await cpage.locator('text=Bottled Soda 330ml').first().click();
    await cpage.waitForTimeout(400);
    await cpage.locator('text=Chicken and Chips').first().click();
    await cpage.waitForTimeout(400);
    await cpage.locator('text=Laundry Service').first().click();
    await cpage.waitForTimeout(800);

    const custInput = cpage.locator('#cart-customer-search');
    if ((await custInput.count()) > 0) {
      await custInput.click();
      await cpage.waitForTimeout(500);
      await cpage.locator('text=VH Test Guest').first().click();
      await cpage.waitForTimeout(800);
    }

    await cpage.locator('button:has-text("Checkout"):visible').last().click();
    await cpage.waitForSelector('text=Complete Payment', { timeout: 15000 });
    await cpage.waitForTimeout(1000);
    await cpage.screenshot({ path: path.join(SHOTS_DIR, '08_pos_payment_dialog.png'), fullPage: true });

    const [submitResp] = await Promise.all([
      cpage.waitForResponse((r) => r.url().includes('pos_next.api.invoices.submit_invoice'), { timeout: 25000 }),
      cpage.locator('button:has-text("Exact cash"):visible').first().click(),
    ]);
    submitStatus = submitResp.status();
    await cpage.waitForTimeout(2000);
    await cpage.screenshot({ path: path.join(SHOTS_DIR, '09_pos_checkout_complete.png'), fullPage: true });

    if (submitStatus !== 200) {
      throw new Error(`Expected submit_invoice HTTP 200, got ${submitStatus}`);
    }
  });
  await ctxCashier.close();

  await browser.close();
  console.log('SUMMARY:', JSON.stringify(results, null, 2));
  if (results.some((r) => r.status === 'FAIL')) process.exit(1);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
