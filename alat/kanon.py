"""Kanon persona (handover 8 Nov, U-AF-269): fakta akun yang sudah terbit. Draf baru tidak boleh bertentangan.

Pelajaran akun percontohan: mesin tidak punya ingatan persona, jadi draf mengarang fakta yang bertentangan dengan post
lama. Kanon ada di konfig/kanon.json:
- penulis menerima kanon di brief (`teks()` -> {kanon} di prompt);
- pemeriksa TERPISAH (`cek()`) menolak draf yang bentrok sebelum dinilai juri. Juri buta tidak melihat kanon (K-39).
"""
import json
import os

from alat import AKAR
from alat.otak import ambil_json

JALUR_KANON = os.path.join(AKAR, 'konfig', 'kanon.json')
JALUR_PROMPT = os.path.join(AKAR, 'prompt', 'kanon.md')


def muat(jalur=JALUR_KANON):
    try:
        with open(jalur, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def teks(kanon):
    """Kanon sebagai daftar untuk brief penulis / pesan pemeriksa."""
    if not kanon:
        return '(belum ada kanon)'
    baris = ['Fakta yang sudah terbit (JANGAN dibantah):']
    baris += ['- %s' % f['fakta'] for f in kanon.get('fakta') or ()]
    if kanon.get('belum_diputuskan'):
        baris.append('Belum diputuskan pemilik (JANGAN dikunci dengan detail spesifik):')
        baris += ['- %s' % x for x in kanon['belum_diputuskan']]
    return '\n'.join(baris)


def cek(otak, kanon, draf, konteks=(), riwayat=()):
    """-> {indeks draf: alasan} untuk draf yang bentrok dengan kanon ATAU melanggar aturan fakta (mengaku berbuat hal yang
    bisa dicek, menyatakan detail peristiwa sebagai kepastian sendiri, menuduh/menebak pelaku; 12 Nov). `konteks` =
    post yang ditunggangi/dibalas [{id, teks}], supaya pemeriksa tahu detail mana yang memang ada di sumbernya.
    Tanpa kanon/draf -> {}."""
    if not kanon or not draf:
        return {}
    with open(JALUR_PROMPT, encoding='utf-8') as f:
        sistem = f.read()
    dipakai = {d.get('konteks') for d in draf if d.get('konteks')}
    sumber = '\n\n'.join('[%s] %s' % (k['id'], (k.get('teks') or '').strip()[:500]) for k in konteks or ()
                         if k.get('id') in dipakai)
    lama = '\n'.join('- %s' % (t or '').strip().replace('\n', ' / ')[:200] for t in riwayat or () if (t or '').strip())
    pesan = '## Kanon akun\n%s\n\n%s%s## Draf (%d)\n\n%s' % (
        teks(kanon), '## Konteks (post yang ditunggangi/dibalas)\n%s\n\n' % sumber if sumber else '',
        '## Kiriman lama akun ini (jangan diulang isinya)\n%s\n\n' % lama if lama else '', len(draf),
        '\n\n---\n\n'.join('id: %d%s\n%s' % (i, ' · menanggapi %s' % d['konteks'] if d.get('konteks') else '',
                                              d['teks'].strip()) for i, d in enumerate(draf, 1)))
    jawab = otak.tanya(sistem, pesan, keperluan='kanon')
    data = ambil_json(jawab['teks'])
    hasil = {}
    for x in data if isinstance(data, list) else []:
        if not isinstance(x, dict) or x.get('bentrok') is not True:
            continue
        try:
            i = int(x.get('id')) - 1
        except (TypeError, ValueError):
            continue
        if 0 <= i < len(draf):
            hasil[i] = x.get('alasan') or 'bentrok dengan kanon'
    return hasil
