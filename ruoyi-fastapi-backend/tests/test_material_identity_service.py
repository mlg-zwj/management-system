import sys
import types
import unittest
from decimal import Decimal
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

from module_admin.service.material_service import MaterialService


class FakeMaterial:
    def __init__(self, material_id):
        self.id = material_id
        self.material_no = f"GL{material_id:06d}"
        self.material_name = "45#"
        self.inventory_identity_key = None
        self.specification = "1330 * 1130 * 76"


class FakeMold:
    def __init__(self, mold_id, mold_no="M250238-P4"):
        self.id = mold_id
        self.mold_no = mold_no


class FakePart:
    def __init__(self, part_id, part_no="LP-01"):
        self.id = part_id
        self.part_no = part_no


class MaterialIdentityServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_normalize_ownership_mode_forces_steel_to_direct_assign(self):
        self.assertEqual(
            MaterialService.normalize_ownership_mode(
                "allocate_after_inbound",
                material_category="steel_plate",
            ),
            "direct_assign",
        )

    def test_build_inventory_identity_key_normalizes_mold_part_material_and_size(self):
        key = MaterialService.build_inventory_identity_key(
            mold_no=" abc-001 ",
            board_part_code=" die-01 ",
            material_token=" cr12mov ",
            scope_type=" part ",
            shared_group_code="",
            length=Decimal("10.000"),
            width=Decimal("20.500"),
            height=Decimal("30.0"),
            specification=" 10*20.5*30 ",
        )

        self.assertEqual(
            key,
            "mold:ABC-001|part:DIE-01|material:CR12MOV|scope:PART|group:-|size:10x20.5x30|spec:10*20.5*30",
        )

    def test_build_inventory_identity_key_uses_dash_for_missing_optional_values(self):
        key = MaterialService.build_inventory_identity_key(
            mold_no="M001",
            board_part_code="P001",
            material_token="SKD11",
            scope_type=None,
            shared_group_code=None,
            length=None,
            width=None,
            height=None,
            specification=None,
        )

        self.assertEqual(key, "mold:M001|part:P001|material:SKD11|scope:-|group:-|size:-x-x-|spec:-")

    def test_resolve_material_token_from_identity_supports_legacy_and_current_keys(self):
        self.assertEqual(
            MaterialService.resolve_material_token_from_identity(
                "45#|part|-|B2-02|101|1650|261|mold:921367|part:923421"
            ),
            "45#",
        )
        self.assertEqual(
            MaterialService.resolve_material_token_from_identity(
                "mold:M250238-P4|part:B2-02|material:45#|scope:PART|group:-|size:-x-x-|spec:1650L*261W*101T|mold:921367|part:923421"
            ),
            "45#",
        )

    async def test_resolve_material_by_identity_reuses_existing(self):
        db = object()
        existing = FakeMaterial(88)

        with (
            patch(
                "module_admin.service.material_service.MaterialDao.get_by_inventory_identity_key",
                AsyncMock(return_value=existing),
            ) as lookup_mock,
        ):
            result = await MaterialService.resolve_material_by_identity(
                db,
                identity_key="identity-1",
                material_name="Cr12MoV",
                material_category="steel_plate",
                material_type="custom",
                ownership_mode="direct_assign",
                specification="10*20*30",
                unit="件",
                mold_id=1,
                part_id=2,
                created_by=100,
            )

        lookup_mock.assert_awaited_once_with(db, "identity-1")
        self.assertIs(result, existing)

    async def test_resolve_material_by_identity_creates_when_missing(self):
        created_payload = {}

        async def fake_add(db, model):
            created_payload.update(model.model_dump())
            return FakeMaterial(99)

        with (
            patch(
                "module_admin.service.material_service.MaterialDao.get_by_inventory_identity_key",
                AsyncMock(return_value=None),
            ),
            patch("module_admin.service.material_service.MaterialDao.add", fake_add),
            patch(
                "module_admin.service.material_service.MaterialService.generate_material_no",
                AsyncMock(return_value="GL000099"),
            ),
        ):
            result = await MaterialService.resolve_material_by_identity(
                object(),
                identity_key="identity-2",
                material_name="SKD11",
                material_category="steel_plate",
                material_type="custom",
                ownership_mode="direct_assign",
                specification="20*30*40",
                unit="件",
                mold_id=10,
                part_id=20,
                created_by=7,
            )

        self.assertEqual(result.id, 99)
        self.assertEqual(created_payload["inventory_identity_key"], "identity-2")
        self.assertEqual(created_payload["material_no"], "GL000099")
        self.assertEqual(created_payload["mold_id"], 10)
        self.assertEqual(created_payload["part_id"], 20)

    async def test_resolve_material_by_identity_reuses_existing_by_mold_and_part_no(self):
        db = object()
        existing = FakeMaterial(78)
        existing.inventory_identity_key = "45#|part|-|LP-01|1330|1130|76|mold:921259|part:922908"

        with (
            patch(
                "module_admin.service.material_service.MoldDao.get_mold_by_mold_no",
                AsyncMock(return_value=FakeMold(921259)),
            ) as mold_lookup_mock,
            patch(
                "module_admin.service.material_service.PartDao.get_part_by_mold_and_part_no",
                AsyncMock(return_value=FakePart(922908)),
            ) as part_lookup_mock,
            patch(
                "module_admin.service.material_service.MaterialDao.get_by_inventory_identity_key",
                AsyncMock(return_value=None),
            ) as identity_lookup_mock,
            patch(
                "module_admin.service.material_service.MaterialDao.list_by_mold_part",
                AsyncMock(return_value=[existing]),
            ) as list_by_binding_mock,
            patch(
                "module_admin.service.material_service.MaterialDao.add",
                AsyncMock(return_value=FakeMaterial(99)),
            ) as add_mock,
            patch(
                "module_admin.service.material_service.MaterialService.generate_material_no",
                AsyncMock(return_value="GL000099"),
            ),
        ):
            result = await MaterialService.resolve_material_by_identity(
                db,
                identity_key="mold:M250238-P4|part:LP-01|material:45#|scope:PART|group:-|size:1330x1130x76|spec:1330L*1130W*76T",
                material_name="45#",
                material_category="steel_plate",
                material_type="custom",
                ownership_mode="direct_assign",
                specification="1330L*1130W*76T",
                unit="件",
                mold_id=None,
                part_id=None,
                created_by=7,
            )

        mold_lookup_mock.assert_awaited_once_with(db, "M250238-P4")
        part_lookup_mock.assert_awaited_once_with(db, 921259, "LP-01")
        list_by_binding_mock.assert_awaited_once_with(db, 921259, 922908)
        identity_lookup_mock.assert_not_awaited()
        add_mock.assert_not_awaited()
        self.assertIs(result, existing)

    async def test_requirement_material_reuse_matches_legacy_material_by_identity(self):
        from module_admin.service.material_requirement_service import MaterialRequirementService

        db = object()
        existing = FakeMaterial(78)
        existing.inventory_identity_key = "45#|part|-|B2-02|101|1650|261|mold:921367|part:923421"
        existing.material_name = "45#"
        existing.specification = "101 * 1650 * 261"

        with (
            patch(
                "module_admin.service.material_requirement_service.MaterialDao.list_by_mold_part",
                AsyncMock(return_value=[existing]),
            ) as list_by_binding_mock,
            patch(
                "module_admin.service.material_requirement_service.MaterialDao.get_by_id",
                AsyncMock(),
            ) as get_by_id_mock,
            patch(
                "module_admin.service.material_requirement_service.MaterialDao.add",
                AsyncMock(return_value=FakeMaterial(99)),
            ) as add_mock,
        ):
            result = await MaterialRequirementService._ensure_material_master_for_requirement(
                db,
                mold_id=921367,
                part_id=923421,
                material_name="下垫脚",
                material_category="steel_plate",
                inventory_identity_key="45#|part|-|B2-02|101|1650|261",
                length=Decimal("101"),
                width=Decimal("1650"),
                height=Decimal("261"),
                unit="PCS",
                created_by=7,
                remark=None,
            )

        list_by_binding_mock.assert_awaited_once_with(db, 921367, 923421)
        get_by_id_mock.assert_not_awaited()
        add_mock.assert_not_awaited()
        self.assertIs(result, existing)
