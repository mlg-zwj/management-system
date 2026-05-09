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
purchase_request_dao_stub.PurchaseRequestDao = type('PurchaseRequestDao', (), {})
sys.modules['module_admin.dao.purchase_request_dao'] = purchase_request_dao_stub

message_center_service_stub = types.ModuleType('module_admin.service.message_center_service')
message_center_service_stub.MessageCenterService = type('MessageCenterService', (), {})
sys.modules['module_admin.service.message_center_service'] = message_center_service_stub

from module_admin.service.workflow_service import WorkflowService
from module_admin.entity.vo.workflow_vo import StartProcessModel


class WorkflowServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_start_process_creates_role_based_todo_tasks(self):
        db = SimpleNamespace()
        process_definition = SimpleNamespace(
            id=10,
            process_code='purchase_request_approval',
            process_name='Purchase Request Approval',
            status='active',
        )
        start_node = SimpleNamespace(id=100, node_type='start', node_name='Start')
        approval_node = SimpleNamespace(
            id=101,
            node_type='approval',
            node_name='Manager Approval',
            approver_type='role',
            role_ids='5',
            approver_ids=None,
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


if __name__ == '__main__':
    unittest.main()
