import io
import json
import os
import subprocess
import unittest
import urllib.error

from alat import db
from alat.otak import (ClaudeCLI, ClaudeCLI2, CodexCLI, Otak, OtakGagal, TokenPerintah, VertexGemini, ambil_json,
                       pencatat_biaya)


def jalankan_tiruan(kode=0, keluar='', galat='', tulis=None, lempar=None, langganan='pro'):
    dipanggil = {}

    def jalankan(perintah, masukan, cwd, batas):
        if perintah[1:3] == ['auth', 'status']:      # pagar biaya ClaudeCLI
            dipanggil['cek_langganan'] = dipanggil.get('cek_langganan', 0) + 1
            return 0, json.dumps({'loggedIn': True, 'authMethod': 'claude.ai', 'subscriptionType': langganan}), ''
        dipanggil.update(perintah=perintah, masukan=masukan)
        if lempar:
            raise lempar
        if tulis is not None:                       # codex: tulis berkas -o
            with open(perintah[perintah.index('-o') + 1], 'w', encoding='utf-8') as f:
                f.write(tulis)
        return kode, keluar, galat
    return jalankan, dipanggil


class UjiClaudeCLI(unittest.TestCase):
    def test_berhasil_tanpa_alat_tanpa_sesi(self):
        j, d = jalankan_tiruan(keluar=json.dumps({'result': 'halo', 'subtype': 'success',
                                                  'usage': {'input_tokens': 10, 'output_tokens': 2}}))
        h = ClaudeCLI(program='claude', jalankan=j).tanya('SISTEM', 'PESAN')
        self.assertEqual(h['teks'], 'halo')
        self.assertEqual(h['token_keluar'], 2)
        p = d['perintah']
        for wajib in ('-p', '--no-session-persistence', '--strict-mcp-config'):
            self.assertIn(wajib, p)
        self.assertEqual(p[p.index('--tools') + 1], '')
        self.assertEqual(d['masukan'], 'PESAN')

    def test_limit_fatal(self):
        j, _ = jalankan_tiruan(kode=1, keluar=json.dumps({'result': "You've hit your limit · resets 5pm",
                                                          'is_error': True}))
        with self.assertRaises(OtakGagal) as c:
            ClaudeCLI(program='claude', jalankan=j).tanya('s', 'p')
        self.assertTrue(c.exception.fatal)

    def test_timeout_tidak_fatal(self):
        j, _ = jalankan_tiruan(lempar=subprocess.TimeoutExpired('claude', 1))
        with self.assertRaises(OtakGagal) as c:
            ClaudeCLI(program='claude', jalankan=j).tanya('s', 'p')
        self.assertFalse(c.exception.fatal)

    def test_akun_kedua(self):
        j, d = jalankan_tiruan(keluar=json.dumps({'result': 'ok', 'subtype': 'success', 'total_cost_usd': 0.02,
                                                  'modelUsage': {'claude-opus-5-5': {}}}))
        h = ClaudeCLI2(program='/usr/local/bin/claude2', jalankan=j).tanya('s', 'p')
        self.assertEqual(d['perintah'][0], '/usr/local/bin/claude2')
        self.assertEqual((h['jalur'], h['model'], h['usd_setara']), ('claude2', 'claude-opus-5-5', 0.02))
        j, _ = jalankan_tiruan(kode=1, keluar=json.dumps({'result': 'Not logged in · Please run /login',
                                                          'is_error': True}))
        with self.assertRaises(OtakGagal) as c:
            ClaudeCLI2(program='claude2', jalankan=j).tanya('s', 'p')
        self.assertTrue(c.exception.fatal)                          # akun 2 belum login -> pindah ke cadangan
        self.assertTrue(str(c.exception).startswith('claude2: '))

    def test_limit_model_pindah_ke_opus_lalu_langsung_opus_selama_rehat(self):
        # 16 Nov 21.30: evaluasi malam gagal "You've reached your Fable limit. Switch to another model" (pemilik: fallback opus)
        import tempfile
        from unittest import mock
        from alat import otak
        dipanggil = []
        limit = json.dumps({'result': "You've reached your Fable limit. Switch to another model, or manage usage credits",
                            'is_error': True})

        def j(perintah, masukan, cwd, batas):
            if perintah[1:3] == ['auth', 'status']:
                return 0, json.dumps({'loggedIn': True, 'authMethod': 'claude.ai', 'subscriptionType': 'max'}), ''
            model = perintah[perintah.index('--model') + 1] if '--model' in perintah else None
            dipanggil.append(model)
            if model is None:
                return 1, limit, ''
            return 0, json.dumps({'result': 'ok', 'subtype': 'success', 'modelUsage': {model: {}}}), ''
        berkas = os.path.join(tempfile.mkdtemp(), 'rehat.json')
        with mock.patch.object(otak, 'JALUR_REHAT', berkas), mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('NICHO_CLAUDE2_MODEL_CADANGAN', None)
            h = ClaudeCLI2(program='claude2', jalankan=j).tanya('s', 'p')
            self.assertEqual((h['teks'], h['model'], dipanggil), ('ok', 'claude-opus-5-5', [None, 'claude-opus-5-5']))
            self.assertIn('model bawaan -> claude-opus-5-5', h['pindah'][0])
            self.assertIsNotNone(otak.sedang_rehat('claude2:model-bawaan'))
            self.assertIsNone(otak.sedang_rehat('claude2'))             # akunnya sendiri tidak diistirahatkan
            ClaudeCLI2(program='claude2', jalankan=j).tanya('s', 'p')
            self.assertEqual(dipanggil[-1], 'claude-opus-5-5')          # selama rehat: langsung Opus
            self.assertEqual(len(dipanggil), 3)

    def test_limit_model_tanpa_cadangan_tetap_fatal(self):
        from unittest import mock
        j, _ = jalankan_tiruan(kode=1, keluar=json.dumps({'result': "You've reached your Fable limit. Switch to another model",
                                                          'is_error': True}))
        with mock.patch.dict(os.environ, {'NICHO_CLAUDE2_MODEL_CADANGAN': ''}):
            with self.assertRaises(OtakGagal) as c:
                ClaudeCLI2(program='claude2', jalankan=j).tanya('s', 'p')
        self.assertTrue(c.exception.fatal)                              # Otak pindah ke jalur berikut (vertex)

    def test_max20x_ultra_dikenali_dari_config(self):
        # 7 Nov: akun purmonda Max 20x (tampil "Ultra") -> auth status subscriptionType kosong
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            cfg = os.path.join(t, '.claude.json')
            with open(cfg, 'w', encoding='utf-8') as f:
                json.dump({'oauthAccount': {'organizationType': 'claude_max', 'planDisplayName': 'Ultra'}}, f)
            j, d = jalankan_tiruan(keluar=json.dumps({'result': 'ok', 'subtype': 'success'}), langganan=None)
            o = ClaudeCLI2(program='claude2', jalankan=j, cek_langganan=True, berkas_config=cfg)
            self.assertEqual(o.tanya('s', 'p')['teks'], 'ok')
            self.assertEqual(o.langganan('claude2'), 'max')

    def test_akun_tanpa_langganan_dilewati(self):
        j, d = jalankan_tiruan(keluar=json.dumps({'result': 'ok', 'subtype': 'success'}), langganan=None)
        o = ClaudeCLI2(program='claude2', jalankan=j, cek_langganan=True, berkas_config='/tidak/ada/.claude.json')
        with self.assertRaises(OtakGagal) as c:
            o.tanya('s', 'p')
        self.assertTrue(c.exception.fatal)
        self.assertIn('bukan langganan', str(c.exception))
        self.assertNotIn('perintah', d)                             # model tidak dipanggil sama sekali
        with self.assertRaises(OtakGagal):
            o.tanya('s', 'p')
        self.assertEqual(d['cek_langganan'], 1)                     # status dicek sekali saja
        h = ClaudeCLI2(program='claude2', jalankan=j, cek_langganan=False).tanya('s', 'p')   # izin sadar
        self.assertEqual(h['teks'], 'ok')


