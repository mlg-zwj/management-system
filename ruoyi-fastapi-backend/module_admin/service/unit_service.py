from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.unit_dao import UnitDao
from module_admin.entity.do.unit_do import Unit
from module_admin.entity.vo.unit_vo import DeleteUnitModel, UnitModel, UnitPageQueryModel


class UnitService:
    """
    往来单位服务层
    """

    @classmethod
    async def get_unit_list_services(
        cls, db: AsyncSession, query_object: UnitPageQueryModel, is_page: bool = False
    ) -> PageModel | list[UnitModel]:
        """
        获取往来单位分页列表
        """
        unit_list_result = await UnitDao.get_unit_list(db, query_object, is_page)
        return unit_list_result

    @classmethod
    async def add_unit_services(cls, db: AsyncSession, unit: UnitModel) -> None:
        """
        新增往来单位
        """
        await UnitDao.add_unit_dao(db, unit)
        await db.commit()

    @classmethod
    async def edit_unit_services(cls, db: AsyncSession, unit: UnitModel) -> None:
        """
        修改往来单位
        """
        unit_dict = unit.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await UnitDao.edit_unit_dao(db, unit_dict)
        await db.commit()

    @classmethod
    async def delete_unit_services(cls, db: AsyncSession, delete_unit: DeleteUnitModel) -> None:
        """
        批量删除往来单位
        """
        unit_id_list = delete_unit.ids.split(',') if delete_unit.ids else []
        if unit_id_list:
            await UnitDao.delete_unit_dao(db, [int(unit_id) for unit_id in unit_id_list])
            await db.commit()

    @classmethod
    async def get_unit_detail_services(cls, db: AsyncSession, unit_id: int) -> Unit | None:
        """
        获取往来单位详情
        """
        unit = await UnitDao.get_unit_by_id(db, unit_id)
        return unit
