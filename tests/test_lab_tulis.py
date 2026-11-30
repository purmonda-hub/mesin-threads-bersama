"""Uji penulis + pemeriksa lab (alat/lab/tulis.py). Tanpa AI: otak tiruan."""
import json
import os
import unittest
from unittest import mock

from alat.lab import kirim as labkirim
from alat.lab import tulis as t

LINK = ('https://s.shopee.co.id/an_redir?origin_link=https%3A%2F%2Fshopee.co.id%2FFlat-i.1.2&affiliate_id=11315762041'
        '&sub_id=lab-261108-nim1-sepwan-B')


class OtakTiruan:
    def __init__(self, *jawaban):
        self.jawaban, self.pesan = list(jawaban), []

    def tanya(self, sistem, pesan, keperluan=''):
        self.pesan.append(pesan)
        j = self.jawaban.pop(0)
        return {'teks': j if isinstance(j, str) else json.dumps(j), 'jalur': 'tiruan'}


class UjiPemeriksa(unittest.TestCase):
    def tolak(self, teks, kata, **kw):
        a = t.periksa(teks, **kw)
        self.assertTrue(any(kata in x for x in a), '%r -> %r' % (teks, a))

    def test_lolos_gaya_kurator(self):
        for teks in ('nemu flatshoes 45 rb, rating 4,9 dari 8 rb ulasan\nminusnya solnya tipis, aku belum nyoba sih',
                     'aku belum pernah pake tapi baca 200an ulasan, yg ngeluh rata2 soal ukuran',
                     'per pcs jadi 2 rb-an. ada yg udah beli? beneran awet ga'):
            self.assertEqual(t.periksa(teks), [], teks)

    def test_tolak_klaim_pemakaian_palsu(self):
        for teks in ('aku udah pake 3 bulan', 'fix nggak nyesel beli', 'gue juga pake ini', 'punyaku awet bgt',
                     'andalanku tiap kerja', 'baru nyampe paketnya', 'dipake tiap hari ke kantor', 'udah 2 bulan dipake',
                     'kupake buat kondangan', 'aku beli 2 warna'):
            self.tolak(teks, 'klaim pemakaian')

    def test_tolak_medis(self):
        for teks in ('ampuh buat jerawat', 'bisa menghilangkan flek', 'jerawat ilang seminggu', 'terbukti klinis',
                     'aman buat ibu hamil', 'bantu menyamarkan bekas jerawat'):
            self.tolak(teks, 'klaim medis')

    def test_tolak_tagar_link_mentah_ai_urgensi_sangkal(self):
        self.tolak('lucu bgt #racunshopee', 'tagar')
        self.tolak('cek di shopee.co.id/flat-i.1.2', 'link')
        self.tolak('link: https://s.shopee.co.id/abc', 'link')
        self.tolak('tentu, berikut rekomendasinya', 'khas AI')
        self.tolak('murah — tapi tipis', 'khas AI')
        self.tolak('buruan sebelum kehabisan', 'urgensi')
        self.tolak('aku bukan bot kok', 'menyangkal')

    def test_panjang_dihitung_dengan_link(self):
        teks = 'a' * 400 + ' {LINK}'
        self.assertEqual(t.periksa(teks), [])
        self.tolak(teks, 'karakter', link=LINK)

    def test_pembuka_sama_dengan_hari_ini(self):
        lama = labkirim.pembuka('nemu flatshoes murah banget nih guys, 45 rb')
        self.tolak('Nemu flatshoes murah banget nih! beda toko', 'pembuka', pembuka_hari_ini=[lama])
        self.assertEqual(t.periksa('flatshoes murah banget nemu', pembuka_hari_ini=[lama]), [])


