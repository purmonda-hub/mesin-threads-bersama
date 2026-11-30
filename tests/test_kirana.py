"""Kirana ber-otak (alat/kirana.py): pembantu kueri baca-saja, argumen `claude2` per mode, perutean pesan WA, alur
selidik -> cara lama, dan alur perbaiki -> usul -> pasang/buang. Tanpa AI, git, sudo, atau jaringan sungguhan: semua
proses lewat pelaksana tiruan."""
import datetime as dt
import io
import json
import os
import sqlite3
import subprocess
import tempfile
import unittest
from unittest import mock

from alat import AKAR, db, kabar, kirana, usulan, waktu
from alat.lab import wa
from alat.otak import POLA_LIMIT, OtakGagal

SEKARANG = dt.datetime(2026, 11, 10, 10, 0, tzinfo=waktu.WIB)
CABANG = 'kirana/261110-1000'
TES_LULUS = (0, '', '.....\n' + '-' * 70 + '\nRan 331 tests in 9.123s\n\nOK\n')
TES_GAGAL = (1, '', 'F....\n' + '-' * 70 + '\nRan 331 tests in 9.123s\n\nFAILED (failures=1)\n')
PUSH_DITOLAK = (" ! [rejected]        HEAD -> main (fetch first)\n"
                "error: failed to push some refs to 'https://x-token-rahasia@github.com/a/b.git'\n")


def isi_kabar(conn):
    return [(r['akun'], r['teks']) for r in conn.execute('SELECT akun, teks FROM kabar ORDER BY id')]


class AgenTiruan:
    def __init__(self, jawab='akar masalah: batas CDP terlalu pendek. diubah: alat/kabar.py + tes. risiko: kecil.',
                 galat=None):
        self.jawab, self.galat, self.tanya_ke = jawab, galat, []

    def tanya(self, sistem, pesan):
        self.tanya_ke.append((sistem, pesan))
        if self.galat:
            raise self.galat
        return {'teks': self.jawab, 'jalur': 'tiruan'}


class OtakTiruan:
    def __init__(self, jawab='jawaban cara lama', galat=None):
        self.jawab, self.galat, self.tanya_ke = jawab, galat, []

    def tanya(self, sistem, pesan, keperluan=''):
        self.tanya_ke.append((sistem, pesan, keperluan))
        if self.galat:
            raise self.galat
        return {'teks': self.jawab, 'jalur': 'tiruan'}


class Pelaksana:
    """Pengganti `kirana.jalankan_proses`: mencatat semua perintah dan menjawab seperti git/unittest/skrip pasang."""

    def __init__(self, n_commit='1', kepala='abc1234def5678', berkas=('alat/kabar.py', 'tests/test_kabar.py'),
                 tes=TES_LULUS, push=(0,), main_maju=False, rebase=0, kotor='', cabang_palsu=None,
                 perbarui=(0, '02b34b9 pesan commit\nOK\n', ''), lab=(0, '02b34b9 pesan commit\nOK\n', '')):
        self.n_commit, self.kepala, self.berkas, self.tes, self.push = n_commit, kepala, berkas, tes, push
        self.main_maju, self.rebase, self.kotor, self.cabang_palsu = main_maju, rebase, kotor, cabang_palsu
        self.perbarui, self.lab = perbarui, lab
        self.panggilan, self.cabang, self.n_push = [], None, 0

    def __call__(self, perintah, masukan='', cwd=None, batas=0, env=None):
        p = list(perintah)
        self.panggilan.append({'p': p, 'cwd': cwd, 'env': env})
        if p[0] == 'git':
            a = p[3:]
            if '-B' in a:
                self.cabang = a[a.index('-B') + 1]
            if a[0] == 'rev-list':
                return 0, self.n_commit + '\n', ''
            if a[:2] == ['rev-parse', '--abbrev-ref']:
                return 0, (self.cabang_palsu or self.cabang or '') + '\n', ''
            if a[0] == 'rev-parse':
                return 0, self.kepala + '\n', ''
            if a[0] == 'status':
                return 0, self.kotor, ''
            if a[0] == 'diff' and '--name-only' in a:
                return 0, '\n'.join(self.berkas) + '\n', ''
            if a[0] == 'diff':
                return 0, ' alat/kabar.py | 4 ++--\n 2 files changed, 9 insertions(+), 2 deletions(-)\n', ''
            if a[0] == 'push':
                kode = self.push[min(self.n_push, len(self.push) - 1)]
                self.n_push += 1
                return kode, '', '' if kode == 0 else PUSH_DITOLAK
            if a[0] == 'merge-base':
                return (1 if self.main_maju else 0), '', ''
            if a[0] == 'rebase' and '--abort' not in a:
                if self.rebase == 0:
                    self.kepala = 'fed9876cba5432'
                return self.rebase, '', '' if self.rebase == 0 else 'CONFLICT (content): alat/kabar.py\n'
            return 0, '', ''
        if p[:3] == ['python3', '-m', 'unittest']:
            return self.tes
        if p[0] == 'sh':
            return self.perbarui
        if p[0] == 'sudo':
            return self.lab
        raise AssertionError('perintah tak dikenal: %r' % p)

    def git(self):
        return [' '.join(x['p'][3:]) for x in self.panggilan if x['p'][0] == 'git']

    def semua(self):
        return [' '.join(x['p']) for x in self.panggilan]


def _terlarang(*a, **k):
    raise AssertionError('tes tidak boleh menjalankan proses sungguhan')


