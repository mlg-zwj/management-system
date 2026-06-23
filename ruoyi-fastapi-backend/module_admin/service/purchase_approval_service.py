from datetime import datetime

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_detail_scrap_decision_dao import PurchaseRequestDetailScrapDecisionDao
from module_admin.dao.workflow_dao import WorkflowDao
from module_admin.dao.user_dao import UserDao
from module_admin.entity.do.workflow_do import TodoTask
from module_admin.entity.vo.purchase_approval_vo import PurchaseApprovalActionModel, PurchaseApprovalTodoQueryModel
from module_admin.entity.vo.workflow_vo import ApproveModel, StartProcessModel, TodoTaskPageQueryModel
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from module_admin.service.workflow_service import WorkflowService
from utils.page_util import PageUtil


class PurchaseApprovalService:
    LEGACY_SOURCE_MODE = 'legacy_pending'
    WORKFLOW_SOURCE_MODE = 'workflow'
    LEGACY_NODE_NAME = '审批确认'

    @classmethod
    def _value(cls, row, field_name: str):
        camel_name = ''.join(
            [part if index == 0 else part[:1].upper() + part[1:] for index, part in enumerate(field_name.split('_'))]
        )
        if isinstance(row, dict):
            if field_name in row:
                return row.get(field_name)
            parts = field_name.split('_')
            camel_name = parts[0] + ''.join(part.capitalize() for part in parts[1:])
            return row.get(camel_name)
        return getattr(row, field_name, None)

    @classmethod
    def _normalize_approval_status(cls, row) -> str | None:
        approval_status = cls._value(row, 'approval_status')
        if approval_status:
            return approval_status
        if int(cls._value(row, 'status') or 0) == 0:
            return 'pending'
        return None

    @classmethod
    def _build_request_payload(cls, purchase_request) -> dict:
        return {
            'id': cls._value(purchase_request, 'id'),
            'requestId': cls._value(purchase_request, 'id'),
            'requestNo': cls._value(purchase_request, 'request_no'),
            'title': cls._value(purchase_request, 'title'),
            'applicantId': cls._value(purchase_request, 'applicant_id'),
            'applicantName': cls._value(purchase_request, 'applicant_name'),
            'department': cls._value(purchase_request, 'department'),
            'totalAmount': cls._value(purchase_request, 'total_amount'),
            'expectedDate': cls._value(purchase_request, 'expected_date'),
            'designOrderType': cls._value(purchase_request, 'design_order_type'),
            'urgencyLevel': cls._value(purchase_request, 'urgency_level'),
            'approvalStatus': cls._normalize_approval_status(purchase_request),
            'workflowInstanceId': cls._value(purchase_request, 'workflow_instance_id'),
            'remark': cls._value(purchase_request, 'remark'),
            'createdAt': cls._value(purchase_request, 'created_at'),
        }

    @classmethod
    def _build_workflow_todo_row(cls, task, purchase_request) -> dict:
        request_payload = cls._build_request_payload(purchase_request) if purchase_request else {}
        business_id = int(cls._value(task, 'business_id') or 0)
        return {
            'taskId': cls._value(task, 'id'),
            'requestId': business_id,
            'instanceId': cls._value(task, 'instance_id'),
            'businessType': cls._value(task, 'business_type'),
            'businessId': business_id,
            'businessNo': cls._value(task, 'business_no') or request_payload.get('requestNo'),
            'title': cls._value(task, 'title') or request_payload.get('title'),
            'nodeName': cls._value(task, 'node_name'),
            'createdAt': cls._value(task, 'created_at'),
            'applicantName': request_payload.get('applicantName'),
            'department': request_payload.get('department'),
            'itemCount': 0,
            'totalAmount': request_payload.get('totalAmount'),
            'expectedDate': request_payload.get('expectedDate'),
            'approvalStatus': request_payload.get('approvalStatus'),
            'sourceMode': cls.WORKFLOW_SOURCE_MODE,
            'sourceLabel': 'workflow审批待办',
        }

    @classmethod
    def _is_purchase_approval_ready_request(cls, purchase_request) -> bool:
        if not purchase_request:
            return False
        if cls._value(purchase_request, 'source_system') != 'design_upload':
            return True
        return cls._value(purchase_request, 'approval_status') == 'pending'

    @classmethod
    def _build_legacy_todo_row(cls, purchase_request: dict) -> dict:
        request_payload = cls._build_request_payload(purchase_request)
        return {
            'taskId': None,
            'requestId': request_payload.get('requestId'),
            'instanceId': request_payload.get('workflowInstanceId'),
            'businessType': 'purchase_request',
            'businessId': request_payload.get('requestId'),
            'businessNo': request_payload.get('requestNo'),
            'title': request_payload.get('title'),
            'nodeName': cls.LEGACY_NODE_NAME,
            'createdAt': request_payload.get('createdAt'),
            'applicantName': request_payload.get('applicantName'),
            'department': request_payload.get('department'),
            'itemCount': 0,
            'totalAmount': request_payload.get('totalAmount'),
            'expectedDate': request_payload.get('expectedDate'),
            'approvalStatus': request_payload.get('approvalStatus'),
            'sourceMode': cls.LEGACY_SOURCE_MODE,
            'sourceLabel': '旧待审批主单',
        }

    @classmethod
    def _sort_key(cls, row: dict) -> tuple[int, str]:
        created_at = row.get('createdAt')
        if created_at is None:
            return (0, '')
        if isinstance(created_at, datetime):
            return (1, created_at.isoformat())
        return (1, str(created_at))

    @classmethod
    def _normalize_expected_date_value(cls, value) -> datetime | None:
        if value in (None, ''):
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            normalized = value.strip().replace('T', ' ').replace('Z', '')
            if not normalized:
                return None
            if len(normalized) == 10:
                return datetime.strptime(normalized, '%Y-%m-%d')
            return datetime.fromisoformat(normalized)
        raise ValueError('expected_date 格式不正确')

    @classmethod
    async def _sync_expected_date_for_action(cls, db, action_model: PurchaseApprovalActionModel) -> None:
        if not action_model.request_id or not action_model.expected_date:
            return
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': int(action_model.request_id),
                'expected_date': cls._normalize_expected_date_value(action_model.expected_date),
            },
        )

    @classmethod
    async def _filter_unbootstrapped_legacy_rows(cls, db, rows: list[dict]) -> list[dict]:
        filtered_rows: list[dict] = []
        for row in rows:
            request_id = int(cls._value(row, 'id') or 0)
            if request_id <= 0:
                continue
            instance = await WorkflowDao.get_process_instance_by_business(db, 'purchase_request', request_id)
            if instance:
                continue
            filtered_rows.append(row)
        return filtered_rows

    @classmethod
    async def _bootstrap_purchase_approval_workflow(
        cls,
        db,
        request_row,
        *,
        fallback_user_id: int | None = None,
        fallback_user_name: str | None = None,
        create_fallback_admin_task: bool = False,
    ):
        request_id = int(cls._value(request_row, 'id') or 0)
        if request_id <= 0:
            return None

        instance = await WorkflowDao.get_process_instance_by_business(db, 'purchase_request', request_id)
        if not instance:
            start_data = StartProcessModel(
                process_code='purchase_request_approval',
                business_type='purchase_request',
                business_id=request_id,
                business_no=cls._value(request_row, 'request_no'),
                title=cls._value(request_row, 'title') or f"采购申请审批-{cls._value(request_row, 'request_no')}",
            )
            applicant_id = int(cls._value(request_row, 'applicant_id') or fallback_user_id or 0)
            applicant_name = cls._value(request_row, 'applicant_name') or fallback_user_name or str(applicant_id or '系统')
            instance = await WorkflowService.start_process_services(
                db,
                start_data,
                applicant_id,
                applicant_name,
            )

        update_payload = {
            'id': request_id,
            'workflow_instance_id': cls._value(instance, 'id'),
            'approval_status': 'pending',
            'approval_comment': None,
            'last_approval_time': None,
        }
        if cls._value(request_row, 'source_system') == 'design_upload':
            update_payload.update(
                {
                    'current_stage_code': 'approval_confirm',
                    'stage_snapshot': UnifiedProcurementFlowService._build_snapshot(
                        {'upload_import'},
                        'approval_confirm',
                    ),
                }
            )
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_payload)

        pending_tasks = await WorkflowDao.get_pending_tasks_by_instance(db, int(cls._value(instance, 'id') or 0))
        if not pending_tasks and create_fallback_admin_task and fallback_user_id:
            admin_user = await UserDao.get_user_basic_by_id(db, int(fallback_user_id))
            if admin_user and getattr(instance, 'current_node_id', None):
                fallback_task = TodoTask(
                    instance_id=instance.id,
                    node_id=int(getattr(instance, 'current_node_id')),
                    node_name=getattr(instance, 'current_node_name', None) or cls.LEGACY_NODE_NAME,
                    business_type=getattr(instance, 'business_type', 'purchase_request'),
                    business_id=int(getattr(instance, 'business_id', 0) or 0),
                    business_no=getattr(instance, 'business_no', None),
                    title=getattr(instance, 'title', None),
                    assignee_id=int(fallback_user_id),
                    assignee_name=getattr(admin_user, 'user_name', None) or str(fallback_user_id),
                    status='pending',
                )
                await WorkflowDao.add_todo_task(db, fallback_task)
        return instance

    @classmethod
    async def _bootstrap_unbootstrapped_design_upload_approval_requests(
        cls,
        db,
        query: PurchaseApprovalTodoQueryModel,
        user_id: int,
        is_admin: bool,
    ) -> bool:
        if not hasattr(db, 'execute'):
            return False
        rows = await PurchaseRequestDao.get_unbootstrapped_design_upload_approval_request_list(
            db,
            request_no=query.request_no,
            applicant_name=query.applicant_name,
            limit=max(int(query.page_size or 10), 1000),
        )
        if not rows:
            return False

        user_name = str(user_id)
        if is_admin:
            admin_user = await UserDao.get_user_basic_by_id(db, int(user_id))
            if admin_user:
                user_name = getattr(admin_user, 'user_name', None) or user_name

        for row in rows:
            await cls._bootstrap_purchase_approval_workflow(
                db,
                row,
                fallback_user_id=user_id if is_admin else None,
                fallback_user_name=user_name if is_admin else None,
                create_fallback_admin_task=is_admin,
            )
        await db.commit()
        return True

    @classmethod
    async def _resolve_task_id_for_action(
        cls,
        db,
        action_model: PurchaseApprovalActionModel,
        user_id: int,
        is_admin: bool = False,
    ) -> int:
        if action_model.task_id:
            return int(action_model.task_id)
        if not action_model.request_id:
            raise ValueError('缺少待办任务ID或采购申请ID')

        request_row = await PurchaseRequestDao.get_purchase_request_base_by_id(db, int(action_model.request_id))
        if not request_row:
            raise ValueError('采购申请不存在')

        instance = await WorkflowDao.get_process_instance_by_business(db, 'purchase_request', int(action_model.request_id))
        if not instance:
            if not cls._is_purchase_approval_ready_request(request_row):
                raise ValueError('设计上传单需要先由设计主管确认后，才能进入采购审批')

            start_data = StartProcessModel(
                process_code='purchase_request_approval',
                business_type='purchase_request',
                business_id=int(action_model.request_id),
                business_no=cls._value(request_row, 'request_no'),
                title=cls._value(request_row, 'title') or f"采购申请审批-{cls._value(request_row, 'request_no')}",
            )
            applicant_id = int(cls._value(request_row, 'applicant_id') or 0)
            applicant_name = cls._value(request_row, 'applicant_name') or str(applicant_id or '系统')
            instance = await WorkflowService.start_process_services(
                db,
                start_data,
                applicant_id,
                applicant_name,
            )
            await PurchaseRequestDao.edit_purchase_request_dao(
                db,
                {
                    'id': int(action_model.request_id),
                    'workflow_instance_id': instance.id,
                    'approval_status': 'pending',
                    'approval_comment': None,
                    'last_approval_time': None,
                },
            )

        pending_tasks = await WorkflowDao.get_pending_tasks_by_instance(db, instance.id)
        if not pending_tasks and is_admin:
            admin_user = await UserDao.get_user_basic_by_id(db, int(user_id))
            if admin_user and getattr(instance, 'current_node_id', None):
                fallback_task = TodoTask(
                    instance_id=instance.id,
                    node_id=int(getattr(instance, 'current_node_id')),
                    node_name=getattr(instance, 'current_node_name', None) or cls.LEGACY_NODE_NAME,
                    business_type=getattr(instance, 'business_type', 'purchase_request'),
                    business_id=int(getattr(instance, 'business_id', 0) or 0),
                    business_no=getattr(instance, 'business_no', None),
                    title=getattr(instance, 'title', None),
                    assignee_id=int(user_id),
                    assignee_name=getattr(admin_user, 'user_name', None) or str(user_id),
                    status='pending',
                )
                await WorkflowDao.add_todo_task(db, fallback_task)
                pending_tasks = [fallback_task]
        current_user_task = next(
            (task for task in pending_tasks if int(getattr(task, 'assignee_id', 0) or 0) == int(user_id)),
            None,
        )
        if not current_user_task and is_admin:
            current_user_task = next(iter(pending_tasks), None)
        if not current_user_task:
            raise ValueError('当前用户没有可处理的采购审批任务，请先完成审批角色初始化')
        return int(current_user_task.id)

    @classmethod
    async def get_todo_list_services(cls, db, query: PurchaseApprovalTodoQueryModel, user_id: int, is_admin: bool = False):
        await cls._bootstrap_unbootstrapped_design_upload_approval_requests(db, query, user_id, is_admin)

        rows = []
        seen_task_ids: set[int] = set()
        for business_type in ('purchase_request', 'design_order'):
            todo_query = TodoTaskPageQueryModel(
                business_type=business_type,
                status='pending',
                assignee_id=None if is_admin else user_id,
                page_num=1,
                page_size=max(int(query.page_size or 10), 1000),
            )
            result = await WorkflowDao.get_todo_task_list(db, todo_query)
            result_rows = list(result.rows or []) if isinstance(result, PageModel) else list(result or [])
            for item in result_rows:
                task_id = int(cls._value(item, 'id') or 0)
                if task_id and task_id in seen_task_ids:
                    continue
                if task_id:
                    seen_task_ids.add(task_id)
                rows.append(item)

        business_ids = [int(cls._value(item, 'business_id') or 0) for item in rows if cls._value(item, 'business_id')]
        request_map = await PurchaseRequestDao.get_purchase_request_map_by_ids(db, business_ids)

        workflow_rows = []
        for item in rows:
            business_type = str(cls._value(item, 'business_type') or '')
            node_name = str(cls._value(item, 'node_name') or '')
            if business_type == 'design_order' and '采购' not in node_name:
                continue
            business_id = int(cls._value(item, 'business_id') or 0)
            purchase_request = request_map.get(business_id)
            if not purchase_request:
                continue
            if not cls._is_purchase_approval_ready_request(purchase_request):
                continue
            workflow_rows.append(cls._build_workflow_todo_row(item, purchase_request))

        if query.request_no:
            workflow_rows = [row for row in workflow_rows if query.request_no in str(row.get('businessNo') or '')]
        if query.applicant_name:
            workflow_rows = [row for row in workflow_rows if query.applicant_name in str(row.get('applicantName') or '')]

        legacy_rows = await PurchaseRequestDao.get_legacy_pending_purchase_request_list(
            db,
            request_no=query.request_no,
            applicant_name=query.applicant_name,
        )
        legacy_rows = await cls._filter_unbootstrapped_legacy_rows(db, legacy_rows)
        merged_rows = workflow_rows + [cls._build_legacy_todo_row(row) for row in legacy_rows]
        for row in merged_rows:
            request_id = int(row.get('requestId') or 0)
            row['itemCount'] = len(await cls._load_purchase_approval_details(db, request_id)) if request_id > 0 else 0
        merged_rows.sort(key=cls._sort_key, reverse=True)

        return PageUtil.get_page_obj(merged_rows, query.page_num, query.page_size)

    @classmethod
    async def approve_task_services(
        cls,
        db,
        action_model: PurchaseApprovalActionModel,
        user_id: int,
        user_name: str | None,
        is_admin: bool = False,
    ) -> None:
        task_id = await cls._resolve_task_id_for_action(db, action_model, user_id, is_admin)
        await cls._sync_expected_date_for_action(db, action_model)
        approve_model = ApproveModel(task_id=task_id, action='approve', comment=action_model.comment)
        await WorkflowService.approve_services(db, approve_model, user_id, user_name or str(user_id), is_admin)
        await db.commit()

    @classmethod
    async def reject_task_services(
        cls,
        db,
        action_model: PurchaseApprovalActionModel,
        user_id: int,
        user_name: str | None,
        is_admin: bool = False,
    ) -> None:
        task_id = await cls._resolve_task_id_for_action(db, action_model, user_id, is_admin)
        approve_model = ApproveModel(task_id=task_id, action='reject', comment=action_model.comment)
        await WorkflowService.approve_services(db, approve_model, user_id, user_name or str(user_id), is_admin)
        await db.commit()

    @classmethod
    def _to_float(cls, value) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _approval_detail_payload(cls, detail, adjusted_quantity: float) -> dict:
        drawing_payload = cls._drawing_payload_from_detail(detail)
        return {
            'id': cls._value(detail, 'id'),
            'materialNo': cls._value(detail, 'material_no'),
            'materialName': cls._value(detail, 'material_name'),
            'materialMark': cls._value(detail, 'material_mark'),
            'specification': cls._value(detail, 'specification'),
            'quantity': adjusted_quantity,
            **drawing_payload,
            'supplierName': cls._value(detail, 'supplier_name'),
            'orderedQuantity': cls._value(detail, 'ordered_quantity'),
            'arrivalConfirmedQuantity': cls._value(detail, 'arrival_confirmed_quantity'),
            'inboundQuantity': cls._value(detail, 'inbound_quantity'),
            'originalQuantity': cls._value(detail, 'quantity'),
        }

    @classmethod
    def _drawing_payload_from_detail(cls, detail) -> dict:
        remark = str(cls._value(detail, 'remark') or '')
        values = cls._parse_detail_remark_parts(remark)
        status = values.get('图纸') or cls._value(detail, 'drawing_flag') or cls._value(detail, 'drawingFlag')
        preview_url = (
            values.get('图纸预览')
            or cls._value(detail, 'drawing_preview_url')
            or cls._value(detail, 'drawingPreviewUrl')
        )
        download_url = (
            values.get('图纸下载')
            or cls._value(detail, 'drawing_download_url')
            or cls._value(detail, 'drawingDownloadUrl')
        )
        file_name = (
            values.get('图纸文件')
            or cls._value(detail, 'drawing_file_name')
            or cls._value(detail, 'drawingFileName')
        )
        status_text = str(status or '').strip()
        has_image = bool(str(preview_url or download_url or '').strip()) or status_text in {'有图', '有图片', '有'}
        if not status_text and (preview_url or download_url or file_name):
            status_text = '有图'
        if not status_text:
            status_text = '无图'
        return {
            'imageStatus': '有图' if has_image else status_text,
            'imagePreviewUrl': str(preview_url or '').strip() or None,
            'imageDownloadUrl': str(download_url or '').strip() or None,
            'imageFileName': str(file_name or '').strip() or None,
        }

    @classmethod
    def _parse_detail_remark_parts(cls, remark: str) -> dict[str, str]:
        values: dict[str, str] = {}
        for part in remark.split('|'):
            if ':' not in part and '：' not in part:
                continue
            separator = '：' if '：' in part else ':'
            key, value = part.split(separator, 1)
            key = key.strip()
            value = value.strip()
            if key and value:
                values[key] = value
        return values

    @classmethod
    async def _load_purchase_approval_details(cls, db, request_id: int) -> list[dict]:
        details = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
        detail_ids = [int(cls._value(item, 'id') or 0) for item in details if cls._value(item, 'id')]
        latest_decisions = await PurchaseRequestDetailScrapDecisionDao.get_latest_by_detail_ids(db, detail_ids)
        decision_map = {int(item.request_detail_id): item for item in latest_decisions}

        approval_details: list[dict] = []
        for detail in details:
            detail_id = int(cls._value(detail, 'id') or 0)
            original_quantity = cls._to_float(cls._value(detail, 'quantity'))
            adjusted_quantity = original_quantity
            decision = decision_map.get(detail_id)
            if decision and getattr(decision, 'status', None) in {'active', 'used'}:
                adjusted_quantity = cls._to_float(getattr(decision, 'purchase_quantity_after_deduction', None))
            if adjusted_quantity <= 0:
                continue
            approval_details.append(cls._approval_detail_payload(detail, adjusted_quantity))
        return approval_details

    @classmethod
    async def get_task_detail_services(cls, db, task_id: int, user_id: int, is_admin: bool = False) -> dict:
        task = await WorkflowDao.get_todo_task_by_id(db, task_id)
        if not task:
            raise ValueError('待办任务不存在')
        if int(task.assignee_id or 0) != int(user_id) and not is_admin:
            raise ValueError('无权查看该待办任务')

        instance = await WorkflowDao.get_process_instance_by_id(db, task.instance_id)
        if not instance:
            raise ValueError('审批实例不存在')

        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(task.business_id))
        if not purchase_request:
            raise ValueError('采购申请不存在')

        details = await cls._load_purchase_approval_details(db, int(task.business_id))
        records = await WorkflowDao.get_approval_records_by_instance_id(db, task.instance_id)

        request_payload = cls._build_request_payload(purchase_request)
        request_payload['totalQuantity'] = sum(cls._to_float(cls._value(item, 'quantity')) for item in details)

        return {
            'task': {
                'taskId': task.id,
                'instanceId': task.instance_id,
                'nodeName': task.node_name,
                'approvalStatus': cls._normalize_approval_status(purchase_request),
                'sourceMode': cls.WORKFLOW_SOURCE_MODE,
            },
            'request': request_payload,
            'details': details,
            'records': records,
            'instance': instance,
        }

    @classmethod
    async def get_request_detail_services(cls, db, request_id: int, user_id: int, is_admin: bool = False) -> dict:
        purchase_request = await PurchaseRequestDao.get_purchase_request_base_by_id(db, request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')

        details = await cls._load_purchase_approval_details(db, request_id)
        instance = await WorkflowDao.get_process_instance_by_business(db, 'purchase_request', request_id)
        records = []
        pending_task = None
        source_mode = cls.LEGACY_SOURCE_MODE
        node_name = cls.LEGACY_NODE_NAME

        if instance:
            source_mode = cls.WORKFLOW_SOURCE_MODE
            node_name = getattr(instance, 'current_node_name', None) or cls.LEGACY_NODE_NAME
            records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
            pending_tasks = await WorkflowDao.get_pending_tasks_by_instance(db, instance.id)
            pending_task = next(
                (task for task in pending_tasks if int(getattr(task, 'assignee_id', 0) or 0) == int(user_id)),
                None,
            )
            if not pending_task and is_admin:
                pending_task = next(iter(pending_tasks), None)

        request_payload = cls._build_request_payload(purchase_request)
        request_payload['totalQuantity'] = sum(cls._to_float(cls._value(item, 'quantity')) for item in details)

        return {
            'task': {
                'taskId': getattr(pending_task, 'id', None),
                'instanceId': getattr(instance, 'id', None),
                'nodeName': node_name,
                'approvalStatus': cls._normalize_approval_status(purchase_request),
                'sourceMode': source_mode,
            },
            'request': request_payload,
            'details': details,
            'records': records,
            'instance': instance,
        }