class UjiCodexCLI(unittest.TestCase):
    def test_jawaban_dari_berkas_o_dan_token(self):
        j, d = jalankan_tiruan(tulis='siap\n', galat='codex\nsiap\ntokens used\n5,692\n')
        h = CodexCLI(program='codex', jalankan=j).tanya('ATURAN', 'TUGAS')
        self.assertEqual(h['teks'], 'siap')
        self.assertEqual(h['token_keluar'], 5692)
        p = d['perintah']
        self.assertEqual(p[p.index('-s') + 1], 'read-only')
        self.assertIn('--ephemeral', p)
        self.assertIn('ATURAN', d['masukan'])
        self.assertIn('TUGAS', d['masukan'])

    def test_pemakaian_dari_json(self):
        keluar = '\n'.join([json.dumps({'type': 'thread.started'}),
                            json.dumps({'type': 'turn.completed', 'usage': {'input_tokens': 1000, 'cached_input_tokens': 400,
                                                                            'output_tokens': 50,
                                                                            'reasoning_output_tokens': 20}})])
        j, d = jalankan_tiruan(tulis='ok', keluar=keluar)
        h = CodexCLI(program='codex', jalankan=j, effort='low').tanya('s', 'p')
        self.assertEqual((h['token_masuk'], h['token_cache'], h['token_keluar']), (600, 400, 70))
        self.assertIn('--json', d['perintah'])
        self.assertIn('model_reasoning_effort="low"', d['perintah'])

    def test_kosong_dan_limit(self):
        j, _ = jalankan_tiruan(kode=1, galat='ERROR: You have exceeded your usage limit')
        with self.assertRaises(OtakGagal) as c:
            CodexCLI(program='codex', jalankan=j).tanya('s', 'p')
        self.assertTrue(c.exception.fatal)


