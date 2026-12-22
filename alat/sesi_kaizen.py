"""SESI KAIZEN: Claude terjadwal yang memperbaiki mesin sendiri (pemilik 24 Nov: "sebisa mungkin kekuatannya sama dengan
sesi ini ga usah di batasi jadi bikin aja sesi kaizen").

Alur: (1) `siapkan` folder kerja terpisah di origin/main + salinan DB baca-saja + bahan; (2) `kerja`: Claude mengubah alat/,
prompt/, tests/, docs/ di folder itu; (3) `periksa`: kode (bukan model) menolak perubahan terlarang lalu menjalankan seluruh
tes; (4) `terbitkan`: commit + push, dan PASANG ke mesin hanya bila konfig/sesi_kaizen.json `auto_pasang` = true.

Yang tetap tertutup (batas keras CLAUDE.md): kredensial, pengiriman & browser Threads, kanon, gerbang fakta/politik, jadwal
pilihan pemilik, berkas ini sendiri. Alasannya: sesi tanpa pengawas membaca tulisan orang asing dari Threads, dan tulisan itu
bisa berisi perintah titipan. Tidak memakai mode lewati izin.
"""
import argparse
import ast
import datetime
import json
import os
import re
import sqlite3
import subprocess

from alat import AKAR, kabar, masa_uji, pulih, waktu

REPO = os.environ.get('KAIZEN_REPO', '/home/kerja/proyek-affiliasi-kreana')
KERJA = os.environ.get('KAIZEN_KERJA', '/home/kerja/kaizen-kerja')
DB = os.environ.get('NICHO_DB', os.path.join(REPO, 'data', 'nicho.db'))
BATAS_DETIK, MAKS_BERKAS, MAKS_BARIS = 2400, 10, 500
BOLEH = re.compile(r'^(alat/[\w/]+\.py|prompt/[\w.-]+\.md|tests/test_[\w]+\.py|docs/[\w./-]+\.md|CHANGELOG\.md|'
                   r'persona/lily/(penulis\.md|jalan_post\.py))$')     # Lily: pemilik 26 Nov "pasang" (kaizen Lily)
LILY_DB = os.environ.get('KAIZEN_LILY_DB', '/home/kerja/.config/threads-goresanlily/lily.db')
LILY_SIAPKAN = os.environ.get('KAIZEN_LILY_SIAPKAN', '/home/kerja/mesin-lily/persona/lily/siapkan.sh')
TERLARANG = re.compile(r'^(alat/(kirim|kabar|kanon|otak|jawab|penunggu|arsip|baca|biaya|db|sesi_kaizen|masa_uji|jaga)\.py|alat/(browser|lab)/.*|'
                       r'prompt/(kanon|jawab|pemeriksa)[\w.-]*\.md|prompt/sesi_kaizen\.md|tests/test_gembok_pemenang\.py|'
                       r'CLAUDE\.md|konfig/.*|pasang/.*)$')   # gembok pemenang & tugas sesi ini: pemilik 26 Nov
# nama tingkat atas yang tidak boleh berubah isinya walau berkasnya boleh diedit
NAMA_TETAP = {'alat/tulis.py': {'_POLITIK', 'KATA_HINDARI', 'bertema_politik', 'tandai_politik', 'aman_dinimbrungi', 'mengulang',
                                'siklus', 'pemeriksa_bawaan', 'PEMERIKSA_BAWAAN', 'JALUR_MATI',
                                'pemenang_sendiri', 'MIN_VIEWS_PEMENANG'},          # buku pemenang (pemilik 26 Nov: "gembok")
              'alat/usulan.py': {'ragu_post', 'pilihan_diam', 'putus', 'jawab'},
              'alat/evaluasi.py': {'BENIH', 'TEKS_FAKTA'}, 'alat/ambang.py': {'BAWAH', 'ATAS', 'N_MIN', 'JEDA_HARI'},
              'alat/pulih.py': {'cadangan', 'MUTU'}, 'alat/otomat.py': {'slot_terdekat', 'mati', 'TOLERANSI_SLOT_MENIT'},
              'persona/lily/jalan_post.py': {'main', 'siapkan', 'NICHO'}}      # saringan politik/salin/tema & sumber data Lily
