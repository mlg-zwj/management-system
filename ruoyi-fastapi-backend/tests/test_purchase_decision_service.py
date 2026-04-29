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

from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.service.purchase_decision_service import PurchaseDecisionService


class PurchaseDecisionServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_confirm_group_decision_marks_group_confirmed(self):
        db = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
        group = SimpleNamespace(
            id=1,
            group_no='PG20260429001',
            supplier_id=9,
            supplier_name='供应商A',
            group_status='pending_delivery_confirm',
        )

        with (
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.get_group_by_id',
                AsyncMock(return_value=group),
            ),
            patch(
                'module_admin.service.purchase_decision_service.PurchaseRequestSplitGroupDao.update_group',
                AsyncMock(),
            ) as update_group,
        ):
            result = await PurchaseDecisionService.confirm_group_decision_services(
                db,
                group_id=1,
                payload=PurchaseDecisionConfirmModel(
                    deliveryRegion='青岛',
                    deliveryDate=datetime(2026, 5, 1, 8, 0, 0),
                    pricingMode='fixed_total',
                    finalConfirmedPrice=1234.5,
                    pricingRemark='按组总价',
                ),
                operator_id=1,
                operator_name='tester',
            )

        self.assertEqual(result.group_id, 1)
        self.assertEqual(result.group_status, 'decision_confirmed')
        update_group.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
