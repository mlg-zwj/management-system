import json
from datetime import datetime
from typing import Any

from sqlalchemy import desc, or_, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.equipment_dao import EquipmentDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.production_exception_dao import ProductionExceptionDao
from module_admin.dao.production_exception_machine_fault_dao import ProductionExceptionMachineFaultDao
from module_admin.dao.production_exception_trace_dao import ProductionExceptionTraceDao
from module_admin.dao.repair_order_dao import RepairOrderDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.production_exception_do import ProductionException
from module_admin.entity.do.production_exception_trace_do import ProductionExceptionTrace
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
    PurchaseSupplierDeliveryException,
)
from module_admin.entity.do.repair_order_do import RepairOrder
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.production_exception_vo import (
    ExceptionCenterQueryModel,
    PartStateQueryModel,
    ProductionExceptionActionModel,
    ProductionExceptionCreateRepairModel,
    ProductionExceptionListQueryModel,
    ProductionExceptionMachineFaultModel,
    ProductionExceptionModel,
    ProductionExceptionSaveModel,
    ProductionExceptionSourceLineQueryModel,
    ProductionExceptionTraceQueryModel,
)
from module_admin.entity.vo.repair_order_vo import RepairOrderModel
from module_admin.service.repair_order_service import RepairOrderService
from module_admin.service.work_order_service import WorkOrderService


