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
        if model.original_date and model.new_date:
            model.change_days = (model.new_date - model.original_date).days
        result = await DeliveryChangeDao.add(db, model)
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: DeliveryChangeModel) -> None:
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'change_no', 'contract_no', 'project_name', 'mold_no', 'mold_name'})
        if model.original_date and model.new_date:
            data['change_days'] = (model.new_date - model.original_date).days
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
