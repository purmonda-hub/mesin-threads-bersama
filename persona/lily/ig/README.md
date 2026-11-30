# Reels/carousel Instagram goresanlily

Naskah: skill `naskah-lily` + `docs/rancangan/aturan-naskah-reels-lily.md` → `naskah/NNN_*.md`, fakta di `kartu-fakta.md`.
Rencana & keputusan pemilik: `docs/progres/goresanlily.md` §Rencana Instagram. **Belum ada posting otomatis** (butuh akun IG profesional,
izin API, dan "pasang" pemilik).

## Produksi satu Reels (v0, 26 Nov 2026)
Folder kerja episode di VPS, di luar repo: `~/lily-reels/NNN_<judul>/` berisi `prompt/gambar.json`, `vo_segmen.json`, `adegan.json`
(salinannya ikut di `episode/NNN_<judul>/` repo ini setelah jadi). Alat proyek horor dipakai **tanpa diubah**.

```sh
EP=~/lily-reels/001_stok-bawang; R=~/proyek-affiliasi-kreana
# 1. gambar (agy proyek horor, akun Google pemilik)
PATH=~/animasi-horor/bin:~/.local/bin:$PATH python3 ~/animasi-horor/alat/gambar_agy.py $EP
~/animasi-horor/.venv/bin/python -I $R/persona/lily/ig/alat/rapikan_gambar.py $EP        # tutup pita putih agy
# 2. suara sementara (Vertex mesin nicho/Lily, bukan kunci horor)
(set -a; . /etc/nicho/otak.env; set +a; PYTHONPATH=$R ~/animasi-horor/.venv/bin/python $R/persona/lily/ig/alat/vo_lily.py $EP)   # + pemeriksa Whisper
~/animasi-horor/.venv/bin/python ~/animasi-horor/alat/rapikan_vo.py $EP --sumber audio/vo_sementara --jeda-maks 0.45 --ekor 1.5
~/animasi-horor/.venv/bin/python ~/animasi-horor/alat/jajar_kata.py $EP
# 3. timeline + render (node_modules = symlink ke ~/animasi-horor/render/node_modules)
python3 $R/persona/lily/ig/alat/susun_lily.py $EP
cd $R/persona/lily/ig/render && npx remotion render src/index.ts Lily $EP/render/NNN_v1.mp4 \
  --props=$EP/render/timeline.json --public-dir=$EP --concurrency=3
```

- `vo_segmen.json`: `tempo` per segmen (1,18 = ±127 kata/menit), `ucap` = ejaan untuk TTS bila beda dari teks layar ("mental lod").
- `adegan.json`: gambar per kelompok segmen, gerak kamera, dan tempelan (`judul`, `chip`, `chat`, `lencana`) yang muncul tepat di kata VO.
- **Tokoh bergerak (lapisan)**: tokoh digambar agy di latar **magenta** #FF00FF (bukan hijau: celana Lily hijau sage ikut terhapus),
  lalu `~/animasi-horor/.venv/bin/python -I alat/siapkan_lapisan.py $EP L01 L02` -> `aset/lapisan/*.png` + `lapisan.json`. Di timeline,
  `adegan.tokoh` = pose bergantian per waktu (kaki jadi jangkar), bernapas, sedikit mengayun, dan memantul saat ganti pose.
  Contoh: `~/lily-reels/uji-gerak` (26 Nov).
- Tanpa emoji di tempelan: Chromium VPS tidak punya font emoji.
- **v2 (26 Nov)**: gaya chibi pemilik (acuan GAYA01/06/07 di `aset/mentah`), latar tanpa tokoh (B*), tokoh berpose di latar magenta
  (LA*/SA*) -> lapisan; musik Lyria (`~/lily-reels/musik/`) dan bunyi (`~/lily-reels/bunyi/`) diisi otomatis oleh susun_lily.py.
- Label AI tampil kecil di pojok video, dan wajib ada di caption.