class ProductionExceptionService:
    LEVELS = {'urgent', 'important', 'normal'}
    ACTIONS = {'edit', 'process', 'progress', 'close'}
    HANDLE_TYPES = {'manual_followup', 'auto_schedule', 'work_order_reschedule'}
    AUTO_PROCESSING_HANDLE_TYPES = {'work_order_reschedule'}
    AUTO_PROCESSING_RESOLUTION = '已自动触发工单重排，待人工确认关闭'
    PURCHASE_ROLE_KEYS = {'entrust_purchaser', 'entrust_purchase_manager'}
    PURCHASE_OUTSOURCE_SOURCE_TYPES = ('purchase', 'material', 'hardware', 'outsourcing')

    SOURCE_LABELS = {
        'design': '设计异常 / 设变',
        'purchase': '采购异常',
        'material': '原材料异常',
        'hardware': '五金件异常',
        'warehouse': '仓库签收异常',
        'outsourcing': '委外异常',
        'quality': '内部质量异常',
        'production': '生产异常',
        'assembly': '装配异常',
        'trial': '试模异常',
        'scrap_rework': '零件报废 / 返修',
        'manual': '人工跟进',
    }

    STATUS_LABELS = {
        'open': '待处理',
        'processing': '处理中',
        'closed': '已关闭',
        'pending_arrival_confirm': '待到货确认',
        'partial_arrival_confirmed': '部分到货确认',
        'arrival_confirmed': '已到货确认',
        'pending_ship': '待发货',
        'shipping': '运输中',
        'partial_received': '部分收货',
        'received': '已收货',
        'pending_inbound': '待入库',
        'pending_quality': '待质检',
        'qualified': '合格',
        'unqualified': '不合格',
        'in_purchase': '采购中',
        'in_outsource': '委外中',
        'in_production': '加工中',
        'completed': '已完成',
        'cancelled': '已取消',
        'abnormal': '异常中',
        'created': '已创建',
    }

    WORK_ORDER_STATUS_LABELS = {
        0: '待开工',
        1: '进行中',
        2: '暂停',
        3: '已完成',
        4: '已关闭',
        5: '待质检',
    }

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return (value or '').strip()

    @staticmethod
    def _dt(value: Any) -> str | None:
        return value.isoformat(sep=' ', timespec='seconds') if isinstance(value, datetime) else None

    @staticmethod
    def _json_dumps(value: Any) -> str | None:
        if value in (None, ''):
            return None
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False, default=str)

    @classmethod
    def _normalize_source_type(cls, value: str | None, exception_type: str | None = None) -> str:
        source_type = cls._clean_text(value).lower()
        if source_type:
            return source_type
        type_value = cls._clean_text(exception_type).lower()
        if type_value in {'scrap', 'rework'}:
            return 'scrap_rework'
        if type_value in {'machine_fault', 'tool_broken', 'tool_incompatible', 'material_short', 'quality_issue', 'delay'}:
            return 'production'
        return 'manual'

    @classmethod
    def _source_label(cls, value: str | None) -> str:
        return cls.SOURCE_LABELS.get(cls._clean_text(value), value or '未分类')

    @classmethod
    def _status_label(cls, value: str | None) -> str:
        return cls.STATUS_LABELS.get(cls._clean_text(value), value or '-')

    @classmethod
    def _part_no(cls, row: Any) -> str | None:
        return cls._clean_text(getattr(row, 'part_no', None)) or cls._clean_text(getattr(row, 'part_id', None)) or None

    @staticmethod
    def _number(value: Any) -> float | None:
        if value in (None, ''):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _repair_status_label(cls, value: Any) -> str:
        return {
            1: '草稿',
            2: '待审批',
            3: '处理中',
            4: '待验收',
            5: '已完成',
            6: '已关闭',
        }.get(cls._parse_int(value), str(value or '-'))

    @classmethod
    def _work_order_status_label(cls, value: Any) -> str:
        return cls.WORK_ORDER_STATUS_LABELS.get(cls._parse_int(value), str(value or '-'))

    @classmethod
    def _business_sub_status(cls, source_type: str, status: str | None) -> str:
        if status == 'closed':
            return '已闭环'
        return {
            'purchase': '采购处理中',
            'warehouse': '仓库处理中',
            'outsourcing': '委外处理中',
            'production': '生产处理中',
            'scrap_rework': '返修/报废处理中',
            'design': '设计评审中',
            'trial': '试模处理中',
            'assembly': '装配处理中',
        }.get(source_type, '待分流')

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
        if not result.get('partNo'):
            result['partNo'] = result.get('partId')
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
        result = cls._build_result(row, machine_fault_detail)
        if getattr(row, 'id', None) is not None:
            traces = await ProductionExceptionTraceDao.get_traces_by_exception_id(db, int(row.id))
            result['history'] = [cls._build_trace_item(item) for item in traces]
        return result

    @classmethod
    def _build_trace_item(cls, row: Any) -> dict[str, Any]:
        return {
            'id': getattr(row, 'id', None),
            'exceptionId': getattr(row, 'exception_id', None),
            'eventType': getattr(row, 'event_type', None),
            'eventName': getattr(row, 'event_name', None),
            'eventTime': cls._dt(getattr(row, 'created_at', None)),
            'sourceType': getattr(row, 'source_type', None),
            'sourceModule': getattr(row, 'source_module', None),
            'projectNo': getattr(row, 'project_no', None),
            'moldNo': getattr(row, 'mold_no', None),
            'partNo': getattr(row, 'part_no', None),
            'relatedDocType': getattr(row, 'related_doc_type', None),
            'relatedDocNo': getattr(row, 'related_doc_no', None),
            'relatedDocId': getattr(row, 'related_doc_id', None),
            'relatedDocLineId': getattr(row, 'related_doc_line_id', None),
            'affectedQty': cls._number(getattr(row, 'affected_qty', None)),
            'unit': getattr(row, 'unit', None),
            'batchNo': getattr(row, 'batch_no', None),
            'objectType': getattr(row, 'object_type', None),
            'objectNo': getattr(row, 'object_no', None),
            'beforeStatus': getattr(row, 'before_status', None),
            'afterStatus': getattr(row, 'after_status', None),
            'beforeSubStatus': getattr(row, 'before_sub_status', None),
            'afterSubStatus': getattr(row, 'after_sub_status', None),
            'ownerDept': getattr(row, 'owner_dept', None),
            'ownerUser': getattr(row, 'owner_user', None),
            'operator': getattr(row, 'operator', None),
            'content': getattr(row, 'content', None),
            'evidence': getattr(row, 'evidence', None),
        }

    @classmethod
    async def _write_exception_trace(
        cls,
        db: AsyncSession,
        *,
        exception_id: int,
        event_type: str,
        event_name: str,
        payload: dict[str, Any],
        operator: str | None = None,
    ) -> None:
        await ProductionExceptionTraceDao.add_trace_dao(
            db,
            ProductionExceptionTrace(
                exception_id=exception_id,
                event_type=event_type,
                event_name=event_name,
                source_type=payload.get('source_type'),
                source_module=payload.get('source_module'),
                project_no=payload.get('project_no'),
                mold_no=payload.get('mold_no'),
                part_no=payload.get('part_no'),
                related_doc_type=payload.get('related_doc_type'),
                related_doc_no=payload.get('related_doc_no'),
                related_doc_id=payload.get('related_doc_id'),
                related_doc_line_id=payload.get('related_doc_line_id'),
                affected_qty=payload.get('affected_qty'),
                unit=payload.get('unit'),
                batch_no=payload.get('batch_no'),
                object_type=payload.get('object_type'),
                object_no=payload.get('object_no'),
                before_status=payload.get('before_status'),
                after_status=payload.get('after_status'),
                before_sub_status=payload.get('before_sub_status'),
                after_sub_status=payload.get('after_sub_status'),
                owner_dept=payload.get('owner_dept'),
                owner_user=payload.get('owner_user'),
                operator=operator,
                content=payload.get('content'),
                evidence=cls._json_dumps(payload.get('evidence')),
                created_at=payload.get('created_at') or datetime.now(),
            ),
        )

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
        cls,
        db: AsyncSession,
        query: ProductionExceptionListQueryModel,
        *,
        current_user_id: int | None = None,
        partner_id: int | None = None,
        role_keys: list[str] | None = None,
        is_admin: bool = False,
    ) -> list[dict[str, Any]]:
        access_scope = await cls._resolve_list_access_scope(
            db,
            current_user_id=current_user_id,
            partner_id=partner_id,
            role_keys=role_keys or [],
            is_admin=is_admin,
        )
        rows = await ProductionExceptionDao.get_production_exception_list(
            db,
            query,
            created_by_user_id=access_scope.get('created_by_user_id'),
            allowed_source_types=access_scope.get('allowed_source_types'),
        )
        return [cls._build_result(item) for item in rows]

    @classmethod
    async def _resolve_list_access_scope(
        cls,
        db: AsyncSession,
        *,
        current_user_id: int | None,
        partner_id: int | None,
        role_keys: list[str],
        is_admin: bool,
    ) -> dict[str, Any]:
        if is_admin or 'entrust_admin' in role_keys:
            return {}

        supplier = await cls._resolve_supplier(db, current_user_id, partner_id)
        if supplier is not None:
            return {'created_by_user_id': current_user_id}

        if cls.PURCHASE_ROLE_KEYS.intersection(role_keys):
            return {'allowed_source_types': list(cls.PURCHASE_OUTSOURCE_SOURCE_TYPES)}

        return {}

    @classmethod
    async def _resolve_supplier(
        cls, db: AsyncSession, current_user_id: int | None, partner_id: int | None
    ):
        if not current_user_id:
            return None
        from module_entrust.service.supplier_service import SupplierService

        return await SupplierService.resolve_supplier_for_user(db, current_user_id, partner_id)

    @classmethod
    async def _resolve_supplier_order_nos(
        cls, db: AsyncSession, current_user_id: int | None, partner_id: int | None
    ) -> list[str] | None:
        supplier = await cls._resolve_supplier(db, current_user_id, partner_id)
        if not supplier:
            return None
        from module_entrust.entity.do.entrust_do import EntrustOutsourceOrder

        order_nos = (
            await db.execute(
                select(EntrustOutsourceOrder.order_no).where(EntrustOutsourceOrder.supplier_id == supplier.id)
            )
        ).scalars().all()
        return [str(item).strip() for item in order_nos if str(item or '').strip()]

    @classmethod
    async def _ensure_can_access_exception(
        cls,
        db: AsyncSession,
        row: ProductionException,
        *,
        current_user_id: int | None,
        partner_id: int | None,
        role_keys: list[str] | None = None,
        is_admin: bool = False,
    ) -> None:
        access_scope = await cls._resolve_list_access_scope(
            db,
            current_user_id=current_user_id,
            partner_id=partner_id,
            role_keys=role_keys or [],
            is_admin=is_admin,
        )
        if not access_scope:
            return

        created_by_user_id = access_scope.get('created_by_user_id')
        if created_by_user_id is not None:
            if int(getattr(row, 'created_by', 0) or 0) != int(created_by_user_id):
                raise ServiceException(message='无权访问该异常记录')
            return

        allowed_source_types = access_scope.get('allowed_source_types') or []
        source_type = cls._clean_text(getattr(row, 'source_type', None))
        if source_type not in allowed_source_types:
            raise ServiceException(message='无权访问该异常记录')

    @classmethod
    async def get_production_exception_detail_services(
        cls,
        db: AsyncSession,
        exception_id: int,
        *,
        current_user_id: int | None = None,
        partner_id: int | None = None,
        role_keys: list[str] | None = None,
        is_admin: bool = False,
    ) -> dict[str, Any]:
        row = await ProductionExceptionDao.get_production_exception_by_id(db, exception_id)
        if not row:
            raise ServiceException(message='生产异常记录不存在')
        await cls._ensure_can_access_exception(
            db,
            row,
            current_user_id=current_user_id,
            partner_id=partner_id,
            role_keys=role_keys,
            is_admin=is_admin,
        )
        return await cls._build_detail_result(db, row)

    @classmethod
    async def add_production_exception_services(
        cls,
        db: AsyncSession,
        payload: ProductionExceptionSaveModel,
        *,
        current_user_id: int | None = None,
        partner_id: int | None = None,
        auto_commit: bool = True,
    ) -> dict[str, Any]:
        await ProductionExceptionDao.ensure_schema(db)
        supplier_order_nos = await cls._resolve_supplier_order_nos(db, current_user_id, partner_id)
        if supplier_order_nos is not None:
            related_doc_no = cls._clean_text(payload.related_doc_no)
            if related_doc_no and related_doc_no not in supplier_order_nos:
                raise ServiceException(message='只能上报自己委外工单的异常')
            payload = payload.model_copy(
                update={
                    'source_type': 'outsourcing',
                    'related_doc_type': payload.related_doc_type or 'outsourcing_order',
                }
            )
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
        part_no = cls._clean_text(payload.part_no) or cls._clean_text(payload.part_id) or None
        part_id = part_no
        project_no = cls._clean_text(payload.project_no) or None
        mold_no = cls._clean_text(payload.mold_no) or None
        affected_resource = cls._clean_text(payload.affected_resource) or None
        source_type = cls._normalize_source_type(payload.source_type, exception_type)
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
        elif work_order_id is not None:
            source_work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        elif work_id:
            source_work_order = await WorkOrderDao.get_work_order_by_order_no(db, work_id)

        if source_work_order is not None:
            project_no = project_no or cls._clean_text(getattr(source_work_order, 'project_no', None)) or None
            mold_no = mold_no or cls._clean_text(getattr(source_work_order, 'mold_no', None)) or None
            part_no = part_no or cls._clean_text(getattr(source_work_order, 'part_no', None)) or None
            part_id = part_no

        now = datetime.now()
        related_doc_type = cls._clean_text(payload.related_doc_type) or ('work_order' if work_id else None)
        related_doc_no = cls._clean_text(payload.related_doc_no) or work_id
        unit = cls._clean_text(payload.unit) or ('件' if payload.affected_qty is not None else None)
        model = ProductionExceptionModel(
            type=exception_type,
            level=level,
            work_order_id=work_order_id,
            work_id=work_id,
            part_id=part_id,
            part_no=part_no,
            project_no=project_no,
            mold_no=mold_no,
            drawing_no=cls._clean_text(payload.drawing_no) or None,
            drawing_version=cls._clean_text(payload.drawing_version) or None,
            source_type=source_type,
            source_module=cls._clean_text(payload.source_module) or source_type,
            related_doc_type=related_doc_type,
            related_doc_no=related_doc_no,
            related_doc_id=cls._parse_int(payload.related_doc_id),
            related_doc_line_id=cls._parse_int(payload.related_doc_line_id),
            affected_qty=payload.affected_qty,
            unit=unit,
            batch_no=cls._clean_text(payload.batch_no) or None,
            object_type=cls._clean_text(payload.object_type) or ('part' if (mold_no or part_no) else None),
            object_no=cls._clean_text(payload.object_no) or part_no or mold_no,
            owner_dept=cls._clean_text(payload.owner_dept) or None,
            owner_user=cls._clean_text(payload.owner_user) or None,
            sub_status=cls._clean_text(payload.sub_status) or cls._business_sub_status(source_type, None),
            need_repair=payload.need_repair,
            need_remold=payload.need_remold,
            need_plan=payload.need_plan,
            affected_resource=affected_resource,
            description=description,
            est_hours=payload.est_hours,
            handle_type=handle_type,
            status=cls._resolve_initial_status(handle_type),
            resolution=cls._resolve_initial_resolution(handle_type),
            attachments=cls._clean_text(payload.attachments) or None,
            source='manual',
            created_by=current_user_id,
            created_at=now,
            lastmodified=now,
        )
        row = await ProductionExceptionDao.add_production_exception_dao(db, model)
        new_exception_id = int(row.id)

        await cls._write_exception_trace(
            db,
            exception_id=new_exception_id,
            event_type='created',
            event_name='寮傚父寤虹珛',
            payload={
                'source_type': source_type,
                'source_module': model.source_module,
                'project_no': project_no,
                'mold_no': mold_no,
                'part_no': part_no,
                'related_doc_type': model.related_doc_type,
                'related_doc_no': model.related_doc_no,
                'related_doc_id': model.related_doc_id,
                'related_doc_line_id': model.related_doc_line_id,
                'affected_qty': model.affected_qty,
                'unit': model.unit,
                'batch_no': model.batch_no,
                'object_type': model.object_type,
                'object_no': model.object_no,
                'before_status': None,
                'after_status': model.status,
                'before_sub_status': None,
                'after_sub_status': model.sub_status,
                'owner_dept': model.owner_dept,
                'owner_user': model.owner_user,
                'content': description,
                'evidence': {
                    'handleType': handle_type,
                    'needRepair': payload.need_repair,
                    'needRemold': payload.need_remold,
                    'needPlan': payload.need_plan,
                    'attachments': model.attachments,
                },
                'created_at': now,
            },
            operator=model.owner_user or model.handler or '系统',
        )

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
                target_part_no=part_no,
            )

        await cls._write_exception_trace(
            db,
            exception_id=new_exception_id,
            event_type='accepted' if handle_type != 'work_order_reschedule' else 'auto_schedule',
            event_name='寮傚父鍙楃悊' if handle_type != 'work_order_reschedule' else '寮傚父鑷姩閫氱煡',
            payload={
                'source_type': source_type,
                'source_module': model.source_module,
                'project_no': project_no,
                'mold_no': mold_no,
                'part_no': part_no,
                'related_doc_type': model.related_doc_type,
                'related_doc_no': model.related_doc_no,
                'related_doc_id': model.related_doc_id,
                'related_doc_line_id': model.related_doc_line_id,
                'affected_qty': model.affected_qty,
                'unit': model.unit,
                'batch_no': model.batch_no,
                'object_type': model.object_type,
                'object_no': model.object_no,
                'before_status': 'open',
                'after_status': model.status,
                'before_sub_status': None,
                'after_sub_status': model.sub_status,
                'owner_dept': model.owner_dept,
                'owner_user': model.owner_user,
                'content': model.description,
                'evidence': {'handleType': handle_type, 'resolution': model.resolution},
                'created_at': now,
            },
            operator=model.owner_user or '系统',
        )

        if auto_commit:
            await db.commit()
        else:
            await db.flush()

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
        *,
        current_user_id: int | None = None,
        partner_id: int | None = None,
        role_keys: list[str] | None = None,
        is_admin: bool = False,
    ) -> dict[str, Any]:
        action = cls._clean_text(payload.action).lower()
        if action not in cls.ACTIONS:
            raise ServiceException(message='动作仅支持 edit、process、progress、close')

        row = await ProductionExceptionDao.get_production_exception_by_id(db, payload.id)
        if not row:
            raise ServiceException(message='生产异常记录不存在')
        await cls._ensure_can_access_exception(
            db,
            row,
            current_user_id=current_user_id,
            partner_id=partner_id,
            role_keys=role_keys,
            is_admin=is_admin,
        )
        if await cls._resolve_supplier(db, current_user_id, partner_id) is not None:
            raise ServiceException(message='加工方无权处理异常记录')
        if action == 'edit':
            latest = await cls._edit_production_exception_info_services(db, row, payload, current_user_name)
            return await cls._build_detail_result(db, latest)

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

        before_status = getattr(row, 'status', None)
        before_sub_status = getattr(row, 'sub_status', None)
        await ProductionExceptionDao.edit_production_exception_dao(db, payload.id, update_payload)

        await cls._write_exception_trace(
            db,
            exception_id=payload.id,
            event_type=action,
            event_name='寮傚父澶勭悊' if action != 'close' else '寮傚父鍏抽棴',
            payload={
                'source_type': getattr(row, 'source_type', None),
                'source_module': getattr(row, 'source_module', None),
                'project_no': getattr(row, 'project_no', None),
                'mold_no': getattr(row, 'mold_no', None),
                'part_no': cls._part_no(row),
                'related_doc_type': getattr(row, 'related_doc_type', None),
                'related_doc_no': getattr(row, 'related_doc_no', None),
                'related_doc_id': getattr(row, 'related_doc_id', None),
                'related_doc_line_id': getattr(row, 'related_doc_line_id', None),
                'affected_qty': getattr(row, 'affected_qty', None),
                'unit': getattr(row, 'unit', None),
                'batch_no': getattr(row, 'batch_no', None),
                'object_type': getattr(row, 'object_type', None),
                'object_no': getattr(row, 'object_no', None),
                'before_status': before_status,
                'after_status': update_payload['status'],
                'before_sub_status': before_sub_status,
                'after_sub_status': getattr(row, 'sub_status', None),
                'owner_dept': getattr(row, 'owner_dept', None),
                'owner_user': getattr(row, 'owner_user', None),
                'content': resolution,
                'evidence': {'action': action, 'handler': handler},
                'created_at': datetime.now(),
            },
            operator=handler,
        )
        await db.commit()

        latest = await ProductionExceptionDao.get_production_exception_by_id(db, payload.id)
        if not latest:
            raise ServiceException(message='生产异常记录不存在')
        return await cls._build_detail_result(db, latest)

    @classmethod
    async def _edit_production_exception_info_services(
        cls,
        db: AsyncSession,
        row: ProductionException,
        payload: ProductionExceptionActionModel,
        current_user_name: str | None = None,
    ) -> ProductionException:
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
        part_no = cls._clean_text(payload.part_no) or cls._clean_text(payload.part_id) or None
        part_id = part_no
        project_no = cls._clean_text(payload.project_no) or None
        mold_no = cls._clean_text(payload.mold_no) or None
        affected_resource = cls._clean_text(payload.affected_resource) or None
        source_type = cls._normalize_source_type(payload.source_type, exception_type)
        source_work_order = None
        machine_fault_detail_payload: dict[str, Any] | None = None

        if exception_type == 'machine_fault':
            machine_fault_detail_payload = await cls._prepare_machine_fault_detail(db, payload)
            affected_resource = machine_fault_detail_payload['affected_resource']

        if work_order_id is not None:
            source_work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        elif work_id:
            source_work_order = await WorkOrderDao.get_work_order_by_order_no(db, work_id)

        if source_work_order is not None:
            work_order_id = int(getattr(source_work_order, 'id'))
            work_id = cls._clean_text(getattr(source_work_order, 'order_no', None)) or work_id
            project_no = project_no or cls._clean_text(getattr(source_work_order, 'project_no', None)) or None
            mold_no = mold_no or cls._clean_text(getattr(source_work_order, 'mold_no', None)) or None
            part_no = part_no or cls._clean_text(getattr(source_work_order, 'part_no', None)) or None
            part_id = part_no

        related_doc_type = cls._clean_text(payload.related_doc_type) or ('work_order' if work_id else None)
        related_doc_no = cls._clean_text(payload.related_doc_no) or work_id
        unit = cls._clean_text(payload.unit) or ('件' if payload.affected_qty is not None else None)

        update_payload = {
            'type': exception_type,
            'level': level,
            'work_order_id': work_order_id,
            'work_id': work_id,
            'part_id': part_id,
            'part_no': part_no,
            'project_no': project_no,
            'mold_no': mold_no,
            'drawing_no': cls._clean_text(payload.drawing_no) or None,
            'drawing_version': cls._clean_text(payload.drawing_version) or None,
            'source_type': source_type,
            'source_module': cls._clean_text(payload.source_module) or source_type,
            'related_doc_type': related_doc_type,
            'related_doc_no': related_doc_no,
            'related_doc_id': cls._parse_int(payload.related_doc_id),
            'related_doc_line_id': cls._parse_int(payload.related_doc_line_id),
            'affected_qty': payload.affected_qty,
            'unit': unit,
            'batch_no': cls._clean_text(payload.batch_no) or None,
            'object_type': cls._clean_text(payload.object_type) or ('part' if (mold_no or part_no) else None),
            'object_no': cls._clean_text(payload.object_no) or part_no or mold_no,
            'owner_dept': cls._clean_text(payload.owner_dept) or None,
            'owner_user': cls._clean_text(payload.owner_user) or None,
            'sub_status': cls._clean_text(payload.sub_status) or getattr(row, 'sub_status', None) or cls._business_sub_status(source_type, getattr(row, 'status', None)),
            'need_repair': payload.need_repair,
            'need_remold': payload.need_remold,
            'need_plan': payload.need_plan,
            'affected_resource': affected_resource,
            'description': description,
            'est_hours': payload.est_hours,
            'handle_type': handle_type,
            'attachments': cls._clean_text(payload.attachments) or None,
        }

        before_status = getattr(row, 'status', None)
        before_sub_status = getattr(row, 'sub_status', None)
        operator = cls._clean_text(payload.handler) or cls._clean_text(current_user_name) or update_payload['owner_user'] or '系统'

        await ProductionExceptionDao.edit_production_exception_dao(db, payload.id, update_payload)
        await ProductionExceptionMachineFaultDao.delete_machine_fault_by_exception_ids(db, [payload.id])
        if machine_fault_detail_payload:
            await ProductionExceptionMachineFaultDao.add_machine_fault_dao(
                db,
                ProductionExceptionMachineFaultModel(
                    exception_id=payload.id,
                    resource_id=machine_fault_detail_payload['resource_id'],
                    resource_name=machine_fault_detail_payload['resource_name'],
                    fault_start_time=machine_fault_detail_payload['fault_start_time'],
                    fault_end_time=machine_fault_detail_payload['fault_end_time'],
                    downtime_minutes=machine_fault_detail_payload['downtime_minutes'],
                    remark=machine_fault_detail_payload['remark'],
                ),
            )

        await cls._write_exception_trace(
            db,
            exception_id=payload.id,
            event_type='edit',
            event_name='异常信息修改',
            payload={
                'source_type': source_type,
                'source_module': update_payload['source_module'],
                'project_no': project_no,
                'mold_no': mold_no,
                'part_no': part_no,
                'related_doc_type': update_payload['related_doc_type'],
                'related_doc_no': update_payload['related_doc_no'],
                'related_doc_id': update_payload['related_doc_id'],
                'related_doc_line_id': update_payload['related_doc_line_id'],
                'affected_qty': update_payload['affected_qty'],
                'unit': update_payload['unit'],
                'batch_no': update_payload['batch_no'],
                'object_type': update_payload['object_type'],
                'object_no': update_payload['object_no'],
                'before_status': before_status,
                'after_status': before_status,
                'before_sub_status': before_sub_status,
                'after_sub_status': update_payload['sub_status'],
                'owner_dept': update_payload['owner_dept'],
                'owner_user': update_payload['owner_user'],
                'content': description,
                'evidence': {
                    'action': 'edit',
                    'type': exception_type,
                    'level': level,
                    'needRepair': payload.need_repair,
                    'needRemold': payload.need_remold,
                    'needPlan': payload.need_plan,
                    'attachments': update_payload['attachments'],
                },
                'created_at': datetime.now(),
            },
            operator=operator,
        )
        await db.commit()

        latest = await ProductionExceptionDao.get_production_exception_by_id(db, payload.id)
        if not latest:
            raise ServiceException(message='生产异常记录不存在')
        return latest

    @classmethod
    async def delete_production_exception_services(
        cls,
        db: AsyncSession,
        exception_ids: str,
        *,
        current_user_id: int | None = None,
        partner_id: int | None = None,
        role_keys: list[str] | None = None,
        is_admin: bool = False,
    ) -> None:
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
        if await cls._resolve_supplier(db, current_user_id, partner_id) is not None:
            raise ServiceException(message='加工方无权删除异常记录')
        for row in existing_rows:
            if row is None:
                continue
            await cls._ensure_can_access_exception(
                db,
                row,
                current_user_id=current_user_id,
                partner_id=partner_id,
                role_keys=role_keys,
                is_admin=is_admin,
            )

        await ProductionExceptionMachineFaultDao.delete_machine_fault_by_exception_ids(db, id_list)
        await ProductionExceptionDao.delete_production_exception_dao(db, id_list)
        await db.commit()

    @classmethod
    def _build_center_item(cls, row: ProductionException) -> dict[str, Any]:
        source_type = cls._normalize_source_type(getattr(row, 'source_type', None), getattr(row, 'type', None))
        need_repair = getattr(row, 'need_repair', None)
        if need_repair is None:
            need_repair = 1 if source_type in {'production', 'scrap_rework', 'trial', 'assembly'} else 0
        item = cls._build_result(row)
        item.update(
            {
                'sourceType': source_type,
                'sourceTypeLabel': cls._source_label(source_type),
                'sourceModule': getattr(row, 'source_module', None) or source_type,
                'projectNo': getattr(row, 'project_no', None),
                'moldNo': getattr(row, 'mold_no', None),
                'partNo': cls._part_no(row),
                'relatedDocType': getattr(row, 'related_doc_type', None) or ('work_order' if getattr(row, 'work_id', None) else None),
                'relatedDocNo': getattr(row, 'related_doc_no', None) or getattr(row, 'work_id', None),
                'relatedDocId': getattr(row, 'related_doc_id', None),
                'relatedDocLineId': getattr(row, 'related_doc_line_id', None),
                'affectedQty': cls._number(getattr(row, 'affected_qty', None)),
                'unit': getattr(row, 'unit', None),
                'batchNo': getattr(row, 'batch_no', None),
                'objectType': getattr(row, 'object_type', None),
                'objectNo': getattr(row, 'object_no', None),
                'ownerDept': getattr(row, 'owner_dept', None) or cls._default_owner_dept(source_type),
                'ownerUser': getattr(row, 'owner_user', None) or getattr(row, 'handler', None),
                'statusLabel': cls._status_label(getattr(row, 'status', None)),
                'subStatus': getattr(row, 'sub_status', None) or cls._business_sub_status(source_type, getattr(row, 'status', None)),
                'needRepair': need_repair,
                'needRemold': getattr(row, 'need_remold', None),
                'needPlan': getattr(row, 'need_plan', None),
                'repairOrderId': getattr(row, 'repair_order_id', None),
                'agentSuggestion': cls._build_exception_agent_suggestion(row, source_type),
            }
        )
        return item

    @classmethod
    def _default_owner_dept(cls, source_type: str) -> str:
        return {
            'design': '设计',
            'purchase': '采购',
            'material': '采购/仓库',
            'hardware': '采购/仓库',
            'warehouse': '仓库',
            'outsourcing': '委外',
            'production': '生产/排产',
            'scrap_rework': '生产/排产',
            'quality': '品质',
            'assembly': '装配',
            'trial': '试模/项目',
        }.get(source_type, '项目')

    @classmethod
    def _build_exception_agent_suggestion(cls, row: ProductionException, source_type: str) -> str:
        if getattr(row, 'status', None) == 'closed':
            return '已关闭，保留轨迹即可。'
        if getattr(row, 'need_plan', None) == 1:
            return '已标记需要排产，需确认整修评审和前置条件。'
        if getattr(row, 'need_repair', None) == 1:
            return '建议进入整修单评估，先确认是否修模改模和是否占用生产资源。'
        if source_type in {'purchase', 'warehouse', 'material', 'hardware', 'outsourcing'}:
            return '优先在业务侧闭环，确认需要补做/返修/修模后再转整修。'
        return '先补全对象和责任归属，再判断是否需要整修。'

    @classmethod
    async def get_exception_center_list_services(
        cls, db: AsyncSession, query: ExceptionCenterQueryModel
    ) -> list[dict[str, Any]]:
        await ProductionExceptionDao.ensure_schema(db)
        keyword = cls._clean_text(query.keyword)
        source_type = cls._clean_text(query.source_type)
        mold_no = cls._clean_text(query.mold_no)
        part_no = cls._clean_text(query.part_no)
        limit = max(1, min(int(query.limit or 200), 500))
        conditions = []
        if query.status:
            conditions.append(ProductionException.status == query.status)
        if source_type:
            conditions.append(ProductionException.source_type == source_type)
        if mold_no:
            conditions.append(ProductionException.mold_no.like(f'%{mold_no}%'))
        if part_no:
            conditions.append(or_(ProductionException.part_no.like(f'%{part_no}%'), ProductionException.part_id.like(f'%{part_no}%')))
        if query.need_repair is not None:
            conditions.append(ProductionException.need_repair == int(query.need_repair))
        if query.need_plan is not None:
            conditions.append(ProductionException.need_plan == int(query.need_plan))
        if keyword:
            like = f'%{keyword}%'
            conditions.append(
                or_(
                    ProductionException.project_no.like(like),
                    ProductionException.mold_no.like(like),
                    ProductionException.part_no.like(like),
                    ProductionException.part_id.like(like),
                    ProductionException.work_id.like(like),
                    ProductionException.related_doc_no.like(like),
                    ProductionException.description.like(like),
                    ProductionException.resolution.like(like),
                )
            )
        statement = (
            select(ProductionException)
            .where(*conditions)
            .order_by(desc(ProductionException.lastmodified), desc(ProductionException.created_at), desc(ProductionException.id))
            .limit(limit)
        )
        rows = (await db.execute(statement)).scalars().all()
        return [cls._build_center_item(row) for row in rows]

    @classmethod
    async def get_exception_center_detail_services(cls, db: AsyncSession, exception_id: int) -> dict[str, Any]:
        row = await ProductionExceptionDao.get_production_exception_by_id(db, exception_id)
        if not row:
            raise ServiceException(message='异常记录不存在')
        item = cls._build_center_item(row)
        traces = await ProductionExceptionTraceDao.get_traces_by_exception_id(db, exception_id)
        item['history'] = [cls._build_trace_item(trace) for trace in traces] or cls._build_exception_history(row)
        item['partState'] = await cls.get_part_state_services(
            db,
            PartStateQueryModel(
                project_no=getattr(row, 'project_no', None),
                mold_no=getattr(row, 'mold_no', None),
                part_no=cls._part_no(row),
            ),
        )
        return item

    @classmethod
    def _build_exception_history(cls, row: ProductionException) -> list[dict[str, Any]]:
        history = [
            {
                'eventType': 'exception_created',
                'eventName': '异常登记',
                'eventTime': cls._dt(getattr(row, 'created_at', None)),
                'statusLabel': '新建',
                'description': getattr(row, 'description', None) or '',
            }
        ]
        if getattr(row, 'status', None) in {'processing', 'closed'}:
            history.append(
                {
                    'eventType': 'exception_processing',
                    'eventName': '异常处理',
                    'eventTime': cls._dt(getattr(row, 'lastmodified', None)),
                    'statusLabel': cls._status_label(getattr(row, 'status', None)),
                    'description': getattr(row, 'resolution', None) or '',
                }
            )
        if getattr(row, 'closed_at', None):
            history.append(
                {
                    'eventType': 'exception_closed',
                    'eventName': '异常关闭',
                    'eventTime': cls._dt(getattr(row, 'closed_at', None)),
                    'statusLabel': '已关闭',
                    'description': getattr(row, 'resolution', None) or '',
                }
            )
        return history

    @classmethod
    async def get_part_state_services(cls, db: AsyncSession, query: PartStateQueryModel) -> dict[str, Any]:
        mold_no = cls._clean_text(query.mold_no)
        part_no = cls._clean_text(query.part_no)
        project_no = cls._clean_text(query.project_no)
        if not mold_no and not part_no:
            raise ServiceException(message='请至少输入模具号或零件号')

        part = await cls._find_part(db, mold_no=mold_no, part_no=part_no)
        work_order = await cls._find_latest_work_order(db, project_no=project_no, mold_no=mold_no, part_no=part_no, part_id=getattr(part, 'id', None))
        delivery = await cls._find_latest_delivery(db, mold_no=mold_no, part_no=part_no)
        exception_rows = await cls._find_related_exceptions(db, project_no=project_no, mold_no=mold_no, part_no=part_no, work_order=work_order)
        repair_order = await cls._find_related_repair_order(db, part=part, work_order=work_order, exceptions=exception_rows)

        main_status, business_stage = cls._resolve_part_main_status(part, work_order, delivery, exception_rows, repair_order)
        current_exception = exception_rows[0] if exception_rows else None
        related_docs = cls._build_part_related_docs(work_order, delivery, current_exception, repair_order)
        history = cls._build_part_history(part, work_order, delivery, exception_rows, repair_order)
        exception_hits = [cls._build_center_item(row) for row in exception_rows[:10]]
        quantity_summary, source_buckets = cls._build_quantity_summary(exception_rows)

        return {
            'projectNo': project_no or getattr(work_order, 'project_no', None),
            'moldNo': mold_no or getattr(part, 'mold_no', None) or getattr(work_order, 'mold_no', None),
            'partNo': part_no or getattr(part, 'part_no', None) or getattr(work_order, 'part_no', None),
            'drawingNo': getattr(part, 'drawing_no', None),
            'drawingVersion': getattr(part, 'drawing_version', None),
            'currentMainStatus': main_status,
            'currentBusinessStage': business_stage,
            'currentExceptionStatus': '异常中' if current_exception else '无异常',
            'currentOwnerDept': cls._default_owner_dept(
                cls._normalize_source_type(getattr(current_exception, 'source_type', None), getattr(current_exception, 'type', None))
            ) if current_exception else None,
            'lastRelatedDocType': related_docs[0]['docType'] if related_docs else None,
            'lastRelatedDocNo': related_docs[0]['docNo'] if related_docs else None,
            'lastExceptionId': getattr(current_exception, 'id', None),
            'repairOrderId': getattr(repair_order, 'id', None),
            'repairOrderNo': getattr(repair_order, 'repair_no', None),
            'workOrderId': getattr(work_order, 'id', None),
            'workOrderNo': getattr(work_order, 'order_no', None),
            'workOrderStatus': getattr(work_order, 'status', None),
            'abnormalStatus': getattr(work_order, 'abnormal_status', None),
            'ncProgramStatusLabel': getattr(part, 'nc_program_status_label', None),
            'latestPurchaseStatus': getattr(delivery, 'purchase_order_no', None),
            'latestDeliveryNo': getattr(delivery, 'delivery_no', None),
            'latestDeliveryArrivalStatus': getattr(delivery, 'arrival_status', None),
            'latestSupplierName': getattr(delivery, 'partner_name', None),
            'history': history,
            'relatedDocs': related_docs,
            'exceptionHits': exception_hits,
            'quantitySummary': quantity_summary,
            'sourceBuckets': source_buckets,
            'agentSuggestions': cls._build_part_agent_suggestions(current_exception, work_order, delivery, repair_order),
        }

    @classmethod
    async def get_exception_trace_list_services(
        cls, db: AsyncSession, query: ProductionExceptionTraceQueryModel
    ) -> list[dict[str, Any]]:
        rows = await ProductionExceptionTraceDao.get_trace_list(
            db,
            exception_id=query.exception_id,
            project_no=cls._clean_text(query.project_no) or None,
            mold_no=cls._clean_text(query.mold_no) or None,
            part_no=cls._clean_text(query.part_no) or None,
            source_type=cls._clean_text(query.source_type) or None,
            keyword=cls._clean_text(query.keyword) or None,
            limit=query.limit,
        )
        return [cls._build_trace_item(row) for row in rows]

    @classmethod
    def _normalize_related_doc_type(cls, value: str | None) -> str:
        raw = cls._clean_text(value).lower()
        return {
            'supplier_delivery': 'purchase_supplier_delivery',
            'delivery': 'purchase_supplier_delivery',
            'arrival_confirm': 'purchase_supplier_arrival_confirm',
            'outsourcing_order': 'outsource_order',
            'outsourcing_batch': 'outsource_batch',
            'warehouse_doc': 'part_inventory',
            'inventory': 'part_inventory',
        }.get(raw, raw)

    @classmethod
    def _source_line_sql(cls, doc_type: str) -> str | None:
        if doc_type == 'purchase_order':
            return """
                SELECT
                    d.order_id AS doc_id,
                    d.id AS line_id,
                    d.order_no AS doc_no,
                    d.mold_no AS mold_no,
                    COALESCE(p.part_no, d.material_no, d.part_name) AS part_no,
                    COALESCE(d.part_name, p.part_name, d.material_name) AS part_name,
                    d.quantity AS qty,
                    COALESCE(d.unit, '件') AS unit,
                    CAST(d.status AS VARCHAR) AS status,
                    NULL AS batch_no,
                    d.material_name AS extra_text
                FROM purchase_order_detail d
                LEFT JOIN part p ON p.id = d.part_id
                WHERE d.order_no = :doc_no
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (
                    :part_no = ''
                    OR COALESCE(p.part_no, '') = :part_no
                    OR COALESCE(d.material_no, '') = :part_no
                    OR COALESCE(d.part_name, '') = :part_no
                  )
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'purchase_delivery_plan':
            return """
                SELECT
                    d.id AS doc_id,
                    d.id AS line_id,
                    d.plan_no AS doc_no,
                    d.mold_no AS mold_no,
                    d.part_no AS part_no,
                    d.part_name AS part_name,
                    d.planned_quantity AS qty,
                    COALESCE(d.unit, '件') AS unit,
                    d.status AS status,
                    NULL AS batch_no,
                    d.supplier_name AS extra_text
                FROM purchase_delivery_plan d
                WHERE d.plan_no = :doc_no
                  AND COALESCE(d.is_deleted, 0) = 0
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(d.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'purchase_supplier_delivery':
            return """
                SELECT
                    h.id AS doc_id,
                    d.id AS line_id,
                    d.delivery_no AS doc_no,
                    d.mold_no AS mold_no,
                    d.part_no AS part_no,
                    COALESCE(p.part_name, d.material_name) AS part_name,
                    d.delivery_qty AS qty,
                    COALESCE(d.unit, '件') AS unit,
                    COALESCE(h.arrival_status, h.status) AS status,
                    NULL AS batch_no,
                    h.partner_name AS extra_text
                FROM purchase_supplier_delivery_detail d
                JOIN purchase_supplier_delivery h ON h.id = d.delivery_id
                LEFT JOIN part p ON p.part_no = d.part_no AND (p.mold_no = d.mold_no OR d.mold_no IS NULL)
                WHERE d.delivery_no = :doc_no
                  AND COALESCE(h.is_deleted, 0) = 0
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(d.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'purchase_supplier_arrival_confirm':
            return """
                SELECT
                    h.id AS doc_id,
                    d.id AS line_id,
                    h.arrival_confirm_no AS doc_no,
                    sd.mold_no AS mold_no,
                    sd.part_no AS part_no,
                    COALESCE(p.part_name, sd.material_name) AS part_name,
                    d.shipped_qty AS qty,
                    COALESCE(sd.unit, '件') AS unit,
                    h.arrival_status AS status,
                    NULL AS batch_no,
                    h.delivery_no AS extra_text
                FROM purchase_supplier_arrival_confirm_detail d
                JOIN purchase_supplier_arrival_confirm h ON h.id = d.arrival_confirm_id
                JOIN purchase_supplier_delivery_detail sd ON sd.id = d.delivery_detail_id
                LEFT JOIN part p ON p.part_no = sd.part_no AND (p.mold_no = sd.mold_no OR sd.mold_no IS NULL)
                WHERE (h.arrival_confirm_no = :doc_no OR h.delivery_no = :doc_no)
                  AND COALESCE(h.is_deleted, 0) = 0
                  AND (:mold_no = '' OR COALESCE(sd.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(sd.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'outsource_order':
            return """
                SELECT
                    d.id AS doc_id,
                    d.id AS line_id,
                    d.order_no AS doc_no,
                    d.mold_no AS mold_no,
                    d.part_no AS part_no,
                    d.part_name AS part_name,
                    d.quantity AS qty,
                    '件' AS unit,
                    CAST(d.status AS VARCHAR) AS status,
                    NULL AS batch_no,
                    d.supplier_name AS extra_text
                FROM outsource_order d
                WHERE d.order_no = :doc_no
                  AND COALESCE(d.is_deleted, 0) = 0
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(d.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'outsource_batch':
            return """
                SELECT
                    h.id AS doc_id,
                    d.id AS line_id,
                    COALESCE(d.order_no, h.batch_no) AS doc_no,
                    d.mold_no AS mold_no,
                    d.part_no AS part_no,
                    d.part_name AS part_name,
                    d.quantity AS qty,
                    '件' AS unit,
                    CAST(h.status AS VARCHAR) AS status,
                    h.batch_no AS batch_no,
                    d.supplier_name AS extra_text
                FROM outsource_batch_item d
                JOIN outsource_batch h ON h.id = d.batch_id
                WHERE (h.batch_no = :doc_no OR d.order_no = :doc_no)
                  AND COALESCE(d.is_deleted, 0) = 0
                  AND COALESCE(h.is_deleted, 0) = 0
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(d.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'work_order':
            return """
                SELECT
                    d.id AS doc_id,
                    d.id AS line_id,
                    d.order_no AS doc_no,
                    d.mold_no AS mold_no,
                    d.part_no AS part_no,
                    d.part_name AS part_name,
                    d.plan_quantity AS qty,
                    '件' AS unit,
                    CAST(d.status AS VARCHAR) AS status,
                    NULL AS batch_no,
                    d.operation_name AS extra_text
                FROM work_order d
                WHERE d.order_no = :doc_no
                  AND COALESCE(d.is_deleted, 0) = 0
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(d.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'work_report':
            return """
                SELECT
                    d.order_id AS doc_id,
                    d.id AS line_id,
                    d.order_no AS doc_no,
                    d.mold_no AS mold_no,
                    d.part_no AS part_no,
                    d.part_name AS part_name,
                    d.report_quantity AS qty,
                    '件' AS unit,
                    CAST(d.report_type AS VARCHAR) AS status,
                    NULL AS batch_no,
                    d.worker_name AS extra_text
                FROM work_report d
                WHERE d.order_no = :doc_no
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(d.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        if doc_type == 'part_inventory':
            return """
                SELECT
                    d.id AS doc_id,
                    d.id AS line_id,
                    d.inventory_no AS doc_no,
                    d.mold_no AS mold_no,
                    d.part_no AS part_no,
                    d.part_name AS part_name,
                    d.quantity AS qty,
                    COALESCE(d.unit, '件') AS unit,
                    d.status AS status,
                    NULL AS batch_no,
                    COALESCE(d.warehouse_name, d.source_no, d.delivery_no) AS extra_text
                FROM part_inventory d
                WHERE (d.inventory_no = :doc_no OR d.source_no = :doc_no OR d.delivery_no = :doc_no)
                  AND (:mold_no = '' OR COALESCE(d.mold_no, '') = :mold_no)
                  AND (:part_no = '' OR COALESCE(d.part_no, '') = :part_no)
                ORDER BY d.id DESC
                LIMIT :limit
            """
        return None

    @classmethod
    def _build_source_line_item(cls, row: Any, doc_type: str) -> dict[str, Any]:
        mapping = dict(row)
        status = cls._clean_text(mapping.get('status'))
        return {
            'docId': mapping.get('doc_id'),
            'lineId': mapping.get('line_id'),
            'docType': doc_type,
            'docNo': mapping.get('doc_no'),
            'moldNo': mapping.get('mold_no'),
            'partNo': mapping.get('part_no'),
            'partName': mapping.get('part_name'),
            'qty': cls._number(mapping.get('qty')),
            'unit': mapping.get('unit') or '件',
            'status': status or None,
            'statusLabel': cls._status_label(status),
            'batchNo': mapping.get('batch_no'),
            'extra': {'text': mapping.get('extra_text')} if mapping.get('extra_text') else {},
        }

    @classmethod
    async def get_source_lines_services(
        cls, db: AsyncSession, query: ProductionExceptionSourceLineQueryModel
    ) -> dict[str, Any]:
        doc_type = cls._normalize_related_doc_type(query.related_doc_type)
        doc_no = cls._clean_text(query.related_doc_no)
        if not doc_type or not doc_no:
            return {'docType': doc_type, 'docNo': doc_no, 'docId': None, 'lines': []}

        sql = cls._source_line_sql(doc_type)
        if not sql:
            return {'docType': doc_type, 'docNo': doc_no, 'docId': None, 'lines': []}

        params = {
            'doc_no': doc_no,
            'mold_no': cls._clean_text(query.mold_no),
            'part_no': cls._clean_text(query.part_no),
            'limit': max(1, min(int(query.limit or 50), 100)),
        }
        try:
            result = await db.execute(text(sql), params)
            lines = [cls._build_source_line_item(row, doc_type) for row in result.mappings().all()]
        except SQLAlchemyError:
            lines = []

        return {
            'docType': doc_type,
            'docNo': doc_no,
            'docId': lines[0]['docId'] if lines else None,
            'lines': lines,
        }

    @classmethod
    def _map_exception_source_to_repair_stage(cls, source_type: str) -> int:
        return {
            'design': 1,
            'purchase': 2,
            'material': 2,
            'hardware': 2,
            'warehouse': 2,
            'outsourcing': 2,
            'production': 3,
            'quality': 3,
            'scrap_rework': 3,
            'assembly': 4,
            'trial': 5,
            'manual': 6,
        }.get(source_type, 6)

    @classmethod
    async def _resolve_exception_repair_targets(
        cls,
        db: AsyncSession,
        row: ProductionException,
    ) -> tuple[Any, Any, Any]:
        project = None
        mold = None
        part = None

        project_no = cls._clean_text(getattr(row, 'project_no', None))
        mold_no = cls._clean_text(getattr(row, 'mold_no', None))
        part_no = cls._part_no(row)

        if project_no:
            project = await ProjectDao.get_project_by_project_no(db, project_no)
        if mold_no:
            mold = await MoldDao.get_mold_by_mold_no(db, mold_no)
        if part_no and mold is not None:
            part = await PartDao.get_part_by_mold_and_part_no(db, int(mold.id), part_no)
        if part is None and part_no:
            part = await PartDao.get_part_by_part_no_any(db, part_no)

        if mold is None and part is not None and getattr(part, 'mold_id', None):
            mold = await MoldDao.get_mold_by_id(db, int(part.mold_id))
        if project is None and mold is not None and getattr(mold, 'project_id', None):
            project = await ProjectDao.get_project_by_id(db, int(mold.project_id))

        return project, mold, part

    @classmethod
    async def create_repair_order_from_exception_services(
        cls,
        db: AsyncSession,
        exception_id: int,
        payload: ProductionExceptionCreateRepairModel,
        current_user_name: str | None,
        current_user_id: int | None,
        current_dept_id: int | None,
        is_admin: bool,
    ) -> dict[str, Any]:
        row = await ProductionExceptionDao.get_production_exception_by_id(db, exception_id)
        if not row:
            raise ServiceException(message='Exception record not found')
        if getattr(row, 'status', None) == 'closed':
            raise ServiceException(message='Closed exception cannot create a repair order')

        existing_repair_order_id = cls._parse_int(getattr(row, 'repair_order_id', None))
        if existing_repair_order_id is not None:
            existing_repair_order = await RepairOrderDao.get_repair_order_by_id(db, existing_repair_order_id)
            if existing_repair_order:
                return {
                    'created': False,
                    'repairOrderId': int(existing_repair_order.id),
                    'repairOrderNo': getattr(existing_repair_order, 'repair_no', None),
                }

        project, mold, part = await cls._resolve_exception_repair_targets(db, row)
        if project is None:
            raise ServiceException(message='Cannot resolve project for repair order creation')

        source_work_order_id = cls._parse_int(getattr(row, 'work_order_id', None))
        if source_work_order_id is None and cls._clean_text(getattr(row, 'work_id', None)):
            source_work_order = await WorkOrderDao.get_work_order_by_order_no(db, cls._clean_text(getattr(row, 'work_id', None)))
            source_work_order_id = cls._parse_int(getattr(source_work_order, 'id', None)) if source_work_order else None

        source_type = cls._normalize_source_type(getattr(row, 'source_type', None), getattr(row, 'type', None))
        abnormal_stage = payload.abnormal_stage or cls._map_exception_source_to_repair_stage(source_type)
        abnormal_type = cls._clean_text(payload.abnormal_type) or cls._clean_text(getattr(row, 'type', None)) or source_type
        repair_level = payload.repair_level if payload.repair_level is not None else (2 if cls._parse_int(getattr(row, 'need_remold', None)) == 1 else 1)
        priority = payload.priority if payload.priority is not None else {
            'urgent': 3,
            'important': 2,
            'normal': 1,
        }.get(cls._clean_text(getattr(row, 'level', None)).lower(), 1)
        operator = {
            'user_id': current_user_id,
            'user_name': current_user_name or 'system',
            'dept_id': current_dept_id,
            'is_admin': is_admin,
        }

        repair_order = RepairOrderModel(
            project_id=int(project.id),
            mold_id=int(mold.id) if mold is not None and getattr(mold, 'id', None) is not None else None,
            part_id=int(part.id) if part is not None and getattr(part, 'id', None) is not None else None,
            source_type='work_order' if source_work_order_id is not None else None,
            source_id=source_work_order_id,
            abnormal_stage=abnormal_stage,
            abnormal_type=abnormal_type,
            abnormal_desc=cls._clean_text(getattr(row, 'description', None)) or 'Exception linked repair order',
            evidence_files=cls._clean_text(getattr(row, 'attachments', None)) or None,
            priority=priority,
            repair_level=repair_level,
            responsible_dept_id=payload.responsible_dept_id,
            responsible_user_id=payload.responsible_user_id,
            remark=cls._clean_text(payload.remark) or f'Created from exception #{exception_id}',
            created_by=current_user_id,
        )

        db_order = await RepairOrderService.add_repair_order_services(db, repair_order, operator)
        repair_order_id = int(db_order.id)
        repair_order_no = getattr(db_order, 'repair_no', None)

        update_payload = {
            'repair_order_id': repair_order_id,
            'need_repair': 1,
            'sub_status': 'repair_processing',
        }
        if getattr(row, 'status', None) != 'closed':
            update_payload['status'] = 'processing'
        await ProductionExceptionDao.edit_production_exception_dao(db, exception_id, update_payload)
        await cls._write_exception_trace(
            db,
            exception_id=exception_id,
            event_type='create_repair_order',
            event_name='Create repair order',
            payload={
                'source_type': getattr(row, 'source_type', None),
                'source_module': getattr(row, 'source_module', None),
                'project_no': getattr(row, 'project_no', None) or getattr(project, 'project_no', None),
                'mold_no': getattr(row, 'mold_no', None) or (getattr(mold, 'mold_no', None) if mold else None),
                'part_no': cls._part_no(row) or (getattr(part, 'part_no', None) if part else None),
                'related_doc_type': 'repair_order',
                'related_doc_no': repair_order_no,
                'before_status': getattr(row, 'status', None),
                'after_status': update_payload.get('status', getattr(row, 'status', None)),
                'before_sub_status': getattr(row, 'sub_status', None),
                'after_sub_status': 'repair_processing',
                'owner_dept': getattr(row, 'owner_dept', None),
                'owner_user': current_user_name,
                'content': f'Repair order {repair_order_no} created from exception',
                'evidence': {
                    'repairOrderId': repair_order_id,
                    'repairOrderNo': repair_order_no,
                    'abnormalStage': abnormal_stage,
                    'abnormalType': abnormal_type,
                },
                'created_at': datetime.now(),
            },
            operator=current_user_name or 'system',
        )
        await db.commit()

        return {
            'created': True,
            'repairOrderId': repair_order_id,
            'repairOrderNo': repair_order_no,
        }

    @classmethod
    async def _find_part(cls, db: AsyncSession, *, mold_no: str, part_no: str):
        # Avoid relying on a mold id lookup: existing part table already denormalizes mold_no.
        from module_admin.entity.do.part_do import Part

        conditions = [Part.is_deleted == 0]
        if mold_no:
            conditions.append(Part.mold_no == mold_no)
        if part_no:
            conditions.append(Part.part_no == part_no)
        if not conditions:
            return None
        return (await db.execute(select(Part).where(*conditions).order_by(Part.id.desc()))).scalars().first()

    @classmethod
    async def _find_latest_work_order(cls, db: AsyncSession, *, project_no: str, mold_no: str, part_no: str, part_id: Any):
        conditions = [WorkOrder.is_deleted == 0]
        if project_no:
            conditions.append(WorkOrder.project_no == project_no)
        if mold_no:
            conditions.append(WorkOrder.mold_no == mold_no)
        if part_no:
            conditions.append(WorkOrder.part_no == part_no)
        elif part_id is not None:
            conditions.append(WorkOrder.part_id == int(part_id))
        if len(conditions) == 1:
            return None
        return (await db.execute(select(WorkOrder).where(*conditions).order_by(WorkOrder.id.desc()))).scalars().first()

    @classmethod
    async def _find_latest_delivery(cls, db: AsyncSession, *, mold_no: str, part_no: str):
        conditions = []
        if mold_no:
            conditions.append(PurchaseSupplierDeliveryDetail.mold_no == mold_no)
        if part_no:
            conditions.append(PurchaseSupplierDeliveryDetail.part_no == part_no)
        if not conditions:
            return None
        statement = (
            select(PurchaseSupplierDelivery)
            .join(PurchaseSupplierDeliveryDetail, PurchaseSupplierDeliveryDetail.delivery_id == PurchaseSupplierDelivery.id)
            .where(*conditions, PurchaseSupplierDelivery.is_deleted == 0)
            .order_by(desc(PurchaseSupplierDelivery.delivery_time), desc(PurchaseSupplierDelivery.id))
            .limit(1)
        )
        return (await db.execute(statement)).scalars().first()

    @classmethod
    async def _find_related_exceptions(cls, db: AsyncSession, *, project_no: str, mold_no: str, part_no: str, work_order: Any):
        await ProductionExceptionDao.ensure_schema(db)
        conditions = []
        if project_no:
            conditions.append(ProductionException.project_no == project_no)
        if mold_no:
            conditions.append(ProductionException.mold_no == mold_no)
        if part_no:
            conditions.append(or_(ProductionException.part_no == part_no, ProductionException.part_id == part_no))
        if work_order is not None and getattr(work_order, 'order_no', None):
            conditions.append(ProductionException.work_id == work_order.order_no)
        if not conditions:
            return []
        statement = (
            select(ProductionException)
            .where(or_(*conditions), ProductionException.status.in_(('open', 'processing')))
            .order_by(desc(ProductionException.lastmodified), desc(ProductionException.id))
            .limit(20)
        )
        return list((await db.execute(statement)).scalars().all())

    @classmethod
    def _build_quantity_summary(cls, exceptions: list[ProductionException]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        active_rows = [row for row in exceptions if getattr(row, 'status', None) in {'open', 'processing'}]
        buckets: list[dict[str, Any]] = []
        abnormal_qty = 0.0
        unknown_count = 0
        unit = '件'
        for row in active_rows:
            qty = cls._number(getattr(row, 'affected_qty', None))
            row_unit = cls._clean_text(getattr(row, 'unit', None)) or unit
            if qty is None:
                unknown_count += 1
            else:
                abnormal_qty += qty
                unit = row_unit
            source_type = cls._normalize_source_type(getattr(row, 'source_type', None), getattr(row, 'type', None))
            buckets.append(
                {
                    'sourceType': source_type,
                    'sourceTypeLabel': cls._source_label(source_type),
                    'sourceModule': getattr(row, 'source_module', None) or source_type,
                    'status': getattr(row, 'status', None),
                    'statusLabel': cls._status_label(getattr(row, 'status', None)),
                    'qty': qty,
                    'unit': row_unit,
                    'relatedDocType': getattr(row, 'related_doc_type', None),
                    'relatedDocNo': getattr(row, 'related_doc_no', None),
                    'relatedDocId': getattr(row, 'related_doc_id', None),
                    'relatedDocLineId': getattr(row, 'related_doc_line_id', None),
                    'batchNo': getattr(row, 'batch_no', None),
                    'exceptionId': getattr(row, 'id', None),
                    'ownerDept': getattr(row, 'owner_dept', None),
                    'description': getattr(row, 'description', None),
                }
            )
        return (
            {
                'totalQty': abnormal_qty if abnormal_qty > 0 else None,
                'abnormalQty': abnormal_qty if abnormal_qty > 0 else None,
                'normalQty': None,
                'unknownQty': unknown_count if unknown_count else None,
                'unit': unit,
            },
            buckets,
        )

    @classmethod
    async def _find_related_repair_order(cls, db: AsyncSession, *, part: Any, work_order: Any, exceptions: list[ProductionException]):
        if work_order is not None and getattr(work_order, 'repair_order_id', None):
            return await RepairOrderDao.get_repair_order_by_id(db, int(work_order.repair_order_id))
        repair_ids = [getattr(item, 'repair_order_id', None) for item in exceptions if getattr(item, 'repair_order_id', None)]
        if repair_ids:
            return await RepairOrderDao.get_repair_order_by_id(db, int(repair_ids[0]))
        part_id = getattr(part, 'id', None)
        if part_id is None:
            return None
        return (await db.execute(
            select(RepairOrder)
            .where(RepairOrder.part_id == int(part_id), RepairOrder.is_deleted == 0)
            .order_by(desc(RepairOrder.id))
            .limit(1)
        )).scalars().first()

    @classmethod
    def _resolve_part_main_status(cls, part: Any, work_order: Any, delivery: Any, exceptions: list[ProductionException], repair_order: Any) -> tuple[str, str]:
        if exceptions:
            return '异常中', '异常处理中'
        if repair_order and getattr(repair_order, 'status', None) not in {5, 6}:
            return '整修中', '整修/修模改模'
        if work_order is not None:
            status = cls._parse_int(getattr(work_order, 'status', None))
            if status in {0, 2, 5}:
                return '已下工单', '生产准备'
            if status == 1:
                return '生产中', '生产执行'
            if status in {3, 4}:
                return '已完成', '生产完成'
        if delivery is not None:
            arrival_status = cls._clean_text(getattr(delivery, 'arrival_status', None))
            if arrival_status in {'arrival_confirmed'}:
                return '已入库', '仓库'
            return '在途', '采购/物流'
        if part is not None:
            return '待下单', '设计/采购准备'
        return '待识别', '未找到明确业务状态'

    @classmethod
    def _build_part_related_docs(cls, work_order: Any, delivery: Any, exception_row: Any, repair_order: Any) -> list[dict[str, Any]]:
        docs = []
        if exception_row is not None:
            docs.append({'docType': 'exception', 'docTypeLabel': '异常单', 'docNo': f"EX-{getattr(exception_row, 'id', '')}", 'statusLabel': cls._status_label(getattr(exception_row, 'status', None))})
        if repair_order is not None:
            docs.append({'docType': 'repair_order', 'docTypeLabel': '整修单', 'docNo': getattr(repair_order, 'repair_no', None), 'statusLabel': cls._repair_status_label(getattr(repair_order, 'status', None))})
        if work_order is not None:
            docs.append({'docType': 'work_order', 'docTypeLabel': '工单', 'docNo': getattr(work_order, 'order_no', None), 'statusLabel': cls._work_order_status_label(getattr(work_order, 'status', None))})
        if delivery is not None:
            delivery_status = getattr(delivery, 'arrival_status', None) or getattr(delivery, 'status', None)
            docs.append({'docType': 'supplier_delivery', 'docTypeLabel': '到货通知', 'docNo': getattr(delivery, 'delivery_no', None), 'statusLabel': cls._status_label(delivery_status)})
            if getattr(delivery, 'purchase_order_no', None):
                docs.append({'docType': 'purchase_order', 'docTypeLabel': '采购单', 'docNo': getattr(delivery, 'purchase_order_no', None), 'statusLabel': '已下单'})
        return docs

    @classmethod
    def _build_part_history(cls, part: Any, work_order: Any, delivery: Any, exceptions: list[ProductionException], repair_order: Any) -> list[dict[str, Any]]:
        events = []
        if part is not None:
            events.append({'eventType': 'part_created', 'eventName': '零件建立', 'eventTime': cls._dt(getattr(part, 'created_at', None)), 'statusLabel': '设计清单', 'description': getattr(part, 'part_name', None) or getattr(part, 'part_no', None)})
        if delivery is not None:
            events.append({'eventType': 'purchase_transit', 'eventName': '采购到货通知', 'eventTime': cls._dt(getattr(delivery, 'delivery_time', None) or getattr(delivery, 'created_at', None)), 'statusLabel': cls._status_label(getattr(delivery, 'arrival_status', None)) or '在途', 'description': getattr(delivery, 'delivery_no', None)})
        if work_order is not None:
            events.append({'eventType': 'work_order', 'eventName': '生产工单', 'eventTime': cls._dt(getattr(work_order, 'created_at', None)), 'statusLabel': cls._work_order_status_label(getattr(work_order, 'status', None)), 'description': getattr(work_order, 'order_no', None)})
        if repair_order is not None:
            events.append({'eventType': 'repair_order', 'eventName': '整修单', 'eventTime': cls._dt(getattr(repair_order, 'created_at', None)), 'statusLabel': cls._repair_status_label(getattr(repair_order, 'status', None)), 'description': getattr(repair_order, 'repair_no', None)})
        for row in exceptions[:5]:
            events.append({'eventType': 'exception', 'eventName': cls._source_label(cls._normalize_source_type(getattr(row, 'source_type', None), getattr(row, 'type', None))), 'eventTime': cls._dt(getattr(row, 'created_at', None)), 'statusLabel': cls._status_label(getattr(row, 'status', None)), 'description': getattr(row, 'description', None) or ''})
        return sorted(events, key=lambda item: item.get('eventTime') or '', reverse=False)

    @classmethod
    def _build_part_agent_suggestions(cls, exception_row: Any, work_order: Any, delivery: Any, repair_order: Any) -> list[dict[str, str]]:
        suggestions = []
        if exception_row is not None:
            source_type = cls._normalize_source_type(getattr(exception_row, 'source_type', None), getattr(exception_row, 'type', None))
            suggestions.append({'title': '先处理异常命中', 'description': cls._build_exception_agent_suggestion(exception_row, source_type)})
        elif delivery is not None:
            suggestions.append({'title': '采购/仓库跟进', 'description': '当前存在采购到货记录，优先确认在途、签收和入库复核。'})
        elif work_order is not None:
            suggestions.append({'title': '生产状态跟进', 'description': '当前已有关联工单，异常发生时应优先判断是否挂起或整修。'})
        else:
            suggestions.append({'title': '补全状态来源', 'description': '当前对象状态证据不足，建议补充采购单、工单或整修单关联。'})
        if repair_order is not None:
            suggestions.append({'title': '整修单承接', 'description': '已有整修单，后续判断是否修模改模和是否占用生产资源。'})
        return suggestions
