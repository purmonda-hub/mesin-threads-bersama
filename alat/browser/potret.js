// Potret Chrome lab (CDP 127.0.0.1): catat url & judul setiap tab yang terbuka, simpan screenshot apa adanya.
// Dibuat 8 Nov 2026. Pemilik yang menavigasi lewat noVNC; alat ini hanya memotret yang sedang tampil.
//
// LARANGAN KERAS (alasan alat ini ada; aturan proyek melarang mengotomasi navigasi Shopee):
//   TIDAK ada page.goto, reload, klik, mengetik, scroll, membuka tab baru, membaca/menulis cookie atau
//   storage, dan TIDAK ada evaluate yang mengubah halaman. Screenshot memakai caret 'initial' agar
//   Playwright tidak menyuntikkan CSS penyembunyi kursor ke halaman.
//
//   node alat/browser/potret.js               (env: NICHO_CDP, NICHO_KELUARAN)
//   NICHO_CDP=http://127.0.0.1:9224 NICHO_KELUARAN=/srv/nicho-lab/keluaran node alat/browser/potret.js
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9224';
const KELUARAN = process.env.NICHO_KELUARAN || '/srv/nicho-lab/keluaran';

(async () => {
  const hasil = { waktu: new Date().toISOString(), tab: [] };
  let browser;
  try {
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    const halaman = browser.contexts().flatMap((ctx) => ctx.pages());  // hanya tab yang sudah ada
    let n = 0;
    for (const page of halaman) {
      n += 1;
      const tab = { n, url: page.url(), judul: null, screenshot: null };
      try {
        tab.judul = String(await page.title()).slice(0, 200);
      } catch (e) {
        tab.galat_judul = String(e && e.message ? e.message : e).slice(0, 300);
      }
      try {
        const jalur = `${KELUARAN}/potret_${n}.png`;
        await page.screenshot({ path: jalur, timeout: 15000, caret: 'initial', animations: 'allow' });
        tab.screenshot = jalur;
      } catch (e) {
        tab.galat_screenshot = String(e && e.message ? e.message : e).slice(0, 300);
      }
      hasil.tab.push(tab);
    }
  } catch (e) {
    hasil.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    if (browser) await browser.close().catch(() => {});   // putus CDP saja; Chrome tetap jalan
  }
  process.stdout.write(JSON.stringify(hasil) + '\n');
})();
