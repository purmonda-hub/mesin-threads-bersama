"""Waktu WIB (UTC+7). Semua stempel waktu disimpan sebagai ISO 8601 dengan offset +07:00."""
import datetime as dt

WIB = dt.timezone(dt.timedelta(hours=7), 'WIB')


def sekarang():
    return dt.datetime.now(WIB)


def iso(waktu):
    return waktu.astimezone(WIB).isoformat(timespec='minutes')


def urai(teks):
    """'2026-11-07T00:15+07:00' -> datetime (WIB). Tanpa offset dianggap WIB."""
    w = dt.datetime.fromisoformat(teks)
    return w.replace(tzinfo=WIB) if w.tzinfo is None else w.astimezone(WIB)


def selisih_menit(awal, akhir):
    return int((urai(akhir) - urai(awal)).total_seconds() // 60)
