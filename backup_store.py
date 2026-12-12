"""قالب پشتیبان رمزنگاری‌شده‌ی CITYDATAPEOPLE (نسخه ۲).

ساختار فایل:
    MAGIC (۶ بایت)  +  توکن Fernet که با کلید مخصوص پشتیبان رمزنگاری شده است.

کلید پشتیبان از رمز اصلی برنامه مشتق می‌شود، ولی با یک برچسب جداگانه،
پس با کلید پایگاه داده یکی نیست. داخل توکن یک آرشیو فشرده‌ی JSON است که همه‌ی
پرونده‌ها را با کامل‌ترین شکل داده‌شان نگه می‌دارد: مشخصات، عکس شاخص،
تمام عکس‌های گالری و زمان‌های ثبت. هیچ داده‌ای بدون رمز در فایل نیست.
"""

import json
import zlib
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken

MAGIC = b"CDPBK\x02"
FORMAT = "CITYDATAPEOPLE-BACKUP"
VERSION = 2


def _now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def is_v2(blob: bytes) -> bool:
    return blob.startswith(MAGIC)


def pack(records, backup_fernet: Fernet) -> bytes:
    """لیست پرونده‌ها را به یک بلاب رمزنگاری‌شده تبدیل می‌کند."""
    payload = {
        "format": FORMAT,
        "version": VERSION,
        "created_at": _now_iso(),
        "count": len(records),
        "records": records,
    }
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return MAGIC + backup_fernet.encrypt(zlib.compress(raw, 9))


def unpack(blob: bytes, backup_fernet: Fernet):
    """بلاب نسخه ۲ را رمزگشایی و اعتبارسنجی می‌کند و لیست پرونده‌ها را برمی‌گرداند."""
    if not is_v2(blob):
        raise ValueError("این فایل پشتیبان نسخه‌ی سازگار با CITYDATAPEOPLE نیست.")
    try:
        raw = zlib.decompress(backup_fernet.decrypt(blob[len(MAGIC):]))
    except (InvalidToken, zlib.error) as exc:
        raise ValueError("رمز نادرست است یا فایل پشتیبان آسیب دیده است.") from exc
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("ساختار داخلی فایل پشتیبان معتبر نیست.") from exc

    if not isinstance(payload, dict) or payload.get("format") != FORMAT:
        raise ValueError("این فایل پشتیبان متعلق به CITYDATAPEOPLE نیست.")
    if int(payload.get("version", 0)) > VERSION:
        raise ValueError("این پشتیبان با نسخه‌ی جدیدتری از برنامه ساخته شده است.")

    records = payload.get("records")
    if not isinstance(records, list):
        raise ValueError("ساختار داخلی فایل پشتیبان معتبر نیست.")
    for rec in records:
        if not isinstance(rec, dict) or not isinstance(rec.get("data"), dict):
            raise ValueError("ساختار داخلی فایل پشتیبان معتبر نیست.")
        if not isinstance(rec.get("gallery_b64", []), list):
            raise ValueError("ساختار داخلی فایل پشتیبان معتبر نیست.")
    return records
