// Arsip post MILIK SENDIRI di Threads (CDP 127.0.0.1). Hanya atas perintah pemilik per kejadian (CLAUDE.md).
// Arsip bukan hapus: post bisa dipulihkan. Skrip ini TIDAK PERNAH mengklik "Delete/Hapus".
//
//   node alat/browser/arsip.js menu <url>    uji kering: buka menu "More" post utama, catat isinya, tutup (Escape)
//   node alat/browser/arsip.js arsip <url>   klik More -> "Archive" (persis), konfirmasi bila diminta, lalu cek ulang
//   node alat/browser/arsip.js pulihkan "<potongan teks>"   di /archive/: More -> "Unarchive" (persis), cek hilang dari Archive
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));
const ARSIP = /^(archive|arsipkan)$/i;
const BAHAYA = /delete|hapus/i;
const PULIHKAN = /^(unarchive|batalkan arsip|keluarkan dari arsip|pulihkan)$/i;
const BASIS = 'https://www.threads.com';

// Tombol "More" milik post utama (kontainer yang memuat tautan /post/<id> dan tombol Like).
async function tombolMore(page, id) {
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
      const m = [...c.querySelectorAll('svg title')].find((x) => x.textContent === 'More');
      if (m) return m.closest('[role="button"]') || m.parentElement;
    }
    // Cadangan (20 Nov: Threads membuang label "More"/"Like" dari svg; pantau gagal arsip sejak 14.31): tombol "..." =
    // tombol tanpa teks TERDEKAT di kanan tautan jam post (<a href=".../post/<id>"> berisi <time>), sebaris.
    // Yang paling kanan di baris itu bisa ikon panel Insights, jadi ambil yang terdekat.
    const tm = [...document.querySelectorAll('a[href*="/post/"] time')].find((t) => {
      const a = t.closest('a');
      return a && t.getBoundingClientRect().width > 0
        && a.getAttribute('href').split('?')[0].replace(/\/$/, '').endsWith('/post/' + id);
    });
    if (!tm) return null;
    const ra = tm.closest('a').getBoundingClientRect();
    const ya = ra.top + ra.height / 2;
    return [...document.querySelectorAll('[role="button"]')].filter((e) => {
      const r = e.getBoundingClientRect();
      return r.width > 0 && r.width <= 44 && !(e.innerText || '').trim() && r.left > ra.right
        && Math.abs((r.top + r.height / 2) - ya) < 20;
    }).sort((x, y) => x.getBoundingClientRect().left - y.getBoundingClientRect().left)[0] || null;
  }, id);
  return h.asElement();
}

// Isi menu/dialog yang sedang terbuka: [{teks, peran}]
function isiMenu() {
  const wadah = [...document.querySelectorAll('[role="menu"], [role="dialog"], [role="listbox"]')];
  const item = [];
  for (const w of wadah) {
    for (const el of w.querySelectorAll('[role="menuitem"], [role="button"], [role="option"], button')) {
      const teks = (el.innerText || '').trim().split('\n')[0];
      if (teks) item.push({ teks, peran: el.getAttribute('role') || el.tagName.toLowerCase() });
    }
  }
  return item;
}

async function klikTeks(page, pola) {
  return page.evaluate((sumber) => {
    const re = new RegExp(sumber, 'i');
    const wadah = [...document.querySelectorAll('[role="menu"], [role="dialog"], [role="listbox"]')];
    for (const w of wadah) {
      for (const el of w.querySelectorAll('[role="menuitem"], [role="button"], [role="option"], button')) {
        const teks = (el.innerText || '').trim().split('\n')[0];
        if (re.test(teks) && !/delete|hapus/i.test(teks)) { el.click(); return teks; }
      }
    }
    return null;
  }, pola.source);
}

// Pulihkan (Unarchive): post terarsip tidak punya link -> dicari lewat potongan teksnya di /archive/.
async function kontainerArsip(page, potong) {
  const h = await page.evaluateHandle((potong) => {
    // Naik dari tiap <time> sampai kontainer berisi TEPAT SATU tombol More yang memuat potongan teks. Kontainer dengan
    // > 1 tombol More = daftar beberapa post -> berhenti (8 Nov: tanpa batas ini, menu post TERATAS yang terklik).
    for (const t of document.querySelectorAll('time[datetime]')) {
      let c = t;
      for (let n = 0; n < 12 && c; n++) {
        c = c.parentElement;
        if (!c) break;
        const more = [...c.querySelectorAll('svg title')].filter((x) => x.textContent === 'More');
        if (more.length > 1) break;
        if (more.length === 1 && (c.innerText || '').includes(potong)) {
          return more[0].closest('[role="button"]') || more[0].parentElement;
        }
      }
    }
    return null;
  }, potong);
  return h.asElement();
}

async function bukaArsip(page, keluar) {
  const resp = await page.goto(`${BASIS}/archive/`, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(4500, 6500);
  for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, 900); await jeda(1500, 2500); }
  const teks = await page.evaluate(() => document.body.innerText);
  keluar.halaman.push({ url: page.url(), kode_http: resp ? resp.status() : null, teks_halaman: teks.slice(0, 2500) });
  return teks;
}