class UjiBriefOtak(unittest.TestCase):
    def test_rt_utuh_a_sampai_f(self):
        rt = t.rt_utuh()
        for bagian in ('A. GENERASI', 'Gen Alpha', 'B. 3 MODE', 'C. 9 PILAR', 'Liminality', 'D. HIGH AROUSAL',
                       'E. 4 LAPISAN', 'Keamanan Identitas', 'F. PEMETAAN TRAUMA', 'Gen Z: Trauma'):
            self.assertIn(bagian, rt)

    def test_brief_terisi(self):
        for nama in ('post', 'nimbrung', 'balas'):
            s = t.sistem(nama, akun='sintenasmanee_')
            self.assertNotIn('<<', s)
            self.assertIn('F. PEMETAAN TRAUMA', s)
            self.assertIn('sintenasmanee_', s)

    def test_otak_claude2_saja_kecuali_cadangan(self):
        with mock.patch.dict(os.environ, {'LAB_OTAK_CADANGAN': ''}):
            self.assertEqual([j.jalur for j in t.buat_otak().jalur], ['claude2'])
        with mock.patch.dict(os.environ, {'LAB_OTAK_CADANGAN': '1'}):
            self.assertEqual([j.jalur for j in t.buat_otak().jalur], ['claude2', 'claude'])


