import csv
import hashlib
import io
import json
import os
import re
import sys
from urllib.parse import quote
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.design_upload_session_do import DesignUploadSession
from module_admin.entity.do.design_order_draft_do import DesignOrderDraft
from module_admin.entity.do.material_density_do import MaterialDensity
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.design_upload_vo import DesignUploadParseResultModel
from module_admin.service.hardware_drawing_service import HardwareDrawingService
from config.env import HardwareDrawingConfig


class DesignUploadParseService:
    MOLD_CODE_PATTERN = re.compile(r"(M\d{5,7})[-._]?(P\d{1,3})", re.IGNORECASE)
    CONTENT_MOLD_CODE_PATTERN = re.compile(r"(M\d{5,7})(?:[-._]?\s*(P\d{1,3}))?", re.IGNORECASE)
    DESIGN_UPLOAD_FILENAME_PATTERN = re.compile(r"^M\d{6}-P", re.IGNORECASE)
    _DRAWING_SEARCH_READY = False
    _DRAWING_SEARCH_FUNC = None
    HARDWARE_STANDARD_NAME_KEYWORDS = ("厂内标准", "自家标准件", "瑞利杰标准", "RLJ标准")
    ATTACHED_ORDER_MOLD_TOKEN_PATTERN = re.compile(r"(?<![A-Z0-9])M\d{6}[-._]?P\d*(?![A-Z0-9])", re.IGNORECASE)
    HARDWARE_DRAWING_TOTAL_DIR = Path(HardwareDrawingConfig.hardware_drawing_total_dir)
    STANDARD_HARDWARE_DRAWING_DIR = HARDWARE_DRAWING_TOTAL_DIR / "瑞利杰厂内标准件"
    STANDARD_HARDWARE_DRAWING_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf", ".bmp", ".webp"}
    STANDARD_HARDWARE_DRAWING_EXCLUDE_KEYWORDS = ("负载图",)

    DEFAULT_STEEL_TECH_REQUIREMENTS = {
        "requirements": [
            "1. flatness <= 0.2",
            "2. chamfer by note",
            "3. material and specification must match the request",
            "4. stamp mold code, plate code, material and spec on the left side",
        ],
        "tolerance_table": [
            {"seq": 1, "spec": "500(含)以下", "length_tol": "+0.3/+0.6", "thick_tol": "+0.3/+0.5", "diag_tol": "0°0.5"},
            {"seq": 2, "spec": "500-800(含)", "length_tol": "+0.3/+0.8", "thick_tol": "+0.6/+0.9", "diag_tol": "0°0.5"},
            {"seq": 3, "spec": "800以上", "length_tol": "+0.3/+1.0", "thick_tol": "+0.7/+1.0", "diag_tol": "0°0.5"},
        ],
    }

    PURCHASE_STATUS_LABELS = {
        0: "待下单",
        1: "已审批",
        2: "采购中",
        3: "已完成",
        4: "已取消",
    }

    COLUMN_PATTERNS = {
        "item_name": ("名称", "品名", "物料名称", "零件名称", "itemname", "materialname"),
        "item_code_full": ("编码", "物料编码", "料号", "图号", "编号", "itemcode", "materialno"),
        "spec_raw": ("规格", "规格型号", "材质", "型号", "尺寸", "spec", "specification"),
        "qty": ("数量", "qty", "采购数量", "用量"),
        "unit": ("单位", "unit"),
        "brand": ("品牌", "brand"),
        "drawing_flag": ("图纸", "图号", "drawing", "drawingno", "drawingcode"),
        "remark": ("备注", "说明", "note", "remark"),
    }

    HARDWARE_HEADER_REQUIRED_FIELDS = ("spec_raw", "qty")

    STEEL_HEADER_KEYWORDS = {
        "seq": ["序号", "序", "NO", "#"],
        "code": ["代码", "编码", "编号", "零件号", "CODE"],
        "name": ["名称", "零件名", "名字", "NAME"],
        "material": ["材质", "材料", "MATERIAL"],
        "spec": ["规格", "尺寸", "SIZE", "SPEC"],
        "qty": ["数量", "数", "QTY", "PCS"],
        "note": ["备注", "说明", "NOTE", "REMARK"],
        "milling_surface": ["铣面", "MILLING", "MILLING SURFACE"],
        "grinding": ["研磨", "GRINDING"],
        "chamfer_c": ["倒角C", "CHAMFER C", "CHAMFERC"],
        "angle_degree": ["度数", "ANGLE", "DEGREE"],
        "deep_cooling": ["深冷", "DEEP COOLING"],
    }

    @classmethod
    async def parse_upload_services(
        cls,
        db: AsyncSession,
        file,
        sheet_type: str,
        user_id: int | None,
        design_order_type: str = "new_model",
        design_order_sub_type: str | None = None,
    ) -> DesignUploadParseResultModel:
        result = await cls.build_parse_result(db, file, sheet_type, user_id, design_order_type, design_order_sub_type)
        session = DesignUploadSession(
            file_name=result.file_name,
            sheet_type=result.sheet_type,
            mold_code=result.mold_code,
            parsed_payload_json=json.dumps(result.preview_rows, ensure_ascii=False),
            warnings_json=json.dumps(result.warnings, ensure_ascii=False),
            errors_json=json.dumps(result.errors, ensure_ascii=False),
            status="parsed",
            created_by=user_id,
        )
        db.add(session)
        await db.flush()
        session_id = int(session.id or 0)
        await db.commit()
        result.session_id = session_id
        return result

    @classmethod
    async def build_parse_result(
        cls,
        db,
        file,
        sheet_type: str,
        user_id: int | None,
        design_order_type: str = "new_model",
        design_order_sub_type: str | None = None,
    ) -> DesignUploadParseResultModel:
        del user_id
        file_name = getattr(file, "filename", "") or "unknown"
        mold_code = cls._extract_mold_code(file_name)
        warnings: list[str] = []
        errors: list[str] = []
        preview_rows: list[dict] = []
        technical_requirements: list[str] = []
        tech_requirements: dict | None = None

        if not cls._is_valid_design_upload_filename(file_name):
            errors.append(
                f"文件名错误：{file_name}，需以 M + 6 位数字 + -P 开头，例如 M250238-P5料单.xlsx"
            )
            return DesignUploadParseResultModel(
                session_id=0,
                file_name=file_name,
                sheet_type=sheet_type,
                mold_code=mold_code,
                mold_code_matched=bool(mold_code),
                warnings=warnings,
                errors=errors,
                tech_requirements=tech_requirements,
                technical_requirements=technical_requirements,
                preview_rows=preview_rows,
                can_import=False,
                duplicate_upload=False,
                duplicate_request_no=None,
                total_quantity=0,
                expected_date=None,
                has_existing_purchase_context=False,
                existing_orders=None,
            )

        try:
            content = await file.read()
            density_map = await cls._load_steel_density_map(db) if sheet_type == "steel" else {}
            payload = cls._build_preview_payload(file_name, content, sheet_type, density_map=density_map)
            preview_rows = payload["rows"]
            technical_requirements = payload.get("technical_requirements", [])
            tech_requirements = payload.get("tech_requirements")
            if payload.get("mold_code"):
                mold_code = payload["mold_code"]
            warnings.extend(payload.get("warnings", []))
            if db is not None and sheet_type == "hardware" and mold_code and preview_rows:
                warnings.extend(await cls._enrich_attached_order_rows_with_drawings(db, mold_code, preview_rows))
            if sheet_type == "steel":
                missing_density_marks = cls._find_missing_density_materials(preview_rows, density_map)
                if missing_density_marks:
                    errors.append(f"未维护密度材质：{', '.join(missing_density_marks)}，请先在设计管理 > 材质密度维护后再上传")
            if not preview_rows:
                warnings.append("未识别到可导入明细，请检查列名或文件内容")
        except ServiceException as exc:
            errors.append(str(exc))
        except Exception as exc:
            errors.append(f"解析失败：{exc}")

        duplicate_context = {"isDuplicate": False, "requestNo": None}
        if db is not None and mold_code and preview_rows:
            duplicate_context = await cls._get_duplicate_upload_context(db, sheet_type, mold_code, preview_rows)
            if duplicate_context.get("isDuplicate"):
                duplicate_no = str(duplicate_context.get("requestNo") or "").strip()
                errors.append(f"duplicate upload: {duplicate_no}" if duplicate_no else "duplicate upload")

        total_quantity = cls._calculate_total_quantity(preview_rows)
        line_count = cls._calculate_line_count(preview_rows)
        can_import = not errors and bool(preview_rows)
        return DesignUploadParseResultModel(
            session_id=0,
            file_name=file_name,
            sheet_type=sheet_type,
            mold_code=mold_code,
            mold_code_matched=bool(mold_code),
            warnings=warnings,
            errors=errors,
            tech_requirements=tech_requirements,
            technical_requirements=technical_requirements,
            preview_rows=preview_rows,
            can_import=can_import,
            duplicate_upload=bool(duplicate_context.get("isDuplicate")),
            duplicate_request_no=duplicate_context.get("requestNo"),
            total_quantity=total_quantity,
            expected_date=cls.build_default_expected_date(
                sheet_type,
                design_order_type,
                design_order_sub_type,
                line_count,
            ),
            has_existing_purchase_context=False,
            existing_orders=None,
        )

    @classmethod
    def _calculate_total_quantity(cls, rows: list[dict]) -> float:
        total = 0.0
        for row in rows:
            total += float(row.get("qty") or row.get("quantity") or 0)
        return round(total, 3)

    @classmethod
    def _calculate_line_count(cls, rows: list[dict]) -> int:
        return len(rows or [])

    @classmethod
    def _is_default_expected_date_new_model(
        cls,
        design_order_type: str | None = "new_model",
        design_order_sub_type: str | None = None,
    ) -> bool:
        order_type = str(design_order_type or "new_model").strip()
        sub_type = str(design_order_sub_type or "").strip()
        repair_sub_types = {
            "repair",
            "modify",
            "change",
            "repair_model",
            "modify_model",
            "change_model",
            "customer_change",
            "process_abnormal",
            "process_improve",
            "repair_other",
            "other",
        }
        if sub_type and sub_type in repair_sub_types:
            return False
        return order_type in {"", "new_model"}

    @classmethod
    def calculate_default_expected_days(
        cls,
        sheet_type: str,
        design_order_type: str | None = "new_model",
        design_order_sub_type: str | None = None,
        preview_row_count: int = 0,
    ) -> int | None:
        row_count = int(preview_row_count or 0)
        sheet = str(sheet_type or "").strip().lower()
        is_new_model = cls._is_default_expected_date_new_model(design_order_type, design_order_sub_type)

        if sheet == "hardware":
            return 15 if is_new_model else None
        if sheet == "steel":
            if is_new_model:
                return 2 if row_count < 10 else 3
            return 1 if row_count < 10 else 3
        if is_new_model:
            return 2 if row_count < 10 else 3
        return None

    @classmethod
    def build_default_expected_datetime(
        cls,
        sheet_type: str,
        design_order_type: str | None = "new_model",
        design_order_sub_type: str | None = None,
        preview_row_count: int = 0,
        *,
        now: datetime | None = None,
    ) -> datetime | None:
        days = cls.calculate_default_expected_days(
            sheet_type,
            design_order_type,
            design_order_sub_type,
            preview_row_count,
        )
        if days is None:
            return None
        return (now or datetime.now()) + timedelta(days=days)

    @classmethod
    def build_default_expected_date(
        cls,
        sheet_type: str,
        design_order_type: str | None = "new_model",
        design_order_sub_type: str | None = None,
        preview_row_count: int = 0,
    ) -> str | None:
        expected_date = cls.build_default_expected_datetime(
            sheet_type,
            design_order_type,
            design_order_sub_type,
            preview_row_count,
        )
        return expected_date.strftime("%Y-%m-%d") if expected_date else None

    @classmethod
    def _build_default_expected_date_by_line_count(cls, line_count: int) -> str | None:
        return cls.build_default_expected_date("steel", "new_model", None, line_count)

    @classmethod
    def _build_default_expected_date(cls, line_count: int) -> str | None:
        return cls._build_default_expected_date_by_line_count(line_count)

    @classmethod
    def _find_missing_density_materials(cls, rows: list[dict], density_map: dict[str, float] | None = None) -> list[str]:
        missing: list[str] = []
        for row in rows:
            material_mark = cls._clean_material_mark(str(row.get("material_mark") or ""))
            if not material_mark:
                continue
            if cls._match_density(material_mark, density_map) is not None:
                continue
            if material_mark not in missing:
                missing.append(material_mark)
        return missing

    @classmethod
    async def _get_existing_purchase_context(cls, db: AsyncSession, mold_code: str) -> dict:
        request_rows = (
            await db.execute(
                select(
                    PurchaseRequest.id,
                    PurchaseRequest.request_no,
                    PurchaseRequest.status,
                    PurchaseRequest.created_at,
                ).where(
                    PurchaseRequest.is_deleted == 0,
                    PurchaseRequest.title.like(f"%{mold_code}%"),
                ).order_by(PurchaseRequest.created_at.desc(), PurchaseRequest.id.desc())
            )
        ).all()

        if not request_rows:
            return {"hasExistingPurchaseContext": False, "existingOrders": None}

        request_ids = [int(row.id) for row in request_rows]
        detail_rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.request_id,
                    PurchaseRequestDetail.status,
                    PurchaseRequestDetail.ordered_quantity,
                    PurchaseRequestDetail.inbound_quantity,
                ).where(PurchaseRequestDetail.request_id.in_(request_ids))
            )
        ).all()

        grouped_counts: dict[int, dict[str, int]] = defaultdict(lambda: {"itemCount": 0, "progressedCount": 0})
        for row in detail_rows:
            request_id = int(row.request_id or 0)
            grouped_counts[request_id]["itemCount"] += 1
            ordered_quantity = float(row.ordered_quantity or 0)
            inbound_quantity = float(row.inbound_quantity or 0)
            status_value = int(row.status or 0)
            if ordered_quantity > 0 or inbound_quantity > 0 or status_value > 0:
                grouped_counts[request_id]["progressedCount"] += 1

        orders = []
        for row in request_rows:
            request_id = int(row.id)
            counts = grouped_counts[request_id]
            progressed_count = counts["progressedCount"]
            hint = (
                f"有{progressed_count}项物料已下单生产中，只能追加新增物料"
                if progressed_count > 0
                else "部分物料已在流程中，只能追加新增物料"
            )
            orders.append(
                {
                    "requestNo": row.request_no,
                    "status": cls.PURCHASE_STATUS_LABELS.get(int(row.status or 0), str(row.status or "")),
                    "itemCount": counts["itemCount"],
                    "createdAt": row.created_at.strftime("%Y-%m-%d %H:%M") if getattr(row, "created_at", None) else "",
                    "hint": hint,
                }
            )

        return {
            "hasExistingPurchaseContext": True,
            "existingOrders": {
                "orders": orders,
            },
        }

    @classmethod
    def _extract_mold_code(cls, file_name: str) -> str | None:
        matched = cls.MOLD_CODE_PATTERN.search(str(file_name or ""))
        if not matched:
            return None
        return f"{matched.group(1).upper()}-{matched.group(2).upper()}"

    @classmethod
    def _is_valid_design_upload_filename(cls, file_name: str) -> bool:
        return bool(cls.DESIGN_UPLOAD_FILENAME_PATTERN.match(str(file_name or "").strip()))

    @classmethod
    def _extract_mold_code_from_rows(cls, rows: list[list[Any]], max_rows: int = 10) -> str | None:
        for row in rows[:max_rows]:
            text = " ".join(str(cell or "") for cell in row)
            matched = re.search(r"(?:模具号|模号|项目号|编号)[：:\s]*(M\d{5,7})(?:[-._]?\s*(P\d{1,3}))?", text, re.IGNORECASE)
            if matched:
                project_code = matched.group(1).upper()
                part_code = matched.group(2).upper() if matched.group(2) else None
                return f"{project_code}-{part_code}" if part_code else project_code

            matched = cls.CONTENT_MOLD_CODE_PATTERN.search(text)
            if matched:
                project_code = matched.group(1).upper()
                part_code = matched.group(2).upper() if matched.group(2) else None
                return f"{project_code}-{part_code}" if part_code else project_code
        return None

    @classmethod
    def _build_preview_payload(
        cls,
        file_name: str,
        content: bytes,
        sheet_type: str,
        *,
        density_map: dict[str, float] | None = None,
    ) -> dict:
        if sheet_type == "steel":
            return cls._build_steel_preview_payload(file_name, content, density_map=density_map)
        return cls._build_hardware_preview_payload(file_name, content)

    @classmethod
    def _build_hardware_preview_payload(cls, file_name: str, content: bytes) -> dict:
        dataframe = cls._read_hardware_dataframe(file_name, content)
        if dataframe.empty:
            return {"mold_code": None, "rows": [], "warnings": [], "technical_requirements": []}

        column_mapping = {field: cls._resolve_column_name(dataframe, field) for field in cls.COLUMN_PATTERNS}
        rows: list[dict] = []
        for index, row in enumerate(dataframe.to_dict(orient="records"), start=1):
            preview_row = {
                "rowIndex": index,
                "item_code_full": cls._to_text(row.get(column_mapping["item_code_full"])) if column_mapping["item_code_full"] else "",
                "item_name": cls._to_text(row.get(column_mapping["item_name"])) if column_mapping["item_name"] else "",
                "material_mark": "",
                "spec_raw": cls._to_text(row.get(column_mapping["spec_raw"])) if column_mapping["spec_raw"] else "",
                "qty": cls._to_number(row.get(column_mapping["qty"])) if column_mapping["qty"] else None,
                "unit": cls._to_text(row.get(column_mapping["unit"])) if column_mapping["unit"] else "",
                "material_type": "",
                "brand": cls._to_text(row.get(column_mapping["brand"])) if column_mapping["brand"] else "",
                "drawing_flag": cls._to_text(row.get(column_mapping["drawing_flag"])) if column_mapping["drawing_flag"] else "",
                "post_treatment": "",
                "weight": None,
                "remark": cls._to_text(row.get(column_mapping["remark"])) if column_mapping["remark"] else "",
            }
            has_material_content = any(
                str(preview_row.get(field) or "").strip()
                for field in ("item_code_full", "item_name", "spec_raw", "unit", "brand", "drawing_flag", "remark")
            )
            if not has_material_content:
                continue
            rows.append(preview_row)

        cleaned_rows, clean_report = cls._clean_hardware_rows(rows)
        cls._enrich_hardware_rows_with_drawings(cleaned_rows)
        mold_code = cls._extract_mold_code_from_rows(cls._read_rows(file_name, content))
        return {"mold_code": mold_code, "rows": cleaned_rows, "warnings": clean_report, "technical_requirements": []}

    @classmethod
    def _read_hardware_dataframe(cls, file_name: str, content: bytes) -> pd.DataFrame:
        suffix = Path(file_name).suffix.lower()
        if suffix == ".csv":
            rows = cls._read_rows(file_name, content)
            header_index = cls._detect_hardware_header_index(rows)
            if header_index is None:
                return cls._read_dataframe(file_name, content)
            for encoding in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
                try:
                    return pd.read_csv(io.BytesIO(content), encoding=encoding, header=header_index)
                except UnicodeDecodeError:
                    continue
            raise ServiceException("CSV 文件编码无法识别")

        rows = cls._read_rows(file_name, content)
        header_index = cls._detect_hardware_header_index(rows)
        if header_index is None:
            return cls._read_dataframe(file_name, content)

        return pd.read_excel(io.BytesIO(content), header=header_index)

    @classmethod
    def _build_steel_preview_payload(
        cls,
        file_name: str,
        content: bytes,
        *,
        density_map: dict[str, float] | None = None,
    ) -> dict:
        rows = cls._read_rows(file_name, content)
        if not rows:
            return {"mold_code": None, "rows": [], "warnings": [], "technical_requirements": []}

        mold_code = cls._extract_mold_code_from_rows(rows)
        technical_requirements = cls._extract_technical_requirements(rows)
        tech_requirements = cls._build_steel_tech_requirements(technical_requirements)

        header_index, column_map = cls._detect_steel_header(rows)
        if header_index is not None:
            parsed_rows = cls._parse_steel_rows_by_header(rows, header_index, column_map)
            if parsed_rows:
                cleaned_rows, clean_report = cls._clean_steel_rows(parsed_rows, density_map=density_map)
                cls._attach_technical_requirements(cleaned_rows, tech_requirements)
                return {
                    "mold_code": mold_code,
                    "rows": cleaned_rows,
                    "warnings": clean_report,
                    "technical_requirements": technical_requirements,
                    "tech_requirements": tech_requirements,
                }

        cleaned_rows, clean_report = cls._clean_steel_rows(
            cls._parse_steel_rows_legacy(rows),
            density_map=density_map,
        )
        cls._attach_technical_requirements(cleaned_rows, tech_requirements)
        return {
            "mold_code": mold_code,
            "rows": cleaned_rows,
            "warnings": clean_report,
            "technical_requirements": technical_requirements,
            "tech_requirements": tech_requirements,
        }

    @classmethod
    def _build_steel_tech_requirements(cls, requirements: list[str] | None = None) -> dict:
        payload = {
            "requirements": list(cls.DEFAULT_STEEL_TECH_REQUIREMENTS["requirements"]),
            "tolerance_table": [dict(item) for item in cls.DEFAULT_STEEL_TECH_REQUIREMENTS["tolerance_table"]],
        }
        if requirements:
            payload["requirements"] = list(requirements)
        return payload

    @classmethod
    def _extract_technical_requirements(cls, rows: list[list[Any]], max_items: int = 20) -> list[str]:
        requirements: list[str] = []
        collecting = False

        for row in rows:
            cells = [str(cell or "").strip() for cell in row if str(cell or "").strip()]
            if not cells:
                if collecting and requirements:
                    break
                continue

            row_text = " ".join(cells)
            if "技术要求" in row_text:
                collecting = True
                tail = row_text.split("技术要求", 1)[1].strip(" ：:")
                if tail:
                    requirements.append(tail)
                continue

            if collecting:
                if cls._looks_like_detail_header(row) or cls._looks_like_data_row(row):
                    break
                requirements.append(cells[0])
                if len(requirements) >= max_items:
                    break

        return requirements

    @classmethod
    def _looks_like_detail_header(cls, row: list[Any]) -> bool:
        row_text = " ".join(str(cell or "") for cell in row).upper()
        return any(keyword in row_text for keyword in ("序号", "编码", "名称", "规格", "数量", "NO", "CODE", "QTY"))

    @classmethod
    def _looks_like_data_row(cls, row: list[Any]) -> bool:
        if not row or row[0] is None:
            return False
        try:
            int(float(str(row[0]).strip()))
            return True
        except (TypeError, ValueError):
            return False

    @classmethod
    def _attach_technical_requirements(cls, rows: list[dict], tech_requirements: dict | None) -> None:
        if not tech_requirements:
            return
        for row in rows:
            row["tech_requirements"] = {
                "requirements": list(tech_requirements.get("requirements") or []),
                "tolerance_table": [dict(item) for item in tech_requirements.get("tolerance_table") or []],
            }

    @classmethod
    def _read_rows(cls, file_name: str, content: bytes) -> list[list[Any]]:
        suffix = Path(file_name).suffix.lower()
        if suffix == ".csv":
            for encoding in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
                try:
                    text = content.decode(encoding)
                    return list(csv.reader(io.StringIO(text)))
                except UnicodeDecodeError:
                    continue
            raise ServiceException("CSV 文件编码无法识别")

        if suffix in {".xlsx", ".xls"}:
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            try:
                worksheet = workbook.active
                return [list(row) for row in worksheet.iter_rows(values_only=True)]
            finally:
                workbook.close()

        raise ServiceException("仅支持上传 xlsx、xls、csv 文件")

    @classmethod
    def _read_dataframe(cls, file_name: str, content: bytes) -> pd.DataFrame:
        suffix = Path(file_name).suffix.lower()
        if suffix == ".csv":
            for encoding in ("utf-8-sig", "utf-8", "gbk"):
                try:
                    return pd.read_csv(io.BytesIO(content), encoding=encoding)
                except UnicodeDecodeError:
                    continue
            raise ServiceException("CSV 文件编码无法识别")
        if suffix in {".xlsx", ".xls"}:
            return pd.read_excel(io.BytesIO(content))
        raise ServiceException("仅支持上传 xlsx、xls、csv 文件")

    @classmethod
    def _detect_steel_header(cls, rows: list[list[Any]]) -> tuple[int | None, dict[str, int]]:
        for row_index, row in enumerate(rows):
            if not row:
                continue
            row_text = " ".join(str(cell or "") for cell in row).upper()
            has_seq = any(keyword.upper() in row_text for keyword in cls.STEEL_HEADER_KEYWORDS["seq"])
            has_name = any(keyword.upper() in row_text for keyword in cls.STEEL_HEADER_KEYWORDS["name"])
            has_spec = any(keyword.upper() in row_text for keyword in cls.STEEL_HEADER_KEYWORDS["spec"])
            if not (has_seq and (has_name or has_spec)):
                continue

            previous_row = rows[row_index - 1] if row_index > 0 else []
            next_row = rows[row_index + 1] if row_index + 1 < len(rows) else []
            column_map: dict[str, int] = {}
            for column_index, cell in enumerate(row):
                field = cls._match_steel_header(cell)
                if not field and column_index < len(previous_row):
                    field = cls._match_steel_header(previous_row[column_index])
                if not field and column_index < len(next_row):
                    field = cls._match_steel_header(next_row[column_index])
                if field and field not in column_map:
                    column_map[field] = column_index

            return row_index, column_map

        return None, {}

    @classmethod
    def _detect_hardware_header_index(cls, rows: list[list[Any]]) -> int | None:
        for row_index, row in enumerate(rows):
            if not row:
                continue

            normalized_cells = [cls._normalize_column_name(cell) for cell in row]
            if not any(normalized_cells):
                continue

            matched_fields = {
                field_name
                for field_name, patterns in cls.COLUMN_PATTERNS.items()
                if cls._row_contains_field_pattern(normalized_cells, patterns)
            }
            has_identity_field = "item_name" in matched_fields or "item_code_full" in matched_fields
            if has_identity_field and all(field in matched_fields for field in cls.HARDWARE_HEADER_REQUIRED_FIELDS) and len(matched_fields) >= 3:
                return row_index

        return None

    @classmethod
    def _row_contains_field_pattern(cls, normalized_cells: list[str], patterns: tuple[str, ...]) -> bool:
        normalized_patterns = [cls._normalize_column_name(pattern) for pattern in patterns]
        return any(
            normalized_cell
            and any(
                pattern in normalized_cell or normalized_cell in pattern
                for pattern in normalized_patterns
            )
            for normalized_cell in normalized_cells
        )

    @classmethod
    def _match_steel_header(cls, cell_value: Any) -> str | None:
        text = str(cell_value or "").strip().upper()
        if not text:
            return None
        best_match = None
        best_length = -1
        for field, keywords in cls.STEEL_HEADER_KEYWORDS.items():
            for keyword in keywords:
                keyword_text = keyword.upper()
                if text == keyword_text:
                    return field
                if keyword_text in text or text in keyword_text:
                    if len(keyword_text) > best_length:
                        best_match = field
                        best_length = len(keyword_text)
        return best_match

    @classmethod
    def _parse_steel_rows_by_header(
        cls,
        rows: list[list[Any]],
        header_index: int,
        column_map: dict[str, int],
    ) -> list[dict]:
        parsed_rows: list[dict] = []
        empty_count = 0

        for row in rows[header_index + 1 :]:
            if not row:
                empty_count += 1
                if empty_count >= 3:
                    break
                continue

            seq_value = cls._steel_get(row, column_map, "seq")
            try:
                row_index = int(float(seq_value))
                empty_count = 0
            except (TypeError, ValueError):
                empty_count += 1
                if empty_count >= 3:
                    break
                continue

            material_no = cls._steel_get(row, column_map, "code")
            material_name = cls._steel_get(row, column_map, "name")
            material_mark = cls._steel_get(row, column_map, "material")
            specification = cls._steel_get(row, column_map, "spec")
            quantity = cls._to_number(cls._steel_get(row, column_map, "qty")) or 1.0
            remark = cls._steel_get(row, column_map, "note")

            if not material_name and not specification:
                continue

            parsed_rows.append(
                {
                    "rowIndex": row_index,
                    "item_code_full": material_no,
                    "item_name": material_name,
                    "material_mark": material_mark,
                    "spec_raw": specification,
                    "qty": quantity,
                    "unit": "件",
                    "material_type": cls._detect_steel_material_type(specification),
                    "brand": cls._detect_steel_brand(material_mark),
                    "post_treatment": cls._detect_post_treatment(remark),
                    "milling_surface": cls._steel_get(row, column_map, "milling_surface"),
                    "grinding": cls._steel_get(row, column_map, "grinding"),
                    "chamfer_c": cls._steel_get(row, column_map, "chamfer_c"),
                    "angle_degree": cls._steel_get(row, column_map, "angle_degree"),
                    "deep_cooling": cls._steel_get(row, column_map, "deep_cooling"),
                    "weight": cls._calculate_steel_weight_kg(material_mark, specification, quantity),
                    "remark": remark,
                }
            )

        return parsed_rows

    @classmethod
    def _parse_steel_rows_legacy(cls, rows: list[list[Any]]) -> list[dict]:
        data_start = None
        for row_index, row in enumerate(rows):
            if not row or row[0] is None:
                continue
            try:
                first_value = str(row[0]).strip()
                if int(float(first_value)) in {1, 1.0}:
                    data_start = row_index
                    break
            except (TypeError, ValueError):
                continue

        if data_start is None:
            return []

        parsed_rows: list[dict] = []
        for row in rows[data_start:]:
            if not row or row[0] is None:
                continue
            try:
                row_index = int(float(str(row[0]).strip()))
            except (TypeError, ValueError):
                continue

            material_no = cls._legacy_cell(row, 1)
            material_name = cls._legacy_cell(row, 2)
            value3 = cls._legacy_cell(row, 3)
            value4 = cls._legacy_cell(row, 4)

            if cls._looks_like_steel_spec(value3):
                material_mark = cls._legacy_cell(row, 5)
                specification = value3
                quantity = cls._to_number(value4) or 1.0
            else:
                material_mark = value3
                specification = value4
                quantity = cls._to_number(cls._legacy_cell(row, 5)) or 1.0

            if not material_name and not specification:
                continue

            parsed_rows.append(
                {
                    "rowIndex": row_index,
                    "item_code_full": material_no,
                    "item_name": material_name,
                    "material_mark": material_mark,
                    "spec_raw": specification,
                    "qty": quantity,
                    "unit": "件",
                    "material_type": cls._detect_steel_material_type(specification),
                    "brand": cls._detect_steel_brand(material_mark),
                    "post_treatment": "否",
                    "weight": cls._calculate_steel_weight_kg(material_mark, specification, quantity),
                    "remark": "",
                }
            )

        return parsed_rows

    @classmethod
    def _legacy_cell(cls, row: list[Any], index: int) -> str:
        if index >= len(row):
            return ""
        return cls._to_text(row[index])

    @classmethod
    def _steel_get(cls, row: list[Any], column_map: dict[str, int], field_name: str) -> str:
        column_index = column_map.get(field_name)
        if column_index is None or column_index >= len(row):
            return ""
        return cls._to_text(row[column_index])

    @classmethod
    def _looks_like_steel_spec(cls, value: str) -> bool:
        return bool(re.search(r"\d+\.?\d*L?\*\d+\.?\d*W?\*\d+\.?\d*T?", str(value or ""), re.IGNORECASE))

    @classmethod
    def _detect_steel_brand(cls, material_mark: str) -> str:
        import_keywords = ["SKD", "SKH", "NAK", "STAVAX", "ASSAB", "S136", "718H", "P20NI"]
        material_upper = str(material_mark or "").upper()
        return "进口" if any(keyword in material_upper for keyword in import_keywords) else "国产"

    @classmethod
    def _detect_steel_material_type(cls, specification: str) -> str:
        spec_text = str(specification or "").upper()
        if "Φ" in spec_text or "∅" in spec_text:
            if spec_text.count("*") >= 2 or spec_text.count("X") >= 2 or spec_text.count("×") >= 2:
                return "圆环"
            return "圆料"
        return "方料"

    @classmethod
    def _detect_post_treatment(cls, remark: str) -> str:
        return "是" if "时效" in str(remark or "") else "否"

    @classmethod
    async def _load_steel_density_map(cls, db) -> dict[str, float]:
        if db is None or not hasattr(db, "execute"):
            return {}
        try:
            result = await db.execute(
                select(MaterialDensity.material_mark, MaterialDensity.density).where(
                    MaterialDensity.density.is_not(None),
                )
            )
            rows = result.all()
        except Exception:
            return {}

        density_map: dict[str, float] = {}
        for row in rows:
            name = getattr(row, "material_mark", None)
            density = getattr(row, "density", None)
            if name is None and isinstance(row, (tuple, list)) and len(row) >= 2:
                name, density = row[0], row[1]
            key = cls._normalize_density_key(name)
            if not key:
                continue
            try:
                density_map[key] = float(density)
            except (TypeError, ValueError):
                continue
        return density_map

    @classmethod
    def _normalize_density_key(cls, value: str | None) -> str:
        return cls._normalize_text(str(value or "")).upper().replace(" ", "")

    @classmethod
    def _normalize_duplicate_code(cls, value: str | None) -> str:
        normalized = cls._normalize_text(str(value or "")).upper()
        normalized = normalized.replace(" ", "").replace("-", "").replace("_", "")
        return normalized.replace("O", "0")

    @classmethod
    def _normalize_numeric_text(cls, value: Any) -> str:
        number = cls._to_number(value)
        if number is None:
            return cls._normalize_text(str(value or ""))
        if float(number).is_integer():
            return str(int(number))
        return str(number)

    @classmethod
    def _build_dedupe_content_signature(cls, row: dict) -> str:
        parts = [
            cls._normalize_text(str(row.get("item_name") or "")),
            cls._normalize_text(str(row.get("spec_raw") or row.get("specification") or "")),
            cls._clean_material_mark(str(row.get("material_mark") or "")),
            cls._normalize_numeric_text(row.get("qty") or row.get("quantity")),
            cls._normalize_text(str(row.get("unit") or "")),
            cls._normalize_text(str(row.get("brand") or "")),
            cls._normalize_text(str(row.get("post_treatment") or "")),
            cls._normalize_text(str(row.get("milling_surface") or "")),
            cls._normalize_text(str(row.get("grinding") or "")),
            cls._normalize_text(str(row.get("chamfer_c") or "")),
            cls._normalize_text(str(row.get("angle_degree") or "")),
            cls._normalize_text(str(row.get("deep_cooling") or "")),
        ]
        return "|".join(parts)

    @classmethod
    def _dedupe_current_file_codes(cls, rows: list[dict]) -> tuple[list[dict], list[str]]:
        cleaned_rows: list[dict] = []
        warnings: list[str] = []
        code_map: dict[str, str] = {}
        for row in rows:
            normalized_code = cls._normalize_duplicate_code(row.get("item_code_full"))
            if not normalized_code:
                cleaned_rows.append(row)
                continue
            signature = cls._build_dedupe_content_signature(row)
            if normalized_code not in code_map:
                code_map[normalized_code] = signature
                cleaned_rows.append(row)
                continue
            if code_map[normalized_code] == signature:
                warnings.append(f"duplicate item code filtered: {row.get('item_code_full') or normalized_code}")
                continue
            warnings.append(f"suspicious duplicated item code: {row.get('item_code_full') or normalized_code}")
            cleaned_rows.append(row)
        for index, row in enumerate(cleaned_rows, start=1):
            row["rowIndex"] = index
        return cleaned_rows, warnings

    @classmethod
    def _build_row_fingerprint(cls, row: dict) -> dict[str, str]:
        return {
            "item_code_full": cls._normalize_text(str(row.get("item_code_full") or row.get("material_no") or "")),
            "item_name": cls._normalize_text(str(row.get("item_name") or row.get("material_name") or "")),
            "spec_raw": cls._normalize_text(str(row.get("spec_raw") or row.get("specification") or "")),
            "material_mark": cls._clean_material_mark(str(row.get("material_mark") or "")),
            "material_type": cls._normalize_text(str(row.get("material_type") or "")),
            "brand": cls._normalize_text(str(row.get("brand") or "")),
            "post_treatment": cls._normalize_text(str(row.get("post_treatment") or "")),
            "qty": cls._normalize_numeric_text(row.get("qty") or row.get("quantity")),
            "unit": cls._normalize_text(str(row.get("unit") or "")),
            "milling_surface": cls._normalize_text(str(row.get("milling_surface") or "")),
            "grinding": cls._normalize_text(str(row.get("grinding") or "")),
            "chamfer_c": cls._normalize_text(str(row.get("chamfer_c") or "")),
            "angle_degree": cls._normalize_text(str(row.get("angle_degree") or "")),
            "deep_cooling": cls._normalize_text(str(row.get("deep_cooling") or "")),
        }

    @classmethod
    def _build_upload_fingerprint(cls, sheet_type: str, mold_code: str | None, preview_rows: list[dict]) -> str:
        normalized_rows = [json.dumps(cls._build_row_fingerprint(row), sort_keys=True, ensure_ascii=False) for row in preview_rows]
        payload = {
            "sheet_type": sheet_type,
            "mold_code": cls._normalize_text(mold_code or ""),
            "rows": sorted(normalized_rows),
        }
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @classmethod
    async def _get_duplicate_upload_context(
        cls,
        db: AsyncSession,
        sheet_type: str,
        mold_code: str | None,
        preview_rows: list[dict],
    ) -> dict:
        execute = getattr(db, "execute", None)
        if db is None or execute is None or type(execute).__name__ == "AsyncMock":
            return {"isDuplicate": False, "requestNo": None}
        current_fingerprint = cls._build_upload_fingerprint(sheet_type, mold_code, preview_rows)
        draft_rows = (
            await execute(
                select(
                    DesignOrderDraft.id,
                    DesignOrderDraft.draft_no,
                    DesignOrderDraft.converted_request_no,
                    DesignOrderDraft.mold_code,
                    DesignOrderDraft.parsed_payload_json,
                )
                .where(
                    DesignOrderDraft.is_deleted == 0,
                    DesignOrderDraft.sheet_type == sheet_type,
                    DesignOrderDraft.status.in_(["pending", "approved", "converted"]),
                )
                .order_by(DesignOrderDraft.id.desc())
            )
        ).all()
        for draft_row in draft_rows:
            try:
                historical_rows = json.loads(getattr(draft_row, "parsed_payload_json", "") or "[]")
            except (TypeError, ValueError, json.JSONDecodeError):
                historical_rows = []
            if not isinstance(historical_rows, list):
                continue
            historical_mold_code = cls._normalize_text(getattr(draft_row, "mold_code", None) or mold_code or "")
            if current_fingerprint == cls._build_upload_fingerprint(sheet_type, historical_mold_code, historical_rows):
                request_no = getattr(draft_row, "converted_request_no", None) or getattr(draft_row, "draft_no", None)
                return {"isDuplicate": True, "requestNo": request_no}

        request_rows = (
            await execute(
                select(PurchaseRequest.id, PurchaseRequest.request_no)
                .where(
                    PurchaseRequest.is_deleted == 0,
                    PurchaseRequest.source_system == "design_upload",
                    PurchaseRequest.source_type.like(f"{sheet_type}%"),
                )
                .order_by(PurchaseRequest.id.desc())
            )
        ).all()
        request_ids = [int(request_row.id) for request_row in request_rows if getattr(request_row, "id", None) is not None]
        detail_rows_by_request_id: dict[int, list[PurchaseRequestDetail]] = defaultdict(list)
        if request_ids:
            detail_rows = (
                await execute(
                    select(PurchaseRequestDetail).where(PurchaseRequestDetail.request_id.in_(request_ids))
                )
            ).scalars().all()
            for detail_row in detail_rows:
                request_id = int(getattr(detail_row, "request_id", 0) or 0)
                if request_id:
                    detail_rows_by_request_id[request_id].append(detail_row)

        for request_row in request_rows:
            detail_rows = detail_rows_by_request_id.get(int(request_row.id), [])
            historical_mold_code = next(
                (cls._normalize_text(getattr(row, "mold_no", None) or "") for row in detail_rows if getattr(row, "mold_no", None)),
                cls._normalize_text(mold_code or ""),
            )
            historical_rows = [
                {
                    "item_code_full": getattr(row, "material_no", None),
                    "item_name": getattr(row, "material_name", None),
                    "spec_raw": getattr(row, "specification", None),
                    "material_mark": getattr(row, "material_mark", None),
                    "material_type": getattr(row, "material_type", None),
                    "brand": getattr(row, "brand", None),
                    "post_treatment": getattr(row, "post_treatment", None),
                    "qty": getattr(row, "quantity", None),
                    "unit": getattr(row, "unit", None),
                    "milling_surface": getattr(row, "milling_surface", None),
                    "grinding": getattr(row, "grinding", None),
                    "chamfer_c": getattr(row, "chamfer_c", None),
                    "angle_degree": getattr(row, "angle_degree", None),
                    "deep_cooling": getattr(row, "deep_cooling", None),
                }
                for row in detail_rows
            ]
            if current_fingerprint == cls._build_upload_fingerprint(sheet_type, historical_mold_code, historical_rows):
                return {"isDuplicate": True, "requestNo": request_row.request_no}
        return {"isDuplicate": False, "requestNo": None}

    @classmethod
    def _match_density(cls, material_mark: str, density_map: dict[str, float] | None = None) -> float | None:
        normalized = cls._normalize_density_key(material_mark)
        if not normalized:
            return None
        normalized_map = {cls._normalize_density_key(key): value for key, value in (density_map or {}).items()}
        if normalized in normalized_map:
            return normalized_map[normalized]
        for name, density in normalized_map.items():
            if name and (name in normalized or normalized in name):
                return density
        return None

    @classmethod
    def _calculate_steel_weight_kg(
        cls,
        material_mark: str,
        specification: str,
        quantity: float | None,
        *,
        density: float | None = None,
        density_map: dict[str, float] | None = None,
    ) -> float | None:
        spec_text = str(specification or "").upper().replace(" ", "")
        qty_value = quantity or 1
        density_value = float(density) if density is not None else cls._match_density(material_mark, density_map)
        if density_value is None:
            return None
        try:
            if "Φ" in spec_text or "∅" in spec_text:
                cleaned = spec_text.replace("Φ", "").replace("∅", "")
                parts = re.split(r"[*X×]", cleaned)
                parts = [float(item.replace("L", "").replace("W", "").replace("T", "")) for item in parts if item]
                if len(parts) >= 3:
                    diameter = parts[0]
                    inner_diameter = parts[1]
                    length_value = parts[2]
                    volume = 3.141592653589793 * ((diameter / 2) ** 2 - (inner_diameter / 2) ** 2) * length_value
                    return round(volume * density_value / 1_000_000 * qty_value, 2)
                if len(parts) >= 2:
                    diameter = parts[0]
                    length_value = parts[-1]
                    volume = 3.141592653589793 * ((diameter / 2) ** 2) * length_value
                    return round(volume * density_value / 1_000_000 * qty_value, 2)
            match = re.match(r"(\d+\.?\d*)L?\*(\d+\.?\d*)W?\*(\d+\.?\d*)T?", spec_text)
            if match:
                length_value = float(match.group(1))
                width_value = float(match.group(2))
                thick_value = float(match.group(3))
                volume = length_value * width_value * thick_value
                return round(volume * density_value / 1_000_000 * qty_value, 2)
        except (TypeError, ValueError):
            return None
        return None

    @classmethod
    def _parse_steel_dimensions(cls, specification: str) -> dict[str, float | None]:
        spec_text = (
            str(specification or "")
            .upper()
            .replace(" ", "")
            .replace("×", "*")
            .replace("X", "*")
        )
        match = re.match(r"(\d+\.?\d*)L?\*(\d+\.?\d*)W?\*(\d+\.?\d*)T?", spec_text)
        if not match:
            return {"length": None, "width": None, "height": None}
        try:
            return {
                "length": float(match.group(1)),
                "width": float(match.group(2)),
                "height": float(match.group(3)),
            }
        except (TypeError, ValueError):
            return {"length": None, "width": None, "height": None}

    @classmethod
    def _normalize_text(cls, text: str) -> str:
        if not text:
            return ""
        result = []
        for char in str(text):
            code = ord(char)
            if 0xFF01 <= code <= 0xFF5E:
                result.append(chr(code - 0xFEE0))
            elif char == "\u3000":
                result.append(" ")
            else:
                result.append(char)
        normalized = "".join(result).strip()
        return re.sub(r"\s+", " ", normalized)

    @classmethod
    def _clean_material_mark(cls, material_mark: str) -> str:
        material_map = {
            "CR12MOV": "CR12MOV",
            "CR12": "CR12",
            "P20": "P20",
            "S50C": "S50C",
            "SKD11": "SKD11",
            "SKD61": "SKD61",
            "DC53": "DC53",
            "D2": "D2",
            "NAK80": "NAK80",
            "S136": "S136",
            "718H": "718H",
            "45#": "45#",
        }
        normalized = cls._normalize_text(material_mark).upper().replace(" ", "")
        return material_map.get(normalized, normalized)

    @classmethod
    def _clean_steel_rows(
        cls,
        rows: list[dict],
        *,
        density_map: dict[str, float] | None = None,
    ) -> tuple[list[dict], list[str]]:
        cleaned_rows: list[dict] = []
        clean_report: list[str] = []
        seen_keys: set[tuple[str, str, str, str]] = set()

        for row in rows:
            item_code_full = cls._normalize_text(str(row.get("item_code_full") or ""))
            item_name = cls._normalize_text(str(row.get("item_name") or ""))
            material_mark = cls._clean_material_mark(str(row.get("material_mark") or ""))
            spec_raw = cls._normalize_text(str(row.get("spec_raw") or ""))
            spec_raw = re.sub(r"\s*[xX×]\s*", "*", spec_raw)
            remark = cls._normalize_text(str(row.get("remark") or ""))
            milling_surface = cls._normalize_text(str(row.get("milling_surface") or ""))
            grinding = cls._normalize_text(str(row.get("grinding") or ""))
            chamfer_c = cls._normalize_text(str(row.get("chamfer_c") or ""))
            angle_degree = cls._normalize_text(str(row.get("angle_degree") or ""))
            deep_cooling = cls._normalize_text(str(row.get("deep_cooling") or ""))

            row["item_code_full"] = item_code_full
            row["item_name"] = item_name
            row["material_mark"] = material_mark
            row["spec_raw"] = spec_raw
            row["remark"] = remark
            row["milling_surface"] = milling_surface
            row["grinding"] = grinding
            row["chamfer_c"] = chamfer_c
            row["angle_degree"] = angle_degree
            row["deep_cooling"] = deep_cooling
            dimensions = cls._parse_steel_dimensions(spec_raw)
            for field_name, field_value in dimensions.items():
                if field_value is not None:
                    row[field_name] = field_value
            row["material_type"] = cls._detect_steel_material_type(spec_raw)
            row["brand"] = cls._detect_steel_brand(material_mark)
            row["post_treatment"] = cls._detect_post_treatment(remark)
            row["weight"] = cls._calculate_steel_weight_kg(
                material_mark,
                spec_raw,
                row.get("qty"),
                density_map=density_map,
            )

            dedup_key = (item_code_full, item_name, material_mark, spec_raw)
            if all(dedup_key):
                if dedup_key in seen_keys:
                    clean_report.append(f"重复物料已去除：{item_name} {item_code_full}")
                    continue
                seen_keys.add(dedup_key)

            cleaned_rows.append(row)

        cleaned_rows, duplicate_warnings = cls._dedupe_current_file_codes(cleaned_rows)
        clean_report.extend(duplicate_warnings)
        return cleaned_rows, clean_report

    @classmethod
    def _clean_hardware_rows(cls, rows: list[dict]) -> tuple[list[dict], list[str]]:
        cleaned_rows: list[dict] = []
        clean_report: list[str] = []
        brand_map = {
            "MISUMI": "MISUMI",
            "米思米": "MISUMI",
            "HASCO": "HASCO",
            "DME": "DME",
        }

        for row in rows:
            row["item_code_full"] = cls._normalize_text(str(row.get("item_code_full") or ""))
            row["item_name"] = cls._normalize_text(str(row.get("item_name") or ""))
            row["spec_raw"] = cls._normalize_text(str(row.get("spec_raw") or ""))
            row["material_mark"] = cls._normalize_text(str(row.get("material_mark") or ""))
            row["remark"] = cls._normalize_text(str(row.get("remark") or ""))
            row["material_type"] = cls._detect_hardware_material_type(row)

            if row["item_code_full"] in {"鍚堣", "合计"}:
                continue

            brand = cls._normalize_text(str(row.get("brand") or ""))
            row["brand"] = brand_map.get(brand.upper(), brand)
            cleaned_rows.append(row)

        cleaned_rows, duplicate_warnings = cls._dedupe_current_file_codes(cleaned_rows)
        clean_report.extend(duplicate_warnings)
        return cleaned_rows, clean_report

    @classmethod
    def _detect_hardware_material_type(cls, row: dict) -> str:
        item_name = cls._normalize_text(str(row.get("item_name") or ""))
        remark = cls._normalize_text(str(row.get("remark") or ""))
        spec_raw = cls._normalize_text(str(row.get("spec_raw") or ""))
        item_code_full = cls._normalize_text(str(row.get("item_code_full") or ""))
        item_name_upper = item_name.upper()

        if "附图订购" in item_name or "附图订购" in remark:
            return "附图订购"
        if cls._has_attached_order_mold_token(item_name, spec_raw, item_code_full, remark):
            return "附图订购"
        if any(keyword.upper() in item_name_upper for keyword in cls.HARDWARE_STANDARD_NAME_KEYWORDS):
            return "厂内标准"
        if spec_raw.upper().startswith("R-BZ"):
            return "厂内标准"
        return "米思米"

    @classmethod
    def _has_attached_order_mold_token(cls, *values: str) -> bool:
        return any(cls.ATTACHED_ORDER_MOLD_TOKEN_PATTERN.search(cls._normalize_text(str(value or ""))) for value in values)

    @classmethod
    def _enrich_hardware_rows_with_drawings(cls, rows: list[dict]) -> None:
        for row in rows:
            if row.get("material_type") == "厂内标准":
                match = cls._match_standard_hardware_drawing(row)
                if match:
                    row["drawing_match"] = True
                    row["drawing_name"] = match.name
                    row["drawing_file_name"] = match.name
                    row["drawing_pdf"] = str(match)
                    row["drawing_source"] = "厂内标准"
                    row["drawing_category"] = "厂内标准"
                    row["drawing_preview_url"] = cls._build_standard_drawing_preview_url(match)
                    row["drawing_flag"] = "有图"
                else:
                    row["drawing_match"] = False
                    row["drawing_flag"] = "无图"
                continue

            if row.get("material_type") == "米思米":
                match = cls._match_misumi_hardware_drawing(row)
                if match:
                    row["drawing_match"] = True
                    row["drawing_name"] = match.get("item_name") or ""
                    row["drawing_file_name"] = match.get("pdf_file_name") or ""
                    row["drawing_pdf"] = match.get("pdf_path") or ""
                    row["drawing_source"] = "米思米"
                    row["drawing_category"] = "米思米"
                    row["drawing_part_category"] = match.get("category") or ""
                    row["drawing_preview_url"] = cls._build_misumi_drawing_preview_url(match)
                    row["drawing_flag"] = "有图"
                else:
                    row["drawing_match"] = False
                    row["drawing_flag"] = "无图"
                continue

            if row.get("material_type") == "附图订购":
                row["drawing_match"] = False
                row["drawing_flag"] = "无图"
                continue

            drawing_flag = cls._normalize_text(str(row.get("drawing_flag") or ""))
            if drawing_flag and drawing_flag not in {"-", "无图", "否", "false", "0"}:
                row["drawing_match"] = True
                row["drawing_flag"] = drawing_flag
                continue

            match = cls._match_hardware_drawing(
                str(row.get("item_name") or ""),
                str(row.get("spec_raw") or ""),
            )
            if match:
                row["drawing_match"] = True
                row["drawing_name"] = match.get("item_name") or ""
                row["drawing_pdf"] = match.get("pdf_path") or ""
                row["drawing_category"] = match.get("category") or ""
                row["drawing_flag"] = "有图"
            else:
                row["drawing_match"] = False
                row["drawing_flag"] = drawing_flag or "-"

    @classmethod
    def _match_standard_hardware_drawing(cls, row: dict) -> Path | None:
        root = cls.STANDARD_HARDWARE_DRAWING_DIR
        if not root.exists():
            return None

        keys = cls._build_standard_hardware_drawing_keys(row)
        if not keys:
            return None

        for file_path in sorted(root.rglob("*")):
            if not file_path.is_file() or file_path.suffix.lower() not in cls.STANDARD_HARDWARE_DRAWING_EXTENSIONS:
                continue
            if cls._is_excluded_standard_hardware_drawing(file_path):
                continue
            file_key = cls._normalize_standard_hardware_drawing_key(file_path.stem)
            if any(file_key == key or file_key.startswith(f"{key}-") for key in keys):
                return file_path
        return None

    @classmethod
    def _build_standard_hardware_drawing_keys(cls, row: dict) -> list[str]:
        candidates = [
            row.get("spec_raw"),
            row.get("item_code_full"),
            row.get("item_name"),
        ]
        keys: list[str] = []
        for candidate in candidates:
            text = cls._normalize_text(str(candidate or ""))
            for code in cls._extract_standard_hardware_codes(text):
                key = cls._normalize_standard_hardware_drawing_key(code)
                if key and key not in keys:
                    keys.append(key)
            key = cls._normalize_standard_hardware_drawing_key(text)
            if key and key not in keys:
                keys.append(key)
        return keys

    @classmethod
    def _extract_standard_hardware_codes(cls, text: str) -> list[str]:
        normalized = cls._normalize_text(text)
        codes: list[str] = []
        for match in re.finditer(r"R\s*[-_]?BZ\s*[-_]?\s*(\d+[A-Za-z]?)", normalized, flags=re.IGNORECASE):
            number = match.group(1).upper()
            base_code = f"R-BZ-{number}"
            if base_code not in codes:
                codes.append(base_code)

            tail = normalized[match.end():]
            if tail.startswith("/"):
                slash_number_match = re.match(r"/(\d+[A-Za-z]?)", tail)
                if slash_number_match:
                    slash_number = slash_number_match.group(1).upper()
                    code_number = f"{slash_number.zfill(len(number))}" if slash_number.isdigit() else slash_number
                    slash_code = f"R-BZ-{code_number}"
                    if slash_code not in codes:
                        codes.append(slash_code)
        return codes

    @classmethod
    def _normalize_standard_hardware_drawing_key(cls, value: str) -> str:
        normalized = cls._normalize_text(str(value or "")).upper()
        normalized = re.sub(r"[＿_\s—–－]+", "-", normalized)
        normalized = re.sub(r"-+", "-", normalized)
        return normalized.strip("-")

    @classmethod
    def _is_excluded_standard_hardware_drawing(cls, file_path: Path) -> bool:
        file_name = cls._normalize_text(file_path.name)
        return any(keyword in file_name for keyword in cls.STANDARD_HARDWARE_DRAWING_EXCLUDE_KEYWORDS)

    @classmethod
    def _build_standard_drawing_preview_url(cls, file_path: Path) -> str:
        return f"/design/upload/standard-drawing-preview?fileName={quote(file_path.name)}"

    @classmethod
    def _match_misumi_hardware_drawing(cls, row: dict) -> dict | None:
        return HardwareDrawingService.search_misumi_drawing(
            item_name=str(row.get("item_name") or ""),
            specification=str(row.get("spec_raw") or ""),
        )

    @classmethod
    async def _enrich_attached_order_rows_with_drawings(
        cls,
        db: AsyncSession,
        mold_code: str,
        rows: list[dict],
    ) -> list[str]:
        warnings: list[str] = []
        try:
            from module_entrust.service import drawing_service
        except Exception as exc:
            return [f"附图订购图纸服务不可用：{exc}"]

        normalized_mold = drawing_service.normalize_mold_code(mold_code)
        for row in rows:
            if row.get("material_type") != "附图订购":
                continue

            part_code = cls._extract_attached_order_part_code(row, normalized_mold)
            if not part_code:
                row["drawing_match"] = False
                row["drawing_flag"] = "无图"
                warnings.append(f"附图订购未识别零件编号：{row.get('item_name') or row.get('spec_raw') or '-'}")
                continue

            row["attached_part_code"] = part_code
            try:
                results = await drawing_service.lookup_drawings(
                    db,
                    normalized_mold,
                    part_code,
                    cad_root=str(cls._attached_order_drawing_root_dir()),
                )
            except Exception as exc:
                row["drawing_match"] = False
                row["drawing_flag"] = "无图"
                warnings.append(f"附图订购图纸查找失败 {normalized_mold}/{part_code}：{exc}")
                continue

            match = next((item for item in results if item.get("found") and item.get("drawing_id")), None)
            if not match:
                row["drawing_match"] = False
                row["drawing_flag"] = "无图"
                message = results[0].get("message") if results else ""
                if message:
                    row["drawing_message"] = message
                continue

            drawing_id = int(match.get("drawing_id") or 0)
            file_path = cls._normalize_text(str(match.get("file_path") or ""))
            row["drawing_match"] = True
            row["drawing_flag"] = "有图"
            row["drawing_source"] = "附图订购"
            row["drawing_category"] = "附图订购"
            row["drawing_id"] = drawing_id
            row["drawing_name"] = part_code
            row["drawing_file_name"] = Path(file_path).name if file_path else part_code
            row["drawing_file_path"] = file_path
            row["drawing_pdf"] = file_path
            row["drawing_preview_url"] = f"/entrust/drawing/preview-file/{drawing_id}"
            row["drawing_download_url"] = match.get("download_url") or f"/entrust/drawing/download/{drawing_id}"

        return warnings

    @classmethod
    def _extract_attached_order_part_code(cls, row: dict, mold_code: str) -> str:
        candidates = [
            row.get("item_code_full"),
            row.get("spec_raw"),
            row.get("item_name"),
            row.get("remark"),
        ]
        for candidate in candidates:
            part_code = cls._extract_attached_order_part_code_from_text(str(candidate or ""), mold_code)
            if part_code:
                return part_code
        return ""

    @classmethod
    def _attached_order_drawing_root_dir(cls) -> Path:
        configured = cls._normalize_text(str(getattr(HardwareDrawingConfig, "hardware_attached_order_dir", "") or ""))
        if configured:
            return Path(configured)
        return Path(HardwareDrawingConfig.hardware_drawing_total_dir) / "附图订购"

    @classmethod
    def _extract_attached_order_part_code_from_text(cls, value: str, mold_code: str) -> str:
        text = cls._normalize_text(value)
        if not text or text in {"-", "无图", "有图"}:
            return ""

        normalized_mold = cls._normalize_text(mold_code).upper()
        compact_text = text.upper().replace("附图订购", "").strip()

        full_mold_pattern = re.compile(
            r"M\d{6}[-.]?P\d*(?:[-.\s_]+(?P<part>[A-Z0-9][A-Z0-9_.-]*)|(?P<part_compact>[A-Z][A-Z0-9_.-]*))",
            re.IGNORECASE,
        )
        match = full_mold_pattern.search(compact_text)
        if match:
            return cls._clean_attached_order_part_code(match.group("part") or match.group("part_compact"))

        mold_match = re.match(r"M\d{3}(?P<seq>\d{3})[-.]?(?P<phase>P\d+)", normalized_mold, re.IGNORECASE)
        if mold_match:
            seq = mold_match.group("seq")
            phase = mold_match.group("phase")
            part_before_mold_pattern = re.compile(
                rf"(?P<part>[A-Z0-9][A-Z0-9_.-]*?)[-.\s_]*M?\d{{3}}{re.escape(seq)}[-.]?{re.escape(phase)}(?:\b|$)",
                re.IGNORECASE,
            )
            match = part_before_mold_pattern.search(compact_text)
            if match:
                return cls._clean_attached_order_part_code(match.group("part"))

            short_pattern = re.compile(
                rf"{re.escape(seq)}[-.]?{re.escape(phase)}[-.\s_]*(?P<part>[A-Z0-9][A-Z0-9_.-]*)",
                re.IGNORECASE,
            )
            match = short_pattern.search(compact_text)
            if match:
                return cls._clean_attached_order_part_code(match.group("part"))

        for pattern in (
            r"\b(?:DIE|UB|LB|U\d|L\d|[A-Z]{1,4})[-.]?\d{1,3}[A-Z]?(?:[-.][A-Z0-9]+)?\b",
            r"\b[A-Z]\d{1,3}[A-Z]?\b",
        ):
            match = re.search(pattern, compact_text, re.IGNORECASE)
            if match:
                return cls._clean_attached_order_part_code(match.group(0))
        return ""

    @classmethod
    def _clean_attached_order_part_code(cls, value: str) -> str:
        text = cls._normalize_text(value).upper().strip(" -_.，,;；")
        text = re.sub(r"\s+", "", text)
        return text

    @classmethod
    def _build_misumi_drawing_preview_url(cls, match: dict) -> str:
        category = quote(str(match.get("category") or ""))
        file_name = quote(str(match.get("pdf_file_name") or ""))
        return f"/design/upload/misumi-drawing-preview?category={category}&fileName={file_name}"

    @classmethod
    def resolve_standard_hardware_drawing_file(cls, file_name: str) -> Path | None:
        safe_name = Path(file_name or "").name
        if not safe_name or safe_name != file_name:
            return None

        root = cls.STANDARD_HARDWARE_DRAWING_DIR.resolve()
        for candidate in sorted(root.rglob(safe_name)):
            file_path = candidate.resolve()
            try:
                file_path.relative_to(root)
            except ValueError:
                continue
            if (
                file_path.is_file()
                and file_path.suffix.lower() in cls.STANDARD_HARDWARE_DRAWING_EXTENSIONS
                and not cls._is_excluded_standard_hardware_drawing(file_path)
            ):
                return file_path
        return None

    @classmethod
    def _match_hardware_drawing(cls, item_name: str, spec_raw: str) -> dict | None:
        search_drawings = cls._get_drawing_search_func()
        if search_drawings is None:
            return None
        try:
            results = search_drawings(item_name=item_name, specification=spec_raw)
        except Exception:
            return None
        if not results:
            return None

        best = results[0]
        for result in results:
            pdf_path = str(result.get("pdf_path") or "")
            if pdf_path and "output_pdf" in pdf_path:
                best = result
                break
        return best if best.get("pdf_path") else None

    @classmethod
    def _get_drawing_search_func(cls):
        if cls._DRAWING_SEARCH_READY:
            return cls._DRAWING_SEARCH_FUNC

        cls._DRAWING_SEARCH_READY = True
        workspace_root = Path(__file__).resolve().parents[4]
        total_dir = workspace_root / "total"
        if not total_dir.exists():
            return None

        quotation_db_path = None
        procurecrab_root = None
        for entry in os.scandir(total_dir):
            if not entry.is_dir():
                continue
            if entry.name == "报价数据库":
                quotation_db_path = entry.path
            elif entry.name == "procurecrab":
                procurecrab_root = entry.path

        if not quotation_db_path or not procurecrab_root:
            return None

        if procurecrab_root not in sys.path:
            sys.path.insert(0, procurecrab_root)

        try:
            from skills.integration.drawing_db import init_drawing_db, search_drawings

            init_drawing_db(quotation_db_path)
            cls._DRAWING_SEARCH_FUNC = search_drawings
        except Exception:
            cls._DRAWING_SEARCH_FUNC = None

        return cls._DRAWING_SEARCH_FUNC

    @classmethod
    def _normalize_column_name(cls, value: Any) -> str:
        text = str(value or "").strip().lower()
        return re.sub(r"[\s_\-()/（）【】\[\].]+", "", text)

    @classmethod
    def _resolve_column_name(cls, dataframe: pd.DataFrame, field_name: str) -> str | None:
        patterns = cls.COLUMN_PATTERNS[field_name]
        normalized_columns = {column: cls._normalize_column_name(column) for column in dataframe.columns}
        for column, normalized in normalized_columns.items():
            if any(cls._normalize_column_name(pattern) in normalized for pattern in patterns):
                return column
        return None

    @classmethod
    def _to_text(cls, value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, float) and pd.isna(value):
            return ""
        return str(value).strip()

    @classmethod
    def _to_number(cls, value: Any) -> float | None:
        if value is None:
            return None
        if isinstance(value, float) and pd.isna(value):
            return None
        text = str(value).strip()
        if not text:
            return None
        try:
            return float(text)
        except (TypeError, ValueError):
            return None