async function pulihkan(page, potong, keluar, uji = false) {
  if (!potong || potong.length < 15) throw new Error('potongan teks terlalu pendek');
  const teks = await bukaArsip(page, keluar);
  if (!teks.includes(potong)) throw new Error('post tidak ada di halaman Archive');
  const more = await kontainerArsip(page, potong);
  if (!more) throw new Error('tombol More post terarsip tidak ditemukan');
  keluar.sasaran = await more.evaluate((el, potong) => {     // teks post milik tombol More yang akan diklik
    let c = el;
    for (let n = 0; n < 14 && c; n++) {
      c = c.parentElement;
      if (!c) break;
      if ([...c.querySelectorAll('svg title')].filter((x) => x.textContent === 'More').length > 1) return null;
      if ((c.innerText || '').includes(potong)) return (c.innerText || '').replace(/\n/g, ' / ').slice(0, 160);
    }
    return null;
  }, potong);
  if (!keluar.sasaran || !keluar.sasaran.includes(potong)) throw new Error('tombol More bukan milik post yang dicari');
  await more.click();
  await jeda(1200, 2200);
  keluar.menu = await page.evaluate(isiMenu);
  if (uji) {
    await page.keyboard.press('Escape');
    return;
  }
  if (!keluar.menu.some((x) => PULIHKAN.test(x.teks))) {
    await page.keyboard.press('Escape');
    throw new Error('opsi Unarchive tidak ada: ' + keluar.menu.map((x) => x.teks).join(' | '));
  }
  keluar.klik = [await klikTeks(page, PULIHKAN)];
  await jeda(1500, 2500);
  if ((await page.evaluate(isiMenu)).some((x) => PULIHKAN.test(x.teks))) {   // konfirmasi bila diminta
    keluar.klik.push(await klikTeks(page, PULIHKAN));
    await jeda(1500, 2500);
  }
  await jeda(2000, 3500);
  const sesudah = await bukaArsip(page, keluar);
  keluar.terpulih = !sesudah.includes(potong);
  keluar.cek = keluar.terpulih ? 'hilang dari Archive' : 'masih ada di Archive';
}

async function main() {
  const [mode, url] = process.argv.slice(2);
  const keluar = { mode, url, halaman: [] };
  if (mode === 'pulihkan' || mode === 'uji-pulihkan') {
    const browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    const page = await browser.contexts()[0].newPage();
    try { await pulihkan(page, url, keluar, mode === 'uji-pulihkan'); } catch (e) { keluar.galat = String(e && e.message ? e.message : e).slice(0, 300); }
    finally { await page.close().catch(() => {}); await browser.close().catch(() => {}); }
    return selesai(keluar);
  }
  const id = ((url || '').split('/post/')[1] || '').split(/[/?]/)[0];
  const browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
  const page = await browser.contexts()[0].newPage();
  try {
    if (!id || !['menu', 'arsip'].includes(mode)) throw new Error('pakai: menu|arsip <url post>');
    const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await jeda(4000, 6500);
    const teks = await page.evaluate(() => document.body.innerText);
    keluar.halaman.push({ url: page.url(), kode_http: resp ? resp.status() : null, teks_halaman: teks.slice(0, 2500) });
    keluar.views = (teks.match(/([\d.,]+[KM]?)\s+views/) || [])[1] || null;
    // 21 Nov: post yang sudah tidak tayang (dihapus/diarsip) dialihkan ke halaman profil -> bukan galat, laporkan saja
    if (!page.url().includes('/post/' + id)) {
      keluar.tidak_tampil = true;
      keluar.cek = 'post tidak tampil (dialihkan ke ' + page.url() + ')';
      return selesai(keluar);
    }
    const more = await tombolMore(page, id);
    if (!more) throw new Error('tombol More post utama tidak ditemukan');
    await more.click();
    await jeda(1200, 2200);
    keluar.menu = await page.evaluate(isiMenu);
    if (mode === 'menu') {
      await page.keyboard.press('Escape');
      return selesai(keluar);
    }
    const pilihan = keluar.menu.find((x) => ARSIP.test(x.teks));
    if (!pilihan) {
      await page.keyboard.press('Escape');
      throw new Error('opsi Archive tidak ada di menu: ' + keluar.menu.map((x) => x.teks).join(' | '));
    }
    keluar.klik = [await klikTeks(page, ARSIP)];
    await jeda(1500, 2500);
    const konfirmasi = await page.evaluate(isiMenu);
    keluar.konfirmasi = konfirmasi;
    if (konfirmasi.some((x) => ARSIP.test(x.teks) && !BAHAYA.test(x.teks))) {
      keluar.klik.push(await klikTeks(page, ARSIP));
      await jeda(1500, 2500);
    }
    keluar.toast = (await page.evaluate(() => document.body.innerText)).match(/[^\n]*(archived|diarsipkan)[^\n]*/i)?.[0] || null;
    // cek ulang di profil: post yang diarsip tidak tampil lagi (URL-nya pun dialihkan ke profil; uji 8 Nov)
    await jeda(2500, 4000);
    const akun = (url.match(/\/@([^/]+)\//) || [])[1];
    const r2 = await page.goto(`https://www.threads.com/@${akun}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await jeda(4000, 6000);
    const teks2 = await page.evaluate(() => document.body.innerText);
    keluar.halaman.push({ url: page.url(), kode_http: r2 ? r2.status() : null, teks_halaman: teks2.slice(0, 2500) });
    const masih = await page.evaluate((id) => [...document.querySelectorAll('a[href*="/post/"]')]
      .some((a) => a.getAttribute('href').split('?')[0].replace(/\/$/, '').endsWith('/post/' + id)), id);
    const profilTerbaca = /\b(followers|pengikut)\b/i.test(teks2);
    keluar.terarsip = profilTerbaca && !masih;
    keluar.cek = profilTerbaca ? (masih ? 'post masih tampil di profil' : 'post hilang dari profil') : 'profil tidak terbaca';
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    await page.close().catch(() => {});
    await browser.close().catch(() => {});
  }
  selesai(keluar);
}

let tercetak = false;
function selesai(keluar) {          // `return` di dalam try melewati baris setelah finally, jadi cetak lewat sini
  if (tercetak) return;
  tercetak = true;
  process.stdout.write(JSON.stringify(keluar) + '\n');
}

main();
