"""采购单和供应商导入表格解析。"""

from __future__ import annotations

import csv
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

XLSX_NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
RELS_NS = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}


@dataclass(frozen=True, slots=True)
class ParsedPurchaseOrder:
    order_no: str
    request_no: str | None
    order_type: str | None
    price_status: str | None
    has_price: bool
    total_price: float | None
    details: list[dict[str, Any]]
    title: str


def parse_purchase_order_file(file_path: Path) -> ParsedPurchaseOrder:
    rows = _sheet_rows(file_path)
    title = _joined_row_text(rows[:3])
    header_index = _find_header_index(rows, {"名称", "规格", "数量"})
    if header_index is None:
        raise ValueError("采购单文件未找到明细表头。")

    headers = [_normalize_header(cell) for cell in rows[header_index]]
    details = []
    price_values: list[float] = []
    for row in rows[header_index + 1 :]:
        item = _purchase_detail_from_row(headers, row)
        if not item:
            continue
        price = _float_or_none(item.get("price"))
        if price is not None and price > 0:
            price_values.append(price)
        details.append(item)

    if not details:
        raise ValueError("采购单文件没有可发布的明细行。")

    has_price = bool(price_values)
    total_price = round(sum(price_values), 4) if price_values else None
    order_no = _title_value(title, "拆单组号") or file_path.stem
    return ParsedPurchaseOrder(
        order_no=order_no,
        request_no=_title_value(title, "来源申请"),
        order_type=_title_value(title, "单据类型"),
        price_status=_title_value(title, "价格状态"),
        has_price=has_price,
        total_price=total_price,
        details=details,
        title=title,
    )


def parse_supplier_rows(file_path: Path) -> list[dict[str, Any]]:
    rows = _sheet_rows(file_path)
    header_index = _find_header_index(rows, {"供应商编码", "供应商名称"})
    if header_index is None:
        raise ValueError("供应商文件未找到供应商编码/供应商名称表头。")
    headers = [_normalize_header(cell) for cell in rows[header_index]]
    suppliers = []
    for row in rows[header_index + 1 :]:
        raw = _row_dict(headers, row)
        code = _first(raw, "供应商编码", "编码", "suppliercode")
        name = _first(raw, "供应商名称", "名称", "suppliername")
        if not code or not name:
            continue
        status = str(_first(raw, "状态", "status") or "启用")
        suppliers.append(
            {
                "external_supplier_id": _int_or_none(_first(raw, "id")),
                "supplier_code": str(code).strip(),
                "supplier_name": str(name).strip(),
                "category": _str_or_none(_first(raw, "品类", "category")),
                "region": _str_or_none(_first(raw, "区域", "region")),
                "contact_name": _str_or_none(_first(raw, "联系人", "contact")),
                "contact_phone": _str_or_none(_first(raw, "电话", "phone")),
                "supplier_rank": _int_or_none(_first(raw, "优先级", "rank")),
                "payment_terms": _str_or_none(_first(raw, "付款条件", "paymentterms")),
                "is_active": status not in {"停用", "禁用", "disabled", "inactive"},
                "status": "active" if status in {"启用", "active", "enabled"} else status,
                "remark": _str_or_none(_first(raw, "备注", "remark")),
                "metadata_": {"source": file_path.name},
            }
        )
    return suppliers


def _sheet_rows(file_path: Path) -> list[list[Any]]:
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            return [list(row) for row in csv.reader(file)]
    if suffix in {".xlsx", ".xlsm"}:
        return _xlsx_rows(file_path)
    raise ValueError(f"不支持的采购文件格式：{suffix}")


def _xlsx_rows(file_path: Path) -> list[list[Any]]:
    with zipfile.ZipFile(file_path) as archive:
        shared_strings = _shared_strings(archive)
        sheet_path = _first_sheet_path(archive)
        root = ET.fromstring(archive.read(sheet_path))
    rows: list[list[Any]] = []
    for row_element in root.findall(".//a:sheetData/a:row", XLSX_NS):
        values: list[Any] = []
        for cell in row_element.findall("a:c", XLSX_NS):
            index = _cell_column_index(cell.attrib.get("r", ""))
            while len(values) <= index:
                values.append(None)
            values[index] = _cell_value(cell, shared_strings)
        while values and values[-1] is None:
            values.pop()
        rows.append(values)
    return rows


