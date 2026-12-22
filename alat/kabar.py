"""Kabar mesin Threads ke WA lewat gerbang Kirana (saluran `threads`, rancangan mesin-nicho-v0 §4; perintah pemilik 8 Nov:
"sambungkan saja ke kirana, untuk nicho dan sintenasmanee_ sekalian"). Sejak 22 Des gerbangnya Melati (`kirana-wa-horor`, VPS ini;
program yang sama), bukan lagi Kirana yang khusus NOBAR; jalur /api/kirana-wa/* tetap karena itu kontrak programnya.

Gerbang `kirana-wa` hanya membuat koneksi KELUAR ke "dasbor" saluran. Layanan ini menjawab kontrak dasbor yang sama
(operator-kirana internal/dasbor/dasbor.go), didengar hanya di 127.0.0.1 dan dicapai gerbang lewat terowongan SSH:
  GET  /api/kirana-wa/cek        token & sambungan -> {"sibuk": false, "fitur": []}
  POST /api/kirana-wa/masuk      pesan WA pemilik -> kartu usulan · perbaiki/pasang/buang (alat/kirana.py) · lab ... ·
                                 perintah (status/tren/jeda/lanjut/laporan/bantuan) · kalimat bebas (agen selidik)
  GET  /api/kirana-wa/keluar     long-poll antrean kabar (?tunggu=detik), sewa 2 menit
  POST /api/kirana-wa/terkirim   laporan hasil kirim per pesan
  POST /api/kirana-wa/status     kesehatan gerbang -> {"minta_kode": false}
Semua permintaan wajib Authorization: Bearer <token> (berkas NICHO_KABAR_TOKEN, 0640 root:kerja). Pesan galat tanpa token.

Dua akun memakai satu saluran: tiap kabar diawali nama akunnya. Mesin lab (`sintenasmanee_`) cukup memanggil
  python -m alat.kabar kirim --akun sintenasmanee_ "teks"
Nomor WA pemilik TIDAK disimpan di repo: dipelajari dari pesan masuk pertama (gerbang hanya meneruskan nomor izin).

  python -m alat.kabar layan [--port 8791]
  python -m alat.kabar kirim [--akun nicho.thori] "teks"
"""
import argparse
import hmac
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from alat import AKAR, db, waktu

AKUN_UTAMA = 'nicho.thori'
AKUN_LAB = 'sintenasmanee_'
JALUR_TOKEN = os.environ.get('NICHO_KABAR_TOKEN', '/etc/nicho/kabar_token')
PORT = int(os.environ.get('NICHO_KABAR_PORT', '8791'))
SEWA_DETIK = 120
MAKS_HURUF = 3400                 # gerbang memotong di 3500
MAKS_TUNGGU = 30
KUNCI_NOMOR, KUNCI_JEDA = 'kabar_nomor', 'otomat_jeda'


# ---------- antrean ----------

def kabarkan(conn, teks, akun=AKUN_UTAMA, kunci=None, jeda_ulang_jam=None):
    """Masukkan kabar ke antrean. `kunci` + `jeda_ulang_jam`: kabar berkunci sama tidak diulang dalam jangka itu
    (alarm tidak membanjiri WA). -> id atau None bila ditahan."""
    teks = (teks or '').strip()
    if not teks:
        return None
    sekarang = waktu.sekarang()
    if kunci and jeda_ulang_jam:
        r = conn.execute('SELECT MAX(dibuat) AS d FROM kabar WHERE kunci = ?', (kunci,)).fetchone()
        if r and r['d'] and (sekarang - waktu.urai(r['d'])).total_seconds() < jeda_ulang_jam * 3600:
            return None
    isi = '%s · %s' % (akun, teks)
    if len(isi) > MAKS_HURUF:
        isi = isi[:MAKS_HURUF - 1] + '…'
    cur = conn.execute("INSERT INTO kabar (dibuat, akun, teks, kunci, status) VALUES (?, ?, ?, ?, 'antre')",
                       (waktu.iso(sekarang), akun, isi, kunci))
    conn.commit()
    return cur.lastrowid


