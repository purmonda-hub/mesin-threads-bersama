"""Post harian Lily: diam = terkirim hanya bila cukup yakin; tolak/jeda selalu menang."""
import importlib.util
import os
import tempfile
import unittest
from unittest import mock

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def muat():
    os.environ['LILY_DIR'] = tempfile.mkdtemp()
    s = importlib.util.spec_from_file_location('harian', os.path.join(AKAR, 'persona', 'lily', 'harian.py'))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


class Senyap(unittest.TestCase):
    """Cetakan skrip Lily dibungkam: 25 Nov baris terakhir "slot ini ditolak pemilik" membuat sesi kaizen mengira tes gagal (mencari "OK")."""

    def run(self, result=None):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            return super().run(result)


class UjiHarian(Senyap):
    def setUp(self):
        self.m = muat()

    def test_catat_pengikut_dan_selisih(self):
        import sqlite3
        c = sqlite3.connect(':memory:')
        c.execute('CREATE TABLE akun_angka (dicatat TEXT PRIMARY KEY, pengikut INTEGER, sumber TEXT, bukti TEXT)')
        self.assertIsNone(self.m.catat_pengikut(c, 1, '2026-12-02T20:00+07:00'))
        self.assertEqual(self.m.catat_pengikut(c, 4, '2026-12-03T20:00+07:00'), 3)
        self.assertIsNone(self.m.catat_pengikut(c, None))
        self.assertEqual(c.execute('SELECT COUNT(*) FROM akun_angka').fetchone()[0], 2)

    def test_pilih_hanya_yang_cukup_yakin(self):
        u = [{'teks': 'a', 'skor': {'peluang': 6.0, 'janji': 'haru'}}, {'teks': 'b', 'skor': {'peluang': 8.0, 'janji': 'tawa'}}]
        self.assertIsNone(self.m.pilih(u, 7.0))
        self.assertEqual(self.m.pilih(u + [{'teks': 'c', 'skor': {'peluang': 7.0, 'janji': 'haru'}}], 7.0)['teks'], 'c')

    def test_panjang_bergantian_bila_peluang_sama(self):
        u = [{'teks': 'a' * 300, 'skor': {'peluang': 7.0, 'janji': 'haru', 'arousal': 8}},
             {'teks': 'b' * 90, 'skor': {'peluang': 7.0, 'janji': 'haru', 'arousal': 6}}]
        self.assertEqual(self.m.pilih(u, 7.0)['teks'][0], 'a')
        self.assertEqual(self.m.pilih(u, 7.0, 'z' * 310)['teks'][0], 'b')
        u[0]['skor']['peluang'] = 8.0
        self.assertEqual(self.m.pilih(u, 7.0, 'z' * 310)['teks'][0], 'a')

    def test_resep_breakout_dikunci_di_slot_20(self):
        """29 Des, pemilik: "yg penting dapet trafficnya harus di lock". Hanya memilih di antara draf yang sudah lolos ambang."""
        m = self.m
        r = {'teks': 'grup keluarga: patungan 150rb per KK', 'skor': {'peluang': 7.0, 'janji': 'haru'}}
        lain = {'teks': 'anakku ketiduran di bahuku pas antre', 'skor': {'peluang': 8.0, 'janji': 'haru'}}
        self.assertTrue(m.resep(r['teks'])); self.assertTrue(m.resep('kakakku chat: dek, ada 300rb gak?'))
        self.assertTrue(m.resep('temen deketku: di rumahku aja ya, lagi gak bisa bayar parkir 5rb'))
        self.assertFalse(m.resep(lain['teks'])); self.assertFalse(m.resep('ibuku nanya kabar')); self.assertFalse(m.resep('galon naik 2rb'))
        self.assertIs(m.pilih([lain, r], 6.0), lain)
        self.assertIs(m.pilih([lain, r], 6.0, kunci=True), r)
        self.assertIs(m.pilih([lain], 6.0, kunci=True), lain)                      # tidak ada resep -> pilihan biasa
        r['skor']['peluang'] = 5.0
        self.assertIs(m.pilih([lain, r], 6.0, kunci=True), lain)                   # di bawah ambang tidak dipaksa

    def test_slot_22_tidak_kembar(self):
        m = self.m; r = {'teks': 'adikku pinjem 200rb'}; b = {'teks': 'anakku nanya kenapa bulan ikut pulang'}
        self.assertEqual(m.tanpa_kembar([r, b], 'grup keluarga: patungan 150rb'), [b])
        self.assertEqual(m.tanpa_kembar([r, b], 'hujan terus'), [r, b])

    def test_cadangan_ikut_bersaing_12_jam(self):
        m, kini = self.m, 1_800_000_000
        baru = [{'teks': 'garem', 'skor': {'peluang': 7.0, 'arousal': 6, 'janji': 'validasi'}}]
        cad = [{'teks': 'kelurahan', 'skor': {'peluang': 7.0, 'arousal': 7, 'janji': 'marah_bareng'}, 'waktu': kini - 3 * 3600},
               {'teks': 'basi', 'skor': {'peluang': 9.0, 'janji': 'haru'}, 'waktu': kini - 13 * 3600},
               {'teks': 'sudah', 'skor': {'peluang': 9.0, 'janji': 'haru'}, 'waktu': kini - 3600}]
        u = m.gabung_cadangan(baru, cad, kini, terkirim=['sudah'])
        self.assertEqual([x['teks'] for x in u], ['garem', 'kelurahan'])          # basi (>12 jam) & sudah terkirim tidak ikut
        x = m.pilih(u, 6.0)
        self.assertEqual(x['teks'], 'kelurahan')                                   # peluang sama, arousal lebih tinggi
        m.simpan_cadangan(u, x, 6.0)
        self.assertEqual([y['teks'] for y in m.baca(m.C, [])], ['garem'])         # yang kalah disimpan untuk slot berikutnya

    def test_pantau_titik_dan_bendera(self):
        m = self.m
        self.assertEqual(m.titik_jatuh(0.5, []), [])
        self.assertEqual(m.titik_jatuh(2.2, [1]), [2])
        self.assertEqual(m.titik_jatuh(6.5, [1, 2]), [3, 6])               # titik terlewat dicatat sekali, tidak dobel
        self.assertEqual(m.titik_jatuh(26, []), [24])                    # 17 Des: titik <= 6 jam terlewat masih dicatat
        self.assertEqual(m.titik_jatuh(40, [1, 2, 3, 6, 12, 24]), [])
        self.assertEqual(m.titik_jatuh(73, [1, 2, 3, 6, 12, 24]), [72])      # + 72 jam
        self.assertEqual(m.titik_jatuh(169, [1, 2, 3, 6, 12, 24, 72]), [168])   # + 7 hari
        self.assertEqual(m.titik_jatuh(171, []), [])
        self.assertEqual(m.bendera(300, 12, 6), 'NAIK')
        self.assertEqual(m.bendera(30, 8, 6), None)                         # 3x median tetapi < 200: bukan naik
        self.assertEqual(m.bendera(2, 12, 6), 'SEPI')
        self.assertEqual(m.bendera(2, 12, 3), None)                         # pembanding < 5: belum boleh menyebut sepi
        self.assertIsNone(m.bendera(None, 12, 6))
        from alat import db
        c = db.buka(':memory:')
        for i, v in enumerate((10, 20, 30)):
            c.execute("INSERT INTO post (id, jenis, teks, terbit) VALUES (?, 'post', 't', '2026-11-26T10:00+07:00')", (str(i),))
            c.execute("INSERT INTO angka (post_id, dicatat, umur_menit, views, sumber) VALUES (?, 'x', 120, ?, 'api')", (str(i), v))
        self.assertEqual(m.median_2jam(c, '2'), (20, 2))

    def test_topik_post_mengikuti_isi(self):
        m = self.m
        self.assertEqual(m.topik_post('anakku mau masuk SD tahun depan, seragamnya udah dibeli'), 'Parenting')
        self.assertEqual(m.topik_post('mertua dateng tiba-tiba pas rumah berantakan'), 'Keluarga')
        self.assertEqual(m.topik_post('kondangan temen kantor, amplop 50rb'), 'Pernikahan')
        self.assertEqual(m.topik_post('sisa uang belanja tinggal 20rb sampe tanggal 1'), 'Ibu Rumah Tangga')
        self.assertEqual(m.topik_post('jadi ibu rumah tangga itu kerja tanpa jam pulang'), 'Ibu Rumah Tangga')   # bukan "Keluarga" karena kata ibu

    def test_kirim_memasang_topik(self):
        m = self.m
        m.tulis(m.R, {'tanggal': m.hari(), 'teks': 'anakku nanya kenapa aku nggak kerja', 'dikirim': False})
        os.makedirs(os.path.join(m.A, 'draf'), exist_ok=True)
        dipanggil = []
        hasil = mock.Mock(stdout='TERKIRIM https://x', stderr='')
        with mock.patch.object(m.subprocess, 'run', side_effect=lambda a, **k: dipanggil.append(a) or hasil), \
                mock.patch.object(m, 'kabari') as k, mock.patch.object(m.time, 'localtime', return_value=m.time.localtime()):
            m.JAM = [(m.time.localtime().tm_hour, 'x')]
            m.kirim()
        self.assertEqual(dipanggil[0][-2:], ['--topik', 'Parenting'])
        self.assertIn('topik Parenting', k.call_args.args[0])

    def test_tolak_dan_jeda_menang(self):
        r = {'tanggal': '2026-11-24', 'teks': 'x', 'dikirim': False}
        self.assertIsNone(self.m.boleh({}, r, '2026-11-24'))
        self.assertIn('dijeda', self.m.boleh({'jeda': True}, r, '2026-11-24'))
        self.assertIn('ditolak', self.m.boleh({'tolak': '2026-11-24'}, r, '2026-11-24'))
        self.assertIn('bukan rencana', self.m.boleh({}, r, '2026-11-25'))
        self.assertIn('sudah dikirim', self.m.boleh({}, dict(r, dikirim=True), '2026-11-24'))

    def test_batas_hari_dan_rencana_tidak_ditimpa(self):
        m = self.m
        self.assertEqual(m.batas(), m.BATAS_HARI)
        m.tulis(m.S, {'batas': {'tanggal': m.hari(), 'n': 2}})
        self.assertEqual(m.batas(), 2)
        m.tulis(m.S, {'batas': {'tanggal': '2000-01-01', 'n': 9}})
        self.assertEqual(m.batas(), m.BATAS_HARI)
        m.tulis(m.R, {'tanggal': m.hari(), 'teks': 'x', 'dikirim': False})
        with mock.patch.object(m.subprocess, 'run', side_effect=AssertionError('tidak boleh riset lagi')):
            m.siang()

    def test_kirim_tidak_memanggil_bila_ditolak(self):
        m = self.m
        m.tulis(m.R, {'tanggal': m.hari(), 'teks': 'x', 'dikirim': False})
        m.tulis(m.S, {'tolak': m.hari()})
        with mock.patch.object(m.subprocess, 'run', side_effect=AssertionError('tidak boleh memanggil pengirim')), \
                mock.patch.object(m, 'kabari', side_effect=AssertionError('tidak perlu kabar')):
            m.kirim()
        self.assertNotIn('tolak', m.baca(m.S))            # berlaku untuk satu kiriman saja
        self.assertTrue(m.baca(m.R)['dikirim'])

    def test_tolak_tanpa_rencana_melewati_satu_slot(self):
        m = self.m
        m.tulis(m.S, {'tolak': m.hari()})
        with mock.patch.object(m.subprocess, 'run', side_effect=AssertionError('tidak boleh riset')):
            m.siang()
        self.assertNotIn('tolak', m.baca(m.S))

    def test_rencana_slot_lain_tidak_menyusul(self):
        m = self.m
        m.tulis(m.R, {'tanggal': m.hari(), 'slot': '20.00', 'teks': 'x', 'dikirim': False})
        jam = m.time.struct_time((2026, 11, 24, 22, 5, 0, 1, 328, 0))
        with mock.patch.object(m, 'boleh', return_value=None), mock.patch.object(m.time, 'localtime', return_value=jam), \
                mock.patch.object(m.subprocess, 'run', side_effect=AssertionError('tidak boleh mengirim')):
            m.kirim()

    def test_jeda_tetap_berhenti(self):
        m = self.m
        m.tulis(m.S, {'jeda': True})
        with mock.patch.object(m.subprocess, 'run', side_effect=AssertionError('tidak boleh riset')):
            m.siang()
        self.assertTrue(m.baca(m.S)['jeda'])

    def test_slot(self):
        self.assertEqual([self.m.slot_kini(j)[1] for j in (8, 11, 15, 18, 21, 23)], ['20.00', '20.00', '20.00', '20.00', '22.00', '22.00'])   # 10 Des: 2 post/hari
        self.assertEqual(self.m.BATAS_HARI, len(self.m.JAM))

    def test_kiriman_masuk_db_lily(self):
        import sqlite3
        m = self.m
        from alat import db
        c = db.buka(':memory:')
        with open(os.path.join(m.A, 'kiriman.jsonl'), 'w') as f:
            f.write('{"waktu": 1795500000, "id": "x1", "teks": "bedak tinggal sisa"}\n')
        m.selaraskan(c); m.selaraskan(c)
        self.assertEqual(c.execute('SELECT count(*) FROM post').fetchone()[0], 1)
        from alat import tulis
        from alat import waktu
        self.assertIsInstance(tulis.kiriman_lama(c, hari=9999), list)


