// Baca SATU utas Threads tanpa login (headless, profil sekali pakai). Hanya membaca; verifikasi/CAPTCHA = berhenti.
const { chromium } = require(process.argv[2]); const fs = require('fs');
(async () => {
  const b = await chromium.launchPersistentContext(process.argv[4], { executablePath: process.argv[3], headless: true, args: ['--no-sandbox'], locale: 'id-ID' });
  const p = await b.newPage(); let h = { post: [], verifikasi: false };
  try {
    await p.goto(process.argv[5], { waitUntil: 'domcontentloaded', timeout: 45000 });
    await p.waitForTimeout(7000); await p.mouse.wheel(0, 2200); await p.waitForTimeout(3500);
    const t = await p.evaluate(() => document.body.innerText);
    if (/captcha|confirm you|verify you/i.test(t.slice(0, 3000))) h.verifikasi = true;
    else h.post = await p.evaluate(() => [...document.querySelectorAll('time[datetime]')].map((tm) => {
      let n = tm; for (let i = 0; i < 14 && n.parentElement; i++) { if (n.parentElement.querySelectorAll('time[datetime]').length > 1) break; n = n.parentElement; }
      const a = tm.closest('a'); const besar = [...n.querySelectorAll('img')].some((g) => g.getBoundingClientRect().width > 150);
      return { url: a ? a.getAttribute('href').split('?')[0] : null, waktu: tm.getAttribute('datetime'), teks: n.innerText, media: n.querySelector('video') ? 'video' : besar ? 'foto' : null };
    }));
    // foto post utama saja: berkas gambar publiknya diambil (potret layar tertutup ajakan login), dibaca model, lalu dihapus. Video tidak terbaca.
    if (!h.verifikasi && process.argv[6]) {
      const kode = (process.argv[5].match(/\/post\/([^/?]+)/) || [])[1];
      const src = await p.evaluate((kode) => {
        const tm = [...document.querySelectorAll('time[datetime]')].find((x) => { const a = x.closest('a'); return a && a.getAttribute('href').includes('/post/' + kode); }); if (!tm) return [];
        let n = tm; for (let i = 0; i < 14 && n.parentElement; i++) { if (n.parentElement.querySelectorAll('time[datetime]').length > 1) break; n = n.parentElement; }
        return [...n.querySelectorAll('img')].filter((g) => g.getBoundingClientRect().width > 150).map((g) => g.currentSrc || g.src).slice(0, 4);
      }, kode);
      let i = 0; for (const s of src) { try { const r = await b.request.get(s, { timeout: 15000 }); if (r.ok()) { i += 1; fs.writeFileSync(process.argv[6] + '/' + i + '.jpg', await r.body()); } } catch (x) { /* gambar ini gagal */ } }
    }
  } catch (e) { h.galat = String(e.message).split('\n')[0].slice(0, 100); }
  console.log(JSON.stringify(h)); await b.close();
})();
