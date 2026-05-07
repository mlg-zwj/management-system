from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.equipment_dao import EquipmentDao
from module_admin.dao.production_exception_dao import ProductionExceptionDao
from module_admin.dao.production_exception_machine_fault_dao import ProductionExceptionMachineFaultDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.vo.production_exception_vo import (
    ProductionExceptionActionModel,
    ProductionExceptionListQueryModel,
    ProductionExceptionMachineFaultModel,
    ProductionExceptionModel,
    ProductionExceptionSaveModel,
)
from module_admin.service.work_order_service import WorkOrderService


class ProductionExceptionService:
    LEVELS = {'urgent', 'important', 'normal'}
    ACTIONS = {'process', 'progress', 'close'}
    HANDLE_TYPES = {'manual_followup', 'auto_schedule', 'work_order_reschedule'}
    AUTO_PROCESSING_HANDLE_TYPES = {'work_order_reschedule'}
    AUTO_PROCESSING_RESOLUTION = '已自动触发工单重排，待人工确认关闭'

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return (value or '').strip()

    @staticmethod
    def _parse_int(value: Any) -> int | None:
        if value in (None, ''):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _normalize_handle_type(cls, value: str | None) -> str:
        handle_type = cls._clean_text(value).lower() or 'manual_followup'
        if handle_type not in cls.HANDLE_TYPES:
            raise ServiceException(message='处理类型不合法')
        return handle_type

    @classmethod
    def _resolve_initial_status(cls, handle_type: str) -> str:
        return 'processing' if handle_type in cls.AUTO_PROCESSING_HANDLE_TYPES else 'open'

    @classmethod
    def _resolve_initial_resolution(cls, handle_type: str) -> str | None:
        if handle_type in cls.AUTO_PROCESSING_HANDLE_TYPES:
            return cls.AUTO_PROCESSING_RESOLUTION
        return None

    @classmethod
    def _build_result(
        cls, row: Any, machine_fault_detail: ProductionExceptionMachineFaultModel | None = None
    ) -> dict[str, Any]:
        result = ProductionExceptionModel.model_validate(row).model_dump(by_alias=True)
        if machine_fault_detail is not None:
            result['machineFaultDetail'] = machine_fault_detail.model_dump(by_alias=True)
        return result

    @classmethod
    async def _get_machine_fault_detail(
        cls, db: AsyncSession, exception_id: int
    ) -> ProductionExceptionMachineFaultModel | None:
        detail = await ProductionExceptionMachineFaultDao.get_machine_fault_by_exception_id(db, exception_id)
        if not detail:
            return None
        return ProductionExceptionMachineFaultModel.model_validate(detail)

    @classmethod
    async def _build_detail_result(cls, db: AsyncSession, row: Any) -> dict[str, Any]:
        machine_fault_detail = None
        if getattr(row, 'type', None) == 'machine_fault' and getattr(row, 'id', None) is not None:
            machine_fault_detail = await cls._get_machine_fault_detail(db, int(row.id))
        return cls._build_result(row, machine_fault_detail)

    @classmethod
    async def _prepare_machine_fault_detail(cls, db: AsyncSession, payload: ProductionExceptionSaveModel) -> dict[str, Any]:
        detail = payload.machine_fault_detail
        if not detail:
            raise ServiceException(message='机台故障必须选择主资源并填写故障时间')

        resource_id = cls._clean_text(detail.resource_id)
        if not resource_id:
            raise ServiceException(message='请选择故障设备')

        resource = await EquipmentDao.get_resource_equipment_by_name(db, resource_id)
        if not resource:
            raise ServiceException(message='所选主资源不存在或已失效')

        fault_start_time = detail.fault_start_time
        fault_end_time = detail.fault_end_time
        if not fault_start_time or not fault_end_time:
            raise ServiceException(message='请完整填写故障开始时间和结束时间')
        if fault_end_time < fault_start_time:
            raise ServiceException(message='故障结束时间不能早于开始时间')

        resource_name = cls._clean_text(getattr(resource, 'description', None)) or str(resource.name)
        downtime_minutes = max(int((fault_end_time - fault_start_time).total_seconds() // 60), 0)
        affected_resource = resource_name if resource_name == str(resource.name) else f'{resource.name} / {resource_name}'

        return {
            'resource_id': str(resource.name),
            'resource_name': resource_name,
            'fault_start_time': fault_start_time,
            'fault_end_time': fault_end_time,
            'downtime_minutes': downtime_minutes,
            'remark': cls._clean_text(detail.remark) or None,
            'affected_resource': affected_resource,
        }

    @classmethod
    async def get_production_exception_list_services(
        cls, db: AsyncSession, query: ProductionExceptionListQueryModel
    ) -> list[dict[str, Any]]:
        rows = await ProductionExceptionDao.get_production_exception_list(db, query)
        return [cls._build_result(item) for item in rows]

    @classmethod
    async def get_production_exception_detail_services(cls, db: AsyncSession, exception_id: int) -> dict[str, Any]:
        row = await ProductionExceptionDao.get_production_exception_by_id(db, exception_id)
        if not row:
            raise ServiceException(message='生产异常记录不存在')
        return await cls._build_detail_result(db, row)

    @classmethod
    async def add_production_exception_services(
        cls, db: AsyncSession, payload: ProductionExceptionSaveModel
    ) -> dict[str, Any]:
        exception_type = cls._clean_text(payload.type)
        if not exception_type:
            raise ServiceException(message='异常类型不能为空')

        description = cls._clean_text(payload.description)
        if not description:
            raise ServiceException(message='异常描述不能为空')

        level = cls._clean_text(payload.level).lower() or 'normal'
        if level not in cls.LEVELS:
            raise ServiceException(message='异常等级不合法')

        handle_type = cls._normalize_handle_type(payload.handle_type)
        work_order_id = cls._parse_int(payload.work_order_id)
        work_id = cls._clean_text(payload.work_id) or None
        part_id = cls._clean_text(payload.part_id) or None
        affected_resource = cls._clean_text(payload.affected_resource) or None
        machine_fault_detail_payload: dict[str, Any] | None = None
        source_work_order = None

        if exception_type == 'machine_fault':
            machine_fault_detail_payload = await cls._prepare_machine_fault_detail(db, payload)
            affected_resource = machine_fault_detail_payload['affected_resource']
        if handle_type == 'work_order_reschedule':
            if work_order_id is not None:
                source_work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
            if source_work_order is None and work_id:
                source_work_order = await WorkOrderDao.get_work_order_by_order_no(db, work_id)
            if not source_work_order:
                raise ServiceException(message='未找到对应工单，无法自动重排')
            work_order_id = int(getattr(source_work_order, 'id'))
            work_id = cls._clean_text(getattr(source_work_order, 'order_no', None)) or work_id

        now = datetime.now()
        model = ProductionExceptionModel(
            type=exception_type,
            level=level,
            work_order_id=work_order_id,
            work_id=work_id,
            part_id=part_id,
            affected_resource=affected_resource,
            description=description,
            est_hours=payload.est_hours,
            handle_type=handle_type,
            status=cls._resolve_initial_status(handle_type),
            resolution=cls._resolve_initial_resolution(handle_type),
            source='manual',
            created_at=now,
            lastmodified=now,
        )
        row = await ProductionExceptionDao.add_production_exception_dao(db, model)
        new_exception_id = int(row.id)

        if machine_fault_detail_payload:
            await ProductionExceptionMachineFaultDao.add_machine_fault_dao(
                db,
                ProductionExceptionMachineFaultModel(
                    exception_id=new_exception_id,
                    resource_id=machine_fault_detail_payload['resource_id'],
                    resource_name=machine_fault_detail_payload['resource_name'],
                    fault_start_time=machine_fault_detail_payload['fault_start_time'],
                    fault_end_time=machine_fault_detail_payload['fault_end_time'],
                    downtime_minutes=machine_fault_detail_payload['downtime_minutes'],
                    remark=machine_fault_detail_payload['remark'],
                    created_at=now,
                ),
            )

        if handle_type == 'work_order_reschedule' and source_work_order and getattr(source_work_order, 'id', None) is not None:
            await WorkOrderService.auto_reschedule_work_order_services(
                db,
                order_id=int(source_work_order.id),
                request_reason=description,
                target_part_no=part_id,
            )

        await db.commit()

        latest = await ProductionExceptionDao.get_production_exception_by_id(db, new_exception_id)
        if not latest:
            raise ServiceException(message='生产异常记录不存在')
        return await cls._build_detail_result(db, latest)

    @classmethod
    async def action_production_exception_services(
        cls,
        db: AsyncSession,
        payload: ProductionExceptionActionModel,
        current_user_name: str | None = None,
    ) -> dict[str, Any]:
        action = cls._clean_text(payload.action).lower()
        if action not in cls.ACTIONS:
            raise ServiceException(message='动作仅支持 process、progress、close')

        row = await ProductionExceptionDao.get_production_exception_by_id(db, payload.id)
        if not row:
            raise ServiceException(message='生产异常记录不存在')

        handler = cls._clean_text(payload.handler) or row.handler or cls._clean_text(current_user_name) or '系统'
        resolution = cls._clean_text(payload.resolution)
        if not resolution:
            resolution = '已处理完成' if action == 'close' else '处理中'

        update_payload = {
            'handler': handler,
            'resolution': resolution,
        }
        if action == 'close':
            update_payload['status'] = 'closed'
            update_payload['closed_at'] = datetime.now()
        else:
            update_payload['status'] = 'processing'
            update_payload['closed_at'] = None

        await ProductionExceptionDao.edit_production_exception_dao(db, payload.id, update_payload)
        await db.commit()

        latest = await ProductionExceptionDao.get_production_exception_by_id(db, payload.id)
        if not latest:
            raise ServiceException(message='生产异常记录不存在')
        return await cls._build_detail_result(db, latest)

    @classmethod
    async def delete_production_exception_services(cls, db: AsyncSession, exception_ids: str) -> None:
        id_list: list[int] = []
        for raw_id in str(exception_ids or '').split(','):
            raw_text = raw_id.strip()
            if not raw_text:
                continue
            try:
                id_list.append(int(raw_text))
            except ValueError as exc:
                raise ServiceException(message='异常记录ID格式不正确') from exc
        id_list = list(dict.fromkeys(id_list))
        if not id_list:
            raise ServiceException(message='请选择需要删除的异常记录')

        existing_rows = [await ProductionExceptionDao.get_production_exception_by_id(db, exception_id) for exception_id in id_list]
        if any(row is None for row in existing_rows):
            raise ServiceException(message='生产异常记录不存在')

        await ProductionExceptionMachineFaultDao.delete_machine_fault_by_exception_ids(db, id_list)
        await ProductionExceptionDao.delete_production_exception_dao(db, id_list)
        await db.commit()
