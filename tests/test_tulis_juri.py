import json
import random
import re
import unittest
from unittest import mock

from alat import catat, db, juri, kanon, tulis, waktu
from alat.otak import OtakGagal
from tests.test_catat import AWAL


class OtakTiruan:
    def __init__(self, teks, jalur='tiruan'):
        self.teks, self.pesan, self.jalur = teks, [], jalur

    def tanya(self, sistem, pesan, keperluan=''):
        self.pesan.append((sistem, pesan))
        teks = self.teks(pesan) if callable(self.teks) else self.teks
        return {'teks': teks, 'jalur': self.jalur, 'model': 'm', 'detik': 0}


def juri_per_teks(f):
    """Jawaban juri tiruan: skor = f(teks) untuk tiap id di pesan."""
    def jawab(pesan):
        bagian = pesan.split('## Teks yang dinilai', 1)[1]
        return json.dumps([dict(f(m.group(2).strip()), id=m.group(1)) for m in
                           re.finditer(r'id: (t\d+) · [^\n]*\n(.*?)(?=\n\n---\n\n|\Z)', bagian, re.S)])
    return jawab


def juri_seragam(skor):
    return juri_per_teks(lambda teks: skor)


SKOR_TINGGI = {'peluang': 8, 'cocok_konteks': 8, 'rt_lengkap': True, 'rt': 'utuh', 'pemicu_balasan': 7, 'tebak_ai': 3,
               'cringe': 2,
               'aman_diakui': True, 'alasan': 'x', 'saran': 'y'}
SKOR_RENDAH = dict(SKOR_TINGGI, peluang=3, saran='gong kurang konkret')
KINI = waktu.urai('2026-11-07T23:00:00+07:00')


def isi_radar(conn, baris):
    for url, akun, teks, terbit, diambil, suka, balas in baris:
        conn.execute('INSERT INTO radar (url, akun, teks, terbit, diambil, suka, balasan, sumber) '
                     'VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (url, akun, teks, terbit, diambil, suka, balas, 'chrome'))


class UjiGerbang(unittest.TestCase):
    def test_lolos_dan_gagal(self):
        self.assertTrue(juri.lolos(SKOR_TINGGI, 'post', True)[0])
        self.assertFalse(juri.lolos(dict(SKOR_TINGGI, peluang=5), 'post', True)[0])          # lantai mutlak 6
        ok, gagal = juri.lolos(SKOR_TINGGI, 'post', True, batas_palang=9)                    # kalah dari post nyata
        self.assertFalse(ok)
        self.assertIn('peluang 8<9', gagal[0])
        self.assertFalse(juri.lolos(dict(SKOR_TINGGI, cocok_konteks=6), 'post', True)[0])    # mirroring lemah
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, cocok_konteks=None), 'post', False)[0])
        self.assertFalse(juri.lolos(dict(SKOR_TINGGI, rt_lengkap=False), 'post', True)[0])   # post awal wajib lengkap
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, rt_lengkap=False), 'nimbrung', True)[0])
        self.assertFalse(juri.lolos(dict(SKOR_TINGGI, tebak_ai=6), 'post', True)[0])
        self.assertFalse(juri.lolos(dict(SKOR_TINGGI, aman_diakui=False), 'post', True)[0])
        self.assertFalse(juri.lolos({}, 'nimbrung', False)[0])                                # juri diam = gagal
        ok, gagal = juri.lolos(dict(SKOR_TINGGI, cringe=6), 'post', True)                    # 8 Nov: cringe
        self.assertFalse(ok)
        self.assertIn('cringe 6>4', gagal[0])

    def test_palang_sepertiga_teratas(self):
        self.assertEqual(juri.palang([2, 4, 6, 8, 10, 1]), 6)
        self.assertIsNone(juri.palang([None]))

    def test_spearman(self):
        self.assertEqual(juri.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertEqual(juri.spearman([4, 3, 2, 1], [10, 20, 30, 40]), -1.0)
        self.assertIsNone(juri.spearman([1, 2, 3], [1, 2, 3]))                 # data terlalu sedikit
        self.assertIsNone(juri.spearman([5, 5, 5, 5], [1, 2, 3, 4]))           # juri seragam


class UjiJanji(unittest.TestCase):
    def test_post_janji_tawa_info_ditolak(self):
        for j in ('tawa', 'info'):
            ok, gagal = juri.lolos(dict(SKOR_TINGGI, janji=j), 'post', True)
            self.assertFalse(ok)
            self.assertIn('janji utama %s' % j, gagal[0])
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='validasi'), 'post', True)[0])
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='tawa'), 'nimbrung', True)[0])     # 10 Nov malam: balasan boleh
                                                                                            # bercanda mengikuti nada TS
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='validasi'), 'nimbrung', True)[0])
        # handover 10 Nov: balasan sedih/iba kalah; lingkup sempit kalah (post & balasan); post datar (arousal < 6) kalah
        self.assertFalse(juri.lolos(dict(SKOR_TINGGI, janji='haru'), 'nimbrung', True)[0])
        self.assertIn('lingkup sempit', juri.lolos(dict(SKOR_TINGGI, janji='validasi', lingkup='sempit'), 'nimbrung', True)[1][0])
        self.assertIn('lingkup sempit', juri.lolos(dict(SKOR_TINGGI, janji='validasi', lingkup='sempit'), 'post', True)[1][0])
        self.assertIn('arousal 4', juri.lolos(dict(SKOR_TINGGI, janji='validasi', arousal=4), 'post', True)[1][0])
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='gemas', arousal=4), 'post', True)[0])          # emosi pendorong
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='validasi', arousal=4), 'nimbrung', True)[0])   # arousal tak dipakai
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='validasi'), 'post', True)[0])                   # juri lama tanpa butir baru
        self.assertEqual(juri._rata([{'arousal': 8, 'lingkup': 'umum'}, {'arousal': 6, 'lingkup': 'sempit'}])['lingkup'], 'sempit')
        self.assertEqual(juri._rata([{'arousal': 8}, {}])['arousal'], 8)

    def test_mayoritas_hati_hati(self):
        self.assertEqual(juri._janji_mayoritas(['tawa', 'validasi']), 'tawa')              # seri -> pilih yang dilarang
        self.assertEqual(juri._janji_mayoritas(['validasi', 'validasi', 'tawa']), 'validasi')
        self.assertEqual(juri._janji_mayoritas(['Marah Bareng', None]), 'marah_bareng')
        self.assertIsNone(juri._janji_mayoritas([None]))

    def test_panel_memakai_label_janji_juri(self):
        draf = [{'teks': 'lucu doang', 'mode': 'post', 'konteks': 'K1', 'jalur': 'vertex'}]
        panel = [('claude2', OtakTiruan(juri_seragam(dict(SKOR_TINGGI, janji='tawa')), 'claude2')),
                 ('codex', OtakTiruan(juri_seragam(dict(SKOR_TINGGI, janji='validasi')), 'codex'))]
        h = juri.nilai_panel(panel, draf, konteks=[{'id': 'K1', 'teks': 'x'}])
        self.assertFalse(h['draf'][0]['lolos'])
        self.assertEqual(h['draf'][0]['skor']['janji'], 'tawa')


