import sys
import types
import unittest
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
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_to_camel=lambda value: value)
common_util_stub.CamelCaseUtil.transform_result = lambda value: value
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

purchase_request_dao_stub = types.ModuleType('module_admin.dao.purchase_request_dao')
purchase_request_dao_stub.PurchaseRequestDao = type(
    'PurchaseRequestDao',
    (),
    {
        'get_purchase_request_base_by_id': AsyncMock(return_value={'status': 0}),
    },
)
sys.modules['module_admin.dao.purchase_request_dao'] = purchase_request_dao_stub

message_center_service_stub = types.ModuleType('module_admin.service.message_center_service')
message_center_service_stub.MessageCenterService = type('MessageCenterService', (), {})
sys.modules['module_admin.service.message_center_service'] = message_center_service_stub

from module_admin.service.workflow_service import WorkflowService
from module_admin.entity.vo.workflow_vo import ApproveModel, StartProcessModel, TodoTaskPageQueryModel


class WorkflowServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_my_todo_list_filters_to_current_user_for_normal_user(self):
        db = SimpleNamespace()
        query = TodoTaskPageQueryModel()

        with patch(
            'module_admin.service.workflow_service.WorkflowDao.get_todo_task_list',
            AsyncMock(return_value={'rows': []}),
        ) as get_todo_task_list:
            result = await WorkflowService.get_my_todo_list_services(
                db,
                query,
                user_id=7,
                is_admin=False,
            )

        self.assertEqual(result, {'rows': []})
        self.assertEqual(query.assignee_id, 7)
        self.assertEqual(query.status, 'pending')
        get_todo_task_list.assert_awaited_once_with(db, query)

    async def test_my_todo_list_shows_all_pending_tasks_for_admin(self):
        db = SimpleNamespace()
        query = TodoTaskPageQueryModel()

        with patch(
            'module_admin.service.workflow_service.WorkflowDao.get_todo_task_list',
            AsyncMock(return_value={'rows': []}),
        ) as get_todo_task_list:
            result = await WorkflowService.get_my_todo_list_services(
                db,
                query,
                user_id=1,
                is_admin=True,
            )

        self.assertEqual(result, {'rows': []})
        self.assertIsNone(query.assignee_id)
        self.assertEqual(query.status, 'pending')
        get_todo_task_list.assert_awaited_once_with(db, query)

    async def test_start_process_creates_role_based_todo_tasks(self):
        db = SimpleNamespace()
        process_definition = SimpleNamespace(
            id=10,
            process_code='purchase_request_approval',
            process_name='Purchase Request Approval',
            status='active',
        )
        start_node = SimpleNamespace(id=100, node_code='START', node_type='start', node_name='Start', node_order=1)
        approval_node = SimpleNamespace(
            id=101,
            node_code='MANAGER_APPROVAL',
            node_type='approval',
            node_name='Manager Approval',
            node_order=2,
            approver_type='role',
            role_ids='5',
            approver_ids=None,
            selection_mode='role_auto',
        )
        users_for_role = [SimpleNamespace(user_id=7), SimpleNamespace(user_id=8)]
        todo_tasks: list = []

        async def _add_process_instance(_db, instance):
            instance.id = 501
            return instance

        async def _add_todo_task(_db, task):
            todo_tasks.append(task)
            return task

        with (
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_process_definition_by_code',
                AsyncMock(return_value=process_definition),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_node_definitions_by_process_id',
                AsyncMock(return_value=[start_node, approval_node]),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_process_instance',
                AsyncMock(side_effect=_add_process_instance),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_approval_record',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_instance_node',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_cc_task',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_todo_task',
                AsyncMock(side_effect=_add_todo_task),
            ),
            patch(
                'module_admin.dao.user_dao.UserDao.get_user_list_by_role_id',
                AsyncMock(return_value=users_for_role),
            ) as get_user_list_by_role_id,
            patch(
                'module_admin.dao.user_dao.UserDao.get_user_basic_by_id',
                AsyncMock(side_effect=[
                    SimpleNamespace(user_id=7, user_name='alice'),
                    SimpleNamespace(user_id=8, user_name='bob'),
                ]),
            ) as get_user_basic_by_id,
        ):
            instance = await WorkflowService.start_process_services(
                db,
                StartProcessModel(
                    process_code='purchase_request_approval',
                    business_type='purchase_request',
                    business_id=3001,
                    business_no='PR3001',
                    title='Purchase request',
                ),
                user_id=12,
                user_name='initiator',
            )

        self.assertEqual(instance.id, 501)
        get_user_list_by_role_id.assert_awaited_once_with(db, 5)
        self.assertEqual(get_user_basic_by_id.await_count, 2)
        self.assertCountEqual([task.assignee_id for task in todo_tasks], [7, 8])
        self.assertCountEqual([task.assignee_name for task in todo_tasks], ['alice', 'bob'])

    async def test_start_process_rejects_approval_node_without_candidates(self):
        db = SimpleNamespace()
        process_definition = SimpleNamespace(
            id=10,
            process_code='design_order_approval',
            process_name='Design Order Approval',
            status='active',
        )
        start_node = SimpleNamespace(id=100, node_code='START', node_type='start', node_name='Start', node_order=1)
        approval_node = SimpleNamespace(
            id=101,
            node_code='DESIGN_JOINT_APPROVAL',
            node_type='approval',
            node_name='Design Joint Approval',
            node_order=2,
            approver_type='role',
            role_ids='5',
            approver_ids=None,
            selection_mode='role_auto',
        )

        async def _add_process_instance(_db, instance):
            instance.id = 501
            return instance

        with (
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_process_instance_by_business',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_process_definition_by_code',
                AsyncMock(return_value=process_definition),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_node_definitions_by_process_id',
                AsyncMock(return_value=[start_node, approval_node]),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_process_instance',
                AsyncMock(side_effect=_add_process_instance),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_approval_record',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_instance_node',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_cc_task',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_todo_task',
                AsyncMock(),
            ) as add_todo_task,
            patch(
                'module_admin.dao.user_dao.UserDao.get_user_list_by_role_id',
                AsyncMock(return_value=[]),
            ),
        ):
            with self.assertRaisesRegex(ValueError, '未找到候选审批人'):
                await WorkflowService.start_process_services(
                    db,
                    StartProcessModel(
                        process_code='design_order_approval',
                        business_type='design_order',
                        business_id=3001,
                        business_no='DO3001',
                        title='Design order',
                    ),
                    user_id=12,
                    user_name='initiator',
                )

        add_todo_task.assert_not_awaited()

    async def test_admin_can_approve_task_assigned_to_other_user(self):
        db = SimpleNamespace()
        task = SimpleNamespace(
            id=700,
            status='pending',
            assignee_id=9,
            instance_id=501,
            node_id=101,
            node_name='Manager Approval',
        )
        instance = SimpleNamespace(
            id=501,
            status='pending',
            process_id=10,
            business_type='purchase_request',
            business_id=3001,
        )

        with (
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_todo_task_by_id',
                AsyncMock(return_value=task),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_process_instance_by_id',
                AsyncMock(return_value=instance),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_approval_record',
                AsyncMock(),
            ) as add_approval_record,
            patch(
                'module_admin.service.workflow_service.WorkflowDao.update_todo_task',
                AsyncMock(),
            ) as update_todo_task,
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_instance_node_by_node_id',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.cancel_todo_tasks_by_instance_node',
                AsyncMock(),
            ) as cancel_todo_tasks_by_instance_node,
            patch(
                'module_admin.service.workflow_service.WorkflowService._handle_approve',
                AsyncMock(),
            ) as handle_approve,
        ):
            await WorkflowService.approve_services(
                db,
                ApproveModel(task_id=700, action='approve', comment='管理员审批'),
                user_id=1,
                user_name='超级管理员',
                is_admin=True,
            )

        self.assertEqual(task.status, 'completed')
        add_approval_record.assert_awaited_once()
        update_todo_task.assert_awaited_once_with(db, task)
        cancel_todo_tasks_by_instance_node.assert_awaited_once_with(db, 501, 101)
        handle_approve.assert_awaited_once_with(db, instance, task, 1, '超级管理员')

    async def test_approve_cancels_parallel_todo_tasks_before_advancing_node(self):
        db = SimpleNamespace()
        task = SimpleNamespace(
            id=701,
            status='pending',
            assignee_id=7,
            assignee_name='alice',
            instance_id=502,
            node_id=102,
            node_name='Joint Approval',
        )
        instance = SimpleNamespace(
            id=502,
            status='pending',
            process_id=10,
            business_type='purchase_request',
            business_id=3002,
        )

        with (
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_todo_task_by_id',
                AsyncMock(return_value=task),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_process_instance_by_id',
                AsyncMock(return_value=instance),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.add_approval_record',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.update_todo_task',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_instance_node_by_node_id',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.cancel_todo_tasks_by_instance_node',
                AsyncMock(),
            ) as cancel_todo_tasks_by_instance_node,
            patch(
                'module_admin.service.workflow_service.WorkflowService._handle_approve',
                AsyncMock(),
            ) as handle_approve,
        ):
            await WorkflowService.approve_services(
                db,
                ApproveModel(task_id=701, action='approve', comment='通过'),
                user_id=7,
                user_name='alice',
            )

        cancel_todo_tasks_by_instance_node.assert_awaited_once_with(db, 502, 102)
        handle_approve.assert_awaited_once_with(db, instance, task, 7, 'alice')

    def test_workflow_service_uses_business_hook_registry(self):
        service_source = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'workflow_service.py'
        ).read_text(encoding='utf-8')
        hook_source = (
            BACKEND_ROOT / 'module_admin' / 'service' / 'workflow_business_hooks.py'
        ).read_text(encoding='utf-8')

        self.assertIn('WorkflowBusinessHookRegistry.ensure_todo_valid', service_source)
        self.assertIn('WorkflowBusinessHookRegistry.on_approved', service_source)
        self.assertIn('WorkflowBusinessHookRegistry.on_rejected', service_source)
        self.assertNotIn('DesignOrderService', service_source)
        self.assertNotIn('PurchaseApprovalHookService', service_source)
        self.assertNotIn('PurchaseRequestDao', service_source)
        self.assertIn("'purchase_request': PurchaseRequestWorkflowHook()", hook_source)
        self.assertIn("'design_order': DesignOrderWorkflowHook()", hook_source)

    async def test_handle_business_approved_delegates_to_registered_hook(self):
        db = SimpleNamespace()
        instance = SimpleNamespace(id=502, business_type='design_order', business_id=3002)
        last_record = SimpleNamespace(comment='同意')

        with (
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_approval_records_by_instance_id',
                AsyncMock(return_value=[last_record]),
            ) as get_records,
            patch(
                'module_admin.service.workflow_service.WorkflowBusinessHookRegistry.on_approved',
                AsyncMock(),
            ) as on_approved,
        ):
            await WorkflowService._handle_business_approved(
                db,
                instance,
                user_id=7,
                user_name='alice',
            )

        get_records.assert_awaited_once_with(db, 502)
        on_approved.assert_awaited_once_with(db, instance, last_record, 7, 'alice')


if __name__ == '__main__':
    unittest.main()
