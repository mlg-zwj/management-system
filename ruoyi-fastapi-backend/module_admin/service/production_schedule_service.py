from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.production_schedule_dao import (
    ProductionScheduleDao,
    ProductionScheduleDetailDao,
)
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.production_schedule_do import ProductionSchedule, ProductionScheduleDetail
from module_admin.entity.vo.production_schedule_vo import (
    ProductionScheduleModel,
    ProductionSchedulePageQueryModel,
    DeleteProductionScheduleModel,
    ProductionScheduleDetailModel,
    ProductionScheduleDetailPageQueryModel,
)
from module_admin.entity.vo.work_order_vo import WorkOrderCandidateQueryModel
from module_admin.service.work_order_candidate_helper import resolve_candidate_block


class ProductionScheduleService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: ProductionSchedulePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await ProductionScheduleDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, schedule_id: int) -> ProductionSchedule | None:
        result = await ProductionScheduleDao.get_by_id(db, schedule_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: ProductionScheduleModel) -> ProductionSchedule:
        date_str = datetime.now().strftime('%Y%m%d')
        seq = await ProductionScheduleDao.get_max_schedule_no(db, date_str)
        schedule_no = f'SC{date_str}{str(seq + 1).zfill(4)}'
        model.schedule_no = schedule_no
        model.schedule_time = datetime.now()
        result = await ProductionScheduleDao.add(db, model)
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: ProductionScheduleModel) -> None:
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'schedule_no'})
        await ProductionScheduleDao.edit(db, data)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteProductionScheduleModel) -> None:
        id_list = delete_model.ids.split(',') if delete_model.ids else []
        if id_list:
            await ProductionScheduleDao.delete(db, [int(i) for i in id_list])
            await db.commit()

    @classmethod
    async def confirm_services(cls, db: AsyncSession, schedule_id: int) -> None:
        await ProductionScheduleDao.edit(db, {'id': schedule_id, 'status': 'confirmed'})
        await db.commit()

    @classmethod
    async def cancel_services(cls, db: AsyncSession, schedule_id: int) -> None:
        await ProductionScheduleDao.edit(db, {'id': schedule_id, 'status': 'cancelled'})
        await ProductionScheduleDetailDao.delete_by_schedule_id(db, schedule_id)
        await db.commit()


class ProductionScheduleDetailService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: ProductionScheduleDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await ProductionScheduleDetailDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_list_by_schedule_id_services(cls, db: AsyncSession, schedule_id: int) -> list[ProductionScheduleDetail]:
        result = await ProductionScheduleDetailDao.get_list_by_schedule_id(db, schedule_id)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, detail_id: int) -> ProductionScheduleDetail | None:
        result = await ProductionScheduleDetailDao.get_by_id(db, detail_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: ProductionScheduleDetailModel) -> ProductionScheduleDetail:
        normalized_model = await cls._normalize_detail_model(db, model)
        result = await ProductionScheduleDetailDao.add(db, normalized_model)
        await cls._refresh_schedule_summary(db, int(normalized_model.schedule_id))
        await db.commit()
        return result

    @classmethod
    async def batch_add_services(cls, db: AsyncSession, models: list[ProductionScheduleDetailModel]) -> None:
        normalized_models: list[ProductionScheduleDetailModel] = []
        affected_schedule_ids: set[int] = set()
        for model in models:
            normalized_model = await cls._normalize_detail_model(db, model)
            normalized_models.append(normalized_model)
            if normalized_model.schedule_id is not None:
                affected_schedule_ids.add(int(normalized_model.schedule_id))
        await ProductionScheduleDetailDao.batch_add(db, normalized_models)
        for schedule_id in affected_schedule_ids:
            await cls._refresh_schedule_summary(db, schedule_id)
        await db.commit()

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: ProductionScheduleDetailModel) -> None:
        if model.id is None:
            raise ServiceException(message='排产明细ID不能为空')

        existed_detail = await ProductionScheduleDetailDao.get_by_id(db, model.id)
        if not existed_detail or existed_detail.is_deleted == 1:
            raise ServiceException(message='排产明细不存在')

        normalized_model = await cls._normalize_detail_model(db, model, existed_detail)
        data = normalized_model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await ProductionScheduleDetailDao.edit(db, data)
        if existed_detail.schedule_id is not None:
            await cls._refresh_schedule_summary(db, int(existed_detail.schedule_id))
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, ids: str) -> None:
        id_list = ids.split(',') if ids else []
        if id_list:
            detail_ids = [int(i) for i in id_list]
            affected_schedule_ids: set[int] = set()
            for detail_id in detail_ids:
                detail = await ProductionScheduleDetailDao.get_by_id(db, detail_id)
                if detail and detail.schedule_id is not None:
                    affected_schedule_ids.add(int(detail.schedule_id))
            await ProductionScheduleDetailDao.delete(db, detail_ids)
            for schedule_id in affected_schedule_ids:
                await cls._refresh_schedule_summary(db, schedule_id)
            await db.commit()

    @classmethod
    async def start_production_services(cls, db: AsyncSession, detail_id: int) -> None:
        await ProductionScheduleDetailDao.edit(db, {
            'id': detail_id,
            'status': 'running',
            'actual_start_time': datetime.now()
        })
        await db.commit()

    @classmethod
    async def complete_production_services(cls, db: AsyncSession, detail_id: int) -> None:
        await ProductionScheduleDetailDao.edit(db, {
            'id': detail_id,
            'status': 'completed',
            'actual_end_time': datetime.now()
        })
        await db.commit()

    @classmethod
    async def _normalize_detail_model(
        cls,
        db: AsyncSession,
        model: ProductionScheduleDetailModel,
        existed_detail: ProductionScheduleDetail | None = None,
    ) -> ProductionScheduleDetailModel:
        schedule_id = model.schedule_id or getattr(existed_detail, 'schedule_id', None)
        if schedule_id is None:
            raise ServiceException(message='排产计划ID不能为空')

        part_id = model.part_id or getattr(existed_detail, 'part_id', None)
        if part_id is None:
            raise ServiceException(message='请选择零件')

        part = await PartDao.get_part_by_id(db, int(part_id))
        if not part or part.is_deleted == 1:
            raise ServiceException(message='零件不存在')

        mold_id = int(part.mold_id) if part.mold_id is not None else None
        if mold_id is None:
            raise ServiceException(message=f'零件[{part.part_name or part.part_no}]未关联模具')
        if model.mold_id is not None and int(model.mold_id) != mold_id:
            raise ServiceException(message='所选零件与模具不匹配，请重新选择')

        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold or mold.is_deleted == 1:
            raise ServiceException(message='模具不存在')

        if part.process_id in (None, ''):
            raise ServiceException(message=f'零件[{part.part_name or part.part_no}]未绑定工艺')
        try:
            process_id = int(part.process_id)
        except (TypeError, ValueError) as exc:
            raise ServiceException(message=f'零件[{part.part_name or part.part_no}]的工艺ID无效') from exc

        process_operations = await ProcessDao.get_process_operations(db, process_id)
        if not process_operations:
            raise ServiceException(message=f'零件[{part.part_name or part.part_no}]的工艺未配置工序')

        operation_id = model.operation_id or getattr(existed_detail, 'operation_id', None)
        if operation_id is None:
            raise ServiceException(message='请选择工序')

        selected_operation = next(
            (item for item in process_operations if item.operation_id == int(operation_id)),
            None,
        )
        if not selected_operation:
            raise ServiceException(message='所选工序不属于当前零件工艺，请重新选择')

        hours = model.standard_time
        if hours is None:
            hours = (
                selected_operation.standard_time
                if selected_operation.standard_time is not None
                else getattr(existed_detail, 'hours', None)
            )
        if hours is None:
            hours = Decimal('0')

        return model.model_copy(
            update={
                'schedule_id': schedule_id,
                'mold_id': mold_id,
                'mold_no': mold.mold_no,
                'mold_name': mold.mold_name,
                'part_id': int(part.id),
                'part_no': part.part_no,
                'part_name': part.part_name,
                'process_id': process_id,
                'process_name': part.process_name,
                'operation_id': int(selected_operation.operation_id),
                'operation_name': selected_operation.operation_name,
                'hours': hours,
                'status': model.status or getattr(existed_detail, 'status', None) or 'pending',
            }
        )

    @classmethod
    async def _refresh_schedule_summary(cls, db: AsyncSession, schedule_id: int) -> None:
        details = await ProductionScheduleDetailDao.get_list_by_schedule_id(db, schedule_id)
        total_molds = len({int(item.mold_id) for item in details if item.mold_id is not None})
        total_hours = sum(Decimal(str(item.hours or 0)) for item in details)
        await ProductionScheduleDao.edit(
            db,
            {
                'id': schedule_id,
                'total_molds': total_molds,
                'total_hours': total_hours,
            },
        )


