"""Uji otomasi lab (alat/lab/otomat.py). Tanpa jaringan, node, atau AI: pembaca/pengirim/otak/kabar tiruan."""
import contextlib
import datetime as dt
import json
import os
import tempfile
import unittest
from unittest import mock

from alat import waktu
from alat.baca import Berhenti
from alat.lab import kirim as labkirim
from alat.lab import otomat as o
from alat.lab import panen, rak
from alat.otak import OtakGagal
from alat.penunggu import TUNGGU_PEMILIK, Penunggu

AKUN = 'sintenasmanee_'
SEKARANG = dt.datetime(2026, 11, 8, 12, 0, tzinfo=waktu.WIB)
HALAMAN_OK = {'url': 'https://www.threads.com/', 'kode_http': 200, 'teks_halaman': 'For you Following'}
PRODUK = 'https://shopee.co.id/Flatshoes-Empuk-i.123.456'
POST_LAB = 'https://www.threads.com/@%s/post/LAB1' % AKUN


def utc(menit_lalu):
    return (SEKARANG - dt.timedelta(minutes=menit_lalu)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def item(akun, kode, teks, menit_lalu, suka=0, balasan=0):
    return {'url': '/@%s/post/%s' % (akun, kode), 'akun': akun, 'terbit': utc(menit_lalu), 'tag': None, 'teks': teks,
            'angka': {'Like': str(suka), 'Reply': str(balasan), 'Repost': '', 'Share': ''}, 'tautan': []}


class OtakTiruan:
    def __init__(self, *jawaban):
        self.jawaban, self.pesan = list(jawaban), []

    def tanya(self, sistem, pesan, keperluan=''):
        self.pesan.append((keperluan, pesan))
        j = self.jawaban.pop(0)
        if isinstance(j, Exception):
            raise j
        return {'teks': json.dumps(j), 'jalur': 'tiruan'}


class Pengirim:
    """Pengganti node lab_kirim.js."""

    def __init__(self, url_hasil=POST_LAB + 'X'):
        self.panggilan, self.url_hasil = [], url_hasil

    def __call__(self, mode, *arg):
        self.panggilan.append((mode,) + arg)
        h = {'halaman': [HALAMAN_OK], 'isi_cocok': True}
        if not mode.startswith('uji-'):
            h.update(terkirim=True, url_hasil=self.url_hasil)
        return h


class Pembaca:
    """Pengganti node lab_panen.js: mode -> hasil (fungsi atau dict)."""

    def __init__(self, **per_mode):
        self.per_mode, self.panggilan = per_mode, []

    def __call__(self, mode, *arg):
        self.panggilan.append((mode,) + arg)
        h = self.per_mode.get(mode, {})
        h = h(*arg) if callable(h) else h
        return dict({'halaman': [HALAMAN_OK]}, **h)


class Dasar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = o.buka(os.path.join(self.tmp.name, 'lab.db'))
        self.kabar = []
        # tes mekanisme memakai produk sepwan; `kategori_post` (10 Nov: post tanpa flatshoes) diuji terpisah
        self.ko = dict(o.konfig_otomat(), kategori_post=None, rubrik_post=None,   # rubrik diuji tersendiri (UjiRubrik)
                       pelajari_rak=False)                                      # pelajari diuji tersendiri (UjiPelajari)
        # tes di bawah menguji MEKANISME; angka waktu dikunci di sini supaya tidak ikut berubah saat konfig disetel ulang
        self.ko['nimbrung'] = dict(self.ko['nimbrung'], jendela_mirror_jam=6, umur_min_menit=60, umur_maks_menit=360,
                                   laju_min=0.05, balasan_maks=10 ** 9, segarkan=False, link_susulan=False,
                                   label_affiliate=True)
        self.batas = labkirim.muat_batas()
        p = mock.patch.object(labkirim, 'FOLDER', os.path.join(self.tmp.name, 'jejak'))
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def kabar_fn(self, teks, kunci=None, jeda_ulang_jam=None):
        self.kabar.append(teks)

    def produk(self, **kw):
        p = {'url_produk': PRODUK, 'nama': 'Flatshoes empuk', 'kategori': 'Sepatu Wanita', 'harga': 45000,
             'harga_teks': 'Rp45.000', 'terjual_teks': '10RB+ terjual', 'rating': 4.9, 'fakta': {'ulasan': 'sol tipis'}}
        p.update(kw)
        return rak.simpan(self.conn, [p], SEKARANG)['id'][0]

    def mirror(self, *daftar, diambil_lalu=5):
        for x in daftar:
            panen.simpan_post(self.conn, x, 'cari', panen.iso_utc(SEKARANG - dt.timedelta(minutes=diambil_lalu)),
                              kata='rekomendasi flatshoes')
        self.conn.commit()

    def kirim_lab(self, jenis, teks, waktu_=SEKARANG, **kw):
        isi = dict({'waktu': waktu.iso(waktu_), 'jenis': jenis, 'uji': 0, 'teks': teks, 'status': 'terkirim'}, **kw)
        self.conn.execute('INSERT INTO kirim_lab (%s) VALUES (%s)' % (', '.join(isi), ', '.join('?' * len(isi))),
                          tuple(isi.values()))
        self.conn.commit()


# ---------- kandidat & lengan ----------

class UjiKandidat(Dasar):
    def test_saring_umur_rame_hindari_milik_sudah(self):
        self.mirror(
            item('orang1', 'OK', 'rekomendasi flatshoes yg empuk dong buat kerja', 90, suka=50, balasan=20),
            item('orang2', 'MUDA', 'rekomendasi sepatu yg murah dong', 30, suka=80, balasan=10),
            item('orang3', 'TUA', 'ada yg tau sepatu kerja yg enak', 400, suka=500, balasan=90),
            item('orang4', 'SEPI', 'rekomendasi sandal dong yg awet', 120, suka=1),
            item('orang5', 'POLITIK', 'presiden baru pake sepatu apa ya', 90, suka=300, balasan=50),
            item(AKUN, 'MILIK', 'nemu flatshoes murah yg empuk', 90, suka=50, balasan=20),
            item('orang6', 'SUDAH', 'rekomendasi tas kerja yg muat laptop dong', 100, suka=60, balasan=30),
            item('orang7', 'LEWAT', 'rekomendasi jemuran yg kuat dong', 100, suka=60, balasan=30),
            item('orang8', 'EN', 'what are your favorite shoes for work', 100, suka=60, balasan=30),
            item('orang9', 'LEBIH', 'butuh rekomendasi hijab yg adem dong', 150, suka=200, balasan=100),
        )
        self.kirim_lab('nimbrung', 'tas', target_url='https://www.threads.com/@orang6/post/SUDAH', lengan='C')
        o.tandai_lewat(self.conn, 'https://www.threads.com/@orang7/post/LEWAT', 'penulis menolak', SEKARANG)
        calon = o.kandidat_nimbrung(self.conn, SEKARANG, self.ko, AKUN)
        self.assertEqual([c['url'].split('/')[-1] for c in calon], ['LEBIH', 'OK'])
        self.assertTrue(calon[0]['laju'] > calon[1]['laju'])
        self.assertEqual(calon[1]['umur_menit'], 90)

    def test_masuk_awal_utas_muda_kencang_belum_penuh(self):
        # 12 Nov (koreksi pemilik + catatan Sekar): telat nimbrung = tenggelam -> umur 8-75 mnt, laju >= 0,3, balasan < 100
        ko = dict(self.ko, nimbrung=dict(self.ko['nimbrung'], umur_min_menit=8, umur_maks_menit=75, laju_min=0.3, balasan_maks=100))
        self.mirror(
            item('orang1', 'MUDA', 'rekomendasi flatshoes yg empuk dong buat kerja', 30, suka=4, balasan=15),     # 0,63/mnt
            item('orang2', 'TELAT', 'rekomendasi sepatu kerja yg enak dong', 120, suka=50, balasan=40),
            item('orang3', 'LAMBAT', 'rekomendasi sandal dong yg awet', 40, suka=1, balasan=2),                  # 0,08/mnt
            item('orang4', 'PENUH', 'rekomendasi sepatu lari dong', 50, suka=200, balasan=140),
        )
        self.assertEqual([c['url'].split('/')[-1] for c in o.kandidat_nimbrung(self.conn, SEKARANG, ko, AKUN)], ['MUDA'])

    def test_nimbrung_membaca_data_segar_dulu(self):
        dipanggil = []

        def baca(mode, *arg):
            dipanggil.append(mode)
            return {'halaman': [{'url': 'https://www.threads.com/', 'kode_http': 200, 'teks_halaman': 'ok'}], 'post': []}
        ko = dict(self.ko, nimbrung=dict(self.ko['nimbrung'], segarkan=True))
        h = o.nimbrung(self.conn, SEKARANG, baca=baca, kirim_node=None, otak=None, kabar_fn=self.kabar_fn, ko=ko,
                       batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual(h['status'], 'kosong')
        self.assertEqual(dipanggil, ['beranda'])        # rak tes kosong: tidak ada kata keluhan untuk dicari

    def test_akun_sama_24_jam_dan_relevan_didahulukan(self):
        # 8 Nov 15.41: dua nimbrung beruntun ke akun kuliner yang sama & tidak nyambung ke produk
        self.mirror(
            item('kuliner', 'K2', 'pallubasa serigala enak bgt sumpah', 90, suka=400, balasan=200),
            item('lain', 'MAKAN', 'coto makassar paling enak di mana ya', 100, suka=300, balasan=150),
            item('orang1', 'SEPATU', 'rekomendasi flatshoes yg empuk buat kerja dong', 120, suka=60, balasan=30),
        )
        self.kirim_lab('nimbrung', 'pisjo', SEKARANG - dt.timedelta(hours=2),
                       target_url='https://www.threads.com/@kuliner/post/K1', lengan='C')
        calon = o.kandidat_nimbrung(self.conn, SEKARANG, self.ko, AKUN)
        self.assertNotIn('K2', [c['url'].split('/')[-1] for c in calon])        # akun sama < 24 jam
        self.assertEqual(calon[0]['url'].split('/')[-1], 'SEPATU')              # relevan x3 menang dari laju kuliner
        self.assertIn('flatshoes', calon[0]['relevan'])
        self.assertEqual(calon[1]['relevan'], [])
        ok, alasan = labkirim.boleh_kirim(self.conn, 'nimbrung', 'teks baru sama sekali', SEKARANG, self.batas,
                                          target_url='https://www.threads.com/@kuliner/post/K3')
        self.assertFalse(ok)
        self.assertIn('24 jam', alasan)

    def test_snapshot_lama_tidak_dipakai(self):
        self.mirror(item('orang1', 'OK', 'rekomendasi flatshoes dong', 90, suka=50, balasan=20), diambil_lalu=7 * 60)
        self.assertEqual(o.kandidat_nimbrung(self.conn, SEKARANG, self.ko, AKUN), [])

    def test_penyeimbang_lengan(self):
        nol = {'A': 0, 'B': 0, 'C': 0}
        self.assertEqual(o.pilih_lengan(nol, True, True), 'A')
        self.assertEqual(o.pilih_lengan(nol, False, True), 'B')
        self.assertEqual(o.pilih_lengan(nol, True, False), 'C')
        # 12 Nov (pemilik: "kasih link produk yang sesuai problem dia"): tidak lagi diseimbangkan; link selalu bila cocok
        self.assertEqual(o.pilih_lengan({'A': 1, 'B': 0, 'C': 0}, True, True), 'A')
        self.assertEqual(o.pilih_lengan({'A': 1, 'B': 1, 'C': 0}, True, True), 'A')
        self.assertEqual(o.pilih_lengan({'A': 0, 'B': 2, 'C': 1}, False, True), 'B')
        self.assertEqual(o.pilih_lengan({'A': 2, 'B': 2, 'C': 0}, True, True, link_boleh=False), 'C')
        self.assertEqual(o.urutan_lengan({'A': 2, 'B': 0, 'C': 1}), ['A', 'B', 'C'])

    def test_utas_penjual_dibuang_keluhan_didahulukan(self):
        self.assertTrue(o.penjual({'shopee': 1, 'letak_link': 'post', 'teks': 'piyama 60 ribuan'}))
        self.assertTrue(o.penjual({'shopee': 0, 'letak_link': 'tidak_ada', 'teks': 'yang mau cek keranjang kuning ya'}))
        self.assertFalse(o.penjual({'shopee': 0, 'letak_link': 'tidak_ada', 'teks': 'sprei di kos gerah banget, ada yg tau solusinya?'}))
        self.assertTrue(o.butuh('sepatu kerja bikin lecet terus, capek'))
        self.assertTrue(o.butuh('rekomendasi tumbler yg ga bau besi dong'))
        self.assertFalse(o.butuh('hari ini masak sop buntut'))
        kelas = [o.kelas_kandidat(c) for c in ({'butuh': True, 'relevan': ['sprei'], 'rak': ['sprei']},
                                               {'butuh': True, 'relevan': ['spill'], 'rak': []},      # minta, tapi bukan barang rak
                                               {'butuh': False, 'relevan': ['shopee'], 'rak': []}, {'butuh': False, 'relevan': [], 'rak': []})]
        self.assertEqual(kelas, [0, 1, 1, 2])
        self.assertTrue(o.penjual({'shopee': 0, 'letak_link': 'tidak_ada', 'teks': 'GUE BARU NEMU TOKO SHOPEE YANG ISINYA BAHAYA BUAT SALDO'}))

    def test_hitung_lengan_hanya_hari_ini_terkirim(self):
        self.kirim_lab('nimbrung', 'a', lengan='A')
        self.kirim_lab('nimbrung', 'b', lengan='B', status='ditahan')
        self.kirim_lab('nimbrung', 'c', lengan='C', waktu_=SEKARANG - dt.timedelta(days=1))
        self.assertEqual(o.hitung_lengan(self.conn, SEKARANG), {'A': 1, 'B': 0, 'C': 0})


# ---------- nimbrung ----------

class UjiNimbrung(Dasar):
    TS = 'https://www.threads.com/@orang1/post/OK'

    def siapkan_ts(self, balasan_ts=()):
        self.mirror(item('orang1', 'OK', 'rekomendasi flatshoes yg empuk dong buat kerja', 90, suka=50, balasan=20))
        utama = item('orang1', 'OK', 'rekomendasi flatshoes yg empuk dong buat kerja', 90, suka=52, balasan=21)
        return Pembaca(post=lambda *u: {'post': [{'url': u[0], 'views': None, 'utama': utama,
                                                  'balasan': list(balasan_ts)}]})

    def test_alur_lengan_a_dengan_link(self):
        pid = self.produk()
        baca = self.siapkan_ts([item('orang2', 'R1', 'aku juga nyari yg empuk', 60, suka=9)])
        otak = OtakTiruan({'ikut': True, 'alasan': 'TS minta rekomendasi', 'permintaan': True,
                           'kutipan_permintaan': 'rekomendasi flatshoes yg empuk', 'produk_id': pid, 'lengan': 'A',
                           'teks': 'pegel biasanya dari sol yg keras, cari yg solnya karet. contoh yg sol karet\n{LINK}'})
        kirim = Pengirim('https://www.threads.com/@%s/post/BAL1' % AKUN)
        h = o.nimbrung(self.conn, SEKARANG, baca=baca, kirim_node=kirim, otak=otak, kabar_fn=self.kabar_fn, ko=self.ko,
                       batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual((h['status'], h['lengan'], h['umur_target_menit']), ('terkirim', 'A', 90))
        r = self.conn.execute("SELECT * FROM kirim_lab WHERE jenis = 'nimbrung'").fetchone()
        self.assertEqual((r['lengan'], r['kategori'], r['sub_id'], r['target_url']),
                         ('A', 'sepwan', 'lab-261108-nim1-sepwan-A', self.TS))
        self.assertIn('https://s.shopee.co.id/an_redir?origin_link=', r['teks'])
        self.assertEqual(kirim.panggilan[0][:2], ('balas', self.TS))
        self.assertIsNotNone(rak.ambil(self.conn, pid)['terakhir_dipakai'])
        self.assertTrue(self.kabar and 'nimbrung terkirim' in self.kabar[0])
        brief = json.loads(otak.pesan[0][1].split('\n', 1)[1])
        self.assertEqual(brief['urutan_lengan'], ['A', 'B', 'C'])
        self.assertEqual(brief['balasan_teratas'][0]['teks'], 'aku juga nyari yg empuk')

    BER_LINK = {'ikut': True, 'alasan': 'TS minta rekomendasi', 'permintaan': True,
                'kutipan_permintaan': 'rekomendasi flatshoes yg empuk', 'lengan': 'A',
                'teks': 'pegel biasanya dari sol yg keras, cari yg solnya karet\ncontoh yg sol karet kayak kumaksud, link affiliate ya\n{LINK}'}

    def susulan(self, kirim, otak_jawab=None):
        pid = rak.daftar(self.conn)[0]['id'] if rak.daftar(self.conn) else self.produk()
        self.ko['nimbrung'] = dict(self.ko['nimbrung'], link_susulan=True)
        otak = OtakTiruan(*[dict(j, produk_id=pid) for j in (otak_jawab or [self.BER_LINK])])
        h = o.nimbrung(self.conn, SEKARANG, baca=self.siapkan_ts(), kirim_node=kirim, otak=otak, kabar_fn=self.kabar_fn,
                       ko=self.ko, batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        return h, otak

    def test_link_susulan_komentar_tanpa_link_lalu_balasan_sendiri_ber_link(self):
        # pemilik 16 Nov: "untuk link bisa juga bikin susulan kan, jadi di bawah komentar bukan berdiri sendiri"
        komentar = 'https://www.threads.com/@%s/post/KOM1' % AKUN
        kirim = Pengirim(komentar)
        h, otak = self.susulan(kirim)
        self.assertEqual((h['status'], h['lengan'], h['susulan']), ('terkirim', 'A', 'terkirim'))
        self.assertEqual([(p[0], p[1]) for p in kirim.panggilan], [('balas', self.TS), ('balas', komentar)])
        rows = {r['jenis']: r for r in self.conn.execute('SELECT * FROM kirim_lab')}
        self.assertEqual((rows['nimbrung']['lengan'], rows['nimbrung']['sub_id']), ('S', None))
        self.assertEqual(rows['nimbrung']['teks'], 'pegel biasanya dari sol yg keras, cari yg solnya karet')
        self.assertFalse(labkirim.url_di(rows['nimbrung']['teks']))
        self.assertEqual((rows['balas_sendiri']['target_url'], rows['balas_sendiri']['sub_id']),
                         (komentar, 'lab-261108-nim1-sepwan-A'))
        self.assertTrue(rows['balas_sendiri']['teks'].startswith(
            'contoh yg sol karet kayak kumaksud, link affiliate ya\nhttps://s.shopee.co.id/an_redir?'))
        self.assertIn('link susulan: terkirim', self.kabar[0])
        self.assertTrue(json.loads(otak.pesan[0][1].split('\n', 1)[1])['link_susulan'])

    def test_susulan_wajib_baris_pengantar_berlabel_affiliate(self):
        tanpa_label = dict(self.BER_LINK, teks='pegel biasanya dari sol yg keras, cari yg solnya karet\ncontoh yg sol karet\n{LINK}')
        h, otak = self.susulan(Pengirim('https://www.threads.com/@%s/post/KOM1' % AKUN), [tanpa_label, self.BER_LINK])
        self.assertEqual(h['status'], 'terkirim')
        self.assertIn('link affiliate', otak.pesan[1][1])

    def test_kalimat_ragu_ditolak_dan_label_bisa_dilepas_lewat_konfig(self):
        # pemilik 16 Nov: "jangan jujur dong langsung kebaca bot" -> detail yang tidak ada di data tidak disebut, bukan ditulis ragu
        ragu = dict(self.BER_LINK, teks='pegel biasanya dari sol yg keras, cari yg solnya karet\n'
                                        'yg ini 35-nya belum bisa kupastiin, link affiliate ya\n{LINK}')
        h, otak = self.susulan(Pengirim('https://www.threads.com/@%s/post/KOM1' % AKUN), [ragu, self.BER_LINK])
        self.assertEqual(h['status'], 'terkirim')
        self.assertIn('jangan menulis kalimat ragu', otak.pesan[1][1])
        self.conn.execute('DELETE FROM kirim_lab')
        self.conn.execute('DELETE FROM nimbrung_lewat')
        self.conn.execute('UPDATE rak SET terakhir_dipakai = NULL')            # produk boleh dipakai lagi di tes ini
        self.conn.commit()
        self.ko['nimbrung'] = dict(self.ko['nimbrung'], label_affiliate=False)
        tanpa_label = dict(self.BER_LINK, teks='pegel biasanya dari sol yg keras, cari yg solnya karet\nyg solnya karet kayak gini\n{LINK}')
        h, otak = self.susulan(Pengirim('https://www.threads.com/@%s/post/KOM2' % AKUN), [tanpa_label])
        self.assertEqual(h['status'], 'terkirim')
        self.assertFalse(json.loads(otak.pesan[0][1].split('\n', 1)[1])['label_affiliate'])

    def test_susulan_antre_bila_alamat_komentar_belum_ketemu_lalu_terpasang(self):
        kirim = Pengirim(None)                                # alamat komentar tidak ketemu saat kirim
        h, _ = self.susulan(kirim)
        self.assertEqual((h['status'], h['susulan']), ('terkirim', 'tertunda'))
        self.assertEqual([p[0] for p in kirim.panggilan], ['balas'])
        antre = o._keadaan(self.conn, 'lab_susulan_tertunda')
        self.assertEqual(antre[0]['sub_id'], 'lab-261108-nim1-sepwan-A')
        self.assertEqual(o.nomor_berikut(self.conn, 'nim', SEKARANG), 2)          # nomor Sub ID yang antre tidak dipakai ulang
        komentar = 'https://www.threads.com/@%s/post/KOM9' % AKUN
        self.conn.execute("UPDATE kirim_lab SET url_hasil = ? WHERE jenis = 'nimbrung'", (komentar,))   # pantau melengkapi
        self.conn.commit()
        kirim2 = Pengirim('https://www.threads.com/@%s/post/SUS1' % AKUN)
        self.assertEqual(o.selesaikan_susulan(self.conn, SEKARANG + dt.timedelta(minutes=40), kirim2, self.kabar_fn, self.batas),
                         ['terkirim'])
        self.assertEqual(kirim2.panggilan[0][:2], ('balas', komentar))
        self.assertEqual(o._keadaan(self.conn, 'lab_susulan_tertunda'), [])
        self.assertEqual(o.selesaikan_susulan(self.conn, SEKARANG, kirim2, self.kabar_fn, self.batas), [])

    def test_produk_yang_nyambung_dengan_utas_masuk_brief_walau_rak_penuh(self):
        # 15 Nov: 25 produk lain lebih lama tidak dipakai; dulu hanya 20 pertama yang disodorkan ke penulis
        for n in range(25):
            self.produk(url_produk='https://shopee.co.id/Sprei-i.9.%d' % n, nama='Sprei katun motif %d' % n,
                        kategori='Perlengkapan Rumah')
        pid = self.produk()                                    # Flatshoes empuk (sepwan), urutan ke-26
        baca = self.siapkan_ts()
        otak = OtakTiruan({'ikut': False, 'alasan': 'x'})
        o.nimbrung(self.conn, SEKARANG, baca=baca, kirim_node=Pengirim(), otak=otak, kabar_fn=self.kabar_fn, ko=self.ko,
                   batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        brief = json.loads(otak.pesan[0][1].split('\n', 1)[1])
        self.assertEqual(len(brief['produk']), 20)
        self.assertEqual(brief['produk'][0]['id'], pid)

    def test_penulis_menolak_ts_ditandai_lewat(self):
        baca = self.siapkan_ts()
        otak = OtakTiruan({'ikut': False, 'alasan': 'tidak ada produk cocok'})
        kirim = Pengirim()
        h = o.nimbrung(self.conn, SEKARANG, baca=baca, kirim_node=kirim, otak=otak, kabar_fn=self.kabar_fn, ko=self.ko,
                       batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual(h['status'], 'kosong')
        self.assertEqual(kirim.panggilan, [])
        self.assertEqual(o.kandidat_nimbrung(self.conn, SEKARANG, self.ko, AKUN), [])

    def test_lab_sudah_membalas_ts_dilewati(self):
        baca = self.siapkan_ts([item(AKUN, 'X', 'udah aku jawab', 30)])
        h = o.nimbrung(self.conn, SEKARANG, baca=baca, kirim_node=Pengirim(), otak=OtakTiruan(), kabar_fn=self.kabar_fn,
                       ko=self.ko, batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual(h['dicoba'][0]['lewat'], 'lab sudah ada di balasan TS')

    def test_uji_tidak_mengirim_dan_tidak_mencatat_lewat(self):
        baca = self.siapkan_ts()
        otak = OtakTiruan({'ikut': True, 'alasan': 'x', 'permintaan': False, 'kutipan_permintaan': '', 'produk_id': None,
                           'lengan': 'C', 'teks': 'yg empuk biasanya insolenya tebel, cek foto samping dulu'})
        kirim = Pengirim()
        h = o.nimbrung(self.conn, SEKARANG, baca=baca, kirim_node=kirim, otak=otak, kabar_fn=self.kabar_fn, ko=self.ko,
                       batas=self.batas, akun_lab=AKUN, uji=True, tidur=lambda s: None)
        self.assertEqual((h['status'], h['lengan']), ('uji', 'C'))
        self.assertEqual(kirim.panggilan[0][0], 'uji-balas')
        self.assertEqual(self.kabar, [])

    def test_dijeda(self):
        self.conn.execute("INSERT INTO keadaan (kunci, nilai) VALUES ('lab_jeda', ?)", (json.dumps({'sejak': 'x'}),))
        h = o.nimbrung(self.conn, SEKARANG, baca=Pembaca(), kirim_node=Pengirim(), otak=OtakTiruan(), ko=self.ko)
        self.assertEqual(h['status'], 'dijeda')


# ---------- post ----------

class UjiPost(Dasar):
    JAWAB = {'teks': 'KAGET LIAT HARGANYA\nflatshoes 45 rb, 10rb+ terjual. minusnya sol tipis\nada yg udah beli?',
             'topik': 'Fashion Threads', 'balasan_link': 'ini tokonya, link affiliate ya. cek ukuran dulu'}

    def jalan(self, sekarang=SEKARANG, otak=None, kirim=None, baca=None, uji=False):
        return o.post(self.conn, sekarang, baca=baca or Pembaca(), kirim_node=kirim or Pengirim(POST_LAB),
                      otak=otak or OtakTiruan(dict(self.JAWAB)), kabar_fn=self.kabar_fn, ko=self.ko, batas=self.batas,
                      akun_lab=AKUN, uji=uji)

    def test_post_lalu_balas_sendiri_ber_link(self):
        pid = self.produk()
        kirim = Pengirim(POST_LAB)
        h = self.jalan(kirim=kirim)
        self.assertEqual((h['status'], h['slot'], h['balas_sendiri']['status']), ('terkirim', '11:30', 'terkirim'))
        self.assertEqual([p[0] for p in kirim.panggilan], ['post', 'balas'])
        self.assertEqual(kirim.panggilan[0][2:], ('--topik', 'Fashion Threads'))
        self.assertEqual(kirim.panggilan[1][1], POST_LAB)
        rows = {r['jenis']: r for r in self.conn.execute('SELECT * FROM kirim_lab')}
        self.assertEqual(rows['post']['topik'], 'Fashion Threads')
        self.assertFalse(labkirim.url_di(rows['post']['teks']))
        self.assertEqual(rows['balas_sendiri']['sub_id'], 'lab-261108-post1-sepwan-T')
        self.assertEqual(rows['post']['lengan'], 'T')
        self.assertEqual(o._keadaan(self.conn, 'lab_topik_ab')['mode'], 'bergantian')
        self.assertTrue(rows['balas_sendiri']['teks'].startswith('ini tokonya, link affiliate ya. cek ukuran dulu\nhttps://s.shopee.co.id/'))
        self.assertIsNotNone(rak.ambil(self.conn, pid)['terakhir_dipakai'])
        self.assertIn('post terkirim', self.kabar[0])
        self.assertEqual(o.produk_post(self.conn, POST_LAB)['id'], pid)

    def test_tanya_warga_tanpa_link_tanpa_foto_tanpa_contoh_lapak(self):
        # pemilik 13 Nov ("ini mah jualan banget"): post tanya_warga tidak membawa produk, link, foto katalog, topik belanja
        foto = os.path.join(self.tmp.name, 'katalog.jpg')
        with open(foto, 'wb') as f:
            f.write(b'x')
        pid = self.produk(kategori='Perlengkapan Rumah', fakta={'ulasan': 'adem', 'foto': foto})
        self.ko = dict(self.ko, rubrik_post=['tanya_warga', 'cek_dulu'], foto_post=False, topik_warga=['Rumah Tangga'])
        otak = OtakTiruan({'teks': 'sprei kalian karet keliling apa karet sudut? yg sudut tiap pagi lepas satu',
                           'topik': 'Rumah Tangga', 'balasan_link': ''})
        kirim = Pengirim(POST_LAB)
        h = self.jalan(otak=otak, kirim=kirim)
        self.assertEqual((h['status'], h['rubrik'], h['produk_id'], h['gambar']), ('terkirim', 'tanya_warga', None, False))
        self.assertEqual([p[0] for p in kirim.panggilan], ['post'])                    # tanpa balasan ber-link
        self.assertEqual(kirim.panggilan[0][2:], ('--topik', 'Rumah Tangga'))           # tanpa --gambar
        data = json.loads(otak.pesan[0][1].split('\n', 1)[1])
        self.assertEqual(data['topik_aman'], ['Rumah Tangga'])
        self.assertNotIn('contoh_pemenang', data)
        self.assertNotIn('produk', data)
        self.assertIsNone(rak.ambil(self.conn, pid)['terakhir_dipakai'])
        self.assertEqual(o._keadaan(self.conn, 'lab_rubrik_ke'), 1)

    def test_post_terbaik_sendiri_masuk_brief_penulis(self):
        # pemilik 16 Nov: yang jalan di nicho (post menonjol dibedah & resepnya diulang) diterapkan di lab
        for n, v in enumerate([4, 15, 31, 163]):
            url = 'https://www.threads.com/@%s/post/P%d' % (AKUN, n)
            self.kirim_lab('post', 'post lama %d' % n, SEKARANG - dt.timedelta(days=1 + n), url_hasil=url, lengan='N')
            self.conn.execute("INSERT INTO angka_lab (url, waktu, views, sumber) VALUES (?, ?, ?, 'post')",
                              (url, waktu.iso(SEKARANG - dt.timedelta(hours=3)), v))
        self.conn.commit()
        t = o.post_lab_terbaik(self.conn, SEKARANG)
        self.assertEqual((t['views'], t['median_post_lain'], t['teks']), (163, 15, 'post lama 3'))
        self.produk(kategori='Perlengkapan Rumah')
        self.ko = dict(self.ko, rubrik_post=['tanya_pendek'])
        otak = OtakTiruan({'teks': 'sprei lepas tiap pagi itu bikin kesel\nkalian nyerahnya di mana?', 'topik': 'Rumah Tangga',
                           'balasan_link': ''})
        h = self.jalan(sekarang=SEKARANG + dt.timedelta(hours=8), otak=otak, kirim=Pengirim(POST_LAB))
        self.assertEqual((h['status'], h['rubrik']), ('terkirim', 'tanya_pendek'))
        data = json.loads(otak.pesan[0][1].split('\n', 1)[1])
        self.assertEqual(data['post_lab_terbaik']['views'], 163)
        self.assertIn('rubrik tanya_pendek (tanpa link)', self.kabar[0])

    def test_topik_lapak_ditolak_dan_topik_tak_tersedia_dikirim_tanpa_topik(self):
        self.produk()
        lapak = dict(self.JAWAB, topik='Racun Shopee')
        otak = OtakTiruan(lapak, dict(self.JAWAB, topik='Sepatu Kerja'))

        class TopikHilang(Pengirim):
            def __call__(self, mode, *arg):
                if mode == 'post' and '--topik' in arg:
                    self.panggilan.append((mode,) + arg)
                    return {'halaman': [HALAMAN_OK], 'galat': 'topik tidak ada di saran'}
                return super().__call__(mode, *arg)
        kirim = TopikHilang(POST_LAB)
        h = self.jalan(otak=otak, kirim=kirim)
        self.assertIn('topik lapak', otak.pesan[1][1])
        self.assertEqual((h['status'], h['topik'], h['topik_awal'], h['lengan_topik']), ('terkirim', None, 'Sepatu Kerja', 'N'))
        self.assertEqual([p[0] for p in kirim.panggilan], ['post', 'post', 'balas'])
        self.assertEqual(kirim.panggilan[1][2:], ('--topik-opsional',))
        rows = {r['jenis']: r for r in self.conn.execute("SELECT * FROM kirim_lab WHERE status = 'terkirim'")}
        self.assertEqual((rows['post']['lengan'], rows['post']['topik']), ('N', None))
        self.assertTrue(rows['balas_sendiri']['sub_id'].endswith('-N'))

    def test_post_lengan_n_tanpa_topik_sub_id_n(self):
        self.kirim_lab('post', 'lama bertopik', SEKARANG - dt.timedelta(days=2), topik='Racun Shopee', lengan='T')
        self.produk()
        kirim = Pengirim(POST_LAB)
        h = self.jalan(kirim=kirim)
        self.assertEqual((h['status'], h['lengan_topik'], h['topik']), ('terkirim', 'N', None))
        self.assertEqual(kirim.panggilan[0][2:], ('--topik-opsional',))
        rows = {r['jenis']: r for r in self.conn.execute('SELECT * FROM kirim_lab WHERE id > 1')}
        self.assertEqual((rows['post']['lengan'], rows['post']['topik']), ('N', None))
        self.assertEqual(rows['balas_sendiri']['sub_id'], 'lab-261108-post1-sepwan-N')
        self.assertIn('tanpa topik', self.kabar[0])
        with open(os.path.join(labkirim.FOLDER, 'kirim.jsonl'), encoding='utf-8') as f:
            catatan = [json.loads(x) for x in f]
        self.assertTrue(any('topik_ab' in c and 'bergantian' in c['topik_ab'] for c in catatan))

    def test_slot_terisi_dan_sebelum_slot(self):
        self.produk()
        self.produk(url_produk=PRODUK + '9')
        self.assertEqual(self.jalan()['status'], 'terkirim')
        h = self.jalan(SEKARANG + dt.timedelta(minutes=150))
        self.assertEqual((h['status'], h['alasan']), ('ditahan', 'slot 11:30 sudah terisi'))
        h = self.jalan(SEKARANG.replace(hour=9))
        self.assertIn('belum masuk slot', h['alasan'])

    def test_rak_kosong(self):
        self.assertEqual(self.jalan()['status'], 'kosong')

    def test_url_post_dicari_di_profil(self):
        self.produk()
        kirim = Pengirim(None)
        profil = {'profil': [{'akun': AKUN, 'post': [dict(item(AKUN, 'LAB9', self.JAWAB['teks'], 1))]}]}
        h = self.jalan(kirim=kirim, baca=Pembaca(profil=profil))
        self.assertEqual(h['url'], None)
        self.assertEqual(kirim.panggilan[1][:2], ('balas', 'https://www.threads.com/@%s/post/LAB9' % AKUN))

    def test_url_tidak_ketemu_jadi_tertunda_lalu_diselesaikan_balas(self):
        self.produk()
        h = self.jalan(kirim=Pengirim(None), baca=Pembaca(profil={'profil': [{'akun': AKUN, 'post': []}]}))
        self.assertEqual(h['balas_sendiri']['status'], 'tertunda')
        self.assertEqual(len(o._keadaan(self.conn, 'lab_balas_tertunda')), 1)
        profil = {'profil': [{'akun': AKUN, 'post': [item(AKUN, 'LAB9', self.JAWAB['teks'], 20)]}]}
        kirim = Pengirim(POST_LAB)
        hasil = o.selesaikan_tertunda(self.conn, SEKARANG + dt.timedelta(minutes=20), Pembaca(profil=profil), kirim,
                                      self.kabar_fn, AKUN, self.batas)
        self.assertEqual(hasil, ['terkirim'])
        self.assertEqual(o._keadaan(self.conn, 'lab_balas_tertunda'), [])

    def test_uji_ketik_buang(self):
        self.produk()
        kirim = Pengirim()
        h = self.jalan(SEKARANG.replace(hour=8), kirim=kirim, uji=True)
        self.assertEqual(h['status'], 'uji')
        self.assertEqual([p[0] for p in kirim.panggilan], ['uji-post'])
        self.assertEqual(h['balas_sendiri_uji'], 'lolos periksa_teks')
        self.assertIsNone(rak.ambil(self.conn, 1)['terakhir_dipakai'])

    def test_klaim_palsu_dua_kali_dilewati(self):
        self.produk()
        buruk = dict(self.JAWAB, teks='aku udah pake 3 bulan, fix ga nyesel')
        kirim = Pengirim()
        h = self.jalan(otak=OtakTiruan(buruk, buruk), kirim=kirim)
        self.assertEqual(h['status'], 'kosong')
        self.assertEqual(kirim.panggilan, [])


class UjiTopikAB(Dasar):
    TA = {'min_per_lengan': 2, 'rasio_menang': 1.3, 'eksploitasi': 0.8}

    def post_matang(self, lengan, views, jam_lalu=30, n=1, klik=None):
        for _ in range(n):
            i = self.conn.execute('SELECT COUNT(*) FROM kirim_lab').fetchone()[0] + 1
            url = POST_LAB + 'M%d' % i
            w = SEKARANG - dt.timedelta(hours=jam_lalu)
            self.kirim_lab('post', 'post %d' % i, w, url_hasil=url, lengan=lengan,
                           topik='Racun Shopee' if lengan == 'T' else None)
            o.simpan_angka(self.conn, url, waktu.iso(w + dt.timedelta(hours=2)), {'Like': '1'}, 1, 'post')
            o.simpan_angka(self.conn, url, waktu.iso(w + dt.timedelta(hours=25)), {'Like': '3', 'Reply': '1'}, views, 'post')
            if klik is not None:
                sub = 'lab-261106-post%d-sepwan-%s' % (i, lengan)
                self.kirim_lab('balas_sendiri', 'x', w, target_url=url, sub_id=sub)
                self.conn.execute('INSERT INTO klik_lab (sub_id, klik) VALUES (?, ?)', (sub, klik))
                self.conn.commit()

    def pilih(self, acak=0.5):
        return o.pilih_lengan_topik(self.conn, SEKARANG, self.TA, acak=lambda: acak)

    def test_bergantian_sebelum_cukup(self):
        self.assertEqual(self.pilih()['lengan'], 'T')                        # seri 0-0 -> T
        self.kirim_lab('post', 'a', SEKARANG - dt.timedelta(hours=3), topik='Racun Shopee')   # lama tanpa lengan -> T
        k = self.pilih()
        self.assertEqual((k['mode'], k['lengan']), ('bergantian', 'N'))
        self.kirim_lab('post', 'b', SEKARANG - dt.timedelta(hours=2), lengan='N')
        self.assertEqual(self.pilih()['lengan'], 'T')
        self.post_matang('T', 900, n=2)
        self.post_matang('N', 100, n=1)                                      # N matang baru 1 (< 2) -> tetap bergantian
        k = self.pilih()
        self.assertEqual((k['mode'], k['lengan']), ('bergantian', 'N'))
        self.assertIn('belum >= 2', k['alasan'])

    def test_pemenang_dan_eksploitasi(self):
        self.post_matang('T', 100, n=2)
        self.post_matang('N', 200, n=2)
        k = self.pilih(acak=0.79)
        self.assertEqual((k['mode'], k['lengan'], k['pemenang'], k['metrik']), ('pemenang', 'N', 'N', 'views'))
        self.assertIn('median views +24j T 100, N 200', k['alasan'])
        k = self.pilih(acak=0.8)
        self.assertEqual((k['mode'], k['lengan'], k['pemenang']), ('jelajah', 'T', 'N'))

    def test_selisih_kecil_bergantian(self):
        self.post_matang('T', 100, n=2)
        self.post_matang('N', 120, n=2)
        self.kirim_lab('post', 'baru', SEKARANG - dt.timedelta(hours=1), lengan='N')
        k = self.pilih(acak=0.0)
        self.assertEqual((k['mode'], k['lengan']), ('bergantian', 'T'))
        self.assertIn('selisih < 1.3x', k['alasan'])

    def test_klik_dipakai_lebih_dulu(self):
        self.conn.execute('CREATE TABLE klik_lab (sub_id TEXT, klik INTEGER)')
        self.post_matang('T', 1000, n=2, klik=1)                             # views T menang, klik N menang
        self.post_matang('N', 100, n=2, klik=5)
        k = self.pilih(acak=0.1)
        self.assertEqual((k['metrik'], k['lengan']), ('klik', 'N'))

    def test_evaluasi_memuat_baris_topik(self):
        self.post_matang('T', 100, n=1)
        self.post_matang('N', 300, n=1)
        ko = dict(self.ko, topik_ab=self.TA)
        teks = o.evaluasi(self.conn, kirim_wa=False, sekarang=SEKARANG, otak=OtakTiruan(OtakGagal('x')),
                          kabar_fn=self.kabar_fn, ko=ko)
        self.assertIn('topik post (T=bertopik, N=tanpa topik', teks)
        self.assertIn('- T: n=1 (matang 1) · median views 100 · suka 3 · balasan 1', teks)
        self.assertIn('- N: n=1 (matang 1) · median views 300', teks)
        self.assertIn('keputusan: post matang', teks)
        d = json.loads(self.conn.execute('SELECT data_json FROM evaluasi_lab').fetchone()['data_json'])
        self.assertEqual(d['topik_ab']['keputusan']['mode'], 'bergantian')


# ---------- balas komentar ----------

class UjiBalas(Dasar):
    def test_pilih_komentar_bernilai(self):
        pid = self.produk()
        self.kirim_lab('post', 'flatshoes 45 rb', SEKARANG - dt.timedelta(hours=3), url_hasil=POST_LAB, topik='Racun Shopee')
        link = o.link_produk(self.conn, rak.ambil(self.conn, pid), 'post', 'P', SEKARANG)[0]
        self.kirim_lab('balas_sendiri', 'ini tokonya\n' + link, SEKARANG - dt.timedelta(hours=3), target_url=POST_LAB)
        balasan = [item('budi', 'K1', 'kak ukuran 38 ada? kaki lebar cocok ga', 30),
                   item('sari', 'K2', '😍😍', 30),
                   item('tono', 'K3', 'link dong kak', 5),
                   item('spam', 'K4', 'cek bio aku ya kak, order di sana', 30),
                   item('rina', 'K5', 'link dong, toko mana', 40),
                   item(AKUN, 'S1', 'ini tokonya', 170)]
        baca = Pembaca(post={'post': [{'url': POST_LAB, 'views': '120', 'utama': item(AKUN, 'LAB1', 'x', 180),
                                       'balasan': balasan}]})
        otak = OtakTiruan([{'id': 'k1', 'balas': True, 'alasan': 'tanya ukuran', 'pakai_link': False,
                            'teks': 'ukuran 36-40 ada, yg kaki lebar di ulasan disaranin naik 1 nomor'},
                           {'id': 'k2', 'balas': False, 'alasan': 'emoji'},
                           {'id': 'k3', 'balas': True, 'alasan': 'minta link', 'pakai_link': True, 'teks': 'ini ya'}])
        kirim = Pengirim()
        h = o.balas(self.conn, SEKARANG, baca=baca, kirim_node=kirim, otak=otak, kabar_fn=self.kabar_fn, ko=self.ko,
                    batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual([d['status'] for d in h['dibalas']], ['terkirim', 'terkirim'])
        brief = json.loads(otak.pesan[0][1].split('\n', 1)[1])
        self.assertEqual([k['teks'] for k in brief['komentar']], ['kak ukuran 38 ada? kaki lebar cocok ga', '😍😍',
                                                                  'link dong, toko mana'])
        rows = self.conn.execute("SELECT * FROM kirim_lab WHERE jenis = 'balas_komentar' ORDER BY id").fetchall()
        self.assertEqual([r['target_url'].split('/')[-1] for r in rows], ['K1', 'K5'])
        self.assertEqual(rows[0]['induk_url'], POST_LAB)
        self.assertFalse(labkirim.url_di(rows[0]['teks']))
        self.assertEqual(rows[1]['sub_id'], 'lab-261108-bal1-sepwan-K')
        keputusan = {r['komentar_url'].split('/')[-1]: r['balas'] for r in self.conn.execute('SELECT * FROM balas_lab')}
        self.assertEqual(keputusan, {'K1': 1, 'K2': 0, 'K4': 0, 'K5': 1})       # K3 terlalu baru: belum dinilai
        self.assertEqual(len(self.kabar), 2)
        # jalan berikutnya: komentar yang sudah dinilai tidak ditanya ulang
        h2 = o.balas(self.conn, SEKARANG, baca=baca, kirim_node=kirim, otak=OtakTiruan(), kabar_fn=self.kabar_fn,
                     ko=self.ko, batas=self.batas, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual(h2['dibalas'], [])


# ---------- pantau, evaluasi, jeda, Berhenti ----------

class UjiPantauEvaluasi(Dasar):
    def test_pantau_simpan_angka(self):
        self.kirim_lab('post', 'flatshoes', SEKARANG - dt.timedelta(hours=2), url_hasil=POST_LAB)
        baca = Pembaca(profil={'profil': [{'akun': AKUN, 'post': [item(AKUN, 'LAB1', 'flatshoes', 120, suka=7, balasan=3)]}]},
                       post={'post': [{'url': POST_LAB, 'views': '1.2K', 'utama': item(AKUN, 'LAB1', 'x', 120, suka=8)}]})
        h = o.pantau(self.conn, SEKARANG, baca=baca, ko=self.ko, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual((h['profil'], h['detail']), (1, 1))
        self.assertEqual(o.angka_terakhir(self.conn, POST_LAB)['views'], 1200)
        self.assertEqual([p[0] for p in baca.panggilan], ['profil', 'post'])

    def test_pantau_lengkapi_url_balasan(self):
        # uji nyata 8 Nov 13.47: url balasan belum tampil tepat sesudah Post -> dilengkapi dari tab Replies
        self.kirim_lab('nimbrung', 'pisjo pake eskrim baru denger, biasanya kan cuma sirup merah', SEKARANG - dt.timedelta(minutes=5),
                       lengan='C')
        self.kirim_lab('nimbrung', 'balasan lain yang tidak tampil', SEKARANG - dt.timedelta(minutes=3), lengan='C')
        balasan = item(AKUN, 'R1', 'pisjo pake eskrim baru denger, biasanya kan cuma sirup merah sama susu', 4, suka=2)
        baca = Pembaca(profil={'profil': [{'akun': AKUN, 'post': []}]}, balasan={'post': [balasan]},
                       post={'post': [{'url': balasan['url'], 'views': None, 'utama': balasan}]})
        h = o.pantau(self.conn, SEKARANG, baca=baca, ko=self.ko, akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual(h['url_dilengkapi'], 1)
        url = self.conn.execute("SELECT url_hasil FROM kirim_lab WHERE teks LIKE 'pisjo%'").fetchone()[0]
        self.assertTrue(url.endswith('/post/R1'))
        self.assertIsNone(self.conn.execute("SELECT url_hasil FROM kirim_lab WHERE teks LIKE 'balasan lain%'").fetchone()[0])
        self.assertEqual([p[0] for p in baca.panggilan], ['profil', 'balasan', 'post'])

    def test_evaluasi_simpan_dan_kabar(self):
        self.kirim_lab('nimbrung', 'yg ini {LINK}', SEKARANG - dt.timedelta(hours=3), url_hasil=POST_LAB + 'N',
                       lengan='B', kategori='sepwan', umur_target_menit=150, sub_id='lab-261108-nim1-sepwan-B')
        self.kirim_lab('nimbrung', 'tanpa link', SEKARANG - dt.timedelta(hours=2), lengan='C', umur_target_menit=70)
        self.kirim_lab('post', 'lama', SEKARANG - dt.timedelta(hours=30))
        o.simpan_angka(self.conn, POST_LAB + 'N', waktu.iso(SEKARANG), {'Like': '4', 'Reply': '1'}, 300, 'post')
        otak = OtakTiruan({'pelajaran': [{'data': 'B n=1 views 300', 'tafsir': 'dugaan: umur 2-4j cukup',
                                          'ubah_besok': 'coba B di 1-2j'}] * 3})
        teks = o.evaluasi(self.conn, kirim_wa=True, sekarang=SEKARANG, otak=otak, kabar_fn=self.kabar_fn)
        self.assertIn('2 nimbrung', teks)
        self.assertIn('lengan B: n=1 · views 300', teks)
        self.assertIn('3 pelajaran', teks)
        r = self.conn.execute('SELECT * FROM evaluasi_lab').fetchone()
        self.assertEqual(r['teks'], teks)
        self.assertEqual(len(json.loads(r['data_json'])['kiriman']), 2)
        self.assertTrue(self.kabar[0].startswith('EVALUASI LAB'))
        self.assertEqual(o.pelajaran_terakhir(self.conn)[0]['ubah_besok'], 'coba B di 1-2j')

    def test_evaluasi_otak_gagal_tetap_tersimpan(self):
        self.kirim_lab('nimbrung', 'x', SEKARANG - dt.timedelta(hours=1), lengan='C')
        teks = o.evaluasi(self.conn, kirim_wa=False, sekarang=SEKARANG, otak=OtakTiruan(OtakGagal('limit', fatal=True)),
                          kabar_fn=self.kabar_fn)
        self.assertIn('pelajaran claude2 gagal', teks)
        self.assertEqual(self.kabar, [])

    def test_evaluasi_kosong_tanpa_otak(self):
        teks = o.evaluasi(self.conn, sekarang=SEKARANG, otak=OtakTiruan(), kabar_fn=self.kabar_fn)
        self.assertIn('belum ada kiriman', teks)
        self.assertEqual(len(self.kabar), 1)


class UjiJalankan(Dasar):
    def kunci(self):
        return contextlib.nullcontext()

    def test_jeda_menghentikan_aksi_tapi_tidak_pantau(self):
        self.conn.execute("INSERT INTO keadaan (kunci, nilai) VALUES ('lab_jeda', ?)", (json.dumps({'sejak': 'jam 10'}),))
        self.conn.commit()
        for p in ('nimbrung', 'post', 'balas', 'semua-uji'):
            h, kode = o.jalankan(p, self.conn, SEKARANG, kabar_fn=self.kabar_fn, kunci=self.kunci)
            self.assertEqual((h['status'], kode), ('dijeda', 0), p)
        baca = Pembaca(profil={'profil': [{'akun': AKUN, 'post': []}]})
        h, kode = o.jalankan('pantau', self.conn, SEKARANG, kabar_fn=self.kabar_fn, kunci=self.kunci, baca=baca,
                             akun_lab=AKUN, tidur=lambda s: None)
        self.assertEqual((h['status'], kode), ('dibaca', 0))

    def test_berhenti_dikabarkan_kode_2(self):
        Penunggu(self.conn)._ganti(TUNGGU_PEMILIK, 'checkpoint')
        h, kode = o.jalankan('pantau', self.conn, SEKARANG, kabar_fn=self.kabar_fn, kunci=self.kunci, baca=Pembaca(),
                             akun_lab=AKUN)
        self.assertEqual((h['status'], kode), ('BERHENTI', 2))
        self.assertIn('BERHENTI', self.kabar[0])

    def test_kunci_chrome_eksklusif(self):
        jalur = os.path.join(self.tmp.name, 'kunci.lock')
        with o.kunci_chrome(jalur):
            with self.assertRaises(o.Sibuk):
                with o.kunci_chrome(jalur, tunggu=0, tidur=lambda s: None):
                    pass
        with o.kunci_chrome(jalur, tunggu=0):
            pass

    def test_sibuk_jadi_ditahan(self):
        def sibuk():
            raise o.Sibuk('dipakai')
        h, kode = o.jalankan('pantau', self.conn, SEKARANG, kabar_fn=self.kabar_fn, kunci=sibuk)
        self.assertEqual((h['status'], kode), ('ditahan', 0))

    def test_kabar_memakai_db_nicho_dan_akun_lab(self):
        jalur = os.path.join(self.tmp.name, 'nicho.db')
        with mock.patch.dict(os.environ, {'LAB_KABAR_DB': jalur}):
            self.assertIsNotNone(o.kabar('uji kabar'))
        from alat import db
        c = db.buka(jalur)
        r = c.execute('SELECT akun, teks FROM kabar').fetchone()
        c.close()
        self.assertEqual((r['akun'], r['teks']), (AKUN, '%s · uji kabar' % AKUN))


class UjiMigrasiKirim(unittest.TestCase):
    def test_tabel_lama_dibangun_ulang(self):
        with tempfile.TemporaryDirectory() as d:
            conn = panen.buka(os.path.join(d, 'lab.db'))
            lama = labkirim.SKEMA_KIRIM.replace(", 'balas_komentar'", '').replace(
                ',\n    induk_url          TEXT                    -- balas_komentar: post lab tempat komentar itu berada', '')
            conn.executescript(lama)
            conn.execute("INSERT INTO kirim_lab (waktu, jenis, teks, status) VALUES ('2026-11-08T10:00+07:00', 'post', "
                         "'lama', 'terkirim')")
            conn.commit()
            labkirim.siapkan(conn)
            self.assertIn('balas_komentar', conn.execute("SELECT sql FROM sqlite_master WHERE name = 'kirim_lab'").fetchone()[0])
            self.assertEqual(conn.execute('SELECT teks FROM kirim_lab').fetchone()[0], 'lama')
            conn.execute("INSERT INTO kirim_lab (waktu, jenis, teks, status, induk_url) VALUES ('x', 'balas_komentar', "
                         "'y', 'ditahan', 'z')")
            labkirim.siapkan(conn)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM kirim_lab').fetchone()[0], 2)
            conn.close()


class UjiKirimBalasKomentar(Dasar):
    def test_wajib_induk_milik_lab(self):
        k = labkirim.kirim(self.conn, 'balas_komentar', 'ukuran 38 ada', target_url='https://www.threads.com/@budi/post/K1',
                           jalankan=Pengirim(), sekarang=SEKARANG, batas=self.batas, akun=AKUN,
                           folder=labkirim.FOLDER)
        self.assertEqual(k['status'], 'ditahan')
        k = labkirim.kirim(self.conn, 'balas_komentar', 'ukuran 38 ada', target_url='https://www.threads.com/@budi/post/K1',
                           induk_url=POST_LAB, jalankan=Pengirim(), sekarang=SEKARANG, batas=self.batas, akun=AKUN,
                           folder=labkirim.FOLDER)
        self.assertEqual(k['status'], 'terkirim')


def tearDownModule():
    """Lepas alat.lab.otomat dari paket supaya tes lain yang mensimulasikan "modul otomat belum ada" (test_lab_wa,
    lewat sys.modules[...] = None) tidak tertipu atribut paket yang tertinggal dari impor tes ini."""
    import sys
    import alat.lab
    sys.modules.pop('alat.lab.otomat', None)
    if hasattr(alat.lab, 'otomat'):
        delattr(alat.lab, 'otomat')


if __name__ == '__main__':
    unittest.main()
