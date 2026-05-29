"""委外采购单 Excel 解析（列名可后期调整）"""
import re
from datetime import date, datetime
from io import BytesIO
from typing import Any

import openpyxl

from module_entrust.utils.spec_lwt import parse_spec_lwt

# 表头别名 -> 内部字段
_HEADER_ALIASES: dict[str, list[str]] = {
    'mold_no': ['模具号', '模具编号', '模号', '对应模号'],
    'part_no': ['零件编号', '编号', '零件号'],
    'part_name': ['零件名称', '名称'],
    'material': ['材质', '材料'],
    'length_val': ['长', '长度'],
    'width_val': ['宽', '宽度'],
    'height_val': ['高', '高度', '厚', '厚度'],
    'spec': ['规格'],
    'qty': ['数量', 'qty'],
    'weight_kg': ['理论单重', '理论单重(kg)', '重量', '理论重量'],
    'heat_treatment': ['热处理'],
    'unit_price': ['核算单价', '单价'],
    'heat_treatment_fee': ['核算热处理费', '热处理费'],
    'processing_fee': ['核算加工费', '加工费'],
    'accounting_process': ['核算加工工艺', '加工工艺', '工艺'],
    'total_amount': ['总计费用', '合计', '总金额'],
    'required_ship_date': ['需求发货日期', '发货日期'],
    'required_receive_date': ['需求收货日期', '收货日期', '要求收货日期'],
}


def _norm_header(cell_val: Any) -> str:
    if cell_val is None:
        return ''
    s = str(cell_val).strip().replace('\n', '')
    s = re.sub(r'\(kg\)|\(mm\)', '', s, flags=re.IGNORECASE)
    return s.strip()


def _map_headers(header_row: list) -> dict[int, str]:
    col_map: dict[int, str] = {}
    for idx, raw in enumerate(header_row):
        h = _norm_header(raw)
        if not h:
            continue
        for field, aliases in _HEADER_ALIASES.items():
            if h in aliases or any(a in h for a in aliases):
                col_map[idx] = field
                break
    return col_map


def _cell_num(val: Any) -> float | None:
    if val is None or val == '' or val == '-':
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _cell_str(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    return s if s and s != '-' else None


def _cell_date(val: Any) -> date | None:
    if val is None or val == '' or val == '-':
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()
    if not s or s == '-':
        return None
    for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d'):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    try:
        return datetime.strptime(s.split()[0], '%Y-%m-%d').date()
    except ValueError:
        return None


def parse_outsource_excel(content: bytes, outsource_type: str) -> tuple[dict, list[dict]]:
    """
    解析 Excel，返回 (meta, rows)。
    meta 可能含 mold_no（表头区）、order_no 等。
    """
    wb = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    all_rows = list(rows_iter)
    wb.close()

    meta: dict[str, Any] = {'outsource_type': outsource_type}
    header_idx = None
    col_map: dict[int, str] = {}

    for i, row in enumerate(all_rows[:30]):
        # 第一行提取项目名称：取第二个非空内容（跳过如 RUILIJIE 等前缀）
        if i == 0 and row:
            texts_0 = [str(c).strip() for c in row if c is not None and str(c).strip()]
            if len(texts_0) >= 2:
                meta['project_name'] = texts_0[1]
        if not row:
            continue
        texts = [str(c).strip() if c is not None else '' for c in row]
        joined = ' '.join(texts)

        def _next_non_empty(idx: int) -> str:
            """从 idx+1 开始，跳过合并单元格产生的空格，返回第一个非空值。"""
            for k in range(idx + 1, len(texts)):
                if texts[k]:
                    return texts[k]
            return ''

        if '对应模号' in joined or '模具号' in joined:
            for j, t in enumerate(texts):
                if '模号' in t:
                    val = _next_non_empty(j)
                    if val:
                        meta['mold_no'] = val
        if '单号' in joined:
            for j, t in enumerate(texts):
                if '单号' in t:
                    val = _next_non_empty(j)
                    if val:
                        meta['order_no'] = val
        if '委外类型' in joined:
            for j, t in enumerate(texts):
                if '委外类型' in t:
                    val = _next_non_empty(j)
                    if val:
                        meta['sheet_outsource_label'] = val
                    break

        if any(_norm_header(c) in ('零件编号', '编号', '模具号', '模具编号') for c in row if c):
            header_idx = i
            col_map = _map_headers(list(row))
            break

    if header_idx is None:
        raise ValueError('未找到表头行（需包含「零件编号」或「模具号」列）')

    parsed: list[dict] = []
    line_no = 0
    default_mold = meta.get('mold_no')

    for row in all_rows[header_idx + 1:]:
        if not row or all(c is None or str(c).strip() == '' for c in row):
            continue
        first = row[0] if row else None
        if first is not None and str(first).strip() in ('合计', '说明', '备注'):
            break

        item: dict[str, Any] = {'excel_json': {}}
        has_part = False
        for col_idx, field in col_map.items():
            if col_idx >= len(row):
                continue
            val = row[col_idx]
            item['excel_json'][field] = val
            if field in ('length_val', 'width_val', 'height_val', 'qty', 'weight_kg', 'unit_price',
                         'heat_treatment_fee', 'processing_fee', 'total_amount'):
                item[field] = _cell_num(val)
            elif field in ('required_ship_date', 'required_receive_date'):
                item[field] = _cell_date(val)
            else:
                item[field] = _cell_str(val)
            if field == 'part_no' and item.get('part_no'):
                has_part = True

        if not has_part:
            continue

        if not item.get('mold_no') and default_mold:
            item['mold_no'] = default_mold
        if not item.get('mold_no'):
            continue

        # 规格列 L×W×T → 长宽厚
        if item.get('spec') and not all(item.get(k) for k in ('length_val', 'width_val', 'height_val')):
            l, w, t = parse_spec_lwt(item.get('spec'))
            if l is not None:
                item['length_val'] = float(l)
            if w is not None:
                item['width_val'] = float(w)
            if t is not None:
                item['height_val'] = float(t)

        line_no += 1
        item['line_no'] = line_no
        parsed.append(item)

    if not parsed:
        raise ValueError('未解析到有效数据行')

    return meta, parsed


# Excel 委外类型标签 -> 系统代码
_OUTSOURCE_LABEL_MAP: dict[str, str] = {
    '零件外发加工': 'part',
    '零件委外': 'part',
    '零件加工': 'part',
    '工序外发加工': 'operation',
    '工序委外': 'operation',
    '工序加工': 'operation',
}


def resolve_outsource_type(meta: dict, fallback: str = 'part') -> str:
    """根据 Excel 中读取的委外类型标签，自动推断系统代码 (part / operation)。"""
    label = (meta.get('sheet_outsource_label') or '').strip()
    for key, val in _OUTSOURCE_LABEL_MAP.items():
        if key in label:
            return val
    return fallback
