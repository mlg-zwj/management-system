from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.vo.material_inbound_vo import MaterialInboundModel, MaterialInboundPageQueryModel
from utils.page_util import PageUtil


class MaterialInboundDao:
    """
    物料入库单数据库操作层
    """

    @classmethod
    async def get_material_inbound_by_id(cls, db: AsyncSession, material_inbound_id: int) -> MaterialInbound | None:
        material_inbound_info = (
            await db.execute(select(MaterialInbound).where(MaterialInbound.id == material_inbound_id))
        ).scalars().first()
        return material_inbound_info

    @classmethod
    async def get_material_inbound_list(
        cls, db: AsyncSession, query_object: MaterialInboundPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(MaterialInbound)
            .where(
                MaterialInbound.inbound_no.like(f'%{query_object.inbound_no}%') if query_object.inbound_no else True,
                MaterialInbound.order_id == query_object.order_id if query_object.order_id is not None else True,
                MaterialInbound.partner_id == query_object.partner_id if query_object.partner_id is not None else True,
                MaterialInbound.status == query_object.status if query_object.status is not None else True,
                MaterialInbound.status != 2,
                MaterialInbound.is_deleted == 0,
            )
            .order_by(MaterialInbound.id.desc())
            .distinct()
        )
        material_inbound_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return material_inbound_list

    @classmethod
    async def add_material_inbound_dao(cls, db: AsyncSession, material_inbound: MaterialInboundModel) -> MaterialInbound:
        db_material_inbound = MaterialInbound(
            **material_inbound.model_dump(exclude={'id', 'created_at', 'updated_at', 'detail_list'}, exclude_none=True)
        )
        db.add(db_material_inbound)
        await db.flush()
        return db_material_inbound

    @classmethod
    async def edit_material_inbound_dao(cls, db: AsyncSession, material_inbound: dict) -> None:
        if 'detail_list' in material_inbound:
            del material_inbound['detail_list']
        await db.execute(
            update(MaterialInbound).where(MaterialInbound.id == material_inbound.get('id')).values(**material_inbound)
        )

    @classmethod
    async def delete_material_inbound_dao(cls, db: AsyncSession, material_inbound_ids: list[int]) -> None:
        await db.execute(delete(MaterialInbound).where(MaterialInbound.id.in_(material_inbound_ids)))
