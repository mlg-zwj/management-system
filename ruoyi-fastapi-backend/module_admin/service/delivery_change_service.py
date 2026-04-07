from typing import Any
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.delivery_change_dao import DeliveryChangeDao
from module_admin.service.delay_agreement_service import DelayAgreementService
from module_admin.entity.do.delivery_change_do import DeliveryChange
from module_admin.entity.vo.delivery_change_vo import (
    DeliveryChangeModel,
    DeliveryChangePageQueryModel,
    DeleteDeliveryChangeModel,
    ApproveDeliveryChangeModel,
)


class DeliveryChangeService:
    SCHEDULE_CHANGE_TYPES = {'schedule', 'delay', 'advance', 'customer_request', 'internal'}

    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: DeliveryChangePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await DeliveryChangeDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, change_id: int) -> DeliveryChange | None:
        result = await DeliveryChangeDao.get_by_id(db, change_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: DeliveryChangeModel, user_id: int) -> DeliveryChange:
        date_str = datetime.now().strftime('%Y%m%d')
        seq = await DeliveryChangeDao.get_max_change_no(db, date_str)
        model.change_no = f'DC{date_str}{str(seq + 1).zfill(4)}'
        model.created_by = user_id
        cls._normalize_model(model, is_create=True)
        result = await DeliveryChangeDao.add(db, model)
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: DeliveryChangeModel) -> None:
        cls._normalize_model(model, is_create=False)
        data = model.model_dump(exclude={'created_at', 'updated_at', 'change_no'})
        await DeliveryChangeDao.edit(db, data)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteDeliveryChangeModel) -> None:
        id_list = delete_model.ids.split(',') if delete_model.ids else []
        if id_list:
            await DeliveryChangeDao.delete(db, [int(i) for i in id_list])
            await db.commit()

    @classmethod
    async def approve_services(cls, db: AsyncSession, approve_model: ApproveDeliveryChangeModel, user_id: int) -> None:
        change = await DeliveryChangeDao.get_by_id(db, approve_model.id)
        await DeliveryChangeDao.approve(
            db,
            approve_model.id,
            approve_model.status,
            user_id,
            approve_model.approval_remark
        )
        if change and approve_model.status == 'approved':
            change_model = DeliveryChangeModel.model_validate(change)
            change_model.status = approve_model.status
            change_model.approval_remark = approve_model.approval_remark
            await DelayAgreementService.sync_by_delivery_change_services(
                db, change_model, user_id
            )
        await db.commit()

    @classmethod
    def _normalize_model(cls, model: DeliveryChangeModel, is_create: bool) -> None:
        if model.change_reason and not model.reason:
            model.reason = model.change_reason
        if model.reason and not model.change_reason:
            model.change_reason = model.reason

        if model.impact_desc and not model.impact_assessment:
            model.impact_assessment = model.impact_desc
        if model.impact_assessment and not model.impact_desc:
            model.impact_desc = model.impact_assessment

        if not model.change_category and model.target_type:
            model.change_category = model.target_type

        if model.original_date and model.new_date:
            model.change_days = (model.new_date - model.original_date).days
            if not model.before_content:
                model.before_content = model.original_date.isoformat()
            if not model.after_content:
                model.after_content = model.new_date.isoformat()
            if not model.change_date:
                model.change_date = model.new_date

        if model.change_type == 'amount' and model.change_amount is not None and not model.change_date:
            model.change_date = datetime.now().date()

        if not model.evaluation_status:
            model.evaluation_status = 'pending'
        if not model.sync_status:
            model.sync_status = 'pending'
        if is_create and not model.status:
            model.status = 'pending' if cls._requires_approval(model.change_type) else 'draft'

        cls._sync_legacy_target_fields(model)

    @classmethod
    def _requires_approval(cls, change_type: str | None) -> bool:
        return bool(change_type and change_type in cls.SCHEDULE_CHANGE_TYPES)

    @classmethod
    def _sync_legacy_target_fields(cls, model: DeliveryChangeModel) -> None:
        model.contract_id = None
        model.contract_no = None
        model.project_id = None
        model.project_no = None
        model.project_name = None
        model.mold_id = None
        model.mold_no = None
        model.mold_name = None

        if model.target_type == 'contract':
            model.contract_id = model.target_id
            model.contract_no = model.target_no
        elif model.target_type == 'project':
            model.project_id = model.target_id
            model.project_no = model.target_no
            model.project_name = model.target_name
        elif model.target_type == 'mold':
            model.mold_id = model.target_id
            model.mold_no = model.target_no
            model.mold_name = model.target_name
