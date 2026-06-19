"""采购查询鉴权 token 适配。"""

from __future__ import annotations


def procurement_token(
    primary_token: str | None,
    fallback_token: str | None,
) -> str | None:
    token = (primary_token or "").strip() or (fallback_token or "").strip()
    if not token:
        return None
    scheme, _, value = token.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip()
    return token
