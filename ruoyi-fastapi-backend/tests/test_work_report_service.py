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

from module_admin.entity.vo.work_report_vo import WorkReportModel
from module_admin.service.work_report_service import WorkReportService


class WorkReportServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_add_work_report_start_auto_closes_processing_reschedule_exception(self):
        db = SimpleNamespace(commit=AsyncMock())
        work_order = SimpleNamespace(
            id=201,
            order_no='WO202604300002',
            mold_no='M250238-P7',
            part_no='UP-01',
            part_name='上模座',
            is_deleted=0,
            status=0,
            actual_start_time=None,
            completed_quantity=0,
            qualified_quantity=0,
            unqualified_quantity=0,
            actual_hours=0,
            plan_quantity=1,
            part_id=9001,
            mold_id=8001,
            parent_order_no='WO202604300001',
        )
        exception_row = SimpleNamespace(id=33, resolution='已自动触发工单重排')

        with (
            patch('module_admin.service.work_report_service.WorkOrderDao.get_work_order_by_id', AsyncMock(return_value=work_order)),
            patch('module_admin.service.work_report_service.WorkReportDao.add_work_report_dao', AsyncMock()),
            patch('module_admin.service.work_report_service.WorkOrderDao.edit_work_order_dao', AsyncMock()) as edit_work_order,
            patch('module_admin.service.work_report_service.ProductionExceptionDao.get_processing_exceptions_by_work_id_and_handle_type', AsyncMock(return_value=[exception_row])),
            patch('module_admin.service.work_report_service.ProductionExceptionDao.edit_production_exception_dao', AsyncMock()) as edit_exception,
            patch('module_admin.service.work_report_service.WorkReportService._refresh_part_and_mold_status', AsyncMock()),
            patch('module_admin.service.work_report_service.WorkReportService._refresh_parent_work_order_by_rework', AsyncMock()),
        ):
            await WorkReportService.add_work_report_services(
                db,
                WorkReportModel(
                    order_id=201,
                    report_type=1,
                    worker_name='操作员A',
                ),
            )

        self.assertEqual(edit_work_order.await_args.args[1]['status'], 1)
        self.assertEqual(edit_exception.await_args.args[0], db)
        self.assertEqual(edit_exception.await_args.args[1], 33)
        payload = edit_exception.await_args.args[2]
        self.assertEqual(payload['status'], 'closed')
        self.assertEqual(payload['handler'], '操作员A')
        self.assertIn('新工单 WO202604300002 已报开工', payload['resolution'])
        db.commit.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
