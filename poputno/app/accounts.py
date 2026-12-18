import hashlib
import hmac
import secrets

from psycopg2.errors import UniqueViolation

from app.db import transaction
from app.service import Problem


def password_digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()


def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def authenticate(data, register=False):
    with transaction() as cur:
        login = data.login.lower()
        if register:
            salt = secrets.token_bytes(16)
            stored = salt.hex() + "." + password_digest(data.password, salt)
            try:
                cur.execute(
                    "INSERT INTO users(login, name, password_hash) VALUES (%s, %s, %s) "
                    "RETURNING id, login, name", (login, data.name, stored))
            except UniqueViolation:
                raise Problem(409, "Этот логин уже занят")
            user = cur.fetchone()
        else:
            cur.execute("SELECT id, login, name, password_hash FROM users WHERE login=%s", (login,))
            user = cur.fetchone()
            if not user or not user["password_hash"]:
                raise Problem(401, "Неверный логин или пароль")
            salt, expected = user.pop("password_hash").split(".")
            if not hmac.compare_digest(password_digest(data.password, bytes.fromhex(salt)), expected):
                raise Problem(401, "Неверный логин или пароль")
        token = secrets.token_urlsafe(32)
        cur.execute("DELETE FROM sessions WHERE expires_at <= now()")
        cur.execute("INSERT INTO sessions VALUES (%s, %s, now() + interval '7 days')",
                    (token_digest(token), user["id"]))
        return user, token


def lookup(token):
    if token:
        with transaction() as cur:
            cur.execute(
                "SELECT id, login, name FROM users JOIN sessions ON users.id=sessions.user_id "
                "WHERE token_hash=%s AND expires_at>now()", (token_digest(token),))
            return cur.fetchone()
    return None


def logout(token):
    with transaction() as cur:
        cur.execute("DELETE FROM sessions WHERE token_hash=%s", (token_digest(token),))
