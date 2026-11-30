"""Uji kirim lab (alat/lab/kirim.py) & link rakitan (alat/lab/link.py). Tanpa jaringan & tanpa node: pelari tiruan."""
import datetime as dt
import io
import json
import os
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stdout

from alat import waktu
from alat.lab import kirim as k
from alat.lab import link
from alat.penunggu import TUNGGU_PEMILIK, Penunggu

AFF = '11315762041'
PRODUK = 'https://shopee.co.id/Sepatu-Flat-Wanita-i.123456.7890123'
PRODUK2 = 'https://shopee.co.id/Kemeja-Wanita-i.111.222'
SEKARANG = dt.datetime(2026, 11, 8, 12, 0, tzinfo=waktu.WIB)
AKUN = 'sintenasmanee_'
POST_SENDIRI = 'https://www.threads.com/@%s/post/DQabc123' % AKUN
POST_ORANG = 'https://www.threads.com/@orang.rame/post/DQxyz789'
HALAMAN_OK = {'url': 'https://www.threads.com/', 'kode_http': 200, 'teks_halaman': 'For you Following'}


def link_lab(nomor=1, lengan='A', kategori='sepwan', produk=PRODUK, jenis='nim'):
    return link.rakit(produk, link.sub_id_untuk(jenis, kategori, lengan, nomor, SEKARANG), AFF)


class Pelari:
    """Pengganti node: mencatat panggilan, mengembalikan hasil tetap."""

    def __init__(self, **hasil):
        self.hasil = dict({'halaman': [HALAMAN_OK], 'isi_cocok': True, 'terkirim': True,
                           'url_hasil': 'https://www.threads.com/@%s/post/BARU1' % AKUN}, **hasil)
        self.panggilan = []

    def __call__(self, mode, *arg):
        self.panggilan.append((mode,) + arg)
        if mode.startswith('uji-'):
            return {k_: v for k_, v in self.hasil.items() if k_ not in ('terkirim', 'url_hasil')}
        return dict(self.hasil)


class UjiLink(unittest.TestCase):
    def test_rakit_pola_resmi(self):
        u = link.rakit(PRODUK, ['lab', '261108', 'nim1', 'sepwan', 'A'], AFF)
        self.assertEqual(u, 'https://s.shopee.co.id/an_redir?origin_link=%s&affiliate_id=%s&sub_id=lab-261108-nim1-sepwan-A'
                         % (urllib.parse.quote(PRODUK, safe=''), AFF))
        self.assertNotIn('/', u.split('origin_link=')[1].split('&')[0])
        info = link.urai(u, AFF)
        self.assertEqual((info['origin_link'], info['sub_id']), (PRODUK, 'lab-261108-nim1-sepwan-A'))

    def test_affiliate_id_dari_konfig(self):
        self.assertIn('affiliate_id=%s&' % AFF, link.rakit(PRODUK, ['lab']))

    def test_tolak_link_pendek_dan_bukan_shopee(self):
        for u in ('https://s.shopee.co.id/AbC12', 'https://shope.ee/xyz', 'https://id.shp.ee/abc', 'https://shp.ee/a',
                  'http://shopee.co.id/x-i.1.2', 'https://tokopedia.com/x', 'https://notshopee.co.id/x', 'https://shopee.co.id/',
                  'https://shopee.co.id/x-i.1.2?affiliate_id=999', 'https://shopee.co.id/an_redir?origin_link=x', ''):
            with self.assertRaises(link.LinkTidakSah, msg=u):
                link.rakit(u, ['lab'], AFF)
        link.rakit('https://www.shopee.co.id/x-i.1.2', ['lab'], AFF)

    def test_validasi_sub_id(self):
        for s in ([], ['a'] * 6, ['ab-c'], ['a' * 31], [''], ['a b'], ['é']):
            with self.assertRaises(link.LinkTidakSah, msg=s):
                link.rakit(PRODUK, s, AFF)
        link.rakit(PRODUK, ['a' * 30] * 5, AFF)

    def test_sub_id_untuk(self):
        self.assertEqual(link.sub_id_untuk('nim', 'sepwan', 'A', 3, SEKARANG), ['lab', '261108', 'nim3', 'sepwan', 'A'])
        self.assertEqual(link.sub_id_untuk('balas_sendiri', 'rawcan', 'P', 1, dt.date(2026, 1, 2)),
                         ['lab', '260102', 'bal1', 'rawcan', 'P'])
        self.assertEqual(link.sub_id_untuk('post', 'lain', 'C', 2, '261109')[2], 'post2')
        for salah in (('x', 'sepwan', 'A', 1), ('nim', 'tasbaru', 'A', 1), ('nim', 'sepwan', 'A', 0),
                      ('nim', 'sepwan', 'A-B', 1), ('nim', 'sepwan', '', 1)):
            with self.assertRaises(link.LinkTidakSah, msg=salah):
                link.sub_id_untuk(*salah, SEKARANG)
        # waktu UTC dikonversi ke tanggal WIB
        self.assertEqual(link.sub_id_untuk('nim', 'sepwan', 'A', 1, dt.datetime(2026, 11, 8, 18, 0, tzinfo=dt.timezone.utc))[1],
                         '261109')

    def test_kategori_konfig(self):
        kat = link.kategori_lab()
        self.assertEqual(set(kat), {'sepwan', 'pakwan', 'fasmus', 'rawcan', 'rumah', 'ibubayi', 'taswan', 'elek', 'lain'})
        for kode in kat:
            self.assertRegex(kode, r'^[A-Za-z0-9]{1,30}$')

    def test_urai_tolak_link_diubah(self):
        u = link_lab()
        for salah in (u.replace(AFF, '99999999999'), u + '&x=1', u.replace('https://', 'http://'),
                      u.replace('s.shopee.co.id', 'shope.ee'), 'https://s.shopee.co.id/AbC12'):
            with self.assertRaises(link.LinkTidakSah, msg=salah):
                link.urai(salah, AFF)