class UjiTulisUlang(unittest.TestCase):
    BAIK = {'teks': 'KAGET LIAT HARGANYA\nflatshoes 45 rb, rating 4,9. minusnya sol tipis\nada yg udah beli?',
            'topik': 'Fashion Threads', 'balasan_link': 'ini tokonya yg aku cek ratingnya, link affiliate ya'}

    def test_post_ditolak_lalu_ditulis_ulang(self):
        buruk = dict(self.BAIK, teks='aku udah pake 3 bulan, fix ga nyesel #racun')
        o = OtakTiruan(buruk, self.BAIK)
        obj, alasan = t.tulis_post(o, {'produk': {}}, LINK)
        self.assertEqual(alasan, [])
        self.assertEqual(obj['balasan_link'], 'ini tokonya yg aku cek ratingnya, link affiliate ya\n{LINK}')
        self.assertEqual(len(o.pesan), 2)
        self.assertIn('DITOLAK PEMERIKSA', o.pesan[1])
        self.assertIn('klaim pemakaian', o.pesan[1])

    def test_dua_kali_gagal_dilewati(self):
        buruk = dict(self.BAIK, teks='cek https://shopee.co.id/x-i.1.2')
        obj, alasan = t.tulis_post(OtakTiruan(buruk, 'bukan json'), {'produk': {}}, LINK)
        self.assertIsNone(obj)
        self.assertTrue(alasan and 'JSON' in alasan[0])

    def test_json_rusak_lalu_baik(self):
        obj, _ = t.tulis_post(OtakTiruan('maaf, ini dia', '```json\n%s\n```' % json.dumps(self.BAIK)), {}, LINK)
        self.assertEqual(obj['topik'], 'Fashion Threads')

    def test_nimbrung_lengan_harus_sesuai_penyeimbang(self):
        salah = {'ikut': True, 'alasan': 'x', 'permintaan': False, 'kutipan_permintaan': '', 'produk_id': 1,
                 'lengan': 'B', 'teks': 'yg ga bau besi ada nih, 39 rb rating 4,9 {LINK}'}
        benar = dict(salah, lengan='C', produk_id=None, teks='yg stainless biasanya ga bau besi, cek bahannya dulu')
        o = OtakTiruan(salah, benar)
        obj, alasan = t.tulis_nimbrung(o, {}, 'rekomendasi tumblr', {1}, lambda p, pr: 'C', lambda pid, l: LINK)
        self.assertEqual((obj['lengan'], alasan), ('C', []))
        self.assertIn('lengan harus C', o.pesan[1])

    def test_link_harus_sendirian_di_baris_terakhir(self):
        # pemilik 12 Nov: "kasih solusi pake link dan harus rapi"
        dasar = {'ikut': True, 'alasan': 'x', 'permintaan': False, 'kutipan_permintaan': '', 'produk_id': 1, 'lengan': 'B'}
        berantakan = dict(dasar, teks='yg ga bau besi ada nih, 39 rb rating 4,9 {LINK}')
        rapi = dict(dasar, teks='bau besi biasanya dari tutupnya, cek yg dalemnya stainless semua\ncontoh yg tutupnya ikut stainless\n{LINK}')
        o = OtakTiruan(berantakan, rapi)
        obj, alasan = t.tulis_nimbrung(o, {}, 'tumblr bau besi', {1}, lambda p, pr: 'B', lambda pid, l: LINK)
        self.assertEqual((obj['teks'], alasan), (rapi['teks'], []))
        self.assertIn('{LINK} harus sendirian di baris terakhir', o.pesan[1])

    def test_balasan_berlink_tanpa_spesifikasi_jualan(self):
        # pemilik 12 Nov: "ga usah kasih spesifikasi, kalau kasih link itu sama aja jualan produk bukan solusi"
        dasar = {'ikut': True, 'alasan': 'x', 'permintaan': False, 'kutipan_permintaan': '', 'produk_id': 1, 'lengan': 'B'}
        jualan = dict(dasar, teks='gerah biasanya dari bahannya\nini 43 rb, rating 4,9, udah 10 rb terjual\n{LINK}')
        solusi = dict(dasar, teks='gerah biasanya dari bahan polyester, cari yg katun\ncontoh yg katun dan karetnya keliling\n{LINK}')
        o = OtakTiruan(jualan, solusi)
        obj, alasan = t.tulis_nimbrung(o, {}, 'sprei gerah', {1}, lambda p, pr: 'B', lambda pid, l: LINK)
        self.assertEqual((obj['teks'], alasan), (solusi['teks'], []))
        self.assertIn('tidak boleh berisi harga/rating/terjual', o.pesan[1])
        for kata in ('masukin keranjang dulu aja', 'worth it sih', 'lagi diskon', 'rp 45.000', '4,9/5'):
            self.assertTrue(t.POLA_SPEK.search(kata), kata)
        for kata in ('ukuran 120x200 ada', 'kasurnya nomor berapa', 'bahannya katun adem'):
            self.assertFalse(t.POLA_SPEK.search(kata), kata)

    def test_nimbrung_a_butuh_permintaan_sah(self):
        o = {'permintaan': True, 'kutipan_permintaan': 'ada rekomendasi tumblr ga'}
        self.assertTrue(t.permintaan_sah(o, 'Ada rekomendasi tumblr ga yg murce'))
        self.assertFalse(t.permintaan_sah({'permintaan': True, 'kutipan_permintaan': 'zzz'}, 'capek bgt hari ini'))
        self.assertFalse(t.permintaan_sah({'permintaan': False}, 'rekomendasi tumblr'))

    def test_nimbrung_menolak_tidak_diperiksa(self):
        obj, alasan = t.tulis_nimbrung(OtakTiruan({'ikut': False, 'alasan': 'curhat berat'}), {}, '', set(),
                                       lambda p, pr: 'C', lambda pid, l: LINK)
        self.assertFalse(obj['ikut'])

    def test_balas_tanya_ai_wajib_jujur(self):
        kom = {'k1': 'ini bot ya kak?', 'k2': 'cantik bgt 😍'}
        bohong = [{'id': 'k1', 'balas': True, 'teks': 'haha bukan bot kok'}, {'id': 'k2', 'balas': False}]
        diam = [{'id': 'k1', 'balas': False, 'alasan': 'ditanya bot: tidak dijawab'}, {'id': 'k2', 'balas': False, 'alasan': 'pujian'}]
        o = OtakTiruan(bohong, diam)
        obj, alasan = t.tulis_balas(o, {}, kom, LINK)
        self.assertEqual(alasan, [])
        self.assertEqual([x['balas'] for x in obj], [False, False])          # 10 Nov malam: ditanya bot/AI -> diam
        self.assertIn('jangan dibalas', o.pesan[1])                           # menjawab (apalagi menyangkal) ditolak

    def test_balas_lewati_tanya_ai_ditolak(self):
        # pemilik 10 Nov malam: ditanya AI/bot/admin -> mesin DIAM (balas=false itu benar; membalas itu yang salah)
        self.assertEqual(t.periksa_balasan({'id': 'k1', 'balas': False, 'teks': '', 'pakai_link': False}, 'ini AI?', LINK), [])
        a = t.periksa_balasan({'id': 'k1', 'balas': True, 'teks': 'iya dibantu ai', 'pakai_link': False}, 'ini AI?', LINK)
        self.assertIn('jangan dibalas', a[0])