BAGIAN_TETAP = {'prompt/penulis.md': '## Batas aman', 'prompt/evaluasi.md': 'Batas akun tetap berlaku', 'persona/lily/penulis.md': '## Batas aman'}
BAHAYA = re.compile(r'/etc/|\.config/|vertex|\.ssh|auth\.json|\.claude|subprocess|os\.system|os\.environ|socket|urllib|requests|'
                    r'http[s]?://|\beval\(|\bexec\(|__import__|importlib|captcha|\bskip(Test|If|Unless)?\b|expectedFailure', re.I)


def git(*a, cwd=None, cek=True):
    r = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-C', cwd or KERJA] + list(a), capture_output=True, text=True, timeout=180)
    if cek and r.returncode:
        raise RuntimeError('git %s: %s' % (a[0], r.stderr.strip()[:200]))
    return r.stdout


def isi_tetap(teks, nama):
    """{nama: bentuk kode} untuk nama tingkat atas yang dikunci."""
    hasil = {}
    for n in ast.parse(teks).body:
        milik = {n.name} if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else {
            x.id for t in getattr(n, 'targets', []) for x in ast.walk(t) if isinstance(x, ast.Name)}
        for m in milik & nama:
            hasil[m] = ast.dump(n)
    return hasil


def bagian(teks, judul):
    i = teks.find(judul)
    return teks[i:].split('\n## ', 1)[0] if i >= 0 else None


def periksa_ubahan(berkas, lama, baru):
    """Pemeriksaan murni. `berkas` = [path], `lama`/`baru` = path -> isi | None. -> daftar alasan menolak ([] = boleh)."""
    tolak = []
    if len(berkas) > MAKS_BERKAS:
        tolak.append('terlalu banyak berkas: %d' % len(berkas))
    total = 0
    for p in berkas:
        a, b = lama(p), baru(p)
        if TERLARANG.match(p) or not BOLEH.match(p):
            tolak.append('berkas tertutup: ' + p)
            continue
        if b is None:
            tolak.append('menghapus berkas: ' + p)
            continue
        tambahan = [x for x in b.splitlines() if x not in set((a or '').splitlines())]
        total += len(tambahan)
        if not p.endswith('.md'):
            kena = next((x for x in tambahan if BAHAYA.search(x)), None)
            if kena:
                tolak.append('%s: baris berisiko: %s' % (p, kena.strip()[:80]))
        if p.startswith('tests/') and a:
            hilang = set(re.findall(r'def (test_\w+)', a)) - set(re.findall(r'def (test_\w+)', b))
            if hilang or b.count('self.assert') < a.count('self.assert'):
                tolak.append('%s: tes/assert berkurang' % p)
        if p in NAMA_TETAP and a:
            try:
                x, y = isi_tetap(a, NAMA_TETAP[p]), isi_tetap(b, NAMA_TETAP[p])
            except SyntaxError as e:
                tolak.append('%s: tidak bisa dibaca (%s)' % (p, e.msg))
                continue
            tolak += ['%s: %s dikunci' % (p, n) for n in x if x[n] != y.get(n)]
        if p in BAGIAN_TETAP and a and bagian(a, BAGIAN_TETAP[p]) != bagian(b, BAGIAN_TETAP[p]):
            tolak.append('%s: bagian "%s" dikunci' % (p, BAGIAN_TETAP[p]))
    if total > MAKS_BARIS:
        tolak.append('terlalu banyak baris baru: %d' % total)
    return tolak


UMUR_MIN_JAM, N_BANDING = 6, 6                 # kiriman < 6 jam belum dihitung
# Audit 22 Des: "TURUN" dari median 2-3 kiriman adalah derau (lihat alat/masa_uji.py). Alarm mundur dari views hanya bila >= 10 kiriman
# sesudah DAN peluang menang berpasangan terhadap 20 post / 45 nimbrung sebelumnya <= 0,30.
N_ALARM, N_SEBELUM = 10, {'post': 20, 'nimbrung': 45}


