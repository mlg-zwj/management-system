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

fastapi_stub = types.ModuleType("fastapi")


class _UploadFile:
    pass


fastapi_stub.UploadFile = _UploadFile
sys.modules["fastapi"] = fastapi_stub

mold_service_stub = types.ModuleType("module_admin.service.mold_service")
mold_service_stub.MoldService = types.SimpleNamespace(cascade_delete_molds=AsyncMock())
sys.modules["module_admin.service.mold_service"] = mold_service_stub

message_center_service_stub = types.ModuleType("module_admin.service.message_center_service")
message_center_service_stub.MessageCenterService = types.SimpleNamespace(create_notice=AsyncMock())
sys.modules["module_admin.service.message_center_service"] = message_center_service_stub

outsource_package_service_stub = types.ModuleType("module_admin.service.outsource_package_order_service")
outsource_package_service_stub.OutsourcePackageOrderService = types.SimpleNamespace(
    sync_package_by_project_services=AsyncMock()
)
sys.modules["module_admin.service.outsource_package_order_service"] = outsource_package_service_stub

from module_admin.entity.vo.project_vo import ProjectModel
from module_admin.service.project_service import ProjectService

sys.modules.pop("module_admin.service.mold_service", None)


class _FakeDb:
    def __init__(self):
        self.commit = AsyncMock()


class ProjectTypeSyncServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_edit_project_services_fills_empty_mold_type_for_new_mold_project(self):
        fake_db = _FakeDb()
        edit_model = ProjectModel(id=1, projectType=1, updatedBy=9)
        old_project = types.SimpleNamespace(id=1, status=1)
        db_project = types.SimpleNamespace(id=1, project_type=1, status=1, project_no="P001", project_name="Demo")

        with (
            patch(
                "module_admin.service.project_service.ProjectDao.get_project_by_id",
                AsyncMock(side_effect=[old_project, db_project]),
            ),
            patch("module_admin.service.project_service.ProjectDao.edit_project_dao", AsyncMock()),
            patch("module_admin.service.project_service.MoldDao.fill_empty_mold_type_by_project_id", AsyncMock()) as fill_mock,
            patch(
                "module_admin.service.project_service.OutsourcePackageOrderService.sync_package_by_project_services",
                AsyncMock(),
            ),
        ):
            await ProjectService.edit_project_services(fake_db, edit_model)

        fill_mock.assert_awaited_once_with(fake_db, 1, ProjectService.NEW_MOLD_TYPE_LABEL)
        fake_db.commit.assert_awaited_once()

    async def test_edit_project_services_does_not_fill_mold_type_for_non_new_mold_project(self):
        fake_db = _FakeDb()
        edit_model = ProjectModel(id=1, projectType=3, updatedBy=9)
        old_project = types.SimpleNamespace(id=1, status=1)
        db_project = types.SimpleNamespace(id=1, project_type=3, status=1, project_no="P001", project_name="Demo")

        with (
            patch(
                "module_admin.service.project_service.ProjectDao.get_project_by_id",
                AsyncMock(side_effect=[old_project, db_project]),
            ),
            patch("module_admin.service.project_service.ProjectDao.edit_project_dao", AsyncMock()),
            patch("module_admin.service.project_service.MoldDao.fill_empty_mold_type_by_project_id", AsyncMock()) as fill_mock,
            patch(
                "module_admin.service.project_service.OutsourcePackageOrderService.sync_package_by_project_services",
                AsyncMock(),
            ),
        ):
            await ProjectService.edit_project_services(fake_db, edit_model)

        fill_mock.assert_not_awaited()
        fake_db.commit.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
