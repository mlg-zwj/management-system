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

message_center_service_stub = types.ModuleType("module_admin.service.message_center_service")
message_center_service_stub.MessageCenterService = types.SimpleNamespace(create_business_trace=AsyncMock())
sys.modules["module_admin.service.message_center_service"] = message_center_service_stub

purchase_request_detail_service_stub = types.ModuleType("module_admin.service.purchase_request_detail_service")
purchase_request_detail_service_stub.PurchaseRequestDetailService = types.SimpleNamespace(
    _normalize_material_category=lambda value: value,
    _normalize_procurement_strategy=lambda value: value,
)
sys.modules["module_admin.service.purchase_request_detail_service"] = purchase_request_detail_service_stub

from module_admin.service.design_change_submit_service import DesignChangeSubmitService


class FakeDb:
    def __init__(self):
        self.added = []
        self.flush = AsyncMock()
        self.commit = AsyncMock()
        self.execute = AsyncMock()

    def add(self, obj):
        if getattr(obj, "id", None) is None and obj.__class__.__name__ == "PurchaseRequest":
            obj.id = 2001
        self.added.append(obj)


class DesignChangeSubmitServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_change_submit_creates_change_type_purchase_request(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="M250230-P1-五金清单.csv", status="parsed")

        with (
            patch.object(DesignChangeSubmitService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_change_submit_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060002"),
            ),
        ):
            result = await DesignChangeSubmitService.submit_change_services(
                db=db,
                session_id=1,
                mold_code="M250230-P1",
                sheet_type="hardware",
                change_type="PROCESS_ABNORMAL",
                change_sub_type="machining",
                reason="加工过程中发现设计干涉，需要补采购",
                urgency="加急",
                preview_rows=[{"materialName": "导柱", "specification": "20x120", "quantity": 2}],
                user_id=1,
                user_name="admin",
            )

        self.assertEqual(result["status"], "change_submitted")
        self.assertEqual(result["requestNo"], "PR202605060002")
        self.assertEqual(session.status, "change_submitted")
        self.assertEqual(len(db.added), 2)
        db.commit.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