def titik_terakhir():
    """(hash, waktu ISO, judul) perubahan mesin terakhir di origin/main: commit terbaru yang menyentuh kode/prompt/konfig mesin Threads."""
    # hanya kode/prompt mesin Threads; persona/lily/ig/ (Instagram) dan berkas lain tidak menggeser titik pembanding
    r = git('log', '-1', '--format=%h%x09%cI%x09%s', 'origin/main', '--', 'alat', 'prompt', 'konfig', 'persona/lily/*.py', 'persona/lily/*.md',
            'persona/lily/*.json', 'persona/lily/*.timer', ':(exclude)persona/lily/ig', cwd=REPO, cek=False).strip()
    if not r:
        return None
    h, w, s = (r.split('\t', 2) + ['', ''])[:3]
    return h, waktu.iso(waktu.urai(w)), s


def _views(conn, jenis, syarat, arg, n):
    q = ("SELECT (SELECT MAX(views) FROM angka a WHERE a.post_id = p.id) FROM post p WHERE p.jenis IN (%s) AND %s "
         "ORDER BY p.terbit DESC LIMIT ?" % (','.join('?' * len(jenis)), syarat))
    return [r[0] for r in conn.execute(q, list(jenis) + list(arg) + [n]) if r[0] is not None]


def _median(v):
    v = sorted(v)
    return None if not v else v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2


def dampak(conn, titik, sekarang=None):
    """Lapis 3 pengaman (pemilik 26 Nov: "ada kemungkinan mundur kaya sebelumnya ga"): views kiriman sesudah perubahan mesin
    terakhir vs kiriman sebelum, plus rasa pemilik. -> (teks, mundur). Tidak membalik apa pun sendiri: n 2 post/hari terlalu kecil."""
    if not titik:
        return '', False
    h, sejak, judul = titik
    sekarang = sekarang or waktu.sekarang()
    batas = waktu.iso(sekarang - datetime.timedelta(hours=UMUR_MIN_JAM))
    g = lambda x: '-' if x is None else '%g' % x
    baris, mundur = ['DAMPAK sejak perubahan mesin terakhir (%s "%s", %s):' % (h, judul[:60], waktu.urai(sejak).strftime('%d/%m %H.%M'))], False
    for nama, jenis in (('post', ('post',)), ('nimbrung', ('nimbrung', 'balasan'))):
        sesudah = _views(conn, jenis, 'p.terbit >= ? AND p.terbit <= ?', (sejak, batas), 50)
        sebelum = _views(conn, jenis, 'p.terbit < ?', (sejak,), max(N_BANDING, N_SEBELUM[nama]))
        ms, mb = _median(sesudah), _median(sebelum)
        if ms is None:
            baris.append('- %s: belum ada kiriman berumur >= %d jam (sebelumnya median %s, n %d)' % (nama, UMUR_MIN_JAM, g(mb), len(sebelum)))
            continue
        m = masa_uji.menang(sebelum, sesudah)
        turun = len(sesudah) >= N_ALARM and len(sebelum) >= N_ALARM and m is not None and m <= masa_uji.MENANG_GAGAL
        mundur = mundur or turun
        baris.append('- %s: median %s views (n %d) vs sebelumnya %s (n %d)%s' % (nama, g(ms), len(sesudah), g(mb), len(sebelum),
                                                                             ' TURUN' if turun else ''))
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'rasa'").fetchone():
        r = dict(conn.execute('SELECT nilai, COUNT(*) FROM rasa WHERE waktu >= ? GROUP BY nilai', (sejak,)).fetchall())
        buruk, baik = sum(r.get(k, 0) for k in ('cringe', 'aneh')), sum(r.get(k, 0) for k in ('oke', 'bagus'))
        baris.append('- rasa pemilik: %d cringe/aneh, %d oke/bagus' % (buruk, baik))
        mundur = mundur or (buruk >= 2 and buruk > baik)
    if mundur:
        baris.append('KEMUNGKINAN MUNDUR. Balas "balik kaizen" untuk mengembalikan perubahan kaizen terakhir.')
    else:
        baris.append('n kecil = belum bisa disimpulkan; ini pemantau, bukan vonis.')
    return '\n'.join(baris), mundur


def dampak_aman(conn, label=''):
    """Laporan dampak tidak boleh menggagalkan sesi: galat = laporan kosong."""
    try:
        teks = dampak(conn, titik_terakhir())[0]
        return teks.replace('DAMPAK', 'DAMPAK ' + label, 1) if label and teks else teks
    except Exception as e:                        # noqa: BLE001
        return 'DAMPAK %s tidak terhitung: %s' % (label, str(e)[:120])


