"""Benchmark model (permintaan pemilik 11 Nov 2026: "gemini carbon baru saja rilis, tolong buatkan benchmark baru").

Dua uji, keduanya apple-to-apple (bahan, prompt, dan urutan yang SAMA untuk semua model):

  python -m alat.benchmark juri      tiap model menilai BUTA sampel pasar berlabel menang/kalah (data/kalibrasi/sampel.json,
                                     pilihan & urutan sama dengan kalibrasi 8 Nov) -> AUC peluang, AUC arousal, waktu, token
  python -m alat.benchmark penulis   tiap model menulis draf post dari brief pasar yang sama; draf dinilai panel juri lintas
                                     keluarga -> peluang, lolos gerbang, tebak_ai, cringe, arousal, panjang

Model yang diuji: env BENCH_MODEL atau --model (bawaan: claude2, vertex:gemini-4-argon, vertex:gemini-4-carbon). Model
Claude tertentu: `claude2:claude-opus-5-5`, `claude2:claude-fable-5-2` (tanpa nama model = bawaan akun, 11 Nov: Fable 5.2). Hasil: data/benchmark/<uji>-<tanggal>.json. TIDAK menyentuh data/kalibrasi_juri.json
(kalibrasi yang dipakai gerbang mesin) dan tidak menulis ke tabel draf produksi (pakai NICHO_DB salinan untuk `penulis`).
"""
import argparse
import concurrent.futures as cf
import json
import os
import random
import statistics
import time

from alat import AKAR, db, juri, kalibrasi, waktu
from alat.otak import JALUR, Otak, OtakGagal, VertexGemini

FOLDER = os.path.join(AKAR, 'data', 'benchmark')
MODEL_BAWAAN = 'claude2,vertex:gemini-4-argon,vertex:gemini-4-carbon'


class Hitung:
    """Pembungkus otak: mencatat jumlah panggilan, detik, dan token tiap model."""

    def __init__(self, nama, otak):
        self.nama, self.otak, self.jalur = nama, otak, getattr(otak.jalur[0], 'jalur', nama)
        self.n = self.detik = self.masuk = self.keluar = self.gagal = 0
        self.model = None

    def tanya(self, sistem, pesan, keperluan=''):
        t0 = time.time()
        try:
            h = self.otak.tanya(sistem, pesan, keperluan)
        except OtakGagal:
            self.gagal += 1
            raise
        self.n += 1
        self.detik += time.time() - t0
        self.masuk += h.get('token_masuk') or 0
        self.keluar += h.get('token_keluar') or 0
        self.model = h.get('model') or self.model
        return h

    def ringkas(self):
        return {'model': self.model, 'panggilan': self.n, 'gagal': self.gagal,
                'detik_per_panggilan': round(self.detik / self.n, 1) if self.n else None,
                'token_masuk': self.masuk, 'token_keluar': self.keluar}


def daftar_model(teks=None):
    """'claude2,vertex:gemini-4-carbon' -> [(nama, Hitung)]. Nama = label di laporan."""
    hasil = []
    for a in (teks or os.environ.get('BENCH_MODEL') or MODEL_BAWAAN).split(','):
        jalur, _, model = a.strip().partition(':')
        if jalur == 'vertex':
            hasil.append((model or 'gemini-4-argon', Hitung(model, Otak([VertexGemini(model=model or None)]))))
        elif jalur in JALUR:
            o = JALUR[jalur](model=model) if model else JALUR[jalur]()      # mis. claude2:claude-opus-5-5
            hasil.append((a.strip(), Hitung(a.strip(), Otak([o]))))
    return hasil


def _simpan(nama, isi):
    os.makedirs(FOLDER, exist_ok=True)
    jalur = os.path.join(FOLDER, '%s-%s.json' % (nama, waktu.sekarang().strftime('%Y-%m-%d-%H%M')))
    with open(jalur, 'w', encoding='utf-8') as f:
        json.dump(isi, f, ensure_ascii=False, indent=1)
    return jalur


# ---------- uji juri ----------

