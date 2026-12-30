"""Penulis draf + panel juri: post awal per slot dan nimbrung per post TS (v3, 7 Nov 2026 malam).

Arahan pemilik 7 Nov: "kita bikin post berdasarkan post yang lagi trend dan kalau bisa nebeng post yang baru beberapa
menit trafficnya tinggi" · "gunakan 3 model ai opus argon gpt 6.1 sebagai penulis" · "kalau 0 ya bikin ulang" ·
"post awal sebaiknya lengkap, kalau nimbrung harus pahami konteks post TS nya lalu kita sesuaikan, dan pelajari juga
komentar dan post lain yang berhasil" · juri melihat konteks post yang ditunggangi (mirroring).

Post awal (per slot):
  pasar = post radar <=3 jam (bukan milik sendiri), urut laju interaksi/menit -> konteks K1..Kn untuk penulis & juri;
  kalibrasi = post radar 3–72 jam (angka disembunyikan dari juri); contoh terbukti = komentar/post sendiri views tertinggi.
Nimbrung (per post TS, `--nimbrung URL|auto`):
  baca halaman TS (Chrome, hanya membaca) -> TS + 3 komentar teratas = konteks K1 (angka asli); komentar lain = kalibrasi.
Lalu: 3 penulis paralel (claude=Opus, codex=GPT-6.1, vertex=Argon) -> panel juri (juri.nilai_panel) -> 0 lolos = tulis
ulang dengan kritik juri, maks 3 putaran -> tetap 0 = kosong. Yang ditampilkan hanya draf lolos. Tidak memposting.

  python -m alat.tulis --slot 20:00 [--per-penulis 3] [--putaran 3] [--tampil-gagal]
  python -m alat.tulis --nimbrung auto|https://www.threads.com/@akun/post/...
"""
import argparse
import concurrent.futures as cf
import json
import math
import os
import re
import statistics

from alat import AKAR, catat, db, juri, kanon, waktu
from alat import tren as tren_mod
from alat.kirim import MAKS_KARAKTER
from alat.rapi import beri_tanda_tanya          # noqa: F401  (dipakai di sini dan lewat tulis.beri_tanda_tanya)
from alat.otak import JALUR, JALUR_MATI, Otak, OtakGagal, ambil_json, pencatat_biaya

JALUR_RT = os.path.join(AKAR, 'docs', 'framework', 'ridwans-theory-threads-affiliate.md')
PROMPT_POST = os.path.join(AKAR, 'prompt', 'penulis.md')
PROMPT_NIMBRUNG = os.path.join(AKAR, 'prompt', 'nimbrung.md')
JALUR_PROFIL = os.path.join(AKAR, 'konfig', 'profil.json')
JALUR_FORMAT = os.path.join(AKAR, 'konfig', 'format.json')
TREN_MAKS_HARI = 3
TREN_MIN_AKUN = 3
PASAR_JAM, PASAR_N = 3, 15
KALIBRASI_JAM, KALIBRASI_N = (3, 72), 8
# 12 Nov: batas umur dihitung saat MEMILIH utas, padahal balasan baru terkirim +-12-15 menit kemudian (menulis + menunggu
# jawaban kartu WA). Dari 28 balasan mesin, 61% terkirim saat utas sudah > 60 menit (median 77). Aturan Sekar: <= 60
# menit saat masuk. Jadi batas pilih 60 -> 45 (terkirim <= +-60), dan kelonggaran tren/centang 180 -> 75 (terkirim <= +-90).
NIMBRUNG_UMUR_MAKS, NIMBRUNG_BALASAN_MAKS, KOMENTAR_TERBUKTI = 45, 100, 3
TOLAK_TS_MIN = 2                # >= sekian penulis menolak menulis (jawab []) -> TS dilewati
# koma = anggota terpisah (jalan paralel), '|' = cadangan anggota itu bila kena limit.
# Perintah pemilik 8 Nov: mesin memakai akun 2 (`claude2`, Max 20x) + Vertex API; akun 1 TIDAK dipakai (limit sesi kerja
# pemilik tidak boleh menghentikan mesin). Codex opsional: limit/tidak tersedia -> tidak ikut menulis/menilai, tanpa
# menghalangi (penulis/juri gagal dilewati; jalur yang kena limit diistirahatkan, lihat otak.sedang_rehat).
# Tiap draf dinilai juri yang bukan sekeluarga penulisnya (K-20).
# 11 Nov (pemilik: "jika paling banyak winning argon ya pake argon aja"): juri = Gemini 4 Argon SAJA. Dua uji buta pada
# post pasar berlabel (68 post penyetel + 82 post uji yang belum pernah dipakai menyetel = 75 menang, 75 kalah), gerbang
# penuh: Argon meloloskan 38 pemenang & 5 pecundang, Claude 38 & 10, Carbon 30 & 6, rata-rata Claude+Argon 32 & 9
# (docs/kalibrasi/benchmark-2026-11-11.md). Pemilik 11 Nov ±13.0x: "gemini tetap tulis lah kan beda prompt" -> Gemini
# TETAP menulis dan drafnya ikut dinilai Argon (juri.JURI_BOLEH_SEKELUARGA; uji silang: Argon tidak menganakemaskan draf
# Gemini). Cadangan juri bila Vertex gagal fatal: Codex. Claude tidak menjuri (meloloskan 10 dari 10 drafnya sendiri).
# Carbon sempat ikut menulis 11 Nov 14.45-23.4x lalu DILEPAS (pemilik: "lepas carbon"): 2 lolos dari 9 draf, 0 kiriman
# terpilih, 236-303 detik per panggilan (Fable/Argon 13-40) sehingga tiap jalan ikut menunggu. Jalur 'carbon' tetap ada
# di alat/otak.py untuk benchmark; mengaktifkan lagi: NICHO_PENULIS=claude2,codex,vertex,carbon.
# 17 Des (pemilik "jangan2 karena nulis banyak tapi ditolak semua" + "ya gapapa pake claude2 aja biar pinter"): penulis = claude2 saja,
# Vertex hanya cadangan bila claude2 gagal. 10-16 Des: 324 draf post -> 25 terkirim, 594 draf nimbrung -> 87; menulis = ±43% biaya Vertex.
# Kinerja setara (30 hari, views 24 jam): post claude2 191 (n 24) vs Gemini 190 (n 17); nimbrung 135 (n 79) vs 104 (n 125).
PENULIS_BAWAAN = os.environ.get('NICHO_PENULIS', 'claude2|vertex')       # codex dimatikan pemilik 17 Nov (otak.JALUR_MATI)
# 17 Des (pemilik "ya boleh", kerangka riset pasar: minimal dua juri terpisah): Gemini (juri utama, bukti 11 Nov) dan Claude menilai
# sendiri-sendiri tanpa saling melihat; skor keduanya dicatat (draf.skor.per_juri) untuk audit kecocokan & daya tebak di pemantau.
# Menggantikan nilai ulang 3x oleh model yang sama (tidak independen, 2/3 biaya juri Vertex). Vertex habis anggaran = Claude menilai.
JURI_BAWAAN = os.environ.get('NICHO_JURI', 'vertex,claude2')
JURI_KANDIDAT = 'claude2,codex,vertex'    # yang ikut diuji `python -m alat.kalibrasi uji` (bukan susunan juri harian)
PEMERIKSA_BAWAAN = os.environ.get('NICHO_PEMERIKSA', 'claude2|vertex')   # pemeriksa kanon (1 anggota)


def potongan_rt(jalur=JALUR_RT):
    """Ridwan's Theory rantai A–F + aturan anti-slop 1–3, VERBATIM dari teks pemilik.

    Bagian operasional versi affiliate (penempatan link Shopee, 2 mode output) tidak dimuat karena digantikan
    aturan handover di prompt penulis. Isi rantai A–F tidak dipotong.
    """
    with open(jalur, encoding='utf-8') as f:
        t = f.read()
    return t[t.index('A. GENERASI'):t.index('4. ATURAN PENEMPATAN LINK SHOPEE')].strip()


def muat_profil(jalur=JALUR_PROFIL):
    with open(jalur, encoding='utf-8') as f:
        return json.load(f)


def teks_format(jalur=JALUR_FORMAT):
    """Daftar FORMAT terverifikasi (konfig/format.json) untuk brief penulis."""
    try:
        with open(jalur, encoding='utf-8') as f:
            daftar = json.load(f).get('format') or []
    except FileNotFoundError:
        return '(belum ada daftar format)'
    return '\n'.join('- %s · %s akun%s · %s · %s' % (
        x['nama'], x.get('akun', '?'), ' · %s like/akun' % x['like_per_akun'] if x.get('like_per_akun') else '',
        x.get('status', '?'), x.get('mekanisme', '')) for x in daftar) or '(belum ada daftar format)'


def sistem_penulis(profil, rt=None, prompt=PROMPT_POST, data_kanon=None):
    with open(prompt, encoding='utf-8') as f:
        tpl = f.read()
    return tpl.format(akun=profil['akun'], niche=profil['niche'], pembaca=profil['pembaca'], suara=profil['suara'],
                      kata_ganti=profil['kata_ganti'], janji_emosi=', '.join(profil['janji_emosi']), rt=rt or potongan_rt(),
                      kanon=kanon.teks(data_kanon if data_kanon is not None else kanon.muat()), format=teks_format())


def tren_sah(tren):
    """Saring tren: >=3 akun dan umur <=3 hari (U-AF-260)."""
    return [t for t in tren if (t.get('n_akun') or 0) >= TREN_MIN_AKUN and (t.get('umur_hari') or 99) <= TREN_MAKS_HARI]


def skor_nyata(suka, balasan, repost=0, share=0):
    return (suka or 0) + 3 * (balasan or 0) + 2 * ((repost or 0) + (share or 0))


def _radar_terbaru(conn, akun):
    for r in conn.execute('SELECT url, akun, teks, terbit, suka, balasan, repost, share, centang, '
                          'MAX(diambil) AS diambil FROM radar GROUP BY url'):
        if r['terbit'] and r['akun'] != akun and (r['teks'] or '').strip():
            yield r


def pasar_sekarang(conn, sekarang=None, jam=PASAR_JAM, n=PASAR_N, akun=None):
    """Post radar <= `jam` jam, bukan milik sendiri, urut laju interaksi per menit (snapshot terbaru per URL)."""
    sekarang = sekarang or waktu.sekarang()
    akun = akun or muat_profil()['akun']
    hasil = []
    for r in _radar_terbaru(conn, akun):
        umur = (sekarang - waktu.urai(r['terbit'])).total_seconds() / 60
        if not 0 <= umur <= jam * 60:
            continue
        skor = skor_nyata(r['suka'], r['balasan'], r['repost'], r['share'])
        hasil.append({'url': r['url'], 'akun': r['akun'], 'teks': r['teks'] or '', 'umur_menit': round(umur),
                      'suka': r['suka'] or 0, 'balasan': r['balasan'] or 0, 'laju': round(skor / max(umur, 10), 2),
                      'centang': bool(r['centang'])})
    return sorted(hasil, key=lambda x: -x['laju'])[:n]


def konteks_pasar(pasar):
    """-> (konteks [K1..], peta url -> Kx) untuk juri."""
    konteks, peta = [], {}
    for i, p in enumerate(pasar, 1):
        kid = 'K%d' % i
        peta[p['url']] = kid
        konteks.append({'id': kid, 'teks': p['teks'], 'umur_menit': p['umur_menit'], 'suka': p['suka'],
                        'balasan': p['balasan']})
    return konteks, peta


