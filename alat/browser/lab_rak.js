// Pembaca Penawaran Produk Shopee Affiliate untuk rak produk lab (akun affiliate `arbaniannas`, Chrome lab CDP 127.0.0.1).
// Dipanggil dari alat/lab/rak.py (`rak isi`), yang mengecek mesin penunggu lab lebih dulu dan menilai tiap halaman.
//
// Perintah pemilik 8 Nov 2026: "kamu ga bisa klik sendiri?", "nah bisa cari sendiri produk2 nya kan? next kalo butuh
// captcha bisa kusambung lewat terminus hp". Izin di CLAUDE.md (diubah pemilik 8 Nov ±15.5x): mesin lab boleh membuka
// halaman Penawaran Produk affiliate.shopee.co.id untuk MEMBACA fakta & link produk, pelan dan sedikit per jalan.
//
//   node alat/browser/lab_rak.js cari <kata kunci> [--urut terlaris|komisi] [--maks N]   daftar Penawaran Produk
//   node alat/browser/lab_rak.js detail <item_id> [<item_id> ...]                          halaman detail (maks 8)
//
// Keluaran: satu baris JSON ke stdout {mode, halaman:[{url,kode_http,teks_halaman}], kartu|produk, galat?}.
// CAPTCHA/verifikasi: {mode, captcha: true, url, halaman} lalu BERHENTI (tidak ada halaman lain yang dibuka).
//
// LARANGAN KERAS:
// - Hanya page.goto ke https://affiliate.shopee.co.id/offer/product_offer (daftar & detail). TIDAK membuka shopee.co.id
//   (pencarian shopee.co.id langsung CAPTCHA, uji 8 Nov 09.55), tidak membuka/me-request tautan produk mana pun:
//   url_produk dari tombol "Lihat Produk" hanya dibaca sebagai TEKS atribut href.
// - Tidak menekan "Buat Link", "Lihat Produk", "Sampel Gratis", atau tombol/tautan lain. Satu-satunya klik yang boleh:
//   kotak cari (untuk fokus) dan tombol urutan yang teksnya PERSIS "Terlaris" / "Komisi (%)".
// - Tidak mengisi form apa pun selain kotak cari "Cari Produk dengan Komisi Ekstra" (ketik kata kunci lalu Enter).
// - Begitu URL atau teks halaman berisi captcha/verify/verifikasi: berhenti, keluaran {"captcha": true, url}. CAPTCHA
//   TIDAK PERNAH diselesaikan mesin; pemilik yang menyelesaikannya lewat noVNC.
// - Jeda acak 6–11 dtk antar halaman. Selalu buka tab baru sendiri lalu tutup; tab yang dipakai pemilik tidak disentuh.
//
// Struktur halaman (dipetakan Claude 8 Nov 15.4x–15.5x): kartu = div.AffiliateItemCard > a[href="/offer/product_offer/
// <item_id>?trace=..."], teks kartu berurutan: nama, ("Sampel Gratis"), "Rp61.158", "5RB+ terjual", "Komisi hingga 10%",
// "Buat Link"; toko Mall = elemen berkelas "ItemCardFlag--mall". Detail: a[href] ke https://shopee.co.id/product/<shop>/
// <item> ("Lihat Produk"), rating baris sendiri "4.9", tabel komisi baris "Media Sosial\t10% (Rp6.116)\t1,5% (Rp917)\tRp7.033".
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9224';
const BASIS = 'https://affiliate.shopee.co.id';
const DAFTAR = `${BASIS}/offer/product_offer`;
const MAKS_DETAIL = 8;
const MAKS_KARTU = 40;
const URUTAN = { terlaris: 'Terlaris', komisi: 'Komisi (%)' };
const PLACEHOLDER_CARI = 'Cari Produk dengan Komisi Ekstra';
// URL: Shopee mengalihkan ke /verify/captcha (uji 8 Nov 09.55). Teks: hanya frasa tantangan, bukan kata "verifikasi" biasa
// (dashboard memuat teks verifikasi pembayaran/pajak -> dulu bisa menghentikan seluruh mesin lab tanpa alasan).
const POLA_CAPTCHA_URL = /captcha|\/verify\b/i;
const POLA_CAPTCHA_TEKS = /captcha|verifikasi keamanan|pemeriksaan keamanan|security check|slide to verify|geser (untuk|ke kanan)|drag the slider/i;
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));

