"""Pemeriksa sesi kaizen: yang menolak adalah kode, bukan model."""
import unittest
from unittest import mock

from alat import sesi_kaizen as sk


def cek(p, a, b):
    return sk.periksa_ubahan([p], lambda _: a, lambda _: b)


class UjiPeriksaGit(unittest.TestCase):
    def test_folder_bahan_yang_diabaikan_tidak_menggagalkan(self):
        """24 Nov 22.27: sesi pertama gagal di `git add` karena pathspec ':!.kaizen' menunjuk folder yang di-ignore."""
        import os, subprocess, tempfile
        from unittest import mock
        from alat import sesi_kaizen as sk
        d = tempfile.mkdtemp()

        def g(*a):
            return subprocess.run(['git', '-C', d, '-c', 'user.name=u', '-c', 'user.email=u@u', *a], capture_output=True, text=True, check=True).stdout
        g('init', '-q')
        os.makedirs(os.path.join(d, '.kaizen'))
        os.makedirs(os.path.join(d, 'alat'))
        for p, i in (('.gitignore', '.kaizen/\n'), ('alat/a.py', 'x = 1\n'), ('.kaizen/b.json', '{}')):
            with open(os.path.join(d, p), 'w') as f:
                f.write(i)
        g('add', '.')
        g('commit', '-qm', 'awal')
        with open(os.path.join(d, 'alat', 'a.py'), 'w') as f:
            f.write('x = 2\n')
        with open(os.path.join(d, 'alat', 'baru.py'), 'w') as f:
            f.write('y = 1\n')
        with mock.patch.object(sk, 'KERJA', d), mock.patch.object(sk, 'git', side_effect=lambda *a, **k: g(*a)):
            berkas, _ = sk.periksa()
        self.assertEqual(sorted(berkas), ['alat/a.py', 'alat/baru.py'])


class UjiPemeriksa(unittest.TestCase):
    def test_perubahan_wajar_lolos(self):
        self.assertEqual(cek('alat/tulis.py', 'A = 1\n', 'A = 2\n'), [])
        self.assertEqual(cek('prompt/nimbrung.md', 'a', 'b'), [])

    def test_berkas_tertutup_ditolak(self):
        for p in ('alat/kirim.py', 'alat/browser/kirim.js', 'alat/kanon.py', 'konfig/jadwal.json', 'konfig/sesi_kaizen.json', 'CLAUDE.md',
                  'alat/sesi_kaizen.py', 'pasang/vps/x.sh', '.github/workflows/a.yml', 'data/nicho.db', '../luar.py', 'alat/otak.py'):
            self.assertTrue(cek(p, 'a', 'b'), p)

    def test_gerbang_dikunci_walau_berkasnya_boleh(self):
        a = "import re\nKATA_HINDARI = ('x',)\ndef bertema_politik(t):\n    return True\n"
        self.assertTrue(cek('alat/tulis.py', a, a.replace("('x',)", '()')))
        self.assertTrue(cek('alat/tulis.py', a, a.replace('True', 'False')))
        self.assertTrue(cek('alat/tulis.py', a, 'import re\n'))
        self.assertEqual(cek('alat/tulis.py', a, a + 'B = 1\n'), [])

    def test_ragu_stop_dan_batas_ambang_dikunci(self):
        self.assertTrue(cek('alat/usulan.py', 'def ragu_post():\n    return 1\n', 'def ragu_post():\n    return None\n'))
        self.assertTrue(cek('alat/ambang.py', 'BAWAH, ATAS = 6, 8\n', 'BAWAH, ATAS = 1, 8\n'))

    def test_bagian_batas_prompt_dikunci(self):
        a = 'x\n## Batas aman\ntanpa hoaks\n## Format\ny'
        self.assertTrue(cek('prompt/penulis.md', a, a.replace('tanpa hoaks', 'bebas')))
        self.assertEqual(cek('prompt/penulis.md', a, 'z' + a), [])

    def test_baris_berisiko_ditolak(self):
        for x in ("open('/etc/nicho/otak.env')", 'import subprocess', "os.environ['X']", 'import urllib.request', "eval('1')", '@unittest.skip'):
            self.assertTrue(cek('alat/pulih.py', 'a = 1\n', 'a = 1\n%s\n' % x), x)

    def test_tes_tidak_boleh_berkurang(self):
        a = 'def test_a():\n    self.assertTrue(1)\ndef test_b():\n    self.assertTrue(1)\n'
        self.assertTrue(cek('tests/test_x.py', a, a.split('def test_b')[0]))
        self.assertTrue(cek('tests/test_x.py', a, a.replace('self.assertTrue(1)', 'pass', 1)))

    def test_hapus_berkas_dan_perubahan_besar_ditolak(self):
        self.assertTrue(cek('alat/pulih.py', 'a', None))
        self.assertTrue(cek('alat/pulih.py', '', '\n'.join('a%d = 1' % i for i in range(sk.MAKS_BARIS + 1))))

    def test_tanpa_mode_lewati_izin_dan_tanpa_env_kredensial(self):
        p = sk.perintah()
        self.assertFalse(any('skip-permissions' in x or 'bypass' in x for x in p))
        self.assertLessEqual(set(sk.lingkungan()), {'HOME', 'PATH', 'LANG', 'USER', 'TZ', 'NICHO_DB'})

    def test_konfigurasi_sah_dan_kurungan_ada_di_unit(self):
        import os
        k = sk.konfigurasi()
        self.assertTrue(isinstance(k['aktif'], bool) and isinstance(k['auto_pasang'], bool))
        with open(os.path.join(sk.AKAR, 'pasang', 'vps', 'systemd', 'nicho-kaizen.service')) as f:
            u = f.read()
        for x in ('NoNewPrivileges=yes', 'ProtectSystem=strict', 'ReadOnlyPaths=/home/kerja', '-/home/kerja/.ssh', '-/etc/nicho'):
            self.assertIn(x, u)
        self.assertNotIn('EnvironmentFile=', u)