def uji_juri(model, n=150, jalur_sampel=kalibrasi.JALUR_SAMPEL):
    acak = random.Random(8)                               # benih & urutan sama dengan alat.kalibrasi.uji
    with open(jalur_sampel, encoding='utf-8') as f:
        berlabel = kalibrasi.beri_label(json.load(f)['sampel'])
    menang = [s for s, y in berlabel if y]
    kalah = [s for s, y in berlabel if not y]
    k = min(n // 2, len(menang), len(kalah))
    pilih = acak.sample(menang, k) + acak.sample(kalah, k)
    acak.shuffle(pilih)
    label = {s['url']: 1 if s in menang else 0 for s in pilih}

    def nilai(nama, otak):
        per = {}
        for i in range(0, len(pilih), kalibrasi.UKURAN_BATCH):
            batch = [{'teks': s['teks'], 'mode': 'post', 'konteks': None, 'url': s['url']}
                     for s in pilih[i:i + kalibrasi.UKURAN_BATCH]]
            try:
                h = juri.nilai(otak, [], nyata=batch, acak=random.Random(i))
            except (OtakGagal, ValueError):
                continue
            for x in h['nyata']:
                per[x['url']] = x.get('skor') or {}
        return nama, per
    skor = {}
    with cf.ThreadPoolExecutor(max_workers=max(len(model), 1)) as ex:
        for nama, per in ex.map(lambda m: nilai(*m), model):
            skor[nama] = per

    def auc_butir(per, butir):
        ang = lambda u: (per.get(u) or {}).get(butir)
        pos = [ang(u) for u, y in label.items() if y and isinstance(ang(u), (int, float))]
        neg = [ang(u) for u, y in label.items() if not y and isinstance(ang(u), (int, float))]
        return kalibrasi.auc(pos, neg), len(pos) + len(neg)
    hasil = {'uji': 'juri', 'diuji': waktu.iso(waktu.sekarang()), 'n': len(label), 'model': {}}
    for nama, o in model:
        per = skor.get(nama) or {}
        a, na = auc_butir(per, 'peluang')
        ar, _ = auc_butir(per, 'arousal')
        hasil['model'][nama] = dict(o.ringkas(), auc_peluang=a, auc_arousal=ar, dinilai=na)
    hasil['berkas'] = _simpan('juri', dict(hasil, label=label, skor=skor))
    return hasil


# ---------- uji penulis ----------

def uji_penulis(model, conn, per_penulis=4, ulang=2, slot='20:00'):
    from alat import tulis
    semua = []
    for _ in range(ulang):
        h = tulis.jalankan_slot(conn, slot, per_penulis=per_penulis, putaran=1, penulis=model, panel=model,
                                pemeriksa=None)
        semua += h['semua']
        galat = h.get('galat')
    per = {}
    for nama, o in model:
        d = [x for x in semua if (x.get('penulis') or '').endswith(o.model or nama) or x.get('penulis') == nama]
        s = [x.get('skor') or {} for x in d]
        rata = lambda k: (round(statistics.mean([v[k] for v in s if isinstance(v.get(k), (int, float))]), 1)
                          if any(isinstance(v.get(k), (int, float)) for v in s) else None)
        per[nama] = dict(o.ringkas(), draf=len(d), lolos=sum(1 for x in d if x.get('lolos')),
                         peluang=rata('peluang'), arousal=rata('arousal'), tebak_ai=rata('tebak_ai'), cringe=rata('cringe'),
                         lingkup_sempit=sum(1 for v in s if v.get('lingkup') == 'sempit'),
                         karakter=round(statistics.mean([len(x['teks']) for x in d])) if d else None,
                         dinilai_oleh=sorted({j for x in d for j in (x.get('juri') or '').split(', ') if j}),
                         contoh=[{'teks': x['teks'], 'peluang': (x.get('skor') or {}).get('peluang'), 'lolos': bool(x.get('lolos')),
                                  'gagal': x.get('gagal')} for x in sorted(d, key=lambda x: -((x.get('skor') or {}).get('peluang') or 0))[:3]])
    hasil = {'uji': 'penulis', 'diuji': waktu.iso(waktu.sekarang()), 'draf': len(semua), 'galat': galat, 'model': per}
    hasil['berkas'] = _simpan('penulis', hasil)
    return hasil


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m alat.benchmark', description='benchmark model juri & penulis')
    ap.add_argument('uji', choices=('juri', 'penulis'))
    ap.add_argument('--model', help='mis. claude2,vertex:gemini-4-argon,vertex:gemini-4-carbon')
    ap.add_argument('--n', type=int, default=150)
    ap.add_argument('--sampel', default=kalibrasi.JALUR_SAMPEL, help='sampel berlabel (bawaan data/kalibrasi/sampel.json)')
    arg = ap.parse_args(argv)
    model = daftar_model(arg.model)
    h = uji_juri(model, arg.n, arg.sampel) if arg.uji == 'juri' else uji_penulis(model, db.buka())
    print(json.dumps({k: v for k, v in h.items() if k not in ('label', 'skor')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
