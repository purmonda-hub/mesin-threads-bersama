"""Otomasi mesin nicho di VPS (perintah pemilik 8 Nov: "jalankan seluruh otomatisasi berburu tren, post, nimbrung dan
evaluasi mulai sekarang"). Dipanggil timer systemd (pasang/vps/systemd/); tiap perintah aman diulang dan berhenti
sendiri bila pengaman menahan (jam aktif, batas harian, jeda, mesin penunggu, juri 0 lolos).

  python -m alat.otomat radar            berburu tren: beranda + 4 kata kunci niche bergilir (tab Terbaru)
  python -m alat.otomat slot [HH:MM]     post awal: cek boleh kirim -> radar -> tulis + juri -> kirim draf lolos teratas
  python -m alat.otomat nimbrung         radar -> pilih TS (Indonesia, niche, trafik) -> tulis + juri -> kirim balasan
  python -m alat.otomat pantau           baca angka di titik +10/+30/+60/+120/+1440 mnt -> arsip post yang memenuhi
                                         aturan objektif (+2j ARSIP / +24j GAGAL; angka dicatat dulu)
Ringkasan tiap jalan masuk data/otomat.jsonl.
"""
import argparse
import datetime as dt
import json
import os
import sys

from alat import AKAR, arsip, catat, db, evaluasi, kabar, kirim, tulis, usulan, waktu
from alat import pulih
from alat import ambang as ambang_skor     # nama lain: rem_volume punya variabel lokal `ambang`
from alat import tren as tren_mod
from alat import tren_luar
from alat.baca import Berhenti, perbarui_beranda, perbarui_cari, perbarui_profil
from alat.otak import OtakGagal
from alat.penunggu import Penunggu

TITIK_PANTAU = (10, 30, 60, 120, 180, 360, 1440)   # menit sejak terbit (7 Nov; +3 & +6 jam ditambah 14 Nov)
PANTAU_PALING_JARANG = 180                     # tetap baca profil minimal tiap 3 jam di jam aktif
JALUR_LOG = os.path.join(AKAR, 'data', 'otomat.jsonl')
JALUR_KATA_KUNCI = os.path.join(AKAR, 'konfig', 'kata_kunci.json')
JAM_LAPORAN = (21, 30)                         # laporan malam ke WA (lewat pantau pertama setelah jam ini)


KUNCI_LEWAT_MEDIA = 'nimbrung_lewat_media'      # URL TS bervideo/berfoto yang sudah dilewati (maks 200 terakhir)
MAKS_COBA_TS = 3
# Draf per penulis per putaran (penulis: Claude, Gemini, + Codex bila ada kredit).
PER_PENULIS_POST, PER_PENULIS_BALAS = 3, 2


def _keadaan(conn, kunci, nilai=None):
    if nilai is None:
        r = conn.execute('SELECT nilai FROM keadaan WHERE kunci = ?', (kunci,)).fetchone()
        return json.loads(r['nilai']) if r else None
    conn.execute('INSERT INTO keadaan (kunci, nilai) VALUES (?, ?) ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai',
                 (kunci, json.dumps(nilai)))
    conn.commit()


def _log(isi, jalur=JALUR_LOG):
    os.makedirs(os.path.dirname(jalur), exist_ok=True)
    with open(jalur, 'a', encoding='utf-8') as f:
        f.write(json.dumps(isi, ensure_ascii=False) + '\n')
    print(json.dumps(isi, ensure_ascii=False))


def slot_terdekat(sekarang, jadwal):
    m = sekarang.hour * 60 + sekarang.minute
    return min(jadwal['slot'], key=lambda s: abs(kirim._menit(s) - m))


TOLERANSI_SLOT_MENIT = 15     # timer memuat jam slot lama & baru sekaligus; yang jauh dari slot aktif dilewati


def rem_volume(conn, sekarang, jadwal):
    """Pemilik 18 Nov: volume boleh naik "tapi tetap pantau jam posting dan hasilnya, jika bikin ga dapet views lagi segera
    evaluasi". Bila `post_berturut` post utama terakhir semuanya sepi di jam pertama (views +1 jam < max(views_1j_min,
    sepertiga median +1 jam 14 hari)), selama `jam` jam hanya slot di `slot_rem` yang dipakai, evaluasi dijalankan saat itu
    juga, dan pemilik dikabari. -> slot yang diizinkan (list) bila rem aktif, selain itu None."""
    r = jadwal.get('rem_volume') or {}
    if not r or len(jadwal.get('slot') or []) <= len(r.get('slot_rem') or []):
        return None
    k = _keadaan(conn, 'rem_volume')
    if k and waktu.urai(k['sampai']) > sekarang:
        return k['slot']
    a = evaluasi.aturan_kaizen(jadwal)
    kartu = [x for x in evaluasi.kartu_post(conn, sekarang, a=a) if x['views_1j'] is not None]
    if len(kartu) < r.get('post_berturut', 3) + 1:
        return None
    import statistics
    ambang = max(r.get('views_1j_min', 10), statistics.median(x['views_1j'] for x in kartu) / 3)
    akhir = kartu[-r.get('post_berturut', 3):]
    if not all(x['views_1j'] < ambang for x in akhir):
        return None
    if k and k.get('pemicu') == [x['id'] for x in akhir]:
        return None                               # rem untuk post yang sama sudah pernah dijalankan
    sampai = sekarang + dt.timedelta(hours=r.get('jam', 24))
    _keadaan(conn, 'rem_volume', {'sampai': waktu.iso(sampai), 'slot': r['slot_rem'], 'pemicu': [x['id'] for x in akhir]})
    kabar.kabarkan(conn, 'REM VOLUME: %d post terakhir sepi di jam pertama (%s views; ambang %.0f) -> sampai %s hanya slot %s, '
                   'evaluasi dijalankan sekarang' % (len(akhir), ', '.join(str(x['views_1j']) for x in akhir), ambang,
                                                     sampai.strftime('%d/%m %H.%M'), ', '.join(r['slot_rem'])))
    try:
        kabar.kabarkan(conn, evaluasi.teks_wa(evaluasi.jalankan(conn, sekarang=sekarang, alasan='rem volume: post sepi berturut')))
    except (OtakGagal, ValueError) as e:
        kabar.kabarkan(conn, 'evaluasi rem volume gagal: %s' % str(e)[:200])
    return r['slot_rem']