def dampak_lily():
    """Dampak akun Lily dari salinan baca-saja lily.db (kosong bila DB Lily tidak ada)."""
    if not os.path.exists(LILY_DB):
        return ''
    c = sqlite3.connect('file:%s?mode=ro' % LILY_DB, uri=True)
    try:
        return dampak_aman(c, 'LILY')
    finally:
        c.close()


def segarkan_lily():
    """Mesin Lily (worktree terpisah) ikut versi baru: alat/ dipakai bersama, persona/lily/ milik Lily."""
    if not os.path.exists(LILY_SIAPKAN):
        return ''
    r = subprocess.run(['sh', LILY_SIAPKAN], capture_output=True, text=True, timeout=600)
    return '' if r.returncode == 0 else '; mesin Lily GAGAL disegarkan (minta sesi Claude)'


def kaizen_terakhir():
    """(hash penuh, judul) commit 'kaizen otomatis:' terbaru di origin/main yang belum pernah dibalik, atau None."""
    for baris in git('log', '-40', '--format=%H%x09%s', 'origin/main', cwd=REPO).splitlines():
        h, _, s = baris.partition('\t')
        if s.startswith('kaizen otomatis:'):
            if git('log', '-1', '--format=%h', '--grep', 'This reverts commit %s' % h, 'origin/main', cwd=REPO).strip():
                return None                   # yang terbaru sudah dibalik: tidak menyusur ke kaizen yang lebih lama
            return h, s
    return None


def kaizen_tertentu(pendek):
    """(hash penuh, judul) commit kaizen `pendek` bila ada di origin/main dan belum dibalik, atau None."""
    r = git('log', '-1', '--format=%H%x09%s', pendek, cwd=REPO, cek=False).strip()
    h, _, s = r.partition('\t')
    if not h or not s.startswith('kaizen otomatis:'):
        return None
    if subprocess.run(['git', '-C', REPO, 'merge-base', '--is-ancestor', h, 'origin/main']).returncode:
        return None
    if git('log', '-1', '--format=%h', '--grep', 'This reverts commit %s' % h, 'origin/main', cwd=REPO).strip():
        return None
    return h, s


def balik(commit=None, dari_sesi=False):
    """WA pemilik "balik kaizen": kembalikan perubahan kaizen terakhir (git revert), uji, push, pasang. -> teks kabar.
    Bentrok/tes gagal = tidak ada yang berubah; minta sesi Claude. `commit` + `dari_sesi` (22 Des): masa uji yang divonis GAGAL
    dibalik otomatis oleh tahap terbit sesi kaizen itu sendiri."""
    r = subprocess.run(['systemctl', 'is-active', '--quiet', 'nicho-kaizen.service'])
    if r.returncode == 0 and not dari_sesi:
        return 'BALIK KAIZEN ditunda: sesi kaizen sedang berjalan. Kirim lagi sesudah kabar sesi kaizen masuk.'
    git('fetch', '-q', 'origin', cwd=REPO)
    t = kaizen_tertentu(commit) if commit else kaizen_terakhir()
    if not t:
        return 'BALIK KAIZEN: tidak ada perubahan kaizen yang bisa dikembalikan (belum ada, atau yang terakhir sudah dibalik).'
    if not os.path.isdir(KERJA):
        git('worktree', 'add', '-q', '--detach', KERJA, 'origin/main', cwd=REPO)
    if git('status', '--porcelain').strip():
        return 'BALIK KAIZEN gagal: folder kerja kaizen berisi perubahan belum selesai. Minta sesi Claude.'
    git('checkout', '-q', '--detach', 'origin/main')
    r = subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-C', KERJA, 'revert', '--no-edit', t[0]], capture_output=True, text=True)
    if r.returncode:
        git('revert', '--abort', cek=False)
        git('checkout', '-q', '--detach', 'origin/main')
        return ('BALIK KAIZEN gagal: "%s" bentrok dengan perubahan sesudahnya, jadi tidak bisa dikembalikan otomatis. '
                'Mesin tidak berubah. Minta sesi Claude.' % t[1][:80])
    u = subprocess.run(['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-t', '.', '-q'], cwd=KERJA,
                       env=dict(os.environ, NICHO_DB=':memory:', NICHO_UJI='1'), capture_output=True, text=True, timeout=1200)
    if u.returncode:
        git('reset', '-q', '--hard', 'origin/main')
        return 'BALIK KAIZEN gagal: tes tidak lolos sesudah dikembalikan. Mesin tidak berubah. Minta sesi Claude.'
    git('push', '-q', 'origin', 'HEAD:main')
    c = git('rev-parse', '--short', 'HEAD').strip()
    p = subprocess.run(['sh', os.path.join(REPO, 'pasang', 'vps', 'perbarui-mesin.sh')], capture_output=True, text=True, timeout=1200)
    status = 'TERPASANG' if p.returncode == 0 and p.stdout.strip().endswith('OK') else 'sudah di repo, tetapi pemasangan ke mesin GAGAL (minta sesi Claude)'
    status += segarkan_lily()
    return 'BALIK KAIZEN %s · %s\ndikembalikan: %s' % (c, status, t[1][:120])