class Respons(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class UjiVertex(unittest.TestCase):
    def v(self, buka):
        return VertexGemini(project='nicho-uji', token=lambda: 'TOKEN', buka=buka)

    def test_url_global(self):
        self.assertIn('https://aiplatform.googleapis.com/v1/projects/nicho-uji/locations/global/', self.v(None).url())

    def test_berhasil(self):
        dikirim = {}

        def buka(req, timeout):
            dikirim['req'] = req
            return Respons(json.dumps({'candidates': [{'content': {'parts': [{'text': 'ok'}]}, 'finishReason': 'STOP'}],
                                       'usageMetadata': {'promptTokenCount': 5, 'candidatesTokenCount': 1}}).encode())
        h = self.v(buka).tanya('SIS', 'PES')
        self.assertEqual(h['teks'], 'ok')
        badan = json.loads(dikirim['req'].data)
        self.assertEqual(badan['systemInstruction']['parts'][0]['text'], 'SIS')
        self.assertEqual(dikirim['req'].headers['Authorization'], 'Bearer TOKEN')

    def test_429_fatal_dan_terpotong(self):
        def buka429(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 429, 'x', {}, io.BytesIO(b'RESOURCE_EXHAUSTED'))
        with self.assertRaises(OtakGagal) as c:
            self.v(buka429).tanya('s', 'p')
        self.assertTrue(c.exception.fatal)

        def potong(req, timeout):
            return Respons(json.dumps({'candidates': [{'content': {'parts': [{'text': 'sebag'}]},
                                                       'finishReason': 'MAX_TOKENS'}]}).encode())
        with self.assertRaises(OtakGagal):
            self.v(potong).tanya('s', 'p')

    def test_belum_diatur(self):
        lama = os.environ.pop('NICHO_VERTEX_PROJECT', None)
        try:
            self.assertFalse(VertexGemini(project=None, token=lambda: 't').siap()[0])
        finally:
            if lama:
                os.environ['NICHO_VERTEX_PROJECT'] = lama

    def test_token_disimpan(self):
        n = {'k': 0}

        class R:
            returncode, stdout, stderr = 0, 'tok-1\n', ''

        def jalankan(p):
            n['k'] += 1
            return R()
        t = TokenPerintah(perintah='gcloud auth print-access-token', jalankan=jalankan, jam=lambda: 0)
        self.assertEqual((t(), t()), ('tok-1', 'tok-1'))
        self.assertEqual(n['k'], 1)


class Jalur:
    def __init__(self, nama, hasil=None, galat=None):
        self.jalur, self.hasil, self.galat, self.n = nama, hasil, galat, 0

    def tanya(self, sistem, pesan):
        self.n += 1
        if self.galat:
            raise self.galat
        return dict(self.hasil, jalur=self.jalur)


class UjiOtak(unittest.TestCase):
    def test_pindah_hanya_saat_fatal(self):
        a = Jalur('claude', galat=OtakGagal('limit', fatal=True))
        b = Jalur('cadangan', hasil={'teks': 'ok', 'model': 'm', 'detik': 1})
        h = Otak([a, b]).tanya('s', 'p')
        self.assertEqual(h['jalur'], 'cadangan')
        self.assertIn('claude: limit', h['pindah'][0])

    def test_galat_biasa_tidak_pindah(self):
        a = Jalur('claude', galat=OtakGagal('timeout', fatal=False))
        b = Jalur('cadangan', hasil={'teks': 'ok'})
        with self.assertRaises(OtakGagal):
            Otak([a, b]).tanya('s', 'p')
        self.assertEqual(b.n, 0)

    def test_semua_gagal(self):
        with self.assertRaises(OtakGagal):
            Otak([Jalur('a', galat=OtakGagal('x', fatal=True))]).tanya('s', 'p')

    def test_catat_biaya(self):
        conn = db.buka(':memory:')
        b = Jalur('cadangan', hasil={'teks': 'ok', 'model': 'cadangan', 'detik': 2, 'token_keluar': 9})
        Otak([b], catat=pencatat_biaya(conn)).tanya('s', 'p', keperluan='uji')
        r = conn.execute('SELECT jalur, keperluan, token_keluar FROM biaya').fetchone()
        self.assertEqual(tuple(r), ('cadangan', 'uji', 9))

    def test_catat_biaya_dari_banyak_thread(self):
        # 7 Nov: 3 penulis paralel mencatat biaya -> "SQLite objects created in a thread ..." menggagalkan slot
        import concurrent.futures as cf
        conn = db.buka(':memory:')
        catat = pencatat_biaya(conn)
        with cf.ThreadPoolExecutor(max_workers=3) as ex:
            list(ex.map(lambda i: catat({'jalur': 'j%d' % i, 'model': 'm'}, 'penulis'), range(9)))
        self.assertEqual(conn.execute('SELECT COUNT(*) FROM biaya').fetchone()[0], 9)


class UjiAmbilJson(unittest.TestCase):
    def test_bentuk(self):
        self.assertEqual(ambil_json('```json\n[{"a": 1}]\n```'), [{'a': 1}])
        self.assertEqual(ambil_json('berikut hasilnya: {"x": "y"} selesai'), {'x': 'y'})
        with self.assertRaises(ValueError):
            ambil_json('tidak ada json')


class UjiCarbon(unittest.TestCase):
    def test_carbon_jalur_sendiri_model_carbon(self):
        from alat import juri, otak
        c = otak.JALUR['carbon'](project='p', token=lambda: 't')
        self.assertEqual((c.jalur, c.model), ('carbon', 'gemini-4-carbon'))
        self.assertIn('/models/gemini-4-carbon:generateContent', c.url())
        self.assertEqual(otak.JALUR['vertex'](project='p', token=lambda: 't').jalur, 'vertex')      # Argon tidak berubah
        self.assertNotEqual(juri.keluarga('carbon'), juri.keluarga('vertex'))


if __name__ == '__main__':
    unittest.main()


class UjiJalurMati(unittest.TestCase):
    def test_codex_dimatikan_pemilik_dilewati(self):
        # pemilik 17 Nov: "untuk codex jangan pakai dulu ya"
        from alat import otak
        self.assertIn('codex', otak.JALUR_MATI)
        a, b = Jalur('codex', hasil={'teks': 'jangan dipakai'}), Jalur('vertex', hasil={'teks': 'ok'})
        h = Otak([a, b]).tanya('s', 'p')
        self.assertEqual((h["jalur"], a.n), ("vertex", 0))
        self.assertIn('codex: dimatikan pemilik', h['pindah'][0])
        self.assertNotIn('codex', [j.jalur for j in otak.buat_otak('penulis').jalur])
        from alat import tulis
        self.assertEqual([n for n, _ in tulis.buat_daftar('claude2,codex,vertex|codex')], ['claude2', 'vertex|codex'])
        self.assertEqual([j.jalur for j in dict(tulis.buat_daftar('vertex|codex'))['vertex|codex'].jalur], ['vertex'])


class UjiRehat(unittest.TestCase):
    """Jalur yang kena limit diistirahatkan lintas proses (penjadwal) supaya tidak dicoba terus dan tidak menghalangi."""

    def setUp(self):
        import tempfile
        from alat import otak
        self.otak = otak
        self.asli = otak.JALUR_REHAT
        otak.JALUR_REHAT = os.path.join(tempfile.mkdtemp(), 'rehat.json')

    def tearDown(self):
        self.otak.JALUR_REHAT = self.asli

    def test_limit_diistirahatkan_lalu_dilewati(self):
        a = Jalur('cadangan', galat=OtakGagal('cadangan: You have hit your usage limit', fatal=True))
        b = Jalur('vertex', hasil={'teks': 'ok'})
        Otak([a, b]).tanya('s', 'p')
        self.assertTrue(self.otak.sedang_rehat('cadangan'))
        h = Otak([a, b]).tanya('s', 'p')                          # proses berikutnya: codex tidak dicoba
        self.assertEqual(a.n, 1)
        self.assertIn('sedang rehat', h['pindah'][0])

    def test_rehat_kedaluwarsa(self):
        self.otak.tandai_rehat('cadangan', 'limit', menit=1, kini=0)
        self.assertIsNone(self.otak.sedang_rehat('cadangan'))        # waktu sekarang jauh setelah detik 0 + 60

    def test_galat_fatal_bukan_limit_tidak_diistirahatkan(self):
        a = Jalur('cadangan', galat=OtakGagal('Codex CLI belum terpasang', fatal=True))
        with self.assertRaises(OtakGagal):
            Otak([a]).tanya('s', 'p')
        self.assertIsNone(self.otak.sedang_rehat('cadangan'))

    def test_waktu_habis_jadi_galat_fatal(self):
        import sys
        with self.assertRaises(OtakGagal) as c:
            self.otak._jalankan([sys.executable, '-c', 'import time; time.sleep(5)'], '', None, 1)
        self.assertTrue(c.exception.fatal)
        self.assertIn('waktu habis', str(c.exception))
