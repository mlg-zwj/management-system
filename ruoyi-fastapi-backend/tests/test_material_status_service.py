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

material_supplier_service_stub = types.ModuleType("module_admin.service.material_supplier_service")
material_supplier_service_stub.MaterialSupplierService = types.SimpleNamespace(
    add_services=AsyncMock(),
    edit_services=AsyncMock(),
    get_options_by_material_services=AsyncMock(return_value=[]),
)
sys.modules["module_admin.service.material_supplier_service"] = material_supplier_service_stub

from exceptions.exception import ServiceException
from module_admin.entity.vo.material_vo import DeleteMaterialModel
from module_admin.service.material_service import MaterialService


class MaterialStatusServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_delete_services_rejects_materials_with_usage(self):
        db = object()

        with (
            patch(
                "module_admin.service.material_service.MaterialService.get_material_usage_summary",
                AsyncMock(
                    return_value={
                        11: {
                            "material_batch_count": 1,
                            "material_inbound_detail_count": 0,
                            "purchase_request_detail_count": 0,
                            "purchase_order_detail_count": 0,
                            "work_order_material_reservation_count": 0,
                            "total_usage_count": 1,
                        }
                    }
                ),
            ),
            patch("module_admin.service.material_service.MaterialDao.delete", AsyncMock()) as delete_mock,
        ):
            with self.assertRaises(ServiceException):
                await MaterialService.delete_services(db, DeleteMaterialModel(ids="11"))

        delete_mock.assert_not_awaited()

    async def test_disable_services_updates_material_status(self):
        db = types.SimpleNamespace(commit=AsyncMock())

        with (
            patch("module_admin.service.material_service.MaterialDao.get_by_id", AsyncMock(return_value=types.SimpleNamespace(id=11))),
            patch("module_admin.service.material_service.MaterialDao.edit", AsyncMock()) as edit_mock,
        ):
            await MaterialService.disable_services(db, 11, "历史物料停用", 7)

        edit_payload = edit_mock.await_args.args[1]
        self.assertEqual(edit_payload["id"], 11)
        self.assertEqual(edit_payload["status"], "disabled")
        self.assertEqual(edit_payload["disabled_reason"], "历史物料停用")
        self.assertEqual(edit_payload["disabled_by"], 7)

    async def test_enable_services_restores_material_status(self):
        db = types.SimpleNamespace(commit=AsyncMock())

        with (
            patch("module_admin.service.material_service.MaterialDao.get_by_id", AsyncMock(return_value=types.SimpleNamespace(id=11))),
            patch("module_admin.service.material_service.MaterialDao.edit", AsyncMock()) as edit_mock,
        ):
            await MaterialService.enable_services(db, 11, 9)

        edit_payload = edit_mock.await_args.args[1]
        self.assertEqual(edit_payload["id"], 11)
        self.assertEqual(edit_payload["status"], "active")
        self.assertIsNone(edit_payload["disabled_reason"])
        self.assertIsNone(edit_payload["disabled_at"])
        self.assertIsNone(edit_payload["disabled_by"])


if __name__ == "__main__":
    unittest.main()