def _draf_id(conn, label, teks):
    r = conn.execute('SELECT id FROM draf WHERE slot LIKE ? AND teks = ? ORDER BY id DESC LIMIT 1',
                     (label + ' p%', teks)).fetchone()
    return r['id'] if r else None


def kata_kunci_giliran(conn, n, jalur=JALUR_KATA_KUNCI):
    """n kata kunci berikutnya secara bergilir (tren dulu, lalu inti), indeks disimpan di tabel keadaan."""
    with open(jalur, encoding='utf-8') as f:
        k = json.load(f)
    dari_tren = [t['kata_kunci'] for t in tren_mod.tren_aktif(conn) if t.get('kata_kunci')]
    from alat import peta_rasa                    # 25 Des: post segar dari rasa yang sedang hidup didahulukan
    dari_rasa = [r['kata_kunci'] for r in peta_rasa.aktif(conn, 'nicho') + peta_rasa.aktif(conn, 'lily') if r.get('kata_kunci')]
    daftar = list(dict.fromkeys(dari_rasa + dari_tren + (k.get('tren') or []) + (k.get('inti') or [])))
    if not daftar or n <= 0:
        return []
    i = _keadaan(conn, 'radar_kata_kunci') or 0
    pilih = [daftar[(i + j) % len(daftar)] for j in range(min(n, len(daftar)))]
    _keadaan(conn, 'radar_kata_kunci', (i + len(pilih)) % len(daftar))
    return pilih


def radar(conn, sekarang=None, cari=2, gulir=5, tren_jam=tren_mod.SEGAR_JAM, tren_luar_fn=tren_luar.giliran):   # gulir 3 -> 5:
    # post beranda For You, sumber post breakout lintas topik; pencarian kata kunci cenderung soal kerja saja
    """Berburu tren: beranda + pencarian kata kunci (tren hari ini, format terverifikasi, niche; tab Terbaru) lewat
    Chrome berlogin, lalu hitung ulang TREN HARI INI (claude2 membaca post ramai) bila hitungan terakhir > tren_jam."""
    daftar, baru, kandidat = perbarui_beranda(conn, gulir=gulir)
    # satu pencarian didahulukan untuk tren dari LUAR Threads (Google Trends ID), sisanya kata kunci sendiri
    luar = tren_luar_fn(conn, 1 if cari >= 2 else 0, sekarang) if tren_luar_fn else []
    kw = luar + kata_kunci_giliran(conn, cari - len(luar))
    baru_cari = perbarui_cari(conn, kw) if kw else 0
    hasil = {'beranda': len(daftar), 'baru': baru, 'kandidat_nimbrung': len(kandidat), 'cari': kw, 'baru_cari': baru_cari,
             'cari_luar': luar}
    if tren_mod.basi(conn, sekarang, tren_jam):
        try:
            hasil['tren'] = [t['nama'] for t in tren_mod.perbarui(conn, sekarang=sekarang)]
        except (OtakGagal, ValueError) as e:
            hasil['tren_galat'] = str(e)[:200]
    else:
        hasil['tren'] = [t['nama'] for t in tren_mod.tren_aktif(conn, sekarang)]
    return hasil


PASAR_BASI_MENIT = 180     # handover 12 Nov, "gerbang data pasar": penulis berhenti bila data pasar basi/gagal > 3 jam


def pasar_basi(conn, sekarang=None, menit=PASAR_BASI_MENIT):
    """-> alasan (str) bila potret radar termuda lebih tua dari `menit`, selain itu None. radar_aman() membiarkan SATU
    galat muat lewat dengan data lama; tanpa batas ini penulis bisa menulis dari pasar yang sudah berjam-jam basi."""
    sekarang = sekarang or waktu.sekarang()
    r = conn.execute('SELECT MAX(diambil) AS d FROM radar').fetchone()
    if not r or not r['d']:
        return 'belum ada data radar'
    umur = (sekarang - waktu.urai(r['d'])).total_seconds() / 60
    return 'data radar termuda sudah %d menit (> %d)' % (umur, menit) if umur > menit else None


