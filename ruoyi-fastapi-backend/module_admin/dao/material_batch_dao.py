from typing import Any

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.vo.material_batch_vo import MaterialBatchModel, MaterialBatchPageQueryModel
from utils.page_util import PageUtil


class MaterialBatchDao:
    """
    物料批次数据库操作层
    """
    _schema_ready = False

    @staticmethod
    def _batch_column_names() -> set[str]:
        return {column.name for column in MaterialBatch.__table__.columns}

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        statements = [
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS inbound_detail_id BIGINT",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS material_category VARCHAR(50)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS scope_type VARCHAR(30)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS shared_group_code VARCHAR(50)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS board_part_code VARCHAR(100)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS board_part_name VARCHAR(200)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS length NUMERIC(10, 3)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS width NUMERIC(10, 3)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS height NUMERIC(10, 3)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS weight NUMERIC(10, 3)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS assignment_status VARCHAR(50)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS mold_id BIGINT",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS mold_no VARCHAR(50)",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS part_id BIGINT",
            "ALTER TABLE material_batch ADD COLUMN IF NOT EXISTS part_name VARCHAR(100)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @classmethod
    async def get_material_batch_by_id(cls, db: AsyncSession, material_batch_id: int) -> MaterialBatch | None:
        await cls.ensure_schema(db)
        material_batch_info = (
            await db.execute(select(MaterialBatch).where(MaterialBatch.id == material_batch_id))
        ).scalars().first()
        return material_batch_info

    @classmethod
    async def get_material_batch_list_by_ids(cls, db: AsyncSession, material_batch_ids: list[int]) -> list[MaterialBatch]:
        await cls.ensure_schema(db)
        if not material_batch_ids:
            return []
        material_batch_list = (
            await db.execute(select(MaterialBatch).where(MaterialBatch.id.in_(material_batch_ids)))
        ).scalars().all()
        return list(material_batch_list)

    @classmethod
    async def get_material_batch_list(
        cls, db: AsyncSession, query_object: MaterialBatchPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_schema(db)
        query = (
            select(MaterialBatch)
            .where(
                MaterialBatch.batch_no.like(f'%{query_object.batch_no}%') if query_object.batch_no else True,
                MaterialBatch.material_id == query_object.material_id if query_object.material_id is not None else True,
                MaterialBatch.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
                MaterialBatch.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                MaterialBatch.partner_id == query_object.partner_id if query_object.partner_id is not None else True,
                MaterialBatch.status == query_object.status if query_object.status else True,
            )
            .order_by(MaterialBatch.id.desc())
            .distinct()
        )
        material_batch_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return material_batch_list

    @classmethod
    async def add_material_batch_dao(cls, db: AsyncSession, material_batch: MaterialBatchModel) -> MaterialBatch:
        await cls.ensure_schema(db)
        allowed_columns = cls._batch_column_names()
        payload = {
            key: value
            for key, value in material_batch.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True).items()
            if key in allowed_columns
        }
        db_material_batch = MaterialBatch(
            **payload
        )
        db.add(db_material_batch)
        await db.flush()
        return db_material_batch

    @classmethod
    async def edit_material_batch_dao(cls, db: AsyncSession, material_batch: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            update(MaterialBatch).where(MaterialBatch.id == material_batch.get('id')).values(**material_batch)
        )

    @classmethod
    async def delete_material_batch_dao(cls, db: AsyncSession, material_batch_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        await db.execute(delete(MaterialBatch).where(MaterialBatch.id.in_(material_batch_ids)))