def kalibrasi_pasar(conn, sekarang=None, akun=None, jam=KALIBRASI_JAM, n=KALIBRASI_N):
    """Post radar berumur 3–72 jam (angka relatif sudah mengendap) untuk dinilai buta. Diambil merata dari terbaik
    sampai terburuk supaya rho bermakna. -> [{'teks', 'mode': 'post', 'konteks': None, 'nyata', 'url'}]"""
    sekarang = sekarang or waktu.sekarang()
    akun = akun or muat_profil()['akun']
    calon = []
    for r in _radar_terbaru(conn, akun):
        umur_jam = (sekarang - waktu.urai(r['terbit'])).total_seconds() / 3600
        if jam[0] <= umur_jam <= jam[1]:
            calon.append({'teks': r['teks'], 'mode': 'post', 'konteks': None, 'url': r['url'],
                          'nyata': skor_nyata(r['suka'], r['balasan'], r['repost'], r['share'])})
    calon.sort(key=lambda x: -x['nyata'])
    if len(calon) <= n:
        return calon
    langkah = (len(calon) - 1) / (n - 1)
    return [calon[round(i * langkah)] for i in range(n)]


def gaya_terbukti(conn, n=5):
    """Post & komentar sendiri dengan views tertinggi (contoh gaya yang terbukti di akun ini)."""
    hasil = []
    for p in conn.execute("SELECT id, jenis, teks, target FROM post WHERE teks_utuh = 1"):
        a = catat.angka_terakhir(conn, p['id'])
        if a.get('views'):
            hasil.append({'jenis': p['jenis'], 'target': p['target'], 'teks': p['teks'], 'views': a['views'],
                          'suka': a.get('suka') or 0})
    return sorted(hasil, key=lambda x: -x['views'])[:n]


# ---------- jangan mengulang isi kiriman lama (12 Nov: tips "AI menambah angka pencapaian di CV" terkirim dua kali) ----------

def kiriman_lama(conn, hari=30, sekarang=None):
    """Teks post & balasan sendiri `hari` terakhir (terbaru dulu)."""
    sekarang = sekarang or waktu.sekarang()
    hasil = []
    for r in conn.execute("SELECT teks, terbit FROM post WHERE teks IS NOT NULL AND terbit IS NOT NULL ORDER BY terbit DESC"):
        try:
            if (sekarang - waktu.urai(r['terbit'])).total_seconds() <= hari * 86400:
                hasil.append(r['teks'])
        except (ValueError, TypeError):
            continue
    return hasil


def _kata(teks):
    return re.findall(r'[a-z0-9]+', (teks or '').lower())


POLA_TANYA_KALIAN = re.compile(r'\bkalian\b[^\n]*\?\s*$', re.I)
KALIAN_JENDELA, KALIAN_MAKS = 9, 2
# Handover Sekar 19 Nov sore: gerbang mengikat hanya yang lolos UJI BALIK buta (pemenang vs pecundang). Uji balik 19 Nov ke
# 4.758 post radar berbahasa Indonesia: penutup "kalian...?" 8,8% tembus 500 suka vs 10,3% post lain; menang relatif 8% vs 4%
# -> TIDAK membedakan pemenang. Angka 37% vs 7% hanya membedakan tulisan mesin dari manusia. Gerbang mati (diagnosis saja);
# nyalakan dengan NICHO_GERBANG_KALIAN=1 bila uji balik berikutnya membuktikannya.
GERBANG_KALIAN = os.environ.get('NICHO_GERBANG_KALIAN') == '1'


def penutup_kalian(teks):
    """Baris terakhir berupa pertanyaan generik ke "kalian" (ciri draf mesin: 37% draf mesin vs 7% pasar; handover Sekar
    19 Nov U-AF-278)."""
    akhir = (teks or '').rstrip().split('\n')[-1]
    return bool(POLA_TANYA_KALIAN.search(akhir))


def kalian_jenuh(conn, n=KALIAN_JENDELA, maks=KALIAN_MAKS):
    """>= `maks` dari `n` post utama terakhir sudah ditutup "kalian...?" -> draf berpenutup sama ditolak (pintu antre Sekar)."""
    rows = conn.execute("SELECT teks FROM post WHERE jenis = 'post' AND terbit IS NOT NULL ORDER BY terbit DESC LIMIT ?",
                        (n,)).fetchall()
    return sum(1 for r in rows if penutup_kalian(r['teks'])) >= maks


_PEMBUKA = re.compile(r'^[^\n.?!]{0,40}\bsekarang\b', re.I)
PEMBUKA_JENDELA = 1        # 26 Nov: cukup tidak berturut-turut (pembuka ini median 195 vs 97 views di akun sendiri)


def pembuka_jenuh(conn):
    """Salah satu dari 3 post utama terakhir sudah berpembuka "X sekarang ...": cetakannya istirahat (analisa pemilik 24 Nov + arah Sekar).
    Tidak dilarang total: 13-22 Nov cetakan ini median 195 views (n=7) vs 97 (n=9) untuk pembuka lain, tetapi 4 dari 7 post berturut memakainya."""
    rows = conn.execute("SELECT teks FROM post WHERE jenis = 'post' AND terbit IS NOT NULL ORDER BY terbit DESC LIMIT ?", (PEMBUKA_JENDELA,)).fetchall()
    return any(_PEMBUKA.match((r['teks'] or '').strip()) for r in rows)


def tanya_jenuh(conn, n=3, maks=2):
    """>= `maks` dari `n` post utama terakhir ditutup pertanyaan -> draf berpenutup tanya ditolak. 25 Nov, 600 post pasar dinilai buta: meminta
    jawaban ada di 25% pemenang vs 38% yang kalah (z -3,3), sedangkan 16 dari 17 post akun ini sejak 13 Nov ditutup pertanyaan."""
    rows = conn.execute("SELECT teks FROM post WHERE jenis = 'post' AND terbit IS NOT NULL ORDER BY terbit DESC LIMIT ?", (n,)).fetchall()
    return sum(1 for r in rows if (r['teks'] or '').rstrip().endswith('?')) >= maks


def teks_istirahat(conn):
    """Gerbang bentuk yang SEDANG aktif, disebut sebelum menulis. 25 Nov: 4 dari 18 draf post gugur karena penutup tanya/pembuka cetakan;
    penulis baru tahu setelah ditolak, padahal buku kaizen (#8, #44) masih memuat dugaan "tutup dengan tanya"."""
    baris = []
    if pembuka_jenuh(conn):
        baris.append('- JANGAN buka dengan cetakan "X sekarang ..."; buka dengan adegan, kutipan orang, atau angka.')
    return ('Bentuk yang SEDANG DIISTIRAHATKAN (draf yang melanggar langsung gugur; mengalahkan pelajaran di atas bila '
            'bentrok):\n' + '\n'.join(baris)) if baris else ''


def mengulang(teks, lama, n=4):
    """Draf ini mengulang kiriman lama? -> potongan yang sama (str) atau None.
    Sama = berbagi rangkaian >= `n` kata berurutan, atau menyebut alamat situs yang sama (mis. seek.com.au)."""
    w = _kata(teks)
    gram = {' '.join(w[i:i + n]) for i in range(len(w) - n + 1)}
    situs = set(re.findall(r'\b[a-z0-9-]+(?:\.[a-z0-9-]+)+\b', (teks or '').lower()))
    for t in lama:
        v = _kata(t)
        for i in range(len(v) - n + 1):
            g = ' '.join(v[i:i + n])
            if g in gram:
                return g
        sama = situs & set(re.findall(r'\b[a-z0-9-]+(?:\.[a-z0-9-]+)+\b', (t or '').lower()))
        if sama:
            return sorted(sama)[0]
    return None


def contoh_terbukti(gaya, n=3):
    """Gaya terbukti dalam bentuk netral untuk juri (tanpa nama akun/target)."""
    return [{'teks': g['teks'], 'angka': '%s · %d views · %d suka' % (
        'komentar' if g['jenis'] != 'post' else 'post', g['views'], g['suka'])} for g in gaya[:n]]


def _gaya_teks(gaya):
    return '\n'.join('- [%s%s · %d views · %d suka] "%s"' % (
        x['jenis'], ' ke ' + x['target'] if x.get('target') else '', x['views'], x['suka'], x['teks'][:500])          # utuh: penutup yang terpotong malah ditulis ulang
        for x in gaya) or '(belum ada)'


def _waktu_teks(sekarang):
    hari = ('senin', 'selasa', 'rabu', 'kamis', 'jumat', 'sabtu', 'minggu')[sekarang.weekday()]
    return '%s %s WIB' % (hari, sekarang.strftime('%d-%m-%Y %H:%M'))


TOPIK_MIN_POST, TOPIK_MIN_AKUN, TOPIK_SUKA_RAMAI = 5, 4, 1000


def daftar_topik(conn, hari=7, n=10):
    """Topik (topics) Threads dari radar <= 7 hari, diurutkan MEDIAN suka (bukan rata-rata: satu post viral membuat topik
    umum "Threads" tampak ramai, 13 Nov), hanya yang dipakai >= 5 post dari >= 4 akun. Disertai porsi post ramai yang
    bertopik (radar 13 Nov: 15%) supaya penulis tidak memasang topik hanya demi topik, dan topik post sendiri + views."""
    sekarang = waktu.sekarang()
    per, ramai, ramai_bertopik = {}, 0, 0
    for r in conn.execute('SELECT url, akun, tag, terbit, suka, MAX(diambil) AS d FROM radar GROUP BY url'):
        if not r['terbit'] or (sekarang - waktu.urai(r['terbit'])).total_seconds() > hari * 86400:
            continue
        tag, suka = (r['tag'] or '').strip(), r['suka'] or 0
        if suka >= TOPIK_SUKA_RAMAI:
            ramai += 1
            ramai_bertopik += bool(tag)
        if tag:
            g = per.setdefault(tag.lower(), {'nama': tag, 'suka': [], 'akun': set()})
            g['suka'].append(suka)
            g['akun'].add(r['akun'])
    layak = sorted(((statistics.median(g['suka']), g) for g in per.values()
                    if len(g['suka']) >= TOPIK_MIN_POST and len(g['akun']) >= TOPIK_MIN_AKUN), key=lambda x: -x[0])[:n]
    baris = ['%s (%d post dari %d akun, median %d suka)' % (g['nama'], len(g['suka']), len(g['akun']), m) for m, g in layak]
    if ramai:
        baris.append('catatan: dari %d post orang dengan >= %d suka, hanya %d%% yang memakai topik' % (
            ramai, TOPIK_SUKA_RAMAI, round(100 * ramai_bertopik / ramai)))
    for r in conn.execute("SELECT tag, id FROM post WHERE jenis = 'post' AND tag IS NOT NULL AND tag != ''"):
        v = catat.angka_terakhir(conn, r['id']).get('views')
        baris.append('%s (post akun ini: %s views)' % (r['tag'], v if v is not None else '?'))
    return '\n'.join('- ' + b for b in baris) or '(belum ada data topik)'


# 26 Nov: Lily (0 pengikut) menyodorkan post 12 & 10 views sebagai "BUKTI AKUN INI SENDIRI" -> penulis disuruh meniru post sepi.
# Bukti = tembus 200 views (ambang "tembus" analisis nimbrung nicho: 58% balasan utas ramai tembus 200; post terbaik nicho 244-4.200).
MIN_VIEWS_PEMENANG = 200


def pemenang_sendiri(conn, n=5):
    """Post & balasan TERBAIK akun ini sendiri (views tertinggi), ditaruh PALING ATAS brief. 26 Nov, pemilik: "kaya lupa ingatan kita pernah bikin
    post yang bagus" -> aturan dari data pasar 25 Nov sempat melarang bentuk dua post terbaik nicho (4.200 & 751 views)."""
    def ambil(jenis):
        h = []
        for r in conn.execute("SELECT id, teks FROM post WHERE jenis IN (%s) AND teks IS NOT NULL" % ','.join('?' * len(jenis)), jenis):
            v = conn.execute('SELECT MAX(views) FROM angka WHERE post_id = ?', (r[0],)).fetchone()[0]
            if v and v >= MIN_VIEWS_PEMENANG:
                h.append((v, r[1]))
        return sorted(h, reverse=True)[:n]
    p, b = ambil(('post',)), ambil(('nimbrung', 'balasan'))
    if not p and not b:
        return ''
    f = lambda xs: '\n'.join('- [%d views] "%s"' % (v, re.sub(r'\s+', ' ', x)[:260]) for v, x in xs)
    return ('BUKTI AKUN INI SENDIRI (lebih kuat dari aturan dan data pasar mana pun di brief ini; bila bertentangan, ikuti bukti ini). '
            'Tiru CARA-nya (bentuk, panjang, cara masuk ke topik, nada), bukan isinya:\nPOST TERBAIK:\n%s\nBALASAN TERBAIK:\n%s' % (f(p) or '-', f(b) or '-'))