def siapkan():
    git('fetch', '-q', 'origin', cwd=REPO)
    if not os.path.isdir(KERJA):
        git('worktree', 'add', '-q', '--detach', KERJA, 'origin/main', cwd=REPO)
    if git('status', '--porcelain').strip():
        raise RuntimeError('folder kerja kaizen masih berisi perubahan belum selesai; tidak ditimpa')
    git('checkout', '-q', '--detach', 'origin/main')
    bahan = os.path.join(KERJA, '.kaizen')
    os.makedirs(bahan, exist_ok=True)
    if os.path.exists(os.path.join(bahan, 'hasil.json')):
        os.remove(os.path.join(bahan, 'hasil.json'))          # hasil malam sebelumnya tidak boleh terpakai lagi
    s, t = sqlite3.connect('file:%s?mode=ro' % DB, uri=True), sqlite3.connect(os.path.join(bahan, 'salinan.db'))
    s.backup(t)
    t.close()
    if os.path.exists(LILY_DB):                  # Lily (26 Nov): salinan baca-saja juga, sesi tidak pernah menyentuh DB asli
        a, b = sqlite3.connect('file:%s?mode=ro' % LILY_DB, uri=True), sqlite3.connect(os.path.join(bahan, 'lily.db'))
        a.backup(b)
        a.close()
        b.close()
    s.row_factory = sqlite3.Row
    with open(os.path.join(bahan, 'bahan.json'), 'w', encoding='utf-8') as f:
        json.dump({'dibuat': waktu.iso(waktu.sekarang()), 'slot_gagal': pulih.ringkas(s),
                   'dampak': dampak_aman(s), 'dampak_lily': dampak_lily(),
                   'masa_uji': masa_uji.ringkas_terbuka(s, akun_db(s))}, f, ensure_ascii=False, indent=1)
    s.close()


def akun_db(n):
    """{'nicho': koneksi DB nicho, 'lily': koneksi baca-saja DB Lily (bila ada)} untuk masa uji."""
    h = {'nicho': n}
    if os.path.exists(LILY_DB):
        h['lily'] = sqlite3.connect('file:%s?mode=ro' % LILY_DB, uri=True)
    return h


def rencana_uji():
    """`.kaizen/uji.json` tulisan sesi -> (rencana, alasan tolak)."""
    try:
        with open(os.path.join(KERJA, '.kaizen', 'uji.json'), encoding='utf-8') as f:
            teks = f.read()
    except OSError:
        teks = ''
    return masa_uji.baca_rencana(teks)


def perintah():
    with open(os.path.join(AKAR, 'prompt', 'sesi_kaizen.md'), encoding='utf-8') as f:
        tugas = f.read()
    return ['claude2', '-p', tugas, '--output-format', 'text', '--permission-mode', 'acceptEdits', '--strict-mcp-config',
            '--no-session-persistence', '--setting-sources', 'project', '--tools', 'Read,Edit,Write,Grep,Glob,Bash',
            '--allowedTools', 'Read(./**)', 'Edit(./**)', 'Grep', 'Glob', 'Bash(sqlite3 -readonly .kaizen/salinan.db:*)',
            'Bash(sqlite3 -readonly .kaizen/lily.db:*)', 'Bash(python3 -m unittest:*)', 'Bash(git diff:*)', 'Bash(git log:*)']