class MoldForScheduleService:
    @classmethod
    async def get_material_complete_molds_services(cls, db: AsyncSession) -> list[dict[str, Any]]:
        candidate_rows = await WorkOrderDao.get_work_order_candidates(db, WorkOrderCandidateQueryModel())
        mold_map: dict[int, dict[str, Any]] = {}
        for item in candidate_rows:
            selectable, _, _ = resolve_candidate_block(
                bom_count=int(item.get('bomCount') or 0),
                shortage_item_count=int(item.get('shortageItemCount') or 0),
                process_id=item.get('processId'),
                operation_count=int(item.get('operationCount') or 0),
                part_id=item.get('partId'),
                ignore_open_work_order=True,
            )
            if not selectable or item.get('moldId') is None:
                continue

            mold_id = int(item['moldId'])
            mold_info = mold_map.setdefault(
                mold_id,
                {
                    'id': mold_id,
                    'moldId': mold_id,
                    'moldNo': item.get('moldNo'),
                    'moldName': item.get('moldName'),
                    'projectId': None,
                    'projectName': None,
                    'materialComplete': item.get('materialComplete'),
                    'materialCompleteDate': item.get('materialCompleteDate'),
                    'priority': item.get('moldPriority'),
                    'plannedEndTime': item.get('plannedEndTime'),
                    'status': 'ready',
                    'parts': [],
                    'selectablePartCount': 0,
                },
            )
            mold_info['parts'].append(
                {
                    'id': item.get('partId'),
                    'partId': item.get('partId'),
                    'partNo': item.get('partNo'),
                    'partName': item.get('partName'),
                    'processId': item.get('processId'),
                    'processName': item.get('processName'),
                    'operationCount': item.get('operationCount'),
                    'bomVersion': item.get('bomVersion'),
                    'bomScope': item.get('bomScope'),
                    'bomScopeLabel': item.get('bomScopeLabel'),
                }
            )
            mold_info['selectablePartCount'] += 1

        molds = list(mold_map.values())
        for mold in molds:
            mold['parts'].sort(key=lambda item: (item.get('partNo') or '', item.get('partId') or 0))
        molds.sort(
            key=lambda item: (
                -(int(item.get('priority') or 0)),
                item.get('materialCompleteDate') or datetime.max,
                item.get('moldNo') or '',
            )
        )
        return molds
