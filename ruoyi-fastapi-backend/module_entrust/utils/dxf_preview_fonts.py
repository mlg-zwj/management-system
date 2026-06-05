"""
DXF 浏览器预览字体映射：SHX → TTF，并补偿字宽避免公差表等错位。

dxf-viewer 对 TEXT 只读 entity.xScale（DXF 组码 41），对应 ezdxf 的 width；
因此需在导出预览 DXF 时把样式宽度与 SHX→TTF 字宽比烘焙进 width。
"""
from __future__ import annotations

# 变更映射逻辑时递增，使旧 .preview.vN.dxf 缓存失效
PREVIEW_CACHE_VERSION = 3


def preview_cache_path(src_path: str) -> str:
    import os

    base, _ = os.path.splitext(src_path)
    return f'{base}.preview.v{PREVIEW_CACHE_VERSION}.dxf'


# 常见模具图 SHX → 预览 TTF（文件名需与前端加载字体一致）
SHX_FONT_MAP: dict[str, str] = {
    # 等宽/英文数字（公差表列对齐）
    'txt': 'NotoSansMono-Regular.ttf',
    'simplex': 'NotoSansMono-Regular.ttf',
    'monotxt': 'NotoSansMono-Regular.ttf',
    'isocpeur': 'NotoSansMono-Regular.ttf',
    'isocp': 'NotoSansMono-Regular.ttf',
    'standard': 'NotoSansMono-Regular.ttf',
    'romans': 'NotoSans-Regular.ttf',
    'romand': 'NotoSans-Regular.ttf',
    'italic': 'NotoSans-Regular.ttf',
    'italict': 'NotoSansMono-Regular.ttf',
    # 中文
    'gbcbig': 'NotoSansSC-Regular.ttf',
    'gbenor': 'NotoSansSC-Regular.ttf',
    'hztxt': 'NotoSansSC-Regular.ttf',
    'hzdx': 'NotoSansSC-Regular.ttf',
    'hzfs': 'NotoSansSC-Regular.ttf',
    'simhei': 'NotoSansSC-Regular.ttf',
    'simsun': 'NotoSansSC-Regular.ttf',
    'chineset': 'NotoSansSC-Regular.ttf',
    'gdt': 'NotoSansMono-Regular.ttf',
}

# SHX 换 TTF 后的横向字宽补偿（<1 表示 TTF 偏宽，需压缩 xscale）
SHX_WIDTH_COMPENSATION: dict[str, float] = {
    'txt': 0.72,
    'simplex': 0.75,
    'monotxt': 0.74,
    'isocpeur': 0.78,
    'isocp': 0.78,
    'standard': 0.75,
    'romans': 0.82,
    'romand': 0.80,
    'gbcbig': 0.88,
    'gbenor': 0.86,
    'hztxt': 0.87,
    'hzdx': 0.87,
    'simhei': 0.88,
    'simsun': 0.88,
    'chineset': 0.87,
}

DEFAULT_LATIN_TTF = 'NotoSansMono-Regular.ttf'
DEFAULT_CJK_TTF = 'NotoSansSC-Regular.ttf'
DEFAULT_LATIN_COMP = 0.75
DEFAULT_CJK_COMP = 0.88

_CJK_SHX_HINTS = (
    'gb', 'hz', 'sim', 'china', 'big', 'fs', 'dx', 'kai', 'hei', 'song', 'fang',
)


def _shx_key(font: str) -> str:
    name = (font or '').strip().lower()
    if name.endswith('.shx'):
        name = name[:-4]
    if name.endswith('.ttf') or name.endswith('.ttc'):
        return name
    return name


def _is_cjk_shx(key: str) -> bool:
    if not key:
        return False
    return any(h in key for h in _CJK_SHX_HINTS)


