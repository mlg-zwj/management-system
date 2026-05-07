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

from module_admin.entity.vo.production_exception_vo import ProductionExceptionSaveModel
from module_admin.service.production_exception_service import ProductionExceptionService


class ProductionExceptionServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_build_result_exposes_work_and_part_fields(self):
        row = SimpleNamespace(
            id=31,
            type='scrap',
            level='normal',
            work_id='WO202604290001',
            part_id='M250238-P5-DIE-01',
            affected_resource='CNC18',
            description='零件报废',
            est_hours=1.5,
            handle_type='work_order_reschedule',
            status='processing',
            handler='管理员',
            resolution='已转工单重排',
            created_at=datetime(2026, 4, 29, 14, 45, 3),
            closed_at=None,
            source='manual',
            lastmodified=datetime(2026, 4, 29, 14, 50, 0),
        )

        result = ProductionExceptionService._build_result(row)

        self.assertEqual(result['workId'], 'WO202604290001')
        self.assertEqual(result['partId'], 'M250238-P5-DIE-01')

    async def test_add_production_exception_persists_work_and_part_fields(self):
        db = SimpleNamespace(commit=AsyncMock())
        saved_row = SimpleNamespace(
            id=32,
            type='scrap',
            level='normal',
            work_order_id=3201,
            work_id='WO202604290002',
            part_id='M250238-P4-DIE-01',
            affected_resource='CNC01',
            description='零件返修',
            est_hours=2,
            handle_type='manual_followup',
            status='processing',
            handler=None,
            resolution=ProductionExceptionService.AUTO_PROCESSING_RESOLUTION,
            created_at=datetime(2026, 4, 29, 16, 0, 0),
            closed_at=None,
            source='manual',
            lastmodified=datetime(2026, 4, 29, 16, 0, 0),
        )

        with (
            patch(
                'module_admin.service.production_exception_service.ProductionExceptionDao.add_production_exception_dao',
                AsyncMock(return_value=SimpleNamespace(id=32)),
            ) as add_dao,
            patch(
                'module_admin.service.production_exception_service.ProductionExceptionDao.get_production_exception_by_id',
                AsyncMock(return_value=saved_row),
            ),
        ):
            result = await ProductionExceptionService.add_production_exception_services(
                db,
                ProductionExceptionSaveModel(
                    type='scrap',
                    level='normal',
                    work_order_id=3201,
                    work_id='WO202604290002',
                    part_id='M250238-P4-DIE-01',
                    affected_resource='CNC01',
                    description='零件返修',
                    est_hours=2,
                    handle_type='manual_followup',
                ),
            )

        saved_model = add_dao.await_args.args[1]
        self.assertEqual(saved_model.work_order_id, 3201)
        self.assertEqual(saved_model.work_id, 'WO202604290002')
        self.assertEqual(saved_model.part_id, 'M250238-P4-DIE-01')
        self.assertEqual(saved_model.status, 'open')
        self.assertIsNone(saved_model.resolution)
        self.assertEqual(result['workId'], 'WO202604290002')
        self.assertEqual(result['partId'], 'M250238-P4-DIE-01')
        db.commit.assert_awaited_once()

    async def test_add_production_exception_triggers_auto_reschedule_for_work_order_reschedule_handle_type(self):
        db = SimpleNamespace(commit=AsyncMock())
        saved_row = SimpleNamespace(
            id=33,
            type='rework',
            level='normal',
            work_order_id=101,
            work_id='WO202604290006',
            part_id='M250238-P5-DIE-01',
            affected_resource='CNC01',
            description='需要重排',
            est_hours=2,
            handle_type='work_order_reschedule',
            status='processing',
            handler=None,
            resolution=ProductionExceptionService.AUTO_PROCESSING_RESOLUTION,
            created_at=datetime(2026, 4, 29, 16, 30, 0),
            closed_at=None,
            source='manual',
            lastmodified=datetime(2026, 4, 29, 16, 30, 0),
        )
        source_work_order = SimpleNamespace(id=101, order_no='WO202604290006')

        with (
            patch(
                'module_admin.service.production_exception_service.ProductionExceptionDao.add_production_exception_dao',
                AsyncMock(return_value=SimpleNamespace(id=33)),
            ) as add_dao,
            patch(
                'module_admin.service.production_exception_service.ProductionExceptionDao.get_production_exception_by_id',
                AsyncMock(return_value=saved_row),
            ),
            patch(
                'module_admin.service.production_exception_service.WorkOrderDao.get_work_order_by_id',
                AsyncMock(return_value=source_work_order),
            ),
            patch(
                'module_admin.service.production_exception_service.WorkOrderDao.get_work_order_by_order_no',
                AsyncMock(return_value=None),
            ),
            patch(
                'module_admin.service.production_exception_service.WorkOrderService.auto_reschedule_work_order_services',
                AsyncMock(return_value={'generatedWorkOrderCount': 1}),
            ) as auto_reschedule,
        ):
            await ProductionExceptionService.add_production_exception_services(
                db,
                ProductionExceptionSaveModel(
                    type='rework',
                    level='normal',
                    work_order_id=101,
                    work_id='WO202604290006',
                    part_id='M250238-P5-DIE-01',
                    affected_resource='CNC01',
                    description='需要重排',
                    est_hours=2,
                    handle_type='work_order_reschedule',
                ),
            )

        saved_model = add_dao.await_args.args[1]
        self.assertEqual(saved_model.status, 'processing')
        self.assertEqual(saved_model.resolution, ProductionExceptionService.AUTO_PROCESSING_RESOLUTION)
        auto_reschedule.assert_awaited_once()
        self.assertEqual(auto_reschedule.await_args.kwargs['order_id'], 101)
        self.assertEqual(auto_reschedule.await_args.kwargs['request_reason'], '需要重排')
        self.assertEqual(auto_reschedule.await_args.kwargs['target_part_no'], 'M250238-P5-DIE-01')


if __name__ == '__main__':
    unittest.main()
