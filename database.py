import base64
import os
import hashlib
import hmac
import json
import re
import secrets
import shutil
import sqlite3
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from config import DB_PATH, BACKUP_DIR
from security import CryptoContext, encrypt_bytes, decrypt_bytes
from backup_store import pack, unpack, is_v2


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return value.replace("ي", "ی").replace("ك", "ک").replace("ۀ", "ه")


def words(value: str):
    return list(dict.fromkeys(re.findall(r"[\w]+", normalize_text(value), flags=re.UNICODE)))


def digits_only(value: str) -> str:
    text = unicodedata.normalize("NFKC", str(value or ""))
    translated = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    return "".join(ch for ch in translated if ch.isdigit())


class PeopleDatabase:
    """Encrypted local profile store with keyed prefix indexes for fast demo search."""
    def __init__(self, crypto: CryptoContext):
        self.crypto = crypto
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        con = sqlite3.connect(DB_PATH, timeout=30)
        con.execute("PRAGMA foreign_keys=ON")
        con.execute("PRAGMA busy_timeout=30000")
        return con

    def initialize(self):
        with self.connect() as con:
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("PRAGMA synchronous=NORMAL")
            con.execute("PRAGMA temp_store=MEMORY")
            con.execute("PRAGMA cache_size=-32000")
            con.execute("""
                CREATE TABLE IF NOT EXISTS people (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    encrypted_payload BLOB NOT NULL
                )
            """)
            con.execute("""
                CREATE TABLE IF NOT EXISTS gallery_images (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
                    position INTEGER NOT NULL,
                    encrypted_image BLOB NOT NULL
                )
            """)
            con.execute("CREATE INDEX IF NOT EXISTS idx_gallery_record ON gallery_images(record_id, position)")
            con.execute("""
                CREATE TABLE IF NOT EXISTS search_index (
                    record_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
                    token_hash BLOB NOT NULL,
                    PRIMARY KEY(record_id, token_hash)
                ) WITHOUT ROWID
            """)
            con.execute("CREATE INDEX IF NOT EXISTS idx_search_token ON search_index(token_hash, record_id)")
            # One-time index migration: include the newly added profile identifier
            # while preserving all previously encrypted profile fields.
            schema_version = con.execute("PRAGMA user_version").fetchone()[0]
            total = con.execute("SELECT COUNT(*) FROM people").fetchone()[0]
            indexed = con.execute("SELECT COUNT(*) FROM search_index").fetchone()[0]
            if total and (not indexed or schema_version < 3):
                rows = con.execute("SELECT id, created_at, updated_at, encrypted_payload FROM people ORDER BY id").fetchall()
                for row in rows:
                    record_id, created, updated, payload = row
                    data = json.loads(decrypt_bytes(self.crypto.fernet, payload).decode("utf-8"))
                    if not data.get("record_code"):
                        data["record_code"] = "CDP-" + secrets.token_hex(4).upper()
                        encrypted = encrypt_bytes(self.crypto.fernet, json.dumps(data, ensure_ascii=False).encode("utf-8"))
                        con.execute("UPDATE people SET encrypted_payload=? WHERE id=?", (encrypted, record_id))
                    self._write_index(con, record_id, data)
            con.execute("PRAGMA user_version=3")

    def _hash_token(self, token: str) -> bytes:
        return hmac.new(self.crypto.search_key, token.encode("utf-8"), hashlib.sha256).digest()

    def _index_hashes(self, data: dict):
        values = [data.get("first", ""), data.get("last", ""), data.get("record_code", ""), data.get("national_id", ""), data.get("plate", ""), data.get("contact_numbers", "")]
        values.extend(data.get(key, "") for key in ("vehicles",))
        hashes = set()
        for value in values:
            for word in words(value):
                # Prefix hashes support fast starts-with search without storing names in plaintext.
                for length in range(2, min(len(word), 32) + 1):
                    hashes.add(self._hash_token(word[:length]))

        # Index every 2+ digit substring of ID and phone values. This supports
        # partial lookups even when users type Persian digits or separators.
        identifiers = [digits_only(data.get("national_id", ""))]
        identifiers.extend(digits_only(part) for part in re.split(r"[,،;\n]+", str(data.get("contact_numbers", ""))))
        for value in identifiers:
            value = value[:32]
            for start in range(len(value)):
                for end in range(start + 2, min(len(value), start + 32) + 1):
                    hashes.add(self._hash_token(value[start:end]))
        return hashes

    def _decode(self, row):
        record_id, created, updated, payload = row
        data = json.loads(decrypt_bytes(self.crypto.fernet, payload).decode("utf-8"))
        # Gallery images are encrypted individually in SQLite, separate from the
        # profile's featured image. No image path is ever persisted.
        with self.connect() as con:
            gallery_rows = con.execute(
                "SELECT encrypted_image FROM gallery_images WHERE record_id=? ORDER BY position, id",
                (record_id,)
            ).fetchall()
        data["gallery_b64"] = [
            base64.b64encode(decrypt_bytes(self.crypto.fernet, row[0])).decode("ascii")
            for row in gallery_rows
        ]
        return {"id": record_id, "created_at": created, "updated_at": updated, **data}

    def _write_index(self, con, record_id: int, data: dict):
        con.execute("DELETE FROM search_index WHERE record_id=?", (record_id,))
        con.executemany(
            "INSERT OR IGNORE INTO search_index(record_id, token_hash) VALUES(?,?)",
            [(record_id, value) for value in self._index_hashes(data)]
        )

    def save_record(self, data, record_id=None):
        stamp = now_iso()
        clean = dict(data)
        gallery_images = clean.pop("gallery_b64", None)
        clean.setdefault("record_code", "CDP-" + secrets.token_hex(4).upper())
        payload = encrypt_bytes(
            self.crypto.fernet,
            json.dumps(clean, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        )
        with self.connect() as con:
            if record_id is None:
                cur = con.execute(
                    "INSERT INTO people(created_at, updated_at, encrypted_payload) VALUES(?,?,?)",
                    (stamp, stamp, payload)
                )
                record_id = cur.lastrowid
            else:
                cur = con.execute(
                    "UPDATE people SET updated_at=?, encrypted_payload=? WHERE id=?",
                    (stamp, payload, record_id)
                )
                if cur.rowcount != 1:
                    raise ValueError("پرونده موردنظر پیدا نشد.")
            self._write_index(con, record_id, clean)
            # Replace the gallery atomically with the profile update. Each image
            # is stored as encrypted binary data in SQLite, never as a file path.
            if gallery_images is not None:
                con.execute("DELETE FROM gallery_images WHERE record_id=?", (record_id,))
                rows = []
                for position, encoded in enumerate(gallery_images):
                    if not encoded:
                        continue
                    raw = base64.b64decode(encoded, validate=True)
                    rows.append((record_id, position, encrypt_bytes(self.crypto.fernet, raw)))
                con.executemany(
                    "INSERT INTO gallery_images(record_id, position, encrypted_image) VALUES(?,?,?)",
                    rows
                )
        return record_id

    def search_records(self, query="", limit=24, offset=0):
        normalized_query = normalize_text(query)
        numeric_query = digits_only(query)
        if numeric_query and not any(ch.isalpha() for ch in normalized_query):
            terms = [numeric_query]
        else:
            terms = words(query)
        with self.connect() as con:
            if not terms:
                rows = con.execute(
                    "SELECT id, created_at, updated_at, encrypted_payload FROM people ORDER BY id DESC LIMIT ? OFFSET ?",
                    (limit, offset)
                ).fetchall()
            else:
                if any(len(term) < 2 or len(term) > 32 for term in terms):
                    return []
                hashes = list(dict.fromkeys(self._hash_token(term) for term in terms))
                placeholders = ",".join("?" for _ in hashes)
                rows = con.execute(f"""
                    SELECT p.id, p.created_at, p.updated_at, p.encrypted_payload
                    FROM people p
                    JOIN search_index s ON s.record_id=p.id
                    WHERE s.token_hash IN ({placeholders})
                    GROUP BY p.id
                    HAVING COUNT(DISTINCT s.token_hash)=?
                    ORDER BY p.id DESC
                    LIMIT ? OFFSET ?
                """, (*hashes, len(hashes), limit, offset)).fetchall()
        return [self._decode(row) for row in rows]


    def get_record_by_id(self, record_id: int):
        with self.connect() as con:
            row = con.execute(
                "SELECT id, created_at, updated_at, encrypted_payload FROM people WHERE id=?",
                (record_id,)
            ).fetchone()
        return self._decode(row) if row else None

    def delete_record(self, record_id: int):
        with self.connect() as con:
            cur = con.execute("DELETE FROM people WHERE id=?", (record_id,))
            if cur.rowcount != 1:
                raise ValueError("پرونده موردنظر پیدا نشد.")

    def count_records(self):
        with self.connect() as con:
            return int(con.execute("SELECT COUNT(*) FROM people").fetchone()[0])

    # ----------------------------------------------------------- Backups
    def export_records(self):
        """همه‌ی پرونده‌ها را رمزگشایی و با عکس شاخص و تمام عکس‌های گالری برمی‌گرداند."""
        with self.connect() as con:
            rows = con.execute(
                "SELECT id, created_at, updated_at, encrypted_payload FROM people ORDER BY id"
            ).fetchall()
        records = []
        for row in rows:
            decoded = self._decode(row)
            gallery = decoded.pop("gallery_b64", [])
            for key in ("id", "created_at", "updated_at"):
                decoded.pop(key, None)
            records.append({
                "created_at": row[1],
                "updated_at": row[2],
                "data": decoded,
                "gallery_b64": gallery,
            })
        return records

    def backup(self):
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = BACKUP_DIR / f"citydatapeople-{stamp}.enc"
        blob = pack(self.export_records(), self.crypto.backup)
        temp = target.with_suffix(".tmp")
        temp.write_bytes(blob)
        os.replace(temp, target)
        return target

    def _records_from_legacy(self, blob: bytes):
        """پشتیبان‌های نسخه‌ی قبلی (کل فایل SQLite رمزنگاری‌شده) را به لیست پرونده تبدیل می‌کند."""
        try:
            raw_db = decrypt_bytes(self.crypto.fernet, blob)
        except ValueError:
            raise
        fd, temp_name = tempfile.mkstemp(suffix=".db", dir=BACKUP_DIR)
        os.close(fd)
        temp = Path(temp_name)
        try:
            temp.write_bytes(raw_db)
            con = sqlite3.connect(temp)
            try:
                people = con.execute(
                    "SELECT id, created_at, updated_at, encrypted_payload FROM people ORDER BY id"
                ).fetchall()
                records = []
                for record_id, created, updated, payload in people:
                    data = json.loads(decrypt_bytes(self.crypto.fernet, payload).decode("utf-8"))
                    gallery_rows = con.execute(
                        "SELECT encrypted_image FROM gallery_images WHERE record_id=? ORDER BY position, id",
                        (record_id,)
                    ).fetchall()
                    gallery = [base64.b64encode(decrypt_bytes(self.crypto.fernet, g[0])).decode("ascii")
                               for g in gallery_rows]
                    records.append({"created_at": created, "updated_at": updated,
                                    "data": data, "gallery_b64": gallery})
                return records
            finally:
                con.close()
        except sqlite3.DatabaseError as exc:
            raise ValueError("ساختار داخلی فایل پشتیبان قدیمی معتبر نیست.") from exc
        finally:
            temp.unlink(missing_ok=True)

    def restore_backup(self, path, mode):
        """بازگردانی پشتیبان.

        mode = "replace": اطلاعات فعلی حذف و اطلاعات پشتیبان جایگزین می‌شود.
        mode = "merge":   اطلاعات پشتیبان کنار اطلاعات فعلی اضافه می‌شود.
        قبل از هر بازگردانی، یک پشتیبان ایمنی از وضعیت فعلی ساخته می‌شود.
        """
        if mode not in ("replace", "merge"):
            raise ValueError("حالت بازگردانی نامعتبر است.")
        blob = Path(path).read_bytes()
        if is_v2(blob):
            records = unpack(blob, self.crypto.backup)
        else:
            records = self._records_from_legacy(blob)

        safety = self.backup()

        with self.connect() as con:
            if mode == "replace":
                con.execute("DELETE FROM people")
                used_codes = set()
            else:
                used_codes = set()
                for (payload,) in con.execute("SELECT encrypted_payload FROM people").fetchall():
                    existing = json.loads(decrypt_bytes(self.crypto.fernet, payload).decode("utf-8"))
                    used_codes.add(existing.get("record_code", ""))

            for rec in records:
                data = dict(rec["data"])
                data.pop("id", None)
                if not data.get("record_code") or data["record_code"] in used_codes:
                    data["record_code"] = "CDP-" + secrets.token_hex(4).upper()
                used_codes.add(data["record_code"])
                created = rec.get("created_at") or now_iso()
                updated = rec.get("updated_at") or created
                payload = encrypt_bytes(
                    self.crypto.fernet,
                    json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                )
                cur = con.execute(
                    "INSERT INTO people(created_at, updated_at, encrypted_payload) VALUES(?,?,?)",
                    (created, updated, payload)
                )
                record_id = cur.lastrowid
                self._write_index(con, record_id, data)
                rows = []
                for position, encoded in enumerate(rec.get("gallery_b64", []) or []):
                    if not encoded:
                        continue
                    raw = base64.b64decode(encoded, validate=True)
                    rows.append((record_id, position, encrypt_bytes(self.crypto.fernet, raw)))
                con.executemany(
                    "INSERT INTO gallery_images(record_id, position, encrypted_image) VALUES(?,?,?)",
                    rows
                )
        return {"count": len(records), "safety": str(safety)}