def _tahan_pasar_basi(conn, sekarang, info):
    alasan = pasar_basi(conn, sekarang)
    if not alasan:
        return None
    kabar.kabarkan(conn, 'penulis DITAHAN: %s. Tidak menulis dari pasar basi (aturan handover 12 Nov).' % alasan,
                   kunci='pasar-basi', jeda_ulang_jam=3)
    return dict(info, status='ditahan', alasan='gerbang data pasar: ' + alasan)


def radar_aman(conn, sekarang=None, radar_fn=None):
    """`radar()` untuk slot/nimbrung. SATU galat muat (mis. halaman pencarian lewat 45 dtk, 10 Nov 06.03 -> slot pagi
    batal) tidak membatalkan jalan: radar terakhir di basis data masih dipakai penulis. Yang tetap menghentikan: login
    hilang, pembatasan, Chrome mesin tak tersambung, atau penunggu tidak NORMAL (galat muat ke-2 beruntun -> TAHAN)."""
    try:
        return (radar_fn or radar)(conn, sekarang)
    except Berhenti as e:
        if not str(e).startswith('galat baca') or not Penunggu(conn).boleh_aksi()[0]:
            raise
        return {'galat': str(e)[:200], 'catatan': 'radar gagal sekali; memakai data radar terakhir'}


MAKS_COBA_KUTIP = 5


def kutip(conn, sekarang=None, label=None):
    """Post KUTIPAN (quote, fitur bawaan Threads): post kita membawa post orang yang sedang ramai beserta foto/videonya,
    tetap atas nama pemiliknya. Pemilik 10 Nov malam: "bisa ga repost kan banyak yg pake foto2 dan video" -> "jalankan
    juga quote". Juga uji: apakah kutipan disebarkan Threads sementara post teks biasa 0-6 views.
    Target = post bermedia dari TREN HARI INI, lalu post pasar yang lajunya tertinggi; teks ditulis & dinilai seperti
    balasan (pendek, bersudut luas), dan tetap lewat kartu usulan."""
    sekarang = sekarang or waktu.sekarang()
    if kabar.dijeda(conn):
        return {'tahap': 'cek', 'status': 'ditahan', 'alasan': 'dijeda pemilik lewat WA'}
    ok, alasan = kirim.boleh_kirim(conn, 'kutip', sekarang)
    if not ok:
        return {'tahap': 'cek', 'status': 'ditahan', 'alasan': alasan}
    info = {'slot': label, 'jenis': 'kutip', 'radar': radar_aman(conn, sekarang), 'dilewati': []}
    if _tahan_pasar_basi(conn, sekarang, info):
        return _tahan_pasar_basi(conn, sekarang, info)
    akun = tulis.muat_profil()['akun']
    sudah = ' '.join(r['catatan'] or '' for r in conn.execute("SELECT catatan FROM post WHERE catatan LIKE 'mesin;%'"))
    calon = [u for t in tren_mod.tren_aktif(conn, sekarang) for u in (t.get('url') or [])]
    calon += [p['url'] for p in tulis.pasar_sekarang(conn, sekarang, jam=6, n=30, akun=akun)]
    lewat = set(_keadaan(conn, KUNCI_LEWAT_MEDIA) or [])
    calon = [u for u in dict.fromkeys(calon) if u not in sudah and u not in lewat]
    for url in calon[:MAKS_COBA_KUTIP]:
        try:
            ts, _ = tulis.baca_ts(conn, url)
        except ValueError:
            continue
        if not ts.get('media') or ts.get('kutipan'):      # yang dikutip harus membawa foto/video miliknya sendiri
            info['dilewati'].append('tanpa media' if not ts.get('media') else 'post itu sendiri kutipan')
            continue
        try:
            h = tulis.jalankan_nimbrung(conn, url, per_penulis=PER_PENULIS_BALAS, putaran=2, pemeriksa=tulis.pemeriksa_bawaan(conn))
        except tulis.TsDilewati as e:
            info['dilewati'].append(e.alasan[:80])
            continue
        info.update(ts=url, media=ts.get('media'), draf=len(h['semua']), lolos=len(h['lolos']), galat=h['galat'][:4])
        if not h['lolos']:
            continue
        tulis.tandai_politik(conn, h['lolos'], (h.get('ts') or {}).get('teks'), sekarang)
        uid = usulan.buat(conn, 'kutip', h['lolos'], slot=label, ts_url=url, ts_teks=(h.get('ts') or {}).get('teks'))
        return dict(info, status='diusulkan', usulan=uid, opsi=[d['teks'][:80] for d in h['lolos'][:usulan.MAKS_OPSI]])
    return dict(info, status='kosong', alasan='tidak ada post bermedia yang layak dikutip (atau 0 teks lolos juri)')


