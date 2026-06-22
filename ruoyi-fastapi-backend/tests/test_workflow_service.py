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
from module_admin.entity.vo.workflow_vo import ApproveModel, NodeDefinitionModel, StartProcessModel, TodoTaskPageQueryModel


class WorkflowServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_non_approval_definition_node_uses_non_null_approver_type(self):
        node = NodeDefinitionModel(
            node_code='START',
            node_name='发起',
            node_type='start',
            approver_type=None,
            approver_ids='',
            role_ids='',
            selection_mode='role_auto',
        )

        payload = WorkflowService._normalize_definition_node_payload(node)

        self.assertEqual(payload['approver_type'], 'user')
        self.assertEqual(payload['approver_ids'], '')
        self.assertEqual(payload['role_ids'], '')
        self.assertEqual(payload['selection_mode'], 'role_auto')
        self.assertEqual(payload['allow_submitter_override'], 0)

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

    async def test_get_launch_config_returns_approval_nodes_with_role_candidates(self):
        db = SimpleNamespace()
        process_definition = SimpleNamespace(
            id=10,
            process_code='purchase_request_approval',
            process_name='Purchase Request Approval',
            process_type='purchase',
            description='Purchase approval template',
            status='active',
            version=3,
        )
        start_node = SimpleNamespace(id=100, node_type='start', node_order=1)
        approval_node = SimpleNamespace(
            id=101,
            node_code='MANAGER_APPROVAL',
            node_type='approval',
            node_name='Manager Approval',
            node_order=2,
            approver_type='role',
            role_ids='5,6',
            approver_ids=None,
            selection_mode='role_user_select',
            allow_submitter_override=1,
            comment_required=1,
            node_config_json='{"stage":"manager"}',
        )
        role_5 = SimpleNamespace(role_id=5, role_name='采购主管', role_key='purchase_manager')
        role_6 = SimpleNamespace(role_id=6, role_name='总经理', role_key='general_manager')
        user_7 = SimpleNamespace(user_id=7, user_name='alice', nick_name='Alice')
        user_8 = SimpleNamespace(user_id=8, user_name='bob', nick_name='Bob')
        user_9 = SimpleNamespace(user_id=9, user_name='carol', nick_name='Carol')

        with (
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_process_definition_by_code',
                AsyncMock(return_value=process_definition),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_node_definitions_by_process_id',
                AsyncMock(return_value=[start_node, approval_node]),
            ),
            patch(
                'module_admin.service.workflow_service.RoleDao.get_role_by_id',
                AsyncMock(side_effect=[role_5, role_6]),
            ) as get_role_by_id,
            patch(
                'module_admin.service.workflow_service.UserDao.get_user_list_by_role_id',
                AsyncMock(side_effect=[[user_7, user_8], [user_8, user_9]]),
            ) as get_user_list_by_role_id,
        ):
            result = await WorkflowService.get_launch_config_services(db, 'purchase_request_approval')

        payload = result.model_dump(by_alias=True)
        self.assertEqual(payload['process']['processCode'], 'purchase_request_approval')
        self.assertEqual(len(payload['nodes']), 1)
        node = payload['nodes'][0]
        self.assertEqual(node['nodeCode'], 'MANAGER_APPROVAL')
        self.assertEqual(node['selectionMode'], 'role_user_select')
        self.assertTrue(node['allowSubmitterOverride'])
        self.assertTrue(node['commentRequired'])
        self.assertEqual(node['nodeConfig'], {'stage': 'manager'})
        self.assertEqual(node['roleIds'], [5, 6])
        self.assertEqual([role['roleName'] for role in node['roles']], ['采购主管', '总经理'])
        self.assertEqual([user['userId'] for user in node['roles'][0]['candidateUsers']], [7, 8])
        self.assertEqual([user['userId'] for user in node['candidateUsers']], [7, 8, 9])
        get_role_by_id.assert_any_await(db, 5)
        get_role_by_id.assert_any_await(db, 6)
        get_user_list_by_role_id.assert_any_await(db, 5)
        get_user_list_by_role_id.assert_any_await(db, 6)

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

    async def test_start_process_resolves_dept_head_from_initiator_department(self):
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
            node_code='DEPT_HEAD_APPROVAL',
            node_type='approval',
            node_name='Dept Head Approval',
            node_order=2,
            approver_type='dept_head',
            role_ids='',
            approver_ids=None,
            selection_mode='role_auto',
        )
        initiator = SimpleNamespace(user_id=12, user_name='initiator', nick_name='Initiator', dept_id=30)
        dept = SimpleNamespace(dept_id=30, leader='manager')
        manager = SimpleNamespace(user_id=21, user_name='manager', nick_name='Manager', dept_id=30)
        todo_tasks: list = []
        instance_nodes: list = []

        async def _add_process_instance(_db, instance):
            instance.id = 501
            return instance

        async def _add_todo_task(_db, task):
            todo_tasks.append(task)
            return task

        async def _add_instance_node(_db, instance_node):
            instance_nodes.append(instance_node)
            return instance_node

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
                AsyncMock(side_effect=_add_instance_node),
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
                'module_admin.dao.user_dao.UserDao.get_user_basic_by_id',
                AsyncMock(side_effect=[initiator, manager]),
            ) as get_user_basic_by_id,
            patch(
                'module_admin.dao.user_dao.UserDao.get_user_dept_info',
                AsyncMock(return_value=dept),
            ) as get_user_dept_info,
            patch(
                'module_admin.dao.user_dao.UserDao.get_user_by_dept_and_display_name',
                AsyncMock(return_value=manager),
            ) as get_user_by_dept_and_display_name,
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
        get_user_basic_by_id.assert_any_await(db, 12)
        get_user_dept_info.assert_awaited_once_with(db, 30)
        get_user_by_dept_and_display_name.assert_awaited_once_with(db, 30, 'manager')
        self.assertEqual([task.assignee_id for task in todo_tasks], [21])
        self.assertEqual([task.assignee_name for task in todo_tasks], ['Manager'])
        self.assertEqual(instance_nodes[0].approver_type, 'dept_head')
        self.assertEqual(instance_nodes[0].approver_user_ids, '21')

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

    async def test_handle_approve_uses_instance_snapshot_assignees_for_next_node(self):
        db = SimpleNamespace()
        instance = SimpleNamespace(
            id=502,
            process_id=10,
            current_node_id=101,
            current_node_name='First Approval',
            status='pending',
        )
        task = SimpleNamespace(node_id=101)
        current_node = SimpleNamespace(id=101, node_type='approval', next_node_id=None)
        first_node = SimpleNamespace(id=101, node_type='approval', node_order=1)
        next_node = SimpleNamespace(id=102, node_type='approval', node_order=2, node_name='Second Approval')
        started_instance_node = SimpleNamespace(status='waiting', started_at=None)
        next_instance_node = SimpleNamespace(approver_user_ids='88,99')

        with (
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_node_definition_by_id',
                AsyncMock(return_value=current_node),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_node_definitions_by_process_id',
                AsyncMock(return_value=[first_node, next_node]),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.update_process_instance',
                AsyncMock(),
            ) as update_process_instance,
            patch(
                'module_admin.service.workflow_service.WorkflowDao.get_instance_node_by_node_id',
                AsyncMock(side_effect=[started_instance_node, next_instance_node]),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowDao.update_instance_node',
                AsyncMock(),
            ),
            patch(
                'module_admin.service.workflow_service.WorkflowService._create_todo_task',
                AsyncMock(),
            ) as create_todo_task,
        ):
            await WorkflowService._handle_approve(db, instance, task, user_id=7, user_name='alice')

        self.assertEqual(instance.current_node_id, 102)
        self.assertEqual(instance.current_node_name, 'Second Approval')
        update_process_instance.assert_awaited_once_with(db, instance)
        create_todo_task.assert_awaited_once_with(db, instance, next_node, assignee_ids=[88, 99])


if __name__ == '__main__':
    unittest.main()
