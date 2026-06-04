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

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Network = _passthrough_validator
pydantic_validation_stub.Pattern = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
pydantic_validation_stub.Xss = _passthrough_validator
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

from module_admin.entity.vo.procedure_work_report_vo import ProcedureWorkReportModel
from module_admin.service.procedure_work_report_service import ProcedureWorkReportService


class ProcedureWorkReportServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_dashboard_row_internal_report_overrides_stale_outsource_flag(self):
        row = ProcedureWorkReportService._build_dashboard_row(
            {
                'reference': 'op-20',
                'operationplan_status': 'outsourced',
                'operation_name': 'P1 finish',
                'process_name': 'finish',
                'work_order_no': 'WO202606040001',
                'quantity': 1,
                'quantity_completed': 0,
                'is_outsourced': True,
                'latest_report_type': 'start',
            }
        )

        self.assertFalse(row['is_outsourced'])
        self.assertEqual(row['status'], 'running')
        self.assertEqual(row['operation_status'], 'running')

    async def test_last_operation_complete_syncs_work_order_finish_and_quality_pass(self):
        db = SimpleNamespace()
        report_time = datetime(2026, 6, 4, 10, 30, 0)
        rows = [
            {
                'reference': 'op-10',
                'operationplan_status': 'completed',
                'operation_name': 'P1 rough',
                'process_name': 'rough',
                'quantity': 2,
                'quantity_completed': 2,
                'operation_sequence': 10,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20',
                'operationplan_status': 'completed',
                'operation_name': 'P1 finish',
                'process_name': 'finish',
                'quantity': 2,
                'quantity_completed': 2,
                'operation_sequence': 20,
                'latest_report_type': 'complete',
            },
        ]
        work_order = SimpleNamespace(
            id=301,
            order_no='WO202606040001',
            mold_no='M250238-P7',
            part_no='P1',
            part_name='Part 1',
            is_deleted=0,
            status=1,
            actual_start_time=None,
            completed_quantity=0,
            qualified_quantity=0,
            unqualified_quantity=0,
            actual_hours=1,
            plan_quantity=2,
            part_id=9001,
            mold_id=8001,
            project_no='M250238',
            mold_name='M250238-P7',
            operation_name='finish',
        )

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
                AsyncMock(return_value=rows),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.WorkOrderDao.get_work_order_by_order_no',
                AsyncMock(return_value=work_order),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.WorkReportDao.add_work_report_dao',
                AsyncMock(side_effect=[SimpleNamespace(id=701), SimpleNamespace(id=702)]),
            ) as add_report,
            patch(
                'module_admin.service.procedure_work_report_service.WorkOrderDao.edit_work_order_dao',
                AsyncMock(),
            ) as edit_work_order,
            patch(
                'module_admin.service.part_inventory_service.PartInventoryService.add_part_inventory_services',
                AsyncMock(),
            ) as add_inventory,
            patch(
                'module_admin.service.work_report_service.WorkReportService._refresh_part_and_mold_status',
                AsyncMock(),
            ) as refresh_part_mold,
            patch(
                'module_admin.service.work_report_service.WorkReportService._refresh_parent_work_order_by_rework',
                AsyncMock(),
            ) as refresh_parent,
        ):
            await ProcedureWorkReportService._sync_work_order_complete_from_last_operation(
                db,
                snapshot={'work_order_no': 'WO202606040001'},
                report=ProcedureWorkReportModel(
                    order_ref='op-20',
                    report_type='complete',
                    report_time=report_time,
                    actual_hours=3,
                    resource='MC-01',
                    operator='Operator A',
                ),
                user_id=7,
                operator_name='Operator A',
            )

        self.assertEqual(add_report.await_count, 2)
        finish_report = add_report.await_args_list[0].args[1]
        quality_report = add_report.await_args_list[1].args[1]
        self.assertEqual(finish_report.report_type, 3)
        self.assertEqual(finish_report.report_quantity, 2.0)
        self.assertEqual(quality_report.report_type, 5)
        self.assertEqual(quality_report.report_quantity, 2.0)
        self.assertEqual(quality_report.qualified_quantity, 2.0)
        self.assertEqual(quality_report.unqualified_quantity, 0)

        update_data = edit_work_order.await_args.args[1]
        self.assertEqual(update_data['status'], 3)
        self.assertEqual(update_data['completed_quantity'], 2)
        self.assertEqual(update_data['qualified_quantity'], 2)
        self.assertEqual(update_data['unqualified_quantity'], 0)
        self.assertEqual(update_data['actual_hours'], 4)
        self.assertEqual(update_data['progress'], 100)
        inventory = add_inventory.await_args.args[1]
        self.assertEqual(inventory.inventory_type, 'finished')
        self.assertIsNone(inventory.warehouse_id)
        self.assertEqual(inventory.quantity, 2.0)
        self.assertEqual(inventory.source_type, 'production')
        self.assertEqual(inventory.source_no, 'WO202606040001')
        self.assertEqual(inventory.source_order_no, 'WO202606040001')
        self.assertEqual(inventory.quality_status, 'qualified')
        self.assertEqual(inventory.inventory_status, 'available')
        self.assertEqual(inventory.completed_operation_json['workReportId'], 702)
        self.assertEqual(add_inventory.await_args.kwargs['created_by'], 7)
        refresh_part_mold.assert_awaited_once_with(db, 9001, 8001)
        refresh_parent.assert_awaited_once_with(db, work_order)

    async def test_last_operation_sync_waits_for_all_rows_in_last_group(self):
        db = SimpleNamespace()
        rows = [
            {
                'reference': 'op-20-a',
                'operationplan_status': 'completed',
                'operation_name': 'P1 finish',
                'process_name': 'finish',
                'quantity': 2,
                'quantity_completed': 2,
                'operation_sequence': 20,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20-b',
                'operationplan_status': 'confirmed',
                'operation_name': 'P1 finish',
                'process_name': 'finish',
                'quantity': 2,
                'quantity_completed': 0,
                'operation_sequence': 20,
                'latest_report_type': None,
            },
        ]

        with patch(
            'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
            AsyncMock(return_value=rows),
        ):
            is_complete = await ProcedureWorkReportService._is_last_operation_group_complete(
                db,
                work_order_no='WO202606040001',
                order_ref='op-20-a',
            )

        self.assertFalse(is_complete)


if __name__ == '__main__':
    unittest.main()