class DasarKirim(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = k.buka(os.path.join(self.tmp.name, 'lab.db'))
        self.folder = os.path.join(self.tmp.name, 'data_lab')
        self.batas = k.muat_batas()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def kirim(self, jenis, teks, pelari=None, sekarang=SEKARANG, **kw):
        pelari = pelari if pelari is not None else Pelari()
        h = k.kirim(self.conn, jenis, teks, jalankan=pelari, sekarang=sekarang, batas=self.batas, folder=self.folder,
                    akun=AKUN, **kw)
        return h, pelari

    def nimbrung(self, teks, nomor=1, target=POST_ORANG, lengan='A', **kw):
        return self.kirim('nimbrung', '%s %s' % (teks, link_lab(nomor, lengan)) if lengan != 'C' else teks,
                          target_url=target, lengan=lengan, **kw)

    def baris(self):
        return self.conn.execute('SELECT * FROM kirim_lab ORDER BY id').fetchall()


class UjiKonfig(unittest.TestCase):
    def test_batas_konfig_lab(self):
        b = k.muat_batas()
        self.assertEqual(b['jam_aktif'], ['06:00', '23:00'])
        self.assertEqual(b['per_hari'], {'post': 3, 'nimbrung': 12, 'link_balasan': 10, 'balas_komentar': 15})
        self.assertEqual(b['jeda_min_menit'], {'post': 120, 'nimbrung': 20})
        self.assertEqual((b['maks_karakter'], b['mirip_maks'], b['mirip_hari'], b['kata_pembuka']), (500, 0.8, 7, 5))


class UjiPost(DasarKirim):
    def test_post_terkirim_dengan_topik(self):
        h, p = self.kirim('post', 'sepatu flat yang lagi rame dicari, mana yang paling awet?', topik='Shopee Affiliate')
        self.assertEqual(h['status'], 'terkirim')
        self.assertEqual(h['url_hasil'], 'https://www.threads.com/@%s/post/BARU1' % AKUN)
        mode, berkas, *opsi = p.panggilan[0]
        self.assertEqual((mode, opsi), ('post', ['--topik', 'Shopee Affiliate']))
        with open(berkas, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'sepatu flat yang lagi rame dicari, mana yang paling awet?')
        r = self.baris()[0]
        self.assertEqual((r['jenis'], r['uji'], r['status'], r['topik'], r['url_hasil']),
                         ('post', 0, 'terkirim', 'Shopee Affiliate', h['url_hasil']))

    def test_post_tanpa_topik_ditolak(self):
        for topik in (None, '', '   '):
            h, p = self.kirim('post', 'teks biasa', topik=topik)
            self.assertEqual(h['status'], 'ditahan')
            self.assertIn('topik', h['alasan'])
            self.assertEqual(p.panggilan, [])

    def test_post_tanpa_topik_hanya_dengan_flag(self):
        h, p = self.kirim('post', 'teks tanpa topik')
        self.assertEqual((h['status'], p.panggilan), ('ditahan', []))
        h, p = self.kirim('post', 'teks tanpa topik', tanpa_topik=True)
        self.assertEqual(h['status'], 'terkirim')
        mode, _berkas, *opsi = p.panggilan[0]
        self.assertEqual((mode, opsi), ('post', ['--topik-opsional']))
        rows = self.baris()
        self.assertEqual((rows[1]['topik'], rows[1]['lengan']), (None, 'N'))
        h, p = self.kirim('post', 'teks', topik='Shopee', tanpa_topik=True)      # flag + topik = kontradiksi
        self.assertEqual((h['status'], p.panggilan), ('ditahan', []))
        h, p = self.kirim('balas_sendiri', 'x %s' % link_lab(1, 'T', jenis='post'), target_url=POST_SENDIRI,
                          tanpa_topik=True)
        self.assertEqual((h['status'], h['alasan']), ('ditahan', 'tanpa_topik hanya untuk post utama'))

    def test_post_bertopik_lengan_t(self):
        self.kirim('post', 'teks', topik='Shopee')
        self.assertEqual(self.baris()[0]['lengan'], 'T')

    def test_cli_tanpa_topik(self):
        p = Pelari()
        with redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                k.main(['post', 'teks cli'], conn=self.conn, jalankan=p, sekarang=SEKARANG, folder=self.folder)
            k.main(['post', 'teks cli', '--tanpa-topik'], conn=self.conn, jalankan=p, sekarang=SEKARANG, folder=self.folder)
        self.assertEqual(p.panggilan[0][2:], ('--topik-opsional',))
        self.assertEqual(self.baris()[-1]['lengan'], 'N')

    def test_post_dengan_link_ditolak(self):
        for teks in ('cek ini %s' % link_lab(), 'cek shopee.co.id/abc', 'mampir www.contoh.com', 'link shope.ee/xx'):
            h, p = self.kirim('post', teks, topik='Shopee')
            self.assertEqual(h['status'], 'ditahan', teks)
            self.assertIn('link', h['alasan'])
            self.assertEqual(p.panggilan, [])
        h, _ = self.kirim('post', 'di shopee lagi diskon sepatu, kalian biasanya beli ukuran apa?', topik='Shopee')
        self.assertEqual(h['status'], 'terkirim')           # kata "shopee" saja bukan link

    def test_topik_opsional_diteruskan(self):
        p = Pelari(topik_terpasang=False, topik_catatan='topik tidak ada di saran, lanjut tanpa topik (--topik-opsional)')
        h, _ = self.kirim('post', 'teks post', topik='Topik Aneh', topik_opsional=True, pelari=p)
        self.assertIn('--topik-opsional', p.panggilan[0])
        self.assertEqual(h['status'], 'terkirim')
        r = self.baris()[0]
        self.assertIsNone(r['topik'])
        self.assertIn('tanpa topik', r['galat'])

    def test_topik_tidak_ada_di_saran_tidak_dihitung_penunggu(self):
        p = Pelari(terkirim=False, galat='topik tidak ada di saran', url_hasil=None)
        for _ in range(3):
            h, _ = self.kirim('post', 'teks post', topik='Topik Aneh', pelari=p)
            self.assertEqual(h['status'], 'gagal')
        self.assertTrue(Penunggu(self.conn).boleh_aksi()[0])

    def test_batas_dan_jeda_post(self):
        for i in range(3):
            h, _ = self.kirim('post', 'post ke %d' % i, topik='Shopee', sekarang=SEKARANG.replace(hour=7) + dt.timedelta(hours=3 * i))
            self.assertEqual(h['status'], 'terkirim', h)
        h, _ = self.kirim('post', 'post ke 4', topik='Shopee', sekarang=SEKARANG.replace(hour=22))
        self.assertEqual(h['status'], 'ditahan')
        self.assertIn('batas harian post', h['alasan'])
        # hari berikutnya boleh lagi, tapi jeda 120 mnt sejak post terakhir tetap dijaga
        besok = SEKARANG.replace(hour=13) + dt.timedelta(days=1)
        self.assertEqual(self.kirim('post', 'besok', topik='Shopee', sekarang=besok)[0]['status'], 'terkirim')
        h, _ = self.kirim('post', 'besok 2', topik='Shopee', sekarang=besok + dt.timedelta(minutes=119))
        self.assertIn('jeda post', h['alasan'])
        self.assertEqual(self.kirim('post', 'besok 3', topik='Shopee', sekarang=besok + dt.timedelta(minutes=120))[0]['status'],
                         'terkirim')


class UjiBalasSendiri(DasarKirim):
    def test_balas_sendiri_langsung_setelah_post(self):
        self.kirim('post', 'post induk', topik='Shopee')
        teks = 'linknya di sini ya %s' % link_lab(1, 'P', jenis='bal')
        h, p = self.kirim('balas_sendiri', teks, target_url=POST_SENDIRI, sekarang=SEKARANG + dt.timedelta(minutes=1))
        self.assertEqual(h['status'], 'terkirim', h)
        self.assertEqual(p.panggilan[0][:2], ('balas', POST_SENDIRI))
        r = self.baris()[-1]
        self.assertEqual((r['sub_id'], r['kategori']), ('lab-261108-bal1-sepwan-P', 'sepwan'))

    def test_balas_sendiri_wajib_link_dan_post_sendiri(self):
        h, _ = self.kirim('balas_sendiri', 'tanpa link', target_url=POST_SENDIRI)
        self.assertIn('wajib', h['alasan'])
        h, _ = self.kirim('balas_sendiri', 'x %s' % link_lab(jenis='bal'), target_url=POST_ORANG)
        self.assertIn('milik @%s' % AKUN, h['alasan'])
        h, _ = self.kirim('balas_sendiri', 'x %s' % link_lab(jenis='bal'), target_url='https://contoh.com/post/1')
        self.assertIn('target_url', h['alasan'])

    def test_balas_sendiri_tidak_dihitung_nimbrung(self):
        for i in range(12):
            h, _ = self.kirim('balas_sendiri', 'link %d %s' % (i, link_lab(i + 1, 'P', jenis='bal')),
                              target_url=POST_SENDIRI, sekarang=SEKARANG + dt.timedelta(minutes=i))
            self.assertEqual(h['status'], 'terkirim' if i < 10 else 'ditahan', (i, h))
        self.assertIn('ber-link', h['alasan'])
        # batas link habis, tapi nimbrung lengan C (tanpa link) tetap boleh: balas_sendiri tidak dihitung ke nimbrung
        h, _ = self.nimbrung('wah ini relate banget sih', lengan='C', sekarang=SEKARANG + dt.timedelta(minutes=30))
        self.assertEqual(h['status'], 'terkirim', h)


class UjiNimbrung(DasarKirim):
    def test_nimbrung_terkirim_tercatat(self):
        h, p = self.nimbrung('kalau kakinya lebar coba yang ini', umur_target_menit=95, kategori='sepwan')
        self.assertEqual(h['status'], 'terkirim', h)
        self.assertEqual(p.panggilan[0][:2], ('balas', POST_ORANG))
        r = self.baris()[0]
        self.assertEqual((r['jenis'], r['lengan'], r['kategori'], r['sub_id'], r['umur_target_menit'], r['target_url']),
                         ('nimbrung', 'A', 'sepwan', 'lab-261108-nim1-sepwan-A', 95, POST_ORANG))
        with open(os.path.join(self.folder, 'kirim.jsonl'), encoding='utf-8') as f:
            catatan = [json.loads(b) for b in f]
        self.assertEqual(catatan[-1]['status'], 'terkirim')
        self.assertEqual(catatan[-1]['sub_id'], 'lab-261108-nim1-sepwan-A')

    def test_lengan(self):
        h, _ = self.kirim('nimbrung', 'tanpa lengan %s' % link_lab(), target_url=POST_ORANG)
        self.assertIn('lengan', h['alasan'])
        h, _ = self.kirim('nimbrung', 'kontrol %s' % link_lab(1, 'C'), target_url=POST_ORANG, lengan='C')
        self.assertIn('lengan C', h['alasan'])
        h, _ = self.kirim('nimbrung', 'lengan B tanpa link', target_url=POST_ORANG, lengan='B')
        self.assertIn('wajib', h['alasan'])
        h, _ = self.kirim('nimbrung', 'x %s' % link_lab(1, 'A'), target_url=POST_ORANG, lengan='B')
        self.assertIn('tidak sama dengan sub_id', h['alasan'])
        h, _ = self.kirim('nimbrung', 'x %s' % link_lab(1, 'A'), target_url=POST_ORANG, lengan='A', kategori='rumah')
        self.assertIn('kategori', h['alasan'])

    def test_link_asing_ditolak(self):
        asing = ('https://s.shopee.co.id/AbC12', 'https://shope.ee/xyz', 'https://id.shp.ee/abc',
                 link_lab().replace(AFF, '22222222222'), 'https://tokopedia.link/abc', 'https://linktr.ee/orang')
        for u in asing:
            h, p = self.kirim('nimbrung', 'cek ini %s' % u, target_url=POST_ORANG, lengan='A')
            self.assertEqual(h['status'], 'ditahan', u)
            self.assertIn('link asing', h['alasan'])
            self.assertEqual(p.panggilan, [])
        for teks in ('cek shope.ee/xyz ya', 'cek www.toko.com', 'wa.me/62812'):
            h, _ = self.kirim('nimbrung', teks + ' ' + link_lab(), target_url=POST_ORANG, lengan='A')
            self.assertIn('selain link rakitan', h['alasan'], teks)
        h, _ = self.kirim('nimbrung', 'dua link %s %s' % (link_lab(1), link_lab(2)), target_url=POST_ORANG, lengan='A')
        self.assertIn('maks 1 link', h['alasan'])

    def test_teks_terlalu_panjang(self):
        h, p = self.nimbrung('a' * 450)
        self.assertIn('karakter', h['alasan'])
        self.assertEqual(p.panggilan, [])

    def test_ts_sama_tidak_dibalas_dua_kali(self):
        self.assertEqual(self.nimbrung('pertama aku nemu yang murah')[0]['status'], 'terkirim')
        h, p = self.nimbrung('beda total isinya kok ini', nomor=2, target=POST_ORANG + '?xmt=abc',
                             sekarang=SEKARANG + dt.timedelta(hours=2))
        self.assertIn('sudah pernah dinimbrungi', h['alasan'])
        self.assertEqual(p.panggilan, [])

    def test_batas_dan_jeda_nimbrung(self):
        teks = ['wah relate banget', 'aku juga gitu dulu', 'ini sih bener', 'sama kak kemarin juga', 'ukurannya pas ga',
                'bahannya tipis ya', 'warna cream lebih aman', 'kalau buat kondangan cocok', 'sol karet lebih awet',
                'harga segitu wajar sih', 'pengirimannya lama ga', 'ada yang size 41 ga']
        for i in range(12):
            h, _ = self.nimbrung(teks[i], nomor=i + 1, lengan='C',
                                 target='https://www.threads.com/@ts%d/post/K%d' % (i, i),
                                 sekarang=SEKARANG.replace(hour=6) + dt.timedelta(minutes=25 * i))
            self.assertEqual(h['status'], 'terkirim', (i, h))
        h, _ = self.nimbrung('yang ketiga belas', lengan='C', target='https://www.threads.com/@ts99/post/K99',
                             sekarang=SEKARANG.replace(hour=22))
        self.assertIn('batas harian nimbrung', h['alasan'])

    def test_jeda_nimbrung(self):
        self.nimbrung('pertama aku nemu yang murah')
        h, _ = self.nimbrung('kedua isinya beda jauh', nomor=2, target='https://www.threads.com/@lain/post/B2',
                             sekarang=SEKARANG + dt.timedelta(minutes=19))
        self.assertIn('jeda nimbrung', h['alasan'])
        h, _ = self.nimbrung('kedua isinya beda jauh', nomor=2, target='https://www.threads.com/@lain/post/B2',
                             sekarang=SEKARANG + dt.timedelta(minutes=20))
        self.assertEqual(h['status'], 'terkirim')

    def test_batas_link_balasan(self):
        self.batas = dict(self.batas, per_hari=dict(self.batas['per_hari'], link_balasan=2))
        self.nimbrung('satu ini lumayan buat kerja', nomor=1, target='https://www.threads.com/@a/post/A')
        self.kirim('balas_sendiri', 'link %s' % link_lab(1, 'P', jenis='bal'), target_url=POST_SENDIRI)
        h, _ = self.nimbrung('tiga bahannya adem banget', nomor=3, target='https://www.threads.com/@c/post/C',
                             sekarang=SEKARANG + dt.timedelta(minutes=30))
        self.assertIn('ber-link', h['alasan'])
        h, _ = self.nimbrung('tiga bahannya adem banget', lengan='C', target='https://www.threads.com/@c/post/C',
                             sekarang=SEKARANG + dt.timedelta(minutes=30))
        self.assertEqual(h['status'], 'terkirim')

    def test_mirip_ditolak(self):
        self.nimbrung('kalau buat kerja seharian mending yang solnya empuk gini kak', nomor=1,
                      target='https://www.threads.com/@a/post/A')
        h, _ = self.nimbrung('kalau buat kerja seharian mending yang solnya empuk begini kak', nomor=2,
                             target='https://www.threads.com/@b/post/B', sekarang=SEKARANG + dt.timedelta(days=2))
        self.assertIn('mirip', h['alasan'])
        h, _ = self.nimbrung('kalau buat kerja seharian mending yang solnya empuk begini kak', nomor=2,
                             target='https://www.threads.com/@b/post/B', sekarang=SEKARANG + dt.timedelta(days=8))
        self.assertEqual(h['status'], 'terkirim')                   # > 7 hari: tidak dibandingkan

    def test_pembuka_sama_hari_ini_ditolak(self):
        self.nimbrung('jujur aku juga pernah gini, akhirnya beli sepatu karet', nomor=1,
                      target='https://www.threads.com/@a/post/A')
        h, _ = self.nimbrung('Jujur, aku juga pernah gini! tapi ujungnya pilih yang kulit asli dan awet', nomor=2,
                             target='https://www.threads.com/@b/post/B', sekarang=SEKARANG + dt.timedelta(minutes=30))
        self.assertIn('pembuka', h['alasan'])
        h, _ = self.nimbrung('Jujur, aku juga pernah gini! tapi ujungnya pilih yang kulit asli dan awet', nomor=2,
                             target='https://www.threads.com/@b/post/B', sekarang=SEKARANG + dt.timedelta(days=1))
        self.assertEqual(h['status'], 'terkirim')                   # hari lain boleh

    def test_sub_id_tidak_dipakai_ulang(self):
        self.nimbrung('pertama aku nemu yang murah', nomor=1, target='https://www.threads.com/@a/post/A')
        h, _ = self.nimbrung('isi lain sama sekali buat orang lain', nomor=1, target='https://www.threads.com/@b/post/B',
                             sekarang=SEKARANG + dt.timedelta(hours=1))
        self.assertIn('sudah dipakai', h['alasan'])

    def test_nimbrung_ke_post_sendiri_ditolak(self):
        h, _ = self.nimbrung('x', target=POST_SENDIRI)
        self.assertIn('milik sendiri', h['alasan'])


class UjiJamDanPenunggu(DasarKirim):
    def test_jam_aktif(self):
        for jam, menit, boleh in ((5, 59, False), (6, 0, True), (22, 59, True), (23, 0, False)):
            h, p = self.kirim('post', 'post jam %d' % jam, topik='Shopee', uji=True, sekarang=SEKARANG.replace(hour=jam, minute=menit))
            self.assertEqual(h['status'] == 'uji', boleh, (jam, menit, h))
            if not boleh:
                self.assertIn('jam aktif', h['alasan'])
                self.assertEqual(p.panggilan, [])

    def test_penunggu_tidak_normal_berhenti_tanpa_node(self):
        Penunggu(self.conn).lapor('pemilik', 'checkpoint')
        p = Pelari()
        with self.assertRaises(k.Berhenti):
            self.kirim('post', 'teks', topik='Shopee', pelari=p)
        self.assertEqual(p.panggilan, [])
        self.assertEqual(self.baris()[0]['status'], 'ditahan')

    def test_halaman_login_hilang_berhenti_kode_2(self):
        p = Pelari(terkirim=False, url_hasil=None,
                   halaman=[dict(HALAMAN_OK, teks_halaman='Say more with Threads Continue with Instagram')])
        keluaran = io.StringIO()
        with redirect_stdout(keluaran), self.assertRaises(SystemExit) as e:
            k.main(['post', 'teks post', '--topik', 'Shopee'], conn=self.conn, jalankan=p, sekarang=SEKARANG, folder=self.folder)
        self.assertEqual(e.exception.code, 2)
        self.assertIn('BERHENTI', keluaran.getvalue())
        self.assertEqual(Penunggu(self.conn).status, TUNGGU_PEMILIK)

    def test_terkirim_lalu_berhenti_tetap_dihitung(self):
        p = Pelari(halaman=[HALAMAN_OK, dict(HALAMAN_OK, teks_halaman='We limit how often you can post')])
        with self.assertRaises(k.Berhenti):
            self.kirim('post', 'teks post', topik='Shopee', pelari=p)
        r = self.baris()[0]
        self.assertEqual(r['status'], 'terkirim')
        self.assertIn('BERHENTI', r['galat'])
        self.assertEqual(len(k.terkirim(self.conn, 'post')), 1)

    def test_galat_node_dilapor_penunggu(self):
        p = Pelari(terkirim=False, url_hasil=None, galat='tombol Post tidak ditemukan/aktif')
        h, _ = self.kirim('post', 'teks post', topik='Shopee', pelari=p)
        self.assertEqual(h['status'], 'gagal')
        h, _ = self.kirim('post', 'teks post', topik='Shopee', pelari=p)
        self.assertFalse(Penunggu(self.conn).boleh_aksi()[0])        # 2x gagal beruntun -> TAHAN


class UjiUji(DasarKirim):
    def test_uji_tidak_dihitung_batas(self):
        for i in range(5):
            h, p = self.kirim('post', 'uji ke %d' % i, topik='Shopee', uji=True, sekarang=SEKARANG + dt.timedelta(minutes=i))
            self.assertEqual(h['status'], 'uji')
            self.assertEqual(p.panggilan[0][0], 'uji-post')
        self.assertEqual(k.terkirim(self.conn), [])
        h, _ = self.kirim('post', 'post asli', topik='Shopee', sekarang=SEKARANG + dt.timedelta(minutes=6))
        self.assertEqual(h['status'], 'terkirim')
        self.assertEqual([r['uji'] for r in self.baris()], [1] * 5 + [0])

    def test_uji_balas_isi_tidak_cocok(self):
        h, p = self.nimbrung('kalau kakinya lebar coba yang ini', uji=True, pelari=Pelari(isi_cocok=False))
        self.assertEqual(h['status'], 'uji_gagal')
        self.assertEqual(p.panggilan[0][0], 'uji-balas')
        self.assertEqual(k.terkirim(self.conn), [])

    def test_uji_tetap_dicek_aturan_isi(self):
        h, p = self.kirim('post', 'cek %s' % link_lab(), topik='Shopee', uji=True)
        self.assertEqual(h['status'], 'ditahan')
        self.assertEqual(p.panggilan, [])

    def test_ditahan_tercatat_db_dan_jsonl(self):
        self.kirim('post', 'tanpa topik')
        r = self.baris()[0]
        self.assertEqual((r['status'], r['uji']), ('ditahan', 0))
        self.assertIn('topik', r['galat'])
        with open(os.path.join(self.folder, 'kirim.jsonl'), encoding='utf-8') as f:
            self.assertEqual(json.loads(f.readline())['status'], 'ditahan')


class UjiCli(DasarKirim):
    def test_cli_balas_menentukan_jenis_dari_target(self):
        p = Pelari()
        keluaran = io.StringIO()
        with redirect_stdout(keluaran):
            try:
                k.main(['uji-balas', 'link di sini %s' % link_lab(1, 'P', jenis='bal'), '--target', POST_SENDIRI],
                       conn=self.conn, jalankan=p, sekarang=SEKARANG, folder=self.folder)
            except SystemExit as e:
                self.fail('keluar %s: %s' % (e.code, keluaran.getvalue()))
        h = json.loads(keluaran.getvalue().strip().splitlines()[-1])
        self.assertEqual((h['jenis'], h['status']), ('balas_sendiri', 'uji'), h)


if __name__ == '__main__':
    unittest.main()
