"""Evaluasi berjenjang lab (pemilik 14 Nov): angka per titik +1/+3/+6/+24 jam, papan skor per ember pengikut, dan keputusan
yang langsung dipakai nimbrung (balasan tanpa link ke ember sepi dijatah per hari)."""
import datetime as dt
import json

from alat import waktu
from alat.lab import jenjang
from alat.lab import otomat as o
from alat.lab import rak
from tests.test_lab_otomat import AKUN, SEKARANG, Dasar, OtakTiruan, Pembaca, Pengirim, item

ATURAN = dict(jenjang.BAWAAN, min_n=6, views_sepi=20, jatah_sepi_per_hari=2)


def tearDownModule():
    pass


class UjiJenjang(Dasar):
    def kiriman(self, kode, jam_lalu, jenis='nimbrung', lengan='C', bacaan=(), pengikut=..., sekarang=SEKARANG):
        t0 = sekarang - dt.timedelta(hours=jam_lalu)
        url = 'https://www.threads.com/@%s/post/%s' % (AKUN, kode)
        self.kirim_lab(jenis, 'teks ' + kode, t0, url_hasil=url, lengan=lengan if jenis == 'nimbrung' else 'N',
                       target_url='https://www.threads.com/@orang/post/T' + kode if jenis == 'nimbrung' else None)
        i = self.conn.execute('SELECT MAX(id) FROM kirim_lab').fetchone()[0]
        for jam, views in bacaan:
            self.conn.execute("INSERT INTO angka_lab (url, waktu, views, suka, balasan, sumber) VALUES (?, ?, ?, 0, 0, 'post')",
                              (url, waktu.iso(t0 + dt.timedelta(hours=jam)), views))
        if pengikut is not ...:
            jenjang.simpan_ciri(self.conn, i, pengikut)
        self.conn.commit()
        return i, url

    def test_titik_dicatat_dari_bacaan_pertama_di_jendelanya(self):
        i, url = self.kiriman('A', 5, bacaan=[(0.5, 2), (1.2, 5), (1.7, 6), (3.4, 12)])
        baru = jenjang.catat(self.conn, SEKARANG)
        self.assertEqual([(b['titik'], b['views']) for b in baru], [(1, 5), (3, 12)])     # +6 & +24 belum waktunya
        self.assertEqual(jenjang.catat(self.conn, SEKARANG), [])                          # tidak dicatat dua kali
        self.assertEqual(jenjang.jatuh_tempo(self.conn, SEKARANG), [])
        nanti = SEKARANG + dt.timedelta(hours=1.5)                                        # umur 6,5 jam: titik +6 menunggu bacaan
        self.assertEqual(jenjang.jatuh_tempo(self.conn, nanti), [url])
        self.assertEqual(jenjang.catat(self.conn, nanti), [])
        lewat = SEKARANG + dt.timedelta(hours=5)                                          # umur 10 jam: jendela +6 (6-9) lewat
        self.assertEqual([(b['titik'], b['views']) for b in jenjang.catat(self.conn, lewat)], [(6, None)])
        self.assertEqual(jenjang.per_kiriman(self.conn, {i}), {i: {'views_1j': 5, 'views_3j': 12}})

    def test_papan_keputusan_dan_kabar_hanya_saat_berubah(self):
        for n, v in enumerate([5, 8, 12, 15, 3, 9]):
            self.kiriman('K%d' % n, 5, bacaan=[(3.2, v)], pengikut=200)
        for n, v in enumerate([300, 400]):
            self.kiriman('B%d' % n, 5, bacaan=[(3.2, v)], pengikut=25000)
        self.kiriman('P', 5, jenis='post', bacaan=[(3.2, 1)])                             # post tidak masuk papan nimbrung
        h = jenjang.perbarui(self.conn, SEKARANG, ATURAN, self.kabar_fn)
        self.assertEqual(h['keputusan'], {'besar': 'biasa', 'menengah': 'biasa', 'kecil': 'batasi', 'tak_terbaca': 'biasa'})
        self.assertEqual(len(self.kabar), 1)
        self.assertIn('akun < 1 rb pengikut: biasa -> batasi', self.kabar[0])
        self.assertIn('6 balasan, median 8.5', self.kabar[0])
        self.assertIn('akun >= 10 rb pengikut: 2 balasan, median 350, tertinggi 400 -> biasa (data belum cukup, butuh 6)', self.kabar[0])
        jenjang.perbarui(self.conn, SEKARANG, ATURAN, self.kabar_fn)
        self.assertEqual(len(self.kabar), 1)                                              # keputusan sama: tidak dikabarkan lagi
        for n in range(6):                                                                # ember itu membaik -> batas lepas sendiri
            self.kiriman('R%d' % n, 5, bacaan=[(3.2, 90)], pengikut=200)
        h = jenjang.perbarui(self.conn, SEKARANG, ATURAN, self.kabar_fn)
        self.assertEqual((h['keputusan']['kecil'], h['berubah']), ('biasa', {'kecil': ['batasi', 'biasa']}))

    def test_jatah_hanya_menghitung_balasan_tanpa_link_hari_ini(self):
        jenjang._keadaan(self.conn, {'keputusan': {'kecil': 'batasi'}})
        self.assertEqual(jenjang.gerbang(self.conn, SEKARANG, ATURAN), {'batasi': {'kecil'}, 'sisa': 2})
        self.kiriman('C1', 1, lengan='C', pengikut=50)
        self.kiriman('A1', 1, lengan='A', pengikut=50)                                    # ber-link: tidak memakai jatah
        self.kiriman('C2', 1, lengan='C', pengikut=50000)                                 # ember lain
        self.kiriman('C0', 30, lengan='C', pengikut=50)                                   # kemarin
        self.assertEqual(jenjang.gerbang(self.conn, SEKARANG, ATURAN)['sisa'], 1)