def resolve_preview_font(primary: str, bigfont: str = '') -> tuple[str, float]:
    """根据 SHX 主字体/大字体返回 (TTF 文件名, 字宽补偿系数)。"""
    primary_key = _shx_key(primary)
    bigfont_key = _shx_key(bigfont)

    if primary_key.endswith(('.ttf', '.ttc')):
        return primary, 1.0

    if bigfont_key:
        ttf = SHX_FONT_MAP.get(bigfont_key) or SHX_FONT_MAP.get(primary_key)
        if not ttf:
            ttf = DEFAULT_CJK_TTF if _is_cjk_shx(bigfont_key) or _is_cjk_shx(primary_key) else DEFAULT_LATIN_TTF
        comp = SHX_WIDTH_COMPENSATION.get(
            bigfont_key,
            SHX_WIDTH_COMPENSATION.get(primary_key, DEFAULT_CJK_COMP if 'SC' in ttf else DEFAULT_LATIN_COMP),
        )
        return ttf, comp

    if primary_key in SHX_FONT_MAP:
        ttf = SHX_FONT_MAP[primary_key]
        comp = SHX_WIDTH_COMPENSATION.get(primary_key, DEFAULT_LATIN_COMP)
        return ttf, comp

    if _is_cjk_shx(primary_key):
        return DEFAULT_CJK_TTF, SHX_WIDTH_COMPENSATION.get(primary_key, DEFAULT_CJK_COMP)

    if not primary_key:
        return DEFAULT_CJK_TTF, DEFAULT_CJK_COMP

    return DEFAULT_LATIN_TTF, SHX_WIDTH_COMPENSATION.get(primary_key, DEFAULT_LATIN_COMP)


def _style_width_compensation(doc, style_name: str) -> float:
    style = doc.styles.get(style_name)
    if not style:
        return DEFAULT_LATIN_COMP
    primary = getattr(style.dxf, 'font', '') or ''
    bigfont = getattr(style.dxf, 'bigfont', '') or ''
    _, comp = resolve_preview_font(primary, bigfont)
    return comp


def _text_width_factor(entity) -> float:
    """TEXT/ATTRIB 在 ezdxf 中为 width（DXF 41），不是 xscale。"""
    w = getattr(entity.dxf, 'width', None)
    if w is not None and float(w) != 0:
        return float(w)
    xs = getattr(entity.dxf, 'xscale', None)
    if xs is not None and float(xs) != 0:
        return float(xs)
    return 1.0


def _set_text_width_factor(entity, value: float) -> None:
    if hasattr(entity.dxf, 'width'):
        entity.dxf.width = value
    elif hasattr(entity.dxf, 'xscale'):
        entity.dxf.xscale = value


def apply_preview_font_normalization(doc) -> None:
    """替换 STYLE 表 SHX 字体，并将字宽补偿烘焙到 TEXT/ATTRIB 的 width。"""
    style_comp: dict[str, float] = {}

    for style in doc.styles:
        primary = getattr(style.dxf, 'font', '') or ''
        bigfont = getattr(style.dxf, 'bigfont', '') or ''
        ttf, comp = resolve_preview_font(primary, bigfont)
        style.dxf.font = ttf
        if bigfont:
            try:
                style.dxf.bigfont = ''
            except Exception:
                pass
        style_comp[style.dxf.name] = comp

    def _iter_all_entities():
        for layout in doc.layouts:
            yield from layout
        for block in doc.blocks:
            if block.name.startswith('*'):
                continue
            yield from block

    for entity in _iter_all_entities():
        dxftype = entity.dxftype()
        if dxftype not in ('TEXT', 'ATTRIB', 'ATTDEF'):
            continue
        style_name = getattr(entity.dxf, 'style', None) or 'Standard'
        style = doc.styles.get(style_name)
        style_width = 1.0
        if style is not None:
            w = getattr(style.dxf, 'width', None)
            if w:
                style_width = float(w)
        comp = style_comp.get(style_name, _style_width_compensation(doc, style_name))
        factor = _text_width_factor(entity) * style_width * comp
        _set_text_width_factor(entity, factor)
