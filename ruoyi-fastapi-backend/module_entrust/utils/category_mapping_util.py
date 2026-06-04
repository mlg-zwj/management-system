"""加工商分类 → 工序映射解析（支持别名与括号后缀）"""
from __future__ import annotations

import re

_PAREN_SUFFIX = re.compile(r'[（(][^）)]*[）)]')


def split_supplier_category(category_str: str | None) -> list[str]:
    if not category_str:
        return []
    parts = re.split(r'[/、,，]', category_str)
    return [p.strip() for p in parts if p and p.strip()]


def normalize_category_part(part: str) -> str:
    return _PAREN_SUFFIX.sub('', part).strip()


def resolve_category_part(part: str, mapping_map: dict[str, set[int]]) -> set[int]:
    """将单个分类片段解析为工序 ID 集合。"""
    if not part:
        return set()

    candidates = [part, normalize_category_part(part)]
    for key in candidates:
        if key and key in mapping_map:
            return set(mapping_map[key])

    text = part
    norm = normalize_category_part(part)
    if '沙迪克' in text or '慢走丝' in text or norm == '慢丝' or (('慢丝' in text or text.endswith('慢丝')) and '快' not in text):
        return set(mapping_map.get('慢丝', set()))
    if '中走丝' in text or norm == '中丝' or text.endswith('中丝'):
        return set(mapping_map.get('中丝', set()))
    if '快走丝' in text or norm == '快丝' or (text.endswith('快丝') and '慢' not in text and '中' not in text):
        return set(mapping_map.get('快丝', set()))
    if '小磨床' in text or norm == '小磨床':
        return set(mapping_map.get('小磨床', set()))
    if norm == '全加工零件' or text == '全加工零件':
        return set(mapping_map.get('全加工零件', set()))

    return set()