def ambil_keluar(conn, kini=None, n=10):
    """Pesan yang siap dikirim (antre, atau sewanya habis). Disewa SEWA_DETIK. Tanpa nomor pemilik -> kosong."""
    kini = kini or time.time()
    nomor = keadaan(conn, KUNCI_NOMOR)
    if not nomor:
        return []
    baris = conn.execute("SELECT id, teks FROM kabar WHERE status = 'antre' AND COALESCE(sewa_sampai, 0) < ? "
                         'ORDER BY id LIMIT ?', (kini, n)).fetchall()
    for b in baris:
        conn.execute('UPDATE kabar SET sewa_sampai = ?, percobaan = COALESCE(percobaan, 0) + 1 WHERE id = ?',
                     (kini + SEWA_DETIK, b['id']))
    conn.commit()
    return [{'id': b['id'], 'nomor': nomor, 'teks': b['teks']} for b in baris]


def lapor_terkirim(conn, lap):
    if not isinstance(lap, dict) or not isinstance(lap.get('id'), int):
        return
    if lap.get('ok'):
        conn.execute("UPDATE kabar SET status = 'terkirim', wa_id = ? WHERE id = ?",
                     (','.join(lap.get('wa_id') or []), lap['id']))
    else:
        conn.execute('UPDATE kabar SET galat = ?, sewa_sampai = 0 WHERE id = ?', ((lap.get('galat') or '')[:300], lap['id']))
        conn.execute("UPDATE kabar SET status = 'gagal' WHERE id = ? AND percobaan >= 5", (lap['id'],))
    conn.commit()


def keadaan(conn, kunci, nilai=..., hapus=False):
    if hapus:
        conn.execute('DELETE FROM keadaan WHERE kunci = ?', (kunci,))
        conn.commit()
        return None
    if nilai is ...:
        r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (kunci,)).fetchone()
        return json.loads(r['nilai']) if r else None
    conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                 (kunci, json.dumps(nilai)))
    conn.commit()
    return nilai


def dijeda(conn):
    return bool(keadaan(conn, KUNCI_JEDA))


# ---------- isi kabar ----------

def _hari_ini(conn, jenis, sekarang):
    return [r for r in conn.execute('SELECT id, teks, terbit, url, status FROM post WHERE jenis = ? AND terbit IS NOT NULL '
                                    'ORDER BY terbit', (jenis,)) if waktu.urai(r['terbit']).date() == sekarang.date()]


def teks_status(conn, sekarang=None):
    from alat import catat
    from alat.penunggu import Penunggu
    sekarang = sekarang or waktu.sekarang()
    post, nimbrung = _hari_ini(conn, 'post', sekarang), _hari_ini(conn, 'nimbrung', sekarang)
    boleh, alasan = Penunggu(conn).boleh_aksi()
    baris = ['status %s WIB' % sekarang.strftime('%H.%M'),
             'otomasi: %s · penunggu: %s' % ('DIJEDA (ketik lanjut)' if dijeda(conn) else 'jalan',
                                              'normal' if boleh else alasan),
             'hari ini: %d post (%d diarsip), %d nimbrung' % (len(post), sum(p['status'] == 'arsip' for p in post),
                                                            len(nimbrung))]
    for p in (post + nimbrung)[-4:]:
        a = catat.angka_terakhir(conn, p['id'])
        baris.append('- %s %s · %s views · %s suka · %s balasan%s\n  "%s"' % (
            waktu.urai(p['terbit']).strftime('%H.%M'), 'post' if p in post else 'nimbrung', a.get('views', '-'),
            a.get('suka', '-'), a.get('balasan_orang', a.get('balasan', '-')),
            ' · arsip' if p['status'] == 'arsip' else '', p['teks'][:90].replace('\n', ' / ')))
    return '\n'.join(baris)


def teks_tren(conn):
    from alat import tren
    t = tren.tren_aktif(conn)
    return 'tren hari ini:\n' + (tren.teks_tren(t) if t else '(belum ada tren sah)')


def teks_laporan(conn, sekarang=None):
    sekarang = sekarang or waktu.sekarang()
    r = conn.execute("SELECT jalur, COUNT(*) AS n FROM biaya WHERE waktu >= ? GROUP BY jalur",
                     (sekarang.strftime('%Y-%m-%dT00'),)).fetchall()
    otak = ', '.join('%s %d' % (x['jalur'], x['n']) for x in r) or '-'
    return 'LAPORAN MALAM\n%s\n%spanggilan AI hari ini: %s\n\n%s' % (
        teks_status(conn, sekarang), teks_hasil_hari_ini(conn, sekarang), otak, teks_tren(conn))