class Captcha extends Error {
  constructor(url) { super('captcha/verifikasi di ' + url); this.url = url; }
}

async function teksHalaman(page) {
  return (await page.evaluate(() => (document.body ? document.body.innerText : ''))).slice(0, 2500);
}

// Pemilik sedang menonton lewat noVNC (env LAB_RAK_TUNGGU_CAPTCHA = detik, hanya dipasang saat jalan manual bersama
// pemilik, 10 Nov "nanti kalau ada captcha bisa kujalankan"): tab CAPTCHA DIBIARKAN terbuka dan mesin menunggu pemilik
// menyelesaikannya sendiri. Mesin tidak menyentuh halaman itu sama sekali; ia hanya melihat alamatnya berubah.
// Tanpa env itu (timer otomatis): perilaku lama, langsung berhenti.
const TUNGGU_CAPTCHA = Math.min(parseInt(process.env.LAB_RAK_TUNGGU_CAPTCHA || '0', 10) || 0, 420);

async function tungguPemilik(page, keluar) {
  if (TUNGGU_CAPTCHA <= 0 || (keluar.captcha_ditunggu || 0) >= 3) return false;
  keluar.captcha_ditunggu = (keluar.captcha_ditunggu || 0) + 1;
  const batas = Date.now() + TUNGGU_CAPTCHA * 1000;
  while (Date.now() < batas) {
    await new Promise((r) => setTimeout(r, 3000));
    if (!POLA_CAPTCHA_URL.test(page.url())) { await jeda(6000, 9000); return true; }
  }
  return false;
}

// Nilai halaman saat ini; CAPTCHA/verifikasi -> lempar Captcha (berhenti total), kecuali pemilik menyelesaikannya (lihat atas).
async function catat(page, keluar, resp) {
  let h = { url: page.url(), kode_http: resp ? resp.status() : null, teks_halaman: await teksHalaman(page) };
  if ((POLA_CAPTCHA_URL.test(h.url) || POLA_CAPTCHA_TEKS.test(h.teks_halaman)) && (await tungguPemilik(page, keluar))) {
    h = { url: page.url(), kode_http: null, teks_halaman: await teksHalaman(page) };
  }
  keluar.halaman.push(h);
  if (POLA_CAPTCHA_URL.test(h.url) || POLA_CAPTCHA_TEKS.test(h.teks_halaman)) throw new Captcha(h.url);
  return h;
}

// Satu-satunya jalan membuka halaman: hanya daftar/detail Penawaran Produk.
async function muat(page, url, keluar) {
  if (!(url === DAFTAR || url.startsWith(DAFTAR + '/'))) {
    throw new Error('DITOLAK: hanya boleh membuka ' + DAFTAR + ' (diminta ' + url.slice(0, 120) + ')');
  }
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(4000, 6500);
  return catat(page, keluar, resp);
}

// Dijalankan di dalam halaman daftar: kartu produk yang tampil.
function bacaKartu(maks) {
  const LABEL = new Set(['Sampel Gratis', 'Buat Link', 'Mall', 'Shopee Mall', 'Star', 'Star+', 'Star Plus']);
  const hasil = [];
  const sudah = new Set();
  for (const c of document.querySelectorAll('div.AffiliateItemCard')) {
    const a = c.querySelector('a[href*="/offer/product_offer/"]');
    const m = a && (a.getAttribute('href') || '').match(/\/offer\/product_offer\/(\d+)/);
    if (!m || sudah.has(m[1])) continue;
    sudah.add(m[1]);
    const baris = c.innerText.split('\n').map((s) => s.trim()).filter(Boolean);
    const cari = (re) => baris.find((s) => re.test(s)) || null;
    hasil.push({
      item_id: m[1],
      nama: baris.find((s) => !LABEL.has(s) && !/^Rp|terjual|^Komisi/i.test(s)) || null,
      harga_teks: cari(/^Rp\s?[\d.]/),
      terjual_teks: cari(/terjual/i),
      komisi_teks: cari(/^Komisi/i),
      mall: !!c.querySelector('[class*="ItemCardFlag--mall"]'),
      sampel_gratis: baris.includes('Sampel Gratis'),
      baris: baris.slice(0, 12),
    });
    if (hasil.length >= maks) break;
  }
  return hasil;
}