class UjiCeritaAsli(Senyap):
    def test_bank_cerita_ikut_kanon(self):
        m = muat()
        from alat import kanon
        asli = kanon.muat
        with open(os.path.join(m.A, 'cerita.json'), 'w') as f:
            f.write('[{"teks": "pernah menggambar sampai subuh", "izin_suami": false}]')
        try:
            m.pasang_bank()
            m.pasang_bank()
            k = kanon.muat(os.path.join(AKAR, 'persona', 'lily', 'kanon.json'))
        finally:
            kanon.muat = asli
        self.assertEqual([f['fakta'] for f in k['fakta'] if 'BANK CERITA' in f['fakta']], ['BANK CERITA: pernah menggambar sampai subuh'])
        self.assertTrue(any('hangat atau netral' in x for x in k['belum_diputuskan']))


class UjiTema(Senyap):
    def test_tema_utama(self):
        s = importlib.util.spec_from_file_location('jalan_post', os.path.join(AKAR, 'persona', 'lily', 'jalan_post.py'))
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        self.assertEqual(m.tema('Bedakku tinggal sisa, lipstik juga'), 'rias')
        self.assertEqual(m.tema('sayur lodeh lagi, masak apa'), 'masak')
        self.assertIsNone(m.tema('hujan terus'))
        self.assertIn('SORE', m.suasana(16))

    def test_dapur_kata_tempat_bukan_tema_masak(self):
        # Kaizen 21 Des: post 19 Des 22.10 (kejutan suami, "nyusul ke dapur") dicap tema 'masak' karena kata "dapur", jadi 'masak'
        # diistirahatkan; satu-satunya draf lolos slot 20.00 tgl 20 (me-time malam "duduk di lantai dapur", peluang 7) ikut dibuang
        # -> slot kosong ("0 calon"). Kata tempat bukan tema; tema masak tetap dikenali dari kata masaknya.
        s = importlib.util.spec_from_file_location('jalan_post', os.path.join(AKAR, 'persona', 'lily', 'jalan_post.py'))
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        terbit = 'jam 10 malem aku mau ambil es batu, suami buru2 nyusul ke dapur "eh jangan, kulkasnya jangan dibuka dulu"'
        draf = 'anak sama suami udh tidur. aku makan nasi sisa pake abon sambil duduk di lantai dapur, rasanya kayak lagi cuti'
        self.assertIsNone(m.tema(terbit))
        self.assertIsNone(m.tema(draf))
        self.assertNotIn(m.tema(draf), {m.tema(terbit)} - {None})        # saringan pilih di main: draf ini tidak lagi dibuang
        self.assertEqual(m.tema('mertuaku gak pernah nanya aku bisa masak apa enggak. di dapur dia cuma bilang bumbunya kurang'), 'masak')


if __name__ == '__main__':
    unittest.main()