class UjiGerbangNimbrung(Dasar):
    """Ember 'pengikut tak terbaca' dibatasi dan jatah hari ini habis (profil di tes tidak mengembalikan pengikut)."""

    def setUp(self):
        super().setUp()
        jenjang._keadaan(self.conn, {'keputusan': {'tak_terbaca': 'batasi'}})
        for n in range(self.ko['jenjang']['jatah_sepi_per_hari']):
            self.kirim_lab('nimbrung', 'lama %d' % n, SEKARANG - dt.timedelta(hours=2 + n), lengan='C',
                           target_url='https://www.threads.com/@lain%d/post/L' % n,
                           url_hasil='https://www.threads.com/@%s/post/L%d' % (AKUN, n))

    def jalan(self, baca, otak, kirim):
        return o.nimbrung(self.conn, SEKARANG, baca=baca, kirim_node=kirim, otak=otak, kabar_fn=self.kabar_fn, ko=self.ko,
                          batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)

    def pembaca(self, teks):
        utama = item('orang1', 'OK', teks, 90, suka=52, balasan=21)
        return Pembaca(post=lambda *u: {'post': [{'url': u[0], 'views': None, 'utama': utama, 'balasan': []}]})

    def test_tanpa_produk_yang_nyambung_dilewati_sebelum_halaman_dibuka(self):
        teks = 'kesel banget tetangga parkir sembarangan tiap malem, ada yang tau solusinya'
        self.mirror(item('orang1', 'OK', teks, 90, suka=50, balasan=20))
        self.assertEqual(o.kandidat_nimbrung(self.conn, SEKARANG, self.ko, AKUN)[0]['rak'], [])
        baca, kirim = self.pembaca(teks), Pengirim()
        h = self.jalan(baca, OtakTiruan(), kirim)
        self.assertEqual(h['status'], 'kosong')
        self.assertIn('jenjang: pengikut tak terbaca', h['dicoba'][0]['lewat'])
        self.assertEqual([p[0] for p in baca.panggilan if p[0] == 'post'], [])            # halaman utas tidak dibuka
        self.assertEqual(kirim.panggilan, [])

    def test_nyambung_ke_rak_tetap_ditulis_tanpa_link_ditolak_ber_link_terkirim(self):
        pid = self.produk()
        teks = 'rekomendasi flatshoes yg empuk dong buat kerja'
        self.mirror(item('orang1', 'OK', teks, 90, suka=50, balasan=20))
        tanpa_link = {'ikut': True, 'alasan': 'x', 'permintaan': False, 'produk_id': None, 'lengan': 'C',
                      'teks': 'biasanya pegel dari sol yg keras sih, cari yg solnya karet'}
        kirim = Pengirim()
        h = self.jalan(self.pembaca(teks), OtakTiruan(tanpa_link), kirim)
        self.assertEqual((h['status'], kirim.panggilan), ('kosong', []))
        self.assertIn('jenjang: balasan tanpa link', h['dicoba'][0]['lewat'])
        self.conn.execute('DELETE FROM nimbrung_lewat')
        self.conn.commit()
        ber_link = {'ikut': True, 'alasan': 'TS minta rekomendasi', 'permintaan': True,
                    'kutipan_permintaan': 'rekomendasi flatshoes yg empuk', 'produk_id': pid, 'lengan': 'A',
                    'teks': 'pegel biasanya dari sol yg keras, cari yg solnya karet. contoh yg sol karet\n{LINK}'}
        kirim = Pengirim('https://www.threads.com/@%s/post/BAL1' % AKUN)
        h = self.jalan(self.pembaca(teks), OtakTiruan(ber_link), kirim)
        self.assertEqual((h['status'], h['lengan']), ('terkirim', 'A'))
        c = self.conn.execute('SELECT * FROM ciri_lab WHERE kirim_id = ?', (h['id'],)).fetchone()
        self.assertEqual((c['ember'], c['umur']), ('tak_terbaca', 90))