def slot(conn, label=None, sekarang=None):
    sekarang = sekarang or waktu.sekarang()
    jadwal = kirim.jadwal_aktif(kirim.muat_jadwal(), sekarang)
    if label is None:                             # dipanggil timer: hanya di sekitar jam slot yang sedang berlaku
        label = slot_terdekat(sekarang, jadwal)
        if abs(kirim._menit(label) - (sekarang.hour * 60 + sekarang.minute)) > TOLERANSI_SLOT_MENIT:
            return {'tahap': 'cek', 'status': 'lewat', 'alasan': 'bukan jam slot yang berlaku (%s)' % ', '.join(jadwal['slot'])}
        izin = rem_volume(conn, sekarang, jadwal)
        if izin is not None and label not in izin:
            return {'tahap': 'cek', 'status': 'ditahan', 'alasan': 'rem volume aktif: hanya slot %s' % ', '.join(izin)}
    if label in (kirim.muat_jadwal().get('slot_kutip') or []):      # slot ini dicoba sebagai kutipan dulu
        h = kutip(conn, sekarang, label)
        if h.get('status') != 'kosong':
            return h
    if kabar.dijeda(conn):
        return {'tahap': 'cek', 'status': 'ditahan', 'alasan': 'dijeda pemilik lewat WA'}
    ok, alasan = kirim.boleh_kirim(conn, 'post', sekarang)
    if not ok:
        return {'tahap': 'cek', 'status': 'ditahan', 'alasan': alasan}
    info = {'slot': label, 'radar': radar_aman(conn, sekarang)}
    if _tahan_pasar_basi(conn, sekarang, info):
        return _tahan_pasar_basi(conn, sekarang, info)
    h = tulis.jalankan_slot(conn, label, per_penulis=PER_PENULIS_POST, putaran=PUTARAN_POST,
                            pemeriksa=tulis.pemeriksa_bawaan(conn), unggul=True)
    h = lanjut_bila_ragu(conn, label, h, sekarang, info)
    info.update(draf=len(h['semua']), lolos=len(h['lolos']), putaran=h['putaran'], galat=h['galat'][:4])
    if not h['lolos']:
        h = pulihkan_slot(conn, label, h, sekarang, info)
    if not h['lolos']:
        return dict(info, status='kosong', alasan='0 draf lolos juri')
    tulis.tandai_politik(conn, h['lolos'], sekarang=sekarang, ikut_tren=False)     # post: hanya teks kita (21 Nov)
    uid = usulan.buat(conn, 'post', h['lolos'], slot=label)        # batas dihitung dari saat kartu dikirim
    return dict(info, status='diusulkan', usulan=uid, opsi=[d['teks'][:80] for d in h['lolos'][:usulan.MAKS_OPSI]])


PUTARAN_POST = 3


def terkirim_saat_diam(conn, lolos, sekarang=None):
    """True bila kartu usulan dari draf lolos ini akan mengirim sesuatu saat pemilik diam. Hitungannya sama dengan usulan.buat
    (tanda politik, rekomendasi, ambang yang berlaku); tidak menyimpan apa pun selain tanda `politik` di draf."""
    if not lolos:
        return False
    tulis.tandai_politik(conn, lolos, sekarang=sekarang, ikut_tren=False)
    opsi = usulan._opsi_dari_draf(lolos)
    nomor, _ = usulan.rekomendasi(conn, opsi, None, 'post')
    return bool(usulan.pilihan_diam(opsi, nomor, 'post', ambang_skor.berlaku(conn)))


def lanjut_bila_ragu(conn, label, h, sekarang, info):
    """Kaizen 23 Des (perbaikan, bukan aturan baru): putaran tulis berhenti begitu ADA draf lolos juri (peluang >= 6), padahal
    saat pemilik diam post hanya terkirim bila peluang >= ambang kirim (7; pemilik 21 Nov "ragu = stop"). Akibatnya slot
    berhenti di draf 'ragu' dengan jatah putaran tersisa lalu kosong: 14-23 Des 8 dari 19 slot post kedaluwarsa "ragu tanpa
    jawaban", 7 dari 8 berhenti di putaran 1-2 dari 3. Sejak penulis tinggal satu (17 Des) satu putaran berisi draf lolos
    berpeluang >= 7 pada 6 dari 22 putaran. Di sini SISA jatah putaran yang sama dipakai dulu (total tetap <= PUTARAN_POST);
    draf ragu tetap ikut jadi pilihan di kartu. Ambang kirim, gerbang, jam, dan jumlah post tidak berubah."""
    try:
        sisa = PUTARAN_POST - int(h.get('putaran') or PUTARAN_POST)
        if sisa <= 0 or not h.get('lolos') or terkirim_saat_diam(conn, h['lolos'], sekarang):
            return h
        h2 = tulis.jalankan_slot(conn, label, per_penulis=PER_PENULIS_POST, putaran=sisa,
                                 pemeriksa=tulis.pemeriksa_bawaan(conn), unggul=True)
    except Exception as e:                        # noqa: BLE001  (galat di sini tidak boleh menjatuhkan slot yang sudah punya draf)
        info['lanjut_ragu'] = 'gagal: %s' % str(e)[:120]
        return h
    info['lanjut_ragu'] = '%d putaran lagi, %d lolos' % (h2.get('putaran') or sisa, len(h2.get('lolos') or []))
    lolos = sorted(list(h['lolos']) + list(h2.get('lolos') or []), key=lambda d: -((d.get('skor') or {}).get('peluang') or 0))
    return dict(h, lolos=lolos, semua=list(h['semua']) + list(h2.get('semua') or []),
                putaran=h['putaran'] + (h2.get('putaran') or sisa), galat=list(h['galat']) + list(h2.get('galat') or []))


