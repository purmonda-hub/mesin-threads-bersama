// Follow satu akun dari Chrome nicho (CDP 9223). HANYA atas perintah pemilik per kejadian (pemilik 19 Nov: "follow" akun niche,
// mengikuti handover Sekar 19 Nov: follow akun niche menaikkan kandidat nimbrung segar di beranda 0,68 -> 3,24 per 100 post).
//
//   node alat/browser/ikuti.js lihat <akun>   baca profil (bio, pengikut, tombol) tanpa mengklik
//   node alat/browser/ikuti.js ikuti <akun>   klik tombol "Follow"/"Ikuti" (persis) lalu pastikan berubah jadi "Following"
//
// Tidak pernah mengklik "Following"/"Mengikuti" (= unfollow). Keluaran: satu baris JSON.
const { chromium } = require('playwright-core');
const { tutupCookie } = require('./lab_kirim.js');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';
const jeda = (a, b) => new Promise((r) => setTimeout(r, a + Math.random() * (b - a)));
const IKUTI = /^(Follow|Ikuti|Follow back|Ikuti balik)$/;
const SUDAH = /^(Following|Mengikuti|Requested|Diminta)$/;

async function tombol(page) {
  return page.evaluate(([ikuti, sudah]) => {
    const ri = new RegExp(ikuti), rs = new RegExp(sudah);
    const daftar = [...document.querySelectorAll('[role="button"], button')].filter((b) => b.offsetParent);
    // tombol profil = yang pertama bertuliskan Follow/Following di bagian atas halaman (bukan saran akun lain di bawahnya)
    const t = daftar.find((b) => ri.test((b.innerText || '').trim()) || rs.test((b.innerText || '').trim()));
    return t ? (t.innerText || '').trim() : null;
  }, [IKUTI.source, SUDAH.source]);
}

async function main() {
  const [mode, akun] = process.argv.slice(2);
  const keluar = { mode, akun };
  let browser, page;
  try {
    if (!['lihat', 'ikuti'].includes(mode) || !/^[\w.]+$/.test(akun || '')) throw new Error('pakai: lihat|ikuti <akun>');
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    page = await browser.contexts()[0].newPage();
    const r = await page.goto(`https://www.threads.com/@${akun}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await jeda(5000, 7000);
    await tutupCookie(page);
    const teks = await page.evaluate(() => document.body.innerText);
    keluar.kode_http = r ? r.status() : null;
    keluar.url = page.url();
    keluar.teks_halaman = teks.slice(0, 1500);
    keluar.pengikut = (teks.match(/([\d.,]+\s?[KMrbjt]*)\s+(followers|pengikut)/i) || [])[1] || null;
    keluar.tombol_awal = await tombol(page);
    if (mode === 'lihat') return;
    if (!keluar.tombol_awal) throw new Error('tombol Follow tidak ditemukan');
    if (SUDAH.test(keluar.tombol_awal)) { keluar.status = 'sudah'; return; }
    const ok = await page.evaluate((ikuti) => {
      const ri = new RegExp(ikuti);
      const b = [...document.querySelectorAll('[role="button"], button')].find((x) => x.offsetParent && ri.test((x.innerText || '').trim()));
      if (!b) return false;
      b.click();
      return true;
    }, IKUTI.source);
    if (!ok) throw new Error('tombol Follow hilang sebelum diklik');
    await jeda(3000, 5000);
    keluar.tombol_akhir = await tombol(page);
    keluar.status = SUDAH.test(keluar.tombol_akhir || '') ? 'diikuti' : 'tidak terbukti';
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    if (page) await page.close().catch(() => {});
    if (browser) await browser.close().catch(() => {});
    process.stdout.write(JSON.stringify(keluar) + '\n');
  }
}

main();