class UjiPantauJenjang(Dasar):
    def test_pantau_membaca_yang_jatuh_tempo_dulu_lalu_memperbarui_keputusan(self):
        url_tua = 'https://www.threads.com/@%s/post/TUA' % AKUN
        self.kirim_lab('nimbrung', 'tua', SEKARANG - dt.timedelta(hours=3.3), url_hasil=url_tua, lengan='C',
                       target_url='https://www.threads.com/@orang/post/T1')
        for n in range(9):                                       # 9 kiriman lebih baru (belum sampai titik +1 jam)
            self.kirim_lab('nimbrung', 'baru %d' % n, SEKARANG - dt.timedelta(minutes=5 + n),
                           url_hasil='https://www.threads.com/@%s/post/N%d' % (AKUN, n), lengan='C',
                           target_url='https://www.threads.com/@orang/post/U%d' % n)
        dibaca = []

        def post(*urls):
            dibaca.extend(urls)
            return {'post': [{'url': u, 'views': 33, 'utama': {'angka': {}}} for u in urls]}
        baca = Pembaca(profil={'profil': [{'post': []}]}, post=post, insight={})
        ko = dict(self.ko, pantau={'jam': 48, 'maks_detail': 3}, klik={'insight_per_pantau': 0})
        h = o.pantau(self.conn, SEKARANG, baca=baca, ko=ko, akun_lab=AKUN, tidur=lambda s: None, kabar_fn=self.kabar_fn)
        self.assertEqual(dibaca[0], url_tua)                     # walau bukan termasuk 3 kiriman terbaru
        self.assertEqual(h['jenjang']['titik_baru'], 2)          # +1 jam (jendela lewat, kosong) dan +3 jam (33 views)
        r = {x['titik']: x['views'] for x in self.conn.execute('SELECT titik, views FROM jenjang_lab')}
        self.assertEqual(r, {1: None, 3: 33})
