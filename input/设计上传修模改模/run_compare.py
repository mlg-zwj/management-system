"""
改模 DXF 对比分析主脚本。

用法:
    python run_compare.py "M250237-P9-修改.dxf"
    python run_compare.py "M250237-P9-修改.dxf" --old-dir "测试图纸" --output-root "output"
"""

import argparse
import json
import os
import re
import shutil
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from dxf_split import split_dxf_file_with_output
from qwen_vision import analyze_added_part, analyze_deleted_part, compare_drawing_changes

DEFAULT_OLD_DIR = os.path.join(os.path.dirname(__file__), "测试图纸")
DEFAULT_OUTPUT_ROOT = os.path.join(os.path.dirname(__file__), "output")


def extract_factory_model(filename: str) -> str:
    """从文件名提取厂内模号，如 M250237-P9-修改.dxf -> M250237-P9"""
    name = os.path.splitext(os.path.basename(filename))[0]
    if name.endswith("-修改"):
        name = name[: -len("-修改")]
    return name


def _parse_date_token(token: str) -> Optional[datetime]:
    token = token.strip()
    patterns = [
        (r"^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})$", "%Y-%m-%d"),
        (r"^(\d{4})(\d{2})(\d{2})$", "%Y%m%d"),
    ]
    for pattern, _ in patterns:
        m = re.match(pattern, token)
        if not m:
            continue
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return datetime(y, mo, d)
        except ValueError:
            continue
    return None


def _date_from_filename(path: str, factory_model: str) -> Optional[datetime]:
    basename = os.path.splitext(os.path.basename(path))[0]
    prefix = factory_model + "-"
    if not basename.startswith(prefix):
        return None
    suffix = basename[len(prefix):]
    return _parse_date_token(suffix)


def find_old_dxf(old_dir: str, factory_model: str) -> Optional[str]:
    """在固定目录中按厂内模号匹配，取文件名日期最新的一份。"""
    if not os.path.isdir(old_dir):
        print(f"错误: 旧图纸目录不存在 - {old_dir}")
        return None

    candidates: List[Tuple[datetime, str]] = []
    for fname in os.listdir(old_dir):
        if not fname.lower().endswith(".dxf"):
            continue
        if "-修改" in fname:
            continue
        full = os.path.join(old_dir, fname)
        basename = os.path.splitext(fname)[0]
        if not (basename == factory_model or basename.startswith(factory_model + "-")):
            continue
        dt = _date_from_filename(full, factory_model)
        if dt is None:
            dt = datetime.fromtimestamp(os.path.getmtime(full))
        candidates.append((dt, full))

    if not candidates:
        print(f"错误: 在 {old_dir} 未找到厂内模号 {factory_model} 对应的旧 DXF")
        return None

    candidates.sort(key=lambda x: x[0], reverse=True)
    chosen = candidates[0][1]
    print(f"已匹配旧图纸: {chosen}")
    return chosen


def _index_exports(exports: List[Dict]) -> Dict[str, Dict]:
    return {item["part_key"]: item for item in exports if item.get("part_key")}


def _group_results_by_change_type(results: List[Dict]) -> Dict:
    grouped = {"修改": [], "添加": [], "删除": []}
    for item in results:
        change_type = item.get("change_type") or "修改"
        if change_type not in grouped:
            grouped[change_type] = []
        grouped[change_type].append(item)
    return grouped


