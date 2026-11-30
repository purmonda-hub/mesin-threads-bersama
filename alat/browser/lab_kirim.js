// Pengirim Threads LAB affiliate (akun `sintenasmanee_`, Chrome lab CDP 127.0.0.1:9224): post utama (dengan topik) dan
// balasan (balas sendiri / nimbrung, boleh berisi link rakitan). Dipanggil dari alat/lab/kirim.py, yang lebih dulu mengecek
// mesin penunggu lab, jam aktif, batas harian, jeda, dan keabsahan link. Perilaku dasar disalin dari kirim.js (mesin nicho,
// tidak diubah). Teks dibaca dari berkas UTF-8.
//
//   node alat/browser/lab_kirim.js uji-post <berkas> --topik <teks> [--topik-opsional]   ketik lalu BUANG (tidak memposting)
//   node alat/browser/lab_kirim.js post <berkas> --topik <teks> [--topik-opsional]
//   node alat/browser/lab_kirim.js uji-balas <url> <berkas>
//   node alat/browser/lab_kirim.js balas <url> <berkas>
//
// Topik (hasil eksplorasi 8 Nov, UI bahasa Inggris): dialog "New thread" punya input[placeholder="Community or topic"].
// Topik dipasang SEBELUM isi diketik: klik input, ketik pelan, tunggu ±2,5 dtk, klik saran yang innerText-nya SAMA PERSIS
// (abaikan huruf besar/kecil & spasi tepi; saran bisa di luar dialog), lalu cek dialog memuat topik di baris nama akun.
// Tidak ada saran yang sama persis -> galat 'topik tidak ada di saran', tidak memposting (kecuali --topik-opsional).
//
// Pengaman: mengetik hanya bila fokus ada di kotak tulis di dalam dialog; isi kotak dibandingkan dengan teks sebelum menekan
// Post (URL boleh tampil dipendekkan: cocok hanya bila teks non-URL sama DAN tiap URL asli muncul utuh atau awalannya
// >= 25 karakter muncul). Yang boleh diklik HANYA: tombol Reply post target, "Post", "Discard"/"Don't save", saran topik
// (plus kotak "What's new?" pembuka komposer, kolom topik, dan kotak tulis, seperti kirim.js).
// Sesudah Post: buka profil akun (tab /replies untuk balasan), cari post/balasan terbaru milik akun yang teksnya cocok
// (40 karakter awal) -> url_hasil; tidak ketemu -> null (kiriman TIDAK diulang).
const fs = require('fs');
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9224';
const AKUN = (process.env.LAB_AKUN || 'sintenasmanee_').replace(/^@/, '');
const BASIS = 'https://www.threads.com';
const MIN_AWALAN_URL = 25;
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));
const normal = (s) => (s || '').replace(/[​ ]/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase();
const POLA_URL = /https?:\/\/[^\s<>"']+/gi;
// URL seperti yang mungkin ditampilkan Threads (tanpa skema, terpotong dengan elipsis)
const POLA_URL_TAMPIL = /(?:https?:\/\/)?(?:[\w-]+\.)+[a-z]{2,}(?:\/[^\s]*)?(?:…|\.\.\.)?/gi;

// Dialog persetujuan cookie Threads ("Allow the use of cookies from Threads by Instagram on this browser?"). 13-16 Nov: dialog
// ini kadang muncul saat halaman dimuat dan menutupi seluruh halaman; 9 kiriman lab gagal "Timeout" karenanya (terbukti dari
// catatan penutup tombol Reply). Di sini dipilih "Decline optional cookies" (pilihan paling sempit: tidak menyetujui apa pun
// di luar cookie wajib). Tombol itu tidak ketemu -> galat jelas berisi teks tombol yang ada (tidak menebak tombol lain).
const POLA_COOKIE = /cookies from Threads|cookie dari Threads|use cookies and similar|menggunakan cookie/i;
const POLA_TOLAK_COOKIE = /^(decline optional cookies|only allow essential cookies|tolak cookie opsional|hanya izinkan cookie (yang )?(penting|esensial))$/i;

async function tutupCookie(page) {
  const h = await page.evaluate(([polaCookie, polaTolak]) => {
    const rc = new RegExp(polaCookie, 'i');
    const rt = new RegExp(polaTolak, 'i');
    // wadah terkecil yang memuat teks cookie DAN tombol tolak (16 Nov: wadah terkecil biasa hanya berisi tombol "Learn more")
    const semua = [...document.querySelectorAll('[role="dialog"], div')].filter((e) => rc.test(e.innerText || ''));
    if (!semua.length) return { ada: false };
    const punyaTolak = (e) => [...e.querySelectorAll('[role="button"], button')].some((b) => rt.test((b.innerText || '').trim()));
    const wadah = semua.filter(punyaTolak).sort((a, b) => (a.innerText || '').length - (b.innerText || '').length)[0];
    if (!wadah) {
      const besar = semua.sort((a, b) => (b.innerText || '').length - (a.innerText || '').length)[0];
      const teks = [...besar.querySelectorAll('[role="button"], button')].map((b) => (b.innerText || '').trim()).filter(Boolean);
      return { ada: true, diklik: null, tombol: [...new Set(teks)].slice(0, 10) };
    }
    const tolak = [...wadah.querySelectorAll('[role="button"], button')].find((b) => rt.test((b.innerText || '').trim()));
    tolak.click();
    return { ada: true, diklik: (tolak.innerText || '').trim() };
  }, [POLA_COOKIE.source, POLA_TOLAK_COOKIE.source]).catch(() => ({ ada: false }));
  if (!h.ada) return null;
  if (!h.diklik) throw new Error('dialog cookie Threads menutupi halaman dan tombol tolaknya tidak dikenali: ' + h.tombol.join(' | '));
  await jeda(1500, 2500);
  return 'dialog cookie: ' + h.diklik;
}

async function muat(page, url) {
  if (!url.startsWith(BASIS + '/')) throw new Error('DITOLAK: hanya boleh membuka ' + BASIS);
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(4000, 6500);
  const cookie = await tutupCookie(page);
  return { url: page.url(), kode_http: resp ? resp.status() : null, cookie,
    teks_halaman: (await page.evaluate(() => document.body.innerText)).slice(0, 2500) };
}

// Isi kotak vs teks. Persis (setelah normalisasi) = cocok. Bila beda dan teks memuat URL: teks non-URL harus sama dan tiap
// URL asli muncul utuh atau awalannya (>= MIN_AWALAN_URL karakter) muncul di isi kotak. Selain itu tidak cocok (batal).
function cocokIsi(isi, teks) {
  if (normal(isi) === normal(teks)) return true;
  const urls = teks.match(POLA_URL) || [];
  if (!urls.length) return false;
  const tanpaUrl = (s) => normal(s.replace(POLA_URL, ' ').replace(POLA_URL_TAMPIL, ' '));
  if (tanpaUrl(isi) !== tanpaUrl(teks)) return false;
  const isiMentah = (isi || '').replace(/[​ ]/g, ' ');
  return urls.every((u) => {
    if (isiMentah.includes(u)) return true;
    for (let n = u.length - 1; n >= MIN_AWALAN_URL; n--) if (isiMentah.includes(u.slice(0, n))) return true;
    return false;
  });
}

// Klik tombol ber-teks persis di dalam dialog (dialog terbaru dulu). -> teks yang diklik atau null
async function klikTeks(page, daftarTeks) {
  return page.evaluate((daftar) => {
    for (const a of [...document.querySelectorAll('[role="dialog"]')].reverse()) {
      for (const el of a.querySelectorAll('[role="button"], button')) {
        const t = (el.innerText || '').trim();
        if (daftar.includes(t) && el.getAttribute('aria-disabled') !== 'true') { el.click(); return t; }
      }
    }
    return null;
  }, daftarTeks);
}

async function bukaKomposerPost(page) {
  await muat(page, `${BASIS}/`);
  // 8 Nov 15.45: beranda kadang belum selesai dirender saat dicek sekali -> post gagal. Coba tiap 1 dtk s/d 20 dtk.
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
    if (!ok) await jeda(900, 1100);
  }
  if (!ok) throw new Error('kotak "What\'s new?" tidak ditemukan di beranda');
}

// Elemen yang menutupi titik tengah `el` (bukti saat klik dicegat). -> '' (tidak tertutup) atau ringkasan rantai elemennya.
async function penutup(el) {
  return el.evaluate((t) => {
    const b = t.getBoundingClientRect();
    const atas = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    if (!atas || t.contains(atas)) return '';
    const jalur = [];
    for (let e = atas; e && e !== document.body && jalur.length < 5; e = e.parentElement) {
      const teks = (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 40);
      jalur.push(e.tagName.toLowerCase() + (e.getAttribute('role') ? '[' + e.getAttribute('role') + ']' : '')
        + (e.getAttribute('aria-label') ? '{' + e.getAttribute('aria-label').slice(0, 30) + '}' : '') + (teks ? ' "' + teks + '"' : ''));
    }
    return jalur.join(' < ');
  }).catch(() => '');
}

async function bukaKomposerBalas(page, url, keluar) {
  const id = (url.split('/post/')[1] || '').split(/[/?]/)[0];
  keluar.halaman.push(await muat(page, url));          // ikut diperiksa penunggu (login hilang / pembatasan) walau klik gagal
  // Post ramai dirender ulang terus: tombol Reply bisa lepas dari DOM di antara 'ketemu' dan 'klik' (9 Nov, 2 kiriman
  // pilihan pemilik gagal di TS yang sama). Klik belum terjadi saat galat itu muncul, jadi aman dicari ulang (maks 3x).
  for (let ke = 0; ; ke++) {
    const h = await page.evaluateHandle((id) => {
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
        const r = [...c.querySelectorAll('svg title')].find((x) => x.textContent === 'Reply');
        if (r) return r.closest('[role="button"]') || r.parentElement;
      }
      return null;
    }, id);
    const el = h.asElement();
    if (!el) throw new Error('tombol Reply post target tidak ditemukan');
    try {
      await el.click({ timeout: 10000 });
      return;
    } catch (e) {
      if (!/not attached|detached|not stable|Timeout/i.test(String(e && e.message))) throw e;
      // 12-13 Nov: 3 nimbrung gagal "Timeout 10000ms" padahal tombol terlihat & stabil: ada elemen lain di atas tombol
      // (pesan Playwright terpotong, penutupnya tidak pernah tercatat). Sekarang penutupnya dicatat, lapisan sementara
      // ditutup (Escape, penunjuk dipindah), dan pada percobaan terakhir tombol Reply post target diklik langsung lewat
      // DOM. Dialog yang tidak mau tutup = berhenti dengan pesan jelas (jangan pernah mengetik di dialog yang salah).
      const tutup = await penutup(el);
      if (tutup) keluar.catatan_klik = 'tombol Reply tertutup: ' + tutup.slice(0, 220);
      if (ke >= 2) {
        if (/\[(dialog|alertdialog)\]/.test(tutup)) throw new Error('tombol Reply tertutup dialog yang tidak bisa ditutup: ' + tutup.slice(0, 200));
        if (!tutup) throw e;
        await el.evaluate((t) => t.click());
        keluar.catatan_klik += ' -> diklik lewat DOM';
        return;
      }
      await page.keyboard.press('Escape').catch(() => {});
      await page.mouse.move(4, 4).catch(() => {});
      await jeda(1500, 2500);
    }
  }
}