def pulihkan_slot(conn, label, h, sekarang, info):
    """Slot tanpa draf lolos -> perbaiki diri (alat/pulih.py), coba tulis sekali lagi, kabari. Galat tidak menjatuhkan slot."""
    try:
        p, ulang = pulih.sesudah_kosong(conn, label, h['semua'], sekarang), False
        semua = list(h['semua'])
        if p['berubah']:
            ulang = True
            try:
                h2 = tulis.jalankan_slot(conn, label, per_penulis=PER_PENULIS_POST, putaran=2,
                                         pemeriksa=tulis.pemeriksa_bawaan(conn), unggul=True)
                if h2['lolos']:
                    kabar.kabarkan(conn, 'slot %s sempat kosong (%s); buku dirapikan, tulis ulang berhasil.' % (
                        label, ', '.join('%s %d' % x for x in p['sebab'].items())))
                    info['pulih'] = 'berhasil'
                    return h2
                semua += h2['semua']
            except (OtakGagal, ValueError) as e:
                kabar.kabarkan(conn, 'tulis ulang slot %s gagal: %s' % (label, str(e)[:160]))
        usul = pulih.cadangan(semua)
        kabar.kabarkan(conn, pulih.teks_kosong(label, p, ulang, usul))
        info['pulih'] = p['sebab']
        return dict(h, lolos=usul)
    except Exception as e:                        # noqa: BLE001
        kabar.kabarkan(conn, 'pemulihan slot %s gagal: %s' % (label, str(e)[:200]))
        return h


def nimbrung(conn, sekarang=None):
    sekarang = sekarang or waktu.sekarang()
    if kabar.dijeda(conn):
        return {'tahap': 'cek', 'status': 'ditahan', 'alasan': 'dijeda pemilik lewat WA'}
    ok, alasan = kirim.boleh_kirim(conn, 'nimbrung', sekarang)
    if not ok:
        return {'tahap': 'cek', 'status': 'ditahan', 'alasan': alasan}
    info = {'radar': radar_aman(conn, sekarang)}
    if _tahan_pasar_basi(conn, sekarang, info):
        return _tahan_pasar_basi(conn, sekarang, info)
    lewat = list(_keadaan(conn, KUNCI_LEWAT_MEDIA) or [])
    # 12 Nov: usulan balasan terakhir bertema politik/aksi dan pemilik diam -> tidak terkirim; jalan ini "ganti yang lain":
    # cari TS yang bukan politik/aksi.
    r = conn.execute("SELECT status, catatan, dibuat FROM usulan WHERE jenis = 'nimbrung' ORDER BY id DESC LIMIT 1").fetchone()
    otomatis = bool(kirim.muat_jadwal().get('nimbrung_otomatis'))
    ganti = otomatis or bool(r and r['status'] == 'kedaluwarsa' and r['catatan'] == usulan.CATATAN_POLITIK
                             and (sekarang - waktu.urai(r['dibuat'])).total_seconds() < 6 * 3600)
    info['tanpa_politik'] = ganti
    h = None
    for _ in range(MAKS_COBA_TS):                 # TS bervideo/berfoto dilewati, coba kandidat berikutnya
        url = tulis.pilih_ts(conn, sekarang, akun=tulis.muat_profil()['akun'], kecuali=set(lewat) | tulis.utas_lily(), tanpa_politik=ganti)
        if not url:
            return dict(info, status='kosong', dilewati_media=info.get('dilewati_media', 0),
                        alasan='tidak ada TS <=60 mnt berbahasa Indonesia yang nyambung niche'
                               + (' (selain yang bervideo/berfoto)' if info.get('dilewati_media') else ''))
        ok, alasan = kirim.boleh_kirim(conn, 'nimbrung', sekarang, target_url=url)
        if not ok:
            return dict(info, status='ditahan', alasan=alasan, ts=url)
        try:
            h = tulis.jalankan_nimbrung(conn, url, per_penulis=PER_PENULIS_BALAS, putaran=2, pemeriksa=tulis.pemeriksa_bawaan(conn))
            break
        except tulis.TsDilewati as e:             # bermedia tak terlihat, post kutipan, angka janggal, konteks terlarang
            lewat = (lewat + [e.url])[-200:]
            _keadaan(conn, KUNCI_LEWAT_MEDIA, lewat)
            info['dilewati_media'] = info.get('dilewati_media', 0) + 1
            info.setdefault('dilewati_alasan', []).append(e.alasan[:120])
    if h is None:
        return dict(info, status='kosong', alasan='%d TS teratas dilewati: %s' % (
            info['dilewati_media'], '; '.join(info['dilewati_alasan'])[:300]))
    info.update(ts=url, draf=len(h['semua']), lolos=len(h['lolos']), galat=h['galat'][:4])
    if not h['lolos']:
        return dict(info, status='kosong', alasan='0 balasan lolos juri (atau TS di luar batas aman)')
    tulis.tandai_politik(conn, h['lolos'], (h.get('ts') or {}).get('teks'), sekarang)
    uid = usulan.buat(conn, 'nimbrung', h['lolos'], ts_url=url, ts_teks=(h.get('ts') or {}).get('teks'),
                      kartu_wa=not otomatis)
    if otomatis:        # pemilik 12 Nov: balasan tidak menunggu jawaban; makin cepat masuk makin banyak yang melihat
        status = usulan.kirim_langsung(conn, uid, sekarang)
        return dict(info, status=status or 'gagal', usulan=uid, ts=url, otomatis=True,
                    opsi=[d['teks'][:80] for d in h['lolos'][:usulan.MAKS_OPSI]])
    return dict(info, status='diusulkan', usulan=uid, ts=url, opsi=[d['teks'][:80] for d in h['lolos'][:usulan.MAKS_OPSI]])