// Dijalankan di dalam halaman detail: fakta produk + tabel komisi baris "Media Sosial".
function bacaDetail() {
  const a = [...document.querySelectorAll('a[href]')].map((x) => x.href)
    .find((h) => /^https:\/\/shopee\.co\.id\/product\/\d+\/\d+/.test(h));
  const baris = document.body.innerText.split('\n').map((s) => s.trim()).filter(Boolean);
  const sosial = baris.find((s) => /^Media Sosial\t/.test(s)) || null;
  const kolom = sosial ? sosial.split('\t').map((s) => s.trim()) : [];
  return {
    url_produk: a ? a.split('?')[0] : null,
    rating: baris.find((s) => /^[0-5](\.\d)?$/.test(s)) || null,
    terjual_teks: baris.find((s) => /terjual/i.test(s)) || null,
    harga_teks: baris.find((s) => /^Rp\s?[\d.]+$/.test(s)) || null,
    komisi: kolom[1] || null,
    xtra: kolom[2] || null,
    estimasi: kolom[3] || null,
    baris_komisi: sosial,
    baris: baris.slice(0, 80),
  };
}

// Tab Penawaran Produk (daftar) yang SUDAH dibuka pemilik di Chrome lab; null bila belum ada.
function tabDaftar(browser) {
  return browser.contexts()[0].pages().find((p) => p.url().split('?')[0].replace(/\/$/, '') === DAFTAR) || null;
}

// buka-tab <item_id...>: Ctrl+klik kartu di tab daftar milik pemilik -> halaman detail terbuka di tab baru (seperti
// "Open link in new tab"), pelan (15-30 dtk antar produk). Tab verifikasi/CAPTCHA -> berhenti, tabnya DIBIARKAN terbuka
// supaya pemilik bisa menyelesaikannya sendiri. Mesin tidak mengetik apa pun di sini dan tidak menutup tab.
async function bukaTab(browser, arg, keluar) {
  const daftar = browser.contexts()[0].pages().filter((x) => x.url().split('?')[0].replace(/\/$/, '') === DAFTAR);
  if (!daftar.length) throw new Error('tab Penawaran Produk belum dibuka pemilik');
  if (arg.length > MAKS_DETAIL) throw new Error(`terlalu banyak item (${arg.length} > ${MAKS_DETAIL})`);
  keluar.dibuka = [];
  for (const [i, id] of arg.entries()) {
    if (!/^\d{1,20}$/.test(id)) throw new Error('item_id tidak sah: ' + String(id).slice(0, 40));
    if (i > 0) await jeda(15000, 30000);
    let a = null;                               // pemilik bisa membuka beberapa tab hasil cari: cari kartunya di semuanya
    for (const p of daftar) {
      const calon = p.locator(`div.AffiliateItemCard a[href*="/offer/product_offer/${id}"]`).first();
      if ((await calon.count()) > 0) { a = calon; break; }
    }
    if (!a) { keluar.dibuka.push({ item_id: id, status: 'kartu tidak ada di daftar' }); continue; }
    await a.scrollIntoViewIfNeeded().catch(() => {});
    await jeda(800, 1600);
    await a.click({ modifiers: ['Control'], timeout: 10000 });
    await jeda(6000, 9000);
    const semua = browser.contexts()[0].pages();
    const tertahan = semua.find((x) => POLA_CAPTCHA_URL.test(x.url()));
    if (tertahan) throw new Captcha(tertahan.url());
    keluar.dibuka.push({ item_id: id, status: semua.some((x) => x.url().includes(`/offer/product_offer/${id}`)) ? 'terbuka' : 'tidak terbuka' });
  }
}