async function tungguDialog(page) {
  await page.waitForSelector('[role="dialog"] [contenteditable="true"]', { timeout: 15000 });
  await jeda(800, 1500);
}

// Kotak tulis di dialog: fokuskan, pastikan fokus benar (sama seperti kirim.js). -> handle
async function kotakTulis(page) {
  await tungguDialog(page);
  const kotak = (await page.$$('[role="dialog"] [contenteditable="true"]')).pop();
  await kotak.click();
  await jeda(400, 900);
  const fokus = await page.evaluate(() => {
    const a = document.activeElement;
    return !!(a && a.isContentEditable && a.closest('[role="dialog"]'));
  });
  if (!fokus) throw new Error('fokus tidak di kotak tulis, batal mengetik');
  return kotak;
}

// URL DISISIPKAN SEKALIGUS (seperti menempel), tidak diketik huruf demi huruf. 11 Nov: Insights 10 dari 10 kiriman ber-link
// memuat tautan kedua `s.shopee.co` (alamat yang tidak ada), dan 3 dari 3 klik jatuh ke sana: saat URL diketik per huruf,
// komposer sudah memasang kartu tautan begitu "https://s.shopee.co" terbentuk, sebelum ".id/an_redir..." selesai.
// LAB_KETIK_URL_LAMA=1 mengembalikan cara lama (hanya untuk membandingkan di mode uji).
async function ketik(page, teks) {
  const baris = teks.replace(/\r/g, '').split('\n');
  let adaUrl = false;
  for (let i = 0; i < baris.length; i++) {
    for (const bagian of baris[i].split(/(https?:\/\/\S+)/)) {
      if (!bagian) continue;
      if (/^https?:\/\//.test(bagian) && !process.env.LAB_KETIK_URL_LAMA) {
        adaUrl = true;
        await jeda(300, 700);
        await page.keyboard.insertText(bagian);
        await jeda(600, 1200);
      } else {
        await page.keyboard.type(bagian, { delay: 25 + Math.random() * 40 });
      }
    }
    if (i < baris.length - 1) { await page.keyboard.press('Shift+Enter'); await jeda(150, 400); }
  }
  await jeda(adaUrl ? 3500 : 1200, adaUrl ? 5000 : 2000);       // beri waktu kartu tautan muncul supaya bisa diperiksa
}

