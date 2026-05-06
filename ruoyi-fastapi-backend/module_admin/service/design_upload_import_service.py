from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.design_upload_session_do import DesignUploadSession
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.service.purchase_request_service import PurchaseRequestService


class DesignUploadImportService:
    @classmethod
    async def _ensure_purchase_request_design_schema(cls, db: AsyncSession) -> None:
        await db.execute(text("ALTER TABLE purchase_request ADD COLUMN IF NOT EXISTS source_system VARCHAR(50)"))
        await db.execute(text("ALTER TABLE purchase_request ADD COLUMN IF NOT EXISTS source_type VARCHAR(50)"))
        await db.execute(text("ALTER TABLE purchase_request ADD COLUMN IF NOT EXISTS change_reason_type VARCHAR(50)"))
        await db.execute(text("ALTER TABLE purchase_request ADD COLUMN IF NOT EXISTS change_reason_sub_type VARCHAR(50)"))
        await db.execute(text("ALTER TABLE purchase_request ADD COLUMN IF NOT EXISTS change_reason_text VARCHAR(500)"))
        await db.execute(text("ALTER TABLE purchase_request ADD COLUMN IF NOT EXISTS urgency_level VARCHAR(20)"))
        await db.execute(text("ALTER TABLE purchase_request ADD COLUMN IF NOT EXISTS source_file_name VARCHAR(255)"))

    @classmethod
    async def _load_session(cls, db: AsyncSession, session_id: int) -> DesignUploadSession:
        session = await db.get(DesignUploadSession, session_id)
        if not session:
            raise ServiceException("设计上传会话不存在")
        return session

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
    ) -> dict:
        await cls._ensure_purchase_request_design_schema(db)
        session = await cls._load_session(db, session_id)
        request_no = await PurchaseRequestService.generate_request_no(db)
        purchase_request = PurchaseRequest(
            request_no=request_no,
            request_type=1,
            title=f"{mold_code or '未识别模号'}设计上传请购",
            status=0,
            applicant_id=user_id,
            applicant_name=user_name,
            source_system="design_upload",
            source_type=sheet_type,
            source_file_name=session.file_name,
            created_at=datetime.now(),
            created_by=user_id,
        )
        db.add(purchase_request)
        await db.flush()
        await cls.create_request_details(db, purchase_request.id, request_no, mold_code, sheet_type, preview_rows, user_id)
        session.status = "imported"
        session.mold_code = mold_code
        await db.commit()
        return {"requestId": purchase_request.id, "requestNo": request_no, "createdMode": "new_request", "message": "导入成功"}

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
        material_category = "五金" if sheet_type == "hardware" else "钢料" if sheet_type == "steel" else "其他"
        for row in preview_rows:
            specification = str(row.get("spec_raw") or row.get("specification") or "").strip() or None
            quantity = row.get("qty", row.get("quantity"))
            material_no = str(row.get("item_code_full") or row.get("materialNo") or "").strip() or None
            material_name = str(row.get("item_name") or row.get("materialName") or "").strip() or None
            remark = str(row.get("remark") or "").strip() or None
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
                weight=row.get("weight"),
                quantity=quantity,
                unit=str(row.get("unit") or "").strip() or None,
                material_category=material_category,
                mold_no=mold_code,
                remark=remark,
                created_at=datetime.now(),
                created_by=user_id,
            )
            db.add(detail)