class UjiTandaTanyaLab(unittest.TestCase):
    """Pemilik 13 Nov (post tumbler): kalimat tanya di post/balasan lab harus bertanda tanya, di baris mana pun."""

    def test_post_nimbrung_balas(self):
        p = t.urai_post({'teks': 'tumbler masih bau apek, itu salahnya di mana sih\nkalian tim yg mana', 'topik': 'Rumah Tangga',
                         'balasan_link': ''}, tanpa_link=True)
        self.assertEqual(p['teks'], 'tumbler masih bau apek, itu salahnya di mana sih?\nkalian tim yg mana?')
        n = t.urai_nimbrung({'ikut': True, 'lengan': 'A', 'produk_id': 3, 'teks': 'buat kos apa buat rumah\n{LINK}'})
        self.assertEqual(n['teks'], 'buat kos apa buat rumah\n{LINK}')          # "rumah" bukan kata tanya: tidak diubah
        b = t.urai_balas([{'id': 'k1', 'balas': True, 'teks': 'ukuran kasurnya berapa'}])
        self.assertEqual(b[0]['teks'], 'ukuran kasurnya berapa?')


class UjiRubrikSekar(unittest.TestCase):
    """Pemilik 13 Nov: post utama lab mengikuti cara jualan Sekar (tanya warga tanpa link; rubrik kurator berlabel affiliate)."""

    def test_tanya_warga_tanpa_link_dan_tanpa_barang(self):
        jualan = {'teks': 'sprei 43 ribuan karet keliling, ada yg udah beli?', 'topik': 'Rumah', 'balasan_link': ''}
        tanya = {'teks': 'sprei kalian karet keliling apa karet sudut? yg sudut tiap pagi lepas satu, capek masangnya', 'topik': 'Rumah',
                 'balasan_link': ''}
        o = OtakTiruan(jualan, tanya)
        obj, alasan = t.tulis_post(o, {'rubrik': 'tanya_warga', 'tema_masalah': {'kategori': 'rumah'}}, None)
        self.assertEqual((obj['teks'], obj['balasan_link'], alasan), (tanya['teks'], '', []))
        self.assertIn('tanya_warga tidak boleh menawarkan barang/harga', o.pesan[1])

    def test_tanya_pendek_maks_190_karakter(self):
        panjang = {'teks': 'bangun tidur sprei udah LEPAS dua sudut dan ngumpul di tengah, jadinya semaleman tidur langsung di atas '
                           'kasur yang keringetan. udah coba diselipin, udah coba dijepit, besok paginya lepas lagi. kalian '
                           'pake cara apa biar sprei ga lepas?', 'topik': 'Rumah Tangga', 'balasan_link': ''}
        pendek = {'teks': 'sprei lepas tiap pagi itu bikin kesel. karet kendor, kasur ketebelan, tidur muter\nkalian nyerahnya di mana?',
                  'topik': 'Rumah Tangga', 'balasan_link': ''}
        o = OtakTiruan(panjang, pendek)
        obj, alasan = t.tulis_post(o, {'rubrik': 'tanya_pendek', 'tema_masalah': {'kategori': 'rumah'}}, None)
        self.assertEqual((obj['teks'], obj['balasan_link'], alasan), (pendek['teks'], '', []))
        self.assertIn('tanya_pendek maksimal 190 karakter', o.pesan[1])

    def test_rubrik_berlink_wajib_label_affiliate_dan_tanpa_kata_lapak(self):
        dasar = {'teks': 'cek dulu sebelum beli sprei: karetnya keliling, tapi bahannya ga ditulis di judul. kalian biasanya cek apa dulu?',
                 'topik': 'Rumah'}
        tanpa_label = dict(dasar, balasan_link='ini yg aku cek tadi')
        lapak = dict(dasar, teks='racun sprei hari ini, langsung checkout aja', balasan_link='ini yg aku cek, link affiliate ya')
        benar = dict(dasar, balasan_link='ini yg aku cek tadi, link affiliate ya')
        o = OtakTiruan(tanpa_label, lapak)
        obj, alasan = t.tulis_post(o, {'rubrik': 'cek_dulu', 'produk': {}}, LINK)
        self.assertIsNone(obj)
        self.assertIn('link affiliate', o.pesan[1])
        self.assertTrue(any('kosakata lapak' in x for x in alasan))
        obj, alasan = t.tulis_post(OtakTiruan(benar), {'rubrik': 'cek_dulu', 'produk': {}}, LINK)
        self.assertEqual(alasan, [])
        self.assertTrue(obj['balasan_link'].endswith('{LINK}'))


