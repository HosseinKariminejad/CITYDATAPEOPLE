import base64
import hashlib
import hmac
import json
import os
from dataclasses import dataclass
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from config import AUTH_PATH

ITERATIONS = 600_000

@dataclass(frozen=True)
class CryptoContext:
    fernet: Fernet
    search_key: bytes
    backup: Fernet


def _derive(password: str, salt: bytes) -> tuple[bytes, bytes]:
    raw = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS, dklen=64)
    return raw[:32], raw[32:]


def setup_password(password: str) -> None:
    salt = os.urandom(16)
    enc_key, auth_key = _derive(password, salt)
    verifier = hmac.new(auth_key, b"CITYDATAPEOPLE_AUTH_V1", hashlib.sha256).hexdigest()
    AUTH_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUTH_PATH.write_text(json.dumps({
        "version": 1,
        "salt": base64.b64encode(salt).decode("ascii"),
        "verifier": verifier
    }, indent=2), encoding="utf-8")


def authenticate(password: str):
    if not AUTH_PATH.exists():
        return None
    try:
        config = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
        salt = base64.b64decode(config["salt"])
        enc_key, auth_key = _derive(password, salt)
        candidate = hmac.new(auth_key, b"CITYDATAPEOPLE_AUTH_V1", hashlib.sha256).hexdigest()
        if not hmac.compare_digest(candidate, config["verifier"]):
            return None
        search_key = hmac.new(auth_key, b"CITYDATAPEOPLE_SEARCH_V1", hashlib.sha256).digest()
        backup_key = hmac.new(enc_key, b"CITYDATAPEOPLE_BACKUP_V2", hashlib.sha256).digest()
        return CryptoContext(Fernet(base64.urlsafe_b64encode(enc_key)), search_key,
                             Fernet(base64.urlsafe_b64encode(backup_key)))
    except (ValueError, KeyError, OSError, TypeError):
        return None


def encrypt_bytes(fernet: Fernet, data: bytes) -> bytes:
    return fernet.encrypt(data)


def decrypt_bytes(fernet: Fernet, data: bytes) -> bytes:
    try:
        return fernet.decrypt(data)
    except InvalidToken as exc:
        raise ValueError("رمز نادرست است یا داده رمزنگاری‌شده معتبر نیست.") from exc
