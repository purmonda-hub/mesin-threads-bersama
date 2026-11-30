"""Uji rak produk lab (alat/lab/rak.py). Tanpa jaringan."""
import datetime as dt
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from alat import waktu
from alat.lab import rak

SEKARANG = dt.datetime(2026, 11, 8, 12, 0, tzinfo=waktu.WIB)
URL = 'https://shopee.co.id/Flatshoes-Empuk-i.123.456'


def produk(**kw):
    p = {'url_produk': URL, 'nama': 'Flatshoes empuk', 'kategori': 'Sepatu Wanita', 'harga': 'Rp45.000',
         'terjual_teks': '10RB+ terjual', 'rating': 4.9, 'komisi_teks': '8%', 'fakta': {'ulasan': 'sol tipis'}}
    p.update(kw)
    return p


class Dasar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = rak.buka(os.path.join(self.tmp.name, 'lab.db'))

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()


class UjiValidasi(Dasar):
    def test_simpan_dan_kode_kategori(self):
        h = rak.simpan(self.conn, [produk()], SEKARANG)
        self.assertEqual((h['disimpan'], h['ditolak']), (1, []))
        r = rak.ambil(self.conn, h['id'][0])
        self.assertEqual((r['kode_kategori'], r['harga'], r['rating'], r['aktif']), ('sepwan', 45000, 4.9, 1))
        self.assertEqual(json.loads(r['fakta_json']), {'ulasan': 'sol tipis'})

    def test_tolak_short_link_dan_bukan_shopee(self):
        for u in ('https://s.shopee.co.id/AbC12', 'https://shope.ee/x', 'https://id.shp.ee/a', 'http://shopee.co.id/x-i.1.2',
                  'https://tokopedia.com/x', 'https://shopee.co.id/x-i.1.2?affiliate_id=9', 'https://shopee.co.id/'):
            h = rak.simpan(self.conn, [produk(url_produk=u)])
            self.assertEqual(h['disimpan'], 0, u)
            self.assertEqual(len(h['ditolak']), 1, u)
        self.assertEqual(rak.daftar(self.conn), [])

    def test_query_dibuang_dan_upsert(self):
        rak.simpan(self.conn, [produk(url_produk=URL + '?sp_atk=abc&xptdk=1')], SEKARANG)
        rak.simpan(self.conn, [produk(url_produk='https://www.shopee.co.id/Flatshoes-Empuk-i.123.456', rating=4.7)])
        rows = rak.daftar(self.conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['url_produk'], rows[0]['rating']), (URL, 4.7))

    def test_nama_kosong_rating_aneh_ditolak(self):
        self.assertEqual(rak.simpan(self.conn, [produk(nama='')])['disimpan'], 0)
        self.assertEqual(rak.simpan(self.conn, [produk(rating='7')])['disimpan'], 0)

    def test_urai_angka(self):
        self.assertEqual([rak.urai_harga(x) for x in ('Rp45.000', '45000', 45000, '45rb', '1,5jt', 'Rp45.000 - Rp60.000')],
                         [45000, 45000, 45000, 45000, 1500000, 45000])
        self.assertEqual([rak.urai_terjual(x) for x in ('10RB+ terjual', '1,2rb', '856 terjual', '', None)],
                         [10000, 1200, 856, None, None])
        self.assertEqual(rak.urai_fakta('teks bebas'), {'catatan': 'teks bebas'})

    def test_kategori_tidak_dikenal_jadi_lain(self):
        h = rak.simpan(self.conn, [produk(kategori='Otomotif')])
        self.assertEqual(rak.ambil(self.conn, h['id'][0])['kode_kategori'], 'lain')


