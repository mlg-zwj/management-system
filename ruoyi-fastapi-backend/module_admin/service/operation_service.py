from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.operation_dao import OperationDao
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.vo.operation_vo import DeleteOperationModel, OperationModel, OperationPageQueryModel
from module_admin.service.operation_code_mapping import OperationCodeMapping


class OperationService:
    """
    工序管理服务层
    """

    @classmethod
    async def get_operation_list_services(
        cls, db: AsyncSession, query_object: OperationPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OperationModel]:
        """
        获取工序列表
        """

        if await cls.sync_mapped_operation_codes(db):
            await db.commit()
        return await OperationDao.get_operation_list(db, query_object, is_page)

    @classmethod
    async def add_operation_services(cls, db: AsyncSession, operation: OperationModel) -> None:
        """
        新增工序
        """

        cls._normalize_operation_code(operation)
        cls._normalize_program_sheet_fields(operation)
        await OperationDao.add_operation_dao(db, operation)
        await db.commit()

    @classmethod
    async def edit_operation_services(cls, db: AsyncSession, operation: OperationModel) -> None:
        """
        修改工序
        """

        cls._normalize_operation_code(operation)
        cls._normalize_program_sheet_fields(operation)
        operation_dict = operation.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        operation_dict.pop('operation_id', None)
        await OperationDao.edit_operation_dao(db, operation_dict)
        await db.commit()

    @classmethod
    async def delete_operation_services(cls, db: AsyncSession, delete_operation: DeleteOperationModel) -> None:
        """
        删除工序
        """

        operation_id_list = delete_operation.ids.split(',') if delete_operation.ids else []
        if operation_id_list:
            await OperationDao.delete_operation_dao(db, [int(operation_id) for operation_id in operation_id_list])
            await db.commit()

    @classmethod
    async def get_operation_detail_services(cls, db: AsyncSession, operation_id: int) -> Operation | None:
        """
        获取工序详情
        """

        return await OperationDao.get_operation_by_id(db, operation_id)

    @classmethod
    async def sync_mapped_operation_codes(cls, db: AsyncSession) -> bool:
        operations = await OperationDao.get_active_operations(db)
        changed = False
        for operation in operations:
            mapped_code = OperationCodeMapping.resolve_code(
                getattr(operation, 'operation_name', None),
                getattr(operation, 'operation_no', None),
            )
            if not mapped_code or getattr(operation, 'operation_no', None) == mapped_code:
                continue
            await OperationDao.edit_operation_dao(
                db,
                {
                    'id': operation.id,
                    'operation_no': mapped_code,
                },
            )
            changed = True
        return changed

    @staticmethod
    def _normalize_operation_code(operation: OperationModel) -> None:
        mapped_code = OperationCodeMapping.resolve_code(operation.operation_name, operation.operation_no)
        if mapped_code:
            operation.operation_no = mapped_code

    @staticmethod
    def _normalize_program_sheet_fields(operation: OperationModel) -> None:
        requires_program_sheet = int(operation.requires_program_sheet or 0)
        operation.requires_program_sheet = requires_program_sheet
        supports_face_detail = int(operation.supports_face_detail or 0)
        requires_face_detail = int(operation.requires_face_detail or 0)
        if supports_face_detail != 1:
            requires_face_detail = 0
        elif requires_face_detail == 1:
            supports_face_detail = 1
        operation.supports_face_detail = supports_face_detail
        operation.requires_face_detail = requires_face_detail
        if requires_program_sheet != 1:
            operation.program_sheet_type = None
            operation.program_check_mode = None
            return
        operation.program_sheet_type = operation.program_sheet_type or 'nc_program'
        operation.program_check_mode = operation.program_check_mode or 'by_requirement'
