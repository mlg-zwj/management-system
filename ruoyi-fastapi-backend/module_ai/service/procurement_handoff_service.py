from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import date, datetime, timezone
from typing import Any

from module_admin.entity.vo.user_vo import CurrentUserModel


HANDOFF_ISSUER = 'erp'
HANDOFF_AUDIENCE = 'agent'
HANDOFF_VERSION = 'ag1'
DEFAULT_TTL_SECONDS = 300


class ProcurementHandoffService:
    """Issue short-lived signed tickets for the Agent embedded entry."""

    @classmethod
    def issue_ticket(cls, current_user: CurrentUserModel, *, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> dict[str, Any]:
        now = int(time.time())
        ttl = max(60, min(int(ttl_seconds or DEFAULT_TTL_SECONDS), 900))
        payload = cls._identity_payload(current_user)
        payload.update(
            {
                'iss': HANDOFF_ISSUER,
                'aud': HANDOFF_AUDIENCE,
                'iat': now,
                'exp': now + ttl,
                'nonce': uuid.uuid4().hex,
            }
        )
        payload = cls._json_safe(payload)
        payload_part = cls._urlsafe_b64encode(
            json.dumps(payload, ensure_ascii=False, separators=(',', ':'), default=cls._json_default).encode('utf-8')
        )
        signature = cls._sign(payload_part)
        ticket = f'{HANDOFF_VERSION}.{payload_part}.{signature}'
        return {
            'handoff': ticket,
            'expiresAt': datetime.fromtimestamp(payload['exp'], tz=timezone.utc).isoformat(),
            'expiresInSeconds': ttl,
            'context': payload,
        }

    @classmethod
    def _identity_payload(cls, current_user: CurrentUserModel) -> dict[str, Any]:
        user = current_user.user
        role_keys = [str(item).strip() for item in list(current_user.roles or []) if str(item or '').strip()]
        permissions = [
            str(item).strip()
            for item in list(current_user.permissions or [])
            if str(item or '').strip()
        ]
        is_admin = bool(getattr(user, 'admin', False)) or 'admin' in role_keys or '*:*:*' in permissions
        partner_id = getattr(user, 'partner_id', None)
        scope_type = 'supplier' if partner_id not in (None, '') else 'admin' if is_admin else 'buyer'
        dept = cls._model_to_dict(getattr(user, 'dept', None))
        return {
            'scopeType': scope_type,
            'userId': str(getattr(user, 'user_id', '') or ''),
            'userName': str(getattr(user, 'user_name', '') or getattr(user, 'user_id', '') or ''),
            'nickName': getattr(user, 'nick_name', None),
            'roleKeys': role_keys,
            'permissions': permissions,
            'partnerId': str(partner_id) if partner_id not in (None, '') else None,
            'partnerName': getattr(user, 'partner_name', None),
            'dept': dept,
            'site': {},
        }

    @classmethod
    def _secret(cls) -> str:
        return (
            os.getenv('PROCUREMENT_AI_HANDOFF_SECRET', '').strip()
            or os.getenv('PROCUREMENT_AI_ADMIN_TOKEN', '').strip()
            or 'change-me'
        )

    @classmethod
    def _sign(cls, payload_part: str) -> str:
        digest = hmac.new(cls._secret().encode('utf-8'), payload_part.encode('ascii'), hashlib.sha256).digest()
        return cls._urlsafe_b64encode(digest)

    @staticmethod
    def _urlsafe_b64encode(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).decode('ascii').rstrip('=')

    @staticmethod
    def _model_to_dict(value: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if hasattr(value, 'model_dump'):
            try:
                return value.model_dump(mode='json', by_alias=True, exclude_none=True)
            except TypeError:
                return value.model_dump(by_alias=True, exclude_none=True)
        if isinstance(value, dict):
            return dict(value)
        return {}

    @classmethod
    def _json_safe(cls, value: Any) -> Any:
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if isinstance(value, dict):
            return {str(key): cls._json_safe(item) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [cls._json_safe(item) for item in value]
        return str(value)

    @classmethod
    def _json_default(cls, value: Any) -> Any:
        return cls._json_safe(value)
