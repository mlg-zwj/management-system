"""规格 L×W×T 解析与格式化"""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Optional

# 支持 * × x X 及全角乘号
_SPEC_SPLIT = re.compile(r'[*×xX＊]')


def parse_spec_lwt(spec: str | None) -> tuple[Optional[Decimal], Optional[Decimal], Optional[Decimal]]:
    """将「264×37×38」或「264.00*37.00*38.00」解析为 (L, W, T)。"""
    if not spec or not str(spec).strip():
        return None, None, None
    parts = [p.strip() for p in _SPEC_SPLIT.split(str(spec).strip()) if p.strip()]
    if len(parts) < 3:
        return None, None, None

    def _to_dec(s: str) -> Optional[Decimal]:
        try:
            return Decimal(s)
        except Exception:
            return None

    return _to_dec(parts[0]), _to_dec(parts[1]), _to_dec(parts[2])


def format_spec_lwt(
    length_val: Decimal | float | None,
    width_val: Decimal | float | None,
    thickness_val: Decimal | float | None,
    sep: str = '×',
) -> Optional[str]:
    """合并为规格字符串（兼容旧展示/导出）。"""
    parts = []
    for v in (length_val, width_val, thickness_val):
        if v is not None and str(v).strip() != '':
            parts.append(str(v))
    return sep.join(parts) if len(parts) == 3 else (sep.join(parts) if parts else None)
