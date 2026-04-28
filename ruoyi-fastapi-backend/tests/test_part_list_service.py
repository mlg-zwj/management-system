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

from common.vo import PageModel
from module_admin.service.part_service import PartService


class PartListServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_part_list_services_does_not_trigger_runtime_status_decoration(self):
        page_model = PageModel(
            rows=[{"id": 1, "part_no": "P-001", "status": "pending"}],
            pageNum=1,
            pageSize=10,
            total=1,
            hasNext=False,
        )
        query_model = types.SimpleNamespace()

        with (
            patch("module_admin.dao.part_dao.PartDao.get_part_list", AsyncMock(return_value=page_model)),
            patch.object(
                PartService,
                "resolve_runtime_part_status",
                AsyncMock(side_effect=AssertionError("part list should not trigger runtime status decoration")),
            ),
        ):
            result = await PartService.get_part_list_services(db=object(), query_object=query_model, is_page=True)

        self.assertIs(result, page_model)
        self.assertEqual(result.rows[0]["part_no"], "P-001")


if __name__ == "__main__":
    unittest.main()
