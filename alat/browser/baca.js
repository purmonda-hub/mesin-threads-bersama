// Pembaca Threads untuk mesin nicho (CDP 127.0.0.1). HANYA MEMBACA: muat halaman, gulir pelan, baca. Tidak mengklik,
// tidak mengetik. Dipanggil dari alat/baca.py (yang mengecek mesin penunggu lebih dulu dan menilai tanda pembatasan).
//
//   node alat/browser/baca.js beranda [jumlah_gulir]
//   node alat/browser/baca.js profil <akun>              post + tab balasan milik akun
//   node alat/browser/baca.js post <url> [<url> ...]     views (post sendiri) + daftar balasan
//   node alat/browser/baca.js cari <kata kunci> [recent|top] [gulir]   hasil pencarian (berburu tren)
//
// Angka dibaca dari tombol ber-ikon <svg><title>Like|Reply|Repost|Share</title> (teks kosong = 0; Threads menyembunyikan
// angka nol). Struktur dipetakan 7 Nov 2026 (docs/infra/vps-nicho.md); kelas CSS Threads acak sehingga tidak dipakai.
const { chromium } = require('playwright-core');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';
const BASIS = 'https://www.threads.com';
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));

// Dijalankan di dalam halaman: kumpulkan post dari daftar (beranda/profil/balasan).
function kumpulkanPost() {
  const UMUR = /^(\d+[smhdw]|\d{1,2}\/\d{1,2}\/\d{2,4})$/;
  const ANGKA = /^[\d.,]+[KM]?$/;
  const hasil = [];
  const sudah = new Set();
  for (const t of document.querySelectorAll('time[datetime]')) {
    let c = t;
    for (let n = 0; n < 12 && c; n++) {
      c = c.parentElement;
      if (c && c.querySelector('svg title') && [...c.querySelectorAll('svg title')].some((x) => x.textContent === 'Like')) break;
    }
    if (!c) continue;
    const tautan = [...c.querySelectorAll('a[href*="/post/"]')].map((a) => a.getAttribute('href').split('?')[0])
      .find((h) => !/\/media$/.test(h));
    if (!tautan || sudah.has(tautan)) continue;
    sudah.add(tautan);
    const angka = {};
    for (const b of c.querySelectorAll('[role="button"]')) {
      const judul = b.querySelector('svg title')?.textContent;
      if (['Like', 'Reply', 'Repost', 'Share'].includes(judul) && !(judul in angka)) angka[judul] = b.innerText.trim();
    }
    const akun = (tautan.match(/^\/@([^/]+)\//) || [])[1] || null;
    const baris = c.innerText.split('\n').map((s) => s.trim()).filter(Boolean);
    const iUmur = baris.findIndex((s) => UMUR.test(s));
    const iAkun = baris.findIndex((s) => s === akun);
    const tag = iAkun >= 0 && iUmur > iAkun + 1 ? baris.slice(iAkun + 1, iUmur).join(' ') : null;
    const isi = [];
    for (const s of baris.slice(iUmur + 1)) {
      if (s === 'Translate' || ANGKA.test(s)) break;
      isi.push(s);
    }
    // centang biru penulis post (lencana Verified di dekat nama akun)
    const centang = [...c.querySelectorAll('svg[aria-label], svg title')]
      .some((x) => /^(verified|terverifikasi)$/i.test((x.getAttribute('aria-label') || x.textContent || '').trim()));
    // media: penulis hanya membaca teks, jadi post yang maknanya ada di video/foto ditandai (10 Nov, pemilik menolak
    // komentar untuk post berfoto karena "komennya ga liat konteks"). Foto profil & ikon kecil tidak dihitung.
    const video = c.querySelectorAll('video').length;
    const foto = [...c.querySelectorAll('img')].filter((i) => !/profile picture|foto profil|avatar/i.test(i.alt || '')
      && Math.max(i.naturalWidth || 0, i.width || 0) >= 150).length;
    const media = video ? 'video' : (foto ? 'foto' : null);
    hasil.push({ url: tautan, akun, terbit: t.getAttribute('datetime'), tag, teks: isi.join('\n'), angka, centang, media });
  }
  return hasil;
}

async function muat(page, url, gulir = 0) {
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(4000, 6500);
  for (let i = 0; i < gulir; i++) { await page.mouse.wheel(0, 700 + Math.random() * 400); await jeda(2000, 4000); }
  return {
    url: page.url(), kode_http: resp ? resp.status() : null,
    teks_halaman: (await page.evaluate(() => document.body.innerText)).slice(0, 2500),
  };
}

async function main() {
  const [mode, ...arg] = process.argv.slice(2);
  const keluar = { mode, halaman: [] };
  const browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
  const page = await browser.contexts()[0].newPage();
  try {
    if (mode === 'beranda') {
      keluar.halaman.push(await muat(page, `${BASIS}/`, Number(arg[0] || 3)));
      keluar.post = await page.evaluate(kumpulkanPost);
    } else if (mode === 'profil') {
      const akun = arg[0];
      keluar.halaman.push(await muat(page, `${BASIS}/@${akun}`, 2));
      keluar.post = await page.evaluate(kumpulkanPost);
      await jeda(3000, 6000);
      keluar.halaman.push(await muat(page, `${BASIS}/@${akun}/replies`, 2));
      keluar.balasan = (await page.evaluate(kumpulkanPost)).filter((p) => p.akun === akun);
    } else if (mode === 'post') {
      keluar.post = [];
      for (const u of arg) {
        const h = await muat(page, u.startsWith('http') ? u : `${BASIS}${u}`, 1);
        keluar.halaman.push(h);
        // "1 view" (tunggal) juga dibaca: 11 Nov kutipan pertama tampil "1 view" dan tercatat kosong
        const views = (h.teks_halaman.match(/([\d.,]+[KM]?)\s+views?\b/) || [])[1] || null;
        // Kotak Insights di halaman post sendiri (uji 10 Nov): "Insights / Views / 3 / Lower / Viewers / 2 / Lower /
        // Profile visits / 0 / Typical / Follows / 0 / Typical". Post yang belum punya tayangan tidak menampilkan kotak ini.
        const ins = h.teks_halaman.match(new RegExp('Insights\\s+Views\\s+([\\d.,]+[KM]?)\\s+[^\\n]*\\s+Viewers\\s+([\\d.,]+[KM]?)'
          + '\\s+[^\\n]*\\s+Profile visits\\s+([\\d.,]+[KM]?)\\s+[^\\n]*\\s+Follows\\s+([\\d.,]+[KM]?)'));
        const insight = ins ? { pemirsa: ins[2], kunjungan_profil: ins[3], pengikut_baru: ins[4] } : null;
        const daftar = await page.evaluate(kumpulkanPost);
        const cocok = daftar.find((p) => u.endsWith(p.url)) || null;      // post yang diminta benar-benar tampil
        const utama = cocok || daftar[0] || null;
        // setelah_utama: muncul SESUDAH post yang diminta di halaman = balasan untuk post itu (18 Nov, alat/jawab.py); yang
        // sebelum = post induk (mis. post orang yang kita komentari).
        const iUtama = daftar.indexOf(utama);
        keluar.post.push({ url: u, views, insight, utama_cocok: !!cocok, utama,
          balasan: daftar.map((p, i) => ({ ...p, setelah_utama: i > iUtama })).filter((p, i) => i !== iUtama) });
        await jeda(3000, 7000);
      }
    } else if (mode === 'media') {
      // node baca.js media <url> <folder>: potret foto (maks 4) dan 3 bingkai video (awal/tengah/akhir) milik post UTAMA
      // supaya isi medianya bisa dilihat model (pemilik 10 Nov: "jangan dilewati dong tapi diliat video atau fotonya").
      // Baca saja: video dibisukan, dijeda, lalu digeser posisinya; tidak ada klik, ketik, atau unduhan.
      const [u, folder] = arg;
      if (!u || !folder) throw new Error('pakai: media <url> <folder>');
      require('fs').mkdirSync(folder, { recursive: true });
      keluar.halaman.push(await muat(page, u, 0));
      keluar.berkas = [];
      keluar.alt = [];
      const id = (u.split('/post/')[1] || '').split('/')[0].split('?')[0];
      const h = await page.evaluateHandle((pid) => {
        for (const t of document.querySelectorAll('time[datetime]')) {
          let c = t;
          for (let n = 0; n < 12 && c; n++) {
            c = c.parentElement;
            if (c && [...c.querySelectorAll('svg title')].some((x) => x.textContent === 'Like')) break;
          }
          if (!c) continue;
          if ([...c.querySelectorAll('a[href*="/post/"]')]
            .some((a) => a.getAttribute('href').split('?')[0].includes('/post/' + pid))) return c;
        }
        return null;
      }, id);
      const wadah = h.asElement();
      if (!wadah) throw new Error('post utama tidak ditemukan untuk dipotret');
      let n = 0;
      for (const img of await wadah.$$('img')) {
        if (n >= 4) break;
        const info = await img.evaluate((i) => ({ alt: i.alt || '', w: Math.max(i.naturalWidth || 0, i.width || 0) }));
        if (/profile picture|foto profil|avatar/i.test(info.alt) || info.w < 150) continue;
        const jalur = `${folder}/f${++n}.jpg`;
        await img.scrollIntoViewIfNeeded().catch(() => {});
        await img.screenshot({ path: jalur, type: 'jpeg', quality: 70, timeout: 15000 });
        keluar.berkas.push(jalur);
        if (info.alt) keluar.alt.push(info.alt.slice(0, 300));
      }
      const video = (await wadah.$$('video'))[0];
      if (video) {
        await video.scrollIntoViewIfNeeded().catch(() => {});
        await jeda(1500, 2500);
        const durasi = await video.evaluate((e) => (Number.isFinite(e.duration) ? e.duration : 0));
        keluar.durasi_video = Math.round(durasi);
        const posisi = durasi > 3 ? [0.1, 0.5, 0.9].map((x) => x * durasi) : [0];
        for (const [k, t] of posisi.entries()) {
          await video.evaluate((e, detik) => new Promise((selesai) => {
            e.muted = true;
            e.pause();
            e.addEventListener('seeked', () => selesai(true), { once: true });
            setTimeout(() => selesai(false), 4000);
            try { e.currentTime = detik; } catch (x) { selesai(false); }
          }), t);
          await jeda(700, 1200);
          const jalur = `${folder}/v${k + 1}.jpg`;
          await video.screenshot({ path: jalur, type: 'jpeg', quality: 70, timeout: 15000 });
          keluar.berkas.push(jalur);
        }
      }
    } else if (mode === 'cari') {
      // berburu tren: pencarian kata kunci (tab Terbaru = filter=recent, Teratas = tanpa filter)
      const [kw, tab] = arg;
      const q = `${BASIS}/search?q=${encodeURIComponent(kw)}&serp_type=default${tab === 'top' ? '' : '&filter=recent'}`;
      keluar.halaman.push(await muat(page, q, Number(arg[2] || 2)));
      keluar.post = (await page.evaluate(kumpulkanPost)).map((p) => ({ ...p, kata_kunci: kw, urutan: tab === 'top' ? 'top' : 'recent' }));
    } else {
      throw new Error('mode tidak dikenal: ' + mode);
    }
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    await page.close().catch(() => {});
    await browser.close().catch(() => {});
  }
  process.stdout.write(JSON.stringify(keluar) + '\n');
}

main();
