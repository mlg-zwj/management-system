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
    def test_outsource_report_updates_shared_operationplan_fields(self):
        source = (
            BACKEND_ROOT
            / 'module_admin'
            / 'dao'
            / 'procedure_work_report_dao.py'
        ).read_text(encoding='utf-8')

        self.assertIn("elif report_type == 'outsource':", source)
        self.assertIn("next_status = 'outsourced'", source)
        self.assertIn('outsource_id = CASE', source)
        self.assertIn("'outsource_id': outsource_id", source)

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

    async def test_non_last_operation_complete_syncs_virtual_inventory(self):
        db = SimpleNamespace()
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
                'operationplan_status': 'confirmed',
                'operation_name': 'P1 finish',
                'process_name': 'finish',
                'quantity': 2,
                'quantity_completed': 0,
                'operation_sequence': 20,
                'latest_report_type': None,
            },
        ]

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
                AsyncMock(return_value=rows),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.WorkshopVirtualLibraryService.inbound_services',
                AsyncMock(),
            ) as inbound,
        ):
            await ProcedureWorkReportService._sync_virtual_inventory_from_completed_operation(
                db,
                snapshot={
                    'work_order_no': 'WO202606040001',
                    'part_code': 'UP-02',
                    'part_name': 'Part A',
                    'process_name': 'rough',
                    'operation_sequence': 10,
                    'quantity': 2,
                    'mold_code': 'M250238-P7',
                },
                report=ProcedureWorkReportModel(
                    order_ref='op-10',
                    report_type='complete',
                    actual_quantity=2,
                    resource='MC-01',
                    operator='Operator A',
                    report_time=datetime(2026, 6, 4, 10, 0, 0),
                ),
                user_id=7,
                operator_name='Operator A',
            )

        inbound.assert_awaited_once()
        payload = inbound.await_args.args[1]
        self.assertEqual(payload.biz_event_id, 'procedure-finish-op-10')
        self.assertEqual(payload.work_order_no, 'WO202606040001')
        self.assertEqual(payload.part_no, 'UP-02')
        self.assertEqual(payload.part_name, 'Part A')
        self.assertEqual(payload.operation_id, '10')
        self.assertEqual(payload.quantity, 2)

    async def test_non_first_operation_start_outbounds_previous_virtual_inventory(self):
        db = SimpleNamespace()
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
                'operationplan_status': 'confirmed',
                'operation_name': 'P1 finish',
                'process_name': 'finish',
                'quantity': 2,
                'quantity_completed': 0,
                'operation_sequence': 20,
                'latest_report_type': None,
            },
        ]

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
                AsyncMock(return_value=rows),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.WorkshopVirtualLibraryService.outbound_services',
                AsyncMock(),
            ) as outbound,
        ):
            await ProcedureWorkReportService._sync_virtual_inventory_outbound_from_started_operation(
                db,
                snapshot={
                    'work_order_no': 'WO202606040001',
                    'part_code': 'UP-02',
                    'part_name': 'Part A',
                    'quantity': 2,
                    'scheduled_resource': 'CNC03',
                },
                report=ProcedureWorkReportModel(
                    order_ref='op-20',
                    report_type='start',
                    resource='CNC03',
                    operator='Operator A',
                    report_time=datetime(2026, 6, 4, 14, 10, 0),
                ),
                user_id=7,
                operator_name='Operator A',
            )

        outbound.assert_awaited_once()
        payload = outbound.await_args.args[1]
        self.assertEqual(payload.biz_event_id, 'procedure-start-op-20')
        self.assertEqual(payload.work_order_no, 'WO202606040001')
        self.assertEqual(payload.part_no, 'UP-02')
        self.assertEqual(payload.part_name, 'Part A')
        self.assertEqual(payload.source_operation_id, '10')
        self.assertEqual(payload.target_operation_id, '20')
        self.assertEqual(payload.quantity, 2)

    async def test_operation_outsource_transfers_previous_virtual_inventory_to_semi_finished(self):
        db = SimpleNamespace()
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
                'operationplan_status': 'confirmed',
                'operation_name': 'P1 finish',
                'process_name': 'finish',
                'quantity': 2,
                'quantity_completed': 0,
                'operation_sequence': 20,
                'latest_report_type': None,
            },
            {
                'reference': 'op-30',
                'operationplan_status': 'confirmed',
                'operation_name': 'P1 polish',
                'process_name': 'polish',
                'quantity': 2,
                'quantity_completed': 0,
                'operation_sequence': 30,
                'latest_report_type': None,
            },
        ]

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
                AsyncMock(return_value=rows),
            ),
            patch(
                'module_admin.service.part_inventory_service.PartInventoryService.outsource_start_services',
                AsyncMock(return_value={'success': True, 'inventoryNo': 'PI202606050001', 'quantity': 2}),
            ) as outsource_start,
        ):
            result = await ProcedureWorkReportService._sync_virtual_inventory_to_semi_finished_for_outsource(
                db,
                snapshot={
                    'work_order_no': 'WO202606040001',
                    'mold_code': 'M250238-P7',
                    'part_code': 'UP-02',
                    'part_name': 'Part A',
                    'quantity': 2,
                },
                report=ProcedureWorkReportModel(
                    order_ref='op-20',
                    report_type='outsource',
                    resource='CNC03',
                    operator='Operator A',
                    report_time=datetime(2026, 6, 4, 14, 10, 0),
                ),
                user_id=7,
                operator_name='Operator A',
                outsource_id='OS-20260604101010-ABCD',
            )

        self.assertEqual(result['inventoryNo'], 'PI202606050001')
        outsource_start.assert_awaited_once()
        payload = outsource_start.await_args.args[1]
        self.assertEqual(payload.callback_ref, 'OS-20260604101010-ABCD')
        self.assertEqual(payload.source_inventory_type, 'virtual')
        self.assertEqual(payload.source_operation_id, '10')
        self.assertEqual(payload.source_operation_name, 'rough')
        self.assertEqual(payload.completed_operations[-1]['operationId'], '10')
        self.assertEqual(payload.pending_operations[0]['operationId'], '20')
        self.assertEqual(payload.outsource_operations[0]['operationId'], '20')
        self.assertEqual(payload.source_system, 'mold-scheduling')
        self.assertEqual(payload.batch_no, 'WO202606040001')

    async def test_same_operation_group_second_face_start_does_not_outbound_again(self):
        db = SimpleNamespace()
        rows = [
            {
                'reference': 'op-10',
                'operationplan_status': 'completed',
                'operation_name': 'P1 rough',
                'process_name': 'rough',
                'quantity': 1,
                'quantity_completed': 1,
                'operation_sequence': 10,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20-a',
                'operationplan_status': 'completed',
                'operation_name': 'P2 drill',
                'process_name': 'drill',
                'quantity': 1,
                'quantity_completed': 1,
                'operation_sequence': 20,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20-b',
                'operationplan_status': 'running',
                'operation_name': 'P2 drill',
                'process_name': 'drill',
                'quantity': 1,
                'quantity_completed': 0,
                'operation_sequence': 20,
                'latest_report_type': 'start',
            },
        ]

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
                AsyncMock(return_value=rows),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.WorkshopVirtualLibraryService.outbound_services',
                AsyncMock(),
            ) as outbound,
        ):
            result = await ProcedureWorkReportService._sync_virtual_inventory_outbound_from_started_operation(
                db,
                snapshot={
                    'work_order_no': 'WO202606040001',
                    'part_code': 'UP-02',
                    'part_name': 'Part A',
                    'quantity': 1,
                    'scheduled_resource': 'CNC05',
                },
                report=ProcedureWorkReportModel(
                    order_ref='op-20-b',
                    report_type='start',
                    resource='CNC05',
                    operator='Operator A',
                    report_time=datetime(2026, 6, 4, 14, 10, 0),
                ),
                user_id=7,
                operator_name='Operator A',
            )

        self.assertIsNone(result)
        outbound.assert_not_awaited()

    async def test_operation_group_inbounds_only_after_all_faces_complete(self):
        db = SimpleNamespace()
        rows = [
            {
                'reference': 'op-10',
                'operationplan_status': 'completed',
                'operation_name': 'P1 rough',
                'process_name': 'rough',
                'quantity': 1,
                'quantity_completed': 1,
                'operation_sequence': 10,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20-a',
                'operationplan_status': 'completed',
                'operation_name': 'P2 drill',
                'process_name': 'drill',
                'quantity': 1,
                'quantity_completed': 1,
                'operation_sequence': 20,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20-b',
                'operationplan_status': 'confirmed',
                'operation_name': 'P2 drill',
                'process_name': 'drill',
                'quantity': 1,
                'quantity_completed': 0,
                'operation_sequence': 20,
                'latest_report_type': None,
            },
            {
                'reference': 'op-30',
                'operationplan_status': 'confirmed',
                'operation_name': 'P3 finish',
                'process_name': 'finish',
                'quantity': 1,
                'quantity_completed': 0,
                'operation_sequence': 30,
                'latest_report_type': None,
            },
        ]

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
                AsyncMock(return_value=rows),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.WorkshopVirtualLibraryService.inbound_services',
                AsyncMock(),
            ) as inbound,
        ):
            result = await ProcedureWorkReportService._sync_virtual_inventory_from_completed_operation(
                db,
                snapshot={
                    'work_order_no': 'WO202606040001',
                    'part_code': 'UP-02',
                    'part_name': 'Part A',
                    'process_name': 'drill',
                    'operation_sequence': 20,
                    'quantity': 1,
                    'mold_code': 'M250238-P7',
                },
                report=ProcedureWorkReportModel(
                    order_ref='op-20-a',
                    report_type='complete',
                    actual_quantity=1,
                    resource='CNC05',
                    operator='Operator A',
                    report_time=datetime(2026, 6, 4, 15, 0, 0),
                ),
                user_id=7,
                operator_name='Operator A',
            )

        self.assertIsNone(result)
        inbound.assert_not_awaited()

    async def test_operation_group_last_face_complete_inbounds_virtual_inventory(self):
        db = SimpleNamespace()
        rows = [
            {
                'reference': 'op-10',
                'operationplan_status': 'completed',
                'operation_name': 'P1 rough',
                'process_name': 'rough',
                'quantity': 1,
                'quantity_completed': 1,
                'operation_sequence': 10,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20-a',
                'operationplan_status': 'completed',
                'operation_name': 'P2 drill',
                'process_name': 'drill',
                'quantity': 1,
                'quantity_completed': 1,
                'operation_sequence': 20,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-20-b',
                'operationplan_status': 'completed',
                'operation_name': 'P2 drill',
                'process_name': 'drill',
                'quantity': 1,
                'quantity_completed': 1,
                'operation_sequence': 20,
                'latest_report_type': 'complete',
            },
            {
                'reference': 'op-30',
                'operationplan_status': 'confirmed',
                'operation_name': 'P3 finish',
                'process_name': 'finish',
                'quantity': 1,
                'quantity_completed': 0,
                'operation_sequence': 30,
                'latest_report_type': None,
            },
        ]

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_sequence_rows_by_work_order_no',
                AsyncMock(return_value=rows),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.WorkshopVirtualLibraryService.inbound_services',
                AsyncMock(return_value={'inventoryNo': 'TMP1', 'quantity': 1}),
            ) as inbound,
        ):
            result = await ProcedureWorkReportService._sync_virtual_inventory_from_completed_operation(
                db,
                snapshot={
                    'work_order_no': 'WO202606040001',
                    'part_code': 'UP-02',
                    'part_name': 'Part A',
                    'process_name': 'drill',
                    'operation_sequence': 20,
                    'quantity': 1,
                    'mold_code': 'M250238-P7',
                },
                report=ProcedureWorkReportModel(
                    order_ref='op-20-b',
                    report_type='complete',
                    actual_quantity=1,
                    resource='CNC05',
                    operator='Operator A',
                    report_time=datetime(2026, 6, 4, 15, 0, 0),
                ),
                user_id=7,
                operator_name='Operator A',
            )

        self.assertEqual(result, {'inventoryNo': 'TMP1', 'quantity': 1})
        inbound.assert_awaited_once()

    def test_operation_snapshot_prefers_work_order_part_fields(self):
        source = (
            BACKEND_ROOT
            / 'module_admin'
            / 'dao'
            / 'procedure_work_report_dao.py'
        ).read_text(encoding='utf-8')

        self.assertIn('LEFT JOIN work_order wo', source)
        self.assertIn('nullif(wo.part_no', source)
        self.assertIn('nullif(wo.part_name', source)

    async def test_dashboard_outsource_generates_shared_outsource_id(self):
        db = SimpleNamespace()
        snapshot = {
            'reference': 'op-10',
            'work_order_no': 'WO202606040001',
            'part_code': 'P1',
            'process_name': 'rough',
            'quantity': 2,
            'outsource_id': '',
        }

        with (
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportDao.get_operation_snapshot',
                AsyncMock(return_value=snapshot),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportService._generate_outsource_id',
                AsyncMock(return_value='OS-20260604101010-ABCD'),
            ),
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportService._ensure_dashboard_outsource_order',
                AsyncMock(return_value=True),
            ) as ensure_order,
            patch(
                'module_admin.service.procedure_work_report_service.ProcedureWorkReportService.add_procedure_work_report_services',
                AsyncMock(return_value={'success': True, 'syncMessages': ['已转半成品库：PI1']}),
            ) as add_report,
        ):
            result = await ProcedureWorkReportService.run_dashboard_outsource_services(
                db,
                reference='op-10',
                user_id=7,
                operator_name='Operator A',
                reason='outsource',
                create_outsource_order=True,
                outsource_scope='operation',
                supplier_id=11,
                supplier_name='Supplier A',
            )

        self.assertEqual(result['status'], 'outsourced')
        self.assertEqual(result['outsource_order_no'], 'OS-20260604101010-ABCD')
        self.assertTrue(result['outsource_order_synced'])
        self.assertEqual(result['syncMessages'], ['已转半成品库：PI1'])
        ensure_order.assert_awaited_once()
        self.assertEqual(ensure_order.await_args.kwargs['outsource_scope'], 'operation')
        self.assertEqual(add_report.await_args.kwargs['outsource_id'], 'OS-20260604101010-ABCD')
        self.assertEqual(add_report.await_args.kwargs['outsource_scope'], 'operation')

    async def test_dashboard_order_action_returns_virtual_sync_messages(self):
        db = SimpleNamespace()

        with patch(
            'module_admin.service.procedure_work_report_service.ProcedureWorkReportService.add_procedure_work_report_services',
            AsyncMock(return_value={'syncMessages': ['virtual inbound TMP1 quantity 1']}),
        ):
            result = await ProcedureWorkReportService.run_dashboard_order_action_services(
                db,
                reference='op-10',
                action='finish',
                user_id=7,
                operator_name='Operator A',
            )

        self.assertEqual(result['syncMessages'], ['virtual inbound TMP1 quantity 1'])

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