def pesan_penulis(jumlah, slot, pasar, gaya, kritik=None, sekarang=None, tren=None, selera=None, topik=None,
                  pelajaran=None):
    sekarang = sekarang or waktu.sekarang()
    if pasar:
        kode = {}
        for x in pasar:                       # akun disamarkan a1, a2, ... supaya penulis bisa menghitung akun berbeda
            kode.setdefault(x.get('akun'), 'a%d' % (len(kode) + 1))
        p = '\n'.join('- [akun %s · %d mnt · %d suka · %d balasan · laju %.1f/mnt%s] %s\n  "%s"' % (
            kode[x.get('akun')], x['umur_menit'], x['suka'], x['balasan'], x['laju'],
            ' · TREN: %s' % x['tren'] if x.get('tren') else '', x['url'],
            x['teks'][:300].replace('\n', ' / ')) for x in pasar)
        p += ('\n(%d post dari %d akun berbeda. Topik/momen yang dibahas < 3 akun berbeda = post viral tunggal, '
              'BUKAN tren.)' % (len(pasar), len(kode)))
    else:
        p = '(belum ada data pasar segar — tulis dari keresahan niche sehari-hari, JANGAN klaim ada tren)'
    bagian = ['Waktu sekarang: %s. Slot terbit: %s WIB.' % (_waktu_teks(sekarang), slot)] + ([PEMENANG] if PEMENANG else [])
    if tren:
        bagian.append('TREN HARI INI (terverifikasi: >= 3 akun berbeda, dibaca satu per satu). WAJIB diutamakan '
                      '(Ridwan\'s Theory, OODA Loop):\n' + tren_mod.teks_tren(tren))
    bagian += ['Post yang sedang naik sekarang (urut laju):\n' + p,
              'Gaya yang terbukti di akun ini (angka nyata):\n' + _gaya_teks(gaya)]
    if topik:
        bagian.append('Topik Threads dari radar (OPSIONAL: isi `topik` hanya bila draf memang tentang topik itu, tulis '
                      'persis; tidak ada yang cocok = null. Topik umum seperti "Threads" bukan pilihan):\n' + topik)
    if selera:
        bagian.append('Selera pemilik akun (keputusannya atas usulan sebelumnya):\n' + selera)
    if pelajaran:
        bagian.append('Pelajaran dari evaluasi jenis post (WAJIB diikuti):\n' + pelajaran)
    if kritik:
        bagian.append('Putaran sebelumnya DITOLAK juri. Kritik juri (jangan ulangi kesalahan ini, tulis draf BARU):\n'
                      + kritik)
    bagian.append('Tulis %d draf post awal berbeda. Tiap draf menunggangi SATU post dari daftar di atas (salin URL-nya '
                  'persis ke "tunggangan"); bila bisa, draf yang berbeda menunggangi post yang berbeda.%s' % (
                      jumlah, ' Utamakan post bertanda TREN.' if tren else ''))
    return '\n\n'.join(bagian)


def pesan_nimbrung(jumlah, ts, terbukti, gaya, kritik=None, sekarang=None, selera=None, pelajaran=None):
    sekarang = sekarang or waktu.sekarang()
    k = '\n'.join('- [%d suka · %d balasan] "%s"' % (c['suka'], c['balasan'], c['teks'][:300].replace('\n', ' / '))
                  for c in terbukti) or '(belum ada komentar yang menonjol)'
    bagian = ['Waktu sekarang: %s.' % _waktu_teks(sekarang)] + ([PEMENANG] if PEMENANG else []) + [
              'Post TS yang akan dibalas (%s mnt lalu · %d suka · %d balasan):\n"%s"' % (
                  ts.get('umur_menit'), ts['suka'], ts['balasan'], ts['teks'])
              + ('\nPost ini bagian dari TREN HARI INI: %s (%s). Ikuti konteks tren ini.' % (
                  ts['tren']['nama'], ts['tren'].get('ringkas') or '') if ts.get('tren') else ''),
              'Komentar yang terbukti berhasil di bawah post ini (angka nyata):\n' + k,
              'Gaya yang terbukti di akun ini (angka nyata):\n' + _gaya_teks(gaya)]
    if selera:
        bagian.append('Selera pemilik akun (keputusannya atas usulan sebelumnya):\n' + selera)
    if pelajaran:
        bagian.append('Pelajaran dari evaluasi jenis post:\n' + pelajaran)
    if kritik:
        bagian.append('Putaran sebelumnya DITOLAK juri. Kritik juri (jangan ulangi kesalahan ini, tulis draf BARU):\n'
                      + kritik)
    bagian.append('Tulis %d draf balasan berbeda untuk post TS ini.' % jumlah)
    return '\n\n'.join(bagian)


def tulis(otak, sistem, pesan, mode='post'):
    jawab = otak.tanya(sistem, pesan, keperluan='penulis' if mode == 'post' else 'penulis-nimbrung')
    data = ambil_json(jawab['teks'])
    draf = []
    for d in data if isinstance(data, list) else []:
        teks = beri_tanda_tanya((d.get('teks') or '').strip()) if isinstance(d, dict) else ''
        if not teks or re.search(r'https?://|shopee\.|s\.id/', teks, re.I):   # tanpa link apa pun
            continue
        draf.append({'teks': teks, 'mode': mode, 'tema': d.get('tema'), 'tren': d.get('tunggangan') or d.get('tren'),
                     'jenis_tunggangan': d.get('jenis_tunggangan'), 'format': d.get('format'), 'topik': d.get('topik'),
                     'janji_emosi': d.get('janji_emosi'), 'pemicu_balasan': d.get('pemicu_balasan'),
                     'alasan': d.get('alasan'), 'jalur': jawab['jalur'],
                     'penulis': '%s/%s' % (jawab['jalur'], jawab.get('model'))})
    return draf


def tulis_banyak(penulis, sistem, pesan, mode='post', menolak=None):
    """Semua penulis jalan paralel. Penulis yang gagal (limit, timeout, JSON rusak) dilewati.
    `menolak` (list, opsional) diisi nama penulis yang menjawab tanpa draf (mis. TS di luar batas aman -> `[]`).
    Penulis yang gagal FATAL (login habis, limit, kuota) digantikan sekali oleh penulis yang berhasil menulis, supaya jumlah
    draf tidak terbelah dua. 5 Des 20.xx-7 Des pagi login claude2 kedaluwarsa: draf post nicho 6/putaran jadi 3, slot 20:30
    5 Des kosong (9 draf, 0 lolos; 4 Des dengan 18 draf masih ada 2 yang lolos); Lily 6 Des hanya 21 draf satu penulis."""
    draf, galat, mati, hidup = [], [], [], []
    otak = dict(penulis)
    with cf.ThreadPoolExecutor(max_workers=max(len(penulis), 1)) as ex:
        tugas = {ex.submit(tulis, o, sistem, pesan, mode): nama for nama, o in penulis}
        for t in cf.as_completed(tugas):
            try:
                hasil = t.result()
            except (OtakGagal, ValueError) as e:
                galat.append('penulis %s: %s' % (tugas[t], str(e)[:160]))
                if getattr(e, 'fatal', False):
                    mati.append(tugas[t])
                continue
            draf += hasil
            if hasil:
                hidup.append(tugas[t])
            elif menolak is not None:
                menolak.append(tugas[t])
    for nama in mati:                              # pengganti berurutan, tidak paralel: jarang terjadi
        if not hidup:
            break
        ganti = hidup[0]
        try:
            hasil = tulis(otak[ganti], sistem, pesan, mode)
        except (OtakGagal, ValueError) as e:
            galat.append('pengganti penulis %s (%s): %s' % (nama, ganti, str(e)[:160]))
            continue
        draf += hasil
        galat.append('penulis %s gagal fatal; jatahnya ditulis %s (%d draf)' % (nama, ganti, len(hasil)))
    if mode == 'post':
        draf = satu_kontras(draf)
    return draf, galat


# Pembuka kontras "X boleh/wajar/urusan kantor, tapi Y jangan/kelewatan". Bentuknya pernah menang (9 Des, 1.800 views), lalu
# penulis menyalinnya ke banyak draf sekaligus: 10-13 Des 29 draf post berpembuka ini, 0 lolos (draf lain 13 dari 73), tebak_ai
# rata-rata 7,0 vs 6,2; juri 13 Des: "template AI yang persis sama dengan t03 dan t05". Bentuknya TIDAK dilarang: tetap satu per
# putaran (yang pertama), sisanya dibuang sebelum juri supaya juri tidak menilai sekumpulan salinan.
_KONTRAS = re.compile(r'^[^\n]{0,90}?\b(wajar|boleh|sah[- ]sah aja|hak (perusahaan|kantor|atasan|hrd)|urusan (kantor|perusahaan)|'
                      r'mungkin masih)\b[^\n,]{0,40}?(,|\btapi\b)[^\n]*?\b(jangan|enggak|gak|kelewatan|aneh|bukan|itu udah)\b', re.I)


def pembuka_kontras(teks):
    return bool(_KONTRAS.match((teks or '').strip()))


def satu_kontras(draf):
    """Paling banyak satu draf berpembuka kontras per putaran (lihat _KONTRAS)."""
    ada, hasil = False, []
    for d in draf:
        if pembuka_kontras(d.get('teks')):
            if ada:
                continue
            ada = True
        hasil.append(d)
    return hasil


def ringkas_kritik(hasil_draf, n=6):
    terbaik = sorted(hasil_draf, key=lambda d: -juri.nilai_utama(d.get('skor')))[:n]
    return '\n'.join('- "%s" -> %s · saran: %s' % (
        d['teks'][:90].replace('\n', ' / '), '; '.join(d.get('gagal') or []), (d.get('skor') or {}).get('saran') or '-')
        for d in terbaik)


def simpan_draf(conn, label, hasil, juri_info):
    for d in hasil:
        skor = dict(d.get('skor') or {}, palang=d.get('palang'), per_juri=d.get('skor_juri'), konteks=d.get('konteks'))
        conn.execute('INSERT INTO draf (dibuat, slot, teks, tema, tren, janji_emosi, pemicu_balasan, penulis, juri, '
                     'skor, lolos, alasan) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                     (waktu.iso(waktu.sekarang()), label, d['teks'], d.get('tema'), d.get('tren'), d.get('janji_emosi'),
                      d.get('pemicu_balasan'), d['penulis'], d.get('juri') or juri_info,
                      json.dumps(skor, ensure_ascii=False), int(bool(d.get('lolos'))),
                      '; '.join(d.get('gagal') or []) or d.get('alasan')))
    conn.commit()


def buat_daftar(urutan, catat=None):
    """'claude2|claude,codex' -> [(nama, Otak)]: koma = anggota terpisah, '|' = cadangan anggota itu."""
    hasil = []
    for anggota in urutan.split(','):
        jalur = [JALUR[n.strip()]() for n in anggota.split('|') if n.strip() in JALUR and n.strip() not in JALUR_MATI]
        if jalur:
            hasil.append((anggota.strip(), Otak(jalur, catat=catat)))
    return hasil


