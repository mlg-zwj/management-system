import sys
import types
import unittest
from pathlib import Path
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

from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryProcessModel
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class PurchaseSupplierDeliveryServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_delivery_list_services_does_not_trigger_runtime_schema_patch(self):
        query = types.SimpleNamespace()

        with (
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryDao.get_list',
                AsyncMock(return_value=types.SimpleNamespace(rows=[])),
            ),
            patch(
                'module_admin.service.purchase_supplier_delivery_service.PurchaseSupplierDeliveryService._get_delivery_display_map',
                AsyncMock(return_value={}),
            ),
        ):
            await PurchaseSupplierDeliveryService.get_delivery_list_services(
                db=object(),
                query_object=query,
                is_page=True,
            )

    async def test_process_delivery_services_requires_arrival_confirm_flow(self):
        with self.assertRaisesRegex(ValueError, '到货确认'):
            await PurchaseSupplierDeliveryService.process_delivery_services(
                db=object(),
                delivery_id=1,
                payload=PurchaseSupplierDeliveryProcessModel(),
                user_id=1,
                user_name='tester',
            )

    async def test_create_inbound_from_delivery_services_requires_arrival_confirm_flow(self):
        with self.assertRaisesRegex(ValueError, '到货确认'):
            await PurchaseSupplierDeliveryService.create_inbound_from_delivery_services(
                db=object(),
                delivery_id=1,
                user_id=1,
                user_name='tester',
            )


if __name__ == '__main__':
    unittest.main()
