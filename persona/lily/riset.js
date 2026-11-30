const { chromium } = require(process.argv[2]); const fs = require('fs');
(async () => {
  const b = await chromium.launchPersistentContext(process.argv[4], { executablePath: process.argv[3], headless: true, args: ['--no-sandbox'], locale: 'id-ID' });
  const p = await b.newPage(); const semua = [];
  for (const kata of process.argv.slice(6)) {
    try {
      await p.goto('https://www.threads.com/search?q=' + encodeURIComponent(kata) + '&serp_type=default', { waitUntil: 'domcontentloaded', timeout: 45000 });
      await p.waitForTimeout(8000); await p.mouse.wheel(0, 2500); await p.waitForTimeout(4000);
      const t = await p.evaluate(() => document.body.innerText);
      if (/captcha|confirm you|verify you/i.test(t.slice(0, 3000))) { console.log('verifikasi, berhenti di', kata); break; }
      const r = await p.evaluate(() => [...document.querySelectorAll('time[datetime]')].map((tm) => {
        let n = tm; for (let i = 0; i < 14 && n.parentElement; i++) { if (n.parentElement.querySelectorAll('time[datetime]').length > 1) break; n = n.parentElement; }
        const a = tm.closest('a'); return { url: a ? a.getAttribute('href').split('?')[0] : null, waktu: tm.getAttribute('datetime'), teks: n.innerText };
      }));
      r.forEach((x) => semua.push({ kata, ...x }));
    } catch (e) { console.log(kata, 'galat', String(e.message).split('\n')[0].slice(0, 80)); }
    await p.waitForTimeout(24000 + Math.random() * 9000);
  }
  fs.writeFileSync(process.argv[5], JSON.stringify(semua)); console.log('baris', semua.length); await b.close();
})();
