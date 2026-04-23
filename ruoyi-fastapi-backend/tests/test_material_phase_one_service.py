import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path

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

config_env_stub = types.ModuleType("config.env")
config_env_stub.DataBaseConfig = types.SimpleNamespace(db_type="postgresql")
config_env_stub.CachePathConfig = types.SimpleNamespace()
config_env_stub.ExternalHoursDbConfig = types.SimpleNamespace(
    remote_pg_host="",
    remote_pg_port=5432,
    remote_pg_db="",
    remote_pg_user="",
    remote_pg_password="",
)
sys.modules["config.env"] = config_env_stub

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

from module_admin.entity.vo.material_vo import MaterialModel
from module_admin.service.material_requirement_service import MaterialRequirementService
from module_admin.service.material_service import MaterialService


class MaterialPhaseOneServiceTestCase(unittest.TestCase):
    def test_normalize_model_defaults_for_steel_material(self):
        model = MaterialModel(material_no="MAT-718H", material_name="718H", material_category="steel_plate")

        normalized = MaterialService.normalize_model(model)

        self.assertEqual(normalized.material_category, MaterialService.MATERIAL_CATEGORY_STEEL)
        self.assertEqual(normalized.material_type, MaterialService.MATERIAL_TYPE_CUSTOM)
        self.assertEqual(normalized.inventory_mode, MaterialService.INVENTORY_MODE_BY_INSTANCE)
        self.assertEqual(normalized.dimension_control_mode, MaterialService.DIMENSION_CONTROL_SIZE_WEIGHT)
        self.assertEqual(normalized.is_standard, 0)
        self.assertEqual(normalized.category, "\u94a2\u6599")

    def test_normalize_model_defaults_for_hardware_material(self):
        model = MaterialModel(material_no="MAT-M8", material_name="M8螺丝", material_category="hardware_standard")

        normalized = MaterialService.normalize_model(model)

        self.assertEqual(normalized.material_type, MaterialService.MATERIAL_TYPE_STANDARD)
        self.assertEqual(normalized.inventory_mode, MaterialService.INVENTORY_MODE_BY_MATERIAL)
        self.assertEqual(normalized.dimension_control_mode, MaterialService.DIMENSION_CONTROL_NONE)
        self.assertEqual(normalized.is_standard, 1)
        self.assertEqual(normalized.category, "\u4e94\u91d1")

    def test_build_requirement_snapshot_generates_inventory_identity_key(self):
        snapshot = MaterialRequirementService._build_requirement_snapshot(
            material_name="718H",
            scope_type="shared_group",
            shared_group_code="G-01",
            board_part_code="BOARD-01",
            length=Decimal("100"),
            width=Decimal("50.500"),
            height=Decimal("20"),
        )

        self.assertEqual(snapshot["material_category"], MaterialService.MATERIAL_CATEGORY_STEEL)
        self.assertEqual(snapshot["unit"], "PCS")
        self.assertEqual(snapshot["board_type_label"], "\u5171\u6599\u677f")
        self.assertEqual(
            snapshot["inventory_identity_key"],
            "718H|shared_group|G-01|BOARD-01|100|50.5|20",
        )


if __name__ == "__main__":
    unittest.main()
