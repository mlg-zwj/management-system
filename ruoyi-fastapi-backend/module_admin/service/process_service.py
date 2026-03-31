from sqlalchemy.ext.asyncio import AsyncSession
from common.vo import PageModel
from module_admin.dao.process_dao import ProcessDao
from module_admin.entity.do.process_do import Process
from module_admin.entity.vo.process_vo import (
    ProcessModel,
    ProcessPageQueryModel,
    DeleteProcessModel,
)
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel

class ProcessService:
    """
    工艺管理模块服务层
    """

    @classmethod
    async def get_process_list_services(
        cls, db: AsyncSession, query_object: ProcessPageQueryModel, is_page: bool = False
    ) -> PageModel | list[ProcessModel]:
        """
        获取工艺列表信息
        """
        process_list_result = await ProcessDao.get_process_list(db, query_object, is_page)
        return process_list_result

    @classmethod
    async def add_process_services(cls, db: AsyncSession, process: ProcessModel) -> None:
        """
        新增工艺信息
        """
        await ProcessDao.add_process_dao(db, process)
        await db.commit()

    @classmethod
    async def edit_process_services(cls, db: AsyncSession, process: ProcessModel) -> None:
        """
        编辑工艺信息
        """
        process_dict = process.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await ProcessDao.edit_process_dao(db, process_dict)
        await db.commit()

    @classmethod
    async def delete_process_services(cls, db: AsyncSession, delete_process: DeleteProcessModel) -> None:
        """
        删除工艺信息
        """
        process_id_list = delete_process.ids.split(',') if delete_process.ids else []
        if process_id_list:
            await ProcessDao.delete_process_dao(db, [int(process_id) for process_id in process_id_list])
            await db.commit()

    @classmethod
    async def get_process_detail_services(cls, db: AsyncSession, process_id: int) -> Process | None:
        """
        获取工艺详细信息
        """
        process = await ProcessDao.get_process_by_id(db, process_id)
        return process

    @classmethod
    async def get_all_process_numbers_services(cls, db: AsyncSession) -> list[str]:
        """
        获取所有工艺编号（包括已删除的）
        """
        return await ProcessDao.get_all_process_numbers(db)

    @classmethod
    async def get_process_operations_services(cls, db: AsyncSession, process_id: int) -> list[ProcessOperationModel]:
        """
        获取特定工艺的工序列表
        """
        return await ProcessDao.get_process_operations(db, process_id)

    @classmethod
    async def update_process_operations_services(cls, db: AsyncSession, process_id: int, operations: list[ProcessOperationModel]) -> None:
        """
        更新特定工艺的工序列表
        """
        await ProcessDao.update_process_operations_dao(db, process_id, operations)
        await db.commit()
