from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.purchase_request_vo import (
    PurchaseRequestModel,
    PurchaseRequestPageQueryModel,
    DeletePurchaseRequestModel,
)
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService


class PurchaseRequestService:
    """
    采购申请单服务层
    """

    @classmethod
    async def get_purchase_request_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestModel]:
        purchase_request_list_result = await PurchaseRequestDao.get_purchase_request_list(db, query_object, is_page)
        return purchase_request_list_result

    @classmethod
    async def add_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> int:
        if not purchase_request.request_no:
            purchase_request.request_no = await cls.generate_request_no(db)
        if purchase_request.status is None:
            purchase_request.status = 0
        db_purchase_request = await PurchaseRequestDao.add_purchase_request_dao(db, purchase_request)
        purchase_request_id = db_purchase_request.id
        await db.commit()
        return purchase_request_id

    @classmethod
    async def generate_request_no(cls, db: AsyncSession) -> str:
        prefix = datetime.now().strftime('PR%Y%m%d%H%M%S')
        result = await db.execute(
            select(PurchaseRequest.request_no)
            .where(PurchaseRequest.request_no.like(f'{prefix}%'))
            .order_by(PurchaseRequest.request_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if not last_no:
            return prefix

        suffix = last_no.replace(prefix, '', 1)
        if suffix.isdigit():
            return f'{prefix}{int(suffix) + 1:02d}'
        return f'{prefix}01'

    @classmethod
    async def edit_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> None:
        purchase_request_dict = purchase_request.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PurchaseRequestDao.edit_purchase_request_dao(db, purchase_request_dict)
        await db.commit()

    @classmethod
    async def delete_purchase_request_services(cls, db: AsyncSession, delete_purchase_request: DeletePurchaseRequestModel) -> None:
        purchase_request_id_list = delete_purchase_request.ids.split(',') if delete_purchase_request.ids else []
        if purchase_request_id_list:
            request_ids = [int(purchase_request_id) for purchase_request_id in purchase_request_id_list]
            detail_ids: list[int] = []
            bom_ids: set[int] = set()
            for request_id in request_ids:
                detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
                detail_ids.extend([detail.id for detail in detail_list if detail.id is not None])
                bom_ids.update(int(detail.bom_id) for detail in detail_list if detail.bom_id is not None)
            await PurchaseRequestDetailService.assert_no_related_order_details(db, detail_ids)
            if detail_ids:
                await PurchaseRequestDetailDao.delete_purchase_request_detail_dao(db, detail_ids)
            await PurchaseRequestDao.delete_purchase_request_dao(db, request_ids)
            await PurchaseRequestDetailService._sync_bom_purchase_state(db, bom_ids)
            await db.commit()

    @classmethod
    async def get_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_id: int) -> PurchaseRequest | None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        return purchase_request

    @classmethod
    async def approve_purchase_request_services(
        cls, db: AsyncSession, purchase_request_id: int, approval_id: int, approval_name: str
    ) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        if purchase_request.status != 0:
            raise ValueError('只有待审批状态的采购申请才能审批')
        update_dict = {
            'id': purchase_request_id,
            'status': 1,
            'approval_id': approval_id,
            'approval_name': approval_name,
            'approval_time': datetime.now()
        }
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_dict)
        await db.commit()

    @classmethod
    async def cancel_purchase_request_services(cls, db: AsyncSession, purchase_request_id: int) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        if purchase_request.status not in [0, 1]:
            raise ValueError('只有待审批或已审批状态的采购申请才能取消')
        update_dict = {
            'id': purchase_request_id,
            'status': 4
        }
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_dict)
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, purchase_request_id)
        bom_ids = {int(detail.bom_id) for detail in detail_list if detail.bom_id is not None}
        await PurchaseRequestDetailService._sync_bom_purchase_state(db, bom_ids)
        await db.commit()

    @classmethod
    async def sync_status_by_detail_services(cls, db: AsyncSession, purchase_request_ids: set[int] | list[int]) -> None:
        request_ids = {int(request_id) for request_id in purchase_request_ids if request_id is not None}
        for request_id in request_ids:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                continue

            current_status = int(purchase_request.status or 0)
            if current_status in (0, 4):
                continue

            detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
            if not detail_list:
                next_status = 1
            else:
                detail_statuses = [int(detail.status or 0) for detail in detail_list]
                if detail_statuses and all(status >= 4 for status in detail_statuses):
                    next_status = 3
                elif any(status > 0 for status in detail_statuses):
                    next_status = 2
                else:
                    next_status = 1

            if current_status != next_status:
                await PurchaseRequestDao.edit_purchase_request_dao(
                    db,
                    {
                        'id': request_id,
                        'status': next_status
                    }
                )

    @classmethod
    async def mark_as_ordered_services(cls, db: AsyncSession, purchase_request_id: int) -> None:
        await cls.sync_status_by_detail_services(db, {purchase_request_id})
        await db.commit()