def teks_hasil_hari_ini(conn, sekarang=None):
    """Tambahan laporan harian (pemilik 11 Nov): kiriman terbaik hari ini + draf lolos per penulis. '' bila kosong."""
    from alat import catat
    sekarang = sekarang or waktu.sekarang()
    baris = []
    terbaik = None
    for jenis in ('post', 'nimbrung'):
        for p in _hari_ini(conn, jenis, sekarang):
            v = catat.angka_terakhir(conn, p['id']).get('views')
            if isinstance(v, int) and (terbaik is None or v > terbaik[0]):
                terbaik = (v, jenis, p)
    if terbaik:
        baris.append('terbaik hari ini: %s %s · %d views\n  "%s"' % (
            terbaik[1], waktu.urai(terbaik[2]['terbit']).strftime('%H.%M'), terbaik[0],
            terbaik[2]['teks'][:110].replace('\n', ' / ')))
    per = {}
    for r in conn.execute('SELECT penulis, lolos FROM draf WHERE dibuat >= ?', (sekarang.strftime('%Y-%m-%dT00'),)):
        k = (r['penulis'] or '-').split('/')[-1]
        per.setdefault(k, [0, 0])
        per[k][0] += 1 if r['lolos'] else 0
        per[k][1] += 1
    if per:
        baris.append('draf lolos juri hari ini: ' + ' · '.join(
            '%s %d/%d' % (k, v[0], v[1]) for k, v in sorted(per.items(), key=lambda x: -x[1][1])))
    # corong pengikut (13 Nov): pengikut sekarang vs kemarin + kunjungan profil dari kiriman hari ini
    p = [r['pengikut'] for r in conn.execute('SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL AND dicatat <= ? '
                                             'ORDER BY dicatat DESC LIMIT 1', (waktu.iso(sekarang),))]
    lalu = [r['pengikut'] for r in conn.execute('SELECT pengikut FROM akun_angka WHERE pengikut IS NOT NULL AND dicatat < ? '
                                                'ORDER BY dicatat DESC LIMIT 1', (sekarang.strftime('%Y-%m-%dT00'),))]
    if p:
        kunj = 0
        for jenis in ('post', 'nimbrung'):
            for x in _hari_ini(conn, jenis, sekarang):
                kunj += catat.angka_terakhir(conn, x['id']).get('kunjungan_profil') or 0
        baris.append('pengikut: %d%s · kunjungan profil dari kiriman hari ini: %d' % (
            p[0], ' (%+d sejak kemarin)' % (p[0] - lalu[0]) if lalu else '', kunj))
    return '\n'.join(baris) + '\n' if baris else ''


BANTUAN = ('perintah: status · tren · laporan · jeda (hentikan post & nimbrung) · lanjut · bantuan\n'
           'usulan: balas 1/2/3, "kirim" (= rekomendasi), atau "tolak". diam sampai batas = rekomendasi dikirim.\n'
           'lab: lab status · lab evaluasi · lab rak · lab jeda · lab lanjut · lab bantuan · lab <kalimat> (ngobrol soal lab)\n'
           'tulis kalimat bebas untuk ngobrol (otak claude2): Melati menyelidiki dulu kode, data, dan log, baru menjawab\n'
           'perbaiki <masalah> (atau betulkan/benerin) = Melati mencari akar masalah lalu membuat usul perbaikan di '
           'cabang terpisah (maks 3/hari); balas pasang untuk memasang, buang untuk membatalkan\n'
           'kabar otomatis: usulan, tiap kiriman, arsip, alarm, TREN BARU (tiap radar menemukan tren yang belum pernah '
           'dikabarkan), laporan malam 21.30 (+ evaluasi), evaluasi lab 21.45.')
PERINTAH = ('status', 'cek', 'tren', 'laporan', 'jeda', 'stop', 'berhenti', 'lanjut', 'mulai', 'nyala', 'bantuan')


def jawab_perintah(conn, teks):
    """Perintah pemilik dari WA. -> teks jawaban."""
    t = re.sub(r'[^a-z ]', ' ', (teks or '').lower()).split()
    p = t[0] if t else ''
    if p in ('status', 'cek'):
        return teks_status(conn)
    if p == 'tren':
        return teks_tren(conn)
    if p == 'laporan':
        return teks_laporan(conn)
    if p in ('jeda', 'stop', 'berhenti'):
        keadaan(conn, KUNCI_JEDA, {'sejak': waktu.iso(waktu.sekarang())})
        return 'oke, post & nimbrung otomatis DIJEDA. pantau & arsip tetap jalan. ketik "lanjut" untuk menyalakan lagi.'
    if p in ('lanjut', 'mulai', 'nyala'):
        keadaan(conn, KUNCI_JEDA, hapus=True)
        return 'oke, otomasi jalan lagi (slot & nimbrung berikutnya sesuai jadwal).'
    return BANTUAN