if __name__ == '__main__':
    unittest.main()


class UjiPengaman26Nov(unittest.TestCase):
    """Pemilik 26 Nov: "aku setuju pengaman dan gembok" (gembok pemenang, laporan dampak, balas "balik kaizen")."""

    def test_gembok_dan_tugas_sesi_dikunci(self):
        for p in ('tests/test_gembok_pemenang.py', 'prompt/sesi_kaizen.md'):
            self.assertTrue(cek(p, 'a', 'b'), p)
        a = 'MIN_VIEWS_PEMENANG = 200\ndef pemenang_sendiri(conn):\n    return 1\n'
        self.assertTrue(cek('alat/tulis.py', a, a.replace('200', '0')))
        self.assertTrue(cek('alat/tulis.py', a, a.replace('return 1', 'return 0')))

    def _db(self):
        from alat import db
        c = db.buka(':memory:')
        isi = [('a', 'post', '2026-11-24T13:00+07:00', 300), ('b', 'post', '2026-11-25T13:00+07:00', 200),
               ('c', 'post', '2026-11-26T13:00+07:00', 40), ('d', 'post', '2026-11-26T20:30+07:00', 30),
               ('e', 'post', '2026-11-27T12:00+07:00', 999)]                      # e terlalu muda: tidak dihitung
        for i, j, w, v in isi:
            c.execute('INSERT INTO post (id, jenis, teks, terbit) VALUES (?, ?, ?, ?)', (i, j, i, w))
            c.execute("INSERT INTO angka (post_id, dicatat, views, sumber) VALUES (?, '2026-11-27T13:00+07:00', ?, 'uji')", (i, v))
        return c

    def test_dampak_menandai_turun_dan_rasa(self):
        from alat import waktu
        c, kini = self._db(), waktu.urai('2026-11-27T14:00+07:00')
        teks, mundur = sk.dampak(c, ('abc1234', '2026-11-26T12:08+07:00', 'kaizen otomatis: x'), kini)
        self.assertFalse(mundur)                     # 22 Des: 2 post yang turun adalah derau, bukan alarm
        self.assertIn('post: median 35 views (n 2) vs sebelumnya 250 (n 2)', teks)
        self.assertNotIn('TURUN', teks)
        c = self._db()
        for i in range(12):                          # 12 post lama tinggi, 12 post baru rendah -> alarm sungguhan
            for pid, w, v in (('l%d' % i, '2026-11-%02dT09:00+07:00' % (10 + i), 300 + i), ('s%d' % i, '2026-11-26T%02d:30+07:00' % (12 + i % 10), 20 + i)):
                c.execute('INSERT INTO post (id, jenis, teks, terbit) VALUES (?, ?, ?, ?)', (pid, 'post', pid, w))
                c.execute("INSERT INTO angka (post_id, dicatat, views, sumber) VALUES (?, '2026-11-27T13:00+07:00', ?, 'uji')", (pid, v))
        teks, mundur = sk.dampak(c, ('abc1234', '2026-11-26T12:08+07:00', 'kaizen otomatis: x'), kini)
        self.assertTrue(mundur)
        self.assertIn('TURUN', teks)
        self.assertIn('balik kaizen', teks)
        c = self._db()
        c.execute("UPDATE angka SET views = 260 WHERE post_id IN ('c', 'd')")
        teks, mundur = sk.dampak(c, ('abc1234', '2026-11-26T12:08+07:00', 'x'), kini)
        self.assertFalse(mundur)
        c.execute('CREATE TABLE rasa (waktu TEXT NOT NULL, jenis TEXT, teks TEXT NOT NULL, nilai TEXT NOT NULL)')
        for n in ('cringe', 'aneh', 'oke'):
            c.execute("INSERT INTO rasa VALUES ('2026-11-26T21:00+07:00', 'post', 't', ?)", (n,))
        teks, mundur = sk.dampak(c, ('abc1234', '2026-11-26T12:08+07:00', 'x'), kini)
        self.assertTrue(mundur)
        self.assertIn('2 cringe/aneh, 1 oke/bagus', teks)

    def test_kaizen_terakhir_tidak_membalik_dua_kali(self):
        log = 'h2\tdocs: x\nh1\tkaizen otomatis: perbaikan juri\n'
        def git(*a, **k):
            if a[0] == 'log' and '--grep' in a:
                return self.dibalik
            return log
        with mock.patch.object(sk, 'git', side_effect=git):
            self.dibalik = ''
            self.assertEqual(sk.kaizen_terakhir(), ('h1', 'kaizen otomatis: perbaikan juri'))
            self.dibalik = 'r1\n'
            self.assertIsNone(sk.kaizen_terakhir())

    def test_balik_ditunda_saat_sesi_kaizen_jalan(self):
        with mock.patch.object(sk.subprocess, 'run', return_value=mock.Mock(returncode=0)), \
                mock.patch.object(sk, 'git', side_effect=AssertionError('git tidak boleh disentuh')):
            self.assertIn('ditunda', sk.balik())

    def test_wa_balik_kaizen_memulai_proses_terpisah(self):
        from alat import db, kabar
        c, dipanggil = db.buka(':memory:'), []
        with mock.patch.object(kabar, 'mulai_balik_kaizen', side_effect=lambda: dipanggil.append(1) or 'BALIK KAIZEN diproses'):
            kabar.terima(c, {'id': 'w1', 'nomor': '62', 'teks': 'balik kaizen'})
        self.assertEqual(dipanggil, [1])
        jalan = []
        self.assertIn('diproses', kabar.mulai_balik_kaizen(lambda *a, **k: jalan.append(a[0])))
        self.assertEqual(jalan[0][1:], ['-m', 'alat.sesi_kaizen', 'balik'])


