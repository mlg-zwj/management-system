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

common_util_stub = types.ModuleType("utils.common_util")
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
sys.modules["utils.common_util"] = common_util_stub

from module_admin.entity.vo.design_density_vo import DesignDensitySaveModel
from module_admin.service.design_density_service import DesignDensityService


class FakeDensityRow:
    def __init__(self, density_id: int, material_mark: str, density: Decimal):
        self.id = density_id
        self.material_mark = material_mark
        self.density = density


class FakeDensityDb:
    def __init__(self, existing=None):
        self.rows = []
        self.added = []
        self.commit_count = 0
        for index, item in enumerate(existing or [], start=1):
            material_mark, density = item
            self.rows.append(FakeDensityRow(index, material_mark, Decimal(str(density))))

    async def commit(self):
        self.commit_count += 1


class DesignDensityServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_normalize_material_mark_matches_case_and_spaces(self):
        self.assertEqual(DesignDensityService.normalize_material_mark(" skh-51 "), "SKH-51")
        self.assertEqual(DesignDensityService.normalize_material_mark("ＳＫＨ－５１"), "SKH-51")

    def test_validate_density_rejects_zero(self):
        with self.assertRaises(Exception) as context:
            DesignDensityService.validate_density_value(0)
        self.assertIn("density must be greater than 0", str(context.exception))

    async def test_add_rejects_normalized_duplicate(self):
        db = FakeDensityDb(existing=[("SKH-51", 8.25)])

        with self.assertRaises(Exception) as context:
            await DesignDensityService.add_services(
                db,
                DesignDensitySaveModel(material_mark=" skh-51 ", density=Decimal("8.25")),
                user_id=1,
            )

        self.assertIn("material mark already exists", str(context.exception))

    async def test_add_stores_material_mark_uppercase(self):
        db = FakeDensityDb()

        result = await DesignDensityService.add_services(
            db,
            DesignDensitySaveModel(material_mark=" cr12mov ", density=Decimal("7.85")),
            user_id=1,
        )

        self.assertEqual(result.material_mark, "CR12MOV")
        self.assertEqual(db.rows[0].material_mark, "CR12MOV")

    async def test_edit_stores_material_mark_uppercase(self):
        db = FakeDensityDb(existing=[("P20", 7.8)])

        await DesignDensityService.edit_services(
            db,
            1,
            DesignDensitySaveModel(material_mark=" skh-51 ", density=Decimal("8.25")),
            user_id=1,
        )

        self.assertEqual(db.rows[0].material_mark, "SKH-51")


if __name__ == "__main__":
    unittest.main()