# ---------- layanan HTTP (kontrak gerbang Kirana) ----------

def menunggu_jawaban(conn):
    """Untuk gerbang Kirana (`GET /cek`): adakah kartu usulan yang menunggu jawaban pendek pemilik?

    10 Nov: "1" dan "tolak" pemilik jatuh ke saluran produksi karena chat biasa hanya diteruskan ke saluran aktif; post
    yang ia tolak terkirim otomatis. Dengan kunci ini gerbang bisa meneruskan jawaban pendek ke saluran yang sedang
    menunggu (lihat docs/infra/usul-gerbang-kirana.md). Gerbang lama mengabaikan kunci yang tidak dikenalnya."""
    u = conn.execute("SELECT id, jenis, batas, opsi FROM usulan WHERE status = 'menunggu' ORDER BY id DESC LIMIT 1").fetchone()
    if not u:
        return {'ada': False}
    n = len(json.loads(u['opsi'] or '[]'))
    return {'ada': True, 'jenis': u['jenis'], 'sampai': u['batas'],
            'jawaban': [str(i) for i in range(1, n + 1)] + ['kirim', 'tolak'],
            'pola': r'^\s*(?:(?:no\.?|nomor|pilih)\s*)?[1-%d]\s*$|^\s*(?:kirim|ok|oke|gas|setuju|ya|iya|tolak|jangan|skip|batal)\b' % max(n, 1)}


def baca_token(jalur=JALUR_TOKEN):
    with open(jalur, encoding='utf-8') as f:
        return f.read().strip()


