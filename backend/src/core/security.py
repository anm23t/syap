"""Совместимость с сессиями прототипа на первом этапе переноса."""

import hashlib
import hmac
import secrets


def digest(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return salt.hex() + "." + digest(password, salt)


def verify_password(password: str, stored: str) -> bool:
    salt, expected = stored.split(".")
    return hmac.compare_digest(digest(password, bytes.fromhex(salt)), expected)