def kabar_kiriman(conn, jenis, k, d, ts=None):
    """Kabar WA tiap post/nimbrung yang terkirim (atau gagal kirim)."""
    if k.get('status') == 'terkirim':
        r = conn.execute('SELECT url FROM post WHERE id = ?', (k.get('id'),)).fetchone()
        s = d.get('skor') or {}
        kabar.kabarkan(conn, '%s terkirim (skor %s, janji %s, %s)%s\n"%s"\n%s' % (
            jenis, s.get('peluang'), s.get('janji'), d.get('penulis'), '\nbalas ke: %s' % ts if ts else '', d['teks'],
            (r['url'] if r and r['url'] else '(url menyusul)')))
    elif k.get('status') == 'gagal':
        kabar.kabarkan(conn, 'GAGAL kirim %s: %s' % (jenis, k.get('alasan')), kunci='gagal-kirim', jeda_ulang_jam=1)


def lewat_titik(conn, sekarang, terakhir):
    """-> id post/nimbrung sendiri yang melewati titik pantau di antara `terakhir` dan `sekarang`."""
    ids = []
    for r in conn.execute("SELECT id, terbit FROM post WHERE status = 'tayang' AND terbit IS NOT NULL "
                          "AND jenis IN ('post', 'nimbrung')"):
        t = waktu.urai(r['terbit'])
        lama = (terakhir - t).total_seconds() / 60 if terakhir else -1
        kini = (sekarang - t).total_seconds() / 60
        if any(lama < titik <= kini for titik in TITIK_PANTAU):
            ids.append(r['id'])
    return ids


def perlu_pantau(conn, sekarang, terakhir):
    """True bila ada post/nimbrung sendiri yang melewati titik pantau sejak `terakhir`, atau sudah lama tidak dibaca."""
    if terakhir is None or (sekarang - terakhir).total_seconds() / 60 >= PANTAU_PALING_JARANG:
        return True
    return bool(lewat_titik(conn, sekarang, terakhir))


def pantau(conn, sekarang=None, paksa=False):
    sekarang = sekarang or waktu.sekarang()
    t = _keadaan(conn, 'otomat_pantau')
    terakhir = waktu.urai(t) if t else None
    laporan_malam(conn, sekarang)                 # tidak boleh terlewat walau pantau 'lewat'
    jwb = jawab_balasan(conn, sekarang)
    if not paksa and not perlu_pantau(conn, sekarang, terakhir):
        return {'status': 'lewat', 'alasan': 'belum ada titik pantau', 'jawab': jwb}
    # halaman post (views) hanya dibuka untuk yang sedang di titik pantau; baca rutin 3 jam cukup profil saja
    perbarui_profil(conn, sekarang=sekarang, hanya=lewat_titik(conn, sekarang, terakhir))
    _keadaan(conn, 'otomat_pantau', waktu.iso(sekarang))
    hasil = {'status': 'dibaca', 'arsip': [], 'jawab': jwb}
    menang = evaluasi_post_menonjol(conn, sekarang)
    if menang:
        hasil['evaluasi_dipicu'] = menang
    else:                                         # bedah +2 / +24 jam (kaizen 18 Nov); post menonjol sudah dibedah di atas
        bedah = bedah_titik(conn, sekarang)
        if bedah:
            hasil['bedah'] = bedah
    try:                                          # 28 Nov: jawaban komentar yang tembus 200 views = contoh disukai penulis jawaban
        from alat import rasa
        rasa.bagus_dari_angka(conn)
    except Exception:                             # noqa: BLE001
        pass
    from alat import utas                         # 27 Nov: utas yang dinimbrungi dibaca ulang +3j/+24j (komentar teratas, peringkat kita)
    try:
        potret = utas.potret_titik(conn, tulis.muat_profil()['akun'], sekarang)
    except Exception as e:                        # noqa: BLE001  (pemantau tambahan: tidak boleh menggagalkan pantau)
        potret = [('-', '-', 'galat: %s' % str(e)[:80])]
    if potret:
        hasil['utas'] = potret
    jadwal = kirim.muat_jadwal()
    mulai = jadwal.get('arsip_mulai')             # mis. '2026-11-20': arsip baru jalan sesudah uji sebaran selesai
    if not jadwal.get('arsip_otomatis', True) or (mulai and sekarang.date().isoformat() < mulai):
        hasil['evaluasi'] = [(p['id'], ev) for p, a, ev in arsip.calon(conn) if ev.startswith('+')]
        return hasil                              # arsip belum/tidak aktif: hanya menilai
    aturan = tuple(jadwal.get('arsip_aturan') or arsip.LAYAK)          # ARSIP v3: hanya '+24j GAGAL'
    layak = [p['id'] for p, a, ev in arsip.calon(conn) if ev in aturan and mati(p, a, sekarang, jadwal.get('arsip_syarat'))]
    kuota = jadwal.get('arsip_per_hari')
    if kuota:                                     # sedikit per hari, yang terburuk dulu (6 arsip sekaligus = pola mirip bot)
        hari = sekarang.date().isoformat()
        catatan = _keadaan(conn, 'arsip_harian') or {}
        sisa = max(kuota - (catatan.get(hari) or 0), 0)
        layak = arsip.urut_terburuk(conn, layak)[:sisa]
    if layak:
        hasil['arsip'] = arsip.arsipkan(conn, layak, segarkan=False, min_tampil=arsip.MIN_TAMPIL)
        diarsip = [x for x in hasil['arsip'] if x[1].startswith('DIARSIP')]
        if kuota and diarsip:
            _keadaan(conn, 'arsip_harian', {hari: (catatan.get(hari) or 0) + len(diarsip)})
        if diarsip:                               # 'dibiarkan' (profil minimal 3 post) tidak dikabarkan tiap pantau
            kabar.kabarkan(conn, 'diarsip otomatis:\n' + '\n'.join('- %s %s' % x for x in diarsip))
    return hasil


