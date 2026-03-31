from sqlalchemy.ext.asyncio import AsyncSession
from common.vo import PageModel
from module_admin.dao.operation_dao import OperationDao
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.vo.operation_vo import (
    OperationModel,
    OperationPageQueryModel,
    DeleteOperationModel,
)

class OperationService:
    """
    工序管理模块服务层
    """

    @classmethod
    async def get_operation_list_services(
        cls, db: AsyncSession, query_object: OperationPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OperationModel]:
        """
        获取工序列表信息
        """
        operation_list_result = await OperationDao.get_operation_list(db, query_object, is_page)
        return operation_list_result

    @classmethod
    async def add_operation_services(cls, db: AsyncSession, operation: OperationModel) -> None:
        """
        新增工序信息
        """
        await OperationDao.add_operation_dao(db, operation)
        await db.commit()

    @classmethod
    async def edit_operation_services(cls, db: AsyncSession, operation: OperationModel) -> None:
        """
        编辑工序信息
        """
        operation_dict = operation.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await OperationDao.edit_operation_dao(db, operation_dict)
        await db.commit()

    @classmethod
    async def delete_operation_services(cls, db: AsyncSession, delete_operation: DeleteOperationModel) -> None:
        """
        删除工序信息
        """
        operation_id_list = delete_operation.ids.split(',') if delete_operation.ids else []
        if operation_id_list:
            await OperationDao.delete_operation_dao(db, [int(operation_id) for operation_id in operation_id_list])
            await db.commit()

    @classmethod
    async def get_operation_detail_services(cls, db: AsyncSession, operation_id: int) -> Operation | None:
        """
        获取工序详细信息
        """
        operation = await OperationDao.get_operation_by_id(db, operation_id)
        return operation
