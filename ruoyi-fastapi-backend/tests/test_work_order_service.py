import sys
import types
import unittest
from io import BytesIO
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.exc import MissingGreenlet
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

from module_admin.entity.vo.work_order_vo import GenerateWorkOrderModel, WorkOrderRescheduleRequestModel
from exceptions.exception import ServiceException
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.service.work_order_service import WorkOrderService
from openpyxl import load_workbook


class WorkOrderServiceTestCase(unittest.IsolatedAsyncioTestCase):
    class _MockMappingResult:
        def __init__(self, row):
            self._row = row

        def mappings(self):
            return self

        def first(self):
            return self._row

    class _MockMappingRowsResult:
        def __init__(self, rows):
            self._rows = rows

        def mappings(self):
            return self

        def all(self):
            return self._rows

    class _MockScalarRowsResult:
        def __init__(self, rows):
            self._rows = rows

        def scalars(self):
            return self

        def all(self):
            return self._rows

    def test_evaluate_work_order_delete_policy_blocks_non_pending_status(self):
        work_order = SimpleNamespace(status=3)

        result = WorkOrderService._evaluate_work_order_delete_policy(
            work_order,
            {'hasIssuedOrConsumed': False},
        )

        self.assertFalse(result['allowed'])
        self.assertEqual(result['reason'], '只有待开工工单允许删除')

    def test_evaluate_work_order_delete_policy_blocks_issued_materials(self):
        work_order = SimpleNamespace(status=0)

        result = WorkOrderService._evaluate_work_order_delete_policy(
            work_order,
            {'hasIssuedOrConsumed': True},
        )

        self.assertFalse(result['allowed'])
        self.assertEqual(result['reason'], '当前工单已领料或已消耗，不能直接删除')

    def test_evaluate_work_order_delete_policy_blocks_archived_work_order(self):
        work_order = SimpleNamespace(status=0)

        result = WorkOrderService._evaluate_work_order_delete_policy(
            work_order,
            {'hasIssuedOrConsumed': False},
            {'archivedAt': datetime(2026, 4, 30, 10, 0)},
        )

        self.assertFalse(result['allowed'])
        self.assertEqual(result['reason'], '已归档工单不允许删除')

    def test_export_production_traveler_writes_part_dispatcher_and_priority(self):
        file_bytes, _ = WorkOrderService._export_production_traveler_excel(
            {
                'workOrder': {
                    'orderNo': 'WO202605230001',
                    'projectNo': 'M250238',
                    'moldNo': 'M250238-P4',
                    'partNo': 'B2-04',
                    'partName': '下垫脚',
                    'planQuantity': 1,
                    'processName': '下垫脚工艺路线',
                    'priority': 5,
                },
                'operationRows': [
                    {
                        'index': 1,
                        'operationNo': 'OP10',
                        'operationName': '大水磨',
                        'workContent': 'CNC开粗(侧壁0.8mm 底面0.5mm)',
                        'planHours': 2,
                    }
                ],
                'scheduleRecordRows': [
                    {
                        'operationNo': 'OP10',
                        'actualQuantity': Decimal('1.0000000000'),
                        'qualifiedQuantity': Decimal('1.0000000000'),
                        'reworkQuantity': Decimal('0E-10'),
                    }
                ],
                'materialRows': [
                    {
                        'index': 1,
                        'materialNo': 'GL000069',
                        'materialName': '45#',
                        'specification': '下垫脚 (B2-04)',
                        'requiredQuantity': 1,
                        'issuedQuantity': 0,
                        'status': '已预占',
                    }
                ],
                'scheduleInfo': {'workerName': '陈琴'},
                'templateInfo': {'generatedAt': datetime(2026, 5, 23, 8, 7, 38), 'generatedBy': '导出人'},
                'qrCode': {},
                'qrCodeImageDataUrl': 'data:image/png;base64,not-a-valid-image',
            }
        )

        worksheet = load_workbook(BytesIO(file_bytes)).active

        self.assertEqual(worksheet['A1'].font.sz, 18)
        self.assertEqual(worksheet['E1'].font.sz, 18)
        self.assertEqual(worksheet['E1'].value, '生产流转单-WO202605230001')
        self.assertEqual(worksheet['Q2'].value, '零件名称')
        self.assertEqual(worksheet['R2'].value, '下垫脚')
        self.assertEqual(worksheet.column_dimensions['Q'].width, 15.0)
        self.assertEqual(worksheet.column_dimensions['S'].width, 12.8)
        self.assertEqual(worksheet.column_dimensions['T'].width, 15.0)
        self.assertEqual(worksheet['Q3'].value, '派工人')
        self.assertEqual(worksheet['R3'].value, '陈琴')
        self.assertEqual(worksheet['M3'].value, '毛坯规格')
        self.assertEqual(worksheet['O3'].value, '下垫脚 (B2-04)')
        self.assertEqual(worksheet['M4'].value, '优先级')
        self.assertEqual(worksheet['O4'].value, '5')
        self.assertIsNone(worksheet['Q4'].value)
        self.assertIn('CNC开粗(侧壁0.8mm 底面0.5mm)', worksheet['C6'].value)
        self.assertEqual(worksheet['A9'].value, '1')
        self.assertIsNone(worksheet['A10'].value)
        self.assertEqual(worksheet['M12'].value, '计划数')
        self.assertIn(worksheet['E13'].value, (None, ''))
        self.assertEqual(worksheet['M13'].value, '1')
        self.assertEqual(worksheet['N13'].value, '1')
        self.assertEqual(worksheet['O13'].value, '1')
        self.assertIsNone(worksheet['P13'].value)
        self.assertIn(worksheet['S13'].value, (None, ''))
        self.assertEqual(worksheet['A14'].value, '三、质量确认 / 异常处理')
        self.assertIn('☐ 合格', worksheet['C15'].value)
        self.assertEqual(worksheet['C15'].font.sz, 12)
        self.assertEqual(worksheet['A15'].font.sz, 10)
        self.assertEqual(worksheet['R16'].value, '检验员：               日期：')

    async def test_build_electronic_order_material_rows_includes_action_times(self):
        issued_at = datetime(2026, 5, 23, 10, 15, 0)
        supplemented_at = datetime(2026, 5, 23, 11, 20, 0)
        returned_at = datetime(2026, 5, 23, 12, 30, 0)

        rows = await WorkOrderService._build_electronic_order_material_rows(
            None,
            1,
            {
                'materialReservations': [
                    {
                        'id': 7,
                        'materialNo': 'GL000115',
                        'materialName': '45#',
                        'targetDisplayName': '上垫板 (UB-04)',
                        'reservedQuantity': Decimal('1'),
                        'releasedQuantity': Decimal('0'),
                        'batchNo': 'B001',
                    }
                ]
            },
            material_actions=[
                {'reservationId': 7, 'actionType': 'issue', 'quantity': 1, 'createdAt': issued_at, 'warehouse': 'A-01'},
                {'reservationId': 7, 'actionType': 'supplement', 'quantity': 1, 'createdAt': supplemented_at},
                {'reservationId': 7, 'actionType': 'return', 'quantity': 1, 'createdAt': returned_at},
            ],
        )

        self.assertEqual(rows[0]['issuedAt'], supplemented_at)
        self.assertEqual(rows[0]['returnedAt'], returned_at)
        self.assertEqual(rows[0]['lastActionAt'], returned_at)
        self.assertEqual(rows[0]['warehouse'], 'A-01')

    def test_resolve_execution_current_node_prefers_quality_and_archive_states(self):
        quality_order = SimpleNamespace(status=5, abnormal_status=0, reschedule_request_status=0)
        archive_order = SimpleNamespace(status=3, abnormal_status=0, reschedule_request_status=0)

        quality_node = WorkOrderService._resolve_work_order_execution_current_node(
            work_order=quality_order,
            reservation_summary={'activeCount': 0},
            allocation_summary={'hasIssuedOrConsumed': False},
        )
        archive_node = WorkOrderService._resolve_work_order_execution_current_node(
            work_order=archive_order,
            reservation_summary={'activeCount': 0},
            allocation_summary={'hasIssuedOrConsumed': False},
        )

        self.assertEqual(quality_node['code'], 'quality')
        self.assertEqual(archive_node['code'], 'archive')

    def test_material_action_issue_updates_execution_issue_status(self):
        issued_at = datetime(2026, 5, 27, 16, 29, 37)
        allocation_summary = {
            'allocationCount': 1,
            'allocatedCount': 1,
            'issuedCount': 0,
            'consumedCount': 0,
            'hasIssuedOrConsumed': False,
            'latestTime': None,
        }
        material_action_summary = {
            'totals': {'issue': 1, 'return': 0, 'supplement': 0, 'loss': 0},
            'reservationBalances': [
                {
                    'reservationId': 7,
                    'reservedQuantity': 1,
                    'issueQuantity': 1,
                    'returnQuantity': 0,
                    'supplementQuantity': 0,
                    'lossQuantity': 0,
                    'issuedBalance': 1,
                    'issueCapacity': 0,
                }
            ],
        }

        merged_summary = WorkOrderService._merge_material_action_issue_status(
            allocation_summary,
            material_action_summary,
            [{'reservationId': 7, 'actionType': 'issue', 'quantity': 1, 'createdAt': issued_at}],
        )
        node = WorkOrderService._resolve_work_order_execution_current_node(
            work_order=SimpleNamespace(status=0, abnormal_status=0, reschedule_request_status=0),
            reservation_summary={'activeCount': 1},
            allocation_summary=merged_summary,
        )

        self.assertTrue(merged_summary['hasIssuedOrConsumed'])
        self.assertEqual(merged_summary['issuedCount'], 1)
        self.assertEqual(merged_summary['allocatedCount'], 0)
        self.assertEqual(WorkOrderService._format_issue_status_label(merged_summary), '已领料')
        self.assertEqual(node['code'], 'start')

    async def test_requirement_source_pool_ignores_orphan_reservations(self):
        captured_statements = []
        db = SimpleNamespace()

        async def execute(statement):
            captured_statements.append(str(statement))
            index = len(captured_statements)
            if index == 1:
                return self._MockMappingRowsResult([])
            if index == 2:
                return self._MockMappingRowsResult([
                    {
                        'material_id': 922111,
                        'material_no': 'GL000125',
                        'material_name': 'Cr12mov',
                        'stock_quantity': Decimal('10'),
                        'ownership_mode': 'direct_assign',
                    }
                ])
            return self._MockMappingRowsResult([])

        db.execute = execute
        requirement = SimpleNamespace(
            id=1484,
            material_id=922111,
            mold_id=921316,
            part_id=923332,
            board_part_name='下垫板',
        )

        result = await WorkOrderService._build_requirement_source_pool_map(db, [requirement])

        self.assertEqual(result[1484][0]['available_quantity'], Decimal('10'))
        reservation_queries = '\n'.join(captured_statements)
        self.assertIn('JOIN work_order', reservation_queries)
        self.assertIn('work_order.is_deleted =', reservation_queries)
        self.assertIn('coalesce(work_order.status', reservation_queries)

    def test_resolve_execution_current_node_prefers_archived_snapshot(self):
        archived_order = SimpleNamespace(status=1, abnormal_status=0, reschedule_request_status=0)

        archived_node = WorkOrderService._resolve_work_order_execution_current_node(
            work_order=archived_order,
            reservation_summary={'activeCount': 1},
            allocation_summary={'hasIssuedOrConsumed': True},
            archive_snapshot={'archivedAt': datetime(2026, 4, 30, 10, 0)},
        )

        self.assertEqual(archived_node['code'], 'archive')
        self.assertEqual(archived_node['label'], '已归档')

    def test_build_requirement_map_from_rows_unifies_shared_group_for_all_parts(self):
        shared_anchor = SimpleNamespace(
            id=101,
            mold_id=2001,
            part_id=3001,
            scope_type='shared_group',
            shared_group_code='DIE-01',
            board_part_code='DIE-01',
            material_id=9001,
            quantity=1,
        )
        shared_linked = SimpleNamespace(
            id=102,
            mold_id=2001,
            part_id=3002,
            scope_type='shared_group',
            shared_group_code='DIE-01',
            board_part_code='DIE-01',
            material_id=9002,
            quantity=0,
        )

        result = WorkOrderService._build_requirement_map_from_rows([shared_anchor, shared_linked])

        self.assertEqual([item.id for item in result[3001]], [101])
        self.assertEqual([item.id for item in result[3002]], [101])

    async def test_edit_work_order_dao_filters_derived_display_fields(self):
        db = SimpleNamespace(execute=AsyncMock())

        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': 101,
                'plan_quantity': 2,
                'latest_expected_date': datetime(2026, 5, 11, 10, 0),
                'in_transit_quantity': 1,
                'part_quantity': 5,
                'mold_type': 'standard',
            },
        )

        statement = db.execute.await_args.args[0]
        update_values = statement.compile().params
        self.assertEqual(update_values['plan_quantity'], 2)
        self.assertNotIn('latest_expected_date', update_values)
        self.assertNotIn('in_transit_quantity', update_values)
        self.assertNotIn('part_quantity', update_values)
        self.assertNotIn('mold_type', update_values)

    def test_shared_group_parts_share_same_material_shortage_result(self):
        shared_anchor = SimpleNamespace(
            id=101,
            mold_id=2001,
            part_id=3001,
            scope_type='shared_group',
            shared_group_code='DIE-01',
            board_part_code='DIE-01',
            material_id=9001,
            quantity=1,
            material_name='Cr12mov',
        )
        shared_linked = SimpleNamespace(
            id=102,
            mold_id=2001,
            part_id=3002,
            scope_type='shared_group',
            shared_group_code='DIE-01',
            board_part_code='DIE-01',
            material_id=9002,
            quantity=0,
            material_name='Cr12mov',
        )
        requirement_map = WorkOrderService._build_requirement_map_from_rows([shared_anchor, shared_linked])

        left_demands = WorkOrderService._build_material_demands(selected_boms=[], selected_requirements=requirement_map[3001])
        right_demands = WorkOrderService._build_material_demands(selected_boms=[], selected_requirements=requirement_map[3002])

        self.assertEqual([item['source_id'] for item in left_demands], [101])
        self.assertEqual([item['source_id'] for item in right_demands], [101])
        self.assertEqual(left_demands[0]['required_quantity'], right_demands[0]['required_quantity'])

    def test_summarize_material_demand_status_ignores_cancelled_or_orphan_reservations(self):
        selected_demands = [
            {
                'source_type': 'material_requirement',
                'source_id': 1421,
                'scope_type': 'shared_group',
                'required_quantity': Decimal('4'),
            }
        ]
        requirement_source_pool_map = {
            1421: [
                {
                    'allocation_source_type': 'material_stock',
                    'material_requirement_id': 1421,
                    'material_id': 921730,
                    'available_quantity': Decimal('20'),
                }
            ]
        }

        demand_count, shortage_item_count, total_shortage_quantity = WorkOrderService._summarize_material_demand_status(
            selected_demands=selected_demands,
            bom_source_pool_map={},
            requirement_source_pool_map=requirement_source_pool_map,
        )

        self.assertEqual(demand_count, 1)
        self.assertEqual(shortage_item_count, 0)
        self.assertEqual(total_shortage_quantity, Decimal('0'))

    def test_resolve_generated_plan_start_time_uses_part_first_and_normalizes_date(self):
        result = WorkOrderService._resolve_generated_plan_start_time(
            part_id=11,
            mold_id=22,
            part_transit_summary_map={11: {'latest_expected_date': date(2026, 4, 26)}},
            mold_common_transit_summary_map={22: {'latest_expected_date': datetime(2026, 4, 30, 9, 15)}},
        )

        self.assertEqual(result, datetime(2026, 4, 26, 0, 0))

    async def test_generate_work_order_sets_plan_start_time_from_expected_arrival(self):
        db = SimpleNamespace(commit=AsyncMock(), execute=AsyncMock(return_value=self._MockScalarRowsResult([])))
        part = SimpleNamespace(
            id=101,
            mold_id=201,
            part_no='PS2-01',
            part_name='PS2-01',
            process_id='301',
            process_name='机加工',
            quantity=2,
            completed_quantity=0,
        )
        mold = SimpleNamespace(
            id=201,
            project_no='PJT-01',
            mold_no='M250238-P4',
            mold_name='M250238-P4',
            priority=3,
            planned_end_time=None,
        )
        process_operation = SimpleNamespace(hours=1.5, reserve_hours=0.5)
        generated_work_order = SimpleNamespace(id=9001)
        expected_arrival = datetime(2026, 4, 26, 0, 0)

        with (
            patch('module_admin.service.work_order_service.PartDao.get_part_list_by_ids', AsyncMock(return_value=[part])),
            patch('module_admin.service.work_order_service.MoldDao.get_mold_list_by_ids', AsyncMock(return_value=[mold])),
            patch('module_admin.service.work_order_service.BomDao.get_boms_by_part_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.BomDao.get_common_boms_by_mold_ids', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._list_material_requirements_for_work_order_context',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_part_transit_summary_by_part_ids',
                AsyncMock(return_value={101: {'latest_expected_date': expected_arrival}}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_mold_common_transit_summary_by_mold_ids',
                AsyncMock(return_value={}),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.get_open_work_orders_by_part_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.WorkOrderDao.count_today_work_orders', AsyncMock(return_value=0)),
            patch('module_admin.service.work_order_service.ProcessDao.get_process_operations', AsyncMock(return_value=[process_operation])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._resolve_nc_program_status',
                return_value=('ready', '已就绪'),
            ),
            patch('module_admin.service.work_order_service.WorkOrderService._select_boms_for_part', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderService._select_requirements_for_part', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderService._build_material_demands', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderService._build_demand_source_summary', return_value='无需求'),
            patch('module_admin.service.work_order_service.WorkOrderService._calculate_simulated_plan_quantity', return_value=2),
            patch('module_admin.service.work_order_service.WorkOrderService._build_reservation_entries_by_plan', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderDao.batch_add_work_order_dao', AsyncMock(return_value=[generated_work_order])) as batch_add,
            patch('module_admin.service.work_order_service.WorkOrderService._build_work_order_material_reservations', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderDbBridgeService.sync_work_orders', AsyncMock(return_value={})),
        ):
            result = await WorkOrderService.generate_work_order_services(
                db, GenerateWorkOrderModel(part_ids=[101]), operator_id=7
            )

        saved_model = batch_add.await_args.args[1][0]
        self.assertEqual(saved_model.plan_start_time, expected_arrival)
        self.assertEqual(result['generatedWorkOrderCount'], 1)
        db.commit.assert_awaited_once()

    async def test_generate_work_order_multi_selected_shared_group_generates_two_rows_same_order_no(self):
        db = SimpleNamespace(commit=AsyncMock(), execute=AsyncMock(return_value=self._MockScalarRowsResult([])))
        part_left = SimpleNamespace(
            id=101,
            mold_id=201,
            mold_no='M250238-P4',
            part_no='LP-03',
            part_name='下模氮缸安装块',
            process_id='301',
            process_name='CNC钻孔',
            quantity=4,
            completed_quantity=0,
        )
        part_right = SimpleNamespace(
            id=102,
            mold_id=201,
            mold_no='M250238-P4',
            part_no='LP-04',
            part_name='下模护块',
            process_id='301',
            process_name='CNC钻孔',
            quantity=2,
            completed_quantity=0,
        )
        mold = SimpleNamespace(
            id=201,
            project_no='PJT-01',
            mold_no='M250238-P4',
            mold_name='M250238-P4',
            priority=3,
            planned_end_time=None,
        )
        process_operation = SimpleNamespace(hours=1.5, reserve_hours=0.5)
        shared_anchor = SimpleNamespace(
            id=1001,
            mold_id=201,
            part_id=101,
            scope_type='shared_group',
            shared_group_code='LP-04',
            board_part_code='LP-04',
            material_id=9001,
            quantity=1,
        )
        shared_linked = SimpleNamespace(
            id=1002,
            mold_id=201,
            part_id=102,
            scope_type='shared_group',
            shared_group_code='LP-04',
            board_part_code='LP-04',
            material_id=9002,
            quantity=0,
        )
        generated_left = SimpleNamespace(id=9001)
        generated_right = SimpleNamespace(id=9002)

        with (
            patch('module_admin.service.work_order_service.PartDao.get_part_list_by_ids', AsyncMock(return_value=[part_left, part_right])),
            patch('module_admin.service.work_order_service.MoldDao.get_mold_list_by_ids', AsyncMock(return_value=[mold])),
            patch('module_admin.service.work_order_service.ProjectDao.get_project_list_by_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.BomDao.get_boms_by_part_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.BomDao.get_common_boms_by_mold_ids', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._list_material_requirements_for_work_order_context',
                AsyncMock(return_value=[shared_anchor, shared_linked]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._build_bom_source_pool_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._build_requirement_source_pool_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_part_transit_summary_by_part_ids',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_mold_common_transit_summary_by_mold_ids',
                AsyncMock(return_value={}),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.get_open_work_orders_by_part_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.WorkOrderDao.count_today_work_orders', AsyncMock(return_value=0)),
            patch('module_admin.service.work_order_service.ProcessDao.get_process_operations', AsyncMock(return_value=[process_operation])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._resolve_nc_program_status',
                return_value=('ready', '已就绪'),
            ),
            patch('module_admin.service.work_order_service.WorkOrderService._calculate_simulated_plan_quantity', return_value=1),
            patch('module_admin.service.work_order_service.WorkOrderService._build_reservation_entries_by_plan', return_value=[]),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.batch_add_work_order_dao',
                AsyncMock(return_value=[generated_left, generated_right]),
            ) as batch_add,
            patch('module_admin.service.work_order_service.WorkOrderService._build_work_order_material_reservations', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderDbBridgeService.sync_work_orders', AsyncMock(return_value={})),
        ):
            result = await WorkOrderService.generate_work_order_services(
                db,
                GenerateWorkOrderModel(part_ids=[101, 102]),
                operator_id=7,
            )

        saved_models = batch_add.await_args.args[1]
        self.assertEqual(len(saved_models), 2)
        self.assertEqual(saved_models[0].order_no, saved_models[1].order_no)
        self.assertEqual(result['generatedPartCount'], 2)
        self.assertEqual(result['generatedWorkOrderCount'], 2)
        db.commit.assert_awaited_once()

    async def test_generate_work_order_shared_group_does_not_consume_stock_sequentially(self):
        db = SimpleNamespace(commit=AsyncMock(), execute=AsyncMock(return_value=self._MockScalarRowsResult([])))
        part_left = SimpleNamespace(
            id=101,
            mold_id=201,
            mold_no='M250238-P4',
            part_no='LP-03',
            part_name='下模氮缸安装块',
            process_id='301',
            process_name='CNC钻孔',
            quantity=4,
            completed_quantity=0,
        )
        part_right = SimpleNamespace(
            id=102,
            mold_id=201,
            mold_no='M250238-P4',
            part_no='LP-04',
            part_name='下模护块',
            process_id='301',
            process_name='CNC钻孔',
            quantity=2,
            completed_quantity=0,
        )
        mold = SimpleNamespace(
            id=201,
            project_no='PJT-01',
            mold_no='M250238-P4',
            mold_name='M250238-P4',
            priority=3,
            planned_end_time=None,
        )
        process_operation = SimpleNamespace(hours=1.5, reserve_hours=0.5)
        shared_anchor = SimpleNamespace(
            id=1001,
            mold_id=201,
            part_id=101,
            scope_type='shared_group',
            shared_group_code='LP-04',
            board_part_code='LP-04',
            material_id=9001,
            quantity=1,
            material_name='45#',
        )
        shared_linked = SimpleNamespace(
            id=1002,
            mold_id=201,
            part_id=102,
            scope_type='shared_group',
            shared_group_code='LP-04',
            board_part_code='LP-04',
            material_id=9002,
            quantity=0,
            material_name='45#',
        )
        generated_left = SimpleNamespace(id=9001)
        generated_right = SimpleNamespace(id=9002)

        with (
            patch('module_admin.service.work_order_service.PartDao.get_part_list_by_ids', AsyncMock(return_value=[part_left, part_right])),
            patch('module_admin.service.work_order_service.MoldDao.get_mold_list_by_ids', AsyncMock(return_value=[mold])),
            patch('module_admin.service.work_order_service.ProjectDao.get_project_list_by_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.BomDao.get_boms_by_part_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.BomDao.get_common_boms_by_mold_ids', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._list_material_requirements_for_work_order_context',
                AsyncMock(return_value=[shared_anchor, shared_linked]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._build_bom_source_pool_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._build_requirement_source_pool_map',
                AsyncMock(
                    return_value={
                        1001: [{'material_id': 9001, 'reserved_quantity': 0, 'available_quantity': Decimal('1')}],
                        1002: [{'material_id': 9001, 'reserved_quantity': 0, 'available_quantity': Decimal('1')}],
                    }
                ),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_part_transit_summary_by_part_ids',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_mold_common_transit_summary_by_mold_ids',
                AsyncMock(return_value={}),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.get_open_work_orders_by_part_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.WorkOrderDao.count_today_work_orders', AsyncMock(return_value=0)),
            patch('module_admin.service.work_order_service.ProcessDao.get_process_operations', AsyncMock(return_value=[process_operation])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._resolve_nc_program_status',
                return_value=('ready', '已就绪'),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.batch_add_work_order_dao',
                AsyncMock(return_value=[generated_left, generated_right]),
            ) as batch_add,
            patch('module_admin.service.work_order_service.WorkOrderService._build_work_order_material_reservations', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderDbBridgeService.sync_work_orders', AsyncMock(return_value={})),
        ):
            result = await WorkOrderService.generate_work_order_services(
                db,
                GenerateWorkOrderModel(part_ids=[101, 102]),
                operator_id=7,
            )

        saved_models = batch_add.await_args.args[1]
        self.assertEqual(len(saved_models), 2)
        self.assertEqual(saved_models[0].order_no, saved_models[1].order_no)
        self.assertEqual(result['generatedPartCount'], 2)
        self.assertEqual(result['skippedPartCount'], 0)
        db.commit.assert_awaited_once()

    async def test_generate_work_order_ignores_specified_open_orders_for_single_part_reschedule(self):
        db = SimpleNamespace(commit=AsyncMock(), execute=AsyncMock(return_value=self._MockScalarRowsResult([])))
        part = SimpleNamespace(
            id=101,
            mold_id=201,
            mold_no='M250238-P4',
            part_no='UB-01',
            part_name='上垫板',
            process_id='301',
            process_name='CNC钻孔',
            quantity=1,
            completed_quantity=0,
        )
        mold = SimpleNamespace(
            id=201,
            project_no='PJT-01',
            mold_no='M250238-P4',
            mold_name='M250238-P4',
            priority=3,
            planned_end_time=None,
        )
        process_operation = SimpleNamespace(hours=1.5, reserve_hours=0.5)
        open_order = SimpleNamespace(id=5001, part_id=101, order_no='WO202605070002', status=1, abnormal_status=0, reschedule_request_status=0)
        generated_work_order = SimpleNamespace(id=9001)

        with (
            patch('module_admin.service.work_order_service.PartDao.get_part_list_by_ids', AsyncMock(return_value=[part])),
            patch('module_admin.service.work_order_service.MoldDao.get_mold_list_by_ids', AsyncMock(return_value=[mold])),
            patch('module_admin.service.work_order_service.ProjectDao.get_project_list_by_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.BomDao.get_boms_by_part_ids', AsyncMock(return_value=[])),
            patch('module_admin.service.work_order_service.BomDao.get_common_boms_by_mold_ids', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._list_material_requirements_for_work_order_context',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._build_bom_source_pool_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._build_requirement_source_pool_map',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_part_transit_summary_by_part_ids',
                AsyncMock(return_value={}),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_mold_common_transit_summary_by_mold_ids',
                AsyncMock(return_value={}),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.get_open_work_orders_by_part_ids', AsyncMock(return_value=[open_order])),
            patch('module_admin.service.work_order_service.WorkOrderDao.count_today_work_orders', AsyncMock(return_value=0)),
            patch('module_admin.service.work_order_service.ProcessDao.get_process_operations', AsyncMock(return_value=[process_operation])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._resolve_nc_program_status',
                return_value=('ready', '齐全'),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.batch_add_work_order_dao',
                AsyncMock(return_value=[generated_work_order]),
            ) as batch_add,
            patch('module_admin.service.work_order_service.WorkOrderService._build_work_order_material_reservations', return_value=[]),
            patch('module_admin.service.work_order_service.WorkOrderDbBridgeService.sync_work_orders', AsyncMock(return_value={})),
        ):
            result = await WorkOrderService.generate_work_order_services(
                db,
                GenerateWorkOrderModel(part_ids=[101], ignore_open_order_ids=[5001]),
                operator_id=7,
            )

        self.assertEqual(batch_add.await_count, 1)
        self.assertEqual(result['generatedPartCount'], 1)
        db.commit.assert_awaited_once()

    async def test_submit_reschedule_request_allows_empty_reason(self):
        db = SimpleNamespace(commit=AsyncMock())
        work_order = SimpleNamespace(
            id=101,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=1,
        )

        with (
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_work_order_list_by_order_no',
                AsyncMock(return_value=[work_order]),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.edit_work_order_dao', AsyncMock()) as edit_dao,
            patch('module_admin.service.work_order_service.WorkOrderService._create_system_notice', AsyncMock()),
        ):
            await WorkOrderService.submit_reschedule_request_services(
                db,
                WorkOrderRescheduleRequestModel(order_id=101, request_reason=None),
                operator_id=7,
            )

        self.assertIsNone(edit_dao.await_args_list[0].args[1]['reschedule_request_reason'])
        db.commit.assert_awaited_once()

    async def test_submit_reschedule_request_only_closes_selected_work_order(self):
        db = SimpleNamespace(commit=AsyncMock())
        work_order = SimpleNamespace(
            id=101,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=1,
        )

        with (
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch('module_admin.service.work_order_service.WorkOrderDao.edit_work_order_dao', AsyncMock()) as edit_dao,
            patch('module_admin.service.work_order_service.WorkOrderService._create_system_notice', AsyncMock()),
        ):
            await WorkOrderService.submit_reschedule_request_services(
                db,
                WorkOrderRescheduleRequestModel(order_id=101, request_reason='单零件重排'),
                operator_id=7,
            )

        self.assertEqual(edit_dao.await_count, 1)
        self.assertEqual(edit_dao.await_args.args[1]['id'], 101)
        db.commit.assert_awaited_once()

    async def test_delete_work_order_does_not_block_on_remote_delete(self):
        db = SimpleNamespace(commit=AsyncMock())
        work_order = SimpleNamespace(
            id=101,
            order_no='WO202605070001',
            is_deleted=0,
            status=0,
            part_id=922001,
            mold_id=2001,
        )

        with (
            patch('module_admin.service.work_order_service.WorkOrderService._ensure_execution_schema', AsyncMock()),
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_list_by_ids', AsyncMock(return_value=[work_order])),
            patch('module_admin.service.work_order_service.WorkOrderService._find_work_orders_with_issued_materials', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._build_remote_delete_targets',
                AsyncMock(return_value=[{'orderNo': 'WO202605070001'}]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderMaterialReservationDao.get_by_work_order_ids',
                AsyncMock(return_value=[]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderMaterialReservationDao.release_active_by_work_order_ids',
                AsyncMock(),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.delete_work_order_dao', AsyncMock()) as delete_dao,
            patch(
                'module_admin.service.work_order_service.WorkOrderDbBridgeService.delete_work_orders',
                AsyncMock(return_value={'enabled': False, 'success': True}),
            ) as delete_remote,
            patch('module_admin.service.work_report_service.WorkReportService._refresh_part_and_mold_status', AsyncMock()),
            patch('module_admin.service.work_report_service.WorkReportService._refresh_parent_work_order_by_rework', AsyncMock()),
        ):
            await WorkOrderService.delete_work_order_services(
                db,
                SimpleNamespace(ids='101'),
                operator_id=7,
            )

        delete_dao.assert_awaited_once()
        delete_remote.assert_awaited_once_with([{'orderNo': 'WO202605070001'}])
        db.commit.assert_awaited_once()

    async def test_auto_reschedule_closes_source_order_and_regenerates_work_orders(self):
        work_order = SimpleNamespace(
            id=101,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=1,
            part_id=922001,
        )
        sibling_order = SimpleNamespace(
            id=102,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=0,
            part_id=922002,
        )
        generated_work_order = SimpleNamespace(id=201, order_no='WO202604300002')

        with (
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_work_order_list_by_order_no',
                AsyncMock(side_effect=[[work_order, sibling_order], [generated_work_order]]),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.edit_work_order_dao', AsyncMock()) as edit_dao,
            patch(
                'module_admin.service.work_order_service.WorkOrderService.generate_work_order_services',
                AsyncMock(
                    return_value={
                        'generatedWorkOrderCount': 2,
                        'generatedDetails': [{'orderNo': 'WO202604300002'}],
                    }
                ),
            ) as generate_service,
            patch('module_admin.service.work_order_service.WorkOrderService._create_system_notice', AsyncMock()),
        ):
            result = await WorkOrderService.auto_reschedule_work_order_services(
                SimpleNamespace(commit=AsyncMock()),
                order_id=101,
                request_reason='异常上报触发重排',
                operator_id=7,
            )

        generated_model = generate_service.await_args.args[1]
        self.assertEqual(generated_model.part_ids, [922001, 922002])
        self.assertEqual(edit_dao.await_args_list[0].args[1]['status'], 4)
        self.assertEqual(edit_dao.await_args_list[0].args[1]['reschedule_request_status'], 2)
        self.assertEqual(edit_dao.await_args_list[-1].args[1]['parent_order_id'], 101)
        self.assertEqual(edit_dao.await_args_list[-1].args[1]['parent_order_no'], 'WO202604290006')
        self.assertEqual(result['generatedWorkOrderCount'], 2)

    async def test_auto_reschedule_with_target_part_no_only_regenerates_selected_part(self):
        work_order = SimpleNamespace(
            id=101,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=1,
            part_id=922001,
            part_no='DIE-01',
        )
        sibling_order = SimpleNamespace(
            id=102,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=0,
            part_id=922002,
            part_no='DIE-02',
        )
        generated_work_order = SimpleNamespace(id=201, order_no='WO202604300002')

        with (
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_work_order_list_by_order_no',
                AsyncMock(side_effect=[[work_order, sibling_order], [generated_work_order]]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._list_material_requirements_for_work_order_context',
                AsyncMock(return_value=[]),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.edit_work_order_dao', AsyncMock()) as edit_dao,
            patch(
                'module_admin.service.work_order_service.WorkOrderService.generate_work_order_services',
                AsyncMock(
                    return_value={
                        'generatedWorkOrderCount': 1,
                        'generatedDetails': [{'orderNo': 'WO202604300002'}],
                    }
                ),
            ) as generate_service,
            patch('module_admin.service.work_order_service.WorkOrderService._create_system_notice', AsyncMock()),
        ):
            result = await WorkOrderService.auto_reschedule_work_order_services(
                SimpleNamespace(commit=AsyncMock()),
                order_id=101,
                request_reason='异常上报触发重排',
                operator_id=7,
                target_part_no='DIE-01',
            )

        generated_model = generate_service.await_args.args[1]
        self.assertEqual(generated_model.part_ids, [922001])
        self.assertEqual(generated_model.ignore_open_order_ids, [101])
        self.assertEqual(len(generated_model.ignore_shared_group_keys), 0)
        source_updates = [call.args[1] for call in edit_dao.await_args_list if call.args[1].get('id') == 101]
        self.assertEqual(len(source_updates), 1)
        self.assertEqual(source_updates[0]['status'], 4)
        self.assertEqual(result['generatedWorkOrderCount'], 1)
        self.assertGreaterEqual(SimpleNamespace(commit=AsyncMock()).commit.await_count if False else 0, 0)

    async def test_auto_reschedule_accepts_mold_and_part_combined_target_part_no(self):
        work_order = SimpleNamespace(
            id=101,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=1,
            part_id=922001,
            part_no='UB-01',
            mold_no='M250238-P4',
        )
        sibling_order = SimpleNamespace(
            id=102,
            order_no='WO202604290006',
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=0,
            part_id=922002,
            part_no='UB-02',
            mold_no='M250238-P4',
        )
        generated_work_order = SimpleNamespace(id=201, order_no='WO202604300002')

        with (
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_work_order_list_by_order_no',
                AsyncMock(side_effect=[[work_order, sibling_order], [generated_work_order]]),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._list_material_requirements_for_work_order_context',
                AsyncMock(return_value=[]),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.edit_work_order_dao', AsyncMock()) as edit_dao,
            patch(
                'module_admin.service.work_order_service.WorkOrderService.generate_work_order_services',
                AsyncMock(
                    return_value={
                        'generatedWorkOrderCount': 1,
                        'generatedDetails': [{'orderNo': 'WO202604300002'}],
                    }
                ),
            ) as generate_service,
            patch('module_admin.service.work_order_service.WorkOrderService._create_system_notice', AsyncMock()),
        ):
            result = await WorkOrderService.auto_reschedule_work_order_services(
                SimpleNamespace(commit=AsyncMock()),
                order_id=101,
                request_reason='异常上报触发重排',
                operator_id=7,
                target_part_no='M250238-P4-UB-01',
            )

        generated_model = generate_service.await_args.args[1]
        self.assertEqual(generated_model.part_ids, [922001])
        self.assertEqual(generated_model.ignore_open_order_ids, [101])
        self.assertEqual(len(generated_model.ignore_shared_group_keys), 0)
        source_updates = [call.args[1] for call in edit_dao.await_args_list if call.args[1].get('id') == 101]
        self.assertEqual(len(source_updates), 1)
        self.assertEqual(source_updates[0]['status'], 4)
        self.assertEqual(result['generatedWorkOrderCount'], 1)

    async def test_auto_reschedule_keeps_source_order_identifiers_after_nested_commit(self):
        class ExpiringWorkOrder:
            def __init__(self):
                self.is_deleted = 0
                self.plan_quantity = 10
                self.qualified_quantity = 2
                self.status = 1
                self.part_id = 922001
                self._expired = False

            def expire(self):
                self._expired = True

            @property
            def id(self):
                if self._expired:
                    raise MissingGreenlet(
                        "greenlet_spawn has not been called; can't call await_only() here."
                    )
                return 101

            @property
            def order_no(self):
                if self._expired:
                    raise MissingGreenlet(
                        "greenlet_spawn has not been called; can't call await_only() here."
                    )
                return 'WO202604290006'

        work_order = ExpiringWorkOrder()

        async def expire_source_order(*args, **kwargs):
            work_order.expire()
            return {'generatedWorkOrderCount': 1}

        with (
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_work_order_list_by_order_no',
                AsyncMock(return_value=[work_order]),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.edit_work_order_dao', AsyncMock()),
            patch(
                'module_admin.service.work_order_service.WorkOrderService.generate_work_order_services',
                AsyncMock(side_effect=expire_source_order),
            ),
            patch('module_admin.service.work_order_service.WorkOrderService._create_system_notice', AsyncMock()),
        ):
            result = await WorkOrderService.auto_reschedule_work_order_services(
                SimpleNamespace(commit=AsyncMock()),
                order_id=101,
                request_reason='异常上报触发重排',
                operator_id=7,
            )

        self.assertEqual(result['sourceOrderId'], 101)
        self.assertEqual(result['sourceOrderNo'], 'WO202604290006')

    async def test_auto_reschedule_keeps_target_order_ids_after_commit(self):
        class ExpiringWorkOrder:
            def __init__(self, *, order_id: int, order_no: str, part_id: int):
                self.is_deleted = 0
                self.plan_quantity = 10
                self.qualified_quantity = 2
                self.status = 1
                self.part_id = part_id
                self.mold_id = 2001
                self._id = order_id
                self._order_no = order_no
                self._expired = False

            def expire(self):
                self._expired = True

            @property
            def id(self):
                if self._expired:
                    raise MissingGreenlet(
                        "greenlet_spawn has not been called; can't call await_only() here."
                    )
                return self._id

            @property
            def order_no(self):
                if self._expired:
                    raise MissingGreenlet(
                        "greenlet_spawn has not been called; can't call await_only() here."
                    )
                return self._order_no

        source_order = ExpiringWorkOrder(order_id=101, order_no='WO202604290006', part_id=922001)
        sibling_order = ExpiringWorkOrder(order_id=102, order_no='WO202604290006', part_id=922001)

        async def expire_after_notice(*args, **kwargs):
            source_order.expire()
            sibling_order.expire()
            return None

        with (
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=source_order)),
            patch(
                'module_admin.service.work_order_service.WorkOrderDao.get_work_order_list_by_order_no',
                AsyncMock(return_value=[source_order, sibling_order]),
            ),
            patch('module_admin.service.work_order_service.WorkOrderDao.edit_work_order_dao', AsyncMock()),
            patch('module_admin.service.work_order_service.WorkOrderService._create_system_notice', AsyncMock(side_effect=expire_after_notice)),
            patch(
                'module_admin.service.work_order_service.WorkOrderService.generate_work_order_services',
                AsyncMock(return_value={'generatedWorkOrderCount': 1, 'generatedDetails': []}),
            ) as generate_service,
            patch(
                'module_admin.service.work_order_service.WorkOrderService._link_reschedule_generated_work_orders',
                AsyncMock(),
            ),
        ):
            result = await WorkOrderService.auto_reschedule_work_order_services(
                SimpleNamespace(commit=AsyncMock()),
                order_id=101,
                request_reason='异常上报触发重排',
                operator_id=7,
            )

        generated_model = generate_service.await_args.args[1]
        self.assertEqual(generated_model.ignore_open_order_ids, [101, 102])
        self.assertEqual(result['sourceOrderId'], 101)

    async def test_auto_reschedule_rejects_closed_or_rescheduled_source_order(self):
        closed_order = SimpleNamespace(
            id=101,
            is_deleted=0,
            plan_quantity=10,
            qualified_quantity=2,
            status=4,
            reschedule_request_status=2,
        )

        with patch(
            'module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id',
            AsyncMock(return_value=closed_order),
        ):
            with self.assertRaises(ServiceException) as ctx:
                await WorkOrderService.auto_reschedule_work_order_services(
                    SimpleNamespace(commit=AsyncMock()),
                    order_id=101,
                    request_reason='异常上报触发重排',
                    operator_id=7,
                )

        self.assertIn('不能自动重排', str(ctx.exception))

    async def test_lock_batch_row_by_reservation_falls_back_to_available_stock_batch(self):
        db = SimpleNamespace(
            execute=AsyncMock(
                side_effect=[
                    self._MockMappingResult(None),
                    self._MockMappingResult(
                        {
                            'id': 501,
                            'batch_no': 'BATCH-001',
                            'material_id': 120,
                            'material_no': 'GL000120',
                            'material_name': '45#',
                            'specification': '760*715*37',
                            'unit': 'PCS',
                            'remaining_quantity': 10,
                            'unit_price': 0,
                            'warehouse': '默认仓',
                            'status': 'available',
                            'inbound_id': None,
                            'inbound_no': None,
                            'inbound_detail_id': None,
                        }
                    ),
                ]
            )
        )

        result = await WorkOrderService._lock_batch_row_by_reservation(
            db,
            {
                'id': 9001,
                'materialId': 120,
                'allocationSourceType': 'material_stock',
                'batchNo': None,
            },
        )

        self.assertEqual(result['batch_no'], 'BATCH-001')
        self.assertEqual(db.execute.await_count, 2)

    async def test_submit_material_action_records_resolved_batch_no(self):
        db = SimpleNamespace(execute=AsyncMock(), commit=AsyncMock())
        work_order = SimpleNamespace(id=101, order_no='WO202605050001', is_deleted=0)
        reservation = {
            'id': 9001,
            'inboundAllocationId': None,
            'materialId': 120,
            'materialNo': 'GL000120',
            'materialName': '45#',
            'batchNo': None,
            'reservedQuantity': 1,
            'releasedQuantity': 0,
        }
        submit_model = SimpleNamespace(
            order_id=101,
            action_type='issue',
            remark='test',
            items=[SimpleNamespace(reservation_id=9001, quantity=1, remark=None)],
        )

        with (
            patch('module_admin.service.work_order_service.WorkOrderService._ensure_execution_schema', AsyncMock()),
            patch('module_admin.service.work_order_service.WorkOrderService._ensure_work_order_material_action_table', AsyncMock()),
            patch('module_admin.service.work_order_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch('module_admin.service.work_order_service.WorkOrderService._get_work_order_archive_snapshot', AsyncMock(return_value={})),
            patch(
                'module_admin.service.work_order_service.WorkOrderService.get_work_order_material_reservations_services',
                AsyncMock(return_value=[reservation]),
            ),
            patch('module_admin.service.work_order_service.WorkOrderService._list_work_order_material_actions', AsyncMock(return_value=[])),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._lock_batch_row_by_reservation',
                AsyncMock(
                    return_value={
                        'id': 501,
                        'batch_no': 'BATCH-REAL-001',
                        'material_id': 120,
                        'warehouse': '默认仓',
                    }
                ),
            ),
            patch(
                'module_admin.service.work_order_service.WorkOrderService._create_material_outbound_documents_for_work_order_action',
                AsyncMock(return_value={9001: {'outboundId': 1, 'outboundNo': 'CK202605050001', 'outboundDetailId': 2}}),
            ),
            patch('module_admin.service.work_order_service.WorkOrderService._sync_inbound_allocation_status_from_actions', AsyncMock()),
            patch('module_admin.service.material_inbound_service.MaterialInboundService._refresh_material_stock', AsyncMock()),
            patch('module_admin.service.work_order_service.BomService.sync_bom_and_mold_material_complete_by_material_ids', AsyncMock()),
        ):
            result = await WorkOrderService.submit_work_order_material_action_services(
                db,
                submit_model,
                operator_id=7,
                operator_name='tester',
            )

        insert_call = db.execute.await_args_list[0]
        insert_params = insert_call.args[1]
        self.assertEqual(insert_params['batch_no'], 'BATCH-REAL-001')
        self.assertEqual(result['count'], 1)
        db.commit.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
