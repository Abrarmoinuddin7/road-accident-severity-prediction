"""Password hashing (Argon2id), JWT creation/verification, and token revocation.

No credentials, salts, secrets, or hashes are ever hardcoded, printed, or logged.
"""

from __future__ import annotations

import threading
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.config import get_settings

MIN_PASSWORD_LENGTH = 12
ALLOWED_JWT_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})

_password_hasher = PasswordHash((Argon2Hasher(),))


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id.

    Raises ValueError if the input is not a non-empty string.
    """
    if not isinstance(plain_password, str) or not plain_password:
        raise ValueError("Password must be a non-empty string.")
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash.

    Returns False safely for wrong passwords, empty inputs, or malformed hashes.
    """
    if (
        not isinstance(plain_password, str)
        or not plain_password
        or not isinstance(password_hash, str)
        or not password_hash
    ):
        return False
    try:
        return _password_hasher.verify(plain_password, password_hash)
    except (UnknownHashError, ValueError, TypeError):
        return False


class TokenDenylist:
    """In-memory JWT `jti` revocation list with automatic expiry pruning.

    LIMITATION: Process-local only. Logout revokes tokens immediately for the
    running single-process FastAPI instance; multi-worker deployments should
    replace this with a shared store (e.g., Redis or a PostgreSQL table).
    """

    def __init__(self) -> None:
        self._revoked: dict[str, float] = {}
        self._lock = threading.Lock()

    def _prune(self, now_ts: float) -> None:
        expired = [jti for jti, exp in self._revoked.items() if exp <= now_ts]
        for jti in expired:
            del self._revoked[jti]

    def revoke(self, jti: str, exp_timestamp: float) -> None:
        if not jti:
            return
        with self._lock:
            now_ts = datetime.now(UTC).timestamp()
            self._prune(now_ts)
            if exp_timestamp > now_ts:
                self._revoked[jti] = exp_timestamp

    def is_revoked(self, jti: str) -> bool:
        if not jti:
            return False
        with self._lock:
            now_ts = datetime.now(UTC).timestamp()
            self._prune(now_ts)
            return jti in self._revoked

    def clear(self) -> None:
        with self._lock:
            self._revoked.clear()


token_denylist = TokenDenylist()


def _validated_algorithm(algorithm: str) -> str:
    alg = algorithm.strip().upper()
    if alg not in ALLOWED_JWT_ALGORITHMS:
        raise ValueError(f"Unsupported JWT algorithm: {algorithm}")
    return alg


def create_access_token(
    *,
    subject: str,
    role: str,
    expires_minutes: int | None = None,
) -> tuple[str, int, str]:
    """Create a signed JWT access token.

    Returns (encoded_token, expires_in_seconds, jti).
    """
    settings = get_settings()
    secret = settings.require_jwt_secret_key()
    alg = _validated_algorithm(settings.JWT_ALGORITHM)
    ttl_minutes = expires_minutes if expires_minutes is not None else settings.JWT_EXPIRE_MINUTES
    now = datetime.now(UTC)
    exp = now + timedelta(minutes=ttl_minutes)
    jti = str(uuid.uuid4())
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "type": "access",
    }
    token = jwt.encode(payload, secret, algorithm=alg)
    return token, ttl_minutes * 60, jti


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a signed JWT access token.

    Raises jwt.PyJWTError on invalid/expired tokens, or ValueError on revoked/malformed claims.
    """
    settings = get_settings()
    secret = settings.require_jwt_secret_key()
    alg = _validated_algorithm(settings.JWT_ALGORITHM)
    payload = jwt.decode(
        token,
        secret,
        algorithms=[alg],
        options={"require": ["sub", "role", "jti", "exp", "iat"]},
    )
    if payload.get("type") != "access":
        raise ValueError("Invalid token type.")
    if token_denylist.is_revoked(str(payload["jti"])):
        raise ValueError("Token has been revoked.")
    return payload
