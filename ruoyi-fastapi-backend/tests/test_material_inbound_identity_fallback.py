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

message_center_stub = types.ModuleType("module_admin.service.message_center_service")
message_center_stub.MessageCenterService = types.SimpleNamespace(create_business_trace=AsyncMock())
sys.modules["module_admin.service.message_center_service"] = message_center_stub

schedule_event_stub = types.ModuleType("module_admin.service.schedule_trigger_event_service")
schedule_event_stub.ScheduleTriggerEventService = types.SimpleNamespace(create_event_services=AsyncMock())
sys.modules["module_admin.service.schedule_trigger_event_service"] = schedule_event_stub

from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel
from module_admin.service.material_inbound_service import MaterialInboundService


class MaterialInboundIdentityFallbackTestCase(unittest.IsolatedAsyncioTestCase):
    def test_build_detail_identity_payload_prefers_request_detail_fields(self):
        detail = SimpleNamespace(
            mold_no="M001",
            board_part_code="DIE-01",
            material_mark=None,
            material_no="Cr12MoV",
            material_name="Lower Plate",
            scope_type="part",
            shared_group_code=None,
            length=10,
            width=20,
            height=30,
            specification="10*20*30",
        )

        payload = MaterialInboundService.build_detail_identity_payload(detail)

        self.assertEqual(payload["material_token"], "Cr12MoV")
        self.assertTrue(payload["inventory_identity_key"].startswith("mold:M001|part:DIE-01|material:CR12MOV"))

    async def test_fill_requirement_snapshot_resolves_missing_material_id_by_identity(self):
        request_detail = SimpleNamespace(
            material_requirement_id=None,
            material_category="steel_plate",
            material_mark="Cr12MoV",
            scope_type="part",
            shared_group_code=None,
            board_part_code="DIE-01",
            board_part_name="Lower Plate",
            length=10,
            width=20,
            height=30,
            weight=1.5,
            inventory_identity_key=None,
        )
        order_detail = SimpleNamespace(request_detail_id=501)
        material = SimpleNamespace(id=99, material_no="GL000099")
        detail = MaterialInboundDetailModel(
            material_id=None,
            material_no="DIE-01",
            material_name="Lower Plate",
            specification="10*20*30",
            unit="PCS",
            mold_id=1,
            mold_no="M001",
            part_id=2,
            part_name="Lower Plate",
        )

        with (
            patch(
                "module_admin.service.material_inbound_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_id",
                AsyncMock(return_value=request_detail),
            ),
            patch(
                "module_admin.service.material_inbound_service.MaterialService.resolve_material_by_identity",
                AsyncMock(return_value=material),
            ) as resolve_mock,
        ):
            await MaterialInboundService._fill_requirement_snapshot(object(), detail, order_detail)

        self.assertEqual(detail.material_id, 99)
        self.assertEqual(detail.material_no, "GL000099")
        self.assertTrue(detail.inventory_identity_key.startswith("mold:M001|part:DIE-01|material:CR12MOV"))
        self.assertEqual(resolve_mock.await_args.kwargs["identity_key"], detail.inventory_identity_key)

    async def test_fill_requirement_snapshot_uses_resolved_material_ownership_snapshot(self):
        request_detail = SimpleNamespace(
            material_requirement_id=None,
            material_category=None,
            material_mark="Cr12MoV",
            scope_type="part",
            shared_group_code=None,
            board_part_code="DIE-01",
            board_part_name="Lower Plate",
            length=10,
            width=20,
            height=30,
            weight=1.5,
            inventory_identity_key=None,
        )
        order_detail = SimpleNamespace(request_detail_id=501)
        resolved_material = SimpleNamespace(
            id=99,
            material_no="GL000099",
            material_category="steel_plate",
            ownership_mode="allocate_after_inbound",
        )
        detail = MaterialInboundDetailModel(
            material_id=None,
            material_no="DIE-01",
            material_name="Lower Plate",
            specification="10*20*30",
            unit="PCS",
            mold_id=1,
            mold_no="M001",
            part_id=2,
            part_name="Lower Plate",
        )

        with (
            patch(
                "module_admin.service.material_inbound_service.PurchaseRequestDetailDao.get_purchase_request_detail_by_id",
                AsyncMock(return_value=request_detail),
            ),
            patch(
                "module_admin.service.material_inbound_service.MaterialService.resolve_material_by_identity",
                AsyncMock(return_value=resolved_material),
            ),
        ):
            await MaterialInboundService._fill_requirement_snapshot(object(), detail, order_detail)

        self.assertEqual(detail.material_id, 99)
        self.assertEqual(detail.material_category, "steel_plate")
        self.assertEqual(detail.ownership_mode_snapshot, "direct_assign")


if __name__ == "__main__":
    unittest.main()
