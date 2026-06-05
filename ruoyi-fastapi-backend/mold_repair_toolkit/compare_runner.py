"""改模 DXF 对比分析：拆分新/旧图并调用视觉模型识别变更。"""

import json
import os
import re
import shutil
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from mold_repair_toolkit.dxf_split import split_dxf_file_with_output
from mold_repair_toolkit.qwen_vision import analyze_added_part, analyze_deleted_part, compare_drawing_changes

CHANGE_TYPE_LABELS = {
    '修改': '修改',
    '添加': '新增',
    '删除': '删除',
}


def extract_factory_model(filename: str) -> str:
    """从文件名提取厂内模号，如 M250237-P9-修改.dxf -> M250237-P9"""
    name = os.path.splitext(os.path.basename(filename))[0]
    if name.endswith('-修改'):
        name = name[: -len('-修改')]
    return name


def _parse_date_token(token: str) -> Optional[datetime]:
    token = token.strip()
    patterns = [
        (r'^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})$', '%Y-%m-%d'),
        (r'^(\d{4})(\d{2})(\d{2})$', '%Y%m%d'),
    ]
    for pattern, _ in patterns:
        match = re.match(pattern, token)
        if not match:
            continue
        year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
        try:
            return datetime(year, month, day)
        except ValueError:
            continue
    return None


def _date_from_filename(path: str, factory_model: str) -> Optional[datetime]:
    basename = os.path.splitext(os.path.basename(path))[0]
    prefix = factory_model + '-'
    if not basename.startswith(prefix):
        return None
    suffix = basename[len(prefix) :]
    return _parse_date_token(suffix)


def find_old_dxf(old_dir: str, factory_model: str, exclude_path: Optional[str] = None) -> Optional[str]:
    """在旧图纸目录中按厂内模号匹配，取文件名日期最新的一份。"""
    if not os.path.isdir(old_dir):
        return None

    exclude_abs = os.path.abspath(exclude_path) if exclude_path else None
    candidates: List[Tuple[datetime, str]] = []
    for fname in os.listdir(old_dir):
        if not fname.lower().endswith('.dxf'):
            continue
        if '-修改' in fname:
            continue
        full = os.path.join(old_dir, fname)
        if exclude_abs and os.path.abspath(full) == exclude_abs:
            continue
        basename = os.path.splitext(fname)[0]
        if not (basename == factory_model or basename.startswith(factory_model + '-')):
            continue
        dt = _date_from_filename(full, factory_model)
        if dt is None:
            dt = datetime.fromtimestamp(os.path.getmtime(full))
        candidates.append((dt, full))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def _index_exports(exports: List[Dict]) -> Dict[str, Dict]:
    return {item['part_key']: item for item in exports if item.get('part_key')}


def _extract_part_no(part_key: str, factory_model: str) -> str:
    part_key = (part_key or '').strip()
    factory_model = (factory_model or '').strip()
    if factory_model and part_key.endswith('-' + factory_model):
        return part_key[: -(len(factory_model) + 1)]
    return part_key


def _build_fallback_summary(change_type: str, part_key: str) -> str:
    label = CHANGE_TYPE_LABELS.get(change_type, change_type or '变更')
    return f'设计上传修模改模：零件 {part_key} 发生{label}，待进一步确认详细变更内容。'