class UjiGerbangLayak(Dasar):
    G = {'rating_min': 4.8, 'terjual_min': 1000, 'bpom_wajib': ['rawcan']}

    def test_gerbang(self):
        ids = rak.simpan(self.conn, [
            produk(),
            produk(url_produk=URL + '1', rating=4.5),
            produk(url_produk=URL + '2', terjual_teks='120 terjual'),
            produk(url_produk=URL + '3', kategori='Perawatan & Kecantikan'),
            produk(url_produk=URL + '4', kategori='Perawatan & Kecantikan', fakta={'bpom': 'NA18230100001'}),
        ])['id']
        lolos = [rak.lolos_gerbang(rak.ambil(self.conn, i), self.G)[0] for i in ids]
        self.assertEqual(lolos, [True, False, False, False, True])

    def test_layak_urut_lama_tidak_dipakai_dan_bukan_hari_ini(self):
        a, b, c = rak.simpan(self.conn, [produk(), produk(url_produk=URL + '1'), produk(url_produk=URL + '2')])['id']
        rak.tandai_dipakai(self.conn, a, SEKARANG - dt.timedelta(days=2))
        rak.tandai_dipakai(self.conn, b, SEKARANG - dt.timedelta(hours=1))
        self.assertEqual([r['id'] for r in rak.layak(self.conn, SEKARANG, self.G)], [c, a])
        rak.nonaktif(self.conn, c)
        self.assertEqual([r['id'] for r in rak.layak(self.conn, SEKARANG, self.G)], [a])
        self.assertEqual(rak.layak(self.conn, SEKARANG, self.G, kategori=['pakwan']), [])


class UjiGerbangRawcanMall(Dasar):
    G = {'rating_min': 4.8, 'terjual_min': 1000, 'bpom_wajib': ['rawcan']}

    def test_mall_atau_bpom(self):
        ids = rak.simpan(self.conn, [
            produk(url_produk=URL + '1', kategori='Perawatan & Kecantikan', fakta={'mall': True}),
            produk(url_produk=URL + '2', kategori='Perawatan & Kecantikan', fakta={'mall': False}),
            produk(url_produk=URL + '3', kategori='Perawatan & Kecantikan', fakta={'mall': 'true'}),   # bukan bool
            produk(url_produk=URL + '4', kategori='Perawatan & Kecantikan', fakta={'mall': False, 'bpom': 'NA1823'}),
            produk(url_produk=URL + '5', kategori='Sepatu Wanita', fakta={'mall': False}),
        ])['id']
        self.assertEqual([rak.lolos_gerbang(rak.ambil(self.conn, i), self.G)[0] for i in ids],
                         [True, False, False, True, True])

    def test_fakta_internal_tidak_ke_penulis(self):
        i = rak.simpan(self.conn, [produk(fakta={'item_id': '1', 'mall': True, 'komisi_xtra': '1,5%',
                                                 'estimasi_komisi': 'Rp7.033', 'sumber': 'x', 'sampel_gratis': True})])['id'][0]
        self.assertEqual(rak.untuk_ai(rak.ambil(self.conn, i))['fakta'], {'mall': True})


# ---------- isi rak dari Penawaran Produk ----------

KO = {'kategori_uji': ['sepwan', 'pakwan', 'fasmus', 'rawcan', 'rumah', 'ibubayi'],
      'rak_kata': {'_catatan': 'x', 'rawcan': ['lip tint', 'sunscreen'], 'sepwan': ['flatshoes wanita'],
                   'pakwan': ['kemeja wanita'], 'fasmus': ['hijab instan'], 'rumah': ['rak dapur', 'organizer']},
      'rak': {'harga_maks': 150000, 'terjual_min': 1000, 'komisi_min': 5, 'maks_kategori': 2, 'maks_detail': 8,
              'kartu_dibaca': 30, 'per_kategori': 6}}


def kartu(item, nama, harga='Rp61.158', terjual='5RB+ terjual', komisi='Komisi hingga 10%', sampel=False, mall=False):
    baris = [nama] + (['Sampel Gratis'] if sampel else []) + [harga, terjual, komisi, 'Buat Link']
    return {'item_id': item, 'baris': baris, 'mall': mall, 'sampel_gratis': sampel}


def detail(item, shop='900', rating='4.9'):
    return {'item_id': item, 'url_produk': 'https://shopee.co.id/product/%s/%s' % (shop, item),
            'baris': ['Lihat Produk', rating, '5RB+ terjual', 'Rp61.158', 'Tipe\tKomisi Shopee\tKomisi XTRA\tEstimasi',
                      'Media Sosial\t10% (Rp6.116)\t1,5% (Rp917)\tRp7.033']}


