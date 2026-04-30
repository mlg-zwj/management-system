import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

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
    resolve_supplier_for_material=AsyncMock(return_value=(None, None)),
)
sys.modules["module_admin.service.material_supplier_service"] = material_supplier_service_stub

from module_admin.service.material_service import MaterialService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService


class MaterialCategoryServiceTestCase(unittest.TestCase):
    def test_material_service_accepts_new_category_codes(self):
        self.assertEqual(MaterialService.normalize_material_category("mold"), "mold")
        self.assertEqual(MaterialService.normalize_material_category("trial_material"), "trial_material")
        self.assertEqual(MaterialService.normalize_material_category("fixed_asset"), "fixed_asset")

    def test_material_service_maps_new_chinese_labels(self):
        self.assertEqual(MaterialService.normalize_material_category("服务"), "service")
        self.assertEqual(MaterialService.normalize_material_category("办公用品"), "office_supply")
        self.assertEqual(MaterialService.label_material_category("packaging_material"), "包装物料")

    def test_material_service_returns_new_prefixes(self):
        self.assertEqual(MaterialService.resolve_material_no_prefix("mold"), "MJ")
        self.assertEqual(MaterialService.resolve_material_no_prefix("trial_material"), "SM")
        self.assertEqual(MaterialService.resolve_material_no_prefix("fixed_asset"), "GD")
        self.assertEqual(MaterialService.resolve_material_no_prefix("office_supply"), "BG")
        self.assertEqual(MaterialService.resolve_material_no_prefix("service"), "FW")
        self.assertEqual(MaterialService.resolve_material_no_prefix("misc"), "ZX")
        self.assertEqual(MaterialService.resolve_material_no_prefix("packaging_material"), "BZ")

    def test_purchase_request_detail_service_preserves_new_categories(self):
        self.assertEqual(PurchaseRequestDetailService._normalize_material_category("mold"), "mold")
        self.assertEqual(PurchaseRequestDetailService._normalize_material_category("trial_material"), "trial_material")
        self.assertEqual(PurchaseRequestDetailService._normalize_material_category("包装物料"), "packaging_material")
        self.assertEqual(PurchaseRequestDetailService._normalize_procurement_strategy("service"), "service")


if __name__ == "__main__":
    unittest.main()
