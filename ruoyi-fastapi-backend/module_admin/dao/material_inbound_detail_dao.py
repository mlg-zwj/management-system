from typing import Any

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.vo.material_inbound_detail_vo import (
    MaterialInboundDetailModel,
    MaterialInboundDetailPageQueryModel,
)
from utils.page_util import PageUtil


class MaterialInboundDetailDao:
    """
    物料入库明细表数据库操作层
    """
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        statements = [
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS supplier_delivery_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS supplier_delivery_detail_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS material_category VARCHAR(50)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS scope_type VARCHAR(30)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS shared_group_code VARCHAR(50)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS board_part_code VARCHAR(100)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS board_part_name VARCHAR(200)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS length NUMERIC(10, 3)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS width NUMERIC(10, 3)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS height NUMERIC(10, 3)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS weight NUMERIC(10, 3)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS assignment_status VARCHAR(50)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @classmethod
    async def get_material_inbound_detail_by_id(cls, db: AsyncSession, material_inbound_detail_id: int) -> MaterialInboundDetail | None:
        await cls.ensure_schema(db)
        material_inbound_detail_info = (
            await db.execute(select(MaterialInboundDetail).where(MaterialInboundDetail.id == material_inbound_detail_id))
        ).scalars().first()
        return material_inbound_detail_info

    @classmethod
    async def get_material_inbound_detail_list_by_inbound_id(
        cls, db: AsyncSession, inbound_id: int
    ) -> list[MaterialInboundDetail]:
        await cls.ensure_schema(db)
        result = await db.execute(
            select(MaterialInboundDetail).where(MaterialInboundDetail.inbound_id == inbound_id).order_by(MaterialInboundDetail.id)
        )
        return result.scalars().all()

    @classmethod
    async def get_material_inbound_detail_list(
        cls, db: AsyncSession, query_object: MaterialInboundDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_schema(db)
        query = (
            select(MaterialInboundDetail)
            .where(
                MaterialInboundDetail.inbound_no.like(f'%{query_object.inbound_no}%') if query_object.inbound_no else True,
                MaterialInboundDetail.inbound_id == query_object.inbound_id if query_object.inbound_id is not None else True,
                MaterialInboundDetail.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
            )
            .order_by(MaterialInboundDetail.id.desc())
            .distinct()
        )
        material_inbound_detail_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return material_inbound_detail_list

    @classmethod
    async def add_material_inbound_detail_dao(cls, db: AsyncSession, material_inbound_detail: MaterialInboundDetailModel) -> MaterialInboundDetail:
        await cls.ensure_schema(db)
        db_material_inbound_detail = MaterialInboundDetail(
            **material_inbound_detail.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_material_inbound_detail)
        await db.flush()
        return db_material_inbound_detail

    @classmethod
    async def batch_add_material_inbound_detail_dao(cls, db: AsyncSession, detail_list: list[MaterialInboundDetailModel]) -> None:
        await cls.ensure_schema(db)
        for detail in detail_list:
            db_material_inbound_detail = MaterialInboundDetail(
                **detail.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
            )
            db.add(db_material_inbound_detail)
        await db.flush()

    @classmethod
    async def edit_material_inbound_detail_dao(cls, db: AsyncSession, material_inbound_detail: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            update(MaterialInboundDetail).where(MaterialInboundDetail.id == material_inbound_detail.get('id')).values(**material_inbound_detail)
        )

    @classmethod
    async def delete_material_inbound_detail_by_inbound_id(cls, db: AsyncSession, inbound_id: int) -> None:
        await cls.ensure_schema(db)
        await db.execute(delete(MaterialInboundDetail).where(MaterialInboundDetail.inbound_id == inbound_id))

    @classmethod
    async def delete_material_inbound_detail_dao(cls, db: AsyncSession, material_inbound_detail_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        await db.execute(delete(MaterialInboundDetail).where(MaterialInboundDetail.id.in_(material_inbound_detail_ids)))