class NodeTiruan:
    """Pengganti node lab_rak.js: kartu per kata kunci, detail per item_id; captcha opsional."""

    def __init__(self, kartu_per_kata, captcha_di=None):
        self.kartu, self.captcha_di, self.panggil = kartu_per_kata, captcha_di, []

    def __call__(self, mode, *arg):
        self.panggil.append((mode,) + arg)
        if self.captcha_di == mode:
            return {'mode': mode, 'captcha': True, 'url': 'https://affiliate.shopee.co.id/verify/captcha?x=1',
                    'halaman': []}
        hal = [{'url': 'https://affiliate.shopee.co.id/offer/product_offer', 'kode_http': 200, 'teks_halaman': 'Penawaran'}]
        if mode == 'cari':
            return {'mode': 'cari', 'halaman': hal, 'urut_dipakai': True, 'kartu': self.kartu.get(arg[0], [])}
        return {'mode': 'detail', 'halaman': hal, 'produk': [detail(i) for i in arg]}


class UjiUraiSaring(unittest.TestCase):
    def test_urai_kartu(self):
        k = rak.urai_kartu(kartu('111', 'Flatshoes Mika Empuk', sampel=True, mall=True))
        self.assertEqual((k['item_id'], k['nama'], k['harga'], k['terjual'], k['komisi'], k['mall'], k['sampel_gratis']),
                         ('111', 'Flatshoes Mika Empuk', 61158, 5000, 10.0, True, True))
        # kartu tanpa baris: medan JS dipakai
        k = rak.urai_kartu({'item_id': 5, 'nama': 'Lip tint', 'harga_teks': 'Rp25.000', 'terjual_teks': '10RB+ terjual',
                            'komisi_teks': 'Komisi hingga 7,5%'})
        self.assertEqual((k['item_id'], k['harga'], k['terjual'], k['komisi'], k['mall']), ('5', 25000, 10000, 7.5, False))

    def test_urai_detail(self):
        d = rak.urai_detail(detail('111'))
        self.assertEqual(d, {'item_id': '111', 'url_produk': 'https://shopee.co.id/product/900/111', 'rating': 4.9,
                             'terjual_teks': '5RB+ terjual', 'harga_teks': 'Rp61.158', 'komisi': '10% (Rp6.116)',
                             'xtra': '1,5% (Rp917)', 'estimasi': 'Rp7.033'})
        self.assertEqual(rak.urai_komisi('1,5% (Rp917)'), 1.5)
        self.assertEqual([rak.item_id_url(u) for u in ('https://shopee.co.id/product/9/111', URL, 'https://shopee.co.id/x')],
                         ['111', '456', None])

    def test_saring_dan_peringkat(self):
        a = rak.aturan_rak(KO)
        kk = [rak.urai_kartu(x) for x in (
            kartu('1', 'Mahal', harga='Rp150.001'),
            kartu('2', 'Sepi', terjual='999 terjual'),
            kartu('3', 'Komisi kecil', komisi='Komisi hingga 4%'),
            kartu('4', 'Sudah di rak'),
            kartu('5', 'Pas batas', harga='Rp150.000', terjual='1RB+ terjual', komisi='Komisi hingga 5%'),
            kartu('6', 'Laris', terjual='10RB+ terjual', komisi='Komisi hingga 8%'),
            kartu('7', 'Komisi besar', terjual='2RB+ terjual', komisi='Komisi hingga 12%'),
            kartu('7', 'Dobel'),
        )]
        hasil = rak.saring(kk, {'4'}, a)
        self.assertEqual([k['item_id'] for k in hasil], ['7', '6', '5'])          # 12*ln2000=91 > 8*ln10000=74 > 35


