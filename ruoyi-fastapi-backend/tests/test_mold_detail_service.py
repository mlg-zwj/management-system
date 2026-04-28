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
part_service_stub.PartService = types.SimpleNamespace(resolve_runtime_part_status=AsyncMock(return_value="pending"))
sys.modules["module_admin.service.part_service"] = part_service_stub

program_sheet_check_service_stub = types.ModuleType("module_admin.service.program_sheet_check_service")
program_sheet_check_service_stub.ProgramSheetCheckService = types.SimpleNamespace(clear_lookup_caches=lambda: None)
sys.modules["module_admin.service.program_sheet_check_service"] = program_sheet_check_service_stub

from module_admin.service.mold_service import MoldService


class MoldDetailServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_mold_detail_services_does_not_trigger_runtime_part_status_resolution(self):
        mold = types.SimpleNamespace(id=1, mold_no="MTEST-P1", status="designing")

        with (
            patch("module_admin.service.mold_service.MoldDao.get_mold_by_id", AsyncMock(return_value=mold)),
            patch(
                "module_admin.service.mold_service.PartDao.get_part_list_by_mold_id",
                AsyncMock(side_effect=AssertionError("mold detail should not trigger runtime part status resolution")),
            ),
        ):
            result = await MoldService.get_mold_detail_services(db=object(), mold_id=1)

        self.assertIs(result, mold)
        self.assertEqual(result.mold_no, "MTEST-P1")


if __name__ == "__main__":
    unittest.main()
