// Pengirim Threads mesin nicho (CDP 127.0.0.1): post awal dan balasan (nimbrung). Dipanggil dari alat/kirim.py, yang
// lebih dulu mengecek mesin penunggu, jam aktif, batas harian, dan jeda. Teks dibaca dari berkas UTF-8.
//
//   node alat/browser/kirim.js uji-post <berkas> [topik]  ketik di kotak tulis, cek isinya, lalu BUANG (tidak memposting)
//   node alat/browser/kirim.js post <berkas> [topik]      topik dipilih dari saran kotak "Community or topic" (persis)
//   node alat/browser/kirim.js uji-balas <url> <berkas>   sama, untuk balasan ke post TS
//   node alat/browser/kirim.js balas <url> <berkas>
//
// Pengaman: mengetik hanya bila fokus ada di kotak tulis di dalam dialog; isi kotak dibandingkan dengan teks sebelum
// menekan Post; tombol yang diklik dicocokkan teksnya persis ("Post"/"Discard"/"Don't save").
const fs = require('fs');
const { chromium } = require('playwright-core');
const { tutupCookie, pasangGambar } = require('./lab_kirim.js');   // pasangGambar: foto dari pemilik (19 Nov)   // dialog cookie Threads (penyebab "Timeout" di Chrome lab 13-16 Nov)

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';
const BASIS = 'https://www.threads.com';
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));
const normal = (s) => (s || '').replace(/[​ ]/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase();

async function muat(page, url) {
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(4000, 6500);
  await tutupCookie(page);
  return { url: page.url(), kode_http: resp ? resp.status() : null,
    teks_halaman: (await page.evaluate(() => document.body.innerText)).slice(0, 2500) };
}

// Klik elemen ber-teks persis (di dalam dialog bila `dalamDialog`). -> teks yang diklik atau null
async function klikTeks(page, daftarTeks, dalamDialog = true) {
  return page.evaluate(([daftar, dlm]) => {
    const akar = dlm ? [...document.querySelectorAll('[role="dialog"]')] : [document.body];
    for (const a of akar.reverse()) {                       // dialog terbaru dulu
      for (const el of a.querySelectorAll('[role="button"], button, [role="menuitem"]')) {
        const t = (el.innerText || '').trim();
        if (daftar.includes(t) && el.getAttribute('aria-disabled') !== 'true') { el.click(); return t; }
      }
    }
    return null;
  }, [daftarTeks, dalamDialog]);
}

// 24 Nov: nicho.thori dan goresanlily satu akun Meta, jadi Chrome ini bisa pindah akun dengan satu ketukan. Sebelum mengetik, akun
// aktif HARUS terbaca di menu kiri dan sama dengan AKUN; tidak terbaca = berhenti (lebih baik tidak terkirim daripada terkirim salah akun).
const AKUN = (process.env.NICHO_AKUN || 'nicho.thori').replace(/^@/, '');
async function pastikanAkun(page) {
  for (let i = 0; i < 3; i += 1) {
    const href = await page.evaluate(() => {
      const a = [...document.querySelectorAll('a[href^="/@"]')].find((x) => /^(Profile|Profil)$/i.test((x.getAttribute('aria-label') || x.innerText || '').trim()));
      return a ? a.getAttribute('href') : null;
    });
    if (href) {
      const aktif = href.split('/')[1].replace(/^@/, '');
      if (aktif !== AKUN) throw new Error('akun aktif di Chrome ' + aktif + ', bukan ' + AKUN + '; tidak memposting');
      return aktif;
    }
    await jeda(1500, 2500);
  }
  throw new Error('akun aktif tidak terbaca di menu; tidak memposting');
}

async function bukaKomposerPost(page) {
  await muat(page, `${BASIS}/`);
  // 18 Nov 13.24: slot post gagal "kotak What's new? tidak ditemukan" (penyebab tak tercatat). Seperti lab_kirim.js: beranda
  // kadang belum selesai dirender -> coba tiap 1 dtk s/d 20 dtk; dialog cookie ditutup lagi bila muncul belakangan.
  let ok = false;
  for (let i = 0; i < 20 && !ok; i++) {
    ok = await page.evaluate(() => {
      const cocok = [...document.querySelectorAll('div, span')].filter((el) =>
        /^(What.s new\?|Apa yang baru\?)$/.test((el.innerText || '').trim()) && el.offsetParent);
      const el = cocok[cocok.length - 1];
      if (!el) return false;
      (el.closest('[role="button"]') || el).click();
      return true;
    });
    if (!ok) {
      if (i === 5 || i === 12) await tutupCookie(page);
      await jeda(900, 1100);
    }
  }
  if (!ok) {
    const awal = (await page.evaluate(() => document.body.innerText)).replace(/\s+/g, ' ').slice(0, 160);
    throw new Error('kotak "What\'s new?" tidak ditemukan di beranda (halaman: ' + awal + ')');
  }
}

// Kutip (quote) = fitur bawaan Threads: post kita membawa post asli (beserta foto/videonya) atas nama pemiliknya.
// Pemilik 10 Nov malam: "jalankan juga quote". Alur: tombol Repost post TS -> menu -> "Quote" -> komposer.
async function bukaKomposerKutip(page, url) {
  await bukaKomposerBalas(page, url, 'Repost');
  await jeda(1200, 2200);
  const diklik = await klikTeks(page, ['Quote', 'Kutip'], false);
  if (!diklik) throw new Error('pilihan Quote tidak muncul di menu Repost');
}

async function bukaKomposerBalas(page, url, tombol = 'Reply') {
  const id = (url.split('/post/')[1] || '').split(/[/?]/)[0];
  await muat(page, url);
  // Post ramai dirender ulang terus: tombol Reply bisa lepas dari DOM di antara 'ketemu' dan 'klik' (9 Nov, 2 kiriman
  // pilihan pemilik gagal di TS yang sama). Klik belum terjadi saat galat itu muncul, jadi aman dicari ulang (maks 3x).
  for (let ke = 0; ; ke++) {
    const h = await page.evaluateHandle(([id, tombol]) => {
      for (const t of document.querySelectorAll('time[datetime]')) {
        let c = t;
        for (let n = 0; n < 12 && c; n++) {
          c = c.parentElement;
          if (c && [...c.querySelectorAll('svg title')].some((x) => x.textContent === 'Like')) break;
        }
        if (!c) continue;
        const milik = [...c.querySelectorAll('a[href*="/post/"]')]
          .some((a) => a.getAttribute('href').split('?')[0].replace(/\/$/, '').endsWith('/post/' + id));
        if (!milik) continue;
        const r = [...c.querySelectorAll('svg title')].find((x) => x.textContent === tombol);
        if (r) return r.closest('[role="button"]') || r.parentElement;
      }
      return null;
    }, [id, tombol]);
    const el = h.asElement();
    if (!el) throw new Error('tombol ' + tombol + ' post TS tidak ditemukan');
    try {
      await el.click({ timeout: 10000 });
      return;
    } catch (e) {
      if (ke >= 2 || !/not attached|detached|not stable|Timeout/i.test(String(e && e.message))) throw e;
      await jeda(1500, 2500);
    }
  }
}

// Kotak tulis di dialog: fokuskan, pastikan fokus benar. -> handle
// Topik (topics): ketik di kotak "Community or topic", pilih saran yang PERSIS sama; tidak ada -> kosongkan, tanpa topik.
async function pasangTopik(page, topik, keluar) {
  const kotak = await page.$('[role="dialog"] input[placeholder*="topic" i]');
  if (!kotak) { keluar.topik_catatan = 'kotak topik tidak ada'; return; }
  await kotak.click();
  await jeda(500, 900);
  await page.keyboard.type(topik, { delay: 40 + Math.random() * 40 });
  await jeda(2000, 3000);
  const dipilih = await page.evaluate((topik) => {
    const opsi = [...document.querySelectorAll('[role="listbox"] [role="option"], [role="option"], [role="menuitem"]')];
    const el = opsi.find((e) => (e.innerText || '').trim().split('\n')[0].toLowerCase() === topik.toLowerCase());
    if (el) { el.click(); return (el.innerText || '').trim().split('\n')[0]; }
    return null;
  }, topik);
  if (!dipilih) {
    await kotak.click({ clickCount: 3 });
    await page.keyboard.press('Backspace');
    keluar.topik_catatan = 'tidak ada saran yang persis: ' + topik;
    return;
  }
  keluar.topik = dipilih;
  await jeda(800, 1300);
}

async function kotakTulis(page) {
  await page.waitForSelector('[role="dialog"] [contenteditable="true"]', { timeout: 15000 });
  await jeda(800, 1500);
  const kotak = (await page.$$('[role="dialog"] [contenteditable="true"]')).pop();
  try {
    await kotak.click({ timeout: 5000 });
  } catch (e) {
    // daftar saran topik bisa menutupi kotak teks -> fokuskan langsung (fokus tetap diperiksa di bawah)
    await kotak.evaluate((el) => el.focus());
  }
  await jeda(400, 900);
  const fokus = await page.evaluate(() => {
    const a = document.activeElement;
    return !!(a && a.isContentEditable && a.closest('[role="dialog"]'));
  });
  if (!fokus) throw new Error('fokus tidak di kotak tulis, batal mengetik');
  return kotak;
}

async function ketik(page, teks) {
  const baris = teks.replace(/\r/g, '').split('\n');
  for (let i = 0; i < baris.length; i++) {
    if (baris[i]) await page.keyboard.type(baris[i], { delay: 25 + Math.random() * 40 });
    if (i < baris.length - 1) { await page.keyboard.press('Shift+Enter'); await jeda(150, 400); }
  }
  await jeda(1200, 2000);
}

async function buang(page, keluar) {
  await page.keyboard.press('Escape');
  await jeda(1200, 2000);
  const k = await klikTeks(page, ['Discard', 'Buang', "Don't save", 'Jangan simpan']);
  keluar.dibuang = k || 'escape';
  await jeda(1000, 1800);
  keluar.dialog_sisa = await page.evaluate(() => document.querySelectorAll('[role="dialog"] [contenteditable="true"]').length);
}

async function main() {
  const [mode, ...sisa] = process.argv.slice(2);
  // --gambar <berkas> (boleh berulang, maks 4): foto yang dilampirkan ke post (pemilik 19 Nov: foto GTA VI di kantor)
  const arg = [];
  const gambar = [];
  for (let i = 0; i < sisa.length; i++) {
    if (sisa[i] === '--gambar') gambar.push(sisa[++i]);
    else arg.push(sisa[i]);
  }
  const keluar = { mode, halaman: [] };
  const browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
  const page = await browser.contexts()[0].newPage();
  try {
    const kutip = mode === 'kutip' || mode === 'uji-kutip';
    const balas = mode === 'balas' || mode === 'uji-balas' || kutip;      // kutip memakai argumen yang sama: <url> <berkas>
    const uji = mode.startsWith('uji-');
    if (!['post', 'uji-post', 'balas', 'uji-balas', 'kutip', 'uji-kutip'].includes(mode)) throw new Error('mode tidak dikenal: ' + mode);
    const url = balas ? arg[0] : null;
    const teks = fs.readFileSync(balas ? arg[1] : arg[0], 'utf8').trim();
    if (!teks) throw new Error('teks kosong');
    if (kutip) await bukaKomposerKutip(page, url);
    else if (balas) await bukaKomposerBalas(page, url); else await bukaKomposerPost(page);
    if (!balas && arg[1]) {
      await page.waitForSelector('[role="dialog"] [contenteditable="true"]', { timeout: 15000 });
      await jeda(800, 1300);
      await pasangTopik(page, arg[1], keluar);
    }
    keluar.halaman.push({ url: page.url(), kode_http: 200,
      teks_halaman: (await page.evaluate(() => document.body.innerText)).slice(0, 2500) });
    keluar.akun_aktif = await pastikanAkun(page);
    const kotak = await kotakTulis(page);
    await ketik(page, teks);
    if (gambar.length) await pasangGambar(page, gambar, keluar);
    keluar.isi_kotak = await kotak.evaluate((el) => el.innerText);
    keluar.isi_cocok = normal(keluar.isi_kotak) === normal(teks);
    keluar.tombol = await page.evaluate(() => [...document.querySelectorAll('[role="dialog"] [role="button"], [role="dialog"] button')]
      .map((b) => (b.innerText || '').trim()).filter((t) => t && t.length < 30));
    if (uji || !keluar.isi_cocok) {
      if (!keluar.isi_cocok && !uji) keluar.galat = 'isi kotak tidak sama dengan teks, batal memposting';
      await buang(page, keluar);
      return selesai(keluar);
    }
    const diklik = await klikTeks(page, ['Post', 'Posting', 'Kirim']);
    if (!diklik) throw new Error('tombol Post tidak ditemukan/aktif');
    keluar.diklik = diklik;
    await jeda(5000, 8000);
    const sisa = await page.evaluate(() => document.querySelectorAll('[role="dialog"] [contenteditable="true"]').length);
    const teksAkhir = await page.evaluate(() => document.body.innerText);
    keluar.halaman.push({ url: page.url(), kode_http: 200, teks_halaman: teksAkhir.slice(0, 2500) });
    keluar.toast = (teksAkhir.match(/[^\n]*(Posted|Diposting|Terkirim)[^\n]*/i) || [])[0] || null;
    keluar.terkirim = sisa === 0;
    if (!keluar.terkirim) keluar.galat = 'dialog masih terbuka setelah klik Post';
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    await page.close().catch(() => {});
    await browser.close().catch(() => {});
  }
  selesai(keluar);
}

let tercetak = false;
function selesai(keluar) {
  if (tercetak) return;
  tercetak = true;
  process.stdout.write(JSON.stringify(keluar) + '\n');
}

main();