class UjiIsi(Dasar):
    def setUp(self):
        super().setUp()
        self.kabar = []
        self.tidur = []

    def kabar_fn(self, teks, **kw):
        self.kabar.append((teks, kw))

    def isi(self, node, kategori=None, maks=6):
        return rak.isi(self.conn, kategori, maks, ko=KO, jalankan=node, tidur=self.tidur.append, kabar_fn=self.kabar_fn,
                       sekarang=SEKARANG)

    def test_isi_simpan_fakta_dan_batas(self):
        node = NodeTiruan({'flatshoes wanita': [kartu(str(i), 'Flatshoes %d' % i, mall=i == 1, sampel=i == 2)
                                                 for i in range(1, 9)],
                           'kemeja wanita': [kartu(str(i), 'Kemeja %d' % i) for i in range(11, 19)]})
        lap = self.isi(node, ['sepwan', 'pakwan', 'fasmus'])
        self.assertEqual([x['kategori'] for x in lap], ['sepwan', 'pakwan'])          # maks 2 kategori per jalan
        self.assertEqual([x['disimpan'] for x in lap], [4, 4])                        # 8 detail // 2 kategori
        detail_dibuka = [a for m, *a in node.panggil if m == 'detail']
        self.assertEqual(sum(len(a) for a in detail_dibuka), 8)
        self.assertTrue(all(len(a) <= 8 for a in detail_dibuka))
        self.assertEqual(node.panggil[0], ('cari', 'flatshoes wanita', '--urut', 'terlaris', '--maks', '30'))
        self.assertTrue(all(6 <= t <= 11 for t in self.tidur) and len(self.tidur) == 3)
        rows = rak.daftar(self.conn)
        self.assertEqual(len(rows), 8)
        r = rows[0]
        self.assertEqual((r['url_produk'], r['nama'], r['kategori'], r['kode_kategori'], r['harga'], r['rating'],
                          r['sumber'], r['komisi_teks']),
                         ('https://shopee.co.id/product/900/1', 'Flatshoes 1', 'Sepatu Wanita', 'sepwan', 61158, 4.9,
                          'penawaran', '10% (Rp6.116)'))
        f = rak.fakta(r)
        self.assertEqual((f['item_id'], f['mall'], f['sampel_gratis'], f['komisi_xtra'], f['estimasi_komisi']),
                         ('1', True, False, '1,5% (Rp917)', 'Rp7.033'))
        self.assertIn('affiliate.shopee.co.id', f['sumber'])
        # jalan berikutnya: yang sudah di rak tidak diambil lagi
        lap2 = self.isi(node, ['sepwan'])
        self.assertEqual(lap2[0]['disimpan'], 4)
        self.assertEqual(len(rak.daftar(self.conn)), 12)

    def test_kata_bergilir(self):
        node = NodeTiruan({})
        for _ in range(3):
            self.isi(node, ['rawcan'])
        self.assertEqual([a[0] for m, *a in node.panggil if m == 'cari'], ['lip tint', 'sunscreen', 'lip tint'])

    def test_captcha_penunggu_pemilik_dan_kabar(self):
        # 8 Nov 16.2x: CAPTCHA Shopee memasang rem KHUSUS rak; penunggu Threads tetap NORMAL (nimbrung/post jalan terus)
        from alat.baca import Berhenti
        from alat.penunggu import NORMAL, Penunggu
        node = NodeTiruan({'flatshoes wanita': [kartu('1', 'Flatshoes')]}, captcha_di='detail')
        with self.assertRaises(Berhenti):
            self.isi(node, ['sepwan'])
        self.assertEqual(Penunggu(self.conn).status, NORMAL)
        self.assertIn('CAPTCHA', rak.tahan_rak(self.conn)['alasan'])
        self.assertEqual(len(self.kabar), 1)
        teks, kw = self.kabar[0]
        self.assertIn('ssh -L 6096:127.0.0.1:6096 nicho-vps "sudo nicho-chrome-login mulai lab"', teks)
        self.assertIn('lab lanjut', teks)
        self.assertEqual(kw.get('kunci'), 'lab-rak-captcha')
        self.assertEqual(rak.daftar(self.conn), [])
        # penunggu menahan jalan berikutnya: node tidak dipanggil lagi
        n = len(node.panggil)
        with self.assertRaises(Berhenti):
            self.isi(node, ['sepwan'])
        self.assertEqual(len(node.panggil), n)

    def test_detail_url_tidak_cocok_ditolak(self):
        node = NodeTiruan({'flatshoes wanita': [kartu('1', 'Flatshoes')]})
        node_salah = lambda mode, *a: dict(node(mode, *a), produk=[dict(detail('1'), url_produk='https://shopee.co.id/product/9/2')]) \
            if mode == 'detail' else node(mode, *a)
        lap = self.isi(node_salah, ['sepwan'])
        self.assertEqual(lap[0]['disimpan'], 0)
        self.assertEqual(len(lap[0]['ditolak']), 1)

    def test_kategori_tersedikit(self):
        rak.simpan(self.conn, [produk(url_produk=URL + str(i)) for i in range(3)])                     # sepwan 3
        rak.simpan(self.conn, [produk(url_produk=URL + '9', kategori='Pakaian Wanita')])               # pakwan 1
        # ibubayi tanpa rak_kata dilewati; seri 0: urutan kategori_uji (fasmus, rawcan, rumah)
        self.assertEqual(rak.kategori_tersedikit(self.conn, KO), ['fasmus', 'rawcan'])
        rak.simpan(self.conn, [produk(url_produk=URL + '8', kategori='Fashion Muslim'),
                               produk(url_produk=URL + '7', kategori='Fashion Muslim')])
        self.assertEqual(rak.kategori_tersedikit(self.conn, KO), ['rawcan', 'rumah'])


