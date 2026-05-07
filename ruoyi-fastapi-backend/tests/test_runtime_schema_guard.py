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


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

common_util_stub = types.ModuleType("utils.common_util")
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(camel_to_snake=lambda value: value)
sys.modules["utils.common_util"] = common_util_stub

loguru_stub = types.ModuleType("loguru")
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules["loguru"] = loguru_stub

log_util_stub = types.ModuleType("utils.log_util")
log_util_stub.logger = loguru_stub.logger
sys.modules["utils.log_util"] = log_util_stub

pydantic_validation_stub = types.ModuleType("pydantic_validation_decorator")


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Network = _passthrough_validator
pydantic_validation_stub.Pattern = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
pydantic_validation_stub.Xss = _passthrough_validator
sys.modules["pydantic_validation_decorator"] = pydantic_validation_stub

from exceptions.exception import ServiceException
from module_admin.dao.part_dao import PartDao
from module_admin.service.material_mobile_service import MaterialMobileService


class RuntimeSchemaGuardTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_part_dao_ensure_schema_raises_when_columns_missing(self):
        PartDao._schema_ready = False
        with patch.object(
            PartDao,
            "_get_table_columns",
            AsyncMock(return_value={"id", "part_no"}),
        ):
            with self.assertRaises(ServiceException) as cm:
                await PartDao.ensure_schema(object())

        self.assertIn("part 表缺少 NC 校验相关字段", cm.exception.message)

    async def test_material_mobile_service_ensure_outbound_tables_only_validates_schema(self):
        MaterialMobileService._outbound_schema_ready = False
        with patch.object(
            MaterialMobileService,
            "_ensure_required_table_columns",
            AsyncMock(),
        ) as ensure_required:
            await MaterialMobileService._ensure_outbound_tables(object())

        ensure_required.assert_awaited_once()
        self.assertTrue(MaterialMobileService._outbound_schema_ready)


if __name__ == "__main__":
    unittest.main()