def run_mold_repair_compare(
    new_dxf: str,
    old_dir: str,
    output_root: str,
    skip_vision: bool = False,
    factory_model: Optional[str] = None,
) -> Dict:
    """执行改模对比，返回结构化结果。"""
    new_dxf = os.path.abspath(new_dxf)
    factory_model = factory_model or extract_factory_model(new_dxf)
    old_dxf = find_old_dxf(old_dir, factory_model, exclude_path=new_dxf)

    out_base = os.path.join(output_root, factory_model)
    new_out = os.path.join(out_base, 'new')
    old_out = os.path.join(out_base, 'old')
    for directory in (new_out, old_out):
        if os.path.isdir(directory):
            shutil.rmtree(directory)
    os.makedirs(new_out, exist_ok=True)
    os.makedirs(old_out, exist_ok=True)

    new_result = split_dxf_file_with_output(
        new_dxf,
        new_out,
        require_change_keywords=True,
        use_modified_suffix=True,
    )
    if not new_result or not new_result.get('exports'):
        return {
            'success': False,
            'factory_model': factory_model,
            'new_dxf': new_dxf,
            'old_dxf': old_dxf,
            'message': '新图未识别到包含「修改/添加/删除」关键词的变更子图',
            'items': [],
        }

    new_exports = new_result['exports']
    part_keys = {item['part_key'] for item in new_exports if item.get('part_key')}

    old_index: Dict[str, Dict] = {}
    if old_dxf and part_keys:
        old_result = split_dxf_file_with_output(
            old_dxf,
            old_out,
            require_change_keywords=False,
            part_keys_filter=part_keys,
            use_modified_suffix=False,
        )
        old_index = _index_exports(old_result['exports'] if old_result else [])

    items: List[Dict] = []
    for export_item in new_exports:
        part_key = export_item.get('part_key') or ''
        change_type = export_item.get('change_type') or '修改'
        new_png = export_item.get('png_path')
        old_item = old_index.get(part_key)
        old_png = old_item.get('png_path') if old_item else None

        entry: Dict = {
            'part_key': part_key,
            'part_no': _extract_part_no(part_key, factory_model),
            'change_type': change_type,
            'old_png': old_png,
            'new_png': new_png,
            'old_dxf': old_item.get('dxf_path') if old_item else None,
            'new_dxf': export_item.get('dxf_path'),
            'success': True,
            'summary': _build_fallback_summary(change_type, part_key),
            'material': '未识别',
        }

        if skip_vision:
            items.append(entry)
            continue

        if change_type == '修改':
            if old_png and new_png and os.path.exists(old_png) and os.path.exists(new_png):
                vision = compare_drawing_changes(old_png, new_png, part_key)
            else:
                vision = {'success': False, 'summary': entry['summary'], 'material': '未识别'}
        elif change_type == '添加':
            if new_png and os.path.exists(new_png):
                vision = analyze_added_part(new_png, part_key)
            else:
                vision = {'success': False, 'summary': entry['summary'], 'material': '未识别'}
        elif change_type == '删除':
            if old_png and os.path.exists(old_png):
                vision = analyze_deleted_part(old_png, part_key)
            elif new_png and os.path.exists(new_png):
                vision = analyze_added_part(new_png, part_key)
            else:
                vision = {'success': False, 'summary': entry['summary'], 'material': '未识别'}
        else:
            if old_png and new_png:
                vision = compare_drawing_changes(old_png, new_png, part_key)
            elif new_png:
                vision = analyze_added_part(new_png, part_key)
            else:
                vision = {'success': False, 'summary': entry['summary'], 'material': '未识别'}

        if vision.get('summary'):
            entry['summary'] = vision['summary']
        entry['material'] = vision.get('material') or '未识别'
        entry['success'] = bool(vision.get('success', True))
        if not entry['success'] and vision.get('error'):
            entry['vision_error'] = vision['error']
        items.append(entry)

    summary_counts = {'修改': 0, '添加': 0, '删除': 0}
    for item in items:
        change_type = item.get('change_type') or '修改'
        if change_type in summary_counts:
            summary_counts[change_type] += 1

    report = {
        'success': True,
        'factory_model': factory_model,
        'new_dxf': new_dxf,
        'old_dxf': old_dxf,
        'output_dir': out_base,
        'summary': {
            **summary_counts,
            'total': len(items),
        },
        'items': items,
    }

    result_path = os.path.join(out_base, 'result.json')
    with open(result_path, 'w', encoding='utf-8') as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    return report