class UjiOtomatRak(Dasar):
    def test_otomat_rak_rotasi_dan_jeda(self):
        import contextlib
        from alat.lab import otomat
        otomat.siapkan(self.conn)
        kabar = []
        node = NodeTiruan({'lip tint': [kartu('1', 'Lip tint A', mall=True)], 'hijab instan': [kartu('2', 'Hijab A')]})
        ko = dict(otomat.konfig_otomat({'otomat': KO}), pelajari_rak=False)
        rak.simpan(self.conn, [produk(), produk(url_produk=URL + '9', kategori='Pakaian Wanita')])  # sepwan 1, pakwan 1
        hasil, kode = otomat.jalankan('rak', self.conn, SEKARANG, kabar_fn=lambda t, **k: kabar.append(t),
                                      kunci=contextlib.nullcontext, rak_node=node, tidur=lambda s: None, ko=ko)
        self.assertEqual(kode, 0)
        self.assertEqual((hasil['kategori'], hasil['disimpan']), (['fasmus', 'rawcan'], 2))
        self.assertIn('rak lab +2', kabar[-1])
        r = [x for x in rak.daftar(self.conn) if x['kode_kategori'] == 'rawcan'][0]
        self.assertTrue(rak.lolos_gerbang(r, ko['gerbang_produk'])[0])                 # rawcan Mall lolos gerbang
        # stok berubah -> kategori lain didahulukan
        self.assertEqual(rak.kategori_tersedikit(self.conn, ko), ['rumah', 'sepwan'])
        # captcha lewat otomat -> kode 2
        node2 = NodeTiruan({}, captcha_di='cari')
        hasil, kode = otomat.jalankan('rak', self.conn, SEKARANG, kabar_fn=lambda t, **k: kabar.append(t),
                                      kunci=contextlib.nullcontext, rak_node=node2, tidur=lambda s: None, ko=ko)
        self.assertEqual((hasil['status'], kode), ('BERHENTI', 2))
        self.assertTrue(any('nicho-chrome-login mulai lab' in t for t in kabar))
        # dijeda pemilik -> tidak jalan
        otomat._keadaan(self.conn, otomat.KUNCI_JEDA, {'sejak': 'x'})
        self.assertEqual(otomat.jalankan('rak', self.conn, SEKARANG, kabar_fn=lambda t, **k: None,
                                         kunci=contextlib.nullcontext, rak_node=node, ko=ko)[0]['status'], 'dijeda')