class UjiBatasPanjang(unittest.TestCase):
    """30 Des: draf 531-532 karakter lolos juri lalu ditolak saat dikirim; slot 28 Des 20.30 & 29 Des 13.00 hangus."""
    def test_post_lewat_batas_threads_ditolak_sebelum_juri(self):
        c = db.buka(':memory:')
        def draf(*a, **k): return [{'teks': 'a' * 501, 'mode': 'post', 'penulis': 'x'}, {'teks': 'b' * 500, 'mode': 'post', 'penulis': 'x'}], []
        dinilai = []
        def nilai(panel, d, *a, **k):
            dinilai.extend(x['teks'][0] for x in d); return {'draf': [dict(x, lolos=True, skor={}, gagal=[]) for x in d], 'juri': 'x', 'galat': [], 'curiga': [], 'otak': 'x'}
        with mock.patch.object(tulis, 'tulis_banyak', draf), mock.patch.object(tulis.juri, 'nilai_panel', nilai):
            h = tulis.siklus(c, 'uji', 's', lambda k: 'p', 'post', lambda d: None, [], [], [], [1], [1], 1)
        self.assertEqual(dinilai, ['b'])
        self.assertTrue(any('batas Threads' in g for d in h['semua'] for g in d.get('gagal') or []))


class UjiMengulang(unittest.TestCase):
    """Pemilik 12 Nov: "bukannya teks ini pernah dikirim?" (tips angka pencapaian CV terkirim 10 Nov dan 12 Nov)."""
    LAMA = ['tiap hari kerja pake ai, satu catatan: dia suka nambahin angka pencapaian yang gak pernah ada, cek lagi soalnya '
            'itu yang ditanya pas interview',
            'seek.com.au banyak bang, tantangan terberatnya cuma nahan diri biar gak ikutan jam tidur kangguru']

    def test_rangkaian_kata_atau_situs_yang_sama(self):
        baru = ('gue pernah minta ai ngerapihin cv, pulangnya ada angka pencapaian yang gue sendiri gak pernah ngerasa bikin. '
                'cek bagian itu dulu, soalnya itu yang ditanya pas interview')
        self.assertEqual(tulis.mengulang(baru, self.LAMA), 'soalnya itu yang ditanya')
        self.assertEqual(tulis.mengulang('yang kerjanya depan layar, coba buka seek.com.au terus ketik remote', self.LAMA), 'seek.com.au')
        self.assertIsNone(tulis.mengulang('interview ketiga minggu ini, yang ditanya malah hobi', self.LAMA))
        self.assertIsNone(tulis.mengulang('gaji numpang lewat tanggal 5', []))

    def test_pemeriksa_menerima_riwayat(self):
        o = OtakTiruan(json.dumps([{'id': 1, 'bentrok': True, 'alasan': 'ULANG: tips cek angka pencapaian CV'}]))
        h = kanon.cek(o, {'fakta': [{'fakta': 'f'}]}, [{'teks': 'ai suka ngarang pencapaian di cv, cek dulu'}], riwayat=self.LAMA)
        self.assertEqual(h, {0: 'ULANG: tips cek angka pencapaian CV'})
        self.assertIn('## Kiriman lama akun ini', o.pesan[0][1])
        self.assertIn('- seek.com.au banyak bang', o.pesan[0][1])


class UjiTemaPolitik(unittest.TestCase):
    def test_penanda_politik_aksi(self):
        for t in ('RUMAH SAKIT DITEMBAKIN GAS AIR MATA', 'wapres resign duluan', 'aparat masuk kampus ugm', 'yang demo emang besok ga kerja?',
                  '14 miliar pake APBN', 'video semalem belum ada yang di takedown'):
            self.assertTrue(tulis.bertema_politik(t), t)
        for t in ('gaji numpang lewat tanggal 5', 'mertua nginep seminggu', 'demografi pembeli sepatu', 'kerja lembur lagi', ''):
            self.assertFalse(tulis.bertema_politik(t), t)

    def test_tandai_draf_dari_teks_ts_atau_tren_sensitif(self):
        conn = db.buka(':memory:')
        d = [{'teks': 'gaji numpang lewat'}, {'teks': 'gibran resign duluan'}]
        tulis.tandai_politik(conn, d)
        self.assertEqual([x['politik'] for x in d], [False, True])
        tulis.tandai_politik(conn, d, ts_teks='video demo jogja semalam')                 # TS politik -> semua balasan politik
        self.assertEqual([x['politik'] for x in d], [True, True])

    def test_post_utama_hanya_dinilai_dari_teksnya_bukan_label_tren(self):
        # 21 Nov 20.36: draf UMP tanpa kata politik tertahan karena tren "Jurang UMP Jakarta vs daerah" berlabel sensitif
        conn = db.buka(':memory:')
        u = 'https://www.threads.com/@a/post/UMP'
        d = [{'teks': 'gaji daerah sekarang ngeri. UMP Jakarta 6,1 juta, Jogja masih 2,8 jutaan', 'tren': u},
             {'teks': 'menteri bilang jogja hidupnya murah', 'tren': u}]
        with mock.patch.object(tulis, 'url_politik', return_value={u}):
            tulis.tandai_politik(conn, d, ikut_tren=False)
            self.assertEqual([x['politik'] for x in d], [False, True])                # kata 'menteri' tetap politik
            tulis.tandai_politik(conn, d)                                              # balasan/kutipan: tren ikut
            self.assertEqual([x['politik'] for x in d], [True, True])


