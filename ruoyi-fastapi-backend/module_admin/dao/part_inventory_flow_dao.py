from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.part_inventory_flow_do import PartInventoryFlow


class PartInventoryFlowDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, flow_id: int) -> PartInventoryFlow | None:
        return (
            await db.execute(select(PartInventoryFlow).where(PartInventoryFlow.id == flow_id))
        ).scalars().first()

    @classmethod
    async def get_by_source_event_key(cls, db: AsyncSession, source_event_key: str) -> PartInventoryFlow | None:
        return (
            await db.execute(select(PartInventoryFlow).where(PartInventoryFlow.source_event_key == source_event_key))
        ).scalars().first()

    @classmethod
    async def add(cls, db: AsyncSession, payload: dict) -> PartInventoryFlow:
        row = PartInventoryFlow(**payload)
        db.add(row)
        await db.flush()
        return row

    @classmethod
    async def update(cls, db: AsyncSession, flow_id: int, payload: dict) -> None:
        await db.execute(update(PartInventoryFlow).where(PartInventoryFlow.id == flow_id).values(**payload))

    @classmethod
    async def get_latest_flow_no_by_prefix(cls, db: AsyncSession, prefix: str) -> str | None:
        result = await db.execute(
            text(
                """
                SELECT flow_no
                FROM part_inventory_flow
                WHERE flow_no LIKE :prefix
                ORDER BY flow_no DESC
                LIMIT 1
                """
            ),
            {'prefix': f'{prefix}%'},
        )
        return result.scalar_one_or_none()