class UjiCLI(Dasar):
    def test_tambah_daftar_nonaktif(self):
        f = io.StringIO()
        with redirect_stdout(f):
            rak.main(['tambah', URL, '--nama', 'Flatshoes', '--kategori', 'Sepatu Wanita', '--harga', 'Rp45.000',
                      '--terjual', '10RB+', '--rating', '4.9', '--fakta', '{"ulasan": "empuk"}'], conn=self.conn)
            rak.main(['daftar'], conn=self.conn)
            rak.main(['nonaktif', '1'], conn=self.conn)
        self.assertIn('disimpan #1', f.getvalue())
        self.assertIn('[sepwan] Flatshoes', f.getvalue())
        self.assertEqual(rak.daftar(self.conn), [])

    def test_tambah_short_link_keluar_1(self):
        with redirect_stdout(io.StringIO()) as f, self.assertRaises(SystemExit) as e:
            rak.main(['tambah', 'https://s.shopee.co.id/AbC', '--nama', 'x', '--kategori', 'Sepatu Wanita'], conn=self.conn)
        self.assertEqual(e.exception.code, 1)
        self.assertIn('DITOLAK', f.getvalue())


def tearDownModule():
    """Sama dengan tests/test_lab_otomat.py: lepas alat.lab.otomat (diimpor UjiOtomatRak) dari paket supaya test_lab_wa
    yang mensimulasikan "modul otomat belum ada" tidak tertipu atribut paket yang tertinggal."""
    import sys
    import alat.lab
    sys.modules.pop('alat.lab.otomat', None)
    if hasattr(alat.lab, 'otomat'):
        delattr(alat.lab, 'otomat')


class UjiIsiDariTab(Dasar):
    """10 Nov: Shopee menahan halaman yang dibuka mesin; pemilik membuka tab sendiri, mesin hanya membacanya."""

    def test_simpan_dari_tab_detail_dan_saran(self):
        def node(mode, *arg):
            self.assertEqual((mode, arg), ('tab', ()))
            return {'mode': 'tab', 'tab': ['x'], 'kata_tab': 'piyama wanita katun',
                    'kartu': [kartu('1', 'Piyama Wanita Katun Jepang Lengan Pendek', harga='Rp59.000', terjual='10RB+ terjual'),
                              kartu('2', 'Piyama Wanita Katun Rayon Motif Bunga', harga='Rp45.000', terjual='7RB+ terjual'),
                              kartu('3', 'Piyama mahal', harga='Rp450.000')],
                    'produk': [detail('1', rating='4.9'),                                     # ada kartunya
                               dict(detail('77', rating='4.8'), teks_tautan='Sprei Adem Anti Geser 180x200'),   # tanpa kartu
                               dict(detail('88'), url_produk=None)]}                         # belum selesai dimuat
        lap = rak.isi_dari_tab(self.conn, jalankan=node, sekarang=SEKARANG)
        self.assertEqual((lap['detail'], lap['disimpan']), (3, 2))
        rows = {r['nama']: r for r in rak.daftar(self.conn)}
        self.assertEqual(rows['Piyama Wanita Katun Jepang Lengan Pendek']['kode_kategori'], 'pakwan')
        self.assertEqual(rows['Sprei Adem Anti Geser 180x200']['kode_kategori'], 'rumah')
        self.assertEqual(rows['Sprei Adem Anti Geser 180x200']['url_produk'], 'https://shopee.co.id/product/900/77')
        self.assertIn('88', [d[0] for d in lap['ditolak']])
        self.assertEqual([s['nama'] for s in lap['saran']], ['Piyama Wanita Katun Rayon Motif Bunga'])   # belum dibuka, lolos saring

    def test_kategori_tak_dikenal_ditolak_kecuali_ditentukan(self):
        def node(mode, *arg):
            return {'mode': 'tab', 'kartu': [], 'produk': [dict(detail('5'), teks_tautan='Barang Serbaguna Model Baru')]}
        # 13 Nov: jenis yang tidak dikenali masuk kategori 'lain' (dulu ditolak, mug & barang serbaguna terbuang)
        self.assertEqual(rak.isi_dari_tab(self.conn, jalankan=node, sekarang=SEKARANG)['disimpan'], 1)
        self.assertEqual([r['kode_kategori'] for r in rak.daftar(self.conn)], ['lain'])
        self.assertEqual(rak.isi_dari_tab(self.conn, 'rumah', jalankan=node, sekarang=SEKARANG)['disimpan'], 1)
        self.assertEqual([r['kode_kategori'] for r in rak.daftar(self.conn)], ['rumah'])