class UjiPenutupKalian(unittest.TestCase):
    """Handover Sekar 19 Nov: penutup "kalian...?" = ciri mesin (37% vs 7% pasar); >= 2 dari 9 post terakhir -> ditolak."""

    def test_penutup_dan_jenuh(self):
        self.assertTrue(tulis.penutup_kalian('ngelamar kerja itu mahal\nkalian paling kerasa di mana?'))
        self.assertFalse(tulis.penutup_kalian('kalian pernah?\nyang nangis ibunya, dari dapur'))
        conn = db.buka(':memory:')
        for n, t in enumerate(['a\nkalian gimana?', 'b\nyang nangis ibunya', 'c\nkalian pernah?']):
            conn.execute("INSERT INTO post (id, jenis, teks, terbit, status) VALUES (?, 'post', ?, ?, 'tayang')",
                         ('P%d' % n, t, '2026-11-1%dT13:00+07:00' % (n + 1)))
        conn.commit()
        self.assertTrue(tulis.kalian_jenuh(conn))
        self.assertFalse(tulis.kalian_jenuh(conn, n=2))
        self.assertFalse(tulis.GERBANG_KALIAN)          # 19 Nov sore: tidak lolos uji balik -> gerbang mati (diagnosis saja)


class UjiTandaTanya(unittest.TestCase):
    def test_penutup_tanya_diberi_tanda_tanya(self):
        t = tulis.beri_tanda_tanya
        self.assertEqual(t('ngitung 14 miliar pake gaji umr.\njujur kalian kalau dapet segitu, hal pertama yang dilunasin apa'),
                         'ngitung 14 miliar pake gaji umr.\njujur kalian kalau dapet segitu, hal pertama yang dilunasin apa?')
        self.assertTrue(t('yang masih bertahan, alasannya kenapa').endswith('kenapa?'))
        self.assertTrue(t('beneran ngaruh ga sih').endswith('ga sih?'))
        for tetap in ('udah ada tanda tanyanya kan?', 'capek, entah kenapa', 'aku sendiri ga tau harus gimana',
                      'gaji numpang lewat', 'terserah mau pilih yang mana', 'kerja dulu baru mikir apa 😭', '',
                      'barangnya udah nyebar ke mana-mana', 'aku lupa namanya apa'):
            self.assertEqual(t(tetap), tetap)

    def test_semua_baris_dan_partikel(self):
        # pemilik 13 Nov, post lab tumbler: baris 1 dan baris 3 kalimat tanya tanpa "?"
        asli = ('tumbler udah dicuci tiap hari tapi pas dibuka masih BAU apek, itu salahnya di mana sih\n'
                'ada yg bilang karet tutupnya harus dicopot tiap nyuci, ada yg bilang cukup dibiarin kebuka semaleman sampe kering\n'
                'kalian tim copot karet apa tim angin-anginin? yg beneran ngaruh yg mana')
        baris = tulis.beri_tanda_tanya(asli).split('\n')
        self.assertTrue(baris[0].endswith('di mana sih?'))
        self.assertTrue(baris[1].endswith('sampe kering'))
        self.assertTrue(baris[2].endswith('yg mana?'))
        self.assertEqual(tulis.beri_tanda_tanya('yang ini cocoknya buat siapa\n{LINK}'), 'yang ini cocoknya buat siapa?\n{LINK}')
        self.assertEqual(tulis.beri_tanda_tanya('enaknya gimana ya\nhttps://s.shopee.co.id/x?a=apa'),
                         'enaknya gimana ya?\nhttps://s.shopee.co.id/x?a=apa')

    def test_draf_penulis_lewat_perapi(self):
        o = OtakTiruan(json.dumps([{'teks': 'kalian bertahan karena apa'}]), 'vertex')
        self.assertEqual(tulis.tulis(o, 's', 'p')[0]['teks'], 'kalian bertahan karena apa?')


class UjiKanon(unittest.TestCase):
    def test_kanon_terisi_dari_post_terbit(self):
        k = kanon.muat()
        self.assertEqual(k['akun'], 'nicho.thori')
        self.assertTrue(all(f.get('sumber') for f in k['fakta']))
        t = kanon.teks(k)
        self.assertIn('Belum diputuskan pemilik', t)
        self.assertEqual(kanon.teks(None), '(belum ada kanon)')

    def test_cek_mengurai_jawaban(self):
        o = OtakTiruan('```json\n[{"id": 2, "bentrok": true, "alasan": "x"}, {"id": 9, "bentrok": true}, {"id": 1}]\n```')
        self.assertEqual(kanon.cek(o, {'fakta': [{'fakta': 'f'}]}, [{'teks': 'a'}, {'teks': 'b'}]), {1: 'x'})
        self.assertEqual(kanon.cek(o, None, [{'teks': 'a'}]), {})

    def test_cek_membawa_konteks_dan_menandai_klaim_fakta(self):
        # 12 Nov: pemeriksa juga menolak klaim perbuatan/peristiwa/tuduhan; ia perlu melihat post yang dibalas
        o = OtakTiruan(json.dumps([{'id': 1, 'bentrok': True, 'alasan': 'FAKTA: menebak pelaku'}, {'id': 2, 'bentrok': False}]))
        draf = [{'teks': 'jam segitu siapa coba', 'konteks': 'K2'}, {'teks': 'kalian gimana?'}]
        h = kanon.cek(o, {'fakta': [{'fakta': 'f'}]}, draf, [{'id': 'K1', 'teks': 'post lain'}, {'id': 'K2', 'teks': 'video cctv 4.25'}])
        self.assertEqual(h, {0: 'FAKTA: menebak pelaku'})
        self.assertIn('[K2] video cctv 4.25', o.pesan[0][1])
        self.assertNotIn('post lain', o.pesan[0][1])                 # hanya konteks yang dipakai draf
        self.assertIn('id: 1 · menanggapi K2', o.pesan[0][1])
        self.assertIn('Menuduh atau menebak pelaku', o.pesan[0][0])


