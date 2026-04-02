from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.process_dao import ProcessDao
from module_admin.entity.do.process_do import Process
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.process_vo import DeleteProcessModel, ProcessModel, ProcessPageQueryModel


class ProcessService:
    """
    Process management service layer.
    """

    @classmethod
    async def get_process_list_services(
        cls, db: AsyncSession, query_object: ProcessPageQueryModel, is_page: bool = False
    ) -> PageModel | list[ProcessModel]:
        return await ProcessDao.get_process_list(db, query_object, is_page)

    @classmethod
    async def add_process_services(cls, db: AsyncSession, process: ProcessModel) -> Process:
        db_process = await ProcessDao.add_process_dao(db, process)
        await db.commit()
        return db_process

    @classmethod
    async def edit_process_services(cls, db: AsyncSession, process: ProcessModel) -> None:
        process_dict = process.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await ProcessDao.edit_process_dao(db, process_dict)
        await db.commit()

    @classmethod
    async def delete_process_services(cls, db: AsyncSession, delete_process: DeleteProcessModel) -> None:
        process_id_list = delete_process.ids.split(',') if delete_process.ids else []
        if process_id_list:
            await ProcessDao.delete_process_dao(db, [int(process_id) for process_id in process_id_list])
            await db.commit()

    @classmethod
    async def get_process_detail_services(cls, db: AsyncSession, process_id: int) -> Process | None:
        return await ProcessDao.get_process_by_id(db, process_id)

    @classmethod
    async def get_all_process_numbers_services(cls, db: AsyncSession) -> list[str]:
        return await ProcessDao.get_all_process_numbers(db)

    @classmethod
    async def get_process_operations_services(cls, db: AsyncSession, process_id: int) -> list[ProcessOperationModel]:
        return await ProcessDao.get_process_operations(db, process_id)

    @classmethod
    async def update_process_operations_services(
        cls, db: AsyncSession, process_id: int, operations: list[ProcessOperationModel]
    ) -> None:
        await ProcessDao.update_process_operations_dao(db, process_id, operations)
        await db.commit()
