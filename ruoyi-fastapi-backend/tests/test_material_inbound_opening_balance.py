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

from module_admin.service.material_inbound_service import MaterialInboundService


class _ScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value

    def scalar(self):
        return self._value

    def scalars(self):
        return types.SimpleNamespace(first=lambda: self._value)


class _FakeDb:
    def __init__(self, execute_results):
        self._execute_results = list(execute_results)
        self.added = []

    async def execute(self, *_args, **_kwargs):
        return self._execute_results.pop(0)

    def add(self, value):
        self.added.append(value)


class MaterialInboundOpeningBalanceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_ensure_opening_balance_batch_creates_initial_batch_for_legacy_stock(self):
        fake_db = _FakeDb(
            [
                _ScalarResult(None),
                _ScalarResult(0),
            ]
        )
        material = types.SimpleNamespace(
            stock_quantity=Decimal("10"),
            material_no="GL000001",
            material_name="下垫脚",
            material_category="steel_plate",
            ownership_mode="direct_assign",
            inventory_identity_key="45#|part|B2-02",
            specification="101 * 1650 * 261",
            unit="PCS",
            unit_price=None,
            supplier_id=None,
            supplier_name=None,
            mold_id=1,
            part_id=2,
        )

        with patch("module_admin.service.material_inbound_service.MaterialDao.get_by_id", AsyncMock(return_value=material)):
            await MaterialInboundService._ensure_opening_balance_batch(fake_db, 1001)

        self.assertEqual(len(fake_db.added), 1)
        batch = fake_db.added[0]
        self.assertEqual(batch.batch_no, "OPENING-1001")
        self.assertEqual(batch.remaining_quantity, Decimal("10"))
        self.assertEqual(batch.assignment_status, MaterialInboundService.ASSIGNMENT_STATUS_AUTO)

    async def test_ensure_opening_balance_batch_creates_gap_only_when_batches_already_exist(self):
        fake_db = _FakeDb(
            [
                _ScalarResult(None),
                _ScalarResult(Decimal("1")),
            ]
        )
        material = types.SimpleNamespace(
            stock_quantity=Decimal("10"),
            material_no="GL000001",
            material_name="下垫脚",
            material_category="steel_plate",
            ownership_mode="direct_assign",
            inventory_identity_key="45#|part|B2-02",
            specification="101 * 1650 * 261",
            unit="PCS",
            unit_price=None,
            supplier_id=None,
            supplier_name=None,
            mold_id=1,
            part_id=2,
        )

        with patch("module_admin.service.material_inbound_service.MaterialDao.get_by_id", AsyncMock(return_value=material)):
            await MaterialInboundService._ensure_opening_balance_batch(fake_db, 1001)

        self.assertEqual(len(fake_db.added), 1)
        batch = fake_db.added[0]
        self.assertEqual(batch.batch_no, "OPENING-1001")
        self.assertEqual(batch.remaining_quantity, Decimal("9"))
        self.assertEqual(batch.quantity, Decimal("9"))


if __name__ == "__main__":
    unittest.main()
