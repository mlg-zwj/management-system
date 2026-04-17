from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.process_dao import ProcessDao
from module_admin.entity.do.process_do import Process
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.process_vo import DeleteProcessModel, ProcessModel, ProcessPageQueryModel


class ProcessService:
    """
    Process management service layer.
    """

    @staticmethod
    def _calculate_process_total_hours(operations: list[ProcessOperationModel]) -> Decimal:
        total_hours = Decimal('0')
        for operation in operations:
            if operation.faces:
                total_hours += sum((face.plan_hours or Decimal('0')) for face in operation.faces)
            else:
                total_hours += operation.hours or Decimal('0')
        return total_hours.quantize(Decimal('0.01'))

    @staticmethod
    def _normalize_process_fields(process: ProcessModel) -> None:
        if process.process_no is not None:
            process.process_no = process.process_no.strip().upper()
        if process.process_name is not None:
            process.process_name = process.process_name.strip()

    @classmethod
    async def _validate_process_unique(cls, db: AsyncSession, process: ProcessModel) -> None:
        process_no = (process.process_no or '').strip().upper()
        if not process_no:
            raise ServiceException(message='工艺编号不能为空')

        duplicate = await ProcessDao.get_process_by_process_no(
            db, process_no, include_deleted=True, exclude_id=process.id
        )
        if duplicate:
            raise ServiceException(message=f'工艺编号 {process_no} 已存在，请勿重复新增或修改')

    @classmethod
    async def get_process_list_services(
        cls, db: AsyncSession, query_object: ProcessPageQueryModel, is_page: bool = False
    ) -> PageModel | list[ProcessModel]:
        return await ProcessDao.get_process_list(db, query_object, is_page)

    @classmethod
    async def add_process_services(cls, db: AsyncSession, process: ProcessModel) -> Process:
        cls._normalize_process_fields(process)
        await cls._validate_process_unique(db, process)
        try:
            db_process = await ProcessDao.add_process_dao(db, process)
            await db.commit()
            await db.refresh(db_process)
            return db_process
        except IntegrityError as exc:
            await db.rollback()
            raise ServiceException(message=f'工艺编号 {(process.process_no or "").strip().upper()} 已存在，请刷新后重试') from exc

    @classmethod
    async def edit_process_services(cls, db: AsyncSession, process: ProcessModel) -> None:
        if process.id is None:
            raise ServiceException(message='工艺ID不能为空')

        original = await ProcessDao.get_process_by_id(db, int(process.id))
        if not original:
            raise ServiceException(message='工艺不存在')

        effective_process = ProcessModel.model_validate(original)
        patch_dict = process.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        for key, value in patch_dict.items():
            setattr(effective_process, key, value)

        cls._normalize_process_fields(effective_process)
        await cls._validate_process_unique(db, effective_process)
        process_dict = effective_process.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        try:
            await ProcessDao.edit_process_dao(db, process_dict)
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise ServiceException(
                message=f'工艺编号 {(effective_process.process_no or "").strip().upper()} 已存在，请刷新后重试'
            ) from exc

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
        await ProcessDao.edit_process_dao(
            db,
            {
                'id': process_id,
                'total_hours': cls._calculate_process_total_hours(operations),
                'updated_at': datetime.now(),
            },
        )
        await db.commit()
