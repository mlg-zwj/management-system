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

from exceptions.exception import ServiceException
from module_admin.service.material_cleanup_service import MaterialCleanupService


class MaterialCleanupServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_scan_orphan_materials_marks_relation_free_rows_hard_delete(self):
        db = object()
        candidate = {
            "id": 11,
            "material_no": "WL000011",
            "material_name": "测试物料",
            "mold_id": 101,
            "part_id": 201,
            "orphan_mold": True,
            "orphan_part": True,
        }
        empty_summary = {
            11: {
                "material_batch_count": 0,
                "material_inbound_detail_count": 0,
                "purchase_request_detail_count": 0,
                "purchase_order_detail_count": 0,
                "work_order_material_reservation_count": 0,
                "bom_count": 0,
                "material_requirement_count": 0,
                "material_supplier_count": 0,
                "total_usage_count": 0,
                "total_relation_count": 0,
            }
        }

        with (
            patch(
                "module_admin.service.material_cleanup_service.MaterialDao.scan_orphan_candidates",
                AsyncMock(return_value=[candidate]),
            ),
            patch(
                "module_admin.service.material_cleanup_service.MaterialDao.get_cleanup_relation_summary",
                AsyncMock(return_value=empty_summary),
            ),
        ):
            result = await MaterialCleanupService.scan_orphan_materials(db)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["recommended_action"], "hard_delete")

    async def test_scan_orphan_materials_blocks_rows_with_fact_usage(self):
        db = object()
        candidate = {
            "id": 12,
            "material_no": "WL000012",
            "material_name": "已引用物料",
            "mold_id": 102,
            "part_id": 202,
            "orphan_mold": True,
            "orphan_part": False,
        }
        used_summary = {
            12: {
                "material_batch_count": 1,
                "material_inbound_detail_count": 0,
                "purchase_request_detail_count": 0,
                "purchase_order_detail_count": 0,
                "work_order_material_reservation_count": 0,
                "bom_count": 0,
                "material_requirement_count": 0,
                "material_supplier_count": 0,
                "total_usage_count": 1,
                "total_relation_count": 1,
            }
        }

        with (
            patch(
                "module_admin.service.material_cleanup_service.MaterialDao.scan_orphan_candidates",
                AsyncMock(return_value=[candidate]),
            ),
            patch(
                "module_admin.service.material_cleanup_service.MaterialDao.get_cleanup_relation_summary",
                AsyncMock(return_value=used_summary),
            ),
        ):
            result = await MaterialCleanupService.scan_orphan_materials(db)

        self.assertEqual(result[0]["recommended_action"], "blocked")

    async def test_hard_delete_dirty_materials_removes_supplier_links_and_materials(self):
        db = types.SimpleNamespace(commit=AsyncMock())
        preview_rows = [
            {
                "material_id": 11,
                "recommended_action": "hard_delete",
            }
        ]

        with (
            patch(
                "module_admin.service.material_cleanup_service.MaterialCleanupService.build_cleanup_preview",
                AsyncMock(return_value={"rows": preview_rows}),
            ),
            patch(
                "module_admin.service.material_cleanup_service.MaterialSupplierDao.hard_delete_by_material_ids",
                AsyncMock(),
            ) as delete_supplier_mock,
            patch(
                "module_admin.service.material_cleanup_service.MaterialDao.hard_delete",
                AsyncMock(),
            ) as hard_delete_mock,
        ):
            result = await MaterialCleanupService.hard_delete_dirty_materials(db, [11], 7)

        delete_supplier_mock.assert_awaited_once_with(db, [11])
        hard_delete_mock.assert_awaited_once_with(db, [11])
        self.assertEqual(result["deleted_count"], 1)

    async def test_hard_delete_dirty_materials_rejects_blocked_rows(self):
        db = types.SimpleNamespace(commit=AsyncMock())
        preview_rows = [
            {
                "material_id": 12,
                "material_no": "WL000012",
                "recommended_action": "blocked",
            }
        ]

        with (
            patch(
                "module_admin.service.material_cleanup_service.MaterialCleanupService.build_cleanup_preview",
                AsyncMock(return_value={"rows": preview_rows}),
            ),
            patch(
                "module_admin.service.material_cleanup_service.MaterialSupplierDao.hard_delete_by_material_ids",
                AsyncMock(),
            ) as delete_supplier_mock,
            patch(
                "module_admin.service.material_cleanup_service.MaterialDao.hard_delete",
                AsyncMock(),
            ) as hard_delete_mock,
        ):
            with self.assertRaises(ServiceException):
                await MaterialCleanupService.hard_delete_dirty_materials(db, [12], 7)

        delete_supplier_mock.assert_not_awaited()
        hard_delete_mock.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
