from typing import Any
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from common.vo import PageModel
from module_admin.entity.do.process_do import Process
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.vo.process_vo import ProcessModel, ProcessPageQueryModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from utils.page_util import PageUtil
from utils.common_util import CamelCaseUtil

class ProcessDao:
    """
    工艺管理模块数据库操作层
    """

    @classmethod
    async def get_process_by_id(cls, db: AsyncSession, process_id: int) -> Process | None:
        """
        根据工艺id获取工艺详细信息
        """
        process_info = (await db.execute(select(Process).where(Process.id == process_id))).scalars().first()
        return process_info

    @classmethod
    async def get_process_list(
        cls, db: AsyncSession, query_object: ProcessPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取工艺列表信息
        """
        # 先获取所有工艺
        query = (
            select(Process)
            .where(
                Process.process_no.like(f'%{query_object.process_no}%') if query_object.process_no else True,
                Process.process_name.like(f'%{query_object.process_name}%') if query_object.process_name else True,
                Process.is_standard == query_object.is_standard if query_object.is_standard is not None else True,
                Process.is_deleted == 0,
            )
            .order_by(Process.process_no.asc())
            .distinct()
        )
        
        # 执行查询获取原始数据
        result = await db.execute(query)
        processes = result.scalars().all()
        
        # 为每个工艺添加工序列表
        for process in processes:
            process.operations = await cls.get_process_operations(db, process.id)
        
        # 再进行分页处理
        if is_page:
            # 手动计算分页
            total = len(processes)
            start = (query_object.page_num - 1) * query_object.page_size
            end = start + query_object.page_size
            paginated_processes = processes[start:end]
            has_next = end < total
            
            # 转换为字典并创建PageModel
            paginated_data = CamelCaseUtil.transform_result(paginated_processes)
            result = PageModel[
                Any
            ](
                rows=paginated_data,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                total=total,
                hasNext=has_next,
            )
        else:
            # 直接转换为字典
            result = CamelCaseUtil.transform_result(processes)
        
        return result

    @classmethod
    async def get_all_process_numbers(cls, db: AsyncSession) -> list[str]:
        """
        获取所有工艺编号（包括已删除的）
        """
        query = select(Process.process_no)
        result = await db.execute(query)
        return [row[0] for row in result.all() if row[0]]

    @classmethod
    async def add_process_dao(cls, db: AsyncSession, process: ProcessModel) -> Process:
        """
        新增工艺数据库操作
        """
        db_process = Process(**process.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_process)
        await db.flush()
        return db_process

    @classmethod
    async def edit_process_dao(cls, db: AsyncSession, process: dict) -> None:
        """
        编辑工艺数据库操作
        """
        await db.execute(update(Process).where(Process.id == process.get('id')).values(**process))

    @classmethod
    async def delete_process_dao(cls, db: AsyncSession, process_ids: list[int]) -> None:
        """
        删除工艺数据库操作
        """
        await db.execute(delete(Process).where(Process.id.in_(process_ids)))

    @classmethod
    async def get_process_operations(cls, db: AsyncSession, process_id: int) -> list[ProcessOperationModel]:
        """
        获取工艺关联的工序列表
        """
        query = (
            select(ProcessOperation, Operation.operation_no, Operation.operation_name)
            .join(Operation, ProcessOperation.operation_id == Operation.id)
            .where(ProcessOperation.process_id == process_id, ProcessOperation.is_deleted == 0)
            .order_by(ProcessOperation.sequence.asc())
        )
        result = await db.execute(query)
        op_list = []
        for row in result.all():
            do_obj = row[0]
            op_no = row[1]
            op_name = row[2]
            model = ProcessOperationModel.model_validate(do_obj)
            model = model.model_copy(update={'operation_no': op_no, 'operation_name': op_name})
            op_list.append(model)
        return op_list

    @classmethod
    async def update_process_operations_dao(cls, db: AsyncSession, process_id: int, operations: list[ProcessOperationModel]) -> None:
        """
        更新工艺关联的工序列表（先删后增）
        """
        # 删除旧关联
        await db.execute(delete(ProcessOperation).where(ProcessOperation.process_id == process_id))
        
        # 新增新关联
        for op in operations:
            db_op = ProcessOperation(
                process_id=process_id,
                operation_id=op.operation_id,
                sequence=op.sequence,
                hours=op.hours,
                is_outsourceable=op.is_outsourceable,
                workstation=op.workstation,
                equipment_type_id=op.equipment_type_id,
                jigs_tools=op.jigs_tools,
                quality_std=op.quality_std,
                description=op.description,
                is_deleted=0
            )
            db.add(db_op)
        await db.flush()
