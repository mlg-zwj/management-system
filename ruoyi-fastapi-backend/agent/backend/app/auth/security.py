"""本地认证使用的密码哈希和签名 bearer token 辅助函数。"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from uuid import UUID

from backend.app.config.settings import get_settings

PASSWORD_ALGORITHM = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 210_000
TOKEN_VERSION = "nc1"


@dataclass(frozen=True, slots=True)
class AuthTokenPayload:
    user_id: UUID
    expires_at: int


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}".encode("ascii"))


def hash_password(password: str) -> str:
    salt = secrets.token_urlsafe(18)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PASSWORD_ITERATIONS,
    )
    return f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}${salt}${_b64_encode(digest)}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_raw, salt, stored_digest = password_hash.split("$", 3)
        if algorithm != PASSWORD_ALGORITHM:
            return False
        iterations = int(iterations_raw)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        )
        return hmac.compare_digest(_b64_encode(digest), stored_digest)
    except (TypeError, ValueError):
        return False


def _sign(payload: str, secret: str) -> str:
    signature = hmac.new(secret.encode("utf-8"), payload.encode("ascii"), hashlib.sha256).digest()
    return _b64_encode(signature)


def create_access_token(user_id: UUID) -> str:
    """创建包含用户 id 和过期时间戳的紧凑签名 token。"""

    settings = get_settings()
    expires_at = int(time.time()) + settings.auth_access_token_minutes * 60
    payload = _b64_encode(
        json.dumps(
            {
                "sub": str(user_id),
                "exp": expires_at,
            },
            separators=(",", ":"),
        ).encode("utf-8")
    )
    signature = _sign(payload, settings.auth_secret)
    return f"{TOKEN_VERSION}.{payload}.{signature}"


def decode_access_token(token: str) -> AuthTokenPayload:
    """校验 token 签名和过期时间，并返回认证载荷。"""

    try:
        version, payload, signature = token.split(".", 2)
    except ValueError as exc:
        raise ValueError("无效登录凭证") from exc

    if version != TOKEN_VERSION:
        raise ValueError("无效登录凭证")

    expected_signature = _sign(payload, get_settings().auth_secret)
    if not hmac.compare_digest(signature, expected_signature):
        raise ValueError("无效登录凭证")

    try:
        data = json.loads(_b64_decode(payload))
        expires_at = int(data["exp"])
        user_id = UUID(str(data["sub"]))
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("无效登录凭证") from exc

    if expires_at < int(time.time()):
        raise ValueError("登录已过期")

    return AuthTokenPayload(user_id=user_id, expires_at=expires_at)