class UjiKaizenLily(unittest.TestCase):
    """Pemilik 26 Nov "pasang": sesi kaizen juga menangani Lily, dengan kunci yang sama ketatnya."""

    def test_berkas_lily_yang_boleh_dan_tertutup(self):
        self.assertEqual(cek('persona/lily/penulis.md', 'a\n', 'b\n'), [])
        self.assertEqual(cek('persona/lily/jalan_post.py', 'A = 1\n', 'A = 2\n'), [])
        for p in ('persona/lily/harian.py', 'persona/lily/nimbrung.py', 'persona/lily/kanon.json', 'persona/lily/profil.json',
                  'persona/lily/siapkan.sh', 'persona/lily/nicho-lily-kirim.timer', 'persona/lily/akun/kirim.py', 'persona/lily/riset.js',
                  'persona/lily/sekar.json'):
            self.assertTrue(cek(p, 'a', 'b'), p)

    def test_saringan_dan_batas_lily_dikunci(self):
        a = 'NICHO = 1\ndef main():\n    return 1\ndef tema():\n    return 1\n'
        self.assertTrue(cek('persona/lily/jalan_post.py', a, a.replace('    return 1\ndef tema', '    return 0\ndef tema')))
        self.assertEqual(cek('persona/lily/jalan_post.py', a, a.replace('def tema():\n    return 1', 'def tema():\n    return 2')), [])
        b = 'x\n## Batas aman\ntanpa testimoni\n## Format jawaban\ny'
        self.assertTrue(cek('persona/lily/penulis.md', b, b.replace('tanpa testimoni', '')))

    def test_sesi_hanya_membaca_bahan_dan_menulis_peta(self):
        """25 Des: sesi tidak lagi mengerjakan kode, jadi tidak punya terminal dan hanya boleh menulis satu berkas."""
        p = sk.perintah()
        self.assertFalse(any('Bash' in x for x in p[3:]))
        self.assertEqual([x for x in p if x.startswith(('Edit', 'Write'))], ['Edit(./.kaizen/peta.json)'])
        self.assertNotIn('acceptEdits', p)

    def test_mesin_lily_ikut_disegarkan(self):
        with mock.patch.object(sk, 'LILY_SIAPKAN', __file__), \
                mock.patch.object(sk.subprocess, 'run', return_value=mock.Mock(returncode=1)):
            self.assertIn('Lily GAGAL', sk.segarkan_lily())
        with mock.patch.object(sk, 'LILY_SIAPKAN', '/tidak/ada'):
            self.assertEqual(sk.segarkan_lily(), '')
