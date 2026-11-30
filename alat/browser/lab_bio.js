// Isi bio akun lab (Chrome lab CDP 9224). HANYA atas perintah pemilik per kejadian (CLAUDE.md: mesin tidak mengedit profil
// tanpa perintah pemilik). Pemilik 16 Nov: "isi bio" (label affiliate di bio, CLAUDE.md "label affiliate jujur di bio").
//
//   node alat/browser/lab_bio.js lihat              buka Edit profile, catat isi kolom Bio, tutup tanpa menyimpan
//   node alat/browser/lab_bio.js isi <berkas teks>  isi kolom Bio (hanya kolom itu), klik Done, cek ulang di profil
//
// Bio yang sudah berisi teks lain = BERHENTI (tidak menimpa tulisan pemilik). Keluaran: satu baris JSON.
const fs = require('fs');
const { chromium } = require('playwright-core');
const { tutupCookie } = require('./lab_kirim.js');

const CDP = process.env.NICHO_CDP || 'http://127.0.0.1:9224';
const AKUN = (process.env.LAB_AKUN || 'sintenasmanee_').replace(/^@/, '');
const jeda = (min, maks) => new Promise((r) => setTimeout(r, min + Math.random() * (maks - min)));

async function bukaEdit(page, keluar) {
  await page.goto(`https://www.threads.com/@${AKUN}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await jeda(5000, 7000);
  keluar.cookie = await tutupCookie(page);
  const ok = await page.evaluate(() => {
    const el = [...document.querySelectorAll('[role="button"]')].find((e) => (e.innerText || '').trim() === 'Edit profile' && e.offsetParent);
    if (!el) return false;
    el.click();
    return true;
  });
  if (!ok) throw new Error('tombol Edit profile tidak ditemukan');
  await jeda(2500, 3500);
}

// Dialog Edit profile (16 Nov): baris "Bio / + Write bio" adalah tombol; mengkliknya membuka panel "Edit bio" berisi
// textarea (placeholder "Write a bio…") dan tombol Done milik panel itu. Done yang kedua menyimpan profil.
async function kolomBio(page) {
  const buka = await page.evaluate(() => {
    const d = [...document.querySelectorAll('[role="dialog"]')].pop();
    const el = d && [...d.querySelectorAll('[role="button"]')].find((e) => /^Bio\s/.test((e.innerText || '').trim()));
    if (!el) return false;
    el.click();
    return true;
  });
  if (!buka) return null;
  await jeda(2000, 3000);
  if (!/Edit bio/.test(await page.evaluate(() => document.body.innerText))) return null;
  return page.$('textarea[placeholder^="Write a bio"]');
}

// Klik tombol "Done" ke-n (0 = milik panel Edit bio, terakhir = milik dialog Edit profile).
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

const nilai = (el) => el.evaluate((e) => (e.value !== undefined ? e.value : e.innerText || '').trim());

async function main() {
  const [mode, berkas] = process.argv.slice(2);
  const keluar = { mode, akun: AKUN };
  let browser;
  let page;
  try {
    if (!['lihat', 'isi'].includes(mode)) throw new Error('pakai: lihat | isi <berkas teks>');
    const teks = mode === 'isi' ? fs.readFileSync(berkas, 'utf8').replace(/\r/g, '').trim() : null;
    if (mode === 'isi' && (!teks || teks.length > 150)) throw new Error('teks bio kosong atau > 150 karakter');
    browser = await chromium.connectOverCDP(CDP, { timeout: 45000 });
    page = await browser.contexts()[0].newPage();
    await bukaEdit(page, keluar);
    const bio = await kolomBio(page);
    if (!bio) throw new Error('kolom Bio tidak ditemukan di dialog Edit profile');
    keluar.bio_lama = await nilai(bio);
    if (mode === 'lihat') {
      await page.keyboard.press('Escape');
      await jeda(800, 1200);
      await page.keyboard.press('Escape');
      return;
    }
    if (keluar.bio_lama && keluar.bio_lama !== teks) throw new Error('bio sudah berisi teks lain, tidak ditimpa: ' + keluar.bio_lama);
    if (keluar.bio_lama !== teks) {
      await bio.click();
      await jeda(400, 800);
      await page.keyboard.insertText(teks);
      await jeda(800, 1400);
      keluar.bio_diketik = await nilai(bio);
      if (keluar.bio_diketik !== teks) throw new Error('isi kolom Bio tidak sama dengan teks, batal (tidak disimpan)');
    }
    if (!(await klikDone(page, true))) throw new Error('tombol Done panel Edit bio tidak ditemukan (tidak disimpan)');
    await jeda(2000, 3000);
    keluar.ringkasan_profil = (await page.evaluate(() => ([...document.querySelectorAll('[role="dialog"]')].pop() || {}).innerText || ''))
      .replace(/\s+/g, ' ').slice(0, 200);
    if (!keluar.ringkasan_profil.includes(teks.slice(0, 20))) throw new Error('bio tidak tampil di dialog Edit profile, batal');
    if (!(await klikDone(page, false))) throw new Error('tombol Done dialog Edit profile tidak ditemukan (tidak disimpan)');
    await jeda(4000, 6000);
    await page.goto(`https://www.threads.com/@${AKUN}`, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await jeda(5000, 7000);
    const t = await page.evaluate(() => document.body.innerText);
    keluar.terpasang = t.includes(teks);
  } catch (e) {
    keluar.galat = String(e && e.message ? e.message : e).slice(0, 300);
    if (page) await page.keyboard.press('Escape').catch(() => {});
  } finally {
    if (page) await page.close().catch(() => {});
    if (browser) await browser.close().catch(() => {});
    process.stdout.write(JSON.stringify(keluar) + '\n');
  }
}

main();
