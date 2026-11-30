// Edit profil akun nicho (Chrome nicho CDP 9223). HANYA atas perintah pemilik per kejadian (CLAUDE.md: mesin tidak mengedit
// profil tanpa perintah pemilik). Pemilik 19 Nov: "pasang profil dan bio" (bio B + foto meja kerja).
// Jalankan lewat kunci Chrome nicho agar tidak bentrok dengan timer mesin:
//   flock -w 900 /tmp/nicho-chrome.lock node alat/browser/profil.js <mode> ...
//
//   lihat                    buka Edit profile, catat isi dialog, bio, dan menu foto; tutup TANPA menyimpan
//   bio <berkas teks>        ganti bio (bio lama dicatat di keluaran agar bisa dikembalikan), Done, cek di profil
//   foto <berkas gambar>     ganti foto profil lewat menu foto dialog Edit profile, Done
//   potret <keluaran.png>    simpan potret foto profil yang tampil di halaman profil (bukti)
//
// Keluaran: satu baris JSON.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');
const { tutupCookie } = require('./lab_kirim.js');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9223';
const AKUN = (process.env.NICHO_AKUN || 'nicho.thori').replace(/^@/, '');
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));

async function bukaEdit(page, keluar) {
  await page.goto(`https://www.threads.com/@${AKUN}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(5000, 7000);
  keluar.cookie = await tutupCookie(page);
  const ok = await page.evaluate(() => {
    const el = [...document.querySelectorAll('[role="button"]')]
      .find((e) => /^(Edit profile|Edit profil)$/.test((e.innerText || '').trim()) && e.offsetParent);
    if (!el) return false;
    el.click();
    return true;
  });
  if (!ok) throw new Error('tombol Edit profile tidak ditemukan');
  await jeda(2500, 3500);
}

const dialog = (page) => page.evaluate(() => {
  const d = [...document.querySelectorAll('[role="dialog"]')].pop();
  if (!d) return null;
  return {
    teks: (d.innerText || '').replace(/\s+/g, ' ').slice(0, 600),
    tombol: [...d.querySelectorAll('[role="button"], button')].filter((e) => e.offsetParent)
      .map((e) => (e.innerText || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 40)),
    gambar: [...d.querySelectorAll('img')].map((i) => ({ alt: i.alt, w: i.width, h: i.height })).slice(0, 6),
    berkas: [...document.querySelectorAll('input[type="file"]')].map((i) => ({ accept: i.accept, multiple: i.multiple })),
  };
});

// Panel bio (pola sama dengan lab_bio.js, 16 Nov): baris "Bio ..." membuka panel "Edit bio" berisi textarea + Done panel.
async function kolomBio(page) {
  const buka = await page.evaluate(() => {
    const d = [...document.querySelectorAll('[role="dialog"]')].pop();
    const el = d && [...d.querySelectorAll('[role="button"]')].find((e) => /^Bio(\s|$)/.test((e.innerText || '').trim()));
    if (!el) return false;
    el.click();
    return true;
  });
  if (!buka) return null;
  await jeda(2000, 3000);
  if (!/Edit bio/.test(await page.evaluate(() => document.body.innerText))) return null;
  return page.$('textarea');
}

async function klikDone(page, keDepan) {
  return page.evaluate((keDepan) => {
    const semua = [...document.querySelectorAll('[role="button"], button')]
      .filter((e) => /^(Done|Selesai)$/.test((e.innerText || '').trim()) && e.offsetParent && e.getAttribute('aria-disabled') !== 'true');
    const el = keDepan ? semua[0] : semua[semua.length - 1];
    if (!el) return false;
    el.click();
    return true;
  }, keDepan);
}

// Foto profil di dialog = gambar bundar pertama di dialog; mengkliknya membuka menu (Upload picture / Import / Remove).
async function bukaMenuFoto(page) {
  const ok = await page.evaluate(() => {
    const d = [...document.querySelectorAll('[role="dialog"]')].pop();
    const img = d && [...d.querySelectorAll('img')].find((i) => i.width >= 40 && i.width === i.height);
    if (!img) return false;
    (img.closest('[role="button"]') || img).click();
    return true;
  });
  if (!ok) return null;
  await jeda(1500, 2500);
  return page.evaluate(() => [...document.querySelectorAll('[role="button"], [role="menuitem"], button')]
    .filter((e) => e.offsetParent).map((e) => (e.innerText || '').trim()).filter((t) => /picture|foto|photo|gambar|Instagram|Remove|Hapus/i.test(t)));
}

// Panel Interests (20 Nov): baris "Interests" di Edit profile membuka panel "Your communities and interests are public."
// berisi kolom cari "Community or topic"; saran tampil dengan jumlah "recent posts".
async function bukaMinat(page) {
  const buka = await page.evaluate(() => {
    const d = [...document.querySelectorAll('[role="dialog"]')].pop();
    const el = d && [...d.querySelectorAll('[role="button"]')].find((e) => /^Interests(\s|$)/.test((e.innerText || '').trim()));
    if (!el) return false;
    el.click();
    return true;
  });
  if (buka) await jeda(2500, 3500);
  return buka;
}

async function cariMinat(page, kata) {
  const cari = await page.$('input[placeholder="Community or topic"], input[placeholder*="topik"]');
  if (!cari) return false;
  await cari.click();
  await page.keyboard.press('Control+A');
  await page.keyboard.press('Delete');
  await page.keyboard.type(kata, { delay: 80 });
  await jeda(2500, 3500);
  for (let i = 0; i < 8; i += 1) {
    const sibuk = await page.evaluate(() => !!document.querySelector('[role="progressbar"], [aria-busy="true"], [data-visualcompletion="loading-state"]'));
    if (!sibuk) break;
    await jeda(1000, 1300);
  }
  return true;
}

// saran & pilihan tampil di lapisan terpisah (bukan di dalam dialog): ambil teks halaman sesudah judul panel
const teksMinat = (page) => page.evaluate(() => {
  const t = document.body.innerText;
  const i = t.lastIndexOf('Your communities and interests are public.');
  return (i >= 0 ? t.slice(Math.max(0, i - 300)) : t.slice(-1200)).replace(/\n+/g, ' | ').slice(0, 1500);
});

const nilai = (el) => el.evaluate((e) => (e.value !== undefined ? e.value : e.innerText || '').trim());

async function main() {
  const [mode, berkas] = process.argv.slice(2);
  const keluar = { mode, akun: AKUN };
  let browser;
  let page;
  try {
    if (!['lihat', 'minat-lihat', 'minat', 'bio', 'foto', 'potret', 'pin-lihat', 'pin', 'minat-hapus'].includes(mode)) {
      throw new Error('pakai: lihat | minat-lihat [kata] | minat a,b,c | bio <berkas> | foto <berkas> | potret <png> | pin[-lihat] <url post>');
    }
    if (mode === 'pin' || mode === 'pin-lihat') {
      // Sematkan (pin) satu post AKUN INI ke profil lewat menu "..." post. pin-lihat = buka menu, catat isinya, tutup.
      const url = berkas || '';
      if (!new RegExp(`^https://www\\.threads\\.(com|net)/@${AKUN.replace('.', '\\.')}/post/[\\w-]+$`).test(url)) {
        throw new Error('url bukan post milik @' + AKUN);
      }
      browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
      page = await browser.contexts()[0].newPage();
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
      await jeda(5000, 7000);
      keluar.cookie = await tutupCookie(page);
      const teksTombol = () => page.evaluate(() => [...document.querySelectorAll('[role="button"], [role="menuitem"], button')]
        .filter((e) => e.offsetParent).map((e) => (e.innerText || '').trim()).filter((t) => t && t.length <= 40));
      const sebelum = new Set(await teksTombol());
      // tombol "..." milik post = yang sebaris dengan tautan jam post (a[href$="/post/<id>"]), di kanannya.
      // (20 Nov: svg "More" pertama di halaman adalah menu aplikasi — Appearance/Settings/Log out — bukan menu post.)
      const kode = url.split('/post/')[1];
      const titik = await page.evaluate((kode) => {
        // tautan jam post = <a href=".../post/<kode>"> yang berisi <time> (bukan tautan "views" di kepala halaman)
        const tm = [...document.querySelectorAll(`a[href$="/post/${kode}"] time`)].find((e) => e.getBoundingClientRect().width > 0);
        const a = tm && tm.closest('a');
        if (!a) return null;
        const ra = a.getBoundingClientRect();
        const ya = ra.top + ra.height / 2;
        // tombol tanpa teks di baris yang sama, di kanan jam; ambil yang PALING DEKAT ke jam (= "..." di pojok kartu post).
        // (20 Nov: yang paling kanan adalah ikon panel Insights di x~1380, bukan menu post.)
        const el = [...document.querySelectorAll('[role="button"]')].filter((e) => {
          const r = e.getBoundingClientRect();
          return r.width > 0 && r.width <= 44 && !(e.innerText || '').trim() && r.left > ra.right && Math.abs((r.top + r.height / 2) - ya) < 20;
        }).sort((x, y) => x.getBoundingClientRect().left - y.getBoundingClientRect().left)[0];
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
      }, kode);
      if (!titik) {
        keluar.diag = await page.evaluate((kode) => ({
          tautan: [...document.querySelectorAll(`a[href*="/post/${kode}"]`)].map((e) => { const r = e.getBoundingClientRect(); return [e.getAttribute('href'), Math.round(r.left), Math.round(r.top), Math.round(r.width)]; }),
          baris: (() => {
            const a = [...document.querySelectorAll(`a[href$="/post/${kode}"]`)].find((e) => e.getBoundingClientRect().width > 0);
            if (!a) return null;
            const ya = a.getBoundingClientRect().top;
            return [...document.querySelectorAll('[role="button"], button, svg')].map((e) => {
              const r = e.getBoundingClientRect();
              return [e.tagName, e.getAttribute('role'), e.getAttribute('aria-label'), (e.innerText || '').slice(0, 20), Math.round(r.left), Math.round(r.top), Math.round(r.width)];
            }).filter((x) => x[6] > 0 && Math.abs(x[5] - ya) < 40);
          })(),
          more: [...document.querySelectorAll('svg[aria-label]')].filter((e) => /More|Lainnya|Opsi|Options/i.test(e.getAttribute('aria-label')))
            .map((e) => { const r = e.getBoundingClientRect(); return [e.getAttribute('aria-label'), Math.round(r.left), Math.round(r.top), Math.round(r.width)]; }),
        }), kode);
        throw new Error('tombol ... (More) post tidak ditemukan');
      }
      await page.mouse.click(titik.x, titik.y);
      await jeda(1500, 2500);
      keluar.menu = (await teksTombol()).filter((t) => !sebelum.has(t));
      if (process.env.PIN_POTRET) await page.screenshot({ path: process.env.PIN_POTRET });
      keluar.titik = titik;
      if (mode === 'pin-lihat') return;
      if (keluar.menu.some((t) => /^(Unpin|Lepas sematan)/i.test(t))) { keluar.status = 'sudah'; return; }
      const klik = async (re) => {
        const p = await page.evaluate((src) => {
          const r = new RegExp(src, 'i');
          const el = [...document.querySelectorAll('[role="button"], [role="menuitem"], button')]
            .filter((e) => e.offsetParent && r.test((e.innerText || '').trim())).pop();
          if (!el) return null;
          const b = el.getBoundingClientRect();
          return { x: b.left + b.width / 2, y: b.top + b.height / 2 };
        }, re.source);
        if (p) await page.mouse.click(p.x, p.y);
        return !!p;
      };
      if (!(await klik(/^(Pin to profile|Pin|Sematkan( ke profil)?)$/))) throw new Error('menu Pin to profile tidak ditemukan');
      await jeda(2000, 3000);
      keluar.konfirmasi = await klik(/^(Pin|Sematkan)$/);   // dialog konfirmasi bila ada (mis. mengganti pin lama)
      await jeda(3000, 4000);
      await page.goto(`https://www.threads.com/@${AKUN}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
      await jeda(5000, 7000);
      const t = await page.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
      const i = t.search(/Pinned|Disematkan/);
      keluar.profil_pin = i >= 0 ? t.slice(i, i + 160) : null;
      keluar.status = i >= 0 ? 'disematkan' : 'tidak terbukti';
      return;
    }
    if (mode === 'potret') {
      // potret foto profil yang tampil sekarang (bukti foto sudah berganti), tanpa membuka Edit profile
      browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
      page = await browser.contexts()[0].newPage();
      await page.goto(`https://www.threads.com/@${AKUN}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
      await jeda(5000, 7000);
      await page.locator(`img[alt="${AKUN}'s profile picture"]`).first().screenshot({ path: berkas });
      keluar.potret = berkas;
      return;
    }
    const teks = mode === 'bio' ? fs.readFileSync(berkas, 'utf8').replace(/\r/g, '').trim() : null;
    if (mode === 'bio' && (!teks || teks.length > 150)) throw new Error('teks bio kosong atau > 150 karakter');
    if (mode === 'foto' && !fs.existsSync(berkas || '')) throw new Error('berkas foto tidak ada');
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    page = await browser.contexts()[0].newPage();
    await bukaEdit(page, keluar);
    keluar.dialog_awal = await dialog(page);

    if (mode === 'minat-hapus') {
      // minat-hapus "a,b": klik tombol hapus (ikon minus) di baris minat tersimpan yang namanya PERSIS sama. Langsung tersimpan.
      if (!(await bukaMinat(page))) throw new Error('baris Interests tidak ditemukan');
      keluar.panel_minat = await teksMinat(page);
      const daftar = (berkas || '').split(',').map((s) => s.trim()).filter(Boolean);
      if (!daftar.length) throw new Error('daftar minat kosong');
      keluar.dihapus = [];
      for (const nama of daftar) {
        const titik = await page.evaluate((nama) => {
          const n = nama.toLowerCase();
          const kolom = document.querySelector('input[placeholder="Community or topic"], input[placeholder*="topik"]');
          const bawah = kolom ? kolom.getBoundingClientRect().bottom : 0;
          // teks nama minat yang tampil sebagai baris tersimpan (di bawah kolom cari, tanpa dropdown terbuka)
          // hanya elemen yang benar-benar paling atas di layar (21 Nov: label topik "Loker" di post BELAKANG panel ikut cocok)
          const atas = (e) => {
            const r = e.getBoundingClientRect();
            const h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return h && (e.contains(h) || h.contains(e));
          };
          const teks = [...document.querySelectorAll('div, span')].filter((e) => {
            const r = e.getBoundingClientRect();
            return e.offsetParent && r.top >= bawah && (e.innerText || '').trim().toLowerCase() === n && e.children.length === 0 && atas(e);
          })[0];
          if (!teks) return null;
          const rt = teks.getBoundingClientRect();
          const yt = rt.top + rt.height / 2;
          // tombol tanpa teks di baris yang sama, di kanan nama (ikon minus)
          const tombol = [...document.querySelectorAll('[role="button"], button')].filter((e) => {
            const r = e.getBoundingClientRect();
            return r.width > 0 && r.width <= 48 && !(e.innerText || '').trim() && r.left > rt.right && Math.abs((r.top + r.height / 2) - yt) < 20 && atas(e);
          }).sort((x, y) => x.getBoundingClientRect().left - y.getBoundingClientRect().left)[0];
          if (!tombol) return null;
          const r = tombol.getBoundingClientRect();
          return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
        }, nama);
        if (titik) await page.mouse.click(titik.x, titik.y);
        keluar.dihapus.push({ nama, ok: !!titik });
        await jeda(2500, 4000);
        keluar.panel_setelah = await teksMinat(page);
      }
      if (process.env.MINAT_POTRET) await page.screenshot({ path: process.env.MINAT_POTRET });
      return;
    }

    if (mode === 'minat-lihat' || mode === 'minat') {
      if (!(await bukaMinat(page))) throw new Error('baris Interests tidak ditemukan');
      keluar.panel_minat = await teksMinat(page);
      if (mode === 'minat-lihat' && process.env.MINAT_POTRET && !berkas) await page.screenshot({ path: process.env.MINAT_POTRET });
      if (mode === 'minat-lihat') {
        // ketik kata kunci di kolom cari untuk melihat saran (tidak memilih apa pun), tutup TANPA menyimpan
        if (berkas) keluar.saran_cari = (await cariMinat(page, berkas)) ? await teksMinat(page) : 'kolom cari tidak ditemukan';
        return;
      }
      // minat "a,b,c": pilih saran yang namanya PERSIS sama (tanpa beda huruf besar/kecil), satu per satu.
      // 20 Nov: memilih saran LANGSUNG tersimpan ke profil (tanpa Done). Klik hanya saran di daftar dropdown yang benar-benar
      // paling atas di layar (elementFromPoint), bukan chip profil di belakang lapisan dialog.
      const daftar = (berkas || '').split(',').map((s) => s.trim()).filter(Boolean);
      if (!daftar.length || daftar.length > 10) throw new Error('daftar minat kosong atau > 10');
      keluar.dipilih = [];
      for (const nama of daftar) {
        if (!(await cariMinat(page, nama))) throw new Error('kolom cari minat tidak ditemukan');
        const titik = await page.evaluate((nama) => {
          const n = nama.toLowerCase();
          const kolom = document.querySelector('input[placeholder="Community or topic"], input[placeholder*="topik"]');
          const bawah = kolom ? kolom.getBoundingClientRect().bottom : 0;
          const calon = [...document.querySelectorAll('div, span, [role="button"], [role="option"]')].filter((e) => {
            if (!e.offsetParent || ((e.innerText || '').split('\n')[0] || '').trim().toLowerCase() !== n) return false;
            const r = e.getBoundingClientRect();
            if (r.top < bawah || r.width < 40) return false;
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return hit && (e.contains(hit) || hit.contains(e));
          });
          const el = calon.filter((e) => !calon.some((x) => x !== e && e.contains(x))).pop();
          if (!el) return null;
          const r = el.getBoundingClientRect();
          return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
        }, nama);
        if (titik) await page.mouse.click(titik.x, titik.y);
        keluar.dipilih.push({ nama, ok: !!titik });
        await jeda(2500, 4000);
      }
      keluar.panel_setelah = await teksMinat(page);
      if (process.env.MINAT_POTRET) await page.screenshot({ path: process.env.MINAT_POTRET });
      return;
    }

    if (mode === 'lihat') {
      // Pemilih berkas dicegat (tidak muncul di layar, tidak ada berkas yang dipilih).
      page.on('filechooser', () => { keluar.foto_langsung_pemilih_berkas = true; });
      keluar.menu_foto = await bukaMenuFoto(page);
      keluar.dialog_menu = await dialog(page);
      await page.keyboard.press('Escape');
      await jeda(1000, 1500);
      if (!(await dialog(page))) await bukaEdit(page, keluar);
      const bio = await kolomBio(page);
      keluar.bio_lama = bio ? await nilai(bio) : null;
      return;
    }

    if (mode === 'bio') {
      const bio = await kolomBio(page);
      if (!bio) throw new Error('kolom Bio tidak ditemukan di dialog Edit profile');
      keluar.bio_lama = await nilai(bio);
      if (keluar.bio_lama !== teks) {
        await bio.click();
        await page.keyboard.press('Control+A');
        await page.keyboard.press('Delete');
        await jeda(400, 800);
        await page.keyboard.insertText(teks);
        await jeda(800, 1400);
        keluar.bio_diketik = await nilai(bio);
        if (keluar.bio_diketik !== teks) throw new Error('isi kolom Bio tidak sama dengan teks, batal (tidak disimpan)');
      }
      if (!(await klikDone(page, true))) throw new Error('tombol Done panel Edit bio tidak ditemukan (tidak disimpan)');
      await jeda(2000, 3000);
      const d = await dialog(page);
      if (!d || !d.teks.includes(teks.slice(0, 20))) throw new Error('bio baru tidak tampil di dialog Edit profile, batal');
    }

    if (mode === 'foto') {
      keluar.menu_foto = await bukaMenuFoto(page);
      if (!keluar.menu_foto) throw new Error('foto profil di dialog tidak ditemukan');
      const [pilih] = await Promise.all([
        page.waitForEvent('filechooser', { timeout: 15000 }),
        page.evaluate(() => {
          const el = [...document.querySelectorAll('[role="button"], [role="menuitem"], button')]
            .find((e) => e.offsetParent && /^(Upload picture|Upload photo|Unggah foto|Unggah gambar)$/i.test((e.innerText || '').trim()));
          if (!el) throw new Error('menu Upload picture tidak ditemukan');
          el.click();
        }),
      ]);
      await pilih.setFiles(path.resolve(berkas));
      await jeda(5000, 8000);
      keluar.dialog_setelah_unggah = await dialog(page);
    }

    if (!(await klikDone(page, false))) throw new Error('tombol Done dialog Edit profile tidak ditemukan (tidak disimpan)');
    await jeda(5000, 7000);
    await page.goto(`https://www.threads.com/@${AKUN}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await jeda(5000, 7000);
    const t = await page.evaluate(() => document.body.innerText);
    keluar.profil_teks = t.replace(/\s+/g, ' ').slice(0, 300);
    if (mode === 'bio') keluar.terpasang = t.replace(/\s+/g, ' ').includes(teks.replace(/\s+/g, ' ').slice(0, 40));
    if (mode === 'foto') {
      keluar.foto_profil = await page.evaluate(() => {
        const img = [...document.querySelectorAll('img')].find((i) => i.width >= 60 && i.width === i.height);
        return img ? img.src.slice(0, 160) : null;
      });
    }
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
  } finally {
    if (page && (mode === 'lihat' || mode.startsWith('minat') || mode === 'pin-lihat' || keluar.galat)) {
      await page.keyboard.press('Escape').catch(() => {});
      await jeda(600, 900);
      await page.keyboard.press('Escape').catch(() => {});
    }
    if (page) await page.close().catch(() => {});
    if (browser) await browser.close().catch(() => {});
    process.stdout.write(JSON.stringify(keluar) + '\n');
  }
}

main();