def run_compare(
    new_dxf: str,
    old_dir: str = DEFAULT_OLD_DIR,
    output_root: str = DEFAULT_OUTPUT_ROOT,
    skip_vision: bool = False,
) -> Optional[Dict]:
    new_dxf = os.path.abspath(new_dxf)
    factory_model = extract_factory_model(new_dxf)
    print(f"厂内模号: {factory_model}")

    old_dxf = find_old_dxf(old_dir, factory_model)
    if not old_dxf:
        return None

    out_base = os.path.join(output_root, factory_model)
    new_out = os.path.join(out_base, "new")
    old_out = os.path.join(out_base, "old")
    for d in (new_out, old_out):
        if os.path.isdir(d):
            shutil.rmtree(d)
    os.makedirs(new_out, exist_ok=True)
    os.makedirs(old_out, exist_ok=True)

    print("\n=== 拆分新图（变更子图） ===")
    new_result = split_dxf_file_with_output(
        new_dxf,
        new_out,
        require_change_keywords=True,
        use_modified_suffix=True,
    )
    if not new_result or not new_result.get("exports"):
        print("错误: 新图未导出任何变更子图")
        return None

    new_exports = new_result["exports"]
    part_keys = {e["part_key"] for e in new_exports}
    print(f"新图导出 {len(new_exports)} 个子图: {sorted(part_keys)}")

    print("\n=== 拆分旧图（对应子图） ===")
    old_result = split_dxf_file_with_output(
        old_dxf,
        old_out,
        require_change_keywords=False,
        part_keys_filter=part_keys,
        use_modified_suffix=False,
    )
    old_index = _index_exports(old_result["exports"] if old_result else [])

    results: List[Dict] = []
    for item in new_exports:
        part_key = item["part_key"]
        change_type = item.get("change_type") or "修改"
        new_png = item.get("png_path")
        old_item = old_index.get(part_key)
        old_png = old_item.get("png_path") if old_item else None

        entry: Dict = {
            "part_key": part_key,
            "old_png": old_png,
            "new_png": new_png,
            "old_dxf": old_item.get("dxf_path") if old_item else None,
            "new_dxf": item.get("dxf_path"),
            "success": False,
            "summary": "",
            "material": "未识别",
            "change_type": change_type,
        }

        if skip_vision:
            entry["success"] = True
            entry["summary"] = "已跳过视觉分析"
            results.append(entry)
            continue

        print(f"\n--- 分析 {part_key} ({change_type}) ---")

        if change_type == "修改":
            if not old_png or not new_png:
                entry["summary"] = "缺少旧图或新图 PNG，无法对比"
                results.append(entry)
                continue
            if not os.path.exists(old_png):
                entry["summary"] = f"旧图 PNG 不存在: {old_png}"
                results.append(entry)
                continue
            vision = compare_drawing_changes(old_png, new_png, part_key)
        elif change_type == "添加":
            if not new_png:
                entry["summary"] = "缺少新图 PNG"
                results.append(entry)
                continue
            vision = analyze_added_part(new_png, part_key)
        elif change_type == "删除":
            if not old_png:
                entry["summary"] = "缺少旧图 PNG（删除类零件在旧图中未找到对应子图）"
                results.append(entry)
                continue
            vision = analyze_deleted_part(old_png, part_key)
        else:
            if old_png and new_png:
                vision = compare_drawing_changes(old_png, new_png, part_key)
            elif new_png:
                vision = analyze_added_part(new_png, part_key)
            elif old_png:
                vision = analyze_deleted_part(old_png, part_key)
            else:
                entry["summary"] = "无可用 PNG"
                results.append(entry)
                continue

        entry["success"] = vision.get("success", False)
        entry["summary"] = vision.get("summary", "") or vision.get("info", "")
        entry["material"] = vision.get("material", "未识别")
        if not entry["success"]:
            entry["error"] = vision.get("error") or vision.get("info") or entry["summary"]
        results.append(entry)
        print(f"  summary: {entry['summary'][:120]}")

    grouped = _group_results_by_change_type(results)
    # 分组后去掉 change_type（已由 JSON 键名表达）
    for items in grouped.values():
        for item in items:
            item.pop("change_type", None)

    report = {
        "factory_model": factory_model,
        "new_dxf": new_dxf,
        "old_dxf": old_dxf,
        "output_dir": out_base,
        "summary": {
            "修改": len(grouped["修改"]),
            "添加": len(grouped["添加"]),
            "删除": len(grouped["删除"]),
            "total": len(results),
        },
        "修改": grouped["修改"],
        "添加": grouped["添加"],
        "删除": grouped["删除"],
    }

    print(
        f"\n变更统计: 修改 {len(grouped['修改'])} | "
        f"添加 {len(grouped['添加'])} | 删除 {len(grouped['删除'])}"
    )

    result_path = os.path.join(out_base, "result.json")
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n分析完成，结果已写入: {result_path}")
    return report


def main():
    parser = argparse.ArgumentParser(description="改模 DXF 对比分析")
    parser.add_argument("new_dxf", help="新 DXF 文件路径（如 M250237-P9-修改.dxf）")
    parser.add_argument(
        "--old-dir",
        default=DEFAULT_OLD_DIR,
        help=f"旧图纸目录（默认: {DEFAULT_OLD_DIR}）",
    )
    parser.add_argument(
        "--output-root",
        default=DEFAULT_OUTPUT_ROOT,
        help=f"输出根目录（默认: {DEFAULT_OUTPUT_ROOT}）",
    )
    parser.add_argument(
        "--skip-vision",
        action="store_true",
        help="跳过千问视觉分析，仅拆分导出 PNG",
    )
    args = parser.parse_args()

    if not os.path.exists(args.new_dxf):
        print(f"错误: 新 DXF 不存在 - {args.new_dxf}")
        return 1

    report = run_compare(
        args.new_dxf,
        old_dir=args.old_dir,
        output_root=args.output_root,
        skip_vision=args.skip_vision,
    )
    return 0 if report else 1


if __name__ == "__main__":
    raise SystemExit(main())