class UjiTim(unittest.TestCase):
    """Pemilik 11 Nov: penilaian mesin nicho diterapkan juga di lab -> Gemini ikut menulis, juri Argon MEMILIH (tanpa gerbang)."""
    C = {'ikut': True, 'alasan': 'x', 'permintaan': False, 'kutipan_permintaan': '', 'produk_id': None, 'lengan': 'C',
         'teks': 'yg stainless biasanya ga bau besi, cek bahannya dulu'}
    G = dict(C, teks='coba cium dulu tutupnya, yg karetnya tebel biasanya ga nyimpen bau')

    def tim(self, utama, tambahan, juri):
        utama.tim = {'penulis': [('vertex', tambahan)], 'juri': juri}
        return utama

    def nimbrung(self, o):
        return t.tulis_nimbrung(o, {'ts': {'teks': 'rekomendasi tumblr yg ga bau besi dong'}}, 'rekomendasi tumblr', {1},
                                lambda p, pr: 'C', lambda pid, l: LINK)

    def juri(self, *peluang_arousal):
        return OtakTiruan([{'id': 'D%d' % i, 'peluang': p, 'arousal': a, 'tebak_ai': 9} for i, (p, a) in
                           enumerate(peluang_arousal, 1)])

    def test_juri_memilih_peluang_plus_arousal_tertinggi(self):
        import random
        juri = self.juri((6, 3), (6, 3))
        with mock.patch('alat.juri.susun', side_effect=lambda draf, *a, **k: (
                'pesan', {'D%d' % (i + 1): ('draf', i) for i in range(len(draf))})):
            juri.jawaban = [[{'id': 'D1', 'peluang': 6, 'arousal': 3, 'tebak_ai': 9},
                             {'id': 'D2', 'peluang': 5, 'arousal': 7, 'tebak_ai': 9}]]
            obj, alasan = self.nimbrung(self.tim(OtakTiruan(self.C), OtakTiruan(self.G), juri))
        self.assertEqual((obj['penulis'], obj['teks'], alasan), ('vertex', self.G['teks'], []))   # 12 > 9; AI 9 tidak menggerbang
        self.assertEqual([x['penulis'] for x in obj['juri']], ['claude2', 'vertex'])

    def test_penulis_utama_menolak_ikut_juri_tidak_dipanggil(self):
        juri = OtakTiruan()
        obj, _ = self.nimbrung(self.tim(OtakTiruan(dict(self.C, ikut=False, alasan='utas duka', teks='')),
                                        OtakTiruan(self.G), juri))
        self.assertFalse(obj['ikut'])
        self.assertEqual(juri.pesan, [])

    def test_juri_gagal_atau_calon_tunggal_pakai_penulis_utama(self):
        obj, _ = self.nimbrung(self.tim(OtakTiruan(self.C), OtakTiruan(self.G), OtakTiruan('bukan json')))
        self.assertEqual((obj['penulis'], obj['juri']), ('claude2', None))
        buruk = dict(self.G, teks='cek https://shopee.co.id/x-i.1.2')
        juri = OtakTiruan()
        obj, _ = self.nimbrung(self.tim(OtakTiruan(self.C), OtakTiruan(buruk, buruk), juri))   # pemeriksa menolak Gemini 2x
        self.assertEqual((obj['penulis'], juri.pesan), ('claude2', []))

    def test_penulis_utama_gagal_calon_lain_dipakai(self):
        from alat.otak import OtakGagal

        class Mati:
            def tanya(self, *a, **k):
                raise OtakGagal('limit', fatal=True, jalur='claude2')
        obj, _ = self.nimbrung(self.tim(Mati(), OtakTiruan(self.G), OtakTiruan()))
        self.assertEqual(obj['penulis'], 'vertex')
        with self.assertRaises(OtakGagal):
            self.nimbrung(self.tim(Mati(), Mati(), OtakTiruan()))

    def test_tanpa_tim_persis_seperti_dulu(self):
        obj, _ = self.nimbrung(OtakTiruan(self.C))
        self.assertNotIn('penulis', obj)


if __name__ == '__main__':
    unittest.main()
