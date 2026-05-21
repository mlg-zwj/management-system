from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.design_upload_session_do import DesignUploadSession
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.service.design_upload_parse_service import DesignUploadParseService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService


class DesignUploadImportService:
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
    async def _load_session(cls, db: AsyncSession, session_id: int) -> DesignUploadSession:
        session = await db.get(DesignUploadSession, session_id)
        if not session:
            raise ServiceException("Design upload session not found.")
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
    def _validate_required_density(cls, sheet_type: str, preview_rows: list[dict]) -> None:
        if sheet_type != "steel":
            return
        missing = []
        for row in preview_rows:
            material_mark = str(row.get("material_mark") or "").strip()
            if material_mark and row.get("weight") not in (None, "", 0):
                continue
            if material_mark and material_mark not in missing:
                missing.append(material_mark)
        if missing:
            raise ServiceException(f"未维护密度材质：{', '.join(missing)}，请先在设计管理 > 材质密度维护后再下单")

    @classmethod
    def _build_expected_date(cls, preview_rows: list[dict]) -> datetime:
        total_quantity = sum(float(row.get("qty") or row.get("quantity") or 0) for row in preview_rows)
        return datetime.now() + timedelta(days=3 if total_quantity > 10 else 2)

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
        urgency_level: str = "normal",
        import_mode: str = "new_request",
        has_existing_purchase_context: bool = False,
    ) -> dict:
        session = await cls._load_session(db, session_id)
        if import_mode == "change_submit":
            raise ServiceException("Use /design/upload/change-submit for change-submit imports.")
        if import_mode not in {"new_request", "append_request"}:
            raise ServiceException(f"Unsupported design upload import mode: {import_mode}")
        del has_existing_purchase_context

        duplicate_context = await cls._get_duplicate_upload_context(db, sheet_type, mold_code, preview_rows)
        if duplicate_context.get("isDuplicate"):
            raise ServiceException(f"duplicate upload: {duplicate_context.get('requestNo')}")
        cls._validate_required_density(sheet_type, preview_rows)

        request_no = await PurchaseRequestService.generate_request_no(db)
        source_type = sheet_type if import_mode == "new_request" else f"{sheet_type}:{import_mode}"
        expected_date = cls._build_expected_date(preview_rows)
        purchase_request = PurchaseRequest(
            request_no=request_no,
            request_type=1,
            title=f"{mold_code or 'UNKNOWN-MOLD'} design upload purchase request",
            status=0,
            applicant_id=user_id,
            applicant_name=user_name,
            design_order_type=design_order_type,
            urgency_level=urgency_level,
            expected_date=expected_date,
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
        session.status = "imported"
        session.mold_code = mold_code
        await db.commit()
        return {"requestId": request_id, "requestNo": request_no, "createdMode": import_mode, "message": "Import succeeded"}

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
    ) -> None:
        material_category = cls._resolve_import_material_category(sheet_type)
        procurement_strategy = cls._resolve_import_procurement_strategy(material_category)
        for row in preview_rows:
            specification = str(row.get("spec_raw") or row.get("specification") or "").strip() or None
            quantity = row.get("qty", row.get("quantity"))
            material_no = str(row.get("item_code_full") or row.get("materialNo") or "").strip() or None
            material_name = str(row.get("item_name") or row.get("materialName") or "").strip() or None
            remark = cls._build_detail_remark(row)
            detail = PurchaseRequestDetail(
                request_id=request_id,
                request_no=request_no,
                material_no=material_no,
                material_name=material_name,
                specification=specification,
                material_mark=str(row.get("material_mark") or "").strip() or None,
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
                mold_no=mold_code,
                remark=remark,
                created_at=datetime.now(),
                created_by=user_id,
            )
            db.add(detail)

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
        remark = str(row.get("remark") or "").strip()
        if drawing_flag:
            parts.append(f"图纸:{drawing_flag}")
        if remark:
            parts.append(remark)
        return " | ".join(parts) or None