class UjiFotoProduk(Dasar):
    """10 Nov: gambar post produk = foto ASLI dari penjual (alamat CDN dibaca dari tab detail yang dibuka pemilik)."""

    def test_unduh_hanya_cdn_shopee_dan_jpeg(self):
        class Jawab:
            def __init__(self, b):
                self.b = b

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n):
                return self.b[:n]
        diminta = []

        def buka(req, timeout=0):
            diminta.append(req.full_url)
            return Jawab(b'\xff\xd8\xff' + b'x' * 9000)
        j = rak.unduh_foto('https://down-bs-id.img.susercontent.com/id-111-abc.webp', '123', self.tmp.name, buka)
        self.assertTrue(j.endswith('123.jpg') and os.path.getsize(j) == 9003)
        self.assertEqual(diminta, ['https://down-bs-id.img.susercontent.com/id-111-abc'])      # .webp dibuang -> JPEG utuh
        self.assertIsNone(rak.unduh_foto('https://jahat.example.com/x.jpg', '123', self.tmp.name, buka))
        self.assertIsNone(rak.unduh_foto('https://a.susercontent.com/x', '../etc', self.tmp.name, buka))
        self.assertIsNone(rak.unduh_foto('https://a.susercontent.com/x', '5', self.tmp.name,
                                         lambda req, timeout=0: Jawab(b'<html>bukan gambar</html>' * 400)))

    def test_foto_tersimpan_di_fakta_tapi_tidak_ke_ai(self):
        def node(mode, *arg):
            return {'mode': 'tab', 'kartu': [], 'produk': [dict(
                detail('9'), teks_tautan='Piyama Wanita Katun Adem Lengan Panjang',
                gambar=[{'src': 'https://down-bs-id.img.susercontent.com/id-9.webp', 'w': 1024}], video=[])]}
        lap = rak.isi_dari_tab(self.conn, jalankan=node, sekarang=SEKARANG, unduh=lambda src, item: '/data/lab_media/%s.jpg' % item)
        self.assertEqual((lap['disimpan'], lap['foto']), (1, 1))
        r = rak.daftar(self.conn)[0]
        self.assertEqual(json.loads(r['fakta_json'])['foto'], '/data/lab_media/9.jpg')
        self.assertNotIn('lab_media', json.dumps(rak.untuk_ai(r), ensure_ascii=False))          # jalur berkas bukan bahan tulisan



