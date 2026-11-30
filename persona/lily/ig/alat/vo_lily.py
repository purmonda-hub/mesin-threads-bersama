"""VO SEMENTARA Reels Lily dengan Gemini TTS di Vertex project mesin nicho/Lily (NICHO_VERTEX_*; /etc/nicho/otak.env),
bukan kunci proyek horor. Dipakai sampai clone suara pemilik siap (pemilik 26 Nov). Label AI wajib di caption.

  set -a; . /etc/nicho/otak.env; set +a
  PYTHONPATH=~/proyek-affiliasi-kreana python3 persona/lily/ig/alat/vo_lily.py <folder_episode> [--suara Callirrhoe]

Masukan : <episode>/vo_segmen.json  [{"id": "S01", "suara": "lily", "teks": "...", "ucap": "(opsional, teks untuk TTS)",
          "jeda_sebelum": 0.35, "tempo": 1.1}, ...]   (format sama dengan proyek horor, supaya alat/rapikan_vo.py dan
          alat/jajar_kata.py horor bisa dipakai tanpa diubah)
Keluaran: <episode>/audio/vo_sementara/<id>.wav (24 kHz mono) + <id>.json (sidik: ulang hanya bila teks/suara berubah),
          baris di <episode>/manifest.jsonl. Token tidak pernah dicetak.
Pemeriksa (26 Nov: gaya "curhat lucu" membuat TTS mengarang kalimat sendiri, 15-20 dtk omongan di luar naskah): tiap segmen didengar
ulang dengan faster-whisper; jumlah kata yang terdengar harus 0,7-1,3x naskah, kalau tidak dibuat ulang (maks 4x, ambil yang paling
dekat). Jalankan dengan Python .venv horor supaya faster-whisper tersedia:
  ~/animasi-horor/.venv/bin/python persona/lily/ig/alat/vo_lily.py <folder_episode>
"""
import argparse
import base64
import datetime
import json
import os
import time
import wave

import numpy as np
import requests

from alat.otak import TokenPerintah

MODEL = 'gemini-2.5-flash-tts'
RATE = 24000
# Petunjuk gaya TIDAK boleh memuat titik dua: TTS memakai titik dua pertama sebagai batas petunjuk/ucapan (pelajaran horor 23 Nov).
# v1 (26 Nov) dinilai pemilik "boring": gaya dibuat lebih hidup dan jenaka, tetap tanpa dibuat-buat.
GAYA = ('Bacakan dalam bahasa Indonesia sehari-hari sebagai ibu rumah tangga usia 30-an yang curhat lucu ke sahabatnya lewat voice note, '
        'ekspresif dan jenaka, tempo cukup cepat dan bersemangat, beri penekanan pada bagian yang lucu dan ucapan orang, '
        'naik turun nada seperti orang bercerita seru, tidak datar dan tidak seperti penyiar. '
        'Ucapkan teks berikut PERSIS apa adanya, sekali saja, tanpa menambah, mengulang, atau mengubah kata')


def ucap(token, project, teks, suara):
    url = ('https://aiplatform.googleapis.com/v1/projects/%s/locations/global/publishers/google/models/%s:generateContent'
           % (project, MODEL))
    badan = {'contents': [{'role': 'user', 'parts': [{'text': '%s: %s' % (GAYA, teks)}]}],
             'generationConfig': {'responseModalities': ['AUDIO'],
                                  'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': suara}}}}}
    for coba in range(3):
        r = requests.post(url, json=badan, headers={'Authorization': 'Bearer ' + token()}, timeout=180)
        if r.status_code == 200:
            break
        time.sleep(5 * (coba + 1))
    if r.status_code != 200:
        raise SystemExit('TTS gagal %s: %s' % (r.status_code, r.text[:300]))
    d = r.json()
    pcm = b''.join(base64.b64decode(p['inlineData']['data'])
                   for p in d['candidates'][0]['content']['parts'] if p.get('inlineData'))
    return pcm, d.get('usageMetadata', {})


_whisper = None


def kata_terdengar(pcm):
    global _whisper
    from faster_whisper import WhisperModel
    _whisper = _whisper or WhisperModel('small', device='cpu', compute_type='int8')
    a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    a = np.interp(np.arange(0, len(a), RATE / 16000), np.arange(len(a)), a).astype(np.float32)   # 24 kHz -> 16 kHz
    segs, _ = _whisper.transcribe(a, language='id', vad_filter=True)
    return ' '.join(x.text.strip() for x in segs)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('episode')
    a.add_argument('--suara', default='Callirrhoe')
    o = a.parse_args()
    ep = os.path.abspath(o.episode)
    project = os.environ.get('NICHO_VERTEX_PROJECT')
    if not project:
        raise SystemExit('NICHO_VERTEX_PROJECT belum diatur: muat /etc/nicho/otak.env dulu')
    token = TokenPerintah()
    segmen = json.load(open(os.path.join(ep, 'vo_segmen.json'), encoding='utf-8'))
    folder = os.path.join(ep, 'audio', 'vo_sementara')
    os.makedirs(folder, exist_ok=True)
    for s in segmen:
        teks = s.get('ucap') or s['teks']
        jalur, sidik = os.path.join(folder, s['id'] + '.wav'), os.path.join(folder, s['id'] + '.json')
        tanda = {'teks': teks, 'suara': o.suara, 'gaya': GAYA}
        if os.path.exists(jalur) and os.path.exists(sidik) and json.load(open(sidik, encoding='utf-8')) == tanda:
            continue
        target = len(teks.split())
        terbaik = None
        for coba in range(4):
            pcm, pakai = ucap(token, project, teks, o.suara)
            dengar = kata_terdengar(pcm)
            rasio = len(dengar.split()) / max(1, target)
            if terbaik is None or abs(rasio - 1) < abs(terbaik[2] - 1):
                terbaik = (pcm, pakai, rasio, dengar)
            if 0.7 <= rasio <= 1.3:
                break
            print('%-4s ulang (rasio kata %.2f): %s' % (s['id'], rasio, dengar[:120]), flush=True)
        pcm, pakai, rasio, dengar = terbaik
        if not 0.7 <= rasio <= 1.3:
            print('%-4s PERINGATAN: tetap melenceng setelah 4x (rasio %.2f)' % (s['id'], rasio), flush=True)
        with wave.open(jalur, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm)
        json.dump(tanda, open(sidik, 'w', encoding='utf-8'), ensure_ascii=False)
        with open(os.path.join(ep, 'manifest.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'waktu': datetime.datetime.now().isoformat(timespec='seconds'), 'id': s['id'], 'mesin': 'vertex-tts',
                                'model': MODEL, 'suara': o.suara, 'token_masuk': pakai.get('promptTokenCount'),
                                'token_keluar': pakai.get('candidatesTokenCount')}, ensure_ascii=False) + '\n')
        print('%-4s %5.1f dtk' % (s['id'], len(pcm) / 2 / RATE), flush=True)


if __name__ == '__main__':
    main()
