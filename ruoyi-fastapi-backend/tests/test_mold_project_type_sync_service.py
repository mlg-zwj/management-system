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

sys.modules.pop("module_admin.service.mold_service", None)
from module_admin.entity.vo.mold_vo import MoldModel
from module_admin.service.mold_service import MoldService


class MoldProjectTypeSyncServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_sync_relation_fields_sets_new_mold_type_when_project_is_new_mold(self):
        mold = MoldModel(projectId=10, moldType=None)
        project = types.SimpleNamespace(project_no="P001", project_type=1)

        with patch(
            "module_admin.service.mold_service.ProjectDao.get_project_by_id",
            AsyncMock(return_value=project),
        ):
            await MoldService.sync_relation_fields(object(), mold)

        self.assertEqual(mold.project_no, "P001")
        self.assertEqual(mold.mold_type, MoldService.NEW_MOLD_TYPE_LABEL)

    async def test_sync_relation_fields_keeps_existing_mold_type(self):
        mold = MoldModel(projectId=10, moldType="模具改模")
        project = types.SimpleNamespace(project_no="P001", project_type=1)

        with patch(
            "module_admin.service.mold_service.ProjectDao.get_project_by_id",
            AsyncMock(return_value=project),
        ):
            await MoldService.sync_relation_fields(object(), mold)

        self.assertEqual(mold.project_no, "P001")
        self.assertEqual(mold.mold_type, "模具改模")


if __name__ == "__main__":
    unittest.main()
