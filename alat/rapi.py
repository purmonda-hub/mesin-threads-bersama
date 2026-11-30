"""Perapi teks kiriman yang dipakai mesin nicho DAN mesin lab (tanpa ketergantungan ke DB atau konfig mana pun)."""
import re

_TANYA_AKHIR = re.compile(
    r'(?<![-\w])(?:apa|apaan|gimana|bagaimana|siapa|kenapa|mengapa|berapa|mana|kapan)(?: (?:sih|ya|dong|nih))?$'
    r'|\b(?:g[a]k? sih|nggak sih|ga sih|kan ya|ya kan)$', re.I)
_BUKAN_TANYA = re.compile(r'\b(entah|tau|tahu|ngerti|paham|bingung|terserah|peduli|lupa|siapa pun|apa pun|apapun)\b', re.I)


def beri_tanda_tanya(teks):
    """Tiap BARIS yang jelas kalimat tanya tetapi tanpa tanda baca penutup -> ditambah "?".

    11 Nov (pemilik: "ini kan pertanyaan ya, kenapa tidak ada tanda tanya?"): prompt melarang "titik di akhir" dan model
    ikut membuang tanda tanya (sejak 10 Nov: Fable 22 dari 34 penutup tanya tanpa "?", Argon 11 dari 22), padahal di 227
    post pasar tidak ada satu pun pertanyaan penutup tanpa "?". 13 Nov (pemilik, post lab "itu salahnya di mana sih" /
    "yg beneran ngaruh yg mana"): berlaku untuk semua baris, bukan hanya baris terakhir, dan kata tanya boleh diikuti
    partikel (sih/ya/dong/nih). Tidak ditambah bila 6 kata terakhir baris memuat penanda pernyataan ("entah kenapa",
    "ga tau harus gimana"), dan baris berisi link dibiarkan."""
    baris = (teks or '').rstrip().split('\n')
    for i, b in enumerate(baris):
        akhir = b.rstrip()
        if not akhir or not akhir[-1].isalnum() or 'http' in akhir.lower() or '{' in akhir:
            continue
        if _TANYA_AKHIR.search(akhir) and not _BUKAN_TANYA.search(' '.join(akhir.split()[-6:])):
            baris[i] = akhir + '?'
    return '\n'.join(baris)
