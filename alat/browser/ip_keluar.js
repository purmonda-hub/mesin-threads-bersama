// IP publik yang dilihat situs dari Chrome mesin nicho (lewat CDP). HANYA MEMBACA. Untuk memastikan proxy dipakai.
//   node alat/browser/ip_keluar.js
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';

(async () => {
  const hasil = {};
  const browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
  try {
    const page = await browser.contexts()[0].newPage();
    try {
      await page.goto('https://api.ipify.org?format=json', { timeout: 30000 });
      hasil.ip = JSON.parse(await page.innerText('body')).ip;
    } catch (e) {
      hasil.galat = String(e.message || e).slice(0, 200);
    }
    await page.close();
  } finally {
    await browser.close().catch(() => {});
  }
  process.stdout.write(JSON.stringify(hasil) + '\n');
})();