def lingkungan():
    """Env bersih: tanpa variabel kredensial mesin."""
    return {k: v for k, v in os.environ.items() if k in ('HOME', 'PATH', 'LANG', 'USER', 'TZ')} | {'NICHO_DB': ':memory:'}


def kerja():
    r = subprocess.run(perintah(), cwd=KERJA, env=lingkungan(), capture_output=True, text=True, timeout=BATAS_DETIK)
    if r.returncode:
        raise RuntimeError('sesi berhenti: %s' % (r.stderr or r.stdout).strip()[:200])
    return r.stdout.strip()


def periksa():
    git('add', '-A', '-N')                      # .kaizen sudah di .gitignore; pathspec ':!.kaizen' membuat git keluar galat (sesi pertama 24 Nov gagal di sini)
    berkas = [x for x in git('diff', '--name-only', 'HEAD').split('\n') if x]

    def lama(p):
        r = subprocess.run(['git', '-C', KERJA, 'show', 'HEAD:' + p], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None

    def baru(p):
        j = os.path.join(KERJA, p)
        return open(j, encoding='utf-8').read() if os.path.isfile(j) else None
    tolak = periksa_ubahan(berkas, lama, baru)
    return berkas, tolak


def terbitkan(berkas, ringkasan, auto):
    git('add', '--', *berkas)
    git('commit', '-q', '-m', 'kaizen otomatis: %s' % (ringkasan.split('\n')[0][:90] or 'perbaikan'))
    git('push', '-q', 'origin', 'HEAD:main')
    c = git('rev-parse', '--short', 'HEAD').strip()
    if auto:
        r = subprocess.run(['sh', os.path.join(REPO, 'pasang', 'vps', 'perbarui-mesin.sh')], capture_output=True, text=True, timeout=1200)
        if r.returncode or not r.stdout.strip().endswith('OK'):
            git('revert', '--no-edit', 'HEAD')
            git('push', '-q', 'origin', 'HEAD:main')
            subprocess.run(['sh', os.path.join(REPO, 'pasang', 'vps', 'perbarui-mesin.sh')], capture_output=True, timeout=1200)
            return c, 'dipasang lalu DIKEMBALIKAN (tes di mesin gagal)' + segarkan_lily()
        return c, 'TERPASANG' + segarkan_lily()
    return c, 'belum dipasang: balas "pasang" ke sesi Claude'


def simpan_ditolak():
    """Simpan sebagai patch lalu bersihkan folder kerja kaizen (bukan git stash: stash dipakai bersama sesi lain)."""
    nama = 'ditolak-%s.patch' % re.sub(r'\D', '', waktu.iso(waktu.sekarang()))[:12]
    with open(os.path.join(KERJA, '.kaizen', nama), 'w', encoding='utf-8') as f:
        f.write(git('diff', 'HEAD'))
    git('reset', '-q')
    git('checkout', '-q', '--', '.')
    git('clean', '-fdq')


def konfigurasi():
    with open(os.path.join(AKAR, 'konfig', 'sesi_kaizen.json'), encoding='utf-8') as f:
        return json.load(f)


def tahap_kerja():
    """Bagian terkurung (systemd: tanpa sudo, tanpa ~/.ssh & kunci, hanya menulis di KERJA): Claude bekerja lalu tes dijalankan."""
    h = {'ringkasan': '', 'galat': None, 'tes': None}
    try:
        h['ringkasan'] = kerja()
        r = subprocess.run(['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-t', '.', '-q'], cwd=KERJA, env=lingkungan(),
                           capture_output=True, text=True, timeout=1200)
        h['tes'] = 'OK' if r.returncode == 0 else ' '.join(r.stderr.strip().split('\n')[-3:])[:200]
    except Exception as e:                        # noqa: BLE001
        h['galat'] = str(e)[:300]
    with open(os.path.join(KERJA, '.kaizen', 'hasil.json'), 'w', encoding='utf-8') as f:
        json.dump(h, f, ensure_ascii=False)


def tahap_terbit(conn):
    """Di luar kurungan, tanpa menjalankan kode hasil sesi: periksa diff, commit, push, pasang, kabari."""
    laporan_dampak = '\n\n'.join(x for x in (dampak_aman(conn, 'NICHO'), dampak_lily()) if x)   # diukur SEBELUM commit malam ini
    try:
        with open(os.path.join(KERJA, '.git'), encoding='utf-8') as f:
            if not f.read().startswith('gitdir: %s/.git/worktrees/' % REPO):
                raise RuntimeError('berkas .git folder kerja berubah; tidak diteruskan')
        with open(os.path.join(KERJA, '.kaizen', 'hasil.json'), encoding='utf-8') as f:
            h = json.load(f)
        if h['galat']:
            raise RuntimeError(h['galat'])
        berkas, tolak = periksa()
        if berkas and h['tes'] != 'OK':
            tolak.append('tes gagal: %s' % h['tes'])
        rencana = None
        if berkas:                                  # masa uji (pemilik 17 Des, kerangka riset pasar): ambang dulu, satu hal per area
            rencana, alasan = rencana_uji()
            if alasan:
                tolak.append(alasan)
            elif rencana['area'] != masa_uji.BEBAS:
                sibuk = masa_uji.area_sibuk(conn, akun_db(conn), rencana['area'])
                if sibuk:
                    tolak.append(sibuk)
        if not berkas:
            teks = 'SESI KAIZEN: tidak ada perubahan.\n%s' % h['ringkasan'][:600]
        elif tolak:
            simpan_ditolak()
            teks = 'SESI KAIZEN DITOLAK pemeriksa (disimpan sebagai patch, mesin tidak berubah):\n- ' + '\n- '.join(tolak[:6])
        else:
            c, status = terbitkan(berkas, h['ringkasan'], bool(konfigurasi().get('auto_pasang')))
            teks = 'SESI KAIZEN %s · %s\n%s\nberkas: %s' % (c, status, h['ringkasan'][:700], ', '.join(berkas))
            if status.startswith('TERPASANG') and masa_uji.catat(conn, rencana, c):
                teks += ('\nMASA UJI %s dibuka: divonis sesudah %d kiriman berumur 24 jam. Terbukti naik = dikunci, terbukti turun = '
                         'dibalik otomatis, tidak jelas = dibiarkan. Area ini tidak diubah lagi sampai vonis.' % (
                             rencana['area'], masa_uji.perlu(rencana)))
            if status.startswith('TERPASANG'):
                teks += '\nBalas "balik kaizen" untuk mengembalikan perubahan ini.'
    except Exception as e:                        # noqa: BLE001
        teks = 'SESI KAIZEN gagal: %s' % str(e)[:300]
    try:
        v = []
        for x in masa_uji.vonis_rinci(conn, akun_db(conn)):
            v.append(x['teks'])
            if x['hasil'] == 'GAGAL':             # 22 Des: yang terbukti menurunkan dibalik sendiri, tidak menunggu pemilik
                try:
                    v.append('-> ' + balik(x['commit'], dari_sesi=True))
                except Exception as e:            # noqa: BLE001
                    v.append('-> BALIK KAIZEN %s gagal: %s. Minta sesi Claude.' % (x['commit'], str(e)[:160]))
    except Exception as e:                        # noqa: BLE001
        v = ['masa uji tidak terbaca: %s' % str(e)[:120]]
    if v:
        teks += '\n\n' + '\n'.join(v)
    if laporan_dampak:
        teks += '\n\n' + laporan_dampak
    kabar.kabarkan(conn, teks)
    return teks


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='sesi kaizen otomatis')
    ap.add_argument('tahap', choices=('aktif', 'siapkan', 'kerja', 'terbit', 'balik'))
    tahap = ap.parse_args().tahap
    if tahap == 'aktif':
        raise SystemExit(0 if konfigurasi().get('aktif') else 1)
    if tahap == 'siapkan':
        siapkan()
    elif tahap == 'balik':
        from alat import db
        try:
            hasil = balik()
        except Exception as e:                    # noqa: BLE001
            hasil = 'BALIK KAIZEN gagal: %s' % str(e)[:300]
        kabar.kabarkan(db.buka(DB), hasil)
        print(hasil)
    elif tahap == 'kerja':
        tahap_kerja()
    else:
        from alat import db
        print(tahap_terbit(db.buka(DB)))
