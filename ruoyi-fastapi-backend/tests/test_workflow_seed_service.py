import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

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


class _ListResult:
    def __init__(self, values):
        self._values = values

    def scalars(self):
        return self

    def all(self):
        return self._values


class WorkflowSeedServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_ensure_legacy_process_helpers_retire_instead_of_create(self):
        legacy_process = SimpleNamespace(id=21, process_code='purchase_request_approval', status='active', is_deleted=0)
        legacy_node = SimpleNamespace(process_id=21, is_deleted=0)
        db = SimpleNamespace(
            execute=AsyncMock(side_effect=[_ListResult([legacy_process]), _ListResult([legacy_node])]),
            add=Mock(),
            flush=AsyncMock(),
        )

        await WorkflowSeedService.ensure_purchase_request_approval_process(db)

        self.assertEqual(legacy_process.status, 'inactive')
        self.assertEqual(legacy_process.is_deleted, 1)
        self.assertEqual(legacy_node.is_deleted, 1)
        db.add.assert_not_called()

    async def test_ensure_design_new_model_approval_process_creates_two_approval_nodes(self):
        db = SimpleNamespace(
            execute=AsyncMock(return_value=_ScalarResult(None)),
            add=Mock(),
            flush=AsyncMock(side_effect=self._assign_ids),
        )

        with patch.object(
            WorkflowSeedService,
            '_resolve_purchase_manager_role_ids',
            AsyncMock(return_value='32'),
        ):
            await WorkflowSeedService.ensure_design_new_model_approval_process(db)

        created_processes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'process_code')]
        created_nodes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'node_code')]
        process = next(item for item in created_processes if item.process_code == 'design_new_model_approval')
        approval_nodes = [node for node in created_nodes if node.node_type == 'approval']
        self.assertEqual(process.process_name, '设计新模审批')
        self.assertEqual(process.process_type, 'design_new_model')
        self.assertEqual([node.node_code for node in approval_nodes], ['DESIGN_MANAGER_APPROVAL', 'PURCHASE_MANAGER_APPROVAL'])
        self.assertEqual([node.approver_type for node in approval_nodes], ['dept_head', 'role'])
        self.assertEqual([node.selection_mode for node in approval_nodes], ['role_auto', 'role_user_select'])
        self.assertEqual(approval_nodes[0].role_ids, '')

    async def test_ensure_design_new_model_approval_process_migrates_first_node_to_dept_head(self):
        process = SimpleNamespace(
            id=31,
            process_code='design_new_model_approval',
            process_name='旧名称',
            process_type='old_type',
            description='旧描述',
            status='inactive',
            is_deleted=0,
        )
        design_node = SimpleNamespace(
            process_id=31,
            node_code='DESIGN_MANAGER_APPROVAL',
            approver_type='role',
            approver_ids='99',
            role_ids='36',
            selection_mode='role_auto',
        )
        purchase_node = SimpleNamespace(
            process_id=31,
            node_code='PURCHASE_MANAGER_APPROVAL',
            approver_type='role',
            approver_ids='',
            role_ids='32',
            selection_mode='role_auto',
        )
        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    _ScalarResult(process),
                    _ScalarResult(design_node),
                    _ScalarResult(purchase_node),
                ]
            ),
            add=Mock(),
            flush=AsyncMock(),
        )

        with patch.object(
            WorkflowSeedService,
            '_resolve_purchase_manager_role_ids',
            AsyncMock(return_value='32'),
        ):
            await WorkflowSeedService.ensure_design_new_model_approval_process(db)

        self.assertEqual(process.process_name, '设计新模审批')
        self.assertEqual(process.process_type, 'design_new_model')
        self.assertEqual(process.status, 'active')
        self.assertEqual(design_node.approver_type, 'dept_head')
        self.assertEqual(design_node.approver_ids, '')
        self.assertEqual(design_node.role_ids, '')
        self.assertEqual(design_node.selection_mode, 'role_auto')
        self.assertEqual(purchase_node.approver_type, 'role')
        self.assertEqual(purchase_node.selection_mode, 'role_user_select')
        db.add.assert_not_called()
        db.flush.assert_awaited()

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
        self.assertEqual(process.process_name, '设计修改模审批')
        self.assertEqual(process.process_type, 'design_modify_model')
        self.assertEqual(
            [node.node_code for node in approval_nodes],
            ['DESIGN_MANAGER_APPROVAL', 'GENERAL_MANAGER_APPROVAL', 'PURCHASE_MANAGER_APPROVAL'],
        )
        self.assertEqual([node.approver_type for node in approval_nodes], ['dept_head', 'role', 'role'])
        self.assertEqual([node.selection_mode for node in approval_nodes], ['role_auto', 'role_user_select', 'role_user_select'])
        self.assertEqual(approval_nodes[0].role_ids, '')

    async def test_ensure_production_outsource_approval_process_creates_production_control_node(self):
        db = SimpleNamespace(
            execute=AsyncMock(return_value=_ScalarResult(None)),
            add=Mock(),
            flush=AsyncMock(side_effect=self._assign_ids),
        )

        with patch.object(
            WorkflowSeedService,
            '_resolve_production_control_role_ids',
            AsyncMock(return_value='39'),
        ):
            await WorkflowSeedService.ensure_production_outsource_approval_process(db)

        created_processes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'process_code')]
        created_nodes = [call.args[0] for call in db.add.call_args_list if hasattr(call.args[0], 'node_code')]
        process = next(item for item in created_processes if item.process_code == 'production_outsource_approval')
        approval_nodes = [node for node in created_nodes if node.node_type == 'approval']
        self.assertEqual(process.process_name, '排产委外审批')
        self.assertEqual(process.process_type, 'production_outsource')
        self.assertEqual([node.node_code for node in approval_nodes], ['PRODUCTION_CONTROL_APPROVAL'])
        self.assertEqual([node.node_name for node in approval_nodes], ['生管审批'])
        self.assertEqual([node.approver_type for node in approval_nodes], ['role'])
        self.assertEqual([node.selection_mode for node in approval_nodes], ['role_user_select'])
        self.assertEqual(approval_nodes[0].role_ids, '39')

    async def _assign_ids(self):
        return None


if __name__ == '__main__':
    unittest.main()