// Teks pendek berbentuk nama domain di dalam dialog tetapi DI LUAR kotak tulis = kartu tautan yang dipasang komposer.
async function kartuTautan(page) {
  return page.evaluate(() => {
    const d = [...document.querySelectorAll('[role="dialog"]')].pop();
    if (!d) return [];
    const ed = [...d.querySelectorAll('[contenteditable="true"]')];
    const hasil = new Set();
    for (const el of d.querySelectorAll('span, div, a')) {
      if (el.children.length || ed.some((e) => e.contains(el))) continue;
      const t = (el.innerText || '').trim().toLowerCase();
      if (/^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(t) && t.length < 80) hasil.add(t);
    }
    return [...hasil];
  });
}

// Kartu yang domainnya potongan dari host link di teks (mis. s.shopee.co untuk s.shopee.co.id) -> daftar yang salah.
function kartuTerpotong(kartu, teks) {
  const host = (teks.match(/https?:\/\/[^\s/]+/g) || []).map((u) => u.replace(/^https?:\/\//, '').toLowerCase());
  return kartu.filter((k) => host.some((h) => h !== k && h.startsWith(k + '.')));
}

// Pasang topik di dialog New thread. -> true (terpasang) | false (opsional & tidak ada saran). Galat -> throw.
async function pasangTopik(page, topik, opsional, keluar) {
  const SELEKTOR = '[role="dialog"] input[placeholder="Community or topic"], [role="dialog"] input[placeholder="Komunitas atau topik"]';
  const kolom = (await page.$$(SELEKTOR)).pop();
  if (!kolom) {
    if (opsional) { keluar.topik_catatan = 'kolom topik tidak ditemukan, lanjut tanpa topik (--topik-opsional)'; return false; }
    throw new Error('kolom topik tidak ditemukan di dialog');
  }
  await kolom.click();
  await jeda(500, 900);
  await page.keyboard.type(topik, { delay: 90 + Math.random() * 80 });
  await jeda(2300, 2900);
  const saran = await page.evaluate((t) => {
    const mau = t.trim().toLowerCase();
    const terlihat = (el) => { const r = el.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0)) return false;
      const atas = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);   // tidak tertutup lapisan dialog
      return !!atas && (atas === el || el.contains(atas)); };
    const sama = [...document.querySelectorAll('body *')].filter((el) => el.tagName !== 'INPUT'
      && (el.innerText || '').trim().toLowerCase() === mau && terlihat(el));
    return sama.map((el) => (el.innerText || '').trim()).slice(0, 5);
  }, topik);
  keluar.topik_saran_sama = saran;
  if (!saran.length) {
    if (!opsional) throw new Error('topik tidak ada di saran');
    await kolom.click({ clickCount: 3 });
    await page.keyboard.press('Backspace');
    await jeda(500, 900);
    keluar.topik_catatan = 'topik tidak ada di saran, lanjut tanpa topik (--topik-opsional)';
    return false;
  }
  // elemen saran: utamakan yang ber-role option/button/menuitem; selain itu elemen terdalam yang teksnya sama persis
  const h = await page.evaluateHandle((t) => {
    const mau = t.trim().toLowerCase();
    const terlihat = (el) => { const r = el.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0)) return false;
      const atas = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);   // tidak tertutup lapisan dialog
      return !!atas && (atas === el || el.contains(atas)); };
    const sama = [...document.querySelectorAll('body *')].filter((el) => el.tagName !== 'INPUT'
      && (el.innerText || '').trim().toLowerCase() === mau && terlihat(el));
    const peran = sama.find((el) => /^(option|button|menuitem)$/.test(el.getAttribute('role') || ''));
    if (peran) return peran;
    return sama.find((el) => ![...el.querySelectorAll('*')].some((c) => sama.includes(c))) || null;
  }, topik);
  const el = h.asElement();
  if (!el) throw new Error('topik tidak ada di saran');
  await el.click();
  await jeda(1000, 1600);
  // Uji 8 Nov 13.1x: topik terpilih tampil sebagai NILAI input "Community or topic" (bukan innerText dialog) dan daftar
  // saran (li[role=option]) tertutup.
  const terpasang = await page.evaluate(([t, sel]) => {
    const mau = t.trim().toLowerCase();
    const kolom = [...document.querySelectorAll(sel)].pop();
    const nilai = ((kolom && kolom.value) || '').trim().toLowerCase();
    const saranTerbuka = [...document.querySelectorAll('[role="option"]')].some((o) => o.getBoundingClientRect().height > 0);
    return nilai === mau && !saranTerbuka;
  }, [topik, SELEKTOR]);
  if (!terpasang) throw new Error('topik diklik tetapi tidak terlihat di baris nama akun, batal');
  return true;
}

