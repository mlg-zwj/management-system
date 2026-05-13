from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.do.process_do import Process
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.process_operation_face_do import ProcessOperationFace
from module_admin.entity.vo.process_operation_face_vo import ProcessOperationFaceModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.process_vo import ProcessModel, ProcessPageQueryModel
from utils.common_util import CamelCaseUtil


class ProcessDao:
    """
    Process management data access layer.
    """
    _hours_schema_ready = False

    @classmethod
    async def ensure_hours_schema(cls, db: AsyncSession) -> None:
        if cls._hours_schema_ready:
            return
        if not hasattr(db, 'execute'):
            cls._hours_schema_ready = True
            return
        statements = [
            "ALTER TABLE process_operation ADD COLUMN IF NOT EXISTS base_hours NUMERIC(10, 2)",
            "ALTER TABLE process_operation ADD COLUMN IF NOT EXISTS hour_factor NUMERIC(10, 4)",
            "ALTER TABLE process_operation_face ADD COLUMN IF NOT EXISTS base_plan_hours NUMERIC(10, 2)",
            "ALTER TABLE process_operation_face ADD COLUMN IF NOT EXISTS hour_factor NUMERIC(10, 4)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._hours_schema_ready = True

    @staticmethod
    def _normalize_face_hours(operation: ProcessOperationModel) -> tuple[Decimal | None, Decimal | None]:
        if not operation.faces:
            return operation.hours, operation.reserve_hours

        plan_total = sum((face.plan_hours or Decimal('0')) for face in operation.faces)
        reserve_total = operation.reserve_hours
        if reserve_total is None:
            reserve_total = sum((face.reserve_hours or Decimal('0')) for face in operation.faces)
        return plan_total, reserve_total

    @classmethod
    async def get_process_by_id(cls, db: AsyncSession, process_id: int) -> Process | None:
        return (await db.execute(select(Process).where(Process.id == process_id))).scalars().first()

    @classmethod
    async def get_process_by_process_no(
        cls,
        db: AsyncSession,
        process_no: str,
        *,
        include_deleted: bool = True,
        exclude_id: int | None = None,
    ) -> Process | None:
        if not process_no:
            return None
        conditions = [Process.process_no == process_no]
        if not include_deleted:
            conditions.append(Process.is_deleted == 0)
        if exclude_id is not None:
            conditions.append(Process.id != exclude_id)
        return (await db.execute(select(Process).where(*conditions))).scalars().first()

    @classmethod
    async def get_process_by_name(
        cls, db: AsyncSession, process_name: str, *, include_deleted: bool = False
    ) -> Process | None:
        if not process_name:
            return None
        conditions = [Process.process_name == process_name]
        if not include_deleted:
            conditions.append(Process.is_deleted == 0)
        return (await db.execute(select(Process).where(*conditions).order_by(Process.id.desc()))).scalars().first()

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
        normalized_process_ids = sorted({int(process_id) for process_id in process_ids if process_id is not None})
        if not normalized_process_ids:
            return

        existing_operation_rows = await db.execute(
            select(ProcessOperation.id).where(ProcessOperation.process_id.in_(normalized_process_ids))
        )
        existing_operation_ids = [row[0] for row in existing_operation_rows.all()]
        if existing_operation_ids:
            await db.execute(
                delete(ProcessOperationFace).where(ProcessOperationFace.process_operation_id.in_(existing_operation_ids))
            )

        await db.execute(delete(ProcessOperation).where(ProcessOperation.process_id.in_(normalized_process_ids)))
        await db.execute(delete(Process).where(Process.id.in_(normalized_process_ids)))

    @classmethod
    async def get_process_operations(cls, db: AsyncSession, process_id: int) -> list[ProcessOperationModel]:
        await cls.ensure_hours_schema(db)
        face_rows = await db.execute(
            select(ProcessOperationFace)
            .join(ProcessOperation, ProcessOperation.id == ProcessOperationFace.process_operation_id)
            .where(ProcessOperation.process_id == process_id, ProcessOperationFace.is_deleted == 0)
            .order_by(
                ProcessOperationFace.process_operation_id.asc(),
                ProcessOperationFace.sequence.asc(),
                ProcessOperationFace.id.asc(),
            )
        )
        face_map: dict[int, list[ProcessOperationFaceModel]] = defaultdict(list)
        for face in face_rows.scalars().all():
            face_map[int(face.process_operation_id)].append(ProcessOperationFaceModel.model_validate(face))

        query = (
            select(
                ProcessOperation,
                Operation.operation_no,
                Operation.operation_name,
                Operation.requires_program_sheet,
                Operation.supports_face_detail,
                Operation.requires_face_detail,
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
            supports_face_detail,
            requires_face_detail,
            program_sheet_type,
            program_check_mode,
        ) in result.all():
            model = ProcessOperationModel.model_validate(process_operation)
            operation_list.append(
                model.model_copy(
                    update={
                        'operation_no': operation_no,
                        'operation_name': operation_name,
                        'faces': face_map.get(int(process_operation.id), []),
                        'requires_program_sheet': requires_program_sheet,
                        'supports_face_detail': supports_face_detail,
                        'requires_face_detail': requires_face_detail,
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
        await cls.ensure_hours_schema(db)
        existing_rows = await db.execute(
            select(ProcessOperation.id).where(ProcessOperation.process_id == process_id)
        )
        existing_ids = [row[0] for row in existing_rows.all()]
        if existing_ids:
            await db.execute(delete(ProcessOperationFace).where(ProcessOperationFace.process_operation_id.in_(existing_ids)))
        await db.execute(delete(ProcessOperation).where(ProcessOperation.process_id == process_id))
        for operation in operations:
            hours, reserve_hours = cls._normalize_face_hours(operation)
            db_process_operation = ProcessOperation(
                process_id=process_id,
                operation_id=operation.operation_id,
                sequence=operation.sequence,
                hours=hours,
                base_hours=operation.base_hours,
                hour_factor=operation.hour_factor,
                reserve_hours=reserve_hours,
                is_outsourceable=operation.is_outsourceable,
                workstation=operation.workstation,
                equipment_type_id=operation.equipment_type_id,
                jigs_tools=operation.jigs_tools,
                quality_std=operation.quality_std,
                description=operation.description,
                is_deleted=0,
            )
            db.add(db_process_operation)
            await db.flush()
            for face_index, face in enumerate(operation.faces or [], start=1):
                db.add(
                    ProcessOperationFace(
                        process_operation_id=db_process_operation.id,
                        face_code=(face.face_code or '').strip().upper(),
                        face_name=face.face_name,
                        sequence=face.sequence if face.sequence is not None else face_index,
                        plan_hours=face.plan_hours,
                        base_plan_hours=face.base_plan_hours,
                        hour_factor=face.hour_factor,
                        reserve_hours=face.reserve_hours,
                        requires_program_sheet=face.requires_program_sheet,
                        program_requirement_code=face.program_requirement_code,
                        remark=face.remark,
                        created_at=face.created_at or datetime.now(),
                        updated_at=face.updated_at,
                        is_deleted=0,
                    )
                )
        await db.flush()