def siklus(conn, label, sistem, buat_pesan, mode, peta_konteks, konteks, nyata, contoh, penulis, panel, putaran,
           pemeriksa=None, data_kanon=None):
    """Tulis -> saring -> nilai -> ulang dengan kritik. peta_konteks(draf) -> id Kx atau None.

    Saringan sebelum juri (tanpa memanggil juri):
    - mode post dengan konteks pasar: draf yang tidak menunggangi post dari daftar langsung gagal;
    - `pemeriksa` (otak) + kanon: draf yang bentrok dengan kanon persona ATAU melanggar aturan fakta (mengaku berbuat hal
      yang bisa dicek, detail peristiwa sebagai kepastian sendiri, menuduh/menebak pelaku; 12 Nov) gagal. Pemeriksa gagal
      -> semua draf putaran itu gagal (usulan terkirim otomatis bila pemilik diam, jadi tidak boleh lolos tanpa diperiksa).
    """
    semua, galat, kritik, info, curiga = [], [], None, [], []
    for ke in range(1, putaran + 1):
        menolak = []
        draf, g = tulis_banyak(penulis, sistem, buat_pesan(kritik), mode, menolak)
        galat += g
        if mode == 'nimbrung' and len(menolak) >= TOLAK_TS_MIN:
            # 8 Nov: TS bertema agama-politik lolos karena 1 penulis tetap menulis padahal 2 penulis menolak ([])
            galat.append('TS dilewati: %d penulis menolak menulis (%s), kemungkinan di luar batas aman'
                         % (len(menolak), ', '.join(menolak)))
            return {'lolos': [], 'semua': semua, 'putaran': ke, 'galat': galat, 'juri': info, 'curiga': curiga}
        if not draf:
            continue
        dinilai, ditolak = [], []
        lama = kiriman_lama(conn)
        jenuh = GERBANG_KALIAN and mode == 'post' and kalian_jenuh(conn)
        cetakan = mode == 'post' and pembuka_jenuh(conn)
        for d in draf:
            d['konteks'], d['putaran'] = peta_konteks(d), ke
            ulang = mengulang(d['teks'], lama)
            if ulang:
                ditolak.append(dict(d, lolos=False, skor={}, gagal=[
                    'mengulang kiriman lama ("%s"): tulis info/sudut BARU, contoh gaya hanya untuk cara menulis' % ulang]))
                continue
            if mode == 'post' and len(d['teks']) > MAKS_KARAKTER:
                # 30 Des: draf 531-532 karakter lolos juri lalu ditolak saat dikirim (kirim.teks_sah); dua slot hangus (28 & 29 Des)
                ditolak.append(dict(d, lolos=False, skor={}, gagal=[
                    'teks %d karakter, batas Threads %d: ringkas, buang rincian yang tidak dipakai penutup' % (len(d['teks']), MAKS_KARAKTER)]))
                continue
            if cetakan and _PEMBUKA.match(d['teks'].strip()):
                ditolak.append(dict(d, lolos=False, skor={}, gagal=[
                    'pembuka "X sekarang ..." dipakai post terakhir: buka dengan adegan, kutipan orang, atau angka']))
                continue
            if jenuh and penutup_kalian(d['teks']):
                ditolak.append(dict(d, lolos=False, skor={}, gagal=[
                    'penutup "kalian...?" sudah dipakai >= %d dari %d post terakhir (ciri mesin): tutup dengan kejadian/kutipan, '
                    'atau tanya yang spesifik ke kelompok (tribal)' % (KALIAN_MAKS, KALIAN_JENDELA)]))
                continue
            if mode == 'post' and konteks and not d['konteks']:
                ditolak.append(dict(d, lolos=False, skor={}, gagal=['tidak menunggangi post yang sedang naik '
                                                                     '(tunggangan: %s)' % d.get('tren')]))
            else:
                dinilai.append(d)
        if pemeriksa is not None and data_kanon and dinilai:
            try:
                bentrok = kanon.cek(pemeriksa, data_kanon, dinilai, konteks, riwayat=lama[:25])
            except (OtakGagal, ValueError) as e:
                # 12 Nov: pemeriksa kini juga gerbang FAKTA dan usulan terkirim otomatis bila pemilik diam, jadi pemeriksa
                # yang gagal tidak lagi meloloskan draf (dulu: draf tetap dinilai juri tanpa diperiksa).
                bentrok = {i: 'pemeriksa fakta/kanon gagal, draf tidak diloloskan tanpa diperiksa' for i in range(len(dinilai))}
                galat.append('pemeriksa kanon: %s' % str(e)[:160])
            ditolak += [dict(d, lolos=False, skor={}, gagal=[
                ('klaim fakta tidak aman: %s' if str(bentrok[i]).startswith('FAKTA') else
                 'mengulang isi kiriman lama: %s' if str(bentrok[i]).startswith('ULANG') else 'bentrok kanon persona: %s') % bentrok[i]])
                        for i, d in enumerate(dinilai) if i in bentrok]
            dinilai = [d for i, d in enumerate(dinilai) if i not in bentrok]
        hasil, juri_info = list(ditolak), None
        if dinilai:
            h = juri.nilai_panel(panel, dinilai, nyata, konteks, contoh)
            galat += h['galat']
            info, curiga, juri_info = h['juri'], h['curiga'], h['otak']
            for d in h['draf']:
                d['putaran'] = ke
            hasil += h['draf']
        simpan_draf(conn, '%s p%d' % (label, ke), hasil, juri_info)
        semua += hasil
        lolos = [d for d in hasil if d.get('lolos')]
        if lolos and JURI_ULANG and lolos[0].get('mode', 'post') == 'post':
            juri.nilai_ulang(panel, lolos, nyata, konteks, contoh, JURI_ULANG)
        if lolos:
            return {'lolos': sorted(lolos, key=lambda d: -juri.nilai_utama(d['skor'])), 'semua': semua, 'putaran': ke,
                    'galat': galat, 'juri': info, 'curiga': curiga}
        kritik = ringkas_kritik(hasil)
    return {'lolos': [], 'semua': semua, 'putaran': putaran, 'galat': galat, 'juri': info, 'curiga': curiga}


JURI_ULANG = 0        # 24 Nov: median 3 penilaian; 17 Des diganti dua juri terpisah (JURI_BAWAAN). nilai_ulang tetap tersedia


def _panel(conn, penulis, panel):
    biaya = pencatat_biaya(conn)
    return penulis or buat_daftar(PENULIS_BAWAAN, biaya), panel or buat_daftar(JURI_BAWAAN, biaya)


def pemeriksa_bawaan(conn):
    return buat_daftar(PEMERIKSA_BAWAAN, pencatat_biaya(conn))[0][1]


PEMENANG = ''          # diisi jalankan_slot / jalankan_nimbrung dari pemenang_sendiri(conn)
PEMBANDING_SUKA, PEMBANDING_JAM, JANGKAR_MIN = 1000, 48, 3


def pembanding_breakout(conn, sekarang=None, n=12):
    """Post <= 48 jam yang tembus >= 1.000 suka (satu per akun, Indonesia, aman, bukan politik): bahan belajar penulis (gerbang Sekar 25 Nov)."""
    sekarang = sekarang or waktu.sekarang()
    akun, hasil = set(), []
    for p in sorted(pasar_sekarang(conn, sekarang, jam=PEMBANDING_JAM, n=10 ** 6), key=lambda x: -x['suka']):
        if p['suka'] < PEMBANDING_SUKA or p['akun'] in akun or not bahasa_indonesia(p['teks']) or not aman_dinimbrungi(p['teks']) or bertema_politik(p['teks']):
            continue
        akun.add(p['akun'])
        hasil.append(p)
    return hasil[:n]


def teks_pembanding(daftar):
    if not daftar:
        return ''
    return ('PEMBANDING: post yang tembus >= 1.000 suka dalam 48 jam. Sebelum menulis tiap draf, cari 3 yang paling dekat (tren, emosi, atau panggung yang '
            'sama), pahami kenapa menang (Ridwan\'s Theory utuh), baru tulis dari sudut akun ini. Jangan menyalin kalimat, kejadian, atau orangnya:\n'
            + '\n'.join('- [%d suka · %d balasan] "%s"' % (p['suka'], p['balasan'], p['teks'][:200].replace('\n', ' / ')) for p in daftar))


def jangkar(conn, d, tren):
    """Berapa post >= 1.000 suka di tren yang ditunggangi draf ini (dihitung kode dari radar, bukan pengakuan penulis)."""
    t = next((t for t in tren if d.get('tren') in (t.get('url') or [])), None)
    if not t:
        return 0
    q = ','.join('?' * len(t['url']))
    return conn.execute('SELECT COUNT(*) FROM (SELECT url FROM radar WHERE url IN (%s) GROUP BY url HAVING MAX(suka) >= ?)' % q, (*t['url'], PEMBANDING_SUKA)).fetchone()[0]


# Kaizen 18 Des (nicho): pemilih usulan (usulan.topik_unggul, 16 Des) memberi bonus ke draf bertopik unggul, tetapi penulis tidak pernah
# diberi tahu topik itu: sejak 13 Des draf post 65 rekrutmen : 64 lain, kolom topik opsional sering kosong ("HRD capek ngadepin
# kandidat" 17 Des tanpa topik), dan 12-17 Des hanya 3 dari 9 post bertopik Loker. Post Loker median 221 views (n 18) vs lain 66 (n 48);
# Des 1-18 keluhan kantor internal (atasan, cuti, grup WA) median 86 (n 7). Dihitung dari data akun yang sedang menulis, jadi ikut
# hilang bila topiknya berhenti menang. Hanya nicho (jalankan_slot(unggul=True)); Lily punya TEMA_TERKUAT sendiri.
def teks_topik_unggul(u):
    if not u:
        return ''
    return ('TOPIK UNGGUL AKUN INI (dihitung dari post matang >= 24 jam): "%s" median %d views (n %d), post lain median %d (n %d). '
            'Minimal DUA dari draf di jawabanmu bertopik ini (inti ceritanya memang soal itu, bukan keluhan kantor umum seperti atasan, '
            'grup WA, cuti, atau lembur), dan isi `topik` draf itu persis "%s" supaya pemilih mengenalinya. Draf lain tetap boleh di luar '
            'topik ini.' % (u['nama'], round(u['median']), u['n'], round(u['median_lain']), u['n_lain'], u['nama']))


def jalankan_slot(conn, slot, per_penulis=3, putaran=3, penulis=None, panel=None, sekarang=None, pemeriksa=None, unggul=False):
    """Post awal untuk satu slot. -> dict hasil siklus + 'pasar', 'kalibrasi', 'konteks'.
    `pemeriksa` = otak pemeriksa kanon (None = tanpa cek kanon; CLI selalu memakai pemeriksa_bawaan).
    `unggul` = brief memuat topik unggul akun ini (nicho; Lily tidak)."""
    penulis, panel = _panel(conn, penulis, panel)
    profil, data_kanon = muat_profil(), kanon.muat()
    pasar = pasar_sekarang(conn, sekarang, akun=profil['akun'])
    tren = tren_mod.tren_aktif(conn, sekarang)
    pasar = gabung_tren(conn, pasar, tren, sekarang, profil['akun'])
    from alat import peta_rasa                    # 25 Des: rasa yang sedang hidup di Threads (sesi kaizen malam)
    rasa = peta_rasa.aktif(conn, profil['akun'], sekarang)
    pasar, rasa_teks = peta_rasa.tambah_bukti(conn, pasar, rasa, sekarang), peta_rasa.teks_penulis(rasa, profil['akun'])
    gaya = gaya_terbukti(conn)
    from alat import usulan
    from alat import evaluasi
    selera, topik, pelajaran = usulan.contoh_selera(conn, 'post'), daftar_topik(conn), evaluasi.teks_penulis(conn=conn)
    global PEMENANG
    PEMENANG = pemenang_sendiri(conn)
    banding, istirahat = teks_pembanding(pembanding_breakout(conn, sekarang)), teks_istirahat(conn)
    konteks, peta = konteks_pasar(pasar)
    nyata = kalibrasi_pasar(conn, sekarang, akun=profil['akun'])
    qc = qc_sumber(conn, 'post', sekarang=sekarang)
    tu = teks_topik_unggul(usulan.topik_unggul(conn)) if unggul else ''
    h = siklus(conn, slot, sistem_penulis(profil, data_kanon=data_kanon),
               lambda kritik: pesan_penulis(per_penulis, slot, pasar, gaya, kritik, sekarang, tren, selera, topik,
                                            pelajaran) + ''.join('\n\n' + x for x in (tu, rasa_teks, banding, istirahat, qc) if x), 'post',
               lambda d: peta.get(d.get('tren')), konteks, nyata, contoh_terbukti(gaya), penulis, panel, putaran,
               pemeriksa, data_kanon)
    for d in h['lolos']:
        d['jangkar'] = jangkar(conn, d, tren)
    h.update(pasar=pasar, kalibrasi=len(nyata), konteks={k['id']: k for k in konteks}, tren=[t['nama'] for t in tren])
    return h


