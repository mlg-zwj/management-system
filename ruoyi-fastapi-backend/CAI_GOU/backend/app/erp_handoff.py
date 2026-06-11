"""Signed ERP handoff ticket helpers.

The ticket is a short-lived, HMAC-signed JSON payload issued by ERP and
validated by CAI_GOU. It is not an ERP bearer token and must not be used as a
credential for direct ERP writes.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from fastapi import HTTPException

from backend.app.config.settings import Settings

HANDOFF_ISSUER = "erp"
HANDOFF_AUDIENCE = "cai_gou"
HANDOFF_VERSION = "cg1"


def verify_erp_handoff(ticket: str, settings: Settings) -> dict[str, Any]:
    """Return a normalized ERP identity payload from a signed handoff ticket."""

    value = str(ticket or "").strip()
    try:
        version, payload_part, signature_part = value.split(".", 2)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="ERP handoff 格式不正确。") from exc
    if version != HANDOFF_VERSION:
        raise HTTPException(status_code=401, detail="ERP handoff 版本不支持。")

    secret = _handoff_secret(settings)
    expected_signature = _sign(payload_part, secret)
    if not hmac.compare_digest(signature_part, expected_signature):
        raise HTTPException(status_code=401, detail="ERP handoff 签名无效。")

    try:
        payload = json.loads(_urlsafe_b64decode(payload_part).decode("utf-8"))
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=401, detail="ERP handoff 内容不可解析。") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=401, detail="ERP handoff 内容无效。")

    now = int(time.time())
    if payload.get("iss") != HANDOFF_ISSUER or payload.get("aud") != HANDOFF_AUDIENCE:
        raise HTTPException(status_code=401, detail="ERP handoff 来源不匹配。")
    expires_at = _int_value(payload.get("exp"))
    if expires_at is None or expires_at < now:
        raise HTTPException(status_code=401, detail="ERP handoff 已过期。")
    issued_at = _int_value(payload.get("iat"))
    if issued_at is not None and issued_at > now + 30:
        raise HTTPException(status_code=401, detail="ERP handoff 生效时间异常。")
    if payload.get("userId") in (None, ""):
        raise HTTPException(status_code=401, detail="ERP handoff 缺少用户身份。")

    return payload


def _handoff_secret(settings: Settings) -> str:
    secret = (
        settings.procurement_handoff_secret.strip()
        or settings.procurement_token.strip()
        or settings.admin_token.strip()
    )
    if not secret:
        raise HTTPException(status_code=500, detail="ERP handoff 密钥未配置。")
    return secret


def _sign(payload_part: str, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), payload_part.encode("ascii"), hashlib.sha256).digest()
    return _urlsafe_b64encode(digest)


def _urlsafe_b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _urlsafe_b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def _int_value(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
