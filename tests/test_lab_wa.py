"""Perintah lab & obrolan ber-otak lewat WA (alat/lab/wa.py + routing alat/kabar.terima). Tanpa jaringan/AI sungguhan."""
import datetime as dt
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from unittest import mock

from alat import db, kabar, waktu
from alat.lab import kirim as labkirim
from alat.lab import wa
from alat.otak import OtakGagal

SEKARANG = dt.datetime(2026, 11, 8, 14, 0, tzinfo=waktu.WIB)
LINK = 'https://s.shopee.co.id/an_redir?origin_link=x&affiliate_id=1&sub_id=lab-261108-nim1-sepwan-A'


class OtakTiruan:
    def __init__(self, jawab='FAKTA: nimbrung A 1 terkirim. DUGAAN: jam siang lebih ramai.', galat=None):
        self.jawab, self.galat, self.tanya_ke = jawab, galat, []

    def tanya(self, sistem, pesan, keperluan=''):
        self.tanya_ke.append((sistem, pesan, keperluan))
        if self.galat:
            raise self.galat
        return {'teks': self.jawab, 'jalur': 'tiruan'}


def isi_kabar(conn):
    return [(r['akun'], r['teks']) for r in conn.execute('SELECT akun, teks FROM kabar ORDER BY id')]


class Dasar(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.jalur_lab = os.path.join(self.folder, 'lab.db')
        self.env = mock.patch.dict(os.environ, {'LAB_DB': self.jalur_lab})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.batas = mock.patch.object(wa, '_batas_lab', return_value=dict(
            labkirim.BATAS_BAWAAN, per_hari={'post': 3, 'nimbrung': 12, 'link_balasan': 10}))
        self.batas.start()
        self.addCleanup(self.batas.stop)
        self.conn = db.buka(':memory:')

    def lab(self, kiriman=()):
        cl = labkirim.buka(self.jalur_lab)            # skema nicho (keadaan/kejadian) + mirror + kirim_lab
        for k in kiriman:
            isi = dict({'waktu': waktu.iso(SEKARANG - dt.timedelta(minutes=30)), 'uji': 0, 'status': 'terkirim',
                        'lengan': None, 'url_hasil': None, 'kategori': None}, **k)
            cl.execute('INSERT INTO kirim_lab (waktu, jenis, uji, teks, lengan, status, url_hasil, kategori) '
                       'VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (isi['waktu'], isi['jenis'], isi['uji'], isi['teks'],
                                                           isi['lengan'], isi['status'], isi['url_hasil'], isi['kategori']))
        cl.commit()
        return cl


class UjiRouting(Dasar):
    def terima(self, pid, teks):
        return kabar.terima(self.conn, {'id': pid, 'nomor': '628100', 'teks': teks})

    def test_routing(self):
        with mock.patch.object(wa, 'tangani_lab', return_value='jawab lab') as lab, \
                mock.patch.object(wa, 'ngobrol', return_value=None) as obrol:
            self.terima('1', 'lab status')
            self.terima('2', 'sintenasmanee_ gimana hari ini?')
            self.terima('3', 'Status?')
            self.terima('4', 'jeda')
            self.terima('5', 'kenapa views post tadi pagi kecil ya')
            self.terima('6', 'label harga itu apa')          # "label" bukan "lab"
            self.terima('7', '')
        self.assertEqual([c.args[1] for c in lab.call_args_list], ['lab status', 'sintenasmanee_ gimana hari ini?'])
        self.assertEqual([c.args[1] for c in obrol.call_args_list],
                         ['kenapa views post tadi pagi kecil ya', 'label harga itu apa'])
        k = isi_kabar(self.conn)
        self.assertEqual(k[0], ('sintenasmanee_', 'sintenasmanee_ · jawab lab'))
        self.assertTrue(any('hari ini:' in t for _, t in k))                 # status nicho tetap
        self.assertTrue(kabar.dijeda(self.conn))                               # jeda nicho tetap
        self.assertIn('ngobrol (otak claude2)', k[-1][1])                      # pesan kosong -> bantuan
        self.assertEqual(len(k), 5)                                           # ngobrol (None) tidak mengantrekan apa pun

    def test_bantuan_memuat_lab(self):
        self.assertIn('lab status', kabar.BANTUAN)
        self.assertIn('lab evaluasi', wa.tangani_lab(self.conn, 'lab bantuan'))
        self.assertIn('lab rak', wa.tangani_lab(self.conn, 'lab'))