async function cari(page, arg, keluar, sudahTerbuka = false) {
  const opsi = { urut: null, maks: 20 };
  const kata = [];
  for (let i = 0; i < arg.length; i++) {
    if (arg[i] === '--urut') opsi.urut = arg[++i];
    else if (arg[i] === '--maks') opsi.maks = Math.min(MAKS_KARTU, Math.max(1, Number(arg[++i]) || 20));
    else kata.push(arg[i]);
  }
  const q = kata.join(' ').trim();
  if (!q || q.length > 60) throw new Error('kata kunci kosong / terlalu panjang');
  if (opsi.urut && !URUTAN[opsi.urut]) throw new Error('urutan tidak dikenal: ' + opsi.urut);
  keluar.kata_kunci = q;
  keluar.urut = opsi.urut;
  if (!sudahTerbuka) await muat(page, DAFTAR, keluar);      // cari-tab: halaman sudah dibuka pemilik, mesin tidak memuat apa pun
  // satu-satunya form yang boleh diisi: kotak cari
  let kotak = page.locator(`input[type="text"][placeholder="${PLACEHOLDER_CARI}"]`);
  // halaman dashboard dirender belakangan (8 Nov 16.1x: dicek langsung sesudah goto -> belum ada)
  await kotak.first().waitFor({ state: 'visible', timeout: 20000 }).catch(() => {});
  if ((await kotak.count()) === 0 && POLA_CAPTCHA_URL.test(page.url()) && (await tungguPemilik(page, keluar))) {
    if (!page.url().startsWith(DAFTAR)) await muat(page, DAFTAR, keluar);     // sesudah verifikasi tidak selalu kembali sendiri
    await kotak.first().waitFor({ state: 'visible', timeout: 20000 }).catch(() => {});
  }
  if (await kotak.count() === 0) {
    // 10 Nov 09.50 & 09.5x: dashboard dialihkan ke shopee.co.id/verify/captcha SESUDAH pemeriksaan di muat(), jadi
    // terbaca sebagai 'kotak cari tidak ditemukan' dan rem CAPTCHA tidak terpasang. Periksa ulang alamatnya di sini.
    if (POLA_CAPTCHA_URL.test(page.url())) throw new Captcha(page.url());
    // 10 Nov 09.50: gagal tanpa keterangan. Sertakan apa yang tampil supaya ketahuan (login habis? tata letak berubah?).
    const judul = await page.title().catch(() => '');
    const awal = (await page.evaluate(() => (document.body ? document.body.innerText : '')).catch(() => '')).replace(/\s+/g, ' ').slice(0, 160);
    const isian = await page.evaluate(() => [...document.querySelectorAll('input')].map((i) => i.getAttribute('placeholder') || i.type).slice(0, 6).join(' | ')).catch(() => '');
    throw new Error('kotak cari "' + PLACEHOLDER_CARI + '" tidak ditemukan · url ' + page.url().slice(0, 90) + ' · judul "' + judul.slice(0, 50)
      + '" · isian: ' + isian + ' · teks: ' + awal);
  }
  kotak = kotak.first();
  await kotak.click();
  await kotak.fill('');
  await kotak.type(q, { delay: 80 + Math.random() * 90 });
  await jeda(600, 1400);
  await kotak.press('Enter');
  await jeda(4000, 6500);
  await catat(page, keluar, null);
  if (opsi.urut) {
    // klik HANYA bila ada elemen yang teksnya persis label urutan
    const label = URUTAN[opsi.urut];
    const tombol = page.getByText(label, { exact: true });
    if (await tombol.count() > 0 && await tombol.first().isVisible()) {
      await jeda(1200, 2500);
      await tombol.first().click();
      await jeda(4000, 6500);
      await catat(page, keluar, null);
      keluar.urut_dipakai = true;
    } else {
      keluar.urut_dipakai = false;
    }
  }
  keluar.kartu = await page.evaluate(bacaKartu, opsi.maks);
}

async function detail(page, arg, keluar) {
  if (arg.length > MAKS_DETAIL) throw new Error(`terlalu banyak item (${arg.length} > ${MAKS_DETAIL})`);
  keluar.produk = [];
  for (const [i, id] of arg.entries()) {
    if (!/^\d{1,20}$/.test(id)) throw new Error('item_id tidak sah: ' + String(id).slice(0, 40));
    if (i > 0) await jeda(15000, 30000);   // pelan: 8 Nov 16.2x CAPTCHA crawler_item sesudah pembukaan beruntun
    await muat(page, `${DAFTAR}/${id}`, keluar);
    // sesudah pemilik menyelesaikan CAPTCHA, halaman tidak selalu kembali ke detail yang diminta -> muat sekali lagi
    if (keluar.captcha_ditunggu && !page.url().startsWith(`${DAFTAR}/${id}`)) await muat(page, `${DAFTAR}/${id}`, keluar);
    keluar.produk.push({ item_id: id, ...(await page.evaluate(bacaDetail)) });
  }
}