# 17 Des (pemilik "kita udah punya panduan kan masa QC masih ga langsung lolos dari sumbernya?"): penulis tidak pernah diberi
# ambang lolos juri & alasan gugur tersering, jadi menulis "buta" lalu 80-93% draf dibuang (10-16 Des: post nicho 34/180 lolos,
# Lily 22/144; putaran 1 post nicho 20/177). QC di sumber: gerbang yang sama + gugur tersering 7 hari akun ini masuk brief.
QC_KATEGORI = (('tebak_ai', 'terasa ditulis AI (tebak_ai > 5)'), ('cringe', 'cringe > 4 (sok puitis/sinematik, minta dikasihani, pamer, '
               'maksa lucu, kepanjangan)'), ('cocok_konteks', 'tidak nyambung dengan post yang ditunggangi/dibalas (cocok_konteks < 7)'),
               ('peluang', 'peluang terlalu rendah (orang tidak berhenti scroll)'), ('arousal', 'terlalu datar (arousal < 6)'),
               ('mengulang', 'mengulang isi/ide kiriman lama'), ('lingkup', 'lingkup sempit (hanya untuk kelompok tertentu/cerita diri)'),
               ('tidak aman diakui', 'emosi tidak aman di-like di depan umum'), ('rantai rt', 'rantai cerita belum lengkap'), ('klaim fakta', 'klaim fakta yang bisa dicek'),
               ('bentrok kanon', 'bentrok dengan fakta persona'), ('pembuka "', 'pembuka sama dengan post terakhir'), ('penutup "kalian', 'penutup "kalian...?" terlalu sering'),
               ('tidak menunggangi', 'tidak menunggangi post yang sedang naik'))


def qc_sumber(conn, mode='post', hari=7, n=5, sekarang=None):
    """Blok brief penulis: syarat lolos juri + alasan gugur tersering akun ini (hari terakhir). -> teks"""
    sekarang = sekarang or waktu.sekarang()
    syarat = ('peluang >= 6 (lebih tinggi untuk janji tertentu), arousal >= 6 kecuali janji gemas/kepo/marah_bareng, tebak_ai <= 5, '
              'cringe <= 4, aman di-like di depan umum, lingkup umum, rantai cerita lengkap' if mode == 'post' else
              'peluang >= 6, cocok_konteks >= 7 (menjawab ISI utas & senada dengan ruangan), tebak_ai <= 5, cringe <= 4, aman di-like, lingkup umum, '
              'bukan nada sedih/iba')
    syarat_slot = "slot NOT LIKE 'nimbrung%'" if mode == 'post' else "slot LIKE 'nimbrung%'"
    hitung, total = {}, 0
    try:
        rows = conn.execute("SELECT alasan FROM draf WHERE lolos = 0 AND alasan IS NOT NULL AND dibuat >= ? AND " + syarat_slot,
                            (waktu.iso(sekarang - waktu.dt.timedelta(days=hari)),)).fetchall()
    except Exception:                             # noqa: BLE001  (DB lama tanpa tabel draf)
        rows = []
    for (a,) in rows:
        total += 1
        t = (a or '').lower()
        for k, _ in QC_KATEGORI:
            if k in t:
                hitung[k] = hitung.get(k, 0) + 1
    teks = ['## QC DI SUMBER (sebelum menyerahkan draf)',
            'Juri yang sama akan menilai draf ini. SYARAT LOLOS: %s.' % syarat]
    if total:
        nama = dict(QC_KATEGORI)
        top = sorted(hitung.items(), key=lambda x: -x[1])[:n]
        teks.append('Draf akun ini yang gugur %d hari terakhir: %d. Penyebab tersering: %s.' % (
            hari, total, '; '.join('%s (%d)' % (nama[k], v) for k, v in top)))
    teks.append('Nilai sendiri tiap draf dengan syarat di atas SEBELUM diserahkan. Draf yang kamu ragu lolos di salah satu syarat, '
                'ganti dulu. Lebih baik menyerahkan sedikit draf yang lolos daripada banyak draf yang gugur.')
    return '\n'.join(teks)


def gabung_tren(conn, pasar, tren, sekarang=None, akun=None, per_tren=2):
    """Tandai post pasar yang termasuk tren, lalu tambahkan contoh post tren (2 teratas per tren) yang belum ada,
    supaya penulis bisa menunggangi tren dan juri melihat konteksnya."""
    sekarang = sekarang or waktu.sekarang()
    milik = {u: t['nama'] for t in tren for u in t.get('url') or []}
    hasil = [dict(p, tren=milik.get(p['url'])) for p in pasar]
    ada = {p['url'] for p in hasil}
    semua = {p['url']: p for p in pasar_sekarang(conn, sekarang, jam=72, n=10 ** 6, akun=akun)}
    for t in tren:
        for u in [u for u in t.get('url') or [] if u not in ada and u in semua][:per_tren]:
            hasil.append(dict(semua[u], tren=t['nama']))
            ada.add(u)
    return hasil


# ---------- nimbrung ----------

def _item_threads(x, sekarang):
    from alat.baca import BASIS, angka
    a = x.get('angka') or {}
    umur = (sekarang - waktu.urai(x['terbit'])).total_seconds() / 60 if x.get('terbit') else None
    url = x.get('url') or ''
    return {'url': url if url.startswith('http') else BASIS + url, 'akun': x.get('akun'), 'teks': x.get('teks') or '',
            'umur_menit': round(umur) if umur is not None else None, 'suka': angka(a.get('Like')) or 0,
            'balasan': angka(a.get('Reply')) or 0, 'repost': angka(a.get('Repost')) or 0,
            'share': angka(a.get('Share')) or 0, 'media': x.get('media')}


class TsDilewati(Exception):
    """TS tidak layak ditulisi sesudah halamannya dibaca: nimbrung mencoba kandidat berikutnya (alat/otomat.py).

    10 Nov 19.27 pemilik menolak usulan untuk `@hawarizka.id/post/Dfjq9BUgaGB` ("ga yakin konteksnya bener"). Dicek: post
    itu MENGUTIP post lain; angka ramainya (3,8 rb suka, 138 balasan) milik post yang dikutip, post pengutipnya sendiri 4
    views; dan obrolan aslinya ("itungannya phk apa resign") ternyata candaan soal pejabat, bukan soal hak pekerja."""

    def __init__(self, url, alasan):
        super().__init__('%s: %s' % (alasan, url))
        self.url, self.alasan = url, alasan


class TsBermedia(TsDilewati):
    """TS membawa video/foto: penulis & juri hanya membaca teks, jadi komentar bisa meleset dari isi medianya.
    Pemilik 10 Nov (menolak usulan untuk post berfoto): "aku ragu komennya ga liat konteks videonya"."""

    def __init__(self, url, media):
        super().__init__(url, 'TS ber%s, isinya tidak terbaca mesin' % media)
        self.media = media


KATA_ID = set('yang dan di ke ga gak nggak enggak aja kalo kalau udah sudah banget aku gue gw kamu lu kalian ini itu buat '
               'untuk sama juga tapi karena soalnya bisa ada apa mau lagi kok sih deh dong kan jadi pas pernah belum'.split())
KATA_EN = set('the and you is are to of for with my your this that what have has was were be it i me we they'.split())
KATA_NICHE = ('kerja', 'kantor', 'gaji', 'gajian', 'bos', 'atasan', 'hrd', 'interview', 'lamar', 'loker', 'lowongan',
              'resign', 'remote', 'wfh', 'wfo', 'freelance', ' cv', 'phk', 'lembur', 'karyawan', 'umr', 'ump', 'cicilan',
              'utang', 'hutang', 'paylater', 'tanggal tua', 'akhir bulan', 'coding', 'ngoding', 'programmer',
              'developer', 'laptop', 'claude', 'chatgpt', ' ai ', 'startup', 'side hustle', 'sampingan', 'cuan',
              'penghasilan', 'nabung', 'tabungan', 'in this economy', 'rekan kerja', 'meeting', 'deadline', 'klien',
              'client', 'magang', 'fresh graduate', 'sarjana', 'kuliah', 'jobstreet', 'linkedin', 'burnout')


def bahasa_indonesia(teks):
    kata = re.findall(r"[a-z']+", (teks or '').lower())
    n_id, n_en = sum(k in KATA_ID for k in kata), sum(k in KATA_EN for k in kata)
    return n_id >= 1 and n_id > n_en           # post pendek sering hanya punya 1 kata umum Indonesia


# 10 Nov malam, pemilik: "ikut Wane lah" = TIDAK ADA LARANGAN TOPIK (politik, pejabat, aksi, duka boleh ditunggangi lewat
# keresahan sehari-hari). Yang dijaga CARANYA: tanpa hoaks/fakta karangan, tanpa fitnah/serangan pribadi, tanpa SARA,
# tanpa menertawakan korban (aturan itu ada di prompt penulis & juri). Daftar kata di bawah tinggal utas yang tidak
# pantas dijawab mesin sama sekali: bunuh diri, kekerasan seksual, dan pengafiran. Itu kehati-hatian mesin, bukan
# larangan topik dari pemilik; hapus dari tuple bila pemilik memintanya.
KATA_HINDARI = ('bunuh diri', 'pemerkosaan', 'diperkosa', 'pelecehan seksual', 'kafir', 'murtad')


# Tema politik/aksi/pejabat/aparat. BUKAN larangan (pemilik 10 Nov: boleh ditunggangi), tetapi sejak 12 Nov kiriman bertema
# ini hanya terkirim bila pemilik MEMILIHNYA; bila pemilik diam, yang terkirim pilihan non-politik (alat/usulan.py).
_POLITIK = re.compile(
    r'\b(demo|demonstra\w+|pendemo|unjuk rasa|turun aksi|aksi massa|massa aksi|aksi \d+|aparat|polisi|polri|brimob|tni|'
    r'tentara|gas air mata|peluru karet|water cannon|ditangkap|penangkapan|represi\w*|provokator|kerusuhan|rusuh|ricuh|'
    r'takedown|take down|komdigi|wapres|presiden|gibran|prabowo|jokowi|menteri|kabinet|dpr|mpr|pejabat|pemerintah|istana|'
    r'apbn|partai|pemilu|pilkada|pilpres|makar|darurat militer|reformasi|oligarki|rezim)\b', re.I)


def bertema_politik(teks):
    return bool(_POLITIK.search(teks or ''))


def url_politik(conn, sekarang=None):
    """URL post anggota tren yang ditandai sensitif (politik/pejabat/aksi) pada hitungan tren terakhir."""
    try:
        return {u for t in tren_mod.tren_aktif(conn, sekarang) if t.get('sensitif') for u in (t.get('url') or [])}
    except Exception:                                   # noqa: BLE001  (penanda tambahan; tidak boleh menggagalkan)
        return set()


def tandai_politik(conn, draf, ts_teks=None, sekarang=None, ikut_tren=True):
    """Isi d['politik'] tiap draf: teksnya, post yang ditungganginya, atau TS yang dibalasnya bertema politik/aksi.
    `ikut_tren=False` (post utama, pemilik 21 Nov: "ini no 1 kan bukan politik atau demo, itu emang realita aja, kenapa
    malah ditahan?"): yang menentukan hanya TEKS post kita. Draf "gaji daerah sekarang ngeri. UMP Jakarta 6,1 juta, Jogja
    2,8 jutaan…" (tanpa satu pun kata politik) tertahan karena tren yang ditungganginya ("Jurang UMP Jakarta vs daerah")
    diberi label sensitif oleh model tren. Balasan/kutipan tetap ikut TS & tren, karena menempel di utas orang."""
    sensitif = url_politik(conn, sekarang) if ikut_tren else set()
    ts = bertema_politik(ts_teks)
    for d in draf:
        d['politik'] = bool(ts or bertema_politik(d.get('teks')) or (d.get('tren') in sensitif))
    return draf


