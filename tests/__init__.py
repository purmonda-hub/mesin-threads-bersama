"""Tes tidak boleh membaca keadaan mesin yang sedang jalan (VPS): berkas kalibrasi juri & status rehat jalur AI."""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix='nicho-tes-')
os.environ['NICHO_KALIBRASI'] = os.path.join(_TMP, 'tidak-ada-kalibrasi.json')
os.environ['NICHO_REHAT'] = os.path.join(_TMP, 'rehat.json')
os.environ['NICHO_PELAJARAN'] = os.path.join(_TMP, 'pelajaran.json')
os.environ['NICHO_UJI'] = '1'            # lihat alat/otak.py: model asli menolak dipanggil dari tes
