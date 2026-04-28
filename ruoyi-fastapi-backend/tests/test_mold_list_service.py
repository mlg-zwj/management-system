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

material_requirement_service_stub = types.ModuleType("module_admin.service.material_requirement_service")
material_requirement_service_stub.MaterialRequirementService = types.SimpleNamespace(
    sync_shared_group_requirements_by_mold_services=AsyncMock()
)
sys.modules["module_admin.service.material_requirement_service"] = material_requirement_service_stub

part_service_stub = types.ModuleType("module_admin.service.part_service")
part_service_stub.PartService = types.SimpleNamespace(
    resolve_runtime_part_status=AsyncMock(return_value="pending")
)
sys.modules["module_admin.service.part_service"] = part_service_stub

program_sheet_check_service_stub = types.ModuleType("module_admin.service.program_sheet_check_service")
program_sheet_check_service_stub.ProgramSheetCheckService = types.SimpleNamespace(clear_lookup_caches=lambda: None)
sys.modules["module_admin.service.program_sheet_check_service"] = program_sheet_check_service_stub

from common.vo import PageModel
from module_admin.service.mold_service import MoldService

sys.modules.pop("module_admin.service.part_service", None)
sys.modules.pop("module_admin.service.material_requirement_service", None)
sys.modules.pop("module_admin.service.program_sheet_check_service", None)


class MoldListServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_mold_list_services_does_not_trigger_runtime_part_decoration(self):
        page_model = PageModel(
            rows=[{"id": 1, "mold_no": "MTEST-P1", "status": "designing"}],
            pageNum=1,
            pageSize=10,
            total=1,
            hasNext=False,
        )
        query_model = types.SimpleNamespace()

        with (
            patch("module_admin.service.mold_service.MoldDao.get_mold_list", AsyncMock(return_value=page_model)),
            patch(
                "module_admin.service.mold_service.PartDao.get_parts_by_mold_ids",
                AsyncMock(side_effect=AssertionError("list query should not trigger runtime part decoration")),
            ),
        ):
            result = await MoldService.get_mold_list_services(db=object(), query_object=query_model, is_page=True)

        self.assertIs(result, page_model)
        self.assertEqual(result.rows[0]["mold_no"], "MTEST-P1")


if __name__ == "__main__":
    unittest.main()
