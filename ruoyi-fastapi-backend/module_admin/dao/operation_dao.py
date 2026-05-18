from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.vo.operation_vo import OperationModel, OperationPageQueryModel
from utils.page_util import PageUtil

class OperationDao:
    """
    工序管理模块数据库操作层
    """

    @classmethod
    async def get_operation_by_id(cls, db: AsyncSession, operation_id: int) -> Operation | None:
        """
        根据工序id获取工序详细信息
        """
        operation_info = (await db.execute(select(Operation).where(Operation.id == operation_id))).scalars().first()
        return operation_info

    @classmethod
    async def get_operation_by_name(cls, db: AsyncSession, operation_name: str) -> Operation | None:
        if not operation_name:
            return None
        return (
            await db.execute(
                select(Operation).where(Operation.operation_name == operation_name, Operation.is_deleted == 0)
            )
        ).scalars().first()

    @classmethod
    async def get_operation_by_name_any(cls, db: AsyncSession, operation_name: str) -> Operation | None:
        if not operation_name:
            return None
        return (
            await db.execute(select(Operation).where(Operation.operation_name == operation_name).order_by(Operation.id.desc()))
        ).scalars().first()

    @classmethod
    async def get_active_operations(cls, db: AsyncSession) -> list[Operation]:
        return (await db.execute(select(Operation).where(Operation.is_deleted == 0))).scalars().all()

    @classmethod
    async def get_operation_list(
        cls, db: AsyncSession, query_object: OperationPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取工序列表信息
        """
        query = (
            select(Operation)
            .where(
                Operation.operation_no.like(f'%{query_object.operation_no}%') if query_object.operation_no else True,
                Operation.operation_name.like(f'%{query_object.operation_name}%')
                if query_object.operation_name
                else True,
                Operation.equipment_code.like(f'%{query_object.equipment_code}%')
                if query_object.equipment_code
                else True,
                Operation.is_deleted == 0,
            )
            .order_by(Operation.id.desc())
            .distinct()
        )
        operation_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return operation_list

    @classmethod
    async def add_operation_dao(cls, db: AsyncSession, operation: OperationModel) -> Operation:
        """
        新增工序数据库操作
        """
        db_operation = Operation(**operation.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_operation)
        await db.flush()
        return db_operation

    @classmethod
    async def edit_operation_dao(cls, db: AsyncSession, operation: dict) -> None:
        """
        编辑工序数据库操作
        """
        await db.execute(update(Operation).where(Operation.id == operation.get('id')).values(**operation))

    @classmethod
    async def delete_operation_dao(cls, db: AsyncSession, operation_ids: list[int]) -> None:
        """
        删除工序数据库操作
        """
        await db.execute(delete(Operation).where(Operation.id.in_(operation_ids)))
