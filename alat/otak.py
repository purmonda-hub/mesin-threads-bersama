"""Otak mesin nicho: CLI langganan dulu, Vertex API sebagai cadangan.

Arahan pemilik 7 Nov 2026: "pake cli di VPS untuk claude dan codex nya dan agy ya seperti mesin proyek POV tapi
berdasarkan pengalaman limit agy cepat sekali limit jadi aku langsung pertimbangkan pake API vertex ... nanti
kubuatkan proyek terpisah agar aman". Pola PROYEK POV `alat/produksi/otak.py` (dibaca, tidak disalin).

Jalur (urutan per peran diatur env `NICHO_OTAK_<PERAN>`, mis. `NICHO_OTAK_PENULIS=claude,codex,vertex`):
- `claude` : Claude Code CLI `claude -p` (langganan), tanpa alat, tanpa sesi tersimpan, tanpa MCP/setelan proyek.
- `claude2`: sama, tetapi akun Claude ke-2 (pembungkus `claude2`, folder login `~/.claude-akun2`) untuk juri,
             pembaca pasar, dan tugas berat.
- `codex`  : Codex CLI `codex exec` (langganan), sandbox read-only, `--ephemeral`, jawaban dari `-o`.
- `vertex` : Gemini di Vertex AI (project GCP TERPISAH: `NICHO_VERTEX_PROJECT`, `NICHO_VERTEX_LOKASI` [global],
             `NICHO_VERTEX_MODEL` [gemini-4-argon]); token akses dari perintah `NICHO_VERTEX_TOKEN_CMD`
             (mis. `gcloud auth print-access-token`). Ditagih per token -> dicatat ke tabel `biaya`.
- `agy` sengaja tidak dipakai untuk teks (kuota cepat habis).
Pindah ke jalur berikut HANYA bila galat FATAL (limit/kuota, belum login, kunci salah, server penuh). Jawaban jelek
bukan alasan pindah. Semua jawaban = DATA yang diperiksa kode, bukan perintah.

  python -m alat.otak cek
  python -m alat.otak tanya --jalur codex "pertanyaan"
"""
import argparse
import base64
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request

from alat import anggaran

BATAS_DETIK = int(os.environ.get('NICHO_OTAK_BATAS', '900'))
FATAL = re.compile(r'usage limit|limit reached|rate.?limit|resets? (at|in)|hit your limit|overloaded|credit balance|'
                   r'reached your .{0,40}limit|switch to another model|usage credits|'
                   r'not logged in|please run /login|/login|invalid api key|authentication|unauthori[sz]ed|'
                   r'oauth|subscription|quota|exceeded|\b529\b|\b503\b|\b502\b|\b429\b', re.I)
# Mesin otomatis memakai akun 2 (`claude2`, Max 20x) + Vertex API; codex opsional. Akun 1 (`claude`) TIDAK dipakai
# mesin supaya limit sesi kerja pemilik tidak menghentikan mesin dan mesin tidak memakan kuota akun 1 (perintah
# pemilik 8 Nov). Jalur `claude` tetap terdaftar untuk pemakaian manual.
URUTAN_BAWAAN = {'penulis': 'claude2,vertex', 'juri': 'claude2,vertex', 'pasar': 'claude2,vertex', 'berat': 'claude2,vertex',
                 'umum': 'claude2,vertex'}
# Jalur yang DIMATIKAN pemilik: dilewati di mana pun (Otak, penulis, juri, pemeriksa), walau tercantum di env/konfig lama.
# Pemilik 17 Nov: "untuk codex jangan pakai dulu ya". Menyalakan lagi: NICHO_JALUR_MATI='' (kosong).
JALUR_MATI = frozenset(x.strip() for x in os.environ.get('NICHO_JALUR_MATI', 'codex').split(',') if x.strip())
# Jalur yang kena limit/kuota diistirahatkan sementara (lintas proses: penjadwal memanggil banyak proses terpisah).
JALUR_REHAT = os.environ.get('NICHO_REHAT', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                         'data', 'rehat_otak.json'))
REHAT_MENIT = int(os.environ.get('NICHO_REHAT_MENIT', '60'))
POLA_LIMIT = re.compile(r'usage limit|limit reached|rate.?limit|resets? (at|in)|hit your limit|quota|exceeded|'
                        r'reached your .{0,40}limit|switch to another model|'
                        r'credit balance|429|waktu habis', re.I)