class UjiPerintahLab(Dasar):
    def test_status_hitung_per_jenis_dan_lengan(self):
        cl = self.lab([
            {'jenis': 'post', 'teks': 'racun sepatu murah'},
            {'jenis': 'nimbrung', 'teks': 'ini linknya kak ' + LINK, 'lengan': 'A', 'url_hasil': 'https://x/1'},
            {'jenis': 'nimbrung', 'teks': 'sepatu ini emang enak dipakai jalan', 'lengan': 'C'},
            {'jenis': 'balas_sendiri', 'teks': 'link: ' + LINK},
            {'jenis': 'nimbrung', 'teks': 'ditahan', 'lengan': 'B', 'status': 'ditahan'},
            {'jenis': 'post', 'teks': 'kemarin', 'waktu': waktu.iso(SEKARANG - dt.timedelta(days=1))},
        ])
        t = wa.teks_status_lab(cl, SEKARANG)
        self.assertIn('penunggu lab: NORMAL', t)
        self.assertIn('post 1/3', t)
        self.assertIn('nimbrung 2/12 (A 1 · B 0 · C 1)', t)
        self.assertIn('balas_sendiri 1', t)
        self.assertIn('balasan ber-link 2/10', t)
        self.assertIn('ditahan 1', t)
        self.assertIn('uji klik', t)
        self.assertIn('lab status', wa.tangani_lab(self.conn, 'lab status'))

    def test_jeda_lanjut_di_db_lab(self):
        self.lab().close()
        self.assertIn('DIJEDA', wa.tangani_lab(self.conn, 'lab jeda'))
        cl = wa.buka_lab()
        self.assertIn('sejak', kabar.keadaan(cl, wa.KUNCI_JEDA_LAB))
        self.assertIn('DIJEDA', wa.teks_status_lab(cl, SEKARANG))
        self.assertFalse(kabar.dijeda(self.conn))                             # nicho tidak ikut dijeda
        self.assertIn('dilepas', wa.tangani_lab(self.conn, 'Lab lanjut'))
        self.assertIsNone(kabar.keadaan(cl, wa.KUNCI_JEDA_LAB))
        cl.close()

    def test_lanjut_melepas_penunggu_pemilik_tapi_bukan_tahan(self):
        from alat.penunggu import NORMAL, TAHAN, Penunggu
        cl = self.lab()
        Penunggu(cl).lapor('pemilik', 'CAPTCHA/verifikasi Shopee affiliate di https://affiliate.shopee.co.id/x')
        t = wa.tangani_lab(self.conn, 'lab lanjut')
        self.assertIn('penunggu lab dilepas dari TUNGGU_PEMILIK', t)
        self.assertEqual(Penunggu(cl).status, NORMAL)
        self.assertEqual(cl.execute("SELECT detail FROM kejadian ORDER BY id DESC LIMIT 1").fetchone()['detail'],
                         'lanjut oleh pemilik lewat WA "lab lanjut"')
        Penunggu(cl).lapor('batas', 'HTTP 429')                              # pembatasan: tetap ditunggu mesin
        t = wa.tangani_lab(self.conn, 'lab lanjut')
        self.assertNotIn('penunggu lab dilepas', t)
        self.assertIn('penunggu lab masih TAHAN', t)
        self.assertEqual(Penunggu(cl).status, TAHAN)
        cl.close()

    def test_jeda_saat_db_lab_belum_ada(self):
        self.assertIn('DIJEDA', wa.tangani_lab(self.conn, 'lab jeda'))
        self.assertTrue(os.path.exists(self.jalur_lab))

    def test_rak_hanya_aktif(self):
        cl = self.lab()
        cl.execute('CREATE TABLE rak (id INTEGER PRIMARY KEY, nama TEXT, harga INTEGER, kategori TEXT, aktif INTEGER)')
        cl.executemany('INSERT INTO rak (nama, harga, kategori, aktif) VALUES (?, ?, ?, ?)',
                       [('Flatshoes Mika', 59000, 'sepwan', 1), ('Sandal Lama', 30000, 'sepwan', 0)])
        cl.commit()
        t = wa.tangani_lab(self.conn, 'lab rak')
        self.assertIn('Flatshoes Mika', t)
        self.assertIn('Rp59000', t)
        self.assertNotIn('Sandal Lama', t)

    def test_db_lab_tidak_ada(self):
        for p in ('lab status', 'lab rak', 'lab evaluasi'):
            self.assertIn('DB lab belum ada', wa.tangani_lab(self.conn, p))

    def test_tabel_lab_belum_ada(self):
        sqlite3.connect(self.jalur_lab).close()                                # berkas ada, tabel kosong
        t = wa.tangani_lab(self.conn, 'lab status')
        self.assertIn('belum pernah jalan', t)
        self.assertIn('kirim_lab belum dibuat', t)
        self.assertIn('belum ada', wa.tangani_lab(self.conn, 'lab rak'))
        self.assertIn('dilepas', wa.tangani_lab(self.conn, 'lab lanjut'))
        with mock.patch.dict(sys.modules, {'alat.lab.otomat': None}):        # modul paralel belum ada
            self.assertIn('belum terpasang', wa.tangani_lab(self.conn, 'lab evaluasi'))

    def test_evaluasi_segar_dan_basi(self):
        cl = self.lab()
        cl.execute('CREATE TABLE evaluasi_lab (id INTEGER PRIMARY KEY, waktu TEXT, teks TEXT)')
        cl.execute('INSERT INTO evaluasi_lab (waktu, teks) VALUES (?, ?)',
                   (waktu.iso(waktu.sekarang() - dt.timedelta(hours=1)), 'lengan A menang 3 klik'))
        cl.commit()
        self.assertIn('lengan A menang 3 klik', wa.tangani_lab(self.conn, 'lab evaluasi'))
        dipanggil = []

        def evaluasi(c, kirim_wa=True):
            dipanggil.append(kirim_wa)
            return {'teks': 'evaluasi baru: lengan C kalah'}
        t = wa.lab_evaluasi(self.conn, sinkron=True, evaluasi=evaluasi,
                            sekarang=waktu.sekarang() + dt.timedelta(hours=8))
        self.assertIn('sedang menjalankan evaluasi baru', t)
        self.assertIn('lengan A menang 3 klik', t)                           # yang lama tetap ditampilkan
        self.assertEqual(dipanggil, [False])
        self.assertEqual(isi_kabar(self.conn)[-1], ('sintenasmanee_', 'sintenasmanee_ · evaluasi lab baru:\n'
                                                                      'evaluasi baru: lengan C kalah'))