async function main() {
  const [mode, ...arg] = process.argv.slice(2);
  const keluar = { mode, halaman: [] };
  let browser;
  let page;
  try {
    if (!['cari', 'detail', 'tab', 'cari-tab', 'buka-tab'].includes(mode)) throw new Error('mode tidak dikenal: ' + mode);
    if (mode === 'detail' && arg.length > MAKS_DETAIL) throw new Error(`terlalu banyak item (${arg.length} > ${MAKS_DETAIL})`);
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    if (mode === 'cari-tab') {
      // pemilik 10 Nov ("kamu yang search ga bisa?"): mesin mengetik kata kunci di kotak cari TAB MILIK PEMILIK (kotak
      // cari boleh diisi, aturan 8 Nov), lalu membaca kartunya. Tidak ada halaman yang dibuka mesin; tab tidak ditutup.
      const p = tabDaftar(browser);
      if (!p) throw new Error('tab Penawaran Produk belum dibuka pemilik');
      p.setDefaultTimeout(20000);
      await cari(p, arg, keluar, true);
    } else if (mode === 'buka-tab') {
      await bukaTab(browser, arg, keluar);
    } else if (mode === 'tab') {
      // 10 Nov: Shopee menahan halaman yang DIBUKA mesin (verify/captcha, verify/traffic). Di mode ini pemilik yang
      // membuka Penawaran Produk & halaman detail lewat noVNC; mesin hanya MEMBACA tab yang sudah terbuka itu.
      // Tidak ada goto, klik, ketik, tab baru, atau tab yang ditutup.
      keluar.kartu = [];
      keluar.produk = [];
      keluar.tab = [];
      for (const p of browser.contexts()[0].pages()) {
        const u = p.url();
        if (!u.startsWith(DAFTAR)) continue;
        const m = u.slice(DAFTAR.length).match(/^\/(\d+)/);
        keluar.tab.push(u.slice(0, 120));
        if (m) {
          const d = await p.evaluate(bacaDetail);
          const jangkar = await p.evaluate(() => [...document.querySelectorAll('a[href]')]
            .filter((x) => /^https:\/\/shopee\.co\.id\/product\/\d+\/\d+/.test(x.href))
            .map((x) => (x.innerText || '').trim()).filter((t) => t.length >= 12)[0] || null);
          // foto/video ASLI produk yang tampil di halaman detail (alamat CDN saja; diunduh sisi Python). Dipakai sebagai
          // gambar post produk (pemilik 10 Nov: gambar memperkuat post tanpa overclaim -> barang selalu foto aslinya).
          const media = await p.evaluate(() => ({
            gambar: [...document.querySelectorAll('img')]
              .map((i) => ({ src: i.currentSrc || i.src || '', w: Math.max(i.naturalWidth || 0, i.width || 0), alt: (i.alt || '').slice(0, 80) }))
              .filter((g) => /^https:\/\//.test(g.src) && g.w >= 150 && !/avatar|logo|icon|sprite|\.svg/i.test(g.src))
              .sort((a, b) => b.w - a.w).slice(0, 6),
            video: [...document.querySelectorAll('video')].map((v) => v.currentSrc || v.src || (v.querySelector('source') || {}).src || '')
              .filter((s) => /^https:\/\//.test(s)).slice(0, 2),
          }));
          keluar.produk.push({ item_id: m[1], teks_tautan: jangkar, ...media, ...d });
        } else {
          keluar.kata_tab = await p.evaluate((ph) => {
            const i = document.querySelector(`input[type="text"][placeholder="${ph}"]`);
            return i ? i.value : null;
          }, PLACEHOLDER_CARI);
          // tiap kartu membawa kata kunci tab asalnya (pemilik bisa membuka beberapa tab hasil cari sekaligus)
          keluar.kartu.push(...(await p.evaluate(bacaKartu, 60)).map((k) => ({ ...k, kata: keluar.kata_tab || '' })));
        }
      }
    } else {
      page = await browser.contexts()[0].newPage();
      page.setDefaultTimeout(20000);      // 8 Nov 16.05: satu jalan menggantung >10 mnt; tiap langkah maks 20 dtk
      if (mode === 'cari') await cari(page, arg, keluar);
      else await detail(page, arg, keluar);
    }
  } catch (e) {
    if (e instanceof Captcha) {
      keluar.captcha = true;
      keluar.url = e.url;
    } else {
      keluar.galat = String(e && e.message ? e.message : e).slice(0, 600);
    }
  } finally {
    if (page) await page.close().catch(() => {});
    if (browser) await browser.close().catch(() => {});
  }
  process.stdout.write(JSON.stringify(keluar) + '\n');
}

main();