_kunci_rehat = threading.Lock()
# Limit per MODEL (16 Nov 21.30: "You've reached your Fable limit. Switch to another model ..."): akunnya masih bisa dipakai
# dengan model lain, jadi CLI Claude pindah ke model cadangan dan hanya model bawaannya yang diistirahatkan.
POLA_LIMIT_MODEL = re.compile(r"reached your (?P<model>[\w .-]{1,30}?) limit|switch to another model", re.I)
MODEL_CADANGAN = {'claude': 'claude-opus-5-5', 'claude2': 'claude-opus-5-5'}


def _baca_rehat(jalur_berkas=None):
    try:
        with open(jalur_berkas or JALUR_REHAT, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def sedang_rehat(jalur, kini=None, jalur_berkas=None):
    """-> alasan (str) bila jalur sedang diistirahatkan, selain itu None."""
    d = _baca_rehat(jalur_berkas).get(jalur)
    if d and d.get('sampai', 0) > (time.time() if kini is None else kini):
        return d.get('alasan') or 'rehat'
    return None


def tandai_rehat(jalur, alasan, menit=None, kini=None, jalur_berkas=None):
    berkas = jalur_berkas or JALUR_REHAT
    with _kunci_rehat:
        d = _baca_rehat(berkas)
        d[jalur] = {'sampai': (time.time() if kini is None else kini) + 60 * (REHAT_MENIT if menit is None else menit),
                    'alasan': alasan[:160]}
        os.makedirs(os.path.dirname(berkas), exist_ok=True)
        tmp = berkas + '.tmp%d' % os.getpid()
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(d, f)
        os.replace(tmp, berkas)


class OtakGagal(Exception):
    def __init__(self, pesan, fatal=False, jalur=''):
        super().__init__(pesan)
        self.fatal, self.jalur = fatal, jalur


def _jalankan(perintah, masukan, cwd, batas):
    if os.environ.get('NICHO_UJI') and os.path.basename(str(perintah[0])).startswith(('claude', 'codex')):      # tes tidak pernah memanggil model sungguhan (25 Nov: satu tes ternyata memanggilnya)
        raise OtakGagal('mode uji: model asli tidak dipanggil', jalur=os.path.basename(str(perintah[0])))
    try:
        r = subprocess.run(perintah, input=masukan, cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=batas)
    except subprocess.TimeoutExpired:
        nama = os.path.basename(str(perintah[0]))
        raise OtakGagal('%s: waktu habis (%d dtk)' % (nama, batas), fatal=True, jalur=nama)
    return r.returncode, r.stdout, r.stderr


def _cari(nama, cadangan=()):
    p = shutil.which(nama)
    if p:
        return p
    for c in cadangan:
        c = os.path.expanduser(c)
        if os.path.exists(c):
            return c
    return None


LANGGANAN = ('pro', 'max', 'team', 'enterprise')
ORG_LANGGANAN = {'claude_pro': 'pro', 'claude_max': 'max', 'claude_team': 'team', 'claude_enterprise': 'enterprise'}


class ClaudeCLI:
    """Pagar biaya: akun yang bukan langganan claude.ai DILEWATI sebagai galat fatal supaya tidak tertagih per token.
    Izinkan sadar dengan env NICHO_CLAUDE_IZINKAN_API=1.

    Sumber 1: `auth status --json` -> subscriptionType. Sumber 2 (7 Nov: Max 20x bernama tampilan "Ultra" terbaca
    subscriptionType kosong / "Claude API account"): login claude.ai + `oauthAccount.organizationType` di berkas
    konfigurasi akun (`.claude.json`, bukan berkas kredensial; hanya kolom itu yang dibaca).
    """
    jalur, nama_program, env = 'claude', 'claude', 'NICHO_CLAUDE'
    cadangan = ('~/.local/bin/claude', '~/.claude/local/claude')
    berkas_config_bawaan = '~/.claude.json'

    def __init__(self, program=None, jalankan=_jalankan, batas=BATAS_DETIK, model=None, cek_langganan=None,
                 berkas_config=None):
        self.program = program or os.environ.get(self.env)
        self.jalankan, self.batas = jalankan, batas
        self.model = model or os.environ.get(self.env + '_MODEL')
        self.cek_langganan = (os.environ.get('NICHO_CLAUDE_IZINKAN_API') != '1') if cek_langganan is None \
            else cek_langganan
        self.berkas_config = os.path.expanduser(berkas_config or self.berkas_config_bawaan)
        self._langganan = None

    def _org_dari_config(self):
        try:
            with open(self.berkas_config, encoding='utf-8') as f:
                akun = json.load(f).get('oauthAccount') or {}
        except (OSError, ValueError, AttributeError):
            return ''
        return ORG_LANGGANAN.get(akun.get('organizationType'), '')

    def langganan(self, program):
        """Jenis langganan akun (dicek sekali per objek). '' = bukan langganan / tak terbaca."""
        if self._langganan is None:
            try:
                kode, keluar, _ = self.jalankan([program, 'auth', 'status', '--json'], '', None, 60)
                d = json.loads(keluar) if kode == 0 else {}
            except (subprocess.TimeoutExpired, ValueError, OSError):
                d = {}
            d = d if isinstance(d, dict) else {}
            jenis = d.get('subscriptionType') or ''
            if jenis not in LANGGANAN and d.get('loggedIn') and d.get('authMethod') == 'claude.ai':
                jenis = self._org_dari_config() or jenis
            self._langganan = jenis
        return self._langganan

    def cari(self):
        return self.program or _cari(self.nama_program, self.cadangan)

    def siap(self):
        return (True, self.cari()) if self.cari() else (False, '%s belum terpasang' % self.nama_program)

    def model_cadangan(self):
        """Model pengganti saat model bawaan akun kena limit (env <ENV>_MODEL_CADANGAN; '' = tanpa cadangan)."""
        return os.environ.get(self.env + '_MODEL_CADANGAN', MODEL_CADANGAN.get(self.jalur, ''))

    def tanya(self, sistem, pesan):
        program = self.cari()
        if not program:
            raise OtakGagal('%s belum terpasang' % self.nama_program, fatal=True, jalur=self.jalur)
        if self.cek_langganan and self.langganan(program) not in LANGGANAN:
            raise OtakGagal('%s: akun bukan langganan Pro/Max (tertagih per token), dilewati' % self.jalur,
                            fatal=True, jalur=self.jalur)
        cadangan = self.model_cadangan() if not self.model else ''
        kunci = self.jalur + ':model-bawaan'
        if cadangan and sedang_rehat(kunci):           # model bawaan masih kena limit: langsung pakai cadangan
            return self._tanya(program, sistem, pesan, cadangan, pindah='model bawaan rehat (%s)' % sedang_rehat(kunci)[:80])
        try:
            return self._tanya(program, sistem, pesan, self.model)
        except OtakGagal as e:
            if not cadangan or not POLA_LIMIT_MODEL.search(str(e)):
                raise
            tandai_rehat(kunci, str(e))
            return self._tanya(program, sistem, pesan, cadangan, pindah=str(e)[:160])

    def _tanya(self, program, sistem, pesan, model, pindah=None):
        perintah = [program, '-p', '--output-format', 'json', '--no-session-persistence', '--strict-mcp-config',
                    '--setting-sources', '', '--tools', '', '--system-prompt', sistem]
        if model:
            perintah += ['--model', model]
        t0 = time.time()
        with tempfile.TemporaryDirectory(prefix='nicho_otak_') as kerja:
            try:
                kode, keluar, galat = self.jalankan(perintah, pesan, kerja, self.batas)
            except subprocess.TimeoutExpired:
                raise OtakGagal('Claude Code tidak menjawab dalam %d dtk' % self.batas, jalur=self.jalur)
        try:
            d = json.loads(keluar.strip().splitlines()[-1]) if keluar.strip() else {}
        except ValueError:
            d = {}
        teks = d.get('result') or ''
        if kode != 0 or d.get('is_error') or d.get('subtype') not in (None, 'success') or not teks:
            alasan = (teks or galat or keluar or 'kode %s' % kode).strip()[:300]
            raise OtakGagal(self.jalur + ': ' + alasan, fatal=bool(FATAL.search(alasan)) or not d, jalur=self.jalur)
        u = d.get('usage') or {}
        model = ','.join((d.get('modelUsage') or {}).keys()) or model or 'claude-code'
        return {'teks': teks, 'jalur': self.jalur, 'model': model, 'detik': round(time.time() - t0, 1),
                **({'pindah': ['%s: model bawaan -> %s (%s)' % (self.jalur, perintah[-1], pindah)]} if pindah else {}),
                'token_masuk': (u.get('input_tokens') or 0) + (u.get('cache_creation_input_tokens') or 0),
                'token_cache': u.get('cache_read_input_tokens'), 'token_keluar': u.get('output_tokens'),
                'usd': None,                                   # langganan: tidak ditagih per token
                'usd_setara': d.get('total_cost_usd')}         # perkiraan CLI bila memakai API


class ClaudeCLI2(ClaudeCLI):
    """Akun Claude ke-2 (langganan terpisah) lewat pembungkus `claude2` = folder login ~/.claude-akun2.

    Arahan pemilik 7 Nov: juri, pembaca pasar, dan tugas berat dijalankan di akun ini supaya akun 1 tetap lega.
    Modelnya sama dengan `claude`, jadi juri `claude2` tetap TIDAK boleh menilai draf tulisan `claude` (K-20).
    """
    jalur, nama_program, env = 'claude2', 'claude2', 'NICHO_CLAUDE2'
    cadangan = ('/usr/local/bin/claude2',)
    berkas_config_bawaan = os.path.join(os.environ.get('NICHO_CLAUDE2_DIR', '~/.claude-akun2'), '.claude.json')


class CodexCLI:
    jalur = 'codex'
    TOKEN = re.compile(r'tokens used\s*\n?\s*([\d.,]+)', re.I)

    def __init__(self, program=None, jalankan=_jalankan, batas=BATAS_DETIK, model=None, effort=None):
        self.program = program or os.environ.get('NICHO_CODEX')
        self.jalankan, self.batas = jalankan, batas
        self.model = model or os.environ.get('NICHO_CODEX_MODEL')            # bawaan akun ChatGPT: gpt-6.1-sol
        self.effort = effort or os.environ.get('NICHO_CODEX_EFFORT')         # none|low|medium|high

    def cari(self):
        return self.program or _cari('codex')

    def siap(self):
        return (True, self.cari()) if self.cari() else (False, 'Codex CLI belum terpasang')

    def tanya(self, sistem, pesan):
        program = self.cari()
        if not program:
            raise OtakGagal('Codex CLI belum terpasang', fatal=True, jalur=self.jalur)
        t0 = time.time()
        with tempfile.TemporaryDirectory(prefix='nicho_otak_') as kerja:
            hasil = os.path.join(kerja, 'jawaban.txt')
            perintah = [program, 'exec', '--json', '--skip-git-repo-check', '-s', 'read-only', '--ephemeral', '-o', hasil]
            if self.model:
                perintah += ['-m', self.model]
            if self.effort:
                perintah += ['-c', 'model_reasoning_effort="%s"' % self.effort]
            perintah.append('-')
            masukan = '# PERAN & ATURAN\n%s\n\n# TUGAS\n%s\n' % (sistem, pesan)
            try:
                kode, keluar, galat = self.jalankan(perintah, masukan, kerja, self.batas)
            except subprocess.TimeoutExpired:
                raise OtakGagal('Codex tidak menjawab dalam %d dtk' % self.batas, jalur=self.jalur)
            teks = ''
            if os.path.exists(hasil):
                with open(hasil, encoding='utf-8', errors='replace') as f:
                    teks = f.read().strip()
        if kode != 0 or not teks:
            alasan = (galat or keluar or 'kode %s' % kode).strip()[-300:]
            raise OtakGagal('codex: ' + alasan, fatal=bool(FATAL.search(alasan)), jalur=self.jalur)
        pakai = self.pemakaian(keluar)
        if not pakai:                                    # versi lama tanpa --json: "tokens used N" di stderr
            m = self.TOKEN.search(galat or '')
            pakai = {'token_keluar': int(re.sub(r'[.,]', '', m.group(1)))} if m else {}
        return dict({'teks': teks, 'jalur': self.jalur, 'model': self.model or 'gpt-6.1-sol', 'detik': round(time.time() - t0, 1),
                     'token_masuk': None, 'token_cache': None, 'token_keluar': None, 'usd': None, 'usd_setara': None},
                    **pakai)

    @staticmethod
    def pemakaian(keluar):
        """Jumlahkan token dari event `turn.completed` keluaran `codex exec --json`."""
        total = {}
        for baris in (keluar or '').splitlines():
            try:
                e = json.loads(baris)
            except ValueError:
                continue
            if e.get('type') == 'turn.completed' and isinstance(e.get('usage'), dict):
                u = e['usage']
                cache = u.get('cached_input_tokens') or 0
                total['token_masuk'] = total.get('token_masuk', 0) + (u.get('input_tokens') or 0) - cache
                total['token_cache'] = total.get('token_cache', 0) + cache
                total['token_keluar'] = total.get('token_keluar', 0) + (u.get('output_tokens') or 0) \
                    + (u.get('reasoning_output_tokens') or 0)
        return total


class TokenPerintah:
    """Token akses Google dari perintah luar (mis. `gcloud auth print-access-token`), disimpan 50 menit.

    Satu proses membuat banyak `VertexGemini` (3 penulis, juri, tren, selera); dulu tiap objek memanggil perintah token
    sendiri-sendiri. Kini token dipakai BERSAMA per perintah (dalam satu proses) dan diambil satu per satu (kunci).
    Perintah yang macet/galat dicoba 2x lalu menjadi OtakGagal fatal (jalur cadangan dipakai), bukan traceback
    (9 Nov 20.35: `gcloud` lewat 60 dtk -> TimeoutExpired mentah menjatuhkan nimbrung)."""
    _bersama = {}
    _kunci = threading.Lock()
    PERCOBAAN = 2

    def __init__(self, perintah=None, jalankan=None, jam=time.time):
        self.perintah = perintah or os.environ.get('NICHO_VERTEX_TOKEN_CMD')
        self.bersama = jalankan is None and jam is time.time      # tiruan di tes tidak ikut simpanan bersama
        self.jalankan = jalankan or (lambda p: subprocess.run(p, capture_output=True, text=True, timeout=60))
        self.jam, self._token, self._sampai = jam, None, 0

    def __call__(self):
        if not self.perintah:
            raise OtakGagal('NICHO_VERTEX_TOKEN_CMD belum diatur', fatal=True, jalur='vertex')
        with self._kunci:
            if self.bersama:
                self._token, self._sampai = self._bersama.get(self.perintah, (self._token, self._sampai))
            if self._token and self.jam() < self._sampai:
                return self._token
            for ke in range(self.PERCOBAAN):
                try:
                    r = self.jalankan(shlex.split(self.perintah))
                    break
                except (subprocess.TimeoutExpired, OSError) as e:      # nama galat saja: keluaran perintah tidak dicetak
                    if ke == self.PERCOBAAN - 1:
                        raise OtakGagal('token Vertex gagal: perintah token tidak selesai (%s)' % type(e).__name__,
                                        fatal=True, jalur='vertex')
            token = (r.stdout or '').strip().splitlines()[-1] if (r.stdout or '').strip() else ''
            if r.returncode != 0 or not token:
                raise OtakGagal('token Vertex gagal: %s' % (r.stderr or '').strip()[:200], fatal=True, jalur='vertex')
            self._token, self._sampai = token, self.jam() + 50 * 60
            if self.bersama:
                self._bersama[self.perintah] = (self._token, self._sampai)
            return token


class VertexGemini:
    jalur = 'vertex'

    def __init__(self, project=None, lokasi=None, model=None, token=None, buka=urllib.request.urlopen,
                 batas=BATAS_DETIK):
        self.project = project or os.environ.get('NICHO_VERTEX_PROJECT')
        self.lokasi = lokasi or os.environ.get('NICHO_VERTEX_LOKASI', 'global')
        self.model = model or os.environ.get('NICHO_VERTEX_MODEL', 'gemini-4-argon')
        self.token = token or TokenPerintah()
        self.buka, self.batas = buka, batas

    def url(self):
        host = 'aiplatform.googleapis.com' if self.lokasi == 'global' else '%s-aiplatform.googleapis.com' % self.lokasi
        return 'https://%s/v1/projects/%s/locations/%s/publishers/google/models/%s:generateContent' % (
            host, self.project, self.lokasi, self.model)

    def siap(self):
        if not self.project:
            return False, 'NICHO_VERTEX_PROJECT belum diatur (project GCP terpisah)'
        if isinstance(self.token, TokenPerintah) and not self.token.perintah:
            return False, 'NICHO_VERTEX_TOKEN_CMD belum diatur'
        return True, '%s/%s' % (self.project, self.model)

    jeda_ulang = 4                  # detik, dikali percobaan (galat jaringan/DNS)

    def tanya(self, sistem, pesan, gambar=()):
        """`gambar` = daftar (mime, bytes) yang ikut dilihat model (mis. potret foto / bingkai video sebuah post)."""
        if os.environ.get('NICHO_UJI') and self.buka is urllib.request.urlopen:
            raise OtakGagal('mode uji: model asli tidak dipanggil', jalur=self.jalur)
        siap, alasan = self.siap()
        if not siap:
            raise OtakGagal(alasan, fatal=True, jalur=self.jalur)
        bagian = [{'text': pesan}] + [{'inlineData': {'mimeType': m, 'data': base64.b64encode(b).decode('ascii')}}
                                      for m, b in gambar]
        badan = {'systemInstruction': {'parts': [{'text': sistem}]},
                 'contents': [{'role': 'user', 'parts': bagian}]}
        req = urllib.request.Request(self.url(), data=json.dumps(badan).encode('utf-8'), method='POST', headers={
            'Authorization': 'Bearer ' + self.token(), 'Content-Type': 'application/json; charset=utf-8'})
        t0 = time.time()
        for ke in range(3):                 # 8 Nov: DNS Contabo sesekali gagal sesaat -> coba lagi (bukan untuk HTTP/timeout)
            try:
                with self.buka(req, timeout=self.batas) as r:
                    d = json.loads(r.read().decode('utf-8'))
                break
            except urllib.error.HTTPError as e:
                isi = e.read().decode('utf-8', 'replace')[:300]
                raise OtakGagal('vertex HTTP %s: %s' % (e.code, isi), fatal=e.code in (401, 403, 429, 500, 502, 503),
                                jalur=self.jalur)
            except TimeoutError as e:           # jalur tak terjangkau = fatal: Otak pindah ke jalur cadangan
                raise OtakGagal('vertex: %s' % e, fatal=True, jalur=self.jalur)
            except urllib.error.URLError as e:
                if ke == 2:
                    raise OtakGagal('vertex: %s' % e, fatal=True, jalur=self.jalur)
                time.sleep(self.jeda_ulang * (ke + 1))
        kandidat = (d.get('candidates') or [{}])[0]
        teks = ''.join(p.get('text', '') for p in (kandidat.get('content') or {}).get('parts', [])).strip()
        if kandidat.get('finishReason') == 'MAX_TOKENS':
            raise OtakGagal('vertex: jawaban terpotong (MAX_TOKENS)', jalur=self.jalur)
        if not teks:
            raise OtakGagal('vertex: jawaban kosong (%s)' % kandidat.get('finishReason'), jalur=self.jalur)
        u = d.get('usageMetadata') or {}
        return {'teks': teks, 'jalur': self.jalur, 'model': self.model, 'detik': round(time.time() - t0, 1),
                'token_masuk': u.get('promptTokenCount'), 'token_cache': u.get('cachedContentTokenCount'),
                'token_keluar': (u.get('candidatesTokenCount') or 0) + (u.get('thoughtsTokenCount') or 0),
                'usd': round(anggaran.usd(self.model, u.get('promptTokenCount'),
                       (u.get('candidatesTokenCount') or 0) + (u.get('thoughtsTokenCount') or 0)), 5),
                'usd_setara': None}      # ditagih; perkiraan dari harga di alat/anggaran.py (17 Des; sebelumnya tidak tercatat)


class VertexCarbon(VertexGemini):
    """Gemini 4 Carbon di project Vertex yang sama, sebagai PENULIS (pemilik 11 Nov: "carbon juga bagus kan, kenapa ga
    disuruh nulis juga?"). Jalur sendiri ('carbon') supaya catatan biaya, rehat karena limit, dan nama penulis di tabel
    draf terpisah dari Argon (jalur 'vertex', juri harian): limit Carbon tidak boleh ikut mengistirahatkan juri."""
    jalur = 'carbon'

    def __init__(self, **k):
        k['model'] = k.get('model') or os.environ.get('NICHO_VERTEX_MODEL_CARBON', 'gemini-4-carbon')
        super().__init__(**k)


JALUR = {'claude': ClaudeCLI, 'claude2': ClaudeCLI2, 'codex': CodexCLI, 'vertex': VertexGemini, 'carbon': VertexCarbon}


class Otak:
    """Coba jalur berurutan; pindah HANYA saat OtakGagal fatal. Antarmuka: tanya(sistem, pesan) -> dict."""

    def __init__(self, jalur, catat=None):
        self.jalur, self.catat, self.pindah = list(jalur), catat, []

    def tanya(self, sistem, pesan, keperluan=''):
        galat = None
        for j in self.jalur:
            if getattr(j, 'jalur', None) in JALUR_MATI:
                self.pindah.append('%s: dimatikan pemilik' % j.jalur)
                continue
            if getattr(j, 'jalur', None) in ('vertex', 'carbon'):      # batas biaya Vertex (pemilik 17 Des, alat/anggaran.py)
                ok, alasan = anggaran.boleh_vertex(keperluan)
                if not ok:
                    self.pindah.append('%s: %s' % (j.jalur, alasan))
                    galat = OtakGagal(alasan, fatal=True, jalur=j.jalur)
                    continue
            rehat = sedang_rehat(j.jalur)
            if rehat:
                self.pindah.append('%s: dilewati, sedang rehat (%s)' % (j.jalur, rehat[:80]))
                continue
            try:
                hasil = j.tanya(sistem, pesan)
            except OtakGagal as e:
                galat = e
                if not e.fatal:
                    raise
                if POLA_LIMIT.search(str(e)):
                    tandai_rehat(j.jalur, str(e))
                self.pindah.append('%s: %s' % (j.jalur, str(e)[:160]))
                continue
            if self.pindah:
                hasil['pindah'] = list(self.pindah)
            if self.catat:
                self.catat(hasil, keperluan)
            return hasil
        raise OtakGagal('semua jalur gagal: ' + ' | '.join(self.pindah), fatal=True, jalur='semua') from galat


def buat_otak(peran='umum', catat=None):
    urutan = os.environ.get('NICHO_OTAK_' + peran.upper(), URUTAN_BAWAAN.get(peran, URUTAN_BAWAAN['umum']))
    return Otak([JALUR[n.strip()]() for n in urutan.split(',') if n.strip() in JALUR and n.strip() not in JALUR_MATI],
                catat=catat)


def pencatat_biaya(conn):
    """Callback `catat` untuk Otak: simpan pemakaian ke tabel `biaya`. Aman dipanggil dari banyak thread."""
    import threading
    from alat import waktu
    kunci = threading.Lock()

    def catat(hasil, keperluan=''):
        with kunci:
            _simpan(hasil, keperluan)

    def _simpan(hasil, keperluan):
        conn.execute('INSERT INTO biaya (waktu, jalur, model, keperluan, token_masuk, token_cache, token_keluar, usd, '
                     'usd_setara, detik, catatan) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                     (waktu.iso(waktu.sekarang()), hasil['jalur'], hasil.get('model'), keperluan,
                      hasil.get('token_masuk'), hasil.get('token_cache'), hasil.get('token_keluar'), hasil.get('usd'),
                      hasil.get('usd_setara'), hasil.get('detik'), '; '.join(hasil.get('pindah', [])) or None))
        conn.commit()
    return catat


