from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.scrap_inventory_flow_do import ScrapInventoryFlow
from module_admin.entity.vo.scrap_inventory_vo import ScrapInventoryFlowQueryModel
from utils.page_util import PageUtil


class ScrapInventoryFlowDao:
    @classmethod
    async def add(cls, db: AsyncSession, entity: ScrapInventoryFlow) -> ScrapInventoryFlow:
        db.add(entity)
        await db.flush()
        return entity

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query: ScrapInventoryFlowQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        statement = (
            select(ScrapInventoryFlow)
            .where(
                ScrapInventoryFlow.scrap_inventory_id == query.scrap_inventory_id
                if query.scrap_inventory_id is not None
                else True,
                ScrapInventoryFlow.business_type == query.business_type if query.business_type else True,
                ScrapInventoryFlow.business_id == query.business_id if query.business_id is not None else True,
            )
            .order_by(ScrapInventoryFlow.id.desc())
        )
        return await PageUtil.paginate(db, statement, query.page_num, query.page_size, is_page)