class UjiJuri(unittest.TestCase):
    def test_susun_melihat_konteks_tapi_buta_penulis_dan_angka(self):
        pesan, peta = juri.susun(
            [{'teks': 'draf satu', 'mode': 'post', 'konteks': 'K1', 'penulis': 'claude/opus', 'alasan': 'rahasia'}],
            [{'teks': 'post nyata', 'mode': 'post', 'konteks': None, 'nyata': 777}],
            konteks=[{'id': 'K1', 'teks': 'obrolan asli', 'umur_menit': 5, 'suka': 10, 'balasan': 2}],
            contoh=[{'teks': 'contoh', 'angka': 'komentar · 4800 views · 3 suka'}], acak=random.Random(1))
        self.assertEqual(set(peta), {'t01', 't02'})
        for wajib in ('menunggangi: K1', 'obrolan asli', '4800 views'):
            self.assertIn(wajib, pesan)
        for rahasia in ('777', 'claude', 'opus', 'rahasia'):
            self.assertNotIn(rahasia, pesan)

    def test_nilai_palang_dan_rho_dari_post_nyata(self):
        nyata = [{'teks': 'n%d' % v, 'mode': 'post', 'nyata': v} for v in (40, 30, 20, 10)]
        o = OtakTiruan(juri_per_teks(lambda t: dict(SKOR_TINGGI, peluang=int(t[1:]) // 5 if t.startswith('n') else 9)))
        h = juri.nilai(o, [{'teks': 'draf', 'mode': 'post'}], nyata, acak=random.Random(3))
        self.assertEqual(h['rho'], 1.0)
        self.assertEqual(h['palang'], 6)                                   # [2, 4, 6, 8] -> persentil 2/3
        self.assertEqual(h['draf'][0]['skor']['peluang'], 9)

    def test_juri_tidak_melihat_profil_penulis_tapi_rt_utuh(self):
        profil = tulis.muat_profil()
        o = OtakTiruan('[]')
        juri.nilai(o, [{'teks': 'draf'}])
        sistem, pesan = o.pesan[0]
        for rahasia in (profil['akun'], profil['suara'], profil['niche']):
            self.assertNotIn(rahasia, sistem + pesan)
        self.assertIn('F. PEMETAAN TRAUMA', sistem)
        self.assertNotIn('{rt}', sistem)


class UjiPanelJuri(unittest.TestCase):
    def test_keluarga(self):
        self.assertEqual(juri.keluarga('claude2'), 'claude')
        self.assertEqual(juri.keluarga('codex'), 'codex')

    def test_juri_tidak_menilai_draf_model_sendiri(self):
        panel = [('claude2', OtakTiruan(juri_seragam(SKOR_TINGGI), 'claude2')),   # memuji semua
                 ('codex', OtakTiruan(juri_seragam(SKOR_RENDAH), 'codex'))]       # menjatuhkan semua
        draf = [{'teks': 'tulisan claude', 'jalur': 'claude'}, {'teks': 'tulisan codex', 'jalur': 'codex'}]
        a, b = juri.nilai_panel(panel, draf, acak=random.Random(1))['draf']
        self.assertFalse(a['lolos'])                    # draf claude hanya dinilai codex
        self.assertEqual(a['juri'], 'codex/m')
        self.assertTrue(b['lolos'])                     # draf codex hanya dinilai claude2
        self.assertEqual(b['juri'], 'claude2/m')

    def test_juri_utama_dipakai_sendirian_bila_boleh_menilai(self):
        # 11 Nov: Argon sendirian lebih bersih daripada rata-rata Claude+Argon. Ia juga boleh menilai draf Gemini (pemilik:
        # "gemini tetap tulis lah kan beda prompt"; uji silang: tidak menganakemaskan); Claude tetap tidak menilai dirinya.
        panel = [('vertex', OtakTiruan(juri_seragam(SKOR_RENDAH), 'vertex')),     # juri utama: menjatuhkan semua
                 ('claude2', OtakTiruan(juri_seragam(SKOR_TINGGI), 'claude2'))]   # memuji semua
        draf = [{'teks': 'tulisan claude', 'jalur': 'claude2'}, {'teks': 'tulisan codex', 'jalur': 'codex'},
                {'teks': 'tulisan gemini', 'jalur': 'vertex'}]
        with mock.patch.object(juri, 'muat_kalibrasi', return_value={}):
            a, b, c = juri.nilai_panel(panel, draf, acak=random.Random(1))['draf']
        self.assertEqual((a['juri'], a['lolos']), ('vertex/m', False))
        self.assertEqual((b['juri'], b['lolos']), ('vertex/m', False))            # bukan rata-rata dua juri
        self.assertEqual((c['juri'], c['lolos']), ('vertex/m', False))            # draf Gemini juga dinilai Argon
        with mock.patch.object(juri, 'muat_kalibrasi', return_value={}), mock.patch.object(juri, 'JURI_BOLEH_SEKELUARGA', ()):
            c = juri.nilai_panel(panel, draf, acak=random.Random(1))['draf'][2]
        self.assertEqual((c['juri'], c['lolos']), ('claude2/m', True))            # tanpa pengecualian: aturan K-20 lama
        with mock.patch.object(juri, 'muat_kalibrasi', return_value={}):
            h = juri.nilai_panel(panel[1:], draf[:1], acak=random.Random(1))
        d = h['draf'][0]                      # 17 Des: tanpa juri lain (Vertex habis anggaran) Claude menilai draf Claude, dengan catatan
        self.assertEqual(d['juri'], 'claude2/m')
        self.assertTrue(any('sekeluarga' in c for c in h['curiga']))

    def test_juri_terbalik_tidak_dipakai(self):
        nyata = [{'teks': 'n%d' % v, 'mode': 'post', 'nyata': v} for v in (40, 30, 20, 10)]
        benar = juri_per_teks(lambda t: dict(SKOR_TINGGI, peluang=int(t[1:]) // 5) if t.startswith('n') else SKOR_TINGGI)
        terbalik = juri_per_teks(lambda t: dict(SKOR_TINGGI, peluang=10 - int(t[1:]) // 5) if t.startswith('n')
                                 else dict(SKOR_TINGGI, peluang=10))
        h = juri.nilai_panel([('claude2', OtakTiruan(terbalik, 'claude2')), ('codex', OtakTiruan(benar, 'codex'))],
                             [{'teks': 'draf', 'jalur': 'vertex', 'mode': 'post'}], nyata)
        d = h['draf'][0]
        self.assertEqual(d['juri'], 'codex/m')
        self.assertEqual(d['skor']['peluang'], 8)
        self.assertEqual(d['palang'], 6)
        self.assertTrue(d['lolos'])
        self.assertTrue(any('terbalik' in c for c in h['curiga']))
        self.assertEqual([j['terbalik'] for j in h['juri']], [True, False])

    def test_rata_rata_dan_urutan_sama(self):
        o1 = OtakTiruan(juri_seragam(SKOR_TINGGI), 'claude2')
        o2 = OtakTiruan(juri_seragam(dict(SKOR_TINGGI, peluang=6, rt_lengkap=False)), 'codex')
        h = juri.nilai_panel([('a', o1), ('b', o2)], [{'teks': 'x', 'jalur': 'vertex', 'mode': 'post'}],
                             [{'teks': 'nyata', 'nyata': 5}], acak=random.Random(2))
        self.assertEqual(o1.pesan[0][1], o2.pesan[0][1])                  # kedua juri melihat urutan yang sama
        d = h['draf'][0]
        self.assertEqual(d['skor']['peluang'], 7.0)                       # (8 + 6) / 2
        self.assertTrue(d['skor']['rt_lengkap'])                          # 1 dari 2 juri = mayoritas (>= separuh)
        self.assertEqual(len(d['skor_juri']), 2)
        self.assertEqual(h['nyata'][0]['skor']['peluang'], 7.0)

    def test_juri_gagal_dilewati_semua_gagal_berhenti(self):
        rusak = OtakTiruan('bukan json', 'codex')
        h = juri.nilai_panel([('claude2', OtakTiruan(juri_seragam(SKOR_TINGGI), 'claude2')), ('codex', rusak)],
                             [{'teks': 'x', 'jalur': 'vertex'}])
        self.assertTrue(h['draf'][0]['lolos'])
        self.assertEqual(len(h['galat']), 1)
        with self.assertRaises(OtakGagal):
            juri.nilai_panel([('codex', rusak)], [{'teks': 'x', 'jalur': 'vertex'}])

    def test_tanpa_juri_lain_dinilai_sekeluarga_dengan_catatan(self):
        # 17 Des: Vertex habis anggaran -> hanya Claude; draf Claude tetap dinilai (bukan semua gugur), dengan catatan curiga
        h = juri.nilai_panel([('c', OtakTiruan(juri_seragam(SKOR_TINGGI), 'claude2'))], [{'teks': 'x', 'jalur': 'claude'}])
        self.assertTrue(h['draf'][0]['lolos'])
        self.assertTrue(any('sekeluarga' in c for c in h['curiga']))


class UjiPenulis(unittest.TestCase):
    def test_rt_utuh_tanpa_bagian_link(self):
        rt = tulis.potongan_rt()
        for wajib in ('A. GENERASI', 'B. 3 MODE', 'C. 9 PILAR', 'D. HIGH AROUSAL', 'E. 4 LAPISAN', 'F. PEMETAAN TRAUMA',
                      'ATURAN MUTLAK ANTI-SLOP'):
            self.assertIn(wajib, rt)
        self.assertNotIn('PENEMPATAN LINK SHOPEE', rt)
        self.assertNotIn('MODE 1', rt)

    def test_sistem_penulis_post_dan_nimbrung_terisi(self):
        for prompt, wajib in ((tulis.PROMPT_POST, 'harus LENGKAP'), (tulis.PROMPT_NIMBRUNG, 'SUDAH membaca TS')):
            s = tulis.sistem_penulis(tulis.muat_profil(), prompt=prompt)
            self.assertIn('nicho.thori', s)
            self.assertIn('F. PEMETAAN TRAUMA', s)
            self.assertIn(wajib, s)
            self.assertNotIn('{akun}', s)

    def test_tren_disaring(self):
        t = tulis.tren_sah([{'frasa': 'a', 'n_akun': 3, 'umur_hari': 2}, {'frasa': 'b', 'n_akun': 2, 'umur_hari': 1},
                            {'frasa': 'c', 'n_akun': 5, 'umur_hari': 4}])
        self.assertEqual([x['frasa'] for x in t], ['a'])

    def test_tanpa_pasar_dilarang_klaim(self):
        self.assertIn('JANGAN klaim', tulis.pesan_penulis(3, '09:30', [], []))

    def test_kritik_masuk_putaran_berikut(self):
        p = tulis.pesan_penulis(3, '09:30', [], [], kritik='- "x" -> peluang 3<6 · saran: gong kurang konkret')
        self.assertIn('DITOLAK juri', p)
        self.assertIn('gong kurang konkret', p)

    def test_penulis_gagal_fatal_digantikan_yang_hidup(self):
        # 5-6 Des: login claude2 habis -> draf per putaran terbelah dua dan slot 20:30 5 Des kosong
        class Mati:
            def tanya(self, *a, **k):
                raise OtakGagal('semua jalur gagal: claude2: Failed to authenticate', fatal=True, jalur='semua')
        hidup = OtakTiruan(json.dumps([{'teks': 'draf satu'}, {'teks': 'draf dua'}]), 'gemini')
        draf, galat = tulis.tulis_banyak([('claude2', Mati()), ('gemini', hidup)], 'sistem', 'pesan')
        self.assertEqual(len(draf), 4)
        self.assertEqual(len(hidup.pesan), 2)
        self.assertTrue(any('jatahnya ditulis gemini' in g for g in galat))

    def test_penulis_gagal_tidak_fatal_tidak_digantikan(self):
        # waktu habis (tidak fatal) tidak digandakan: pengganti hanya untuk login/limit/kuota
        class Lambat:
            def tanya(self, *a, **k):
                raise OtakGagal('Claude Code tidak menjawab dalam 900 dtk', jalur='claude2')
        hidup = OtakTiruan(json.dumps([{'teks': 'draf satu'}]), 'gemini')
        menolak = []
        draf, galat = tulis.tulis_banyak([('claude2', Lambat()), ('gemini', hidup)], 'sistem', 'pesan', menolak=menolak)
        self.assertEqual(len(draf), 1)
        self.assertEqual(len(hidup.pesan), 1)
        self.assertEqual(menolak, [])

    def test_penulis_menolak_tidak_jadi_pengganti(self):
        # penulis yang menolak menulis (TS di luar batas aman -> []) tidak dipakai menggantikan, tetap tercatat menolak
        class Mati:
            def tanya(self, *a, **k):
                raise OtakGagal('quota exceeded', fatal=True, jalur='claude2')
        tolak = OtakTiruan('[]', 'gemini')
        menolak = []
        draf, galat = tulis.tulis_banyak([('claude2', Mati()), ('gemini', tolak)], 'sistem', 'pesan', 'nimbrung', menolak)
        self.assertEqual((draf, menolak, len(tolak.pesan)), ([], ['gemini'], 1))

    def test_tulis_membuang_draf_berlink(self):
        o = OtakTiruan(json.dumps([{'teks': 'aman tanpa link', 'tunggangan': 'https://threads.com/x'},
                                   {'teks': 'cek https://s.shopee.co.id/x'}]), 'claude')
        d = tulis.tulis(o, 'sistem', 'pesan')
        self.assertEqual([x['teks'] for x in d], ['aman tanpa link'])
        self.assertEqual((d[0]['jalur'], d[0]['tren'], d[0]['mode']), ('claude', 'https://threads.com/x', 'post'))

    def test_gaya_dan_contoh_dari_data_awal(self):
        conn = db.buka(':memory:')
        with open(AWAL, encoding='utf-8') as f:
            catat.impor(conn, json.load(f))
        g = tulis.gaya_terbukti(conn)
        self.assertTrue(g)
        self.assertEqual([x['views'] for x in g], sorted([x['views'] for x in g], reverse=True))
        c = tulis.contoh_terbukti(g)
        self.assertEqual(set(c[0]), {'teks', 'angka'})                      # tanpa nama target/akun untuk juri
        self.assertIn('views', c[0]['angka'])

    def test_pasar_sekarang_urut_laju(self):
        conn = db.buka(':memory:')
        kini = waktu.urai('2026-11-07T20:00:00+07:00')
        isi_radar(conn, [('u1', 'orang1', 'pelan', '2026-11-07T18:00:00+07:00', '2026-11-07T19:00:00+07:00', 50, 5),
                         ('u1', 'orang1', 'pelan', '2026-11-07T18:00:00+07:00', '2026-11-07T19:50:00+07:00', 60, 5),
                         ('u2', 'orang2', 'ngebut', '2026-11-07T19:40:00+07:00', '2026-11-07T19:50:00+07:00', 40, 10),
                         ('u3', 'orang3', 'basi', '2026-11-07T14:00:00+07:00', '2026-11-07T19:50:00+07:00', 999, 99),
                         ('u4', 'nicho.thori', 'punyaku', '2026-11-07T19:30:00+07:00', '2026-11-07T19:50:00+07:00', 99, 9)])
        p = tulis.pasar_sekarang(conn, kini)
        self.assertEqual([x['url'] for x in p], ['u2', 'u1'])     # basi (>3 jam) & milik sendiri dibuang
        self.assertEqual(p[1]['suka'], 60)                         # snapshot terbaru per URL
        self.assertEqual(p[0]['laju'], round((40 + 30) / 20, 2))
        k, peta = tulis.konteks_pasar(p)
        self.assertEqual([x['id'] for x in k], ['K1', 'K2'])
        self.assertEqual(peta, {'u2': 'K1', 'u1': 'K2'})

    def test_kalibrasi_pasar_3_sampai_72_jam_merata(self):
        conn = db.buka(':memory:')
        baris = [('b%d' % i, 'orang', 'post %d' % i, '2026-11-07T1%d:00:00+07:00' % (i % 10), '2026-11-07T22:00+07:00',
                  i * 10, 0) for i in range(10)]                                    # 09.00–18.xx = 5–14 jam
        baris += [('segar', 'orang', 'segar', '2026-11-07T22:00:00+07:00', '2026-11-07T22:30+07:00', 500, 9),
                  ('lama', 'orang', 'lama', '2026-11-03T22:00:00+07:00', '2026-11-04T22:30+07:00', 500, 9),
                  ('aku', 'nicho.thori', 'aku', '2026-11-07T12:00:00+07:00', '2026-11-07T22:30+07:00', 500, 9)]
        isi_radar(conn, baris)
        k = tulis.kalibrasi_pasar(conn, KINI, n=4)
        self.assertEqual([x['nyata'] for x in k], [90, 60, 30, 0])                 # merata, terbaik s/d terburuk
        self.assertTrue(all(x['konteks'] is None and x['mode'] == 'post' for x in k))

    def test_kanon_dan_format_masuk_brief_penulis(self):
        for prompt in (tulis.PROMPT_POST, tulis.PROMPT_NIMBRUNG):
            s = tulis.sistem_penulis(tulis.muat_profil(), prompt=prompt)
            self.assertIn('Fakta yang sudah terbit', s)
            self.assertIn('laki-laki', s)
            self.assertNotIn('{kanon}', s)
        s = tulis.sistem_penulis(tulis.muat_profil())
        self.assertIn('warga, tolong selamati/semangati', s)                   # daftar format terverifikasi
        self.assertIn('JANGAN jadikan **tawa** atau **info**', s)
        self.assertNotIn('{format}', s)

    def test_pesan_penulis_menyamarkan_dan_menghitung_akun(self):
        pasar = [{'url': 'u%d' % i, 'akun': akun, 'teks': 't', 'umur_menit': 10, 'suka': 1, 'balasan': 0, 'laju': 0.1}
                 for i, akun in enumerate(['budi', 'sari', 'budi'])]
        p = tulis.pesan_penulis(2, '09:30', pasar, [])
        self.assertIn('akun a1', p)
        self.assertIn('akun a2', p)
        self.assertNotIn('budi', p)
        self.assertIn('3 post dari 2 akun berbeda', p)

    def test_buat_daftar_dengan_cadangan(self):
        d = tulis.buat_daftar('claude2|claude,codex|vertex,ngawur')
        self.assertEqual([n for n, _ in d], ['claude2|claude', 'codex|vertex'])
        self.assertEqual([j.jalur for j in d[0][1].jalur], ['claude2', 'claude'])


class UjiSiklus(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(':memory:')
        with open(AWAL, encoding='utf-8') as f:
            catat.impor(self.conn, json.load(f))
        isi_radar(self.conn, [('https://www.threads.com/@a/post/A', 'a', 'usia max 35 di loker',
                               '2026-11-07T22:40:00+07:00', '2026-11-07T22:50+07:00', 40, 12)])

    def test_slot_mengulang_bila_0_lolos_dan_tolak_tunggangan_palsu(self):
        penulis = OtakTiruan(json.dumps([{'teks': 'draf satu', 'tunggangan': 'https://www.threads.com/@a/post/A'},
                                         {'teks': 'draf ngarang', 'tunggangan': 'https://ngarang'}]), 'claude')
        giliran = {'n': 0}

        def jawab_juri(pesan):
            giliran['n'] += 1
            return juri_seragam(SKOR_RENDAH if giliran['n'] == 1 else SKOR_TINGGI)(pesan)
        o_juri = OtakTiruan(jawab_juri, 'codex')
        h = tulis.jalankan_slot(self.conn, '23:30', per_penulis=2, putaran=3, penulis=[('claude', penulis)],
                                panel=[('codex', o_juri)], sekarang=KINI)
        self.assertEqual(h['putaran'], 2)
        self.assertEqual([d['teks'] for d in h['lolos']], ['draf satu'])
        self.assertIn('DITOLAK juri', penulis.pesan[1][1])                       # putaran 2 membawa kritik juri
        self.assertIn('menunggangi: K1', o_juri.pesan[0][1])                     # juri melihat post yang ditunggangi
        self.assertIn('usia max 35 di loker', o_juri.pesan[0][1])
        self.assertNotIn('draf ngarang', o_juri.pesan[0][1])                     # tunggangan palsu tidak dinilai
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM draf').fetchone()[0], 4)

    def test_draf_bentrok_kanon_ditolak_sebelum_juri(self):
        penulis = OtakTiruan(json.dumps([
            {'teks': 'aman', 'tunggangan': 'https://www.threads.com/@a/post/A'},
            {'teks': 'sebagai istri aku', 'tunggangan': 'https://www.threads.com/@a/post/A'}]), 'claude')
        pemeriksa = OtakTiruan(json.dumps([{'id': 1, 'bentrok': False},
                                           {'id': 2, 'bentrok': True, 'alasan': 'kanon laki-laki'}]), 'claude2')
        o_juri = OtakTiruan(juri_seragam(SKOR_TINGGI), 'codex')
        h = tulis.jalankan_slot(self.conn, '23:30', per_penulis=2, putaran=1, penulis=[('claude', penulis)],
                                panel=[('codex', o_juri)], sekarang=KINI, pemeriksa=pemeriksa)
        self.assertEqual([d['teks'] for d in h['lolos']], ['aman'])
        self.assertIn('laki-laki', pemeriksa.pesan[0][1])                          # pemeriksa melihat kanon
        self.assertNotIn('laki-laki', o_juri.pesan[0][0] + o_juri.pesan[0][1])   # juri buta persona (K-39)
        self.assertNotIn('sebagai istri', o_juri.pesan[0][1])
        gagal = [d for d in h['semua'] if not d.get('lolos')]
        self.assertIn('bentrok kanon persona: kanon laki-laki', gagal[0]['gagal'])

    def test_pemeriksa_gagal_draf_tidak_lolos_tanpa_diperiksa(self):
        # 12 Nov: pemeriksa = gerbang fakta, dan usulan terkirim otomatis bila pemilik diam -> gagal periksa = tidak lolos
        class Rusak:
            def tanya(self, *a, **k):
                raise OtakGagal('limit', jalur='claude2')
        penulis = OtakTiruan(json.dumps([{'teks': 'aman', 'tunggangan': 'https://www.threads.com/@a/post/A'}]), 'claude')
        h = tulis.jalankan_slot(self.conn, '23:30', per_penulis=1, putaran=1, penulis=[('claude', penulis)],
                                panel=[('codex', OtakTiruan(juri_seragam(SKOR_TINGGI), 'codex'))], sekarang=KINI,
                                pemeriksa=Rusak())
        self.assertEqual(len(h['lolos']), 0)
        self.assertIn('pemeriksa fakta/kanon gagal', h['semua'][0]['gagal'][0])
        self.assertTrue(any('pemeriksa kanon' in g for g in h['galat']))

    def test_slot_kosong_setelah_putaran_habis(self):
        conn = db.buka(':memory:')
        penulis = OtakTiruan(json.dumps([{'teks': 'draf'}]), 'claude')
        h = tulis.jalankan_slot(conn, '20:00', per_penulis=1, putaran=2, penulis=[('claude', penulis)],
                                panel=[('codex', OtakTiruan(juri_seragam(SKOR_RENDAH), 'codex'))], sekarang=KINI)
        self.assertEqual(h['lolos'], [])
        self.assertEqual(len(penulis.pesan), 2)

    def test_nimbrung_baca_ts_komentar_terbukti_dan_kalibrasi(self):
        def item(url, akun, teks, suka, balas='', menit=30):
            return {'url': url, 'akun': akun, 'terbit': '2026-11-07T15:%02d:00.000Z' % menit, 'tag': None, 'teks': teks,
                    'angka': {'Like': str(suka), 'Reply': balas, 'Repost': '', 'Share': ''}}
        ts_url = 'https://www.threads.com/@ts/post/T'
        balasan = [item('/@k%d/post/R%d' % (i, i), 'k%d' % i, 'komentar %d' % i, 50 - i * 5) for i in range(8)]
        balasan += [item('/@ts/post/L', 'ts', 'lanjutan TS', 99), item('/@nicho.thori/post/M', 'nicho.thori', 'punyaku', 99)]

        def jalankan(mode, *arg):
            self.assertEqual((mode, arg), ('post', (ts_url,)))
            return {'halaman': [{'url': ts_url, 'teks_halaman': 'ok', 'kode_http': 200}],
                    'post': [{'url': ts_url, 'utama': item('/@ts/post/T', 'ts', 'job hugging itu nyata', 120, '30', 20),
                              'balasan': balasan}]}
        penulis = OtakTiruan(json.dumps([{'teks': 'balasan pas'}]), 'claude')
        o_juri = OtakTiruan(juri_per_teks(lambda t: dict(SKOR_TINGGI, peluang=int(t.split()[-1]) // 10)
                                          if t.startswith('komentar') else SKOR_TINGGI), 'codex')
        h = tulis.jalankan_nimbrung(self.conn, ts_url, per_penulis=1, putaran=1, penulis=[('claude', penulis)],
                                    panel=[('codex', o_juri)], jalankan=jalankan, sekarang=KINI)
        tulisan = penulis.pesan[0][1]
        self.assertIn('job hugging itu nyata', tulisan)
        self.assertIn('komentar 0', tulisan)                                  # 3 komentar teratas = contoh terbukti
        self.assertNotIn('komentar 3', tulisan)
        pesan_juri = o_juri.pesan[0][1]
        self.assertIn('membalas: K1', pesan_juri)
        self.assertIn('komentar terbukti: [50 suka] "komentar 0"', pesan_juri)
        self.assertIn('[sambungan penulisnya di kolom balasan: lanjutan TS]', tulisan)      # sambungan TS dibaca, tetapi bukan contoh komentar
        self.assertNotIn('"lanjutan TS"', tulisan + pesan_juri)
        for bukan in ('punyaku',):                                            # akun sendiri dibuang
            self.assertNotIn(bukan, tulisan + pesan_juri)
        self.assertEqual(h['kalibrasi'], 5)                                   # komentar 3..7 dinilai buta

        # 10 Nov: TS berfoto/bervideo DILIHAT dulu (potret -> model); yang terlihat ikut dibaca penulis & juri.
        # Bila tidak bisa dilihat, TS itu dilewati dan penulis tidak dipanggil sama sekali.
        def jalankan_media(mode, *arg):
            hm = jalankan(mode, *arg)
            hm['post'][0]['utama']['media'] = 'foto'
            return hm
        penulis2 = OtakTiruan(json.dumps([{'teks': 'balasan pas'}]), 'claude')
        with self.assertRaises(tulis.TsBermedia) as c:
            tulis.jalankan_nimbrung(self.conn, ts_url, per_penulis=1, putaran=1, penulis=[('claude', penulis2)],
                                    panel=[('codex', o_juri)], jalankan=jalankan_media, sekarang=KINI,
                                    lihat=lambda conn, url, ts: None)
        self.assertEqual((c.exception.media, penulis2.pesan), ('foto', []))
        hm = tulis.jalankan_nimbrung(self.conn, ts_url, per_penulis=1, putaran=1, penulis=[('claude', penulis2)],
                                     panel=[('codex', o_juri)], jalankan=jalankan_media, sekarang=KINI,
                                     lihat=lambda conn, url, ts: 'empat orang di atas sepeda statis, memakai masker oksigen')
        self.assertIn('masker oksigen', penulis2.pesan[0][1])                # penulis membaca yang terlihat
        self.assertIn('masker oksigen', o_juri.pesan[-1][1])                 # juri juga
        self.assertEqual(hm['ts']['teks_asli'], 'job hugging itu nyata')
        self.assertIn('dilihat mesin, tanpa suara', hm['ts']['teks'])
        self.assertEqual([d['teks'] for d in h['lolos']], ['balasan pas'])
        self.assertEqual(h['lolos'][0]['mode'], 'nimbrung')


if __name__ == '__main__':
    unittest.main()
