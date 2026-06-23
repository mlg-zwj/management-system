import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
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

common_util_stub = types.ModuleType("utils.common_util")
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules["utils.common_util"] = common_util_stub

from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService


class _FakeScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _FakeDbResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return _FakeScalarResult(self._rows)


class PurchaseGroupSupplierCandidateServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_build_payloads_uses_category_config_as_primary_source(self):
        group = {
            "id": 98,
            "request_id": 78,
            "group_uid": "MS-78-98",
            "biz_type": "steel_plate",
            "category_name": "mold-base",
        }
        details = [
            {"request_detail_id": 1044, "material_id": None, "material_name": "upper plate"},
            {"request_detail_id": 1045, "material_id": None, "material_name": "foot"},
        ]
        config_rows = [
            SimpleNamespace(supplier_id=920208, supplier_name="Kebo", enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=920209, supplier_name="Hongxingtai", enabled=1, priority_no=2),
        ]
        partners = [
            SimpleNamespace(id=920208, partner_name="Kebo", status="active", is_deleted=0, partner_type=2),
            SimpleNamespace(id=920209, partner_name="Hongxingtai", status="active", is_deleted=0, partner_type=2),
        ]

        with (
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.SupplierSplitCategoryConfigDao.list_by_category",
                AsyncMock(return_value=config_rows),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_partners_by_ids",
                AsyncMock(return_value=partners),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.MaterialSupplierDao.get_active_by_material_id",
                AsyncMock(return_value=[]),
            ),
        ):
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                SimpleNamespace(),
                group=group,
                details=details,
                operator_id=1,
            )

        self.assertEqual([item["partner_id"] for item in payloads], [920208, 920209])
        self.assertEqual(payloads[0]["source_type"], "category_config")
        self.assertEqual(payloads[0]["ranking_reason"], "category_config")
        self.assertEqual(payloads[0]["metadata"]["supplierPriorityNo"], 1)
        self.assertEqual(payloads[0]["metadata"]["detailIds"], [1044, 1045])

    async def test_build_payloads_resolves_category_config_user_id_to_bound_partner(self):
        group = {
            "id": 98,
            "request_id": 78,
            "group_uid": "MS-78-98",
            "biz_type": "steel_plate",
            "category_name": "mold-base",
        }
        details = [{"request_detail_id": 1044, "material_id": None, "material_name": "upper plate"}]
        config_rows = [
            SimpleNamespace(supplier_id=920208, supplier_name="Kebo user", enabled=1, priority_no=1),
        ]
        user_rows = [
            SimpleNamespace(user_id=920208, partner_id=208, partner_name="Kebo from user"),
        ]
        partner = SimpleNamespace(id=208, partner_name="Kebo partner", status="active", is_deleted=0, partner_type=2)
        db = SimpleNamespace(execute=AsyncMock(return_value=_FakeDbResult(user_rows)))

        with (
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.SupplierSplitCategoryConfigDao.list_by_category",
                AsyncMock(return_value=config_rows),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_partners_by_ids",
                AsyncMock(side_effect=[[], [partner]]),
            ),
        ):
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                db,
                group=group,
                details=details,
                operator_id=1,
            )

        self.assertEqual([item["partner_id"] for item in payloads], [208])
        self.assertEqual(payloads[0]["partner_name"], "Kebo partner")
        self.assertEqual(payloads[0]["source_type"], "category_config")

    async def test_build_payloads_skips_category_config_with_missing_partner(self):
        group = {
            "id": 98,
            "request_id": 78,
            "group_uid": "MS-78-98",
            "biz_type": "steel_plate",
            "category_name": "mold-base",
        }
        details = [{"request_detail_id": 1044, "material_id": None, "material_name": "upper plate"}]
        config_rows = [
            SimpleNamespace(supplier_id=920208, supplier_name="Kebo", enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=999999, supplier_name="Deleted supplier", enabled=1, priority_no=2),
        ]
        partners = [
            SimpleNamespace(id=920208, partner_name="Kebo", status="active", is_deleted=0, partner_type=2),
        ]

        with (
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.SupplierSplitCategoryConfigDao.list_by_category",
                AsyncMock(return_value=config_rows),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_partners_by_ids",
                AsyncMock(return_value=partners),
            ),
        ):
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                SimpleNamespace(),
                group=group,
                details=details,
                operator_id=1,
            )

        self.assertEqual([item["partner_id"] for item in payloads], [920208])

    async def test_build_payloads_falls_back_to_active_category_suppliers(self):
        group = {"id": 99, "request_id": 78, "group_uid": "MS-78-99", "biz_type": "steel_plate", "category_name": "parts"}
        details = [{"request_detail_id": 1074, "material_id": None, "material_name": "die"}]
        partners = [
            SimpleNamespace(id=920207, partner_name="Hanyue", status="active", is_deleted=0, partner_type=2, category_name="钢料"),
            SimpleNamespace(id=920208, partner_name="Kebo", status="active", is_deleted=0, partner_type=2, category_name="钢料"),
        ]

        with (
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.SupplierSplitCategoryConfigDao.list_by_category",
                AsyncMock(return_value=[]),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.MaterialSupplierDao.get_active_by_material_id",
                AsyncMock(return_value=[]),
            ),
            patch(
                "module_admin.service.purchase_group_supplier_candidate_service.PartnerDao.list_procure_suppliers_by_category",
                AsyncMock(return_value=partners),
            ),
        ):
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                SimpleNamespace(),
                group=group,
                details=details,
                operator_id=2,
            )

        self.assertEqual([item["partner_id"] for item in payloads], [920207, 920208])
        self.assertEqual(payloads[0]["source_type"], "supplier_master")


if __name__ == "__main__":
    unittest.main()