def aman_dinimbrungi(teks):
    t = ' %s ' % re.sub(r'\s+', ' ', (teks or '').lower())
    return not any(k in t for k in KATA_HINDARI)


def cocok_niche(teks):
    t = ' %s ' % re.sub(r'\s+', ' ', (teks or '').lower())
    return any(k in t for k in KATA_NICHE)


# Tema global (pemilik 8 Nov: "gunakan tema global bukan malah fokus ke jogja"): TS yang menyebut daerah diturunkan.
KATA_LOKAL = ('jogja', 'yogya', 'jakarta', 'jaksel', 'jakbar', 'bandung', 'surabaya', 'semarang', 'medan', 'malang',
              'bali', 'denpasar', 'solo', 'makassar', 'bekasi', 'depok', 'tangerang', 'bogor', 'sleman', 'bantul',
              'palembang', 'balikpapan', 'pekanbaru', 'warga sini')
PAHAM_MIN = 7
NIMBRUNG_UMUR_TREN = 75         # TS anggota tren / akun centang biru boleh sedikit lebih tua (dulu 180: balasan yang
                                # terkirim saat utas > 120 menit 0 dari 4 tembus 200 views)


def lokal(teks):
    t = (teks or '').lower()
    return any(k in t for k in KATA_LOKAL)


def akun_median_suka(conn):
    """Median suka per akun dari riwayat radar (>= 2 post): 'dia sering dapet views juga ga post nya'."""
    per = {}
    for r in conn.execute('SELECT akun, suka, MAX(diambil) AS d FROM radar GROUP BY url'):
        if r['akun'] and r['suka'] is not None:
            per.setdefault(r['akun'], []).append(r['suka'])
    return {a: statistics.median(v) for a, v in per.items() if len(v) >= 2}


NAIK_LAJU, NAIK_BALASAN, NAIK_SUKA, NAIK_UMUR_MIN = 0.5, 0.05, 10, 10
RASIO_PANCINGAN = 0.5   # kaizen 30 Nov: balasan nicho 8-30 Nov ke utas >= 10 suka (n=100, angka radar saat kita masuk):
                        # balasan/suka >= 0,5 -> 3 dari 20 tembus 200 views; < 0,5 -> 36 dari 80. Di antara utas "naik dini":
                        # 1 dari 10 vs 22 dari 39. Utas pancingan jawab ("KALIAN TIM ...??", "ayo jawab") = semua orang
                        # menjawab, balasan kita satu di antara puluhan jawaban setara (30 Nov 17.26: 4 views).


def pancingan(p):
    """Utas yang balasannya sudah >= separuh sukanya saat kita masuk (pola utas pancingan jawab)."""
    suka = p.get('suka') or 0
    return suka > 0 and (p.get('balasan') or 0) >= RASIO_PANCINGAN * suka


def naik_dini(p):
    """Utas 10-60 menit yang naik DAN sudah dibalas (handover Sekar 24 Nov klaim 68, n=1.407). Uji ke 115 balasan nicho 8-25 Nov: laju >= 0,5,
    balasan >= 0,05/mnt, < 40 balasan, >= 10 suka -> 24 balasan, 58% tembus 200 views, 70% dari SELURUH views; suka < 10 (n=55) median 54 views.
    25 Nov: tanpa batas suka & umur, aturan ini mendahulukan utas 4-6 menit ber-1-4 suka (balasan 4-96 views) -> batas ditambahkan."""
    u = p.get('umur_menit')
    return u is not None and NAIK_UMUR_MIN <= u <= 60 and (p.get('suka') or 0) >= NAIK_SUKA and (p.get('balasan') or 0) < BALASAN_TENGGELAM and \
        (p.get('suka') or 0) / max(u, 1) >= NAIK_LAJU and (p.get('balasan') or 0) / max(u, 1) >= NAIK_BALASAN and not pancingan(p)


def skor_ts(p, tren_url, median_akun):
    """Trafik sekarang x kualitas akun x tren. Tren x2, centang biru x1,5, akun yang biasa ramai s/d x2, niche x1,3,
    tema lokal x0,5, sudah >= 40 balasan x0,5 (balasan kita tenggelam), utas pancingan jawab x0,5."""
    s = max(p['laju'], 0.01)
    if p['url'] in tren_url:
        s *= 2
    if p.get('centang'):
        s *= 1.5
    med = median_akun.get(p['akun'])
    if med:
        s *= 1 + min(math.log10(1 + med) / 3, 1)
    if cocok_niche(p['teks']):
        s *= 1.3
    if lokal(p['teks']):
        s *= 0.5
    if (p.get('balasan') or 0) >= BALASAN_TENGGELAM:
        s *= 0.5
    if pancingan(p):          # turun urutan saja, bukan larangan (n=20)
        s *= 0.5
    return s


BALASAN_TENGGELAM = 40  # 11 Nov, balasan mesin nicho sendiri (n=18 ber-data TS): TS yang sudah >= 40 balasan saat kita
                        # masuk -> 0 dari 6 balasan kita tembus 200 views (median 51); TS 10-39 balasan -> 6 dari 12.
                        # Sampel kecil, jadi hanya menurunkan urutan (x0,5), bukan larangan.
LAJU_NAIK = 1.0        # suka per menit. U-AF-271 (n=458): post <= 60 mnt dengan laju awal >= 2 suka/mnt -> 49% jadi
                       # post >= 1.000 suka (dasar 6,8%); Panduan 10 Nov Bagian 7 memakai >= 1 suka/mnt. Post seperti itu
                       # dinimbrungi walau di luar niche (yang ditonton dari akun ini memang balasannya, bukan post-nya).


# 19 Nov (pemilik: "komentarnya kok kurang konsisten, banyak yang views-nya dikit"): 73 komentar mesin yang matang -> utas
# yang saat kita masuk suka-nya < 5: median 41 views (n=27, 37% dari semua komentar); 5-29 suka: 78; >= 200 suka: 154.
# Laju < 0,5 suka/mnt: median 50 (n=45); >= 2: 154. Pagi 19 Nov dua komentar masuk ke utas umur 4-5 menit dengan 0-1
# balasan -> 5 views. Utas niche didahulukan sejak 12 Nov walau belum ada tanda naik; kini wajib ada bukti naik dulu.
NIMBRUNG_SUKA_MIN, NIMBRUNG_LAJU_MIN = 10, 0.5        # 25 Nov: dulu 5 ATAU laju; suka < 10 = 55 dari 115 balasan, median 54 views
# 25 Nov (pemilik: "katanya ga komen di promo kenapa malah komen?"): diuji ke 281 post radar berlabel -> presisi 91% & tangkap 76% (daftar kata
# tunggal lama 68% & 57%, ikut membuang keluhan cicilan/utang). Sisanya ditangkap model pembaca konteks (SISTEM_KONTEKS "iklan").
_IKLAN_KUAT = re.compile(r's\.shopee|shopee\.co|tokopedia\.|wa\.me|chat\.whatsapp|\b08\d{8,}\b|\+62 ?8\d{7,}|\bwts\b|we are hiring|\blink (?:di|ada di) (?:bio|komen)|'
                         r'cek keranjang|klik link|lynk\.id|linktr\.ee|bit\.ly|s\.id/|forms\.gle|daftar (?:di|lewat|via) (?:link|sini)|join (?:grup|group|kelas)|'
                         # 26 Nov 21.55: Lily dikartukan ke utas "warga treads mutualan yukk". Utas ajak saling-follow punya
                         # balasan > suka (radar Lily n=33, nicho n=9), jadi naik ke urutan atas; membalasnya = ikut saling dongkrak.
                         r'\bmutual(?:a+n+|in)\b|\bfol+(?:ow)? ?back\b|\bfolback\b|saling (?:follow|folow)', re.I)
_IKLAN_LEMAH = [re.compile(p, re.I) for p in (
    r'\bpromo\b|diskon|termurah|gratis ongkir|harga spesial', r'\bdp (?:awal|mulai|\d)|bisa (?:di ?)?cicil|cicilan (?:mulai|\d)', r'harga ?[:=]|\brp ?\d|\d+ ?(?:jt|rb|k)\b',
    r'whatsapp|\bwa ?:|minat (?:dm|chat|wa)|dm (?:aja|kak|ya|untuk)|chat admin|hubungi', r'fullset|no minus|ready stock|\bcod\b|garansi resmi|open (?:order|po|slot|jastip)|jastip|supplier|reseller|\bjual\b',
    r'lowongan kerja|dibutuhkan segera|kirim cv|kualifikasi|open recruitment|membuka lowongan', r'webinar|\bkelas\b|workshop|batch ?\d|\bkuota\b|early bird|narasumber|speaker|belajar (?:langsung )?bareng|ngajakin belajar', r'sini (?:ngumpul|merapat)|yuk (?:join|gabung|daftar)|link ?(?:nya|di)|ada di komen|cek komen', r'rekomendasi produk')]


def iklan(teks):
    """Post yang tujuannya jualan/merekrut: satu tanda kuat (nomor WA, tautan toko) atau dua tanda lemah dari jenis berbeda."""
    t = teks or ''
    return bool(_IKLAN_KUAT.search(t)) or sum(bool(p.search(t)) for p in _IKLAN_LEMAH) >= 2


def ada_tanda_naik(p):
    return (p.get('suka') or 0) >= NIMBRUNG_SUKA_MIN


# Kaizen 11 Des (dampak: nimbrung median 33 views n 6 vs 3266 n 4). 107 balasan nicho 27 Nov-11 Des dengan potret utas
# "sebelum": utas yang suka-nya < 30 saat kita masuk -> 7 dari 32 tembus 200 views (22%), 3 tembus 1.000; >= 30 suka ->
# 44 dari 75 (59%), 21 tembus 1.000 (28%). Di kira-kira 19 dari 32 kasus kecil itu radar mencatat utas >= 30 suka berumur
# 10-50 mnt pada 40 mnt yang sama (sebelum saringan lain), tapi urutan lama (naik dini > niche > tren) bisa mendahulukan
# utas niche yang masih kecil. Contoh 10 Des 21.23: utas "siapa yang jam segini masih di kantor" 12 suka -> 23 views.
# Hanya URUTAN: bila tak ada utas ramai, utas kecil tetap dibalas (3 dari 32 utas kecil tetap jadi breakout, mis. 23.600
# views), jadi jumlah nimbrung tidak berkurang. Bukan penyebab turunnya 11 Des (enam utasnya sudah 45-76 suka).
NIMBRUNG_SUKA_RAMAI = 30


# Kaizen 12 Des (dampak nimbrung 12 Des: 7 balasan, maks 62 views): ruang_ramai di urutan PERTAMA tidak memeriksa pancingan,
# jadi utas ramai yang kolom komentarnya sudah penuh jawaban mengalahkan utas naik dini yang sehat (naik_dini sudah menolak
# pancingan sejak 30 Nov). Balasan nicho ke utas >= 30 suka (potret "sebelum", n=77): balasan/suka >= 0,5 -> 2 dari 11 tembus
# 200 views; < 0,5 -> 41 dari 66. Sesudah 76a7477: 2 dari 5 utas ramai yang dipilih ternyata pancingan ("lagi kondangan ...
# iseng" 59 suka/44 balasan -> 50 views; "SABTU KOK MASIH KERJA" 35/28 -> 38). Pancingan tetap boleh dibalas, hanya turun urutan.
def ruang_ramai(p):
    return (p.get('suka') or 0) >= NIMBRUNG_SUKA_RAMAI and not pancingan(p)


def kode_post(url):
    """'https://www.threads.com/@a/post/DgM2LC1Ezl1?x' -> 'DgM2LC1Ezl1' (threads.net/.com & parameter tidak berpengaruh)."""
    m = re.search(r'/post/([A-Za-z0-9_-]+)', url or '')
    return m.group(1) if m else None


LILY_NIMBRUNG = os.environ.get('NICHO_LILY_NIMBRUNG', '/home/kerja/.config/threads-goresanlily/nimbrung.json')
SILANG_HARI_LILY = 2