def ambil_json(teks):
    """Ambil objek/array JSON pertama dari jawaban model (boleh dibungkus ```json)."""
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', teks.strip(), flags=re.M)
    for buka, tutup in (('[', ']'), ('{', '}')):
        a, b = t.find(buka), t.rfind(tutup)
        if a != -1 and b > a:
            try:
                return json.loads(t[a:b + 1])
            except ValueError:
                continue
    raise ValueError('tidak ada JSON yang sah di jawaban: %s' % teks[:200])


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.otak', description='cek jalur otak / uji satu pertanyaan')
    sub = ap.add_subparsers(dest='perintah', required=True)
    sub.add_parser('cek')
    s = sub.add_parser('tanya')
    s.add_argument('--jalur', choices=sorted(JALUR))
    s.add_argument('--sistem', default='Jawab singkat dalam bahasa Indonesia.')
    s.add_argument('pesan')
    arg = ap.parse_args(argv)
    if arg.perintah == 'cek':
        for nama, kelas in JALUR.items():
            siap, ket = kelas().siap()
            print('%-7s %s  %s' % (nama, 'SIAP ' if siap else 'BELUM', ket))
        return
    otak = Otak([JALUR[arg.jalur]()]) if arg.jalur else buat_otak()
    h = otak.tanya(arg.sistem, arg.pesan)
    print(h['teks'])
    print('\n[%s · %s · %ss%s]' % (h['jalur'], h['model'], h['detik'],
                                   ' · pindah: ' + '; '.join(h['pindah']) if h.get('pindah') else ''))


if __name__ == '__main__':
    main()
