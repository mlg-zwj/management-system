from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.vo.material_batch_vo import MaterialBatchModel, MaterialBatchPageQueryModel
from utils.page_util import PageUtil


class MaterialBatchDao:
    """
    物料批次数据库操作层
    """
    @staticmethod
    def _batch_column_names() -> set[str]:
        return {column.name for column in MaterialBatch.__table__.columns}

    @classmethod
    async def get_material_batch_by_id(cls, db: AsyncSession, material_batch_id: int) -> MaterialBatch | None:
        material_batch_info = (
            await db.execute(select(MaterialBatch).where(MaterialBatch.id == material_batch_id))
        ).scalars().first()
        return material_batch_info

    @classmethod
    async def get_material_batch_by_id_for_update(cls, db: AsyncSession, material_batch_id: int) -> MaterialBatch | None:
        material_batch_info = (
            await db.execute(select(MaterialBatch).where(MaterialBatch.id == material_batch_id).with_for_update())
        ).scalars().first()
        return material_batch_info

    @classmethod
    async def get_material_batch_list_by_ids(cls, db: AsyncSession, material_batch_ids: list[int]) -> list[MaterialBatch]:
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
        await db.execute(
            update(MaterialBatch).where(MaterialBatch.id == material_batch.get('id')).values(**material_batch)
        )

    @classmethod
    async def update_material_batch_values(cls, db: AsyncSession, material_batch_id: int, payload: dict[str, Any]) -> None:
        await db.execute(update(MaterialBatch).where(MaterialBatch.id == material_batch_id).values(**payload))

    @classmethod
    async def delete_material_batch_dao(cls, db: AsyncSession, material_batch_ids: list[int]) -> None:
        await db.execute(delete(MaterialBatch).where(MaterialBatch.id.in_(material_batch_ids)))
