from __future__ import annotations


class OperationCodeMapping:
    """
    Central mapping for business operation names and operation codes.
    """

    NAME_TO_CODE = {
        '钻床': 'Z',
        'CNC钻孔': 'Z',
        '钻孔': 'Z',
        '铣床': 'X',
        'CNC开粗': 'S',
        'CNC精铣': 'SS',
        'CNC精铣-拼料': 'SS拼铣',
        '粗磨': 'CM',
        '精磨': 'JM',
        '大水磨': 'M',
        '拼磨': 'PM',
        '小磨床': 'YM',
        '磨直角': 'MZ',
        '普通热处理': 'PTR',
        '热处理': 'PTR',
        '真空热处理': 'ZKR',
        '深冷热处理': '深冷',
        '深冷': '深冷',
        '超深冷热处理': '超深冷',
        '超深冷': '超深冷',
        '车床': '车床',
        '中丝': 'WZ',
        '快丝': 'WC',
        '慢丝': 'WE',
        '雕刻': 'DK',
        '放电加工': 'EDM',
        '电火花': 'EDM',
        '放电': 'EDM',
        'EDM': 'EDM',
        '质检': 'QC',
        '检验': 'QC',
        '检查': 'QC',
        '补焊': '补焊',
        '点焊': '点焊',
        '抛光': '抛光',
        '氮化': '氮化',
        '超级氮化': '超级氮化',
        'PVD': 'PVD',
        '镀硬铬': '镀硬铬',
        'DLC': 'DLC',
        '氮化铬铝': '氮化铬铝',
    }

    @classmethod
    def resolve_code(cls, operation_name: str | None, fallback: str | None = None) -> str | None:
        normalized_name = cls.normalize_name(operation_name)
        if not normalized_name:
            return cls.normalize_code(fallback)

        mapped_code = cls.NAME_TO_CODE.get(normalized_name)
        if mapped_code:
            return mapped_code

        normalized_fallback = cls.normalize_code(fallback)
        if normalized_fallback and not normalized_fallback.upper().startswith('JSON-OP-'):
            return normalized_fallback

        return normalized_name[:50]

    @staticmethod
    def normalize_name(operation_name: str | None) -> str | None:
        text = str(operation_name or '').strip()
        if not text:
            return None
        return ' '.join(text.split())

    @staticmethod
    def normalize_code(operation_no: str | None) -> str | None:
        text = str(operation_no or '').strip()
        return text or None
