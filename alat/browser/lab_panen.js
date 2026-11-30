// Panen pasar lab affiliate (docs/lab/rancangan-lab-affiliate.md §4 langkah 1). HANYA MEMBACA Threads lewat Chrome lab
// (akun `sintenasmanee_`, CDP 127.0.0.1). Dipanggil dari alat/lab/panen.py (yang mengecek mesin penunggu lebih dulu dan
// menilai tanda pembatasan).
//
// Arahan pemilik 8 Nov 2026: "nimbrung dan mirroring affiliator lain gimana mereka pasang link dan produk apa yang
// dipasang di post apa".
//
//   node alat/browser/lab_panen.js cari <kata kunci> [gulir] [--terbaru]   hasil pencarian Threads (--terbaru = tab
//                                                                  Terbaru, `&filter=recent`, post segar untuk nimbrung)
//   node alat/browser/lab_panen.js post <url> [<url> ...]          post utama + balasan (maks 10 url)
//   node alat/browser/lab_panen.js profil <akun> [<akun> ...]      bio, pengikut, tautan bio, post terbaru (maks 10)
//   node alat/browser/lab_panen.js insight <url> [<url> ...]       Insights kiriman SENDIRI: views + klik per tautan (maks 10)
//
// Keluaran: satu baris JSON ke stdout {mode, halaman:[{url,kode_http,teks_halaman}], post|profil, galat?}.
//
// LARANGAN KERAS:
// - Hanya page.goto ke https://www.threads.com/... (search, post, profil). TIDAK BOLEH membuka, me-request, fetch, atau
//   menyelesaikan tautan keluar mana pun (shopee, s.shopee.co.id, shope.ee, l.threads.com, linktree, dll.). Tautan dicatat
//   sebagai TEKS saja (parameter `u` dari l.threads.com didekode sebagai string di dalam halaman, tanpa jaringan).
//   Alasan: membuka link affiliate orang lain = klik palsu di laporan mereka & Shopee.
// - Tidak mengklik, mengetik, like, follow, repost, atau membuka menu. Gulir (mouse.wheel) boleh, seperti baca.js.
// - Jeda acak 3–7 dtk antar halaman. Selalu buka tab baru sendiri lalu tutup; tab yang dipakai pemilik tidak disentuh.
//
// Struktur kartu post meniru baca.js (dipetakan 7 Nov 2026 di akun nicho): kartu = leluhur <time datetime> yang memuat
// tombol ber-ikon <svg><title>Like</title>. Judul ikon versi bahasa Indonesia ikut diterima (belum teruji).
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9224';
const BASIS = 'https://www.threads.com';
const MAKS_ARG = 10;
const MAKS_GULIR = 6;
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));

