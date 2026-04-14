from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.do.process_do import Process
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.process_vo import ProcessModel, ProcessPageQueryModel
from utils.common_util import CamelCaseUtil


class ProcessDao:
    """
    Process management data access layer.
    """

    @classmethod
    async def get_process_by_id(cls, db: AsyncSession, process_id: int) -> Process | None:
        return (await db.execute(select(Process).where(Process.id == process_id))).scalars().first()

    @classmethod
    async def get_process_by_process_no(cls, db: AsyncSession, process_no: str) -> Process | None:
        if not process_no:
            return None
        return (
            await db.execute(select(Process).where(Process.process_no == process_no, Process.is_deleted == 0))
        ).scalars().first()

    @classmethod
    async def get_process_list(
        cls, db: AsyncSession, query_object: ProcessPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(Process)
            .where(
                Process.process_no.like(f'%{query_object.process_no}%') if query_object.process_no else True,
                Process.process_name.like(f'%{query_object.process_name}%') if query_object.process_name else True,
                Process.is_standard == query_object.is_standard if query_object.is_standard is not None else True,
                Process.is_deleted == 0,
            )
            .order_by(Process.process_no.asc(), Process.id.asc())
        )

        processes = list((await db.execute(query)).scalars().all())
        for process in processes:
            process.operations = await cls.get_process_operations(db, int(process.id))

        if not is_page:
            return CamelCaseUtil.transform_result(processes)

        total = len(processes)
        start = max((query_object.page_num - 1) * query_object.page_size, 0)
        end = start + query_object.page_size
        rows = CamelCaseUtil.transform_result(processes[start:end])
        return PageModel[Any](
            rows=rows,
            pageNum=query_object.page_num,
            pageSize=query_object.page_size,
            total=total,
            hasNext=end < total,
        )

    @classmethod
    async def get_all_process_numbers(cls, db: AsyncSession) -> list[str]:
        result = await db.execute(select(Process.process_no).order_by(Process.process_no.asc()))
        return [row[0] for row in result.all() if row[0]]

    @classmethod
    async def add_process_dao(cls, db: AsyncSession, process: ProcessModel) -> Process:
        db_process = Process(**process.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_process)
        await db.flush()
        return db_process

    @classmethod
    async def edit_process_dao(cls, db: AsyncSession, process: dict) -> None:
        await db.execute(update(Process).where(Process.id == process.get('id')).values(**process))

    @classmethod
    async def delete_process_dao(cls, db: AsyncSession, process_ids: list[int]) -> None:
        await db.execute(delete(Process).where(Process.id.in_(process_ids)))

    @classmethod
    async def get_process_operations(cls, db: AsyncSession, process_id: int) -> list[ProcessOperationModel]:
        query = (
            select(
                ProcessOperation,
                Operation.operation_no,
                Operation.operation_name,
                Operation.requires_program_sheet,
                Operation.program_sheet_type,
                Operation.program_check_mode,
            )
            .join(Operation, ProcessOperation.operation_id == Operation.id)
            .where(ProcessOperation.process_id == process_id, ProcessOperation.is_deleted == 0)
            .order_by(ProcessOperation.sequence.asc(), ProcessOperation.id.asc())
        )
        result = await db.execute(query)
        operation_list: list[ProcessOperationModel] = []
        for (
            process_operation,
            operation_no,
            operation_name,
            requires_program_sheet,
            program_sheet_type,
            program_check_mode,
        ) in result.all():
            model = ProcessOperationModel.model_validate(process_operation)
            operation_list.append(
                model.model_copy(
                    update={
                        'operation_no': operation_no,
                        'operation_name': operation_name,
                        'requires_program_sheet': requires_program_sheet,
                        'program_sheet_type': program_sheet_type,
                        'program_check_mode': program_check_mode,
                    }
                )
            )
        return operation_list

    @classmethod
    async def update_process_operations_dao(
        cls, db: AsyncSession, process_id: int, operations: list[ProcessOperationModel]
    ) -> None:
        await db.execute(delete(ProcessOperation).where(ProcessOperation.process_id == process_id))
        for operation in operations:
            db.add(
                ProcessOperation(
                    process_id=process_id,
                    operation_id=operation.operation_id,
                    sequence=operation.sequence,
                    hours=operation.hours,
                    reserve_hours=operation.reserve_hours,
                    is_outsourceable=operation.is_outsourceable,
                    workstation=operation.workstation,
                    equipment_type_id=operation.equipment_type_id,
                    jigs_tools=operation.jigs_tools,
                    quality_std=operation.quality_std,
                    description=operation.description,
                    is_deleted=0,
                )
            )
        await db.flush()
