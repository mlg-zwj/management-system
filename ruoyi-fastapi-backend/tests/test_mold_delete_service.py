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


class MoldDeleteServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_cascade_delete_molds_also_deletes_import_task_records(self):
        db = object()
        import_task_dao_mock = types.SimpleNamespace(delete_tasks_by_mold_ids=AsyncMock())

        with (
            patch("module_admin.service.mold_service.PartDao.get_parts_by_mold_ids", AsyncMock(return_value=[])),
            patch("module_admin.service.mold_service.BomDao.delete_boms_by_mold_ids_hard", AsyncMock()),
            patch("module_admin.service.mold_service.MaterialDao.delete_by_mold_ids", AsyncMock()),
            patch("module_admin.service.mold_service.MaterialRequirementDao.hard_delete_by_mold_ids", AsyncMock()),
            patch("module_admin.service.mold_service.PartDao.delete_parts_by_mold_ids_hard", AsyncMock()),
            patch("module_admin.service.mold_service.MoldDao.delete_mold_amounts_by_relation_ids", AsyncMock()),
            patch("module_admin.service.mold_service.MoldDao.delete_mold_dao", AsyncMock()),
            patch("module_admin.service.mold_service.MoldImportTaskDao", import_task_dao_mock, create=True),
        ):
            await MoldService.cascade_delete_molds(db, [101, 102])

        import_task_dao_mock.delete_tasks_by_mold_ids.assert_awaited_once_with(db, [101, 102])

    async def test_cascade_delete_molds_also_soft_deletes_related_materials(self):
        db = object()
        material_dao_mock = types.SimpleNamespace(
            delete_by_mold_ids=AsyncMock(),
            delete_by_part_ids=AsyncMock(),
        )
        part = types.SimpleNamespace(id=201, process_id=None)

        with (
            patch("module_admin.service.mold_service.PartDao.get_parts_by_mold_ids", AsyncMock(return_value=[part])),
            patch("module_admin.service.mold_service.BomDao.delete_boms_by_mold_ids_hard", AsyncMock()),
            patch("module_admin.service.mold_service.BomDao.delete_boms_by_part_ids_hard", AsyncMock()),
            patch("module_admin.service.mold_service.PartNcRequirementDao.soft_delete_by_part_ids", AsyncMock()),
            patch("module_admin.service.mold_service.MaterialRequirementDao.hard_delete_by_part_ids", AsyncMock()),
            patch("module_admin.service.mold_service.MaterialRequirementDao.hard_delete_by_mold_ids", AsyncMock()),
            patch("module_admin.service.mold_service.PartDao.delete_parts_by_mold_ids_hard", AsyncMock()),
            patch("module_admin.service.mold_service.MoldDao.delete_mold_amounts_by_relation_ids", AsyncMock()),
            patch("module_admin.service.mold_service.MoldDao.delete_mold_dao", AsyncMock()),
            patch("module_admin.service.mold_service.MaterialDao", material_dao_mock, create=True),
            patch("module_admin.service.mold_service.MoldImportTaskDao.delete_tasks_by_mold_ids", AsyncMock()),
        ):
            await MoldService.cascade_delete_molds(db, [101])

        material_dao_mock.delete_by_mold_ids.assert_awaited_once_with(db, [101])
        material_dao_mock.delete_by_part_ids.assert_awaited_once_with(db, [201])


if __name__ == "__main__":
    unittest.main()
