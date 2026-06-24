from datetime import datetime, timedelta
import re

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.design_upload_session_do import DesignUploadSession
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.service.design_upload_parse_service import DesignUploadParseService
from module_admin.service.design_upload_validation_service import DesignUploadValidationService
from module_admin.service.material_service import MaterialService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from module_admin.service.workflow_service import WorkflowService
from module_admin.entity.vo.workflow_vo import StartProcessModel


class DesignUploadImportService:
    REPAIR_AND_OTHER_ORDER_TYPE = "repair_other"
    DESIGN_NEW_MODEL_PROCESS_CODE = "design_new_model_approval"
    DESIGN_MODIFY_MODEL_PROCESS_CODE = "design_modify_model_approval"
    LEGACY_REPAIR_AND_OTHER_TYPES = {
        "customer_change",
        "process_abnormal",
        "process_improve",
        "repair",
        "repair_other",
        "other",
    }

    @classmethod
    def _resolve_import_material_category(cls, sheet_type: str) -> str:
        if sheet_type == "steel":
            return PurchaseRequestDetailService._normalize_material_category("钢料")
        if sheet_type == "hardware":
            return PurchaseRequestDetailService._normalize_material_category("五金")
        return PurchaseRequestDetailService._normalize_material_category("其他")

    @classmethod
    def _resolve_import_procurement_strategy(cls, material_category: str) -> str | None:
        return PurchaseRequestDetailService._normalize_procurement_strategy(material_category)

    @classmethod
    def build_import_material_identity(cls, mold_code: str | None, sheet_type: str, row: dict) -> dict:
        material_token = str(row.get("material_mark") or row.get("materialNo") or row.get("item_name") or "").strip()
        board_part_code = str(row.get("item_code_full") or row.get("materialNo") or "").strip()
        specification = str(row.get("spec_raw") or row.get("specification") or "").strip()
        scope_type = "part" if sheet_type == "steel" else sheet_type
        identity_key = MaterialService.build_inventory_identity_key(
            mold_no=mold_code,
            board_part_code=board_part_code,
            material_token=material_token,
            scope_type=scope_type,
            shared_group_code=row.get("shared_group_code") or row.get("sharedGroupCode"),
            length=row.get("length"),
            width=row.get("width"),
            height=row.get("height"),
            specification=specification,
        )
        return {
            "board_part_code": board_part_code,
            "material_token": material_token,
            "specification": specification,
            "scope_type": scope_type,
            "shared_group_code": row.get("shared_group_code") or row.get("sharedGroupCode"),
            "inventory_identity_key": identity_key,
        }

    @classmethod
    async def _load_session(cls, db: AsyncSession, session_id: int) -> DesignUploadSession:
        session = await db.get(DesignUploadSession, session_id)
        if not session:
            raise ServiceException(message="Design upload session not found.")
        return session

    @classmethod
    async def _get_duplicate_upload_context(
        cls,
        db: AsyncSession,
        sheet_type: str,
        mold_code: str | None,
        preview_rows: list[dict],
    ) -> dict:
        return await DesignUploadParseService._get_duplicate_upload_context(db, sheet_type, mold_code, preview_rows)

    @classmethod
    async def _prepare_preview_rows_for_import(
        cls,
        db: AsyncSession,
        sheet_type: str,
        preview_rows: list[dict],
    ) -> list[dict]:
        if sheet_type != "steel":
            return preview_rows

        prepared_rows = [dict(row) for row in preview_rows]
        needs_density = False
        for row in prepared_rows:
            material_mark = DesignUploadParseService._clean_material_mark(str(row.get("material_mark") or ""))
            if material_mark:
                row["material_mark"] = material_mark
            spec_raw = DesignUploadParseService._normalize_text(str(row.get("spec_raw") or row.get("specification") or ""))
            if spec_raw:
                row["spec_raw"] = re.sub(r"\s*[xX脳]\s*", "*", spec_raw)
            if not str(row.get("material_type") or "").strip():
                row["material_type"] = DesignUploadParseService._detect_steel_material_type(str(row.get("spec_raw") or ""))
            if material_mark and row.get("weight") in (None, "", 0):
                needs_density = True

        if not needs_density:
            return prepared_rows

        density_map = await DesignUploadParseService._load_steel_density_map(db)
        for row in prepared_rows:
            material_mark = str(row.get("material_mark") or "")
            if not material_mark or row.get("weight") not in (None, "", 0):
                continue
            density = DesignUploadParseService._match_density(material_mark, density_map)
            if density is None:
                continue
            weight = DesignUploadParseService._calculate_steel_weight_kg(
                material_mark,
                str(row.get("spec_raw") or row.get("specification") or ""),
                row.get("qty", row.get("quantity")),
                density=density,
            )
            if weight is None:
                row["_weight_error"] = "invalid_spec"
                continue
            row["weight"] = weight
        return prepared_rows

    @classmethod
    def _validate_required_density(cls, sheet_type: str, preview_rows: list[dict]) -> None:
        if sheet_type != "steel":
            return
        missing = []
        invalid_specs = []
        for row in preview_rows:
            material_mark = DesignUploadParseService._clean_material_mark(str(row.get("material_mark") or ""))
            if material_mark and row.get("weight") not in (None, "", 0):
                continue
            if material_mark and row.get("_weight_error") == "invalid_spec":
                item_code = str(row.get("item_code_full") or row.get("materialNo") or "").strip()
                spec_raw = str(row.get("spec_raw") or row.get("specification") or "").strip()
                invalid_specs.append(f"{item_code or material_mark} {spec_raw}".strip())
                continue
            if material_mark and material_mark not in missing:
                missing.append(material_mark)
        if invalid_specs:
            raise ServiceException(
                message=f"规格格式异常：{'; '.join(invalid_specs)}，请检查长宽厚标识，例如 100L*50W*10T"
            )
        if missing:
            raise ServiceException(message=f"未维护密度材质：{', '.join(missing)}，请先在设计管理 > 材质密度维护后再下单")

    @classmethod
    def _validate_preview_rows_for_import(
        cls,
        sheet_type: str,
        mold_code: str | None,
        preview_rows: list[dict],
    ) -> None:
        result = DesignUploadValidationService.validate_preview_rows(preview_rows, mold_code, sheet_type)
        errors = result.get("errors") or []
        if errors:
            raise ServiceException(message="；".join(str(item) for item in errors))

    @classmethod
    def _build_expected_date(
        cls,
        preview_rows: list[dict],
        sheet_type: str = "steel",
        design_order_type: str = "new_model",
        design_order_sub_type: str | None = None,
    ) -> datetime | None:
        line_count = len(preview_rows or [])
        days = DesignUploadParseService.calculate_default_expected_days(
            sheet_type,
            design_order_type,
            design_order_sub_type,
            line_count,
        )
        if days is None:
            return None
        return datetime.now() + timedelta(days=days)

    @classmethod
    def _resolve_expected_date(
        cls,
        preview_rows: list[dict],
        expected_date: str | datetime | None = None,
        sheet_type: str = "steel",
        design_order_type: str = "new_model",
        design_order_sub_type: str | None = None,
    ) -> datetime | None:
        if isinstance(expected_date, datetime):
            return expected_date
        normalized = str(expected_date or "").strip()
        if normalized:
            for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
                try:
                    return datetime.strptime(normalized, fmt)
                except ValueError:
                    continue
            raise ServiceException(message="交期格式异常，请使用 YYYY-MM-DD")
        return cls._build_expected_date(preview_rows, sheet_type, design_order_type, design_order_sub_type)

    @classmethod
    def _normalize_design_order_type(cls, value: str | None) -> str:
        normalized = str(value or "new_model").strip()
        if normalized == "new_model":
            return "new_model"
        if normalized in cls.LEGACY_REPAIR_AND_OTHER_TYPES:
            return cls.REPAIR_AND_OTHER_ORDER_TYPE
        return cls.REPAIR_AND_OTHER_ORDER_TYPE

    @classmethod
    def _resolve_design_approval_process_code(cls, value: str | None) -> str:
        normalized = str(value or "new_model").strip()
        if normalized == "new_model":
            return cls.DESIGN_NEW_MODEL_PROCESS_CODE
        return cls.DESIGN_MODIFY_MODEL_PROCESS_CODE

    @classmethod
    async def confirm_import_services(
        cls,
        db: AsyncSession,
        session_id: int,
        mold_code: str | None,
        sheet_type: str,
        preview_rows: list[dict],
        user_id: int,
        user_name: str,
        design_order_type: str = "new_model",
        design_order_sub_type: str | None = None,
        urgency_level: str = "normal",
        expected_date: str | datetime | None = None,
        import_mode: str = "new_request",
        has_existing_purchase_context: bool = False,
        approver_overrides: list | None = None,
    ) -> dict:
        session = await cls._load_session(db, session_id)
        if import_mode == "change_submit":
            raise ServiceException(message="Use /design/upload/change-submit for change-submit imports.")
        if import_mode not in {"new_request", "append_request"}:
            raise ServiceException(message=f"Unsupported design upload import mode: {import_mode}")
        del has_existing_purchase_context

        duplicate_context = await cls._get_duplicate_upload_context(db, sheet_type, mold_code, preview_rows)
        if duplicate_context.get("isDuplicate"):
            raise ServiceException(message=f"duplicate upload: {duplicate_context.get('requestNo')}")
        preview_rows = await cls._prepare_preview_rows_for_import(db, sheet_type, preview_rows)
        cls._validate_required_density(sheet_type, preview_rows)
        cls._validate_preview_rows_for_import(sheet_type, mold_code, preview_rows)

        request_no = await PurchaseRequestService.generate_request_no(db)
        source_type = sheet_type if import_mode == "new_request" else f"{sheet_type}:{import_mode}"
        raw_design_order_type = str(design_order_type or "new_model").strip()
        normalized_design_order_type = cls._normalize_design_order_type(raw_design_order_type)
        normalized_design_order_sub_type = str(design_order_sub_type or "").strip() or None
        resolved_expected_date = cls._resolve_expected_date(
            preview_rows,
            expected_date,
            sheet_type,
            raw_design_order_type,
            normalized_design_order_sub_type,
        )
        process_code = cls._resolve_design_approval_process_code(raw_design_order_type)
        process_name = "设计新模审批" if process_code == cls.DESIGN_NEW_MODEL_PROCESS_CODE else "设计修改模审批"
        is_legacy_process_abnormal = raw_design_order_type == "process_abnormal"
        design_pending_snapshot = UnifiedProcurementFlowService._build_snapshot({"upload_import"}, "approval_confirm")
        purchase_request = PurchaseRequest(
            request_no=request_no,
            request_type=1,
            title=f"{mold_code or 'UNKNOWN-MOLD'} 设计上传采购申请",
            status=0,
            applicant_id=user_id,
            applicant_name=user_name,
            design_order_type=normalized_design_order_type,
            change_reason_type="PROCESS_ABNORMAL" if is_legacy_process_abnormal else None,
            change_reason_sub_type=normalized_design_order_sub_type if is_legacy_process_abnormal else None,
            urgency_level=urgency_level,
            expected_date=resolved_expected_date,
            approval_status="design_pending",
            current_stage_code="approval_confirm",
            stage_snapshot=design_pending_snapshot,
            source_system="design_upload",
            source_type=source_type,
            source_file_name=session.file_name,
            tech_requirements=cls._extract_request_tech_requirements(preview_rows),
            remark=f"design_upload_import_mode={import_mode}" if import_mode != "new_request" else None,
            created_at=datetime.now(),
            created_by=user_id,
        )
        db.add(purchase_request)
        await db.flush()
        request_id = int(purchase_request.id or 0)
        await cls.create_request_details(db, request_id, request_no, mold_code, sheet_type, preview_rows, user_id)
        workflow_instance = await WorkflowService.start_process_services(
            db,
            StartProcessModel(
                process_code=process_code,
                business_type="design_order",
                business_id=request_id,
                business_no=request_no,
                title=f"{mold_code or 'UNKNOWN-MOLD'} {process_name}",
                approver_overrides=approver_overrides or [],
                payload={"submitLabel": "设计上传提交"},
            ),
            user_id,
            user_name,
        )
        purchase_request.workflow_instance_id = workflow_instance.id
        session.status = "imported"
        session.mold_code = mold_code
        await db.commit()
        return {
            "requestId": request_id,
            "requestNo": request_no,
            "createdMode": import_mode,
            "processName": process_name,
            "currentNodeName": workflow_instance.current_node_name,
            "message": f"已提交{process_name}",
        }

    @classmethod
    async def create_request_details(
        cls,
        db: AsyncSession,
        request_id: int | None,
        request_no: str,
        mold_code: str | None,
        sheet_type: str,
        preview_rows: list[dict],
        user_id: int,
    ) -> list[PurchaseRequestDetail]:
        material_category = cls._resolve_import_material_category(sheet_type)
        procurement_strategy = cls._resolve_import_procurement_strategy(material_category)
        mold = await MoldDao.get_mold_by_mold_no(db, str(mold_code or "").strip())
        mold_id = int(mold.id) if mold and getattr(mold, "id", None) is not None else None
        part_cache: dict[str, int | None] = {}
        details: list[PurchaseRequestDetail] = []
        for row in preview_rows:
            identity = cls.build_import_material_identity(mold_code, sheet_type, row)
            specification = str(row.get("spec_raw") or row.get("specification") or "").strip() or None
            quantity = row.get("qty", row.get("quantity"))
            material_no = str(row.get("item_code_full") or row.get("materialNo") or "").strip() or None
            material_name = str(row.get("item_name") or row.get("materialName") or "").strip() or None
            material_mark = DesignUploadParseService._clean_material_mark(str(row.get("material_mark") or "")) or None
            remark = cls._build_detail_remark(row)
            part_id = await cls._resolve_import_part_id(db, mold_id, identity["board_part_code"], part_cache)
            detail = PurchaseRequestDetail(
                request_id=request_id,
                request_no=request_no,
                material_id=None,
                scope_type=identity["scope_type"],
                shared_group_code=identity["shared_group_code"],
                board_part_code=identity["board_part_code"],
                length=row.get("length"),
                width=row.get("width"),
                height=row.get("height"),
                material_no=material_no,
                material_name=material_name,
                board_part_name=material_name,
                part_name=material_name,
                specification=specification,
                material_mark=material_mark,
                material_type=str(row.get("material_type") or "").strip() or None,
                brand=str(row.get("brand") or "").strip() or None,
                post_treatment=str(row.get("post_treatment") or "").strip() or None,
                milling_surface=str(row.get("milling_surface") or "").strip() or None,
                grinding=str(row.get("grinding") or "").strip() or None,
                chamfer_c=str(row.get("chamfer_c") or "").strip() or None,
                angle_degree=str(row.get("angle_degree") or "").strip() or None,
                deep_cooling=str(row.get("deep_cooling") or "").strip() or None,
                weight=row.get("weight"),
                quantity=quantity,
                unit=str(row.get("unit") or "").strip() or None,
                material_category=material_category,
                procurement_strategy=procurement_strategy,
                mold_id=mold_id,
                mold_no=mold_code,
                part_id=part_id,
                remark=remark,
                created_at=datetime.now(),
                created_by=user_id,
            )
            db.add(detail)
            details.append(detail)
        await db.flush()
        return details

    @classmethod
    async def _resolve_import_part_id(
        cls,
        db: AsyncSession,
        mold_id: int | None,
        board_part_code: str | None,
        cache: dict[str, int | None],
    ) -> int | None:
        normalized_code = str(board_part_code or "").strip()
        if not normalized_code or mold_id is None:
            return None
        cache_key = f"{mold_id or '-'}|{normalized_code}"
        if cache_key in cache:
            return cache[cache_key]
        part = await PartDao.get_part_by_mold_and_part_no(db, mold_id, normalized_code)
        part_id = int(part.id) if part and getattr(part, "id", None) is not None else None
        cache[cache_key] = part_id
        return part_id

    @classmethod
    def _extract_request_tech_requirements(cls, preview_rows: list[dict]) -> dict | None:
        for row in preview_rows:
            tech_requirements = row.get("tech_requirements") or row.get("techRequirements")
            if isinstance(tech_requirements, dict) and tech_requirements:
                return tech_requirements
        return None

    @classmethod
    def _build_detail_remark(cls, row: dict) -> str | None:
        parts: list[str] = []
        drawing_flag = str(
            row.get("drawing_flag") or row.get("drawingFlag") or row.get("drawing_no") or row.get("drawingNo") or ""
        ).strip()
        drawing_preview_url = str(row.get("drawing_preview_url") or row.get("drawingPreviewUrl") or "").strip()
        drawing_download_url = str(row.get("drawing_download_url") or row.get("drawingDownloadUrl") or "").strip()
        drawing_file_name = str(row.get("drawing_file_name") or row.get("drawingFileName") or "").strip()
        remark = str(row.get("remark") or "").strip()
        if drawing_flag:
            parts.append(f"图纸:{drawing_flag}")
        if drawing_preview_url:
            parts.append(f"图纸预览:{drawing_preview_url}")
        if drawing_download_url:
            parts.append(f"图纸下载:{drawing_download_url}")
        if drawing_file_name:
            parts.append(f"图纸文件:{drawing_file_name}")
        if remark:
            parts.append(remark)
        return " | ".join(parts) or None