def jawab_balasan(conn, sekarang):
    """Jawab balasan orang yang urgen (alat/jawab.py, pemilik 18 Nov). Galat apa pun tidak boleh menggagalkan pantau,
    kecuali Berhenti (login hilang / pembatasan) yang memang harus menghentikan mesin."""
    from alat import jawab
    try:
        return jawab.jalan(conn, sekarang)
    except Berhenti:
        raise
    except Exception as e:                                   # noqa: BLE001
        return {'status': 'galat', 'alasan': str(e)[:200]}


def evaluasi_post_menonjol(conn, sekarang, jam=26):
    """Keputusan otomatis (pemilik 14 Nov: "tiap 1 jam setelah posting, 3 jam dst, keputusan langsung diterapkan"):
    begitu post utama sendiri berumur >= 1 jam terbaca MENONJOL (>= 3x median post sendiri 7 hari dan >= 30 views),
    evaluasi dijalankan saat itu juga, sehingga resepnya masuk brief penulis untuk slot berikutnya. Sekali per post.
    -> id post yang memicu | None."""
    sudah = _keadaan(conn, 'evaluasi_dipicu') or []
    # .fetchall(): kursor yang masih terbuka selama otak berpikir membuat tulisan berikutnya "database is locked" (lihat bedah_titik)
    for p in conn.execute("SELECT id, terbit, teks FROM post WHERE jenis = 'post' AND status = 'tayang' AND terbit IS NOT NULL "
                          'ORDER BY terbit DESC').fetchall():
        umur = (sekarang - waktu.urai(p['terbit'])).total_seconds() / 3600
        if p['id'] in sudah or not 1 <= umur <= jam:
            continue
        v = catat.angka_terakhir(conn, p['id']).get('views')
        med = catat.median_views(conn, acuan=p['terbit'], kecuali=p['id'])
        if v is None or med is None or v < evaluasi.MENANG_VIEWS or v < evaluasi.MENANG_KALI * max(med, 1):
            continue
        _keadaan(conn, 'evaluasi_dipicu', (sudah + [p['id']])[-30:])
        kabar.kabarkan(conn, 'post menonjol: %s views pada +%.0f jam (post lain median %g) -> evaluasi dijalankan sekarang\n"%s"'
                       % (v, umur, med, (p['teks'] or '')[:160].replace('\n', ' / ')))
        try:
            kabar.kabarkan(conn, evaluasi.teks_wa(evaluasi.jalankan(conn, sekarang=sekarang, alasan='post menonjol',
                                                                     fokus=p['id'])))
        except (OtakGagal, ValueError) as e:
            kabar.kabarkan(conn, 'evaluasi post menonjol gagal: %s' % str(e)[:200])
        return p['id']
    return None


def bedah_titik(conn, sekarang, jendela_jam=6):
    """Bedah tiap post utama di +2 jam dan +24 jam (cara mesin Sekar: "posting 5 jam lalu gagal, langsung auto evaluasi
    by mesin", hasilnya langsung diterapkan ke post berikutnya). Satu bedah per pantau, sekali per post per titik; buku
    kaizen diperbarui, bukan di-reset. -> 'id@titik' | None."""
    a = evaluasi.aturan_kaizen()
    sudah = set(_keadaan(conn, 'kaizen_bedah') or [])
    # 25 Des: tanpa .fetchall() kursor tetap terbuka selama evaluasi (±1 menit). Begitu proses lain menulis ke DB, potret baca koneksi ini
    # basi dan catatan biaya langsung gagal "database is locked" (tenggat berapa pun tidak menolong); bedahnya hilang.
    for p in conn.execute("SELECT id, terbit FROM post WHERE jenis = 'post' AND terbit IS NOT NULL ORDER BY terbit").fetchall():
        umur = (sekarang - waktu.urai(p['terbit'])).total_seconds() / 3600
        for t in a['titik_bedah_jam']:
            kunci = '%s@%d' % (p['id'], t)
            if kunci in sudah or not t <= umur < t + jendela_jam:
                continue
            _keadaan(conn, 'kaizen_bedah', (sorted(sudah) + [kunci])[-200:])
            try:
                h = evaluasi.jalankan(conn, sekarang=sekarang, alasan='bedah post +%d jam' % t, fokus=p['id'])
                kabar.kabarkan(conn, evaluasi.teks_wa(h))
            except (OtakGagal, ValueError) as e:
                kabar.kabarkan(conn, 'bedah post +%d jam gagal: %s' % (t, str(e)[:200]), kunci='bedah-gagal', jeda_ulang_jam=3)
            return kunci
    return None


