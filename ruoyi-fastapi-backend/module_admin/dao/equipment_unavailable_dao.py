from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.equipment_unavailable_do import EquipmentUnavailable
from module_admin.entity.vo.equipment_unavailable_vo import EquipmentUnavailableModel, EquipmentUnavailablePageQueryModel
from utils.page_util import PageUtil


class EquipmentUnavailableDao:
    """
    设备不可用区间模块数据库操作层
    """

    @classmethod
    async def get_equipment_unavailable_by_id(cls, db: AsyncSession, equipment_unavailable_id: int) -> EquipmentUnavailable | None:
        """
        根据设备不可用区间id获取详细信息
        """
        equipment_unavailable_info = (await db.execute(select(EquipmentUnavailable).where(EquipmentUnavailable.unavailable_id == equipment_unavailable_id))).scalars().first()
        return equipment_unavailable_info

    @classmethod
    async def get_equipment_unavailable_list(
        cls, db: AsyncSession, query_object: EquipmentUnavailablePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取设备不可用区间列表信息
        """
        query = (
            select(EquipmentUnavailable)
            .where(
                EquipmentUnavailable.equipment_id == query_object.equipment_id if query_object.equipment_id else True,
                EquipmentUnavailable.type == query_object.type if query_object.type else True,
                EquipmentUnavailable.status == query_object.status if query_object.status else True,
                EquipmentUnavailable.is_deleted == 0,
            )
            .order_by(EquipmentUnavailable.start_time.desc())
            .distinct()
        )
        equipment_unavailable_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return equipment_unavailable_list

    @classmethod
    async def get_unavailable_by_equipment_id(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentUnavailable]:
        """
        根据设备ID获取所有不可用区间
        """
        result = await db.execute(
            select(EquipmentUnavailable)
            .where(EquipmentUnavailable.equipment_id == equipment_id, EquipmentUnavailable.is_deleted == 0)
            .order_by(EquipmentUnavailable.start_time.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_unavailable_in_range(
        cls, db: AsyncSession, equipment_id: int, start_time, end_time
    ) -> list[EquipmentUnavailable]:
        """
        获取指定时间范围内的不可用区间
        """
        result = await db.execute(
            select(EquipmentUnavailable)
            .where(
                EquipmentUnavailable.equipment_id == equipment_id,
                EquipmentUnavailable.is_deleted == 0,
                EquipmentUnavailable.start_time < end_time,
                EquipmentUnavailable.end_time > start_time,
            )
            .order_by(EquipmentUnavailable.start_time.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_equipment_unavailable_dao(cls, db: AsyncSession, equipment_unavailable: EquipmentUnavailableModel) -> EquipmentUnavailable:
        """
        新增设备不可用区间数据库操作
        """
        db_equipment_unavailable = EquipmentUnavailable(**equipment_unavailable.model_dump(exclude={'unavailable_id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_equipment_unavailable)
        await db.flush()
        return db_equipment_unavailable

    @classmethod
    async def edit_equipment_unavailable_dao(cls, db: AsyncSession, equipment_unavailable: dict) -> None:
        """
        编辑设备不可用区间数据库操作
        """
        await db.execute(update(EquipmentUnavailable).where(EquipmentUnavailable.unavailable_id == equipment_unavailable.get('unavailable_id')).values(**equipment_unavailable))

    @classmethod
    async def delete_equipment_unavailable_dao(cls, db: AsyncSession, equipment_unavailable_ids: list[int]) -> None:
        """
        删除设备不可用区间数据库操作（软删除）
        """
        await db.execute(update(EquipmentUnavailable).where(EquipmentUnavailable.unavailable_id.in_(equipment_unavailable_ids)).values(is_deleted=1))

    @classmethod
    async def delete_by_equipment_id(cls, db: AsyncSession, equipment_id: int) -> None:
        """
        根据设备ID删除所有不可用区间（软删除）
        """
        await db.execute(update(EquipmentUnavailable).where(EquipmentUnavailable.equipment_id == equipment_id).values(is_deleted=1))