class Layanan(BaseHTTPRequestHandler):
    token = None
    buka_db = staticmethod(db.buka)
    server_version = 'nicho-kabar'

    def log_message(self, *a):            # tanpa log akses (bisa memuat nomor)
        pass

    def _jawab(self, kode, isi):
        b = json.dumps(isi, ensure_ascii=False).encode('utf-8')
        self.send_response(kode)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _sah(self):
        h = self.headers.get('Authorization') or ''
        ok = bool(self.token) and h.startswith('Bearer ') and hmac.compare_digest(h[7:].strip(), self.token)
        if not ok:
            self._jawab(401, {'galat': 'token salah'})
        return ok

    def _badan(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 2 << 20:
            raise ValueError('badan terlalu besar')
        return json.loads(self.rfile.read(n) or b'{}')

    def do_GET(self):
        if not self._sah():
            return
        u = urlparse(self.path)
        conn = self.buka_db()
        try:
            if u.path == '/api/kirana-wa/cek':
                return self._jawab(200, {'sibuk': False, 'fitur': [], 'menunggu_jawaban': menunggu_jawaban(conn)})
            if u.path == '/api/kirana-wa/keluar':
                tunggu = min(int((parse_qs(u.query).get('tunggu') or ['0'])[0] or 0), MAKS_TUNGGU)
                batas = time.time() + tunggu
                while True:
                    pesan = ambil_keluar(conn)
                    if pesan or time.time() >= batas:
                        return self._jawab(200, {'pesan': pesan})
                    time.sleep(1)
            self._jawab(404, {'galat': 'tidak ada'})
        finally:
            conn.close()

    def do_POST(self):
        if not self._sah():
            return
        u = urlparse(self.path)
        try:
            badan = self._badan()
        except (ValueError, json.JSONDecodeError):
            return self._jawab(400, {'galat': 'badan bukan JSON'})
        conn = self.buka_db()
        try:
            if u.path == '/api/kirana-wa/masuk':
                return self._jawab(200, terima(conn, badan))
            if u.path == '/api/kirana-wa/terkirim':
                lapor_terkirim(conn, badan)
                return self._jawab(200, {})
            if u.path == '/api/kirana-wa/status':
                keadaan(conn, 'kabar_gerbang', {'wa': badan.get('wa'), 'versi': badan.get('versi'),
                                                 'dicatat': waktu.iso(waktu.sekarang())})
                return self._jawab(200, {'minta_kode': False})
            self._jawab(404, {'galat': 'tidak ada'})
        finally:
            conn.close()


def nilai_rasa(teks, kutip, buka=None, otak_fn=None):
    """Jalan di utas latar: model menalar kiriman yang dinilai, lalu kabar hasilnya (alat/rasa.py)."""
    from alat import rasa
    conn = (buka or db.buka)()
    try:
        try:
            from alat.otak import buat_otak
            o = (otak_fn or buat_otak)('umum')
        except Exception:                            # noqa: BLE001
            o = None
        r = rasa.tangani(conn, teks, kutipan=kutip, otak=o)
        if r:
            kabarkan(conn, r[0], AKUN_LILY if r[1] == 'lily' else AKUN_UTAMA)
    finally:
        conn.close()


def mulai_rasa(teks, kutip):
    import threading
    threading.Thread(target=nilai_rasa, args=(teks, kutip), daemon=True).start()


def mulai_balik_kaizen(jalankan=None):
    """Proses terpisah (revert + tes + pasang butuh beberapa menit; layan tidak boleh tertahan). Hasilnya dikabarkan proses itu."""
    import subprocess
    (jalankan or subprocess.Popen)([sys.executable, '-m', 'alat.sesi_kaizen', 'balik'], cwd=AKAR, start_new_session=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 'BALIK KAIZEN diproses: perubahan kaizen terakhir dikembalikan, diuji, lalu dipasang. Kabar hasilnya menyusul (±3 menit).'


def terima(conn, p):
    """Satu pesan WA pemilik (gerbang hanya meneruskan nomor izin). ID ganda diabaikan."""
    pid, nomor = str(p.get('id') or ''), str(p.get('nomor') or '')
    if not pid or not nomor:
        return {}
    if conn.execute('SELECT 1 FROM kabar_masuk WHERE id = ?', (pid,)).fetchone():
        return {}
    pemilik = keadaan(conn, KUNCI_NOMOR)
    if pemilik and nomor != pemilik:                 # 22 Des: Melati juga melayani operator horor; hanya pemilik yang memerintah
        return {}                                    # mesin nicho dan menerima kabarnya (dulu nomor terakhir yang masuk menang)
    kutip = p.get('kutipan') or ''                   # 28 Nov: pesan yang di-reply pemilik (pemilik: "pake sistem reply aja ga sih?")
    kutip = str((kutip.get('teks') or '') if isinstance(kutip, dict) else kutip).strip()    # gerbang mengirim {'id', 'teks'}
    conn.execute('INSERT INTO kabar_masuk (id, waktu, teks, kutipan) VALUES (?, ?, ?, ?)',
                 (pid, waktu.iso(waktu.sekarang()), (p.get('teks') or '')[:500], kutip[:1500] or None))
    conn.commit()
    if not pemilik:
        keadaan(conn, KUNCI_NOMOR, nomor)                 # nomor pemilik dipelajari dari pesan masuk PERTAMA, lalu terkunci
    teks = (p.get('teks') or '').strip()
    from alat import rasa
    m = re.match(r'(kirim|lewati)\s+lily\s+(\d+)\b', teks.lower())       # 24 Nov: persetujuan jawaban komentar Lily
    if m:
        if m.group(1) == 'lewati':                     # 28 Nov: yang ditolak pemilik = contoh jelek otomatis
            try:
                rasa.tolak_jawab_lily(m.group(2))
            except Exception:                        # noqa: BLE001
                pass
        kabarkan(conn, setuju_lily(int(m.group(2)), m.group(1) == 'lewati'), AKUN_LILY)
        return {}
    m = re.match(r'(tolak|jeda|lanjut)\s+lily\b', teks.lower())     # 24 Nov: saklar post Lily, didahulukan dari kartu nicho
    if m:
        if m.group(1) == 'tolak':
            try:
                rasa.tolak_post_lily()
            except Exception:                        # noqa: BLE001
                pass
        kabarkan(conn, saklar_lily(m.group(1)), AKUN_LILY)
        return {}
    if re.match(r'balik\s+kaizen\b', teks.lower()):     # 26 Nov (pemilik "setuju pengaman"): kembalikan kaizen terakhir
        kabarkan(conn, mulai_balik_kaizen())
        return {}
    if rasa.POLA.match(teks):                           # 26 Nov rasa pemilik; 28 Nov sasarannya ditalar model di latar (10-30 dtk)
        mulai_rasa(teks, kutip)
        return {}
    from alat import usulan
    balasan_usulan = usulan.jawab(conn, teks)          # kartu usulan nicho (1/2/3, kirim, tolak) didahulukan
    if balasan_usulan:
        kabarkan(conn, balasan_usulan)
        return {}
    kata = re.sub(r'[^a-z ]', ' ', teks.lower()).split()
    soal_lab = bool(re.match(r'lab\b', teks.lower()) or AKUN_LAB in teks.lower())
    from alat import kirana
    rute = kirana.rute(teks)                               # perbaiki <masalah> · pasang · buang (alat/kirana.py)
    if rute:
        jawab, akun = kirana.tangani(conn, rute, lab=soal_lab), AKUN_LAB if soal_lab else AKUN_UTAMA
    elif soal_lab:
        from alat.lab import wa
        jawab, akun = wa.tangani_lab(conn, teks), AKUN_LAB
    elif not kata or kata[0] in PERINTAH:
        jawab, akun = jawab_perintah(conn, teks), AKUN_UTAMA
    else:                                                  # kalimat bebas -> obrolan ber-otak (jawaban menyusul)
        from alat.lab import wa
        jawab, akun = wa.ngobrol(conn, teks), AKUN_UTAMA
    if jawab:
        kabarkan(conn, jawab, akun)
    return {}


AKUN_LILY = 'goresanlily'


def saklar_lily(kata, jalur=None):
    """WA "tolak/jeda/lanjut lily" -> saklar.json yang dibaca persona/lily/harian.py (terpisah dari usulan nicho)."""
    jalur = jalur or os.path.join(os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily'), 'saklar.json')
    try:
        with open(jalur, encoding='utf-8') as f:
            s = json.load(f)
    except (OSError, ValueError):
        s = {}
    hari = waktu.sekarang().date().isoformat()
    if kata == 'tolak':
        s['tolak'], balas = hari, 'post Lily hari ini dibatalkan.'
    elif kata == 'jeda':
        s['jeda'], balas = True, 'post Lily dijeda sampai kamu tulis "lanjut lily".'
    else:
        s['jeda'] = False
        s.pop('tolak', None)
        balas = 'post Lily berjalan lagi.'
    f = os.open(jalur, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(f, 'w', encoding='utf-8') as h:
        json.dump(s, h)
    return balas


def setuju_lily(nomor, lewati=False, jalur=None):
    """WA "kirim lily 3" / "lewati lily 3" -> jawab.json (persona/lily/jawab.py mengirimnya di jalan berikutnya)."""
    jalur = jalur or os.path.join(os.environ.get('LILY_DIR', '/home/kerja/.config/threads-goresanlily'), 'jawab.json')
    try:
        with open(jalur, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return 'belum ada usulan jawaban Lily.'
    for x in d['usul']:
        if x.get('nomor') == nomor and x.get('status') == 'menunggu':
            x['status'] = 'dilewati' if lewati else 'disetujui'
            f = os.open(jalur, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(f, 'w', encoding='utf-8') as h:
                json.dump(d, h, ensure_ascii=False)
            return 'jawaban Lily #%d %s.' % (nomor, 'dilewati' if lewati else 'disetujui, dikirim sebentar lagi')
    return 'jawaban Lily #%d tidak ada atau sudah diputus.' % nomor


def layan(port=PORT, token=None):
    Layanan.token = token or baca_token()
    srv = ThreadingHTTPServer(('127.0.0.1', port), Layanan)
    srv.daemon_threads = True
    print('nicho-kabar mendengar 127.0.0.1:%d' % port, flush=True)
    srv.serve_forever()


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.kabar', description='kabar mesin Threads lewat gerbang WA Melati')
    sub = ap.add_subparsers(dest='perintah', required=True)
    s = sub.add_parser('layan')
    s.add_argument('--port', type=int, default=PORT)
    k = sub.add_parser('kirim')
    k.add_argument('teks')
    k.add_argument('--akun', default=AKUN_UTAMA)
    arg = ap.parse_args(argv)
    if arg.perintah == 'layan':
        layan(arg.port)
        return
    conn = db.buka()
    pid = kabarkan(conn, arg.teks, arg.akun)
    print('antre #%s' % pid if pid else 'ditahan')
    if not keadaan(conn, KUNCI_NOMOR):
        print('catatan: nomor WA pemilik belum diketahui; kabar menunggu sampai pemilik mengirim pesan ke saluran threads',
              file=sys.stderr)


if __name__ == '__main__':
    main()
