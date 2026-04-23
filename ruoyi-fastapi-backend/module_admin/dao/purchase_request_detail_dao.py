from typing import Any

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.vo.purchase_request_detail_vo import PurchaseRequestDetailModel, PurchaseRequestDetailPageQueryModel
from utils.page_util import PageUtil


class PurchaseRequestDetailDao:
    """
    閲囪喘鐢宠鏄庣粏鏁版嵁搴撴搷浣滃眰
    """

    @classmethod
    async def _ensure_stage4_schema(cls, db: AsyncSession) -> None:
        await db.execute(
            text(
                """
                ALTER TABLE purchase_request_detail
                ADD COLUMN IF NOT EXISTS material_category VARCHAR(50)
                """
            )
        )
        await db.execute(
            text(
                """
                ALTER TABLE purchase_request_detail
                ADD COLUMN IF NOT EXISTS procurement_strategy VARCHAR(50)
                """
            )
        )
        await db.execute(
            text(
                """
                ALTER TABLE purchase_request_detail
                ADD COLUMN IF NOT EXISTS supplier_source VARCHAR(50)
                """
            )
        )
        await db.execute(
            text(
                """
                ALTER TABLE purchase_request_detail
                ADD COLUMN IF NOT EXISTS supplier_confirmed_flag SMALLINT DEFAULT 0
                """
            )
        )
        await db.execute(
            text(
                """
                ALTER TABLE purchase_request_detail
                ADD COLUMN IF NOT EXISTS need_supplier_ranking SMALLINT DEFAULT 1
                """
            )
        )
        await db.execute(
            text(
                """
                ALTER TABLE purchase_request_detail
                ADD COLUMN IF NOT EXISTS selection_rule_version VARCHAR(50)
                """
            )
        )
        await db.execute(
            text(
                """
                ALTER TABLE purchase_request_detail
                ADD COLUMN IF NOT EXISTS final_price_source VARCHAR(50)
                """
            )
        )

    @classmethod
    async def get_purchase_request_detail_by_id(cls, db: AsyncSession, purchase_request_detail_id: int) -> PurchaseRequestDetail | None:
        await cls._ensure_stage4_schema(db)
        purchase_request_detail_info = (
            await db.execute(select(PurchaseRequestDetail).where(PurchaseRequestDetail.id == purchase_request_detail_id))
        ).scalars().first()
        return purchase_request_detail_info

    @classmethod
    async def get_purchase_request_detail_by_ids(
        cls, db: AsyncSession, purchase_request_detail_ids: list[int]
    ) -> list[PurchaseRequestDetail]:
        if not purchase_request_detail_ids:
            return []
        await cls._ensure_stage4_schema(db)
        result = await db.execute(
            select(PurchaseRequestDetail).where(PurchaseRequestDetail.id.in_(purchase_request_detail_ids))
        )
        return result.scalars().all()

    @classmethod
    async def get_purchase_request_detail_list_by_request_id(
        cls, db: AsyncSession, request_id: int
    ) -> list[PurchaseRequestDetail]:
        await cls._ensure_stage4_schema(db)
        result = await db.execute(
            select(PurchaseRequestDetail).where(PurchaseRequestDetail.request_id == request_id).order_by(PurchaseRequestDetail.id.asc())
        )
        return result.scalars().all()

    @classmethod
    async def get_purchase_request_detail_list_by_request_ids(
        cls, db: AsyncSession, request_ids: list[int] | set[int]
    ) -> list[PurchaseRequestDetail]:
        normalized_ids = [int(request_id) for request_id in request_ids if request_id is not None]
        if not normalized_ids:
            return []
        await cls._ensure_stage4_schema(db)
        result = await db.execute(
            select(PurchaseRequestDetail)
            .where(PurchaseRequestDetail.request_id.in_(normalized_ids))
            .order_by(PurchaseRequestDetail.request_id.asc(), PurchaseRequestDetail.id.asc())
        )
        return result.scalars().all()

    @classmethod
    async def get_purchase_request_detail_list(
        cls, db: AsyncSession, query_object: PurchaseRequestDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls._ensure_stage4_schema(db)
        query = (
            select(PurchaseRequestDetail)
            .where(
                PurchaseRequestDetail.request_id == query_object.request_id if query_object.request_id is not None else True,
                PurchaseRequestDetail.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
                PurchaseRequestDetail.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                PurchaseRequestDetail.supplier_id == query_object.supplier_id
                if query_object.supplier_id is not None
                else True,
                PurchaseRequestDetail.supplier_name.like(f'%{query_object.supplier_name}%')
                if query_object.supplier_name
                else True,
                PurchaseRequestDetail.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
            )
            .order_by(PurchaseRequestDetail.id.asc())
            .distinct()
        )
        purchase_request_detail_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return purchase_request_detail_list

    @classmethod
    async def add_purchase_request_detail_dao(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel) -> PurchaseRequestDetail:
        await cls._ensure_stage4_schema(db)
        db_purchase_request_detail = PurchaseRequestDetail(
            **purchase_request_detail.model_dump(exclude={'id'}, exclude_none=True)
        )
        db.add(db_purchase_request_detail)
        await db.flush()
        return db_purchase_request_detail

    @classmethod
    async def edit_purchase_request_detail_dao(cls, db: AsyncSession, purchase_request_detail: dict) -> None:
        await cls._ensure_stage4_schema(db)
        await db.execute(
            update(PurchaseRequestDetail).where(PurchaseRequestDetail.id == purchase_request_detail.get('id')).values(**purchase_request_detail)
        )

    @classmethod
    async def delete_purchase_request_detail_dao(cls, db: AsyncSession, purchase_request_detail_ids: list[int]) -> None:
        await cls._ensure_stage4_schema(db)
        await db.execute(delete(PurchaseRequestDetail).where(PurchaseRequestDetail.id.in_(purchase_request_detail_ids)))
