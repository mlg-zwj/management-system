import sys
import types
import unittest
from datetime import date, datetime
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
from module_admin.service.work_order_service import WorkOrderService


class WorkOrderServiceTestCase(unittest.IsolatedAsyncioTestCase):
    class _MockMappingResult:
        def __init__(self, row):
            self._row = row

        def mappings(self):
            return self

        def first(self):
            return self._row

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

    def test_resolve_generated_plan_start_time_uses_part_first_and_normalizes_date(self):
        result = WorkOrderService._resolve_generated_plan_start_time(
            part_id=11,
            mold_id=22,
            part_transit_summary_map={11: {'latest_expected_date': date(2026, 4, 26)}},
            mold_common_transit_summary_map={22: {'latest_expected_date': datetime(2026, 4, 30, 9, 15)}},
        )

        self.assertEqual(result, datetime(2026, 4, 26, 0, 0))

    async def test_generate_work_order_sets_plan_start_time_from_expected_arrival(self):
        db = SimpleNamespace(commit=AsyncMock())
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
                SimpleNamespace(),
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
                SimpleNamespace(),
                order_id=101,
                request_reason='异常上报触发重排',
                operator_id=7,
            )

        self.assertEqual(result['sourceOrderId'], 101)
        self.assertEqual(result['sourceOrderNo'], 'WO202604290006')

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