def mati(p, a, sekarang, syarat):
    """Pemilik 19 Nov: "kalau konten jelek mending diarsip, tapi yang bagus-bagus kayak yang baru-baru ga perlu". Tanpa
    `arsip_syarat` = semua kandidat lolos (perilaku lama). Dengan syarat: hanya post yang benar-benar mati, cukup umur.
    19 Nov: aturan '+24j GAGAL' (relatif median) sempat menandai post terbaik minggu itu (104-188 views) sebagai gagal;
    S4 Sekar 293 views @+2 jam lalu jadi 113 rb views esoknya (post bisa meledak belakangan)."""
    if not syarat:
        return True
    umur = (sekarang - waktu.urai(p['terbit'])).total_seconds() / 3600
    return (umur >= syarat.get('umur_jam_min', 72) and (a.get('views') or 0) <= syarat.get('views_maks', 19)
            and (a.get('suka') or 0) <= syarat.get('suka_maks', 0))


def laporan_malam(conn, sekarang):
    if (sekarang.hour, sekarang.minute) < JAM_LAPORAN or _keadaan(conn, 'laporan_tanggal') == sekarang.date().isoformat():
        return
    _keadaan(conn, 'laporan_tanggal', sekarang.date().isoformat())
    kabar.kabarkan(conn, kabar.teks_laporan(conn, sekarang))
    try:                                          # evaluasi jenis post tiap malam (masuk brief penulis besok)
        kabar.kabarkan(conn, evaluasi.teks_wa(evaluasi.jalankan(conn, sekarang=sekarang, alasan='tinjau malam')))
    except (OtakGagal, ValueError) as e:
        kabar.kabarkan(conn, 'evaluasi malam gagal: %s' % str(e)[:200])
    j = pulih.jantung(conn, sekarang)
    if j:
        kabar.kabarkan(conn, j)
    try:                                          # kaizen angka: ambang skor post saat pemilik diam (pemilik 21 Nov)
        h = ambang_skor.kalibrasi(conn, sekarang)
        _log({'perintah': 'ambang', 'waktu': waktu.iso(sekarang), 'hasil': h})
        if h['berubah']:
            kabar.kabarkan(conn, ambang_skor.teks_wa(h))
    except Exception as e:                        # noqa: BLE001 - kalibrasi tidak boleh menggagalkan laporan malam
        kabar.kabarkan(conn, 'kalibrasi ambang gagal: %s' % str(e)[:200])


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.otomat', description='otomasi mesin nicho (VPS)')
    ap.add_argument('perintah', choices=('radar', 'slot', 'nimbrung', 'pantau', 'putus', 'evaluasi', 'kutip'))
    ap.add_argument('slot', nargs='?')
    ap.add_argument('--paksa', action='store_true', help='pantau: baca profil walau belum ada titik pantau')
    arg = ap.parse_args(argv)
    conn = db.buka()
    awal = waktu.sekarang()
    try:
        if arg.perintah == 'radar':
            hasil = radar(conn, awal, cari=4, gulir=6, tren_jam=1)
        elif arg.perintah == 'slot':
            hasil = slot(conn, arg.slot, awal)
        elif arg.perintah == 'nimbrung':
            hasil = nimbrung(conn, awal)
        elif arg.perintah == 'kutip':
            hasil = kutip(conn, awal, arg.slot)
        elif arg.perintah == 'evaluasi':
            p = evaluasi.jalankan(conn, sekarang=awal)
            kabar.kabarkan(conn, evaluasi.teks_wa(p))
            hasil = {'status': 'dievaluasi', 'perubahan': p.get('perubahan'), 'papan': p.get('papan')}
        elif arg.perintah == 'putus':
            hasil = {'status': 'putus', 'usulan': usulan.putus(conn, awal)}
            if not hasil['usulan']:
                return                                # tidak ada yang diputuskan: jangan penuhi log
        else:
            hasil = pantau(conn, awal, arg.paksa)
    except Berhenti as e:
        hasil = {'status': 'BERHENTI', 'alasan': str(e)}
        kabar.kabarkan(conn, 'ALARM mesin BERHENTI (%s): %s' % (arg.perintah, str(e)[:300]), kunci='berhenti',
                       jeda_ulang_jam=3)
    except OtakGagal as e:
        hasil = {'status': 'otak gagal', 'alasan': str(e)[:300]}
        kabar.kabarkan(conn, 'ALARM otak gagal (%s): %s' % (arg.perintah, str(e)[:300]), kunci='otak-gagal',
                       jeda_ulang_jam=3)
    _log(dict(hasil, perintah=arg.perintah, mulai=waktu.iso(awal), selesai=waktu.iso(waktu.sekarang())))
    if hasil.get('status') == 'BERHENTI':
        sys.exit(2)


if __name__ == '__main__':
    main()
