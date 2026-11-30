// Cek status login Threads di Chrome mesin nicho (CDP 127.0.0.1). HANYA MEMBACA: tidak mengetik, tidak mengklik.
// Pola nobar-studio baca_studio.js: connectOverCDP, hasil JSON ke stdout, screenshot ke folder keluaran.
// Penilaian (login / belum / dibatasi / perlu pemilik) dikerjakan Python: alat/chrome.py + alat/penunggu.py.
//
//   node alat/browser/cek_login.js            (env: NICHO_CDP, NICHO_AKUN, NICHO_KELUARAN)
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';
const AKUN = process.env.NICHO_AKUN || 'nicho.thori';
const KELUARAN = process.env.NICHO_KELUARAN || '/srv/nicho-chrome/keluaran';

(async () => {
  const hasil = { waktu: new Date().toISOString(), akun: AKUN };
  let browser;
  try {
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    const ctx = browser.contexts()[0];
    const page = ctx.pages().find((p) => /threads\.(com|net)/.test(p.url())) || (await ctx.newPage());
    const resp = await page.goto('https://www.threads.com/', { waitUntil: 'domcontentloaded', timeout: 45000 });
    hasil.kode_http = resp ? resp.status() : null;
    await page.waitForTimeout(5000);                       // beri waktu aplikasi web merender
    hasil.url = page.url();
    hasil.judul = await page.title();
    hasil.tanda_profil_sendiri = await page.locator(`a[href="/@${AKUN}"]`).count();
    hasil.tanda_tombol_masuk = await page.locator('a[href^="/login"], a[href*="/accounts/login"]').count();
    hasil.teks = (await page.evaluate(() => (document.body ? document.body.innerText : ''))).slice(0, 1500);
    hasil.screenshot = `${KELUARAN}/cek_login.png`;
    await page.screenshot({ path: hasil.screenshot });
  } catch (e) {
    hasil.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    if (browser) await browser.close().catch(() => {});   // putus CDP saja; Chrome tetap jalan
  }
  process.stdout.write(JSON.stringify(hasil) + '\n');
})();
