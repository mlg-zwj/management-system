from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.service.design_upload_import_service import DesignUploadImportService
from module_admin.service.purchase_request_service import PurchaseRequestService


class DesignChangeSubmitService:
    @classmethod
    async def _load_session(cls, db: AsyncSession, session_id: int):
        return await DesignUploadImportService._load_session(db, session_id)

    @classmethod
    async def submit_change_services(
        cls,
        db: AsyncSession,
        session_id: int,
        mold_code: str | None,
        sheet_type: str,
        change_type: str,
        change_sub_type: str | None,
        reason: str,
        urgency: str,
        preview_rows: list[dict],
        user_id: int,
        user_name: str,
    ) -> dict:
        session = await cls._load_session(db, session_id)
        request_no = await PurchaseRequestService.generate_request_no(db)
        purchase_request = PurchaseRequest(
            request_no=request_no,
            request_type=2,
            title=f"{mold_code or 'UNKNOWN-MOLD'} design change purchase request",
            status=0,
            applicant_id=user_id,
            applicant_name=user_name,
            source_system="design_upload",
            source_type=f"{sheet_type}:change_submit",
            source_file_name=session.file_name,
            change_reason_type=change_type,
            change_reason_sub_type=change_sub_type,
            change_reason_text=reason,
            urgency_level=urgency,
            abnormal_flag=True,
            abnormal_reason=change_type,
            abnormal_note=f"阶段4旁路补采：{reason}".strip(),
            tech_requirements=DesignUploadImportService._extract_request_tech_requirements(preview_rows),
            created_at=datetime.now(),
            created_by=user_id,
        )
        db.add(purchase_request)
        await db.flush()
        request_id = int(purchase_request.id or 0)
        await DesignUploadImportService.create_request_details(
            db,
            request_id,
            request_no,
            mold_code,
            sheet_type,
            preview_rows,
            user_id,
        )
        session.status = "change_submitted"
        session.mold_code = mold_code
        await db.commit()
        return {"requestId": request_id, "requestNo": request_no, "status": "change_submitted", "message": "Change submit succeeded"}
