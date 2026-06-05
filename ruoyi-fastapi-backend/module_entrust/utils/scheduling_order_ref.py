from __future__ import annotations

import re


def extract_scheduling_order_ref(callback_ref: str | None) -> str:
    raw_value = str(callback_ref or '').strip()
    if not raw_value:
        return ''
    match = re.search(r'\bWO[A-Za-z0-9_-]*\b', raw_value, flags=re.IGNORECASE)
    if match:
        return match.group(0)
    for token in re.split(r'[\s,;:|/\\]+', raw_value):
        token = token.strip()
        if token.upper().startswith('WO'):
            return token
    return raw_value
