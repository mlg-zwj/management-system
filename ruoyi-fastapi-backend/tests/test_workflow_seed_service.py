import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_admin.service.workflow_seed_service import WorkflowSeedService


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class WorkflowSeedServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_ensure_purchase_request_approval_process_creates_definition_when_missing(self):
        db = SimpleNamespace(
            execute=AsyncMock(return_value=_ScalarResult(None)),
            add=Mock(),
            flush=AsyncMock(side_effect=self._assign_ids),
        )

        self.created_ids = iter([11, 12, 13, 14])
        await WorkflowSeedService.ensure_purchase_request_approval_process(db)

        self.assertGreaterEqual(db.add.call_count, 3)
        self.assertGreaterEqual(db.flush.await_count, 3)
        created_nodes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'node_code')]
        approval_node = next(node for node in created_nodes if node.node_code == 'PURCHASE_MANAGER_APPROVAL')
        self.assertEqual(approval_node.role_ids, '1')

    async def test_ensure_purchase_request_approval_process_restores_soft_deleted_definition(self):
        process = SimpleNamespace(
            id=21,
            process_code='purchase_request_approval',
            process_name='旧采购审批',
            process_type='old',
            description='旧说明',
            status='inactive',
            version=1,
            is_deleted=1,
            updated_by=None,
        )
        approval_node = SimpleNamespace(
            process_id=21,
            node_code='PURCHASE_MANAGER_APPROVAL',
            approver_type='user',
            approver_ids='3',
            role_ids='old',
            selection_mode='manual',
            is_deleted=0,
        )
        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _ScalarResult(process),
                    _ScalarResult(None),
                    _ScalarResult(None),
                    _ScalarResult(approval_node),
                ]
            ),
            add=Mock(),
            flush=AsyncMock(),
        )

        await WorkflowSeedService.ensure_purchase_request_approval_process(db)

        db.add.assert_not_called()
        self.assertEqual(process.is_deleted, 0)
        self.assertEqual(process.status, 'active')
        self.assertEqual(process.process_name, '采购申请审批')
        self.assertEqual(process.process_type, 'purchase_request')
        self.assertEqual(process.updated_by, 1)
        self.assertEqual(approval_node.approver_type, 'role')
        self.assertEqual(approval_node.approver_ids, '')
        self.assertEqual(approval_node.role_ids, '1')
        self.assertEqual(approval_node.selection_mode, 'role_auto')

    async def test_ensure_design_order_approval_process_creates_joint_role_node(self):
        db = SimpleNamespace(
            execute=AsyncMock(return_value=_ScalarResult(None)),
            add=Mock(),
            flush=AsyncMock(side_effect=self._assign_ids),
        )

        await WorkflowSeedService.ensure_design_order_approval_process(db)

        created_processes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'process_code')]
        created_nodes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'node_code')]
        process = next(item for item in created_processes if item.process_code == 'design_order_approval')
        approval_node = next(node for node in created_nodes if node.node_code == 'DESIGN_JOINT_APPROVAL')
        self.assertEqual(process.process_type, 'design_order')
        self.assertEqual(approval_node.approver_type, 'role')
        self.assertEqual(approval_node.role_ids, '1')

    async def test_ensure_design_new_model_approval_process_creates_two_approval_nodes(self):
        db = SimpleNamespace(
            execute=AsyncMock(return_value=_ScalarResult(None)),
            add=Mock(),
            flush=AsyncMock(side_effect=self._assign_ids),
        )

        await WorkflowSeedService.ensure_design_new_model_approval_process(db)

        created_processes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'process_code')]
        created_nodes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'node_code')]
        process = next(item for item in created_processes if item.process_code == 'design_new_model_approval')
        approval_nodes = [node for node in created_nodes if node.node_type == 'approval']
        self.assertEqual(process.process_type, 'design_order')
        self.assertEqual([node.node_code for node in approval_nodes], ['DESIGN_MANAGER_APPROVAL', 'PURCHASE_MANAGER_APPROVAL'])

    async def test_ensure_design_modify_model_approval_process_creates_three_approval_nodes(self):
        db = SimpleNamespace(
            execute=AsyncMock(return_value=_ScalarResult(None)),
            add=Mock(),
            flush=AsyncMock(side_effect=self._assign_ids),
        )

        await WorkflowSeedService.ensure_design_modify_model_approval_process(db)

        created_processes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'process_code')]
        created_nodes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'node_code')]
        process = next(item for item in created_processes if item.process_code == 'design_modify_model_approval')
        approval_nodes = [node for node in created_nodes if node.node_type == 'approval']
        self.assertEqual(process.process_type, 'design_order')
        self.assertEqual(
            [node.node_code for node in approval_nodes],
            ['DESIGN_MANAGER_APPROVAL', 'GENERAL_MANAGER_APPROVAL', 'PURCHASE_MANAGER_APPROVAL'],
        )

    async def _assign_ids(self):
        return None


if __name__ == '__main__':
    unittest.main()
