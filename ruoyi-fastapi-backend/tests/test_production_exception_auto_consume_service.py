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
config_database_stub.AsyncSessionLocal = None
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

config_scheduler_stub = types.ModuleType('config.get_scheduler')
config_scheduler_stub.SchedulerUtil = types.SimpleNamespace(_is_leader=False)
sys.modules['config.get_scheduler'] = config_scheduler_stub

from exceptions.exception import ServiceException
from module_admin.service.production_exception_auto_consume_service import ProductionExceptionAutoConsumeService


class _SessionFactory:
    def __init__(self, db):
        self.db = db

    def __call__(self):
        db = self.db

        class _SessionContext:
            async def __aenter__(self_inner):
                return db

            async def __aexit__(self_inner, exc_type, exc, tb):
                return False

        return _SessionContext()


class ProductionExceptionAutoConsumeServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_claim_and_process_exception_by_id_writes_success_resolution(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        exception_row = SimpleNamespace(id=33, work_id='WO202604300001', description='需要重排')
        source_work_order = SimpleNamespace(id=101)

        with (
            patch(
                'module_admin.service.production_exception_auto_consume_service.AsyncSessionLocal',
                _SessionFactory(db),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionDao.claim_production_exception_for_auto_processing',
                AsyncMock(return_value=True),
            ) as claim_dao,
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionDao.get_production_exception_by_id',
                AsyncMock(return_value=exception_row),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.WorkOrderDao.get_work_order_by_order_no',
                AsyncMock(return_value=source_work_order),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.WorkOrderService.auto_reschedule_work_order_services',
                AsyncMock(
                    return_value={
                        'generatedWorkOrderCount': 2,
                        'generatedPartCount': 2,
                        'skippedPartCount': 0,
                        'generatedDetails': [
                            {'orderNo': 'WO202604300002'},
                            {'orderNo': 'WO202604300003'},
                        ],
                    }
                ),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionDao.edit_production_exception_dao',
                AsyncMock(),
            ) as edit_dao,
        ):
            claimed, succeeded = await ProductionExceptionAutoConsumeService._claim_and_process_exception_by_id(33)

        self.assertTrue(claimed)
        self.assertTrue(succeeded)
        self.assertEqual(claim_dao.await_args.kwargs['exception_id'], 33)
        self.assertEqual(db.commit.await_count, 2)
        db.rollback.assert_not_awaited()
        update_payload = edit_dao.await_args.args[2]
        self.assertEqual(update_payload['handler'], ProductionExceptionAutoConsumeService.AUTO_HANDLER)
        self.assertIn('新工单 2 张', update_payload['resolution'])
        self.assertIn('新工单号：WO202604300002, WO202604300003', update_payload['resolution'])

    async def test_claim_and_process_exception_by_id_writes_failure_resolution(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        exception_row = SimpleNamespace(id=34, work_id='WO202604300002', description='需要重排')
        source_work_order = SimpleNamespace(id=102)

        with (
            patch(
                'module_admin.service.production_exception_auto_consume_service.AsyncSessionLocal',
                _SessionFactory(db),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionDao.claim_production_exception_for_auto_processing',
                AsyncMock(return_value=True),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionDao.get_production_exception_by_id',
                AsyncMock(return_value=exception_row),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.WorkOrderDao.get_work_order_by_order_no',
                AsyncMock(return_value=source_work_order),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.WorkOrderService.auto_reschedule_work_order_services',
                AsyncMock(side_effect=ServiceException(message='缺失NC程序')),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionDao.edit_production_exception_dao',
                AsyncMock(),
            ) as edit_dao,
        ):
            claimed, succeeded = await ProductionExceptionAutoConsumeService._claim_and_process_exception_by_id(34)

        self.assertTrue(claimed)
        self.assertFalse(succeeded)
        db.rollback.assert_awaited_once()
        self.assertEqual(db.commit.await_count, 2)
        update_payload = edit_dao.await_args.args[2]
        self.assertIn('缺失NC程序', update_payload['resolution'])

    async def test_consume_once_counts_claimed_success_and_failure(self):
        db = SimpleNamespace()
        candidates = [SimpleNamespace(id=1), SimpleNamespace(id=2), SimpleNamespace(id=3)]

        with (
            patch(
                'module_admin.service.production_exception_auto_consume_service.AsyncSessionLocal',
                _SessionFactory(db),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionDao.get_pending_auto_consume_exceptions',
                AsyncMock(return_value=candidates),
            ),
            patch(
                'module_admin.service.production_exception_auto_consume_service.ProductionExceptionAutoConsumeService._claim_and_process_exception_by_id',
                AsyncMock(side_effect=[(True, True), (True, False), (False, False)]),
            ),
        ):
            result = await ProductionExceptionAutoConsumeService.consume_once()

        self.assertEqual(
            result,
            {
                'scannedCount': 3,
                'claimedCount': 2,
                'successCount': 1,
                'failureCount': 1,
            },
        )


if __name__ == '__main__':
    unittest.main()