// Dijalankan di dalam halaman: kumpulkan post (dengan tautan keluar) dari daftar yang tampil.
function kumpulkanPost() {
  const UMUR = /^(\d+\s?[smhdwj]|\d+\s?(dtk|mnt|jam|hr|mgg)|\d{1,2}\/\d{1,2}\/\d{2,4})$/;
  const ANGKA = /^[\d.,]+[KMrbjt]*$/;
  const JUDUL = { Like: 'Like', Suka: 'Like', Reply: 'Reply', Balas: 'Reply', Repost: 'Repost', 'Posting ulang': 'Repost',
    Share: 'Share', Bagikan: 'Share' };
  const DALAM = /(^|\.)(threads\.com|threads\.net)$/;
  // URL -> tautan keluar (string saja, tanpa jaringan). null bila tautan internal Threads.
  const keluar = (href) => {
    let u;
    try { u = new URL(href, location.href); } catch (e) { return null; }
    if (!/^https?:$/.test(u.protocol)) return null;
    let asli = u;
    if (/^l\.threads\.(com|net)$/.test(u.hostname)) {
      const p = u.searchParams.get('u');
      if (!p) return null;
      try { asli = new URL(p); } catch (e) { return { url: p, domain: null }; }
    } else if (DALAM.test(u.hostname)) {
      return null;
    }
    return { url: asli.href, domain: asli.hostname.replace(/^www\./, '').toLowerCase() };
  };
  const hasil = [];
  const sudah = new Set();
  for (const t of document.querySelectorAll('time[datetime]')) {
    let c = t;
    for (let n = 0; n < 12 && c; n++) {
      c = c.parentElement;
      if (c && [...c.querySelectorAll('svg title')].some((x) => JUDUL[x.textContent] === 'Like')) break;
    }
    if (!c) continue;
    const tautanPost = [...c.querySelectorAll('a[href*="/post/"]')].map((a) => a.getAttribute('href').split('?')[0])
      .find((h) => !/\/media$/.test(h));
    if (!tautanPost || sudah.has(tautanPost)) continue;
    sudah.add(tautanPost);
    const angka = {};
    for (const b of c.querySelectorAll('[role="button"]')) {
      const judul = JUDUL[b.querySelector('svg title')?.textContent];
      if (judul && !(judul in angka)) angka[judul] = b.innerText.trim();
    }
    const tautan = [];
    const sudahTautan = new Set();
    for (const a of c.querySelectorAll('a[href]')) {
      const k = keluar(a.getAttribute('href'));
      if (!k || sudahTautan.has(k.url)) continue;
      sudahTautan.add(k.url);
      tautan.push({ url: k.url, domain: k.domain, teks_kartu: (a.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 200) });
    }
    const akun = (tautanPost.match(/^\/@([^/]+)\//) || [])[1] || null;
    const baris = c.innerText.split('\n').map((s) => s.trim()).filter(Boolean);
    const iUmur = baris.findIndex((s) => UMUR.test(s));
    const iAkun = baris.findIndex((s) => s === akun);
    const tag = iAkun >= 0 && iUmur > iAkun + 1 ? baris.slice(iAkun + 1, iUmur).join(' ') : null;
    const isi = [];
    for (const s of baris.slice(iUmur + 1)) {
      if (s === 'Translate' || s === 'Terjemahkan' || ANGKA.test(s)) break;
      isi.push(s);
    }
    hasil.push({ url: tautanPost, akun, terbit: t.getAttribute('datetime'), tag, teks: isi.join('\n'), angka, tautan });
  }
  return hasil;
}

// Dijalankan di dalam halaman profil: bio, teks pengikut, tautan keluar di kepala profil (sebelum post pertama).
function bacaKepalaProfil(akun) {
  const DALAM = /(^|\.)(threads\.com|threads\.net)$/;
  const baris = document.body.innerText.split('\n').map((s) => s.trim()).filter(Boolean);
  const iPengikut = baris.findIndex((s) => /^[\d.,]+\s?[KMrbjt]*\s+(followers|pengikut)\b/i.test(s));
  const iAkun = baris.findIndex((s) => s === akun);
  const bio = iPengikut > iAkun + 1 && iAkun >= 0 ? baris.slice(iAkun + 1, iPengikut).join('\n') : null;
  const postPertama = document.querySelector('time[datetime]');
  const tautan = [];
  const sudah = new Set();
  for (const a of document.querySelectorAll('a[href]')) {
    if (postPertama && (a.compareDocumentPosition(postPertama) & Node.DOCUMENT_POSITION_PRECEDING)) continue;
    let u;
    try { u = new URL(a.getAttribute('href'), location.href); } catch (e) { continue; }
    if (!/^https?:$/.test(u.protocol)) continue;
    let asli = u.href;
    if (/^l\.threads\.(com|net)$/.test(u.hostname)) asli = u.searchParams.get('u') || '';
    else if (DALAM.test(u.hostname)) continue;
    if (!asli || sudah.has(asli)) continue;
    sudah.add(asli);
    let domain = null;
    try { domain = new URL(asli).hostname.replace(/^www\./, '').toLowerCase(); } catch (e) { /* biarkan null */ }
    tautan.push({ url: asli, domain, teks_kartu: (a.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 200) });
  }
  return { bio, pengikut_teks: iPengikut >= 0 ? baris[iPengikut] : null, tautan_bio: tautan };
}

// Satu-satunya jalan membuka halaman: hanya https://www.threads.com/...
async function muat(page, url, gulir = 0) {
  if (!url.startsWith(BASIS + '/')) throw new Error('DITOLAK: hanya boleh membuka ' + BASIS + ' (diminta ' + url.slice(0, 120) + ')');
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(4000, 6500);
  for (let i = 0; i < gulir; i++) { await page.mouse.wheel(0, 700 + Math.random() * 400); await jeda(2000, 4000); }
  return {
    url: page.url(), kode_http: resp ? resp.status() : null,
    teks_halaman: (await page.evaluate(() => document.body.innerText)).slice(0, 2500),
  };
}

function urlPost(u) {
  return u.startsWith('http') ? u : `${BASIS}${u.startsWith('/') ? '' : '/'}${u}`;
}

async function main() {
  const [mode, ...arg] = process.argv.slice(2);
  const keluar = { mode, halaman: [] };
  if (['post', 'profil', 'insight'].includes(mode) && arg.length > MAKS_ARG) {
    keluar.galat = `terlalu banyak argumen (${arg.length} > ${MAKS_ARG})`;
    process.stdout.write(JSON.stringify(keluar) + '\n');
    return;
  }
  let browser;
  let page;
  try {
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    page = await browser.contexts()[0].newPage();
    if (mode === 'beranda') {
      // Beranda For You akun lab (8 Nov 18.3x: kandidat nimbrung dari pencarian terlalu sedikit; post rame ada di beranda)
      const gulir = Math.min(MAKS_GULIR, Math.max(0, Number(arg[0] || 4) || 0));
      keluar.kata_kunci = 'beranda';
      keluar.halaman.push(await muat(page, `${BASIS}/`, gulir));
      keluar.post = await page.evaluate(kumpulkanPost);
    } else if (mode === 'cari') {
      const terbaru = arg.includes('--terbaru');
      const [kata, gulirArg] = arg.filter((a) => a !== '--terbaru');
      if (!kata) throw new Error('kata kunci kosong');
      const gulir = Math.min(MAKS_GULIR, Math.max(0, Number(gulirArg || 2) || 0));
      keluar.kata_kunci = kata;
      keluar.terbaru = terbaru;
      // tab Terbaru = filter=recent (pola baca.js mesin nicho); tanpa opsi = urutan Teratas bawaan Threads
      const q = `${BASIS}/search?q=${encodeURIComponent(kata)}&serp_type=default${terbaru ? '&filter=recent' : ''}`;
      keluar.halaman.push(await muat(page, q, gulir));
      keluar.post = await page.evaluate(kumpulkanPost);
    } else if (mode === 'post') {
      keluar.post = [];
      for (const [i, u] of arg.entries()) {
        if (i > 0) await jeda(3000, 7000);
        const h = await muat(page, urlPost(u), 1);
        keluar.halaman.push(h);
        const views = (h.teks_halaman.match(/([\d.,]+[KM]?)\s+(views|tayangan|kali dilihat)/i) || [])[1] || null;
        const daftar = await page.evaluate(kumpulkanPost);
        const utama = daftar.find((p) => u.split('?')[0].endsWith(p.url)) || daftar[0] || null;
        const balasan = daftar.filter((p) => p !== utama)
          .map((p) => ({ ...p, milik_pemilik: !!(utama && p.akun && p.akun === utama.akun) }));
        keluar.post.push({ url: u, views, utama, balasan });
      }
    } else if (mode === 'profil') {
      keluar.profil = [];
      for (const [i, akunMentah] of arg.entries()) {
        const akun = akunMentah.replace(/^@/, '');
        if (!/^[\w.]+$/.test(akun)) throw new Error('nama akun tidak sah: ' + akun.slice(0, 60));
        if (i > 0) await jeda(3000, 7000);
        keluar.halaman.push(await muat(page, `${BASIS}/@${akun}`, 1));
        const kepala = await page.evaluate(bacaKepalaProfil, akun);
        const post = await page.evaluate(kumpulkanPost);
        keluar.profil.push({ akun, ...kepala, post });
      }
    } else if (mode === 'insight') {
      // Halaman Insights kiriman sendiri (threads.com/insights/post/<kode>): bagian "Links" memuat klik per tautan
      // (pemilik 11 Nov: "evaluasi klik itu dilihat dari insight threads aja"). Baca saja; teksnya diurai di Python.
      keluar.insight = [];
      for (const [i, u] of arg.entries()) {
        const kode = ((u.split('/post/')[1] || '').split(/[/?]/)[0] || '');
        if (!/^[\w-]+$/.test(kode)) throw new Error('url kiriman tidak sah: ' + u.slice(0, 120));
        if (i > 0) await jeda(4000, 8000);
        const h = await muat(page, `${BASIS}/insights/post/${kode}`, 2);
        keluar.halaman.push(h);
        const t = (await page.evaluate(() => document.body.innerText)).replace(/\n{2,}/g, '\n');
        const awal = Math.max(t.indexOf('Post insights'), t.indexOf('Insight postingan'));
        keluar.insight.push({ url: u, ada: awal >= 0, teks: awal >= 0 ? t.slice(awal, awal + 4000) : '' });
      }
    } else if (mode === 'balasan') {
      // Tab Replies akun (8 Nov: url balasan lab kadang belum tampil tepat sesudah Post -> dilengkapi pantau).
      const akun = (arg[0] || '').replace(/^@/, '');
      if (!/^[\w.]+$/.test(akun)) throw new Error('nama akun tidak sah: ' + akun.slice(0, 60));
      keluar.halaman.push(await muat(page, `${BASIS}/@${akun}/replies`, 1));
      keluar.post = (await page.evaluate(kumpulkanPost)).filter((p) => p.akun === akun);
    } else {
      throw new Error('mode tidak dikenal: ' + mode);
    }
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    if (page) await page.close().catch(() => {});
    if (browser) await browser.close().catch(() => {});
  }
  process.stdout.write(JSON.stringify(keluar) + '\n');
}

main();
