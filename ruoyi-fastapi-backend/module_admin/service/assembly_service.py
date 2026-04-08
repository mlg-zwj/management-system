from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.assembly_dao import AssemblyDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.entity.do.assembly_do import Assembly
from module_admin.entity.vo.assembly_vo import (
    AssemblyActionModel,
    AssemblyModel,
    AssemblyPageQueryModel,
    DeleteAssemblyModel,
)
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.production_lifecycle_service import ProductionLifecycleService


class AssemblyService:
    """
    组装管理模块服务层
    """

    @classmethod
    async def get_assembly_list_services(
        cls, db: AsyncSession, query_object: AssemblyPageQueryModel, is_page: bool = False
    ) -> PageModel | list[AssemblyModel]:
        return await AssemblyDao.get_assembly_list(db, query_object, is_page)

    @classmethod
    async def add_assembly_services(cls, db: AsyncSession, assembly: AssemblyModel, operator_name: str) -> None:
        mold = await cls._get_valid_mold(db, int(assembly.mold_id or 0))
        cls._ensure_mold_part_complete(mold)
        existed_active = await AssemblyDao.get_active_assembly_by_mold_id(db, int(mold.id))
        if existed_active:
            raise ServiceException(message=f'模具[{mold.mold_no}]已存在未完成组装单')

        date_prefix = datetime.now().strftime('%Y%m%d')
        current_seq = await AssemblyDao.count_today_assemblies(db, date_prefix)
        assembly.assembly_no = assembly.assembly_no or f'AS{date_prefix}{str(current_seq + 1).zfill(4)}'
        assembly.assembly_name = assembly.assembly_name or f'{mold.mold_no}-{mold.mold_name}-组装'
        assembly.mold_no = mold.mold_no
        assembly.mold_name = mold.mold_name
        assembly.status = 0
        assembly.progress = 0
        assembly.created_at = assembly.created_at or datetime.now()
        db_assembly = await AssemblyDao.add_assembly_dao(db, assembly)
        trace_operator = operator_name or '系统'
        await MessageCenterService.create_business_trace(
            db,
            title=f'组装单创建-{db_assembly.assembly_no}',
            content=f'{trace_operator} 创建了组装单 {db_assembly.assembly_no}，当前状态为待组装。',
            module_name='组装管理',
            business_type='assembly',
            business_id=int(db_assembly.id),
            business_no=db_assembly.assembly_no,
            operator_name=trace_operator,
            operation_type='create',
            operation_type_label='创建组装单',
            operation_status='pending',
            operation_status_label='待组装',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def edit_assembly_services(cls, db: AsyncSession, assembly: AssemblyModel) -> None:
        existed = await AssemblyDao.get_assembly_by_id(db, int(assembly.id or 0))
        if not existed or int(existed.is_deleted or 0) == 1:
            raise ServiceException(message='组装记录不存在')
        mold = await cls._get_valid_mold(db, int(assembly.mold_id or existed.mold_id or 0))
        cls._ensure_mold_part_complete(mold)
        assembly_dict = assembly.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        assembly_dict['mold_no'] = mold.mold_no
        assembly_dict['mold_name'] = mold.mold_name
        await AssemblyDao.edit_assembly_dao(db, assembly_dict)
        await db.commit()

    @classmethod
    async def delete_assembly_services(cls, db: AsyncSession, delete_assembly: DeleteAssemblyModel) -> None:
        assembly_id_list = delete_assembly.ids.split(',') if delete_assembly.ids else []
        if assembly_id_list:
            await AssemblyDao.delete_assembly_dao(db, [int(assembly_id) for assembly_id in assembly_id_list])
            await db.commit()

    @classmethod
    async def get_assembly_detail_services(cls, db: AsyncSession, assembly_id: int) -> Assembly | None:
        return await AssemblyDao.get_assembly_by_id(db, assembly_id)

    @classmethod
    async def start_assembly_services(
        cls,
        db: AsyncSession,
        assembly_id: int,
        action_model: AssemblyActionModel | None = None,
        operator_name: str | None = None,
    ) -> None:
        assembly = await cls._get_required_assembly(db, assembly_id)
        if int(assembly.status or 0) != 0:
            raise ServiceException(message='当前组装单不允许开始')
        mold = await cls._get_valid_mold(db, int(assembly.mold_id or 0))
        cls._ensure_mold_part_complete(mold)
        await AssemblyDao.edit_assembly_dao(
            db,
            {
                'id': int(assembly.id),
                'status': 1,
                'progress': max(int(assembly.progress or 0), 10),
                'actual_start_time': datetime.now(),
                'remark': action_model.remark if action_model and action_model.remark else assembly.remark,
            },
        )
        await ProductionLifecycleService.handle_assembly_started(db, assembly.mold_id)
        trace_operator = operator_name or '系统'
        await MessageCenterService.create_business_trace(
            db,
            title=f'组装开始-{assembly.assembly_no}',
            content=f'{trace_operator} 开始执行组装单 {assembly.assembly_no}，当前状态为组装中。',
            module_name='组装管理',
            business_type='assembly',
            business_id=int(assembly.id),
            business_no=assembly.assembly_no,
            operator_name=trace_operator,
            operation_type='start',
            operation_type_label='开始组装',
            operation_status='success',
            operation_status_label='组装中',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def complete_assembly_services(
        cls,
        db: AsyncSession,
        assembly_id: int,
        action_model: AssemblyActionModel | None = None,
        operator_name: str | None = None,
    ) -> None:
        assembly = await cls._get_required_assembly(db, assembly_id)
        if int(assembly.status or 0) not in {0, 1}:
            raise ServiceException(message='当前组装单不允许完成')
        await AssemblyDao.edit_assembly_dao(
            db,
            {
                'id': int(assembly.id),
                'status': 2,
                'progress': 100,
                'actual_end_time': datetime.now(),
                'remark': action_model.remark if action_model and action_model.remark else assembly.remark,
            },
        )
        await ProductionLifecycleService.handle_assembly_completed(db, assembly.mold_id)
        trace_operator = operator_name or '系统'
        await MessageCenterService.create_business_trace(
            db,
            title=f'组装完成-{assembly.assembly_no}',
            content=f'{trace_operator} 完成了组装单 {assembly.assembly_no}。',
            module_name='组装管理',
            business_type='assembly',
            business_id=int(assembly.id),
            business_no=assembly.assembly_no,
            operator_name=trace_operator,
            operation_type='complete',
            operation_type_label='完成组装',
            operation_status='success',
            operation_status_label='已完成',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def cancel_assembly_services(
        cls,
        db: AsyncSession,
        assembly_id: int,
        action_model: AssemblyActionModel,
        operator_name: str | None = None,
    ) -> None:
        assembly = await cls._get_required_assembly(db, assembly_id)
        if int(assembly.status or 0) == 2:
            raise ServiceException(message='已完成的组装单不允许中断')
        await AssemblyDao.edit_assembly_dao(
            db,
            {
                'id': int(assembly.id),
                'status': 3,
                'remark': action_model.remark or assembly.remark,
                'actual_end_time': datetime.now(),
            },
        )
        await ProductionLifecycleService.handle_assembly_interrupted(db, assembly.mold_id)
        trace_operator = operator_name or '系统'
        await MessageCenterService.create_business_trace(
            db,
            title=f'组装中断-{assembly.assembly_no}',
            content=f'{trace_operator} 中断了组装单 {assembly.assembly_no}。'
            + (f' 原因：{action_model.remark}' if action_model.remark else ''),
            module_name='组装管理',
            business_type='assembly',
            business_id=int(assembly.id),
            business_no=assembly.assembly_no,
            operator_name=trace_operator,
            operation_type='cancel',
            operation_type_label='中断组装',
            operation_status='cancelled',
            operation_status_label='已中断',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def _get_valid_mold(cls, db: AsyncSession, mold_id: int):
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold or int(mold.is_deleted or 0) == 1:
            raise ServiceException(message='关联模具不存在')
        return mold

    @classmethod
    def _ensure_mold_part_complete(cls, mold) -> None:
        if int(getattr(mold, 'part_complete', 0) or 0) != 1:
            raise ServiceException(message=f'模具[{mold.mold_no}]尚未完成零件齐套检查确认，不能进行组装')

    @classmethod
    async def _get_required_assembly(cls, db: AsyncSession, assembly_id: int) -> Assembly:
        assembly = await AssemblyDao.get_assembly_by_id(db, assembly_id)
        if not assembly or int(assembly.is_deleted or 0) == 1:
            raise ServiceException(message='组装记录不存在')
        return assembly
