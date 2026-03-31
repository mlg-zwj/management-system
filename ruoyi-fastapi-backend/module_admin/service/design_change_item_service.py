from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.design_change_item_dao import DesignChangeItemDao
from module_admin.entity.do.design_change_item_do import DesignChangeItem
from module_admin.entity.vo.design_change_item_vo import (
    DesignChangeItemModel,
    DesignChangeItemPageQueryModel,
    DeleteDesignChangeItemModel,
    DesignChangeItemExecuteModel,
    DesignChangeItemBatchModel,
)


class DesignChangeItemService:
    """
    设变明细模块服务层
    """

    @classmethod
    async def get_design_change_item_list_services(
        cls, db: AsyncSession, query_object: DesignChangeItemPageQueryModel, is_page: bool = False
    ) -> PageModel | list[DesignChangeItemModel]:
        """
        获取设变明细列表信息
        """
        design_change_item_list_result = await DesignChangeItemDao.get_design_change_item_list(db, query_object, is_page)
        return design_change_item_list_result

    @classmethod
    async def get_design_change_items_by_change_id_services(cls, db: AsyncSession, change_id: int) -> list[DesignChangeItem]:
        """
        根据设变申请ID获取所有明细
        """
        items = await DesignChangeItemDao.get_design_change_items_by_change_id(db, change_id)
        return items

    @classmethod
    async def add_design_change_item_services(cls, db: AsyncSession, design_change_item: DesignChangeItemModel) -> None:
        """
        新增设变明细信息
        """
        await DesignChangeItemDao.add_design_change_item_dao(db, design_change_item)
        await db.commit()

    @classmethod
    async def batch_add_design_change_item_services(cls, db: AsyncSession, batch_model: DesignChangeItemBatchModel) -> None:
        """
        批量新增设变明细信息
        """
        for item in batch_model.items:
            item.change_id = batch_model.change_id
        await DesignChangeItemDao.batch_add_design_change_item_dao(db, batch_model.items)
        await db.commit()

    @classmethod
    async def edit_design_change_item_services(cls, db: AsyncSession, design_change_item: DesignChangeItemModel) -> None:
        """
        编辑设变明细信息
        """
        design_change_item_dict = design_change_item.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await DesignChangeItemDao.edit_design_change_item_dao(db, design_change_item_dict)
        await db.commit()

    @classmethod
    async def delete_design_change_item_services(cls, db: AsyncSession, delete_design_change_item: DeleteDesignChangeItemModel) -> None:
        """
        删除设变明细信息
        """
        design_change_item_id_list = delete_design_change_item.ids.split(',') if delete_design_change_item.ids else []
        if design_change_item_id_list:
            await DesignChangeItemDao.delete_design_change_item_dao(db, [int(design_change_item_id) for design_change_item_id in design_change_item_id_list])
            await db.commit()

    @classmethod
    async def get_design_change_item_detail_services(cls, db: AsyncSession, design_change_item_id: int) -> DesignChangeItem | None:
        """
        获取设变明细详细信息
        """
        design_change_item = await DesignChangeItemDao.get_design_change_item_by_id(db, design_change_item_id)
        return design_change_item

    @classmethod
    async def execute_design_change_item_services(cls, db: AsyncSession, execute_model: DesignChangeItemExecuteModel, executor_id: int, executor_name: str) -> None:
        """
        执行设变明细
        """
        if execute_model.action == 1:
            await DesignChangeItemDao.update_design_change_item_status(
                db, execute_model.id, 2,
                executor_id=executor_id,
                executor_name=executor_name,
                start_time=datetime.now()
            )
        elif execute_model.action == 2:
            update_fields = {
                'actual_cost': execute_model.actual_cost,
                'actual_hours': execute_model.actual_hours,
                'finish_time': datetime.now()
            }
            if execute_model.remark:
                update_fields['remark'] = execute_model.remark
            await DesignChangeItemDao.update_design_change_item_status(
                db, execute_model.id, 3,
                **update_fields
            )
        await db.commit()
