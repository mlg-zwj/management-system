from typing import Any

from sqlalchemy import and_, delete, not_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.material_do import Material
from module_admin.entity.vo.material_inbound_detail_vo import (
    MaterialInboundDetailModel,
    MaterialInboundDetailPageQueryModel,
)
from utils.page_util import PageUtil


class MaterialInboundDetailDao:
    """
    物料入库明细表数据库操作层
    """
    _processor_schema_ready = False

    @staticmethod
    def _detail_column_names() -> set[str]:
        return {column.name for column in MaterialInboundDetail.__table__.columns}

    @classmethod
    async def ensure_processor_schema(cls, db: AsyncSession) -> None:
        if cls._processor_schema_ready:
            return
        statements = [
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS processor_delivery_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS processor_delivery_detail_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS outsource_order_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS outsource_scope VARCHAR(20)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS is_last_operation SMALLINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS process_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS process_name VARCHAR(200)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS operation_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS operation_name VARCHAR(200)",
            "CREATE INDEX IF NOT EXISTS idx_material_inbound_detail_processor_delivery ON material_inbound_detail (processor_delivery_id, processor_delivery_detail_id)",
            "CREATE INDEX IF NOT EXISTS idx_material_inbound_detail_outsource_scope ON material_inbound_detail (outsource_scope)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._processor_schema_ready = True

    @classmethod
    async def get_material_inbound_detail_by_id(cls, db: AsyncSession, material_inbound_detail_id: int) -> MaterialInboundDetail | None:
        await cls.ensure_processor_schema(db)
        material_inbound_detail_info = (
            await db.execute(select(MaterialInboundDetail).where(MaterialInboundDetail.id == material_inbound_detail_id))
        ).scalars().first()
        return material_inbound_detail_info

    @classmethod
    async def get_material_inbound_detail_list_by_inbound_id(
        cls, db: AsyncSession, inbound_id: int
    ) -> list[MaterialInboundDetail]:
        await cls.ensure_processor_schema(db)
        result = await db.execute(
            select(MaterialInboundDetail).where(MaterialInboundDetail.inbound_id == inbound_id).order_by(MaterialInboundDetail.id)
        )
        return result.scalars().all()

    @classmethod
    async def get_material_inbound_detail_list(
        cls, db: AsyncSession, query_object: MaterialInboundDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_processor_schema(db)
        conditions = [
            MaterialInboundDetail.inbound_no.like(f'%{query_object.inbound_no}%') if query_object.inbound_no else True,
            MaterialInboundDetail.inbound_id == query_object.inbound_id if query_object.inbound_id is not None else True,
            MaterialInboundDetail.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
        ]
        query = select(MaterialInboundDetail)
        if query_object.exclude_processor_part_inventory:
            query = query.outerjoin(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
            conditions.append(
                not_(
                    and_(
                        MaterialInbound.inbound_type == 3,
                        MaterialInbound.processor_inbound_target.in_(('finished', 'semi_finished')),
                    )
                )
            )
        if query_object.require_active_material:
            query = query.join(Material, Material.id == MaterialInboundDetail.material_id)
            conditions.append(Material.is_deleted == 0)
        query = (
            query
            .where(*conditions)
            .order_by(MaterialInboundDetail.id.desc())
            .distinct()
        )
        material_inbound_detail_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return material_inbound_detail_list

    @classmethod
    async def add_material_inbound_detail_dao(cls, db: AsyncSession, material_inbound_detail: MaterialInboundDetailModel) -> MaterialInboundDetail:
        await cls.ensure_processor_schema(db)
        allowed_columns = cls._detail_column_names()
        db_material_inbound_detail = MaterialInboundDetail(
            **{
                key: value
                for key, value in material_inbound_detail.model_dump(
                    exclude={'id', 'created_at', 'updated_at'},
                    exclude_none=True,
                ).items()
                if key in allowed_columns
            }
        )
        db.add(db_material_inbound_detail)
        await db.flush()
        return db_material_inbound_detail

    @classmethod
    async def batch_add_material_inbound_detail_dao(cls, db: AsyncSession, detail_list: list[MaterialInboundDetailModel]) -> None:
        await cls.ensure_processor_schema(db)
        allowed_columns = cls._detail_column_names()
        for detail in detail_list:
            db_material_inbound_detail = MaterialInboundDetail(
                **{
                    key: value
                    for key, value in detail.model_dump(
                        exclude={'id', 'created_at', 'updated_at'},
                        exclude_none=True,
                    ).items()
                    if key in allowed_columns
                }
            )
            db.add(db_material_inbound_detail)
        await db.flush()

    @classmethod
    async def edit_material_inbound_detail_dao(cls, db: AsyncSession, material_inbound_detail: dict) -> None:
        await cls.ensure_processor_schema(db)
        await db.execute(
            update(MaterialInboundDetail).where(MaterialInboundDetail.id == material_inbound_detail.get('id')).values(**material_inbound_detail)
        )

    @classmethod
    async def delete_material_inbound_detail_by_inbound_id(cls, db: AsyncSession, inbound_id: int) -> None:
        await cls.ensure_processor_schema(db)
        await db.execute(delete(MaterialInboundDetail).where(MaterialInboundDetail.inbound_id == inbound_id))

    @classmethod
    async def delete_material_inbound_detail_dao(cls, db: AsyncSession, material_inbound_detail_ids: list[int]) -> None:
        await cls.ensure_processor_schema(db)
        await db.execute(delete(MaterialInboundDetail).where(MaterialInboundDetail.id.in_(material_inbound_detail_ids)))
