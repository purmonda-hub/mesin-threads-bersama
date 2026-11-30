// Diagnosis login Chrome mesin nicho. HANYA MEMBACA: daftar tab (URL tanpa parameter) dan NAMA cookie per domain.
// Nilai cookie TIDAK PERNAH dicetak (berisi sesi akun). Screenshot tiap tab ke folder keluaran.
//
//   node alat/browser/diag_login.js
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';
const KELUARAN = process.env.NICHO_KELUARAN || '/srv/nicho-chrome/keluaran';
const DOMAIN = ['instagram.com', 'threads.com', 'threads.net', 'facebook.com'];

(async () => {
  const hasil = { tab: [], cookie: {} };
  const browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
  try {
    const ctx = browser.contexts()[0];
    let i = 0;
    for (const p of ctx.pages()) {
      const u = new URL(p.url());
      const t = { url: `${u.origin}${u.pathname}`, judul: await p.title() };
      if (/^https?:/.test(u.protocol)) {
        t.screenshot = `${KELUARAN}/diag_tab${i}.png`;
        await p.screenshot({ path: t.screenshot }).catch(() => (t.screenshot = null));
      }
      hasil.tab.push(t);
      i += 1;
    }
    for (const c of await ctx.cookies()) {
      const d = DOMAIN.find((x) => c.domain.endsWith(x));
      if (!d) continue;
      (hasil.cookie[d] = hasil.cookie[d] || []).push(c.name);   // NAMA saja
    }
    for (const d of Object.keys(hasil.cookie)) hasil.cookie[d] = [...new Set(hasil.cookie[d])].sort();
  } finally {
    await browser.close().catch(() => {});
  }
  process.stdout.write(JSON.stringify(hasil, null, 1) + '\n');
})();
