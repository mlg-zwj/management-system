import sys
import types
import unittest
from datetime import date, datetime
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

from module_admin.entity.vo.work_order_vo import GenerateWorkOrderModel
from module_admin.service.work_order_service import WorkOrderService


class WorkOrderServiceTestCase(unittest.IsolatedAsyncioTestCase):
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
                'module_admin.service.work_order_service.WorkOrderService._list_material_requirements_by_part_ids',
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


if __name__ == '__main__':
    unittest.main()