class UjiIsiLewatTab(Dasar):
    """10 Nov: mesin mencari di tab milik pemilik dan membuka kartunya dari sana (tanpa halaman yang dibuka mesin)."""

    def node(self, captcha_di=None):
        panggil = []

        def f(mode, *arg):
            panggil.append((mode,) + arg)
            if mode == captcha_di:
                return {'mode': mode, 'captcha': True, 'url': 'https://shopee.co.id/verify/captcha?x=1', 'dibuka': []}
            if mode == 'cari-tab':
                return {'mode': mode, 'kartu': [kartu('1', 'Sprei Adem Anti Geser 180x200', harga='Rp89.000'),
                                                kartu('2', 'Sprei mahal sekali', harga='Rp900.000'),
                                                kartu('3', 'Sprei Adem Motif Polos 160x200', harga='Rp75.000')]}
            if mode == 'buka-tab':
                return {'mode': mode, 'dibuka': [{'item_id': i, 'status': 'terbuka'} for i in arg]}
            return {'mode': 'tab', 'kartu': [], 'produk': [dict(detail(i), teks_tautan='Sprei Adem %s' % i) for i in ('1', '3')]}
        return f, panggil

    def test_cari_buka_simpan(self):
        f, panggil = self.node()
        lap = rak.isi_lewat_tab(self.conn, 'sprei adem', jalankan=f, sekarang=SEKARANG, unduh=None)
        self.assertEqual([p[0] for p in panggil], ['cari-tab', 'buka-tab', 'tab'])
        self.assertEqual(panggil[1][1:], ('1', '3'))                       # yang mahal tidak dibuka
        self.assertEqual((lap['disimpan'], lap['kartu_cari'], lap['lolos_saring']), (2, 3, 2))
        self.assertEqual({r['kode_kategori'] for r in rak.daftar(self.conn)}, {'rumah'})

    def test_captcha_menghentikan(self):
        from alat.baca import Berhenti
        for di in ('cari-tab', 'buka-tab'):
            f, panggil = self.node(captcha_di=di)
            with self.assertRaises(Berhenti):
                rak.isi_lewat_tab(self.conn, 'sprei adem', jalankan=f, sekarang=SEKARANG, unduh=None)
            self.assertNotIn('tab', [p[0] for p in panggil])


if __name__ == '__main__':
    unittest.main()


class MataTiruan:
    def __init__(self, *jawaban):
        self.jawaban, self.dipanggil = list(jawaban), []

    def tanya(self, sistem, pesan, gambar=()):
        self.dipanggil.append((pesan, [m for m, _ in gambar]))
        j = self.jawaban.pop(0)
        if isinstance(j, Exception):
            raise j
        return {'teks': json.dumps(j) if not isinstance(j, str) else j}


class UjiPelajari(Dasar):
    """Pemilik 16 Nov: "kau lah pelajari produknya" -> kartu kenal dari nama + foto asli penjual, tanpa menebak."""

    def test_kartu_kenal_disimpan_dipakai_dan_tidak_hilang_saat_disimpan_ulang(self):
        foto = os.path.join(self.tmp.name, 'f.jpg')
        with open(foto, 'wb') as f:
            f.write(b'jpg')
        i = rak.simpan(self.conn, [produk(nama='Sprei Polos 90x200 120x200 full karet keliling', kategori='Perlengkapan Rumah',
                                          fakta={'foto': foto})])['id'][0]
        j = rak.simpan(self.conn, [produk(url_produk=URL + '7', nama='Flatshoes sol karet')])['id'][0]
        mata = MataTiruan({'jenis': 'sprei', 'bahan': 'null', 'ukuran': ['90x200', '120x200', ''],
                           'ciri': ['karet keliling'], 'masalah': ['sprei lepas tiap pagi'], 'cocok_untuk': []},
                          ValueError('rusak'))
        lap = rak.pelajari(self.conn, mata, tidur=lambda s: None)
        self.assertEqual((lap['dipelajari'], [g[0] for g in lap['gagal']]), (1, [j]))
        self.assertEqual(mata.dipanggil[0][1], ['image/jpeg'])                     # foto ikut dilihat
        self.assertIn('(tanpa foto)', mata.dipanggil[1][0])
        k = rak.fakta(rak.ambil(self.conn, i))['kenal']
        self.assertEqual((k['jenis'], k['bahan'], k['ukuran'], k['dari']), ('sprei', None, ['90x200', '120x200'], 'nama+foto'))
        self.assertIn('lepas', rak.teks_kenal(rak.ambil(self.conn, i)))
        self.assertIn('kenal', rak.untuk_ai(rak.ambil(self.conn, i))['fakta'])        # sampai ke penulis
        rak.simpan(self.conn, [produk(nama='Sprei Polos 90x200 120x200 full karet keliling', kategori='Perlengkapan Rumah',
                                      fakta={'foto': foto})])
        self.assertEqual(rak.fakta(rak.ambil(self.conn, i))['kenal']['jenis'], 'sprei')
        self.assertEqual(rak.pelajari(self.conn, MataTiruan(), ids={i}, tidur=lambda s: None)['dipelajari'], 0)   # sudah dikenal