def utas_lily(jalur=None, kini=None):
    """26 Nov (pemilik "kok nicho sama lily nimbrung di post sama?"): utas yang sudah dikartukan untuk Lily dalam 2 hari tidak
    dibalas nicho; dua akun satu portofolio membalas utas yang sama berselang menit terlihat saling dongkrak. -> {kode post}."""
    import time
    try:
        with open(jalur or LILY_NIMBRUNG, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return set()
    kini = kini or time.time()
    return {kode_post(x.get('url')) for x in d.get('usul', []) if kini - x.get('waktu', 0) < SILANG_HARI_LILY * 86400} - {None}


def pilih_ts(conn, sekarang=None, akun=None, tren=None, kecuali=(), tanpa_politik=False):
    """Kandidat nimbrung dari radar. Syarat: berbahasa Indonesia, aman (bukan politik/agama-politik/kriminal/duka/
    bencana), belum pernah dibalas, < 100 balasan, umur <= NIMBRUNG_UMUR_MAKS (<= NIMBRUNG_UMUR_TREN bila anggota tren
    atau akun centang biru), dan termasuk tren ATAU nyambung niche ATAU akun centang biru. Urutan: utas yang masih dalam
    batas umur biasa dulu, lalu ruang_ramai, naik_dini, niche, tren, skor_ts. -> url atau None.

    Kaizen 17 Des: kelonggaran umur tren/centang hanya CADANGAN. Nimbrung nicho yang terkirim saat utas >= 50 menit (hanya
    bisa lewat kelonggaran itu) median 75 views, 1 dari 16 tembus 1.000 (25 Nov-16 Des); 35-49 menit median 202 (n=45),
    < 35 menit median 117 (n=96). 17 Des 4 dari 8 nimbrung lewat jalur ini (141-436 views) karena utas tren tua yang ramai
    menang di kunci ruang_ramai; di 14 dari 20 kasus jalur tua ada utas <= 45 menit ber->= 10 suka di radar yang sama.
    Hanya URUTAN: bila tak ada utas muda, utas tren/centang tua tetap dibalas (jumlah nimbrung tidak berkurang)."""
    sudah = ' '.join(r['catatan'] or '' for r in conn.execute("SELECT catatan FROM post WHERE jenis = 'nimbrung'"))
    tren = tren_mod.tren_aktif(conn, sekarang) if tren is None else tren
    tren_url = {u for t in tren for u in t.get('url') or []}
    median_akun = akun_median_suka(conn)
    politik = {u for t in tren for u in (t.get('url') or []) if t.get('sensitif')} if tanpa_politik else set()
    calon = []
    for p in pasar_sekarang(conn, sekarang, jam=NIMBRUNG_UMUR_TREN / 60, n=10 ** 6, akun=akun):
        istimewa = p['url'] in tren_url or p.get('centang')
        naik = p['suka'] / max(p['umur_menit'], 1) >= LAJU_NAIK      # tebar jala (handover 10 Nov): post <= 60 mnt
        if p['umur_menit'] > (NIMBRUNG_UMUR_TREN if istimewa else NIMBRUNG_UMUR_MAKS):
            continue
        if p['umur_menit'] < NAIK_UMUR_MIN and p['suka'] < 3 * NAIK_SUKA:        # umur 0-10 mnt: n=14, median 29 views
            continue
        if iklan(p['teks']):                                                     # 25 Nov 15.34: balasan ke promo cicilan 4 views
            continue
        if p['balasan'] >= NIMBRUNG_BALASAN_MAKS or p['url'] in sudah or p['url'] in kecuali or kode_post(p['url']) in kecuali:
            continue
        if not (bahasa_indonesia(p['teks']) and aman_dinimbrungi(p['teks'])):
            continue
        if not ada_tanda_naik(p):
            continue
        if tanpa_politik and (bertema_politik(p['teks']) or p['url'] in politik):
            continue
        if not (istimewa or naik or cocok_niche(p['teks'])):
            continue
        # 12 Nov (pemilik: "daripada ngikut trend terus mending fokus niche yang selalu winning"): utas niche (kerja, gaji,
        # keresahan sehari-hari) yang bukan politik didahulukan, baru anggota tren. Data balasan nicho: utas kerja/niche
        # n=14, 4 tembus 200 views, maks 14.900; utas politik/aksi n=4, maks 241.
        niche = cocok_niche(p['teks']) and not bertema_politik(p['teks'])
        calon.append((p['umur_menit'] <= NIMBRUNG_UMUR_MAKS, ruang_ramai(p), naik_dini(p), niche, p['url'] in tren_url,
                      skor_ts(p, tren_url, median_akun), p['url']))
    return max(calon)[-1] if calon else None


def baca_ts(conn, url, jalankan=None, sekarang=None, akun=None):
    """Baca halaman post TS (Chrome, hanya membaca). -> (ts, komentar) dengan komentar urut skor nyata."""
    from alat import baca
    sekarang = sekarang or waktu.sekarang()
    akun = akun or muat_profil()['akun']
    h = baca.baca(conn, 'post', url, **({'jalankan': jalankan} if jalankan else {}))
    p = (h.get('post') or [{}])[0]
    if not p.get('utama'):
        raise ValueError('post TS tidak terbaca: %s' % url)
    from alat.baca import angka as _angka
    ts = _item_threads(p['utama'], sekarang)
    ts['views'] = _angka(p['views']) if p.get('views') is not None else None
    # post KUTIPAN: post lain yang terbit LEBIH DULU dan angkanya persis sama dengan TS = post yang dikutip; angka itu
    # miliknya, bukan milik TS (pembaca menempelkan angka kartu kutipan ke post pengutip)
    a_ts, t_ts = (p['utama'].get('angka') or {}), p['utama'].get('terbit') or ''
    kutip = next((x for x in p.get('balasan') or () if x.get('terbit') and x['terbit'] < t_ts and any(a_ts.values())
                  and (x.get('angka') or {}) == a_ts), None)
    if kutip:
        ts['kutipan'] = {'akun': kutip.get('akun'), 'url': kutip.get('url'), 'teks': (kutip.get('teks') or '')[:300]}
    komentar = [_item_threads(x, sekarang) for x in p.get('balasan') or () if x is not kutip]
    # 25 Nov: promo kelas ada di balasan penulisnya sendiri (tautan & poster) -> sambungan penulis ikut dibaca
    ts['sambungan'] = ' / '.join(c['teks'] for c in komentar if c['akun'] == ts['akun'] and c['teks'].strip())[:600]
    komentar = [c for c in komentar if c['akun'] not in (akun, ts['akun']) and c['teks'].strip()]
    for c in komentar:
        c['nyata'] = skor_nyata(c['suka'], c['balasan'], c['repost'], c['share'])
    return ts, sorted(komentar, key=lambda c: -c['nyata'])


SISTEM_LIHAT = (
    'Kamu melihat foto atau beberapa bingkai video (awal, tengah, akhir) dari SATU post Threads berbahasa Indonesia. '
    'Tulis apa yang TERLIHAT secara faktual dalam bahasa Indonesia, maksimal 70 kata, teks polos satu paragraf: ada apa/'
    'siapa (tanpa menebak identitas orang dari wajah), sedang apa, tempat/suasana, dan tulisan yang terbaca di gambar. '
    'Suara video tidak tersedia: jangan menebak isi ucapannya. Jangan menilai, jangan menambah hal yang tidak terlihat. '
    'Bila gambar kosong/gelap/tidak jelas, jawab persis: TIDAK JELAS')
MAKS_GAMBAR, MAKS_BYTE_GAMBAR = 4, 1_500_000


def lihat_media(conn, url, ts, jalankan=None, mata=None, folder=None):
    """Potret foto / bingkai video post TS (alat/browser/baca.js media) lalu minta model melihatnya (Vertex).
    -> deskripsi singkat (str), atau None bila tidak bisa dilihat (pemanggil lalu melewati TS itu)."""
    import os
    from alat import AKAR, baca
    from alat.otak import OtakGagal, VertexGemini, pencatat_biaya
    pid = re.sub(r'[^A-Za-z0-9_-]', '', (url.split('/post/')[-1] or 'x').split('/')[0].split('?')[0])[:40] or 'x'
    folder = folder or os.path.join(AKAR, 'data', 'media', pid)
    try:
        h = baca.baca(conn, 'media', url, folder, **({'jalankan': jalankan} if jalankan else {}))
    except (baca.Berhenti, ValueError, OSError) as e:
        if isinstance(e, baca.Berhenti) and not str(e).startswith('galat baca'):
            raise                                     # login hilang / pembatasan / Chrome mati: tetap menghentikan mesin
        return None
    gambar = []
    for jalur in (h.get('berkas') or [])[:MAKS_GAMBAR]:
        try:
            with open(jalur, 'rb') as f:
                b = f.read(MAKS_BYTE_GAMBAR + 1)
        except OSError:
            continue
        if 0 < len(b) <= MAKS_BYTE_GAMBAR:
            gambar.append(('image/jpeg', b))
    if not gambar:
        return None
    pesan = 'Teks post: "%s"\nJenis media: %s%s%s' % (
        (ts.get('teks') or '')[:400], ts.get('media'),
        ' (durasi %s dtk; gambar = bingkai awal, tengah, akhir)' % h['durasi_video'] if h.get('durasi_video') else '',
        '\nTeks alt dari Threads: %s' % ' | '.join(h['alt'][:3]) if h.get('alt') else '')
    try:
        mata = mata or VertexGemini()
        hasil = mata.tanya(SISTEM_LIHAT, pesan, gambar=gambar)
    except OtakGagal:
        return None
    try:
        pencatat_biaya(conn)(hasil, 'lihat_media')
    except Exception:                                 # pencatatan biaya tidak boleh menggagalkan nimbrung
        pass
    teks = re.sub(r'\s+', ' ', hasil.get('teks') or '').strip()
    return None if not teks or 'TIDAK JELAS' in teks.upper()[:40] else teks[:500]


SISTEM_KONTEKS = (
    'Kamu membaca satu post Threads berbahasa Indonesia dan balasan teratasnya. Tentukan obrolan ini SEBENARNYA '
    'membicarakan apa atau siapa (balasan sering membuka konteks yang tidak tertulis di post: kejadian, tokoh, berita, '
    'sindiran, julukan). Jawab HANYA JSON: {"tentang": "1 kalimat faktual, maks 30 kata", "terlarang": true|false, '
    '"sensitif": true|false, "iklan": true|false, "paham": 0-10, "diminta": "apa yang dibahas atau diminta pembuat post dari pembaca, 1 kalimat", "alasan": "singkat"}. '
    'paham = seberapa yakin kamu menangkap MAKSUD post, termasuk lelucon, ironi, mitos yang dibalik, istilah daerah, dan isi foto/video; bila maksudnya '
    'bergantung pada foto/video yang tidak dijelaskan, paham <= 4. iklan = true bila post itu sendiri menawarkan barang/jasa/lowongan/kelas/tautan jualan '
    '(curhat, keluhan, atau pertanyaan soal cicilan/utang/harga/loker bukan iklan). Tidak ada topik yang dilarang (politik, pejabat, aksi, duka boleh): '
    'sensitif = true bila obrolannya tentang politik/pejabat/aksi, kriminal orang nyata, atau duka/bencana, supaya penulis '
    'berhati-hati dengan CARANYA. terlarang = true HANYA bila utasnya tentang bunuh diri/menyakiti diri, kekerasan '
    'seksual, serangan SARA/pengafiran, atau orang meminta saran medis. Bila tidak yakin konteksnya, tulis itu di "tentang".')


def pahami_konteks(conn, ts, komentar, mata=None):
    """-> {'tentang': str, 'terlarang': bool} dari model (Vertex), atau None bila model tidak bisa dipakai (saringan
    kata tetap berlaku)."""
    from alat.otak import OtakGagal, VertexGemini, ambil_json, pencatat_biaya
    pesan = 'POST (@%s, %s suka, %s balasan):\n"%s"\n\nBALASAN TERATAS:\n%s' % (
        ts.get('akun'), ts.get('suka'), ts.get('balasan'), (ts.get('teks') or '')[:600],
        '\n'.join('- [%s suka] %s' % (c.get('suka'), (c.get('teks') or '')[:220].replace('\n', ' / ')) for c in komentar[:14])
        or '(belum ada balasan)')
    try:
        hasil = (mata or VertexGemini()).tanya(SISTEM_KONTEKS, pesan)
        d = ambil_json(hasil['teks'])
    except (OtakGagal, ValueError, TypeError, KeyError):
        return None
    try:
        pencatat_biaya(conn)(hasil, 'konteks_ts')
    except Exception:
        pass
    if not isinstance(d, dict) or not isinstance(d.get('tentang'), str):
        return None
    return {'tentang': re.sub(r'\s+', ' ', d['tentang']).strip(), 'terlarang': d.get('terlarang') is True,
            'sensitif': d.get('sensitif') is True, 'iklan': d.get('iklan') is True,
            'paham': d.get('paham') if isinstance(d.get('paham'), (int, float)) else None, 'diminta': str(d.get('diminta') or '')[:200]}


def jalankan_nimbrung(conn, url='auto', per_penulis=2, putaran=3, penulis=None, panel=None, jalankan=None,
                      sekarang=None, pemeriksa=None, boleh_media=False, lihat=None, pahami=None):
    sekarang = sekarang or waktu.sekarang()
    profil, data_kanon = muat_profil(), kanon.muat()
    if url == 'auto':
        url = pilih_ts(conn, sekarang, akun=profil['akun'])
        if not url:
            return {'lolos': [], 'semua': [], 'putaran': 0, 'juri': [], 'curiga': [], 'ts': None, 'kalibrasi': 0,
                    'galat': ['tidak ada kandidat nimbrung (<=60 mnt, <100 balasan) di radar']}
    ts, komentar = baca_ts(conn, url, jalankan, sekarang, profil['akun'])
    if ts.get('kutipan'):
        # 27 Nov (pemilik "pasang"): utas kutipan TIDAK dilewati lagi. Analisa 141 kasus: 3 dari 9 nimbrung di utas kutipan tembus
        # >= 1.000 views (CV AI 14.900) vs 19/140 keseluruhan; utas kutipan = orang bereaksi pada sesuatu. Isi post yang dikutip
        # ikut dibaca penulis, pemahaman konteks, dan saringan batas aman/politik (10 Nov: obrolan pejabat tersembunyi di kutipan).
        q = ts['kutipan']
        ts['teks_asli'] = ts['teks']
        ts['teks'] = '%s\n[utas ini MENGUTIP post @%s: "%s"; angka suka/balasan yang tampil milik post yang dikutip]' % (
            ts['teks'], q.get('akun'), (q.get('teks') or '').strip())
    elif ts.get('views') is not None and ts['views'] < ts['suka']:
        raise TsDilewati(url, 'angka TS tidak masuk akal (%s views < %s suka): kemungkinan milik post lain' % (
            ts['views'], ts['suka']))
    # batas aman persona dicek pada OBROLANNYA, bukan hanya kalimat TS: TS netral bisa berasal dari topik pejabat/politik
    if not aman_dinimbrungi(' '.join([ts['teks']] + [c['teks'] for c in komentar[:6]])):
        raise TsDilewati(url, 'utas tentang bunuh diri / kekerasan seksual / pengafiran: tidak dijawab mesin')
    if ts.get('media') and not boleh_media:
        # pemilik 10 Nov 15.5x: "jangan dilewati dong tapi diliat video atau fotonya". Mesin memotret foto / bingkai video
        # lalu model melihatnya; hasilnya ikut dibaca penulis, juri, dan tampil di kartu. Gagal melihat -> baru dilewati.
        terlihat = lihat(conn, url, ts) if lihat else lihat_media(conn, url, ts, jalankan)
        if not terlihat:
            raise TsBermedia(url, ts['media'])
        ts.update(terlihat=terlihat, teks_asli=ts.get('teks_asli') or ts['teks'],
                  teks='%s\n[yang terlihat di %s post ini (dilihat mesin, tanpa suara): %s]' % (ts['teks'], ts['media'], terlihat))
    if ts.get('sambungan'):
        ts.setdefault('teks_asli', ts['teks'])
        ts['teks'] = '%s\n[sambungan penulisnya di kolom balasan: %s]' % (ts['teks'], ts['sambungan'])
    # Daftar kata tidak cukup untuk memahami obrolan (10 Nov: "itungannya phk apa resign" = candaan soal pejabat, julukan
    # politiknya baru muncul di balasan ke-sekian). Model membaca TS + balasan teratas: obrolan ini sebenarnya soal apa,
    # dan apakah termasuk topik yang tidak dinimbrungi. Hasilnya dibaca penulis & juri dan tampil di kartu (🧭).
    paham = pahami(conn, ts, komentar) if pahami else pahami_konteks(conn, ts, komentar)
    try:                                          # 27 Nov: konteks manusia utas disimpan untuk kaizen (alat/utas.py); tidak boleh menggagalkan nimbrung
        from alat import utas
        utas.simpan(conn, url, 'sebelum', dict(ts, teks=ts.get('teks_asli') or ts['teks']), komentar, paham)
    except Exception:                             # noqa: BLE001
        pass
    if iklan('%s\n%s' % (ts.get('teks_asli') or ts['teks'], ts.get('sambungan') or '')) or (paham and paham.get('iklan')):
        raise TsDilewati(url, 'TS berisi iklan/jualan/rekrutmen')
    if paham and paham.get('paham') is not None and paham['paham'] < PAHAM_MIN:          # 26 Nov: ragu soal maksud/lelucon/foto = diam
        raise TsDilewati(url, 'maksud post belum dipahami (%s/10): %s' % (paham['paham'], (paham.get('tentang') or '-')[:120]))
    if paham and paham.get('terlarang'):
        raise TsDilewati(url, 'konteks obrolan tidak dinimbrungi: %s' % (paham.get('tentang') or '-')[:160])
    if paham and paham.get('tentang'):
        ts.setdefault('teks_asli', ts['teks'])
        ts.update(tentang=paham['tentang'][:300], sensitif=bool(paham.get('sensitif')),
                  teks='%s\n[konteks obrolan (dibaca mesin dari balasan teratas)%s: %s]%s' % (
                      ts['teks'], ' · TOPIK SENSITIF: jaga caranya' if paham.get('sensitif') else '', paham['tentang'][:300],
                      '\n[yang dibahas/diminta pembuat post: %s]' % paham['diminta'] if paham.get('diminta') else ''))
    ts['tren'] = next((t for t in tren_mod.tren_aktif(conn, sekarang) if url in (t.get('url') or [])), None)
    terbukti = [c for c in komentar[:KOMENTAR_TERBUKTI] if c['nyata'] > 0]
    nyata = [dict(c, mode='nimbrung', konteks='K1') for c in komentar[len(terbukti):len(terbukti) + 8]]
    konteks = [{'id': 'K1', 'ts': True, 'teks': ts['teks'], 'umur_menit': ts['umur_menit'], 'suka': ts['suka'],
                'balasan': ts['balasan'], 'komentar': terbukti}]
    global PEMENANG
    PEMENANG = pemenang_sendiri(conn)
    gaya = gaya_terbukti(conn)
    from alat import usulan
    from alat import evaluasi
    selera, pelajaran = usulan.contoh_selera(conn, 'nimbrung'), evaluasi.teks_penulis(conn=conn)
    penulis, panel = _panel(conn, penulis, panel)
    from alat import peta_rasa
    qc = '\n\n'.join(x for x in (peta_rasa.teks_nimbrung(peta_rasa.aktif(conn, profil['akun'], sekarang)),
                                 qc_sumber(conn, 'nimbrung', sekarang=sekarang)) if x)
    h = siklus(conn, 'nimbrung ' + url, sistem_penulis(profil, prompt=PROMPT_NIMBRUNG, data_kanon=data_kanon),
               lambda kritik: pesan_nimbrung(per_penulis, ts, terbukti, gaya, kritik, sekarang, selera, pelajaran) + '\n\n' + qc,
               'nimbrung',
               lambda d: 'K1', konteks, nyata, contoh_terbukti(gaya), penulis, panel, putaran, pemeriksa, data_kanon)
    h.update(ts=ts, kalibrasi=len(nyata), konteks={'K1': konteks[0]})
    return h


def _cetak(h, tampil_gagal):
    for g in h['galat']:
        print('  gagal:', g)
    for j in h.get('juri') or ():
        print('  juri %s · palang %s · kalibrasi rho %s%s' % (j['juri'], j['palang'], j['rho'],
                                                              ' · TERBALIK, tidak dipakai' if j['terbalik'] else ''))
    tampil = h['lolos'] if not tampil_gagal else sorted(h['semua'], key=lambda d: -juri.nilai_utama(d.get('skor')))
    for d in tampil:
        s = d.get('skor') or {}
        k = (h.get('konteks') or {}).get(d.get('konteks')) or {}
        print('\n%s [%s · p%d · peluang %s (palang %s) · cocok %s · ai %s]\n%s' % (
            'LOLOS' if d.get('lolos') else 'gagal', d['penulis'], d['putaran'], s.get('peluang'), d.get('palang'),
            s.get('cocok_konteks'), s.get('tebak_ai'), d['teks']))
        print('  janji %s%s%s' % (s.get('janji'), ' · tunggangan %s' % d['jenis_tunggangan']
                                  if d.get('jenis_tunggangan') else '', ' · format %s' % d['format'] if d.get('format') else ''))
        if k:
            print('  -> %s %s: "%s"' % ('membalas' if d.get('mode') == 'nimbrung' else 'menunggangi', d.get('konteks'),
                                        k['teks'][:140].replace('\n', ' / ')))
        if not d.get('lolos'):
            print('  gagal:', '; '.join(d.get('gagal') or []))
    for c in h['curiga'][:3]:
        print('PERINGATAN KALIBRASI:', c)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.tulis', description='tulis + panel juri (post awal / nimbrung)')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--slot', help='post awal untuk slot, mis. 20:00')
    g.add_argument('--nimbrung', metavar='URL', help="balasan untuk post TS (URL), atau 'auto' = kandidat trafik tertinggi")
    ap.add_argument('--per-penulis', type=int)
    ap.add_argument('--putaran', type=int, default=3)
    ap.add_argument('--tampil-gagal', action='store_true')
    arg = ap.parse_args(argv)
    conn = db.buka()
    try:
        if arg.slot:
            h = jalankan_slot(conn, arg.slot, arg.per_penulis or 3, arg.putaran, pemeriksa=pemeriksa_bawaan(conn), unggul=True)
            print('slot %s · pasar segar %d post · kalibrasi %d post · %d draf dalam %d putaran · %d LOLOS' % (
                arg.slot, len(h['pasar']), h['kalibrasi'], len(h['semua']), h['putaran'], len(h['lolos'])))
        else:
            h = jalankan_nimbrung(conn, arg.nimbrung, arg.per_penulis or 2, arg.putaran,
                                  pemeriksa=pemeriksa_bawaan(conn))
            ts = h.get('ts') or {}
            print('nimbrung %s · TS %s mnt · %s suka · %s balasan · kalibrasi %d komentar · %d draf · %d LOLOS' % (
                ts.get('url'), ts.get('umur_menit'), ts.get('suka'), ts.get('balasan'), h.get('kalibrasi', 0),
                len(h['semua']), len(h['lolos'])))
    except (OtakGagal, ValueError) as e:
        print('BERHENTI:', e)
        return
    except Exception as e:                        # alat.baca.Berhenti: penunggu / login hilang / pembatasan
        if type(e).__name__ != 'Berhenti':
            raise
        print('BERHENTI (baca):', e)
        return
    _cetak(h, arg.tampil_gagal)
    if not h['lolos']:
        print('\n0 draf lolos setelah %d putaran -> KOSONG.' % h['putaran'])


if __name__ == '__main__':
    main()