class UjiNgobrol(Dasar):
    def test_konteks_riwayat_dan_akun(self):
        cl = self.lab([{'jenis': 'nimbrung', 'teks': 'kak ini sepatunya ' + LINK, 'lengan': 'A',
                        'url_hasil': 'https://www.threads.com/@sintenasmanee_/post/ABC'}])
        cl.execute('CREATE TABLE evaluasi_lab (id INTEGER PRIMARY KEY, waktu TEXT, teks TEXT)')
        cl.execute("INSERT INTO evaluasi_lab (waktu, teks) VALUES ('2026-11-08T12:00+07:00', 'EVAL-PENANDA')")
        cl.commit()
        o = OtakTiruan()
        self.assertIsNone(wa.ngobrol(self.conn, 'gimana hasil hari ini?', sinkron=True, otak=o, sekarang=SEKARANG))
        sistem, pesan, keperluan = o.tanya_ke[0]
        self.assertIn('FAKTA', sistem)
        self.assertIn('lab jeda', sistem)
        self.assertEqual(keperluan, 'obrolan_wa')
        for penanda in ('STATUS NICHO', 'hari ini:', 'EVAL-PENANDA', 'kak ini sepatunya', '@sintenasmanee_/post/ABC',
                        'gimana hasil hari ini?'):
            self.assertIn(penanda, pesan)
        self.assertLessEqual(len(pesan.split('# DATA KONTEKS\n')[1].split('\n\n# RIWAYAT')[0]), wa.MAKS_KONTEKS)
        self.assertEqual(isi_kabar(self.conn)[-1][0], 'nicho.thori')
        # giliran kedua (konteks lab) memuat riwayat & dikirim atas nama akun lab
        self.assertIsNone(wa.tangani_lab(self.conn, 'lab kenapa lengan C belum ada klik?', sinkron=True, otak=o))
        self.assertIn('gimana hasil hari ini?', o.tanya_ke[1][1].split('# RIWAYAT')[1])
        self.assertIn('Fokus: mesin LAB', o.tanya_ke[1][1])
        self.assertEqual(isi_kabar(self.conn)[-1][0], 'sintenasmanee_')
        peran = [r['peran'] for r in self.conn.execute('SELECT peran FROM obrolan_wa ORDER BY id')]
        self.assertEqual(peran, ['pemilik', 'otak', 'pemilik', 'otak'])

    def test_jawaban_dirapikan_dan_dipotong(self):
        o = OtakTiruan(jawab='## Judul\n**tebal** ' + 'x' * 3000)
        wa.ngobrol(self.conn, 'halo', sinkron=True, otak=o)
        t = isi_kabar(self.conn)[-1][1]
        self.assertNotIn('**', t)
        self.assertNotIn('#', t)
        self.assertLessEqual(len(t), wa.MAKS_JAWABAN + 20)

    def test_sibuk(self):
        self.assertTrue(wa._kunci_obrolan.acquire(blocking=False))
        try:
            o = OtakTiruan()
            self.assertIn('masih menjawab pesan sebelumnya', wa.ngobrol(self.conn, 'halo', sinkron=True, otak=o))
            self.assertEqual(o.tanya_ke, [])
        finally:
            wa._kunci_obrolan.release()

    def test_batas_harian(self):
        o = OtakTiruan()
        kabar.keadaan(self.conn, wa.KUNCI_HITUNG, {'tanggal': waktu.sekarang().date().isoformat(), 'n': 39})
        self.assertIsNone(wa.ngobrol(self.conn, 'satu lagi', sinkron=True, otak=o))
        self.assertIn('batas obrolan otak', wa.ngobrol(self.conn, 'lagi', sinkron=True, otak=o))
        self.assertEqual(len(o.tanya_ke), 1)
        kabar.keadaan(self.conn, wa.KUNCI_HITUNG, {'tanggal': '2026-11-07', 'n': 40})     # hari lain = mulai 0
        self.assertIsNone(wa.ngobrol(self.conn, 'besoknya', sinkron=True, otak=o))

    def test_galat_otak(self):
        o = OtakTiruan(galat=OtakGagal('semua jalur gagal: claude2: waktu habis (180 dtk)', fatal=True))
        self.assertIsNone(wa.ngobrol(self.conn, 'halo', sinkron=True, otak=o))
        t = isi_kabar(self.conn)[-1][1]
        self.assertIn('otak lagi tidak bisa dipakai (claude2: waktu habis', t)
        self.assertIn('lab status', t)
        self.assertEqual([r['peran'] for r in self.conn.execute('SELECT peran FROM obrolan_wa')], ['pemilik'])
        self.assertFalse(wa._kunci_obrolan.locked())                          # kunci dilepas setelah galat

    def test_otak_bawaan_hanya_claude2(self):
        o = wa.otak_bawaan(self.conn)
        self.assertEqual([j.jalur for j in o.jalur], ['claude2'])
        self.assertEqual(o.jalur[0].batas, wa.BATAS_OTAK_DETIK)

    def test_thread_memakai_koneksi_sendiri(self):
        jalur = os.path.join(self.folder, 'nicho.db')
        conn = db.buka(jalur)
        selesai = threading.Event()

        class O(OtakTiruan):
            def tanya(s, sistem, pesan, keperluan=''):
                s.ident = threading.get_ident()
                return OtakTiruan.tanya(s, sistem, pesan, keperluan)
        o = O()
        asli = kabar.kabarkan

        def kabarkan(c, teks, akun=kabar.AKUN_UTAMA, **k):
            self.assertIsNot(c, conn)
            r = asli(c, teks, akun, **k)
            selesai.set()
            return r
        with mock.patch.object(kabar, 'kabarkan', kabarkan):
            self.assertIsNone(wa.ngobrol(conn, 'halo dari thread', otak=o))
            self.assertTrue(selesai.wait(10))
            for _ in range(100):                                              # tunggu thread melepas kunci
                if not wa._kunci_obrolan.locked():
                    break
                threading.Event().wait(0.05)
        self.assertNotEqual(o.ident, threading.get_ident())
        conn.close()
        c2 = db.buka(jalur)
        self.assertEqual(len(isi_kabar(c2)), 1)
        c2.close()


if __name__ == '__main__':
    unittest.main()