async function buang(page, keluar) {
  await page.keyboard.press('Escape');
  await jeda(1200, 2000);
  const k = await klikTeks(page, ['Discard', "Don't save"]);
  keluar.dibuang = k || 'escape';
  await jeda(1000, 1800);
  keluar.dialog_sisa = await page.evaluate(() => document.querySelectorAll('[role="dialog"] [contenteditable="true"]').length);
}

// Sesudah Post: cari URL post/balasan milik AKUN terbaru yang teksnya memuat 40 karakter awal teks (tanpa URL).
async function cariUrlHasil(page, teks, balas, mulai, keluar) {
  await jeda(4000, 7000);
  keluar.halaman.push(await muat(page, `${BASIS}/@${AKUN}${balas ? '/replies' : ''}`));
  const awal = normal(teks.replace(POLA_URL, ' ')).slice(0, 40).trim();
  if (!awal) return null;
  return page.evaluate(([akun, awal, mulai]) => {
    const norm = (s) => (s || '').replace(/[​ ]/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase();
    for (const t of document.querySelectorAll('time[datetime]')) {
      if (Date.parse(t.getAttribute('datetime')) < mulai - 5 * 60 * 1000) continue;
      let c = t;
      for (let n = 0; n < 12 && c; n++) {
        c = c.parentElement;
        if (c && [...c.querySelectorAll('svg title')].some((x) => x.textContent === 'Like')) break;
      }
      if (!c) continue;
      const href = [...c.querySelectorAll('a[href*="/post/"]')].map((a) => a.getAttribute('href').split('?')[0])
        .find((x) => x.startsWith('/@' + akun + '/post/') && !/\/media$/.test(x));
      if (!href) continue;
      if (!norm(c.innerText).includes(awal)) continue;
      return 'https://www.threads.com' + href.replace(/\/$/, '');
    }
    return null;
  }, [AKUN, awal, mulai]);
}

function urai(argv) {
  const [mode, ...sisa] = argv;
  const pos = [];
  const opsi = { topik: null, topikOpsional: false, gambar: [] };
  for (let i = 0; i < sisa.length; i++) {
    if (sisa[i] === '--topik') opsi.topik = sisa[++i] || null;
    else if (sisa[i] === '--topik-opsional') opsi.topikOpsional = true;
    else if (sisa[i] === '--gambar') opsi.gambar.push(sisa[++i]);
    else pos.push(sisa[i]);
  }
  return { mode, pos, ...opsi };
}

// Lampirkan gambar (foto asli produk / ilustrasi) lewat input berkas komposer. Tidak mengklik tombol apa pun: berkas
// diberikan langsung ke input[type=file] di dalam dialog. -> jumlah pratinjau yang muncul di dialog.
async function pasangGambar(page, daftar, keluar) {
  const berkas = daftar.filter((j) => j && fs.existsSync(j)).slice(0, 4);
  if (berkas.length !== daftar.length) throw new Error('berkas gambar tidak ada: ' + daftar.join(', ').slice(0, 160));
  const sebelum = await page.evaluate(() => document.querySelectorAll('[role="dialog"] img, [role="dialog"] video').length);
  const masukan = page.locator('[role="dialog"] input[type="file"]').first();
  if ((await masukan.count()) === 0) throw new Error('input berkas tidak ada di komposer');
  await masukan.setInputFiles(berkas);
  for (let i = 0; i < 20; i++) {
    await jeda(900, 1300);
    const kini = await page.evaluate(() => document.querySelectorAll('[role="dialog"] img, [role="dialog"] video').length);
    if (kini - sebelum >= berkas.length) { keluar.gambar_terpasang = kini - sebelum; return keluar.gambar_terpasang; }
  }
  throw new Error('pratinjau gambar tidak muncul di komposer');
}

async function main() {
  const { mode, pos, topik, topikOpsional, gambar } = urai(process.argv.slice(2));
  const keluar = { mode, akun: AKUN, halaman: [] };
  let browser;
  let page;
  let komposerTerbuka = false;
  const mulai = Date.now();
  try {
    if (!['post', 'uji-post', 'balas', 'uji-balas'].includes(mode)) throw new Error('mode tidak dikenal: ' + mode);
    const balas = mode === 'balas' || mode === 'uji-balas';
    const uji = mode.startsWith('uji-');
    const url = balas ? pos[0] : null;
    if (balas && !/^https:\/\/www\.threads\.(com|net)\/@[\w.]+\/post\/[\w-]+/.test(url || '')) throw new Error('URL target tidak sah');
    const teks = fs.readFileSync(balas ? pos[1] : pos[0], 'utf8').replace(/\r/g, '').trim();
    if (!teks) throw new Error('teks kosong');
    if (!balas && !topik && !topikOpsional) throw new Error('post wajib --topik');
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    page = await browser.contexts()[0].newPage();
    if (balas) await bukaKomposerBalas(page, url, keluar); else await bukaKomposerPost(page);
    komposerTerbuka = true;
    await tungguDialog(page);
    keluar.halaman.push({ url: page.url(), kode_http: 200,
      teks_halaman: (await page.evaluate(() => document.body.innerText)).slice(0, 2500) });
    if (!balas) keluar.topik_terpasang = topik ? await pasangTopik(page, topik, topikOpsional, keluar) : false;
    const kotak = await kotakTulis(page);
    // kartu yang sudah ada sebelum mengetik = milik post yang dibalas (dialog balasan menampilkannya), bukan milik kita
    const kartuAwal = await kartuTautan(page);
    await ketik(page, teks);
    if (gambar.length) await pasangGambar(page, gambar, keluar);
    keluar.isi_kotak = await kotak.evaluate((el) => el.innerText);
    keluar.isi_cocok = cocokIsi(keluar.isi_kotak, teks);
    keluar.kartu_tautan = (await kartuTautan(page)).filter((k) => !kartuAwal.includes(k));
    keluar.kartu_terpotong = kartuTerpotong(keluar.kartu_tautan, teks);
    keluar.tombol = await page.evaluate(() => [...document.querySelectorAll('[role="dialog"] [role="button"], [role="dialog"] button')]
      .map((b) => (b.innerText || '').trim()).filter((t) => t && t.length < 30));
    if (uji || !keluar.isi_cocok || keluar.kartu_terpotong.length) {
      if (!keluar.isi_cocok && !uji) keluar.galat = 'isi kotak tidak sama dengan teks, batal memposting';
      else if (keluar.kartu_terpotong.length && !uji) {
        keluar.galat = 'kartu tautan terpotong (' + keluar.kartu_terpotong.join(', ') + '), batal memposting';
      }
      await buang(page, keluar);
      komposerTerbuka = false;
      return;
    }
    const diklik = await klikTeks(page, ['Post']);
    if (!diklik) throw new Error('tombol Post tidak ditemukan/aktif');
    keluar.diklik = diklik;
    await jeda(5000, 8000);
    const sisa = await page.evaluate(() => document.querySelectorAll('[role="dialog"] [contenteditable="true"]').length);
    const teksAkhir = await page.evaluate(() => document.body.innerText);
    keluar.halaman.push({ url: page.url(), kode_http: 200, teks_halaman: teksAkhir.slice(0, 2500) });
    keluar.toast = (teksAkhir.match(/[^\n]*(Posted|Diposting|Terkirim)[^\n]*/i) || [])[0] || null;
    keluar.terkirim = sisa === 0;
    komposerTerbuka = false;          // sesudah klik Post: jangan pernah membuang (bisa jadi sudah terkirim)
    if (!keluar.terkirim) { keluar.galat = 'dialog masih terbuka setelah klik Post'; return; }
    keluar.url_hasil = null;
    try {
      keluar.url_hasil = await cariUrlHasil(page, teks, balas, mulai, keluar);
    } catch (e) {
      keluar.galat_url = 'cari url_hasil gagal: ' + String(e && e.message ? e.message : e).slice(0, 200);
    }
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
    if (page && komposerTerbuka) await buang(page, keluar).catch(() => {});
  } finally {
    if (page) await page.close().catch(() => {});
    if (browser) await browser.close().catch(() => {});
    process.stdout.write(JSON.stringify(keluar) + '\n');
  }
}

if (require.main === module) main();
module.exports = { cocokIsi, normal, kartuTerpotong, tutupCookie, pasangGambar };
