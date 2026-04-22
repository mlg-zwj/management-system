from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.vo.purchase_request_vo import PurchaseRequestModel, PurchaseRequestPageQueryModel
from utils.page_util import PageUtil


class PurchaseRequestDao:
    """
    采购申请数据库操作层
    """

    @classmethod
    async def get_purchase_request_by_id(cls, db: AsyncSession, purchase_request_id: int) -> PurchaseRequest | None:
        purchase_request_info = (
            await db.execute(select(PurchaseRequest).where(PurchaseRequest.id == purchase_request_id))
        ).scalars().first()
        return purchase_request_info

    @classmethod
    async def get_purchase_request_list(
        cls, db: AsyncSession, query_object: PurchaseRequestPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        request_types: set[int] = set()
        if query_object.request_type is not None:
            request_types.add(int(query_object.request_type))
        if query_object.request_type_list:
            for value in str(query_object.request_type_list).split(','):
                value = value.strip()
                if not value:
                    continue
                try:
                    request_types.add(int(value))
                except ValueError:
                    continue

        detail_subquery = (
            select(
                PurchaseRequestDetail.request_id,
                func.max(PurchaseRequestDetail.mold_no).label('mold_no'),
            )
            .group_by(PurchaseRequestDetail.request_id)
            .subquery()
        )
        query = (
            select(
                PurchaseRequest.id,
                PurchaseRequest.request_no,
                PurchaseRequest.request_type,
                PurchaseRequest.title,
                detail_subquery.c.mold_no.label('mold_no'),
                PurchaseRequest.total_amount,
                PurchaseRequest.status,
                PurchaseRequest.applicant_id,
                PurchaseRequest.applicant_name,
                PurchaseRequest.department,
                PurchaseRequest.expected_date,
                PurchaseRequest.approval_id,
                PurchaseRequest.approval_name,
                PurchaseRequest.approval_time,
                PurchaseRequest.remark,
                PurchaseRequest.created_at,
                PurchaseRequest.updated_at,
                PurchaseRequest.is_deleted,
                PurchaseRequest.created_by,
                PurchaseRequest.updated_by,
            )
            .outerjoin(detail_subquery, PurchaseRequest.id == detail_subquery.c.request_id)
            .where(
                PurchaseRequest.request_no.like(f'%{query_object.request_no}%') if query_object.request_no else True,
                PurchaseRequest.title.like(f'%{query_object.title}%') if query_object.title else True,
                PurchaseRequest.status == query_object.status if query_object.status is not None else True,
                PurchaseRequest.request_type.in_(sorted(request_types)) if request_types else True,
                PurchaseRequest.applicant_id == query_object.applicant_id if query_object.applicant_id is not None else True,
                PurchaseRequest.is_deleted == 0,
            )
            .order_by(PurchaseRequest.id.desc())
            .distinct()
        )
        purchase_request_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return purchase_request_list

    @classmethod
    async def add_purchase_request_dao(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> PurchaseRequest:
        db_purchase_request = PurchaseRequest(
            **purchase_request.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_purchase_request)
        await db.flush()
        return db_purchase_request

    @classmethod
    async def edit_purchase_request_dao(cls, db: AsyncSession, purchase_request: dict) -> None:
        await db.execute(
            update(PurchaseRequest).where(PurchaseRequest.id == purchase_request.get('id')).values(**purchase_request)
        )

    @classmethod
    async def delete_purchase_request_dao(cls, db: AsyncSession, purchase_request_ids: list[int]) -> None:
        await db.execute(delete(PurchaseRequest).where(PurchaseRequest.id.in_(purchase_request_ids)))
