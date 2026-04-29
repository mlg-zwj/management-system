import shutil
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = BACKEND_ROOT.parent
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

sys.modules.pop("module_admin.service.part_service", None)
sys.modules.pop("module_admin.service.program_sheet_check_service", None)

from module_admin.dao.part_dao import PartDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.service.part_service import PartService
from module_admin.dao.mold_import_task_dao import MoldImportTaskDao
class PartRecheckServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_recheck_part_services_reimports_matching_json_file(self):
        workspace_root = WORKSPACE_ROOT / "output" / "MPARTRECHECK-P1"
        json_root = workspace_root / "06_CAM" / "Engineering_Order_Data" / "JSON数据_Enriched"
        json_root.mkdir(parents=True, exist_ok=True)
        target_file = json_root / "TEST-PART-MPARTRECHECK-P1.json"
        target_file.write_text("{}", encoding="utf-8")

        part = types.SimpleNamespace(id=501, part_no="TEST-PART", mold_id=601)
        mold = types.SimpleNamespace(id=601, mold_no="MPARTRECHECK-P1", last_import_task_id="task-old")
        task = types.SimpleNamespace(task_id="task-old", workspace_root=str(workspace_root))

        try:
            with (
                patch.object(PartDao, "get_part_by_id", AsyncMock(return_value=part)),
                patch.object(PartDao, "edit_part_dao", AsyncMock()),
                patch.object(MoldDao, "get_mold_by_id", AsyncMock(return_value=mold)),
                patch.object(MoldImportTaskDao, "get_task_by_task_id", AsyncMock(return_value=task)),
                patch(
                    "module_admin.service.program_sheet_check_service.ProgramSheetCheckService",
                    types.SimpleNamespace(
                        build_file_lookup_index=lambda *_args, **_kwargs: {},
                        build_directory_lookup_index=lambda *_args, **_kwargs: {},
                    ),
                ),
                patch.object(
                    PartService,
                    "import_part_json_bytes_services",
                    AsyncMock(
                        return_value={
                            "action": "updated",
                            "partId": 501,
                            "partNo": "TEST-PART",
                            "moldNo": "MPARTRECHECK-P1",
                        }
                    ),
                ) as import_json_mock,
            ):
                result = await PartService.recheck_part_services(_FakeDb(), part_id=501, current_user_id=1)

            self.assertEqual(result["partNo"], "TEST-PART")
            self.assertEqual(result["moldNo"], "MPARTRECHECK-P1")
            import_json_mock.assert_awaited_once()
            self.assertEqual(import_json_mock.await_args.kwargs["filename"], target_file.name)
        finally:
            if workspace_root.exists():
                shutil.rmtree(workspace_root, ignore_errors=True)


class _FakeDb:
    async def commit(self):
        return None

    async def rollback(self):
        return None


if __name__ == "__main__":
    unittest.main()
