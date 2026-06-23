import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

from common.vo import PageModel
from module_admin.entity.vo.purchase_approval_vo import PurchaseApprovalActionModel, PurchaseApprovalTodoQueryModel
from module_admin.service.purchase_approval_service import PurchaseApprovalService


class PurchaseApprovalServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_approval_detail_payload_extracts_drawing_from_remark(self):
        detail = SimpleNamespace(
            id=1,
            material_no='M250238-P4-A01',
            material_name='顶针销',
            material_mark='',
            specification='M250238-P4-A01',
            quantity=1,
            supplier_name=None,
            ordered_quantity=0,
            arrival_confirmed_quantity=0,
            inbound_quantity=0,
            remark='图纸:有图 | 图纸预览:/design/upload/standard-drawing-preview?fileName=A01.png | 图纸文件:A01.png',
        )

        payload = PurchaseApprovalService._approval_detail_payload(detail, 1)

        self.assertEqual(payload['imageStatus'], '有图')
        self.assertEqual(payload['imagePreviewUrl'], '/design/upload/standard-drawing-preview?fileName=A01.png')
        self.assertEqual(payload['imageFileName'], 'A01.png')

    async def test_approval_detail_payload_defaults_missing_drawing_to_no_image(self):
        detail = SimpleNamespace(
            id=2,
            material_no='M250238-P4-A02',
            material_name='板金件',
            material_mark='',
            specification='M250238-P4-A02',
            quantity=1,
            supplier_name=None,
            ordered_quantity=0,
            arrival_confirmed_quantity=0,
            inbound_quantity=0,
            remark='图纸:无图',
        )

        payload = PurchaseApprovalService._approval_detail_payload(detail, 1)

        self.assertEqual(payload['imageStatus'], '无图')
        self.assertIsNone(payload['imagePreviewUrl'])

    async def test_get_todo_list_enriches_purchase_request_fields(self):
        todo = SimpleNamespace(
            id=101,
            instance_id=201,
            business_type='purchase_request',
            business_id=301,
            business_no='PR301',
            title='测试待办',
            node_name='采购主管审批',
            created_at='2026-05-08 15:00:00',
        )
        page = PageModel(rows=[todo], pageNum=1, pageSize=10, total=1, hasNext=False)
        request_row = SimpleNamespace(
            applicant_name='张三',
            department='采购部',
            total_amount=88.5,
            expected_date='2026-05-20',
            approval_status='pending',
        )

        with (
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_list',
                AsyncMock(return_value=page),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_map_by_ids',
                AsyncMock(return_value={301: request_row}),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_legacy_pending_purchase_request_list',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseApprovalService._load_purchase_approval_details',
                AsyncMock(return_value=[{'id': 1}, {'id': 2}]),
            ),
        ):
            result = await PurchaseApprovalService.get_todo_list_services(
                SimpleNamespace(),
                PurchaseApprovalTodoQueryModel(page_num=1, page_size=10),
                7,
            )

        self.assertEqual(result.rows[0]['taskId'], 101)
        self.assertEqual(result.rows[0]['applicantName'], '张三')
        self.assertEqual(result.rows[0]['approvalStatus'], 'pending')
        self.assertEqual(result.rows[0]['sourceMode'], 'workflow')
        self.assertEqual(result.rows[0]['requestId'], 301)
        self.assertEqual(result.rows[0]['itemCount'], 2)

    async def test_get_todo_list_skips_design_upload_before_design_approval(self):
        todo = SimpleNamespace(
            id=102,
            instance_id=202,
            business_type='purchase_request',
            business_id=302,
            business_no='PR302',
            title='bootstrapped todo',
            node_name='purchase approval',
            created_at='2026-06-11 17:58:23',
        )
        page = PageModel(rows=[todo], pageNum=1, pageSize=10, total=1, hasNext=False)
        request_row = SimpleNamespace(
            id=302,
            request_no='PR302',
            source_system='design_upload',
            approval_status='pending',
            title='设计未确认待办',
            node_name='采购主管审批',
            created_at='2026-05-08 15:00:00',
        )
        page = PageModel(rows=[todo], pageNum=1, pageSize=10, total=1, hasNext=False)
        request_row = SimpleNamespace(
            source_system='design_upload',
            approval_status='design_pending',
        )

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_unbootstrapped_design_upload_approval_request_list',
                AsyncMock(return_value=[{'id': 302, 'request_no': 'PR302', 'source_system': 'design_upload'}]),
            ) as get_unbootstrapped,
            patch.object(
                PurchaseApprovalService,
                '_bootstrap_purchase_approval_workflow',
                AsyncMock(),
            ) as bootstrap_workflow,
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_list',
                AsyncMock(return_value=page),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_map_by_ids',
                AsyncMock(return_value={302: request_row}),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_legacy_pending_purchase_request_list',
                AsyncMock(return_value=[]),
            ),
            patch.object(PurchaseApprovalService, '_load_purchase_approval_details', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseApprovalService._load_purchase_approval_details',
                AsyncMock(return_value=[{'id': 1}]),
            ) as load_details,
        ):
            result = await PurchaseApprovalService.get_todo_list_services(
                SimpleNamespace(),
                PurchaseApprovalTodoQueryModel(page_num=1, page_size=10),
                7,
            )

        get_unbootstrapped.assert_awaited_once()
        bootstrap_workflow.assert_awaited_once()
        db.commit.assert_awaited_once()
        self.assertEqual(result.rows, [])
        load_details.assert_not_awaited()

    async def test_get_todo_list_accepts_camel_case_dict_workflow_rows(self):
        todo = {
            'id': 105,
            'instanceId': 205,
            'businessType': 'purchase_request',
            'businessId': 305,
            'businessNo': 'PR305',
            'title': 'dict todo row',
            'nodeName': 'purchase approval',
            'createdAt': '2026-05-08 17:00:00',
        }
        page = PageModel(rows=[todo], pageNum=1, pageSize=10, total=1, hasNext=False)

        with (
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_list',
                AsyncMock(return_value=page),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_map_by_ids',
                AsyncMock(return_value={305: SimpleNamespace(approval_status='pending')}),
            ) as get_purchase_request_map_by_ids,
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_legacy_pending_purchase_request_list',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseApprovalService._load_purchase_approval_details',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseApprovalService.get_todo_list_services(
                SimpleNamespace(),
                PurchaseApprovalTodoQueryModel(page_num=1, page_size=10),
                7,
            )

        get_purchase_request_map_by_ids.assert_awaited_once_with(SimpleNamespace(), [305])
        self.assertEqual(result.rows[0]['taskId'], 105)
        self.assertEqual(result.rows[0]['instanceId'], 205)
        self.assertEqual(result.rows[0]['requestId'], 305)
        self.assertEqual(result.rows[0]['businessNo'], 'PR305')

    async def test_get_todo_list_skips_workflow_rows_without_purchase_request(self):
        todo = SimpleNamespace(
            id=106,
            instance_id=206,
            business_type='purchase_request',
            business_id=306,
            business_no='PR306',
            title='orphan workflow todo',
            node_name='purchase approval',
            created_at='2026-05-08 18:00:00',
        )
        page = PageModel(rows=[todo], pageNum=1, pageSize=10, total=1, hasNext=False)

        with (
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_list',
                AsyncMock(return_value=page),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_map_by_ids',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_legacy_pending_purchase_request_list',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseApprovalService.get_todo_list_services(
                SimpleNamespace(),
                PurchaseApprovalTodoQueryModel(page_num=1, page_size=10),
                7,
            )

        self.assertEqual(result.total, 0)

    async def test_get_todo_list_includes_legacy_pending_requests(self):
        workflow_page = PageModel(rows=[], pageNum=1, pageSize=10, total=0, hasNext=False)
        legacy_page = PageModel(
            rows=[
                {
                    'id': 302,
                    'request_no': 'PR302',
                    'title': '旧待审批采购单',
                    'applicant_name': '李四',
                    'department': '采购部',
                    'total_amount': 99.8,
                    'expected_date': '2026-05-21',
                    'created_at': '2026-05-08 09:00:00',
                    'approval_status': None,
                    'workflow_instance_id': None,
                }
            ],
            pageNum=1,
            pageSize=10,
            total=1,
            hasNext=False,
        )

        with (
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_list',
                AsyncMock(return_value=workflow_page),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_legacy_pending_purchase_request_list',
                AsyncMock(return_value=legacy_page.rows),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseApprovalService._load_purchase_approval_details',
                AsyncMock(return_value=[{'id': 3}]),
            ),
        ):
            result = await PurchaseApprovalService.get_todo_list_services(
                SimpleNamespace(),
                PurchaseApprovalTodoQueryModel(page_num=1, page_size=10),
                7,
            )

        self.assertEqual(result.total, 1)
        self.assertEqual(result.rows[0]['sourceMode'], 'legacy_pending')
        self.assertEqual(result.rows[0]['requestId'], 302)
        self.assertIsNone(result.rows[0]['taskId'])
        self.assertEqual(result.rows[0]['itemCount'], 1)

    async def test_get_todo_list_filters_orphan_workflow_task(self):
        todo = SimpleNamespace(
            id=105,
            instance_id=205,
            business_type='purchase_request',
            business_id=305,
            business_no='PR305',
            title='orphan task',
            node_name='purchase approval',
            created_at='2026-05-08 17:00:00',
        )
        page = PageModel(rows=[todo], pageNum=1, pageSize=10, total=1, hasNext=False)

        with (
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_list',
                AsyncMock(return_value=page),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_map_by_ids',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_legacy_pending_purchase_request_list',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseApprovalService.get_todo_list_services(
                SimpleNamespace(),
                PurchaseApprovalTodoQueryModel(page_num=1, page_size=10),
                7,
            )

        self.assertEqual(result.total, 0)
        self.assertEqual(result.rows, [])

    async def test_approve_legacy_pending_request_bootstraps_workflow_and_approves_task(self):
        db = SimpleNamespace(commit=AsyncMock())
        request_row = SimpleNamespace(
            id=18,
            request_no='PR18',
            title='旧待审批主单',
            applicant_id=12,
            applicant_name='张三',
        )
        pending_task = SimpleNamespace(id=801, assignee_id=7)

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request_row),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.start_process_services',
                AsyncMock(return_value=SimpleNamespace(id=9010)),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_pending_tasks_by_instance',
                AsyncMock(return_value=[pending_task]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.approve_services',
                AsyncMock(),
            ) as approve_services,
        ):
            await PurchaseApprovalService.approve_task_services(
                db,
                PurchaseApprovalActionModel(request_id=18, source_mode='legacy_pending', comment='同意'),
                7,
                '李主管',
            )

        approve_model = approve_services.await_args.args[1]
        self.assertEqual(approve_model.task_id, 801)
        self.assertEqual(approve_model.action, 'approve')
        db.commit.assert_awaited_once()

    async def test_admin_can_approve_pending_request_without_own_assigned_task(self):
        db = SimpleNamespace(commit=AsyncMock())
        request_row = SimpleNamespace(
            id=19,
            request_no='PR19',
            title='管理员越权审批',
            applicant_id=12,
            applicant_name='张三',
        )
        pending_task = SimpleNamespace(id=802, assignee_id=9)

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request_row),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=SimpleNamespace(id=9011)),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_pending_tasks_by_instance',
                AsyncMock(return_value=[pending_task]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.approve_services',
                AsyncMock(),
            ) as approve_services,
        ):
            await PurchaseApprovalService.approve_task_services(
                db,
                PurchaseApprovalActionModel(request_id=19, source_mode='workflow', comment='同意'),
                1,
                '超级管理员',
                is_admin=True,
            )

        approve_model = approve_services.await_args.args[1]
        self.assertEqual(approve_model.task_id, 802)
        db.commit.assert_awaited_once()

    async def test_existing_workflow_task_is_used_before_design_upload_ready_guard(self):
        db = SimpleNamespace(commit=AsyncMock())
        request_row = SimpleNamespace(
            id=21,
            request_no='PR21',
            title='设计上传已流转单',
            applicant_id=12,
            applicant_name='张三',
            source_system='design_upload',
            approval_status='design_approved',
        )
        pending_task = SimpleNamespace(id=803, assignee_id=7)

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request_row),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=SimpleNamespace(id=9012)),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_pending_tasks_by_instance',
                AsyncMock(return_value=[pending_task]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.start_process_services',
                AsyncMock(),
            ) as start_process_services,
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.approve_services',
                AsyncMock(),
            ) as approve_services,
        ):
            await PurchaseApprovalService.approve_task_services(
                db,
                PurchaseApprovalActionModel(request_id=21, comment='同意'),
                7,
                '采购主管',
            )

        start_process_services.assert_not_awaited()
        approve_model = approve_services.await_args.args[1]
        self.assertEqual(approve_model.task_id, 803)
        db.commit.assert_awaited_once()

    async def test_admin_can_approve_legacy_request_when_workflow_creates_no_tasks(self):
        db = SimpleNamespace(commit=AsyncMock())
        request_row = SimpleNamespace(
            id=20,
            request_no='PR20',
            title='无人审批节点兜底',
            applicant_id=12,
            applicant_name='张三',
        )
        created_tasks = []

        async def _add_todo_task(_db, task):
            task.id = 804
            created_tasks.append(task)
            return task

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request_row),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.start_process_services',
                AsyncMock(
                    return_value=SimpleNamespace(
                        id=9012,
                        current_node_id=2,
                        current_node_name='采购主管审批',
                        business_type='purchase_request',
                        business_id=20,
                        business_no='PR20',
                        title='无人审批节点兜底',
                    )
                ),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_pending_tasks_by_instance',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.add_todo_task',
                AsyncMock(side_effect=_add_todo_task),
            ),
            patch(
                'module_admin.service.purchase_approval_service.UserDao.get_user_basic_by_id',
                AsyncMock(return_value=SimpleNamespace(user_id=1, user_name='admin')),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.approve_services',
                AsyncMock(),
            ) as approve_services,
        ):
            await PurchaseApprovalService.approve_task_services(
                db,
                PurchaseApprovalActionModel(request_id=20, source_mode='legacy_pending', comment='同意'),
                1,
                '超级管理员',
                is_admin=True,
            )

        self.assertEqual(len(created_tasks), 1)
        self.assertEqual(created_tasks[0].assignee_id, 1)
        approve_model = approve_services.await_args.args[1]
        self.assertEqual(approve_model.task_id, 804)
        db.commit.assert_awaited_once()

    async def test_get_request_detail_returns_legacy_pending_detail_without_task(self):
        db = SimpleNamespace()
        request_row = {
            'id': 66,
            'request_no': 'PR66',
            'title': '旧待审批详情',
            'applicant_name': '王五',
            'department': '采购部',
            'approval_status': None,
            'remark': '兼容详情',
        }
        detail_rows = [SimpleNamespace(id=1, part_no='A-01')]

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request_row),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id',
                AsyncMock(return_value=detail_rows),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDetailScrapDecisionDao.get_latest_by_detail_ids',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseApprovalService.get_request_detail_services(db, 66, 7)

        self.assertEqual(result['task']['sourceMode'], 'legacy_pending')
        self.assertIsNone(result['task']['taskId'])
        self.assertEqual(result['request']['requestNo'], 'PR66')

    async def test_admin_can_view_task_detail_owned_by_other_user(self):
        db = SimpleNamespace()
        task = SimpleNamespace(id=807, instance_id=9007, business_id=77, assignee_id=9, node_name='purchase approval')
        instance = SimpleNamespace(id=9007)
        purchase_request = SimpleNamespace(
            id=77,
            request_no='PR77',
            title='admin detail',
            applicant_name='applicant',
            approval_status='pending',
        )

        with (
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_by_id',
                AsyncMock(return_value=task),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_id',
                AsyncMock(return_value=instance),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=purchase_request),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_approval_records_by_instance_id',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseApprovalService.get_task_detail_services(db, 807, 1, is_admin=True)

        self.assertEqual(result['task']['taskId'], 807)
        self.assertEqual(result['request']['requestNo'], 'PR77')

    async def test_admin_request_detail_returns_pending_task_owned_by_other_user(self):
        db = SimpleNamespace()
        request_row = {
            'id': 67,
            'request_no': 'PR67',
            'title': '管理员查看审批详情',
            'applicant_name': '王五',
            'department': '采购部',
            'approval_status': 'pending',
            'remark': '管理员可见待办',
        }
        instance = SimpleNamespace(id=9001, current_node_name='采购主管审批')
        pending_task = SimpleNamespace(id=803, assignee_id=9)

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request_row),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=instance),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_approval_records_by_instance_id',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_pending_tasks_by_instance',
                AsyncMock(return_value=[pending_task]),
            ),
        ):
            result = await PurchaseApprovalService.get_request_detail_services(db, 67, 1, is_admin=True)

        self.assertEqual(result['task']['sourceMode'], 'workflow')
        self.assertEqual(result['task']['taskId'], 803)

    async def test_admin_todo_list_uses_unfiltered_workflow_tasks(self):
        todo = SimpleNamespace(
            id=104,
            instance_id=204,
            business_type='purchase_request',
            business_id=304,
            business_no='PR304',
            title='管理员待办',
            node_name='采购主管审批',
            created_at='2026-05-08 16:00:00',
        )
        page = PageModel(rows=[todo], pageNum=1, pageSize=10, total=1, hasNext=False)

        with (
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_todo_task_list',
                AsyncMock(return_value=page),
            ) as get_todo_task_list,
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_map_by_ids',
                AsyncMock(return_value={304: SimpleNamespace(approval_status='pending')}),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_legacy_pending_purchase_request_list',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseApprovalService._load_purchase_approval_details',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseApprovalService.get_todo_list_services(
                SimpleNamespace(),
                PurchaseApprovalTodoQueryModel(page_num=1, page_size=10),
                1,
                is_admin=True,
            )

        todo_query = get_todo_task_list.await_args.args[1]
        self.assertIsNone(todo_query.assignee_id)
        self.assertEqual(result.rows[0]['taskId'], 104)

    async def test_get_request_detail_includes_design_upload_summary_fields(self):
        db = SimpleNamespace()
        request_row = {
            'id': 88,
            'request_no': 'PR88',
            'title': '设计上传采购申请',
            'applicant_name': '王五',
            'department': '采购部',
            'approval_status': 'pending',
            'design_order_type': 'new_model',
            'urgency_level': 'urgent',
            'expected_date': '2026-05-17 09:00:00',
            'remark': 'test',
        }
        detail_rows = [
            SimpleNamespace(id=1, quantity=5),
            SimpleNamespace(id=2, quantity=7),
        ]

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.get_purchase_request_base_by_id',
                AsyncMock(return_value=request_row),
                create=True,
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id',
                AsyncMock(return_value=detail_rows),
            ),
            patch(
                'module_admin.service.purchase_approval_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDetailScrapDecisionDao.get_latest_by_detail_ids',
                AsyncMock(return_value=[]),
            ),
        ):
            result = await PurchaseApprovalService.get_request_detail_services(db, 88, 7)

        self.assertEqual(result['request']['designOrderType'], 'new_model')
        self.assertEqual(result['request']['urgencyLevel'], 'urgent')
        self.assertEqual(result['request']['totalQuantity'], 12)

    async def test_reject_task_calls_workflow_with_reject_action(self):
        with patch(
            'module_admin.service.purchase_approval_service.WorkflowService.approve_services',
            AsyncMock(),
        ) as approve_services:
            await PurchaseApprovalService.reject_task_services(
                SimpleNamespace(commit=AsyncMock()),
                PurchaseApprovalActionModel(task_id=11, comment='请补充资料'),
                7,
                '李主管',
            )

        approve_model = approve_services.await_args.args[1]
        self.assertEqual(approve_model.action, 'reject')
        self.assertEqual(approve_model.task_id, 11)

    async def test_approve_task_updates_expected_date_before_workflow_approval(self):
        db = SimpleNamespace(commit=AsyncMock())

        with (
            patch(
                'module_admin.service.purchase_approval_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ) as edit_purchase_request_dao,
            patch(
                'module_admin.service.purchase_approval_service.WorkflowService.approve_services',
                AsyncMock(),
            ) as approve_services,
        ):
            await PurchaseApprovalService.approve_task_services(
                db,
                PurchaseApprovalActionModel(task_id=11, request_id=18, expected_date='2026-05-18'),
                7,
                'manager',
            )

        edit_purchase_request_dao.assert_awaited_once_with(
            db,
            {'id': 18, 'expected_date': datetime(2026, 5, 18, 0, 0)},
        )
        approve_model = approve_services.await_args.args[1]
        self.assertEqual(approve_model.action, 'approve')
        self.assertEqual(approve_model.task_id, 11)


if __name__ == '__main__':
    unittest.main()