def _shared_strings(archive: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    values = []
    for item in root.findall("a:si", XLSX_NS):
        values.append("".join(text.text or "" for text in item.findall(".//a:t", XLSX_NS)))
    return values


def _first_sheet_path(archive: zipfile.ZipFile) -> str:
    if "xl/workbook.xml" not in archive.namelist():
        return "xl/worksheets/sheet1.xml"
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    first_sheet = workbook.find(".//a:sheets/a:sheet", XLSX_NS)
    relationship_id = (
        first_sheet.attrib.get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        )
        if first_sheet is not None
        else None
    )
    if not relationship_id or "xl/_rels/workbook.xml.rels" not in archive.namelist():
        return "xl/worksheets/sheet1.xml"
    rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for rel in rels.findall("r:Relationship", RELS_NS):
        if rel.attrib.get("Id") == relationship_id:
            target = rel.attrib.get("Target") or "worksheets/sheet1.xml"
            target = target.lstrip("/")
            return target if target.startswith("xl/") else f"xl/{target}"
    return "xl/worksheets/sheet1.xml"


def _cell_column_index(reference: str) -> int:
    letters = "".join(char for char in reference if char.isalpha()).upper()
    if not letters:
        return 0
    value = 0
    for char in letters:
        value = value * 26 + (ord(char) - ord("A") + 1)
    return value - 1


def _cell_value(cell: ET.Element, shared_strings: list[str]) -> Any:
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(text.text or "" for text in cell.findall(".//a:t", XLSX_NS))
    raw = cell.findtext("a:v", default="", namespaces=XLSX_NS)
    if raw == "":
        return None
    if cell_type == "s":
        index = _int_or_none(raw)
        return shared_strings[index] if index is not None and index < len(shared_strings) else raw
    if cell_type == "str":
        return raw
    return _coerce_number(raw)


def _coerce_number(value: str) -> Any:
    try:
        parsed = float(value)
    except ValueError:
        return value
    return int(parsed) if parsed.is_integer() else parsed


def _find_header_index(rows: list[list[Any]], required: set[str]) -> int | None:
    for index, row in enumerate(rows[:20]):
        normalized = {_normalize_header(item) for item in row if item not in (None, "")}
        if all(any(required_item in header for header in normalized) for required_item in required):
            return index
    return None


def _purchase_detail_from_row(headers: list[str], row: list[Any]) -> dict[str, Any] | None:
    raw = _row_dict(headers, row)
    name = _first(raw, "名称", "物料名称", "partname", "materialname")
    specification = _first(raw, "规格型号", "规格/型号", "规格", "型号", "specification")
    quantity = _first(raw, "分组数量", "数量", "qty", "quantity")
    if name in (None, "") and specification in (None, "") and quantity in (None, ""):
        return None
    return {
        "materialName": _str_or_none(name),
        "specification": _str_or_none(specification),
        "partName": _str_or_none(_first(raw, "零件", "part")),
        "material": _str_or_none(_first(raw, "材质", "material")),
        "groupWeight": _float_or_none(_first(raw, "分组总重", "总重", "weight")),
        "quantity": _float_or_none(quantity) or quantity,
        "unitPrice": _float_or_none(_first(raw, "单价", "unitprice")),
        "basePrice": _float_or_none(_first(raw, "基础价", "baseprice")),
        "surcharge": _str_or_none(_first(raw, "长条费", "surcharge")),
        "price": _float_or_none(_first(raw, "价格", "price")),
        "raw": raw,
    }


def _row_dict(headers: list[str], row: list[Any]) -> dict[str, Any]:
    result = {}
    for index, header in enumerate(headers):
        if not header:
            continue
        result[header] = row[index] if index < len(row) else None
    return result


def _normalize_header(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).strip().lower()


def _joined_row_text(rows: list[list[Any]]) -> str:
    return " ".join(str(cell) for row in rows for cell in row if cell not in (None, ""))


def _title_value(title: str, label: str) -> str | None:
    match = re.search(rf"{re.escape(label)}[：:]\s*([^\s]+)", title)
    return match.group(1).strip() if match else None


def _first(source: dict[str, Any], *keys: str) -> Any:
    normalized = {_normalize_header(key): value for key, value in source.items()}
    for key in keys:
        value = normalized.get(_normalize_header(key))
        if value not in (None, ""):
            return value
    return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value).strip()


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
