from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.part_inventory_outbound_do import PartInventoryOutbound, PartInventoryOutboundItem
from module_admin.entity.vo.part_inventory_vo import PartInventoryOutboundPageQueryModel
from utils.page_util import PageUtil


class PartInventoryOutboundDao:
    @classmethod
    async def add(cls, db: AsyncSession, outbound: PartInventoryOutbound, items: list[PartInventoryOutboundItem]):
        db.add(outbound)
        await db.flush()
        for item in items:
            item.outbound_id = outbound.id
            db.add(item)
        await db.flush()
        return outbound

    @classmethod
    async def get_by_id(cls, db: AsyncSession, outbound_id: int) -> PartInventoryOutbound | None:
        return (await db.execute(select(PartInventoryOutbound).where(PartInventoryOutbound.id == outbound_id))).scalars().first()

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: PartInventoryOutboundPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartInventoryOutbound]:
        query = (
            select(PartInventoryOutbound)
            .where(
                PartInventoryOutbound.outbound_no.like(f'%{query_object.outbound_no}%')
                if query_object.outbound_no
                else True,
                PartInventoryOutbound.outbound_type == query_object.outbound_type
                if query_object.outbound_type
                else True,
                PartInventoryOutbound.status == query_object.status if query_object.status else True,
                PartInventoryOutbound.supplier_name.like(f'%{query_object.supplier_name}%')
                if query_object.supplier_name
                else True,
                PartInventoryOutbound.callback_status == query_object.callback_status
                if query_object.callback_status
                else True,
                PartInventoryOutbound.created_at >= query_object.begin_time if query_object.begin_time else True,
                PartInventoryOutbound.created_at <= query_object.end_time if query_object.end_time else True,
            )
            .order_by(PartInventoryOutbound.id.desc())
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def get_items(cls, db: AsyncSession, outbound_id: int) -> list[PartInventoryOutboundItem]:
        return list(
            (
                await db.execute(
                    select(PartInventoryOutboundItem).where(PartInventoryOutboundItem.outbound_id == outbound_id)
                )
            ).scalars().all()
        )

    @classmethod
    async def update(cls, db: AsyncSession, outbound_id: int, payload: dict) -> None:
        await db.execute(update(PartInventoryOutbound).where(PartInventoryOutbound.id == outbound_id).values(**payload))

    @classmethod
    async def get_latest_outbound_no_by_prefix(cls, db: AsyncSession, prefix: str) -> str | None:
        result = await db.execute(
            text(
                """
                SELECT outbound_no
                FROM part_inventory_outbound
                WHERE outbound_no LIKE :prefix
                ORDER BY outbound_no DESC
                LIMIT 1
                """
            ),
            {'prefix': f'{prefix}%'},
        )
        return result.scalar_one_or_none()
