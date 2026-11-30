import json
import os
import tempfile
import unittest

from alat import juri, kalibrasi
from tests.test_tulis_juri import OtakTiruan, SKOR_TINGGI, juri_per_teks


def sampel(n=30):
    # rasio menurun: s0 paling menang, s29 paling kalah
    return [{'url': 'u%d' % i, 'akun': 'a%d' % (i % 5), 'teks': 'teks nomor %d' % i, 'rasio': 10 / (i + 1)} for i in range(n)]


class UjiKalibrasi(unittest.TestCase):
    def test_label_sepertiga(self):
        b = kalibrasi.beri_label(sampel(30))
        self.assertEqual(sum(y for _, y in b), 10)
        self.assertEqual(len(b), 20)
        self.assertIn('u0', [s['url'] for s, y in b if y])
        self.assertIn('u29', [s['url'] for s, y in b if not y])

    def test_auc(self):
        self.assertEqual(kalibrasi.auc([3, 4], [1, 2]), 1.0)
        self.assertEqual(kalibrasi.auc([1, 2], [3, 4]), 0.0)
        self.assertEqual(kalibrasi.auc([2], [2]), 0.5)
        self.assertIsNone(kalibrasi.auc([], [1]))

    def test_uji_ringkas_juri_sah_dan_ambang(self):
        d = tempfile.mkdtemp()
        js = os.path.join(d, 'sampel.json')
        with open(js, 'w', encoding='utf-8') as f:
            json.dump({'sampel': sampel(60)}, f)
        nomor = lambda t: int(t.split()[-1])
        bagus = OtakTiruan(juri_per_teks(lambda t: dict(SKOR_TINGGI, peluang=9 if nomor(t) < 20 else 4, janji='validasi')), 'claude2')
        acak = OtakTiruan(juri_per_teks(lambda t: dict(SKOR_TINGGI, peluang=5 + nomor(t) % 2, janji='validasi')), 'codex')
        kalibrasi.JALUR_SKOR = os.path.join(d, 'skor.json')
        h = kalibrasi.uji([('claude2', bagus), ('codex', acak)], n=40, jalur_sampel=js)
        r = kalibrasi.ringkas(h, jalur_hasil=os.path.join(d, 'hasil.json'))
        self.assertEqual(r['juri']['claude2']['auc'], 1.0)
        self.assertLess(r['juri']['codex']['auc'], kalibrasi.AUC_MIN)
        self.assertEqual(r['juri_sah'], ['claude2'])
        # 11 Nov: ambang per juri (Youden) lalu diselaraskan ke ambang gerbang 6. Juri ini memisahkan di >=5, jadi skornya
        # digeser +1: pemenang 9 -> 10, pecundang 4 -> 5; ambang janji dihitung dari skor selaras
        self.assertEqual(r['ambang_juri']['claude2']['peluang'], 5)
        self.assertEqual(r['ambang_janji']['validasi'], 10)
        self.assertEqual(r['gerbang_mati'], ['rt_lengkap'])                  # rt_lengkap sama di menang & kalah -> penanda saja
        self.assertEqual(r['uji_gerbang']['claude2']['janji_dilarang'], [0, 0])

    def test_selaraskan_skala_juri(self):
        kal = {'ambang_juri': {'claude2': {'peluang': 4, 'arousal': 4}, 'vertex': {'peluang': 7, 'arousal': 6}}}
        h = {'otak': {'jalur': 'claude2'}, 'palang': 5, 'draf': [{'skor': {'peluang': 5, 'arousal': 3, 'cringe': 2}}],
             'nyata': [{'skor': {'peluang': 9, 'arousal': None}}]}
        juri.selaraskan(h, kal)
        self.assertEqual((h['draf'][0]['skor'], h['nyata'][0]['skor']['peluang'], h['palang'], h['geser']),
                         ({'peluang': 7, 'arousal': 5, 'cringe': 2}, 10, 7, {'peluang': 2, 'arousal': 2}))
        v = {'otak': {'jalur': 'vertex'}, 'palang': None, 'draf': [{'skor': {'peluang': 7, 'arousal': 6}}], 'nyata': []}
        self.assertEqual(juri.selaraskan(v, kal)['draf'][0]['skor'], {'peluang': 6, 'arousal': 6})
        c = {'otak': {'jalur': 'codex'}, 'draf': [{'skor': {'peluang': 7}}], 'nyata': []}
        self.assertNotIn('geser', juri.selaraskan(c, kal))                  # juri tanpa data kalibrasi tidak digeser

    def test_gerbang_mati_dari_kalibrasi(self):
        s = dict(SKOR_TINGGI, janji='validasi', rt_lengkap=False)
        self.assertFalse(juri.lolos(s, 'post', True, kal={})[0])
        self.assertTrue(juri.lolos(s, 'post', True, kal={'gerbang_mati': ['rt_lengkap']})[0])

    def test_gerbang_memakai_kalibrasi(self):
        kal = {'auc_min': 0.65, 'ambang_janji': {'validasi': 8}, 'janji_tak_terukur': ['kepo']}
        self.assertFalse(juri.lolos(dict(SKOR_TINGGI, janji='validasi', peluang=7), 'post', True, kal=kal)[0])
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='validasi', peluang=8), 'post', True, kal=kal)[0])
        ok, g = juri.lolos(dict(SKOR_TINGGI, janji='kepo'), 'post', True, kal=kal)
        self.assertIn('tak terukur', g[0])
        self.assertTrue(juri.lolos(dict(SKOR_TINGGI, janji='kepo'), 'nimbrung', True, kal=kal)[0])

    def test_panel_membuang_juri_auc_rendah(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'kal.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'auc_min': 0.65, 'juri': {'codex': {'auc': 0.5}, 'claude2': {'auc': 0.8}}}, f)
        asli = juri.JALUR_KALIBRASI
        juri.JALUR_KALIBRASI = p
        try:
            draf = [{'teks': 'x', 'mode': 'post', 'konteks': 'K1', 'jalur': 'vertex'}]
            panel = [('claude2', OtakTiruan(juri_per_teks(lambda t: SKOR_TINGGI), 'claude2')),
                     ('codex', OtakTiruan(juri_per_teks(lambda t: dict(SKOR_TINGGI, peluang=2)), 'codex'))]
            h = juri.nilai_panel(panel, draf, konteks=[{'id': 'K1', 'teks': 'x'}])
        finally:
            juri.JALUR_KALIBRASI = asli
        self.assertTrue(h['draf'][0]['lolos'])                     # juri codex (AUC 0,5) tidak ikut menilai
        self.assertTrue(any('AUC uji niche' in c for c in h['curiga']))


if __name__ == '__main__':
    unittest.main()