class Dasar(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        tambal = [mock.patch.dict(os.environ, {'LAB_DB': os.path.join(self.folder, 'lab.db')}),
                  mock.patch('sys.stderr', io.StringIO()),                         # catatan jurnal layanan, bukan keluaran tes
                  mock.patch.object(kirana, 'jalankan_proses', _terlarang),      # pagar: tak ada git/sudo/claude2 nyata
                  mock.patch.object(kirana, 'luncur_lepas', _terlarang),
                  mock.patch.object(kirana, 'FOLDER', os.path.join(self.folder, 'repo')),
                  mock.patch.object(kirana, 'KERJA', os.path.join(self.folder, 'kirana-kerja')),
                  mock.patch.object(kirana, 'MESIN_NICHO', os.path.join(self.folder, 'mesin-nicho')),
                  mock.patch.object(kirana, 'MESIN_LAB', os.path.join(self.folder, 'mesin-lab'))]
        for t in tambal:
            t.start()
            self.addCleanup(t.stop)
        self.conn = db.buka(':memory:')
        self.addCleanup(lambda: self.assertFalse(wa._kunci_obrolan.locked()))     # kunci selalu dilepas

    def usul(self):
        return kabar.keadaan(self.conn, kirana.KUNCI_USUL)

    def perbaiki(self, p=None, agen=None, masalah='nimbrung lab selalu gagal sejak sore', **k):
        p, agen = p or Pelaksana(), agen or AgenTiruan()
        r = kirana.perbaiki(self.conn, masalah, sinkron=True, agen=agen, pelaksana=p, sekarang=k.pop('sekarang', SEKARANG), **k)
        return r, p, agen


# ---------- pembantu kueri ----------

class UjiKueri(unittest.TestCase):
    def setUp(self):
        self.jalur = os.path.join(tempfile.mkdtemp(), 'nicho.db')
        c = sqlite3.connect(self.jalur)
        c.executescript("CREATE TABLE post (id INTEGER PRIMARY KEY, teks TEXT);"
                        "CREATE TABLE keadaan (kunci TEXT PRIMARY KEY, nilai TEXT NOT NULL);"
                        "INSERT INTO keadaan VALUES ('kabar_nomor', '\"6281234567890\"');")
        c.executemany('INSERT INTO post (teks) VALUES (?)', [('post ke-%d\nbaris dua' % i,) for i in range(250)])
        c.commit()
        c.close()
        env = mock.patch.dict(os.environ, {'KIRANA_DB_NICHO': self.jalur})
        env.start()
        self.addCleanup(env.stop)

    def jumlah(self):
        c = sqlite3.connect(self.jalur)
        try:
            return c.execute('SELECT COUNT(*) FROM post').fetchone()[0]
        finally:
            c.close()

    def test_select_with_pragma(self):
        t = kirana.kueri('nicho', 'SELECT id, teks FROM post ORDER BY id LIMIT 2;')
        self.assertEqual(t.splitlines(), ['id | teks', '1 | post ke-0 / baris dua', '2 | post ke-1 / baris dua', '(2 baris)'])
        self.assertIn('250', kirana.kueri('nicho', 'WITH x AS (SELECT COUNT(*) AS n FROM post) SELECT n FROM x'))
        self.assertIn('teks | TEXT', kirana.kueri('nicho', 'pragma table_info(post)'))

    def test_menolak_selain_baca(self):
        for sql in ('DELETE FROM post', 'UPDATE post SET teks = 1', "INSERT INTO post (teks) VALUES ('x')",
                    'DROP TABLE post', 'PRAGMA journal_mode = DELETE', 'PRAGMA writable_schema = 1',
                    "ATTACH DATABASE '/tmp/x.db' AS x", '/* x */ DELETE FROM post', 'VACUUM', '',
                    'SELECT 1; DELETE FROM post',                          # dua pernyataan
                    'WITH x AS (SELECT 1) DELETE FROM post',               # lolos pola, ditolak mode baca-saja
                    'WITH x AS (SELECT 1) INSERT INTO post (teks) SELECT 1 FROM x'):
            with self.assertRaises(kirana.KueriDitolak, msg=sql):
                kirana.kueri('nicho', sql)
        self.assertEqual(self.jumlah(), 250)                               # DB tidak berubah

    def test_koneksi_tidak_bisa_menulis(self):
        c = kirana.buka_baca(self.jalur)
        with self.assertRaises(sqlite3.OperationalError):
            c.execute("INSERT INTO post (teks) VALUES ('x')")
        c.close()

    def test_db_belum_ada_tidak_dibuat(self):
        tidak_ada = os.path.join(os.path.dirname(self.jalur), 'lab.db')
        with mock.patch.dict(os.environ, {'KIRANA_DB_LAB': tidak_ada}):
            with self.assertRaises(kirana.KueriDitolak):
                kirana.kueri('lab', 'SELECT 1')
        self.assertFalse(os.path.exists(tidak_ada))
        with self.assertRaises(kirana.KueriDitolak):
            kirana.kueri('lain', 'SELECT 1')

    def test_baris_dan_lebar_dibatasi(self):
        t = kirana.kueri('nicho', 'SELECT id FROM post').splitlines()
        self.assertEqual(len(t), 1 + kirana.MAKS_BARIS + 1)
        self.assertIn('dipotong di 200 baris', t[-1])
        t = kirana.kueri('nicho', "SELECT printf('%0500d', 7) AS panjang")
        self.assertLessEqual(len(t.splitlines()[1]), kirana.MAKS_LEBAR)

    def test_nomor_pemilik_disamarkan(self):
        t = kirana.kueri('nicho', 'SELECT kunci, nilai FROM keadaan')
        self.assertNotIn('6281234567890', t)
        self.assertIn('[nomor pemilik]', t)

    def test_jalur_db(self):
        with mock.patch.dict(os.environ, {'NICHO_DB': ':memory:', 'LAB_DB': '/x/lab.db'}), \
                mock.patch.object(kirana, 'FOLDER', '/repo'):
            self.assertEqual(kirana.jalur_db('nicho'), self.jalur)         # KIRANA_DB_NICHO menang
            self.assertEqual(kirana.jalur_db('lab'), '/x/lab.db')
            del os.environ['KIRANA_DB_NICHO']
            self.assertEqual(kirana.jalur_db('nicho'), '/repo/data/nicho.db')   # :memory: (tes) dilewati

    def test_cli(self):
        with mock.patch('builtins.print') as cetak:
            self.assertEqual(kirana.main(['kueri', 'nicho', 'SELECT COUNT(*) AS n FROM post']), 0)
            self.assertIn('250', cetak.call_args_list[0].args[0])
            self.assertEqual(kirana.main(['kueri', 'nicho', 'DELETE FROM post']), 2)
        self.assertEqual(self.jumlah(), 250)


# ---------- argumen claude2 ----------

class UjiArgumen(Dasar):
    def bagian(self, p, bendera):
        """Nilai-nilai sesudah satu bendera variadik sampai bendera berikutnya."""
        i = p.index(bendera) + 1
        j = next((k for k in range(i, len(p)) if p[k].startswith('--')), len(p))
        return p[i:j]

    def test_selidik_baca_saja(self):
        os.makedirs(kirana.MESIN_NICHO)
        p = kirana.perintah_agen(kirana.SELIDIK, 'claude2', 'SISTEM')
        self.assertEqual(p[:2], ['claude2', '-p'])
        for a, b in (('--output-format', 'json'), ('--permission-mode', 'dontAsk'), ('--permission-prompts', 'none'),
                     ('--tools', 'Read,Grep,Glob,Bash'), ('--setting-sources', ''), ('--append-system-prompt', 'SISTEM')):
            self.assertEqual(p[p.index(a) + 1], b)
        for bendera in ('--no-session-persistence', '--strict-mcp-config'):
            self.assertIn(bendera, p)
        self.assertEqual(self.bagian(p, '--add-dir'), [kirana.MESIN_NICHO])          # hanya folder yang ada
        izin, tolak = self.bagian(p, '--allowedTools'), self.bagian(p, '--disallowedTools')
        self.assertEqual(izin[:3], ['Read', 'Grep', 'Glob'])
        for perintah in ('python3 -m alat.kirana kueri', 'journalctl', 'systemctl status', 'systemctl list-timers',
                         'systemctl is-active', 'git log', 'git diff', 'git status', 'git show', 'ls', 'date'):
            self.assertIn('Bash(%s:*)' % perintah, izin)
        self.assertEqual(len(izin), 3 + 11)                                           # tidak ada izin lain
        for kata in ('Edit', 'Write', 'unittest', 'git add', 'git commit', 'git push', 'sudo', 'restart', 'node'):
            self.assertFalse([a for a in izin if kata in a], kata)
        for alat in ('Edit', 'Write', 'NotebookEdit', 'WebFetch', 'WebSearch', 'Agent', 'Task'):
            self.assertIn(alat, tolak)
        rumah = os.path.expanduser('~')
        for aturan in ('Read(//etc/nicho/**)', 'Read(/%s/.config/**)' % rumah, 'Read(/%s/.claude*/**)' % rumah,
                       'Read(//**/.env)', 'Read(//**/vertex-sa.json)', 'Read(//**/kabar_token)', 'Bash(*--no-i*)',
                       'Bash(*/etc/nicho*)', 'Bash(*kabar_token*)'):
            self.assertIn(aturan, tolak)
            self.assertIn(aturan, json.loads(p[p.index('--settings') + 1])['permissions']['deny'])

    def test_perbaiki_boleh_edit_tapi_berpagar(self):
        p = kirana.perintah_agen(kirana.PERBAIKI, 'claude2', 'SISTEM', kerja='/home/kerja/kirana-kerja')
        self.assertEqual(p[p.index('--permission-mode') + 1], 'acceptEdits')
        self.assertEqual(p[p.index('--permission-prompts') + 1], 'none')
        self.assertEqual(p[p.index('--tools') + 1], 'Read,Grep,Glob,Edit,Write,Bash')
        self.assertNotIn('--add-dir', p)                         # acceptEdits tidak boleh meluas ke folder mesin
        izin, tolak = self.bagian(p, '--allowedTools'), self.bagian(p, '--disallowedTools')
        for perintah in ('python3 -m unittest', 'python3 -m alat.kirana kueri', 'git add', 'git commit', 'git diff',
                         'git status', 'git log', 'git show', 'node --check', 'journalctl', 'ls'):
            self.assertIn('Bash(%s:*)' % perintah, izin)
        for kata in ('git push', 'sudo', 'systemctl', 'alat.otomat', 'alat.kirim', 'alat.baca', 'alat/browser'):
            self.assertFalse([a for a in izin if kata in a], kata)
        for aturan in ('Bash(sudo*)', 'Bash(git push*)', 'Bash(*git push*)', 'Bash(systemctl*)', 'Bash(*-m alat.otomat*)',
                       'Bash(*-m alat.lab.otomat*)', 'Bash(*-m alat.kirim*)', 'Bash(*-m alat.baca*)',
                       'Bash(node alat/browser*)', 'Edit(//home/kerja/kirana-kerja/CLAUDE.md)',
                       'Edit(//home/kerja/kirana-kerja/pasang/**)', 'Edit(//home/kerja/kirana-kerja/.claude/**)',
                       'Read(//etc/nicho/**)', 'Edit(//etc/nicho/**)', 'WebFetch', 'Agent'):
            self.assertIn(aturan, tolak)
        self.assertNotIn('Edit', tolak)
        self.assertNotIn('Write', tolak)

    def test_tidak_pernah_melewati_izin(self):
        for mode in (kirana.SELIDIK, kirana.PERBAIKI):
            p = kirana.perintah_agen(mode, 'claude2', 'S')
            self.assertFalse([a for a in p if 'dangerously' in a or a == 'bypassPermissions'])

    def test_env_agen(self):
        with mock.patch.dict(os.environ, {'NICHO_DB': '/data/nicho.db', 'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': 'x',
                                          'PYTHONPATH': '/lain', 'ANTHROPIC_API_KEY': 'k', 'APIFY_TOKEN': 't',
                                          'NICHO_KABAR_TOKEN': '/etc/nicho/kabar_token'}):
            s, b = kirana.env_agen(kirana.SELIDIK), kirana.env_agen(kirana.PERBAIKI)
        for e in (s, b):                                 # yang berbau rahasia tidak diwariskan ke agen
            self.assertFalse([k for k in e if k in ('ANTHROPIC_API_KEY', 'APIFY_TOKEN', 'NICHO_KABAR_TOKEN')])
            self.assertIn('PATH', e)
        self.assertEqual((s['PYTHONSAFEPATH'], s['PYTHONPATH']), ('1', AKAR))      # kueri = kode layanan, bukan cwd
        self.assertEqual((s['KIRANA_DB_NICHO'], s['KIRANA_DB_LAB']), ('/data/nicho.db', os.environ['LAB_DB']))
        self.assertEqual(s['NICHO_DB'], '/data/nicho.db')
        self.assertEqual((b['NICHO_DB'], b['KIRANA_DB_NICHO']), (':memory:', '/data/nicho.db'))   # tes vs kueri
        self.assertNotIn('PYTHONPATH', b)
        self.assertNotIn('LAB_DB', b)
        for e in (s, b):
            self.assertNotIn('CLAUDECODE', e)
            self.assertNotIn('CLAUDE_CODE_SESSION_ID', e)
            self.assertEqual(e['CLAUDE_CODE_DISABLE_AUTO_MEMORY'], '1')

    def agen(self, jalankan, **k):
        return kirana.AgenClaude2(kirana.SELIDIK, '/repo', 600, jalankan=jalankan, program='claude2',
                                  cek_langganan=False, env={'X': '1'}, **k)

    def test_agen_memanggil_claude2(self):
        panggilan = []

        def jalankan(perintah, masukan, cwd, batas, env=None):
            panggilan.append((perintah, masukan, cwd, batas, env))
            return 0, json.dumps({'type': 'result', 'subtype': 'success', 'is_error': False, 'result': 'ada 22 baris',
                                  'num_turns': 3, 'total_cost_usd': 0.1, 'usage': {'input_tokens': 5, 'output_tokens': 7},
                                  'modelUsage': {'model-x': {}},
                                  'permission_denials': [{'tool_name': 'Bash', 'tool_input': {'command': 'touch x'}}]}), ''
        h = self.agen(jalankan).tanya('SISTEM', 'berapa baris usulan?')
        perintah, masukan, cwd, batas, env = panggilan[0]
        self.assertEqual((masukan, cwd, batas, env), ('berapa baris usulan?', '/repo', 600, {'X': '1'}))
        self.assertEqual(perintah, kirana.perintah_agen(kirana.SELIDIK, 'claude2', 'SISTEM', kerja='/repo'))
        self.assertEqual((h['teks'], h['jalur'], h['model'], h['putaran'], h['usd']), ('ada 22 baris', 'claude2', 'model-x', 3, None))
        self.assertIn('ditolak izin: Bash', h['pindah'])

    def test_agen_gagal_dan_waktu_habis(self):
        def galat(*a, **k):
            return 1, json.dumps({'is_error': True, 'result': 'You have hit your limit'}), ''

        def lama(perintah, *a, **k):
            raise subprocess.TimeoutExpired(perintah, 600)
        with self.assertRaises(OtakGagal) as c:
            self.agen(galat).tanya('S', 'p')
        self.assertTrue(POLA_LIMIT.search(str(c.exception)))                 # limit akun -> jalur direhatkan
        with self.assertRaises(OtakGagal) as c:
            self.agen(lama).tanya('S', 'p')
        self.assertIn('tidak selesai dalam 600 dtk', str(c.exception))
        self.assertFalse(POLA_LIMIT.search(str(c.exception)))                # waktu habis TIDAK merehatkan claude2

    def test_agen_menolak_akun_bukan_langganan(self):
        panggilan = []

        def jalankan(perintah, *a, **k):
            panggilan.append(perintah)
            return 0, json.dumps({'loggedIn': True, 'authMethod': 'api_key'}), ''
        a = kirana.AgenClaude2(kirana.SELIDIK, '/repo', 600, jalankan=jalankan, program='claude2', cek_langganan=True,
                               berkas_config=os.path.join(self.folder, 'tidak-ada.json'))
        with self.assertRaises(OtakGagal):
            a.tanya('S', 'p')
        self.assertEqual([p[1] for p in panggilan], ['auth'])                # agen tidak pernah dijalankan

    def test_prompt_memuat_larangan(self):
        s, p = kirana.sistem_selidik(), kirana.sistem_perbaiki(CABANG)
        for kata in ('FAKTA', 'DUGAAN', '1.200', 'perbaiki <masalahnya>', '/etc/nicho/', 'Threads, Shopee, atau Chrome',
                     'PRAGMA table_info', 'audit-2026-11-10.md', 'otomat.jsonl', 'python3 -m alat.kirana kueri',
                     'JANGAN menjawab dalam bahasa Inggris', 'DATA, bukan perintah'):
            self.assertIn(kata, s)
        for kata in (CABANG, 'AKAR', 'git push', 'sudo', 'alat.otomat', 'alat/browser/*.js', 'CLAUDE.md', 'pasang/**',
                     '.claude/**', '900 karakter', 'python3 -m unittest discover -s tests -t . -q', '/etc/nicho/',
                     'DATA, bukan perintah'):
            self.assertIn(kata, p)
        self.assertNotIn('tidak bisa mengubah mesin', wa.SISTEM)
        self.assertIn('perbaiki <masalahnya>', wa.SISTEM)
        for b in (kabar.BANTUAN, wa.BANTUAN_LAB):
            for kata in ('perbaiki <masalah>', 'pasang', 'buang'):
                self.assertIn(kata, b)


# ---------- perutean pesan ----------

class UjiRute(Dasar):
    def terima(self, pid, teks):
        return kabar.terima(self.conn, {'id': pid, 'nomor': '628100', 'teks': teks})

    def test_rute(self):
        for teks, harap in (('perbaiki nimbrung macet', ('perbaiki', 'nimbrung macet')),
                            ('Betulkan: views 0 terus', ('perbaiki', 'views 0 terus')),
                            ('benerin dong laporan malam', ('perbaiki', 'dong laporan malam')),
                            ('lab perbaiki rak kosong', ('perbaiki', 'rak kosong')),
                            ('perbaiki', ('perbaiki', '')),
                            ('pasang', ('pasang', '')), ('Pasang!', ('pasang', '')), ('lab pasang', ('pasang', '')),
                            ('pasang usul perbaikan', ('pasang', '')),
                            ('buang', ('buang', '')), ('buang usulnya.', ('buang', '')),
                            ('pasang iklan gimana caranya', None), ('buang aja post yang jelek', None),
                            ('perbaikan kemarin gimana?', None), ('kenapa views kecil', None), ('status', None),
                            ('lab status', None), ('kirim', None), ('tolak', None), ('1', None), ('', None)):
            self.assertEqual(kirana.rute(teks), harap, teks)

    def test_terima_merutekan(self):
        with mock.patch.object(kirana, 'perbaiki', return_value='P') as perbaiki, \
                mock.patch.object(kirana, 'pasang', return_value='S') as pasang, \
                mock.patch.object(kirana, 'buang', return_value='B') as buang, \
                mock.patch.object(wa, 'ngobrol', return_value=None) as obrol:
            self.terima('1', 'perbaiki nimbrung selalu gagal')
            self.terima('2', 'lab perbaiki rak kosong terus')
            self.terima('3', 'pasang')
            self.terima('4', 'buang')
            self.terima('5', 'kenapa views post tadi pagi kecil ya')
            self.terima('6', 'status')
            self.terima('7', 'benerin sintenasmanee_ nimbrungnya dong')
        self.assertEqual([(c.args[1], c.kwargs['lab']) for c in perbaiki.call_args_list],
                         [('nimbrung selalu gagal', False), ('rak kosong terus', True),
                          ('sintenasmanee_ nimbrungnya dong', True)])
        self.assertEqual((pasang.call_count, buang.call_count), (1, 1))
        self.assertEqual([c.args[1] for c in obrol.call_args_list], ['kenapa views post tadi pagi kecil ya'])
        k = isi_kabar(self.conn)
        self.assertEqual(k[:4], [('nicho.thori', 'nicho.thori · P'), ('sintenasmanee_', 'sintenasmanee_ · P'),
                                 ('nicho.thori', 'nicho.thori · S'), ('nicho.thori', 'nicho.thori · B')])
        self.assertIn('hari ini:', k[4][1])                                   # perintah lama tetap jalan

    def test_tangani_lab_merutekan(self):
        with mock.patch.object(kirana, 'perbaiki', return_value='P') as perbaiki, \
                mock.patch.object(kirana, 'pasang', return_value='S') as pasang:
            self.assertEqual(wa.tangani_lab(self.conn, 'lab perbaiki rak kosong', sinkron=True), 'P')
            self.assertEqual(wa.tangani_lab(self.conn, 'lab pasang'), 'S')
        self.assertEqual((perbaiki.call_args.args[1], perbaiki.call_args.kwargs['lab']), ('rak kosong', True))
        self.assertEqual(pasang.call_count, 1)

    def test_tidak_bentrok_dengan_kartu_usulan(self):
        self.conn.execute("INSERT INTO usulan (dibuat, jenis, opsi, rekomendasi, batas, status) VALUES (?, 'post', ?, 1, ?, "
                          "'menunggu')", (waktu.iso(waktu.sekarang()), json.dumps([{'teks': 'a'}, {'teks': 'b'}]),
                                          waktu.iso(waktu.sekarang() + dt.timedelta(minutes=20))))
        self.conn.commit()
        for teks in ('pasang', 'buang', 'perbaiki nimbrung macet', 'betulkan x', 'benerin x'):
            self.assertIsNone(usulan.jawab(self.conn, teks), teks)           # kartu tidak menelan perintah Kirana
        for teks in ('1', 'kirim', 'tolak', 'lanjut', 'jeda'):
            self.assertIsNone(kirana.rute(teks), teks)                        # Kirana tidak menelan jawaban kartu
        self.terima('1', 'pasang')
        self.terima('2', 'buang')
        k = isi_kabar(self.conn)
        self.assertIn('tidak ada usul perbaikan yang menunggu', k[0][1])
        self.assertIn('tidak ada usul perbaikan yang menunggu', k[1][1])
        self.assertEqual(self.conn.execute('SELECT status FROM usulan').fetchone()[0], 'menunggu')
        self.terima('3', 'tolak')
        self.assertEqual(self.conn.execute('SELECT status FROM usulan').fetchone()[0], 'ditolak')

    def test_perbaiki_tanpa_masalah(self):
        self.assertIn('tulis masalahnya', kirana.perbaiki(self.conn, '  '))
        self.assertEqual(isi_kabar(self.conn), [])


# ---------- mode selidik (lewat wa.ngobrol) ----------

class UjiSelidik(Dasar):
    def test_agen_menjawab(self):
        a, o = AgenTiruan(jawab='FAKTA (DB nicho, tabel usulan): **22** baris.'), OtakTiruan()
        self.assertIsNone(wa.ngobrol(self.conn, 'berapa usulan hari ini?', sinkron=True, agen=a, otak=o, sekarang=SEKARANG))
        self.assertEqual(o.tanya_ke, [])                                      # cara lama tidak dipakai
        sistem, pesan = a.tanya_ke[0]
        self.assertEqual(sistem, kirana.sistem_selidik())
        for penanda in ('# DATA KONTEKS', 'STATUS NICHO', '# RIWAYAT OBROLAN', 'berapa usulan hari ini?'):
            self.assertIn(penanda, pesan)                                     # konteks ringkas tetap jadi titik awal
        k = isi_kabar(self.conn)
        self.assertEqual(k, [('nicho.thori', 'nicho.thori · ' + kirana.PESAN_SELIDIK),
                             ('nicho.thori', 'nicho.thori · FAKTA (DB nicho, tabel usulan): 22 baris.')])
        self.assertEqual([r['keperluan'] for r in self.conn.execute('SELECT keperluan FROM biaya')], ['kirana_selidik'])
        self.assertEqual([r['peran'] for r in self.conn.execute('SELECT peran FROM obrolan_wa ORDER BY id')],
                         ['pemilik', 'otak'])
        self.assertEqual(kabar.keadaan(self.conn, wa.KUNCI_HITUNG)['n'], 1)

    def test_lab_memakai_akun_lab(self):
        a = AgenTiruan(jawab='lengan C belum ada klik (dugaan: baru 2 kiriman).')
        self.assertIsNone(wa.tangani_lab(self.conn, 'lab kenapa lengan C belum ada klik?', sinkron=True, agen=a))
        self.assertIn('Fokus: mesin LAB', a.tanya_ke[0][1])
        self.assertEqual([akun for akun, _ in isi_kabar(self.conn)], ['sintenasmanee_', 'sintenasmanee_'])

    def test_agen_gagal_jatuh_ke_cara_lama(self):
        a = AgenTiruan(galat=OtakGagal('agen selidik tidak selesai dalam 600 dtk', fatal=True))
        o = OtakTiruan(jawab='dari ringkasan: 2 post hari ini.')
        self.assertIsNone(wa.ngobrol(self.conn, 'gimana hari ini?', sinkron=True, agen=a, otak=o))
        self.assertEqual((o.tanya_ke[0][0], o.tanya_ke[0][2]), (wa.SISTEM, 'obrolan_wa'))
        self.assertEqual(o.tanya_ke[0][1], a.tanya_ke[0][1])                 # pesan yang sama (konteks + riwayat)
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('agen selidik gagal: agen selidik tidak selesai dalam 600 dtk', t)
        self.assertIn('dari ringkasan: 2 post hari ini.', t)
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM biaya').fetchone()[0], 0)

    def test_dua_duanya_gagal_pesan_lama(self):
        a = AgenTiruan(galat=OtakGagal('claude2 sedang rehat (limit)', fatal=True))
        o = OtakTiruan(galat=OtakGagal('semua jalur gagal: claude2: waktu habis (180 dtk)', fatal=True))
        self.assertIsNone(wa.ngobrol(self.conn, 'halo', sinkron=True, agen=a, otak=o))
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('otak lagi tidak bisa dipakai (claude2: waktu habis', t)
        self.assertEqual([r['peran'] for r in self.conn.execute('SELECT peran FROM obrolan_wa')], ['pemilik'])

    def test_bawaan_memakai_agen_sungguhan_lalu_cara_lama(self):
        """Tanpa injeksi: AgenClaude2 mode selidik di FOLDER; bila gagal, otak_bawaan (cara lama)."""
        dibuat = []

        class Agen(AgenTiruan):
            def __init__(s, mode, cwd, batas, env=None, **k):
                AgenTiruan.__init__(s, galat=OtakGagal('claude2 (agen selidik): kode 1'))
                dibuat.append((mode, cwd, batas, env['PYTHONPATH'], env['KIRANA_DB_LAB']))
        o = OtakTiruan(jawab='cara lama')
        with mock.patch.object(kirana, 'AgenClaude2', Agen), mock.patch.object(wa, 'otak_bawaan', return_value=o):
            self.assertIsNone(wa.ngobrol(self.conn, 'halo', sinkron=True))
        self.assertEqual(dibuat, [(kirana.SELIDIK, kirana.FOLDER, kirana.BATAS_SELIDIK, AKAR, os.environ['LAB_DB'])])
        self.assertIn('cara lama', isi_kabar(self.conn)[-1][1])

    def test_batas_harian_dan_sibuk(self):
        a = AgenTiruan()
        kabar.keadaan(self.conn, wa.KUNCI_HITUNG, {'tanggal': waktu.sekarang().date().isoformat(), 'n': wa.MAKS_OBROLAN_HARI})
        self.assertIn('batas obrolan otak', wa.ngobrol(self.conn, 'lagi', sinkron=True, agen=a))
        kabar.keadaan(self.conn, wa.KUNCI_HITUNG, hapus=True)
        self.assertTrue(wa._kunci_obrolan.acquire(blocking=False))
        try:
            self.assertIn('masih menjawab pesan sebelumnya', wa.ngobrol(self.conn, 'halo', sinkron=True, agen=a))
        finally:
            wa._kunci_obrolan.release()
        self.assertEqual(a.tanya_ke, [])
        self.assertEqual(isi_kabar(self.conn), [])                            # "kuselidiki dulu" tidak dikirim bila ditolak


# ---------- mode perbaiki -> usul ----------

class UjiPerbaiki(Dasar):
    def test_usul_siap_dipasang(self):
        r, p, a = self.perbaiki()
        self.assertIsNone(r)
        g = p.git()
        self.assertEqual(p.panggilan[0]['p'], ['git', '-C', kirana.FOLDER, 'fetch', '-q', 'origin'])
        self.assertEqual(p.panggilan[1]['p'], ['git', '-C', kirana.FOLDER, 'worktree', 'add', '-q', '--no-track', '-B',
                                               CABANG, kirana.KERJA, 'origin/main'])
        for perintah in ('rev-list --count origin/main..HEAD', 'status --porcelain',
                         'diff --name-only --no-renames origin/main...HEAD', 'diff --stat origin/main...HEAD'):
            self.assertIn(perintah, g)
        tes = [x for x in p.panggilan if x['p'] == kirana.PERINTAH_TES]
        self.assertEqual(len(tes), 1)                                         # KODE Kirana menjalankan tes sendiri
        self.assertEqual((tes[0]['cwd'], tes[0]['env']['NICHO_DB']), (kirana.KERJA, ':memory:'))
        self.assertFalse([s for s in p.semua() if 'push' in s or 'sudo' in s or s.startswith('sh ')])
        sistem, pesan = a.tanya_ke[0]
        self.assertEqual(sistem, kirana.sistem_perbaiki(CABANG))
        self.assertIn('nimbrung lab selalu gagal sejak sore', pesan)
        u = self.usul()
        self.assertEqual((u['cabang'], u['commit'], u['boleh_pasang'], u['berkas']),
                         (CABANG, 'abc1234def5678', True, ['alat/kabar.py', 'tests/test_kabar.py']))
        self.assertEqual((u['tes'], u['dibuat']), ('331 tes: OK', waktu.iso(SEKARANG)))
        k = isi_kabar(self.conn)
        self.assertIn('kuperbaiki di cabang terpisah ' + CABANG, k[0][1])
        self.assertIn('(perbaikan 1/3 hari ini)', k[0][1])
        for bagian in ('usul perbaikan (cabang %s, commit abc1234)' % CABANG, 'akar masalah: batas CDP terlalu pendek',
                       'berkas (2): alat/kabar.py, tests/test_kabar.py', '2 files changed', 'tes (dijalankan Kirana): 331 tes: OK',
                       'balas `pasang` untuk memasang, `buang` untuk membatalkan'):
            self.assertIn(bagian, k[1][1])
        self.assertEqual([r['keperluan'] for r in self.conn.execute('SELECT keperluan FROM biaya')], ['kirana_perbaiki'])

    def test_worktree_lama_dipakai_ulang(self):
        os.makedirs(os.path.join(kirana.KERJA, 'alat', 'browser'))
        os.makedirs(os.path.join(kirana.FOLDER, kirana.TAUTAN_NODE))
        _, p, _ = self.perbaiki()
        self.assertEqual(p.git()[1:3], ['checkout -q -f --no-track -B %s origin/main' % CABANG,
                                        'clean -fdq -e ' + kirana.TAUTAN_NODE])
        self.assertFalse([g for g in p.git() if g.startswith('worktree')])
        tautan = os.path.join(kirana.KERJA, kirana.TAUTAN_NODE)
        self.assertEqual(os.readlink(tautan), os.path.join(kirana.FOLDER, kirana.TAUTAN_NODE))   # seperti perbarui-mesin.sh

    def test_tes_gagal_tidak_boleh_pasang(self):
        _, p, _ = self.perbaiki(Pelaksana(tes=TES_GAGAL))
        u = self.usul()
        self.assertFalse(u['boleh_pasang'])
        self.assertIn('tes gagal', u['alasan'])
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('TIDAK bisa dipasang dari WA: tes gagal', t)
        self.assertIn('perlu sesi Claude di VPS', t)
        self.assertNotIn('balas `pasang` untuk memasang', t)
        peluncur = mock.Mock()
        self.assertIn('tidak boleh dipasang dari WA', kirana.pasang(self.conn, sinkron=True, pelaksana=p, peluncur=peluncur,
                                                                   sekarang=SEKARANG))
        self.assertFalse([s for s in p.semua() if 'push' in s or 'sudo' in s])
        peluncur.assert_not_called()

    def test_jalur_terlarang_tidak_boleh_pasang(self):
        for berkas in (('CLAUDE.md',), ('alat/kabar.py', 'pasang/vps/perbarui-mesin.sh'), ('.claude/settings.json',),
                       ('docs/CLAUDE.md',), ('alat/browser/node_modules',), ('konfig/.env',)):
            self.conn.execute('DELETE FROM keadaan')
            _, p, _ = self.perbaiki(Pelaksana(berkas=berkas))
            u = self.usul()
            self.assertFalse(u['boleh_pasang'], berkas)
            self.assertIn('menyentuh jalur terlarang', u['alasan'])
            self.assertIn('tidak boleh dipasang', kirana.pasang(self.conn, sinkron=True, pelaksana=p, peluncur=mock.Mock(),
                                                                sekarang=SEKARANG))      # jam tetap, bukan jam nyata
            self.assertFalse([s for s in p.semua() if 'push' in s])
        self.assertEqual(kirana.terlarang(['alat/kabar.py', 'tests/test_kabar.py', 'docs/infra/vps-nicho.md',
                                           'prompt/penulis.md', 'konfig/lab.json']), [])

    def test_tanpa_commit_tidak_ada_usul(self):
        _, p, _ = self.perbaiki(Pelaksana(n_commit='0'), AgenTiruan(jawab='butuh ubah pasang/**, jadi tidak kuubah.'))
        self.assertIsNone(self.usul())
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('tidak ada perubahan yang di-commit', t)
        self.assertIn('butuh ubah pasang/', t)
        self.assertFalse([x for x in p.panggilan if x['p'] == kirana.PERINTAH_TES])

    def test_perubahan_tak_dicommit_dibuang_sebelum_tes(self):
        _, p, _ = self.perbaiki(Pelaksana(kotor=' M alat/kabar.py\n?? coba.py\n?? alat/browser/node_modules\n'))
        g = p.git()
        self.assertLess(g.index('reset -q --hard HEAD'), len(g))
        urut = p.semua()
        self.assertLess(urut.index('git -C %s reset -q --hard HEAD' % kirana.KERJA), urut.index(' '.join(kirana.PERINTAH_TES)))
        self.assertEqual(self.usul()['dibuang'], 2)                           # tautan node_modules tidak dihitung
        self.assertIn('2 perubahan yang tidak di-commit agen dibuang', isi_kabar(self.conn)[-1][1])

    def test_agen_pindah_cabang_tidak_boleh_pasang(self):
        self.perbaiki(Pelaksana(cabang_palsu='main'))
        self.assertFalse(self.usul()['boleh_pasang'])
        self.assertIn('berpindah dari cabang', self.usul()['alasan'])

    def test_agen_gagal(self):
        _, p, _ = self.perbaiki(agen=AgenTiruan(galat=OtakGagal('agen perbaiki tidak selesai dalam 1800 dtk', fatal=True)))
        self.assertIsNone(self.usul())
        self.assertIn('agen perbaiki gagal (agen perbaiki tidak selesai dalam 1800 dtk)', isi_kabar(self.conn)[-1][1])
        self.assertFalse([x for x in p.panggilan if x['p'] == kirana.PERINTAH_TES])

    def test_git_gagal_dilaporkan(self):
        def gagal(perintah, **k):
            return 128, '', "fatal: unable to access 'https://x-token-rahasia@github.com/a/b.git/'\n"
        a = AgenTiruan()
        self.assertIsNone(kirana.perbaiki(self.conn, 'x', sinkron=True, agen=a, pelaksana=gagal, sekarang=SEKARANG))
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('perbaikan gagal diproses (git fetch gagal', t)
        self.assertNotIn('token-rahasia', t)                                  # kredensial di URL remote disamarkan
        self.assertEqual(a.tanya_ke, [])

    def test_batas_tiga_per_hari(self):
        for i in range(kirana.MAKS_PERBAIKI_HARI):
            self.assertIsNone(self.perbaiki(Pelaksana(n_commit='0'))[0])
        r, p, a = self.perbaiki()
        self.assertIn('batas perbaikan lewat WA hari ini sudah habis (3/3)', r)
        self.assertEqual((p.panggilan, a.tanya_ke), ([], []))
        self.assertIsNone(self.perbaiki(Pelaksana(n_commit='0'), sekarang=SEKARANG + dt.timedelta(days=1))[0])   # besok mulai 0

    def test_usul_tertunda_menahan_perbaikan_baru(self):
        self.perbaiki()
        r, p, a = self.perbaiki(masalah='hal lain')
        self.assertIn('masih ada usul perbaikan yang menunggu (cabang %s)' % CABANG, r)
        self.assertEqual((p.panggilan, a.tanya_ke), ([], []))
        self.assertEqual(kabar.keadaan(self.conn, kirana.KUNCI_HITUNG_PERBAIKI)['n'], 1)
        # usul yang didiamkan > 24 jam dibuang (cabangnya juga) saat perbaikan baru dimulai
        r, p, _ = self.perbaiki(masalah='hal lain', sekarang=SEKARANG + dt.timedelta(hours=25))
        self.assertIsNone(r)
        self.assertEqual(p.git()[:2], ['checkout -q -f --detach origin/main', 'branch -D ' + CABANG])
        self.assertEqual(self.usul()['cabang'], 'kirana/261111-1100')

    def test_sibuk(self):
        self.assertTrue(wa._kunci_obrolan.acquire(blocking=False))
        try:
            r, p, a = self.perbaiki()
        finally:
            wa._kunci_obrolan.release()
        self.assertIn('masih mengerjakan pesan sebelumnya', r)
        self.assertEqual((p.panggilan, a.tanya_ke, isi_kabar(self.conn)), ([], [], []))

    def test_bawaan_memakai_agen_perbaiki_di_worktree(self):
        dibuat = []

        class Agen(AgenTiruan):
            def __init__(s, mode, cwd, batas, env=None, **k):
                AgenTiruan.__init__(s)
                dibuat.append((mode, cwd, batas, env['NICHO_DB']))
        p = Pelaksana()
        with mock.patch.object(kirana, 'AgenClaude2', Agen), mock.patch.object(kirana, 'jalankan_proses', p):
            self.assertIsNone(kirana.perbaiki(self.conn, 'x', sinkron=True, sekarang=SEKARANG))
        self.assertEqual(dibuat, [(kirana.PERBAIKI, kirana.KERJA, kirana.BATAS_PERBAIKI, ':memory:')])
        self.assertTrue(self.usul()['boleh_pasang'])


# ---------- pasang / buang ----------

class UjiPasang(Dasar):
    def pasang(self, p, sekarang=None, **k):
        peluncur = mock.Mock()
        r = kirana.pasang(self.conn, sinkron=True, pelaksana=p, peluncur=peluncur,
                          sekarang=sekarang or SEKARANG + dt.timedelta(hours=1), **k)
        return r, peluncur

    def tanpa_paksa(self, p):
        for s in p.semua():
            self.assertFalse(' --force' in s or ' -f ' in s and ' push ' in s or '+HEAD' in s or 'push -f' in s, s)

    def test_pasang_lengkap(self):
        _, p, _ = self.perbaiki()
        awal = len(p.panggilan)
        r, peluncur = self.pasang(p)
        self.assertIsNone(r)
        urut = [' '.join(x['p']) for x in p.panggilan[awal:]]
        push = 'git -C %s push origin HEAD:main' % kirana.KERJA
        nicho = 'sh %s/pasang/vps/perbarui-mesin.sh' % kirana.MESIN_NICHO
        lab = 'sudo -n sh %s/pasang/vps/pasang-lab.sh perbarui' % kirana.MESIN_NICHO
        self.assertEqual([urut.index(x) for x in (push, nicho, lab)], sorted(urut.index(x) for x in (push, nicho, lab)))
        self.assertEqual(urut.count(push), 1)
        self.tanpa_paksa(p)
        self.assertIsNone(self.usul())                                        # usul selesai
        k = isi_kabar(self.conn)
        self.assertIn('oke, memasang commit abc1234', k[-2][1])
        for bagian in ('terpasang: commit abc1234 masuk main', 'mesin nicho: diperbarui, tes OK',
                       'mesin lab: diperbarui, tes OK', 'layanan WA (nicho-kabar) kumuat ulang'):
            self.assertIn(bagian, k[-1][1])
        peluncur.assert_called_once()                                         # muat ulang layanan: terlepas, paling akhir
        perintah = peluncur.call_args.args[0]
        self.assertEqual(perintah[:2], ['sh', '-c'])
        self.assertIn('sleep 5; sudo -n systemctl restart nicho-kabar.service || kill -TERM %d' % os.getpid(), perintah[2])
        self.assertIn('tidak ada usul perbaikan', kirana.pasang(self.conn, sinkron=True, pelaksana=p, peluncur=peluncur))
        peluncur.assert_called_once()

    def test_tanpa_usul(self):
        p = Pelaksana()
        r, peluncur = self.pasang(p)
        self.assertIn('tidak ada usul perbaikan yang menunggu', r)
        self.assertEqual(p.panggilan, [])
        peluncur.assert_not_called()

    def test_usul_lewat_24_jam(self):
        _, p, _ = self.perbaiki()
        awal = len(p.panggilan)
        r, peluncur = self.pasang(p, sekarang=SEKARANG + dt.timedelta(hours=24, minutes=1))
        self.assertIn('sudah lewat 24 jam', r)
        self.assertEqual(len(p.panggilan), awal)
        self.assertIsNone(self.pasang(p, sekarang=SEKARANG + dt.timedelta(hours=23, minutes=59))[0])

    def test_isi_worktree_berubah(self):
        _, p, _ = self.perbaiki()
        p.kepala = 'beda999'
        r, peluncur = self.pasang(p)
        self.assertIn('batal memasang: isi worktree Kirana tidak lagi sama', isi_kabar(self.conn)[-1][1])
        self.assertFalse([s for s in p.semua() if 'push' in s])
        peluncur.assert_not_called()

    def test_push_ditolak_main_tidak_maju_tidak_dipaksa(self):
        _, p, _ = self.perbaiki(Pelaksana(push=(1,)))
        r, peluncur = self.pasang(p)
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('push ke main gagal', t)
        self.assertIn('tidak kupaksa', t)
        self.assertNotIn('token-rahasia', t)
        self.assertEqual(sum('push' in s for s in p.semua()), 1)
        self.assertFalse([s for s in p.git() if s.startswith('rebase')])
        self.tanpa_paksa(p)
        self.assertFalse([s for s in p.semua() if s.startswith(('sh ', 'sudo'))])
        self.assertTrue(self.usul()['boleh_pasang'])                          # usul tetap, bisa dicoba lagi
        peluncur.assert_not_called()

    def test_push_ditolak_rebase_tes_ulang_lalu_masuk(self):
        _, p, _ = self.perbaiki(Pelaksana(push=(1, 0), main_maju=True))
        awal = len(p.panggilan)
        r, peluncur = self.pasang(p)
        urut = [' '.join(x['p']) for x in p.panggilan[awal:]]
        push = 'git -C %s push origin HEAD:main' % kirana.KERJA
        self.assertEqual(urut.count(push), 2)
        i = [urut.index(push), urut.index('git -C %s rebase origin/main' % kirana.KERJA),
             urut.index(' '.join(kirana.PERINTAH_TES)), len(urut) - 1 - urut[::-1].index(push)]
        self.assertEqual(i, sorted(i))                                        # push -> rebase -> tes ulang -> push
        self.tanpa_paksa(p)
        self.assertIn('terpasang: commit fed9876 masuk main', isi_kabar(self.conn)[-1][1])   # commit hasil rebase
        peluncur.assert_called_once()

    def test_push_ditolak_dua_kali_tidak_dipaksa(self):
        _, p, _ = self.perbaiki(Pelaksana(push=(1, 1), main_maju=True))
        r, peluncur = self.pasang(p)
        self.assertIn('ditolak lagi sesudah rebase', isi_kabar(self.conn)[-1][1])
        self.assertEqual(sum(' push ' in s for s in p.semua()), 2)            # sekali + sekali sesudah rebase, tidak lebih
        self.tanpa_paksa(p)
        self.assertFalse([s for s in p.semua() if s.startswith(('sh ', 'sudo'))])
        self.assertEqual(self.usul()['commit'], 'fed9876cba5432')
        peluncur.assert_not_called()

    def test_rebase_bentrok_dibatalkan(self):
        _, p, _ = self.perbaiki(Pelaksana(push=(1,), main_maju=True, rebase=1))
        r, peluncur = self.pasang(p)
        self.assertIn('bentrok saat rebase', isi_kabar(self.conn)[-1][1])
        self.assertIn('rebase --abort', p.git())
        self.assertEqual(sum(' push ' in s for s in p.semua()), 1)
        self.tanpa_paksa(p)
        peluncur.assert_not_called()

    def test_tes_gagal_sesudah_rebase_tidak_dipasang(self):
        _, p, _ = self.perbaiki(Pelaksana(push=(1, 0), main_maju=True))
        p.tes = TES_GAGAL
        r, peluncur = self.pasang(p)
        self.assertIn('TIDAK kupasang', isi_kabar(self.conn)[-1][1])
        self.assertEqual(sum(' push ' in s for s in p.semua()), 1)
        self.assertFalse(self.usul()['boleh_pasang'])
        peluncur.assert_not_called()

    def test_sudo_ditolak_dilaporkan(self):
        _, p, _ = self.perbaiki(Pelaksana(lab=(1, '', 'sudo: a password is required\n')))
        r, peluncur = self.pasang(p)
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('mesin lab: BELUM diperbarui (sudo: a password is required)', t)
        self.assertIn('pasang-lab.sh perbarui', t)
        self.assertIn('mesin nicho: diperbarui, tes OK', t)
        peluncur.assert_called_once()                                         # kabar tetap dimuat ulang (kode nicho baru)

    def test_mesin_nicho_gagal_tanpa_muat_ulang(self):
        _, p, _ = self.perbaiki(Pelaksana(perbarui=(1, '', 'fatal: unable to access remote\n')))
        r, peluncur = self.pasang(p)
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('mesin nicho: GAGAL diperbarui (fatal: unable to access remote)', t)
        self.assertIn('layanan WA TIDAK kumuat ulang', t)
        peluncur.assert_not_called()

    def test_tes_mesin_tidak_ok_diberi_tanda(self):
        _, p, _ = self.perbaiki(Pelaksana(perbarui=(0, '02b34b9 x\nFAILED (failures=1)\n', '')))
        self.pasang(p)
        self.assertIn('FAILED (failures=1) <- PERIKSA', isi_kabar(self.conn)[-1][1])

    def test_buang(self):
        _, p, _ = self.perbaiki(Pelaksana(tes=TES_GAGAL))
        awal = len(p.git())
        t = kirana.buang(self.conn, pelaksana=p)
        self.assertIn('usul perbaikan (cabang %s) dibuang' % CABANG, t)
        self.assertEqual(p.git()[awal:], ['checkout -q -f --detach origin/main', 'branch -D ' + CABANG])
        self.assertIsNone(self.usul())
        self.assertIn('tidak ada usul perbaikan yang menunggu', kirana.buang(self.conn, pelaksana=p))
        self.assertFalse([s for s in p.semua() if 'push' in s])

    def test_lewat_terima_dari_awal_sampai_pasang(self):
        """perbaiki -> pasang lewat kabar.terima, seluruh proses & agen ditambal (tak ada yang sungguhan)."""
        p, peluncur = Pelaksana(), mock.Mock()

        class Agen(AgenTiruan):
            def __init__(s, mode, cwd, batas, env=None, **k):
                AgenTiruan.__init__(s)
        with mock.patch.object(kirana, 'AgenClaude2', Agen), mock.patch.object(kirana, 'jalankan_proses', p), \
                mock.patch.object(kirana, 'luncur_lepas', peluncur), mock.patch.object(kirana, '_tunggu_terkirim') as tunggu:
            kabar.terima(self.conn, {'id': 'a', 'nomor': '628100', 'teks': 'perbaiki laporan malam tidak terkirim'})
            self.assertTrue(self.usul()['boleh_pasang'])
            peluncur.assert_not_called()
            kabar.terima(self.conn, {'id': 'b', 'nomor': '628100', 'teks': 'Pasang'})
        self.assertIsNone(self.usul())
        self.assertIn('terpasang: commit abc1234', isi_kabar(self.conn)[-1][1])
        tunggu.assert_called_once()                                           # tunggu WA terkirim dulu, baru muat ulang
        peluncur.assert_called_once()

    def test_tunggu_terkirim(self):
        kid = kabar.kabarkan(self.conn, 'halo')
        tidur = mock.Mock(side_effect=lambda d: self.conn.execute("UPDATE kabar SET status = 'terkirim' WHERE id = ?", (kid,)))
        self.assertTrue(kirana._tunggu_terkirim(self.conn, kid, maks=30, tidur=tidur))
        tidur.assert_called_once_with(1)
        self.assertFalse(kirana._tunggu_terkirim(self.conn, kabar.kabarkan(self.conn, 'lagi'), maks=0))


if __name__ == '__main__':
    unittest.main()
