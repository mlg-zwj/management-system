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


class ExpiringPurchaseRequest:
    def __init__(self, **kwargs):
        object.__setattr__(self, "_data", dict(kwargs))
        object.__setattr__(self, "_expired", False)

    def expire(self):
        object.__setattr__(self, "_expired", True)

    def __getattr__(self, item):
        data = object.__getattribute__(self, "_data")
        if item not in data:
            raise AttributeError(item)
        if object.__getattribute__(self, "_expired"):
            raise AssertionError(f"expired attr accessed: {item}")
        return data[item]

    def __setattr__(self, key, value):
        object.__getattribute__(self, "_data")[key] = value

    @property
    def __class__(self):
        return type("PurchaseRequest", (), {})

    @property
    def id(self):
        data = object.__getattribute__(self, "_data")
        if object.__getattribute__(self, "_expired"):
            raise AssertionError("expired attr accessed: id")
        return data.get("id")


class ExpiringFakeDb(FakeDb):
    async def commit(self):
        for obj in self.added:
            if hasattr(obj, "expire"):
                obj.expire()
        await super().commit()

    async def flush(self):
        await super().flush()
        for obj in self.added:
            if hasattr(obj, "_data"):
                obj.id = 2001


class DesignChangeSubmitServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_change_submit_creates_change_type_purchase_request(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="M250230-P1-hardware.csv", status="parsed")

        with (
            patch.object(DesignChangeSubmitService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_change_submit_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060002"),
            ),
            patch(
                "module_admin.service.design_upload_import_service.MoldDao.get_mold_by_mold_no",
                AsyncMock(return_value=None),
            ),
        ):
            result = await DesignChangeSubmitService.submit_change_services(
                db=db,
                session_id=1,
                mold_code="M250230-P1",
                sheet_type="hardware",
                change_type="PROCESS_ABNORMAL",
                change_sub_type="machining",
                reason="need supplemental purchase",
                urgency="high",
                preview_rows=[{"materialName": "GuidePin", "specification": "20x120", "quantity": 2}],
                user_id=1,
                user_name="admin",
            )

        self.assertEqual(result["status"], "change_submitted")
        self.assertEqual(result["requestNo"], "PR202605060002")
        self.assertEqual(session.status, "change_submitted")
        self.assertEqual(len(db.added), 2)
        purchase_request = db.added[0]
        detail = db.added[1]
        self.assertEqual(purchase_request.request_type, 2)
        self.assertEqual(purchase_request.source_type, "hardware:change_submit")
        self.assertTrue(purchase_request.abnormal_flag)
        self.assertEqual(purchase_request.abnormal_reason, "PROCESS_ABNORMAL")
        self.assertIn("旁路补采", purchase_request.abnormal_note)
        self.assertEqual(detail.material_name, "GuidePin")
        self.assertEqual(detail.specification, "20x120")
        self.assertEqual(detail.quantity, 2)
        self.assertEqual(detail.mold_no, "M250230-P1")
        db.commit.assert_awaited_once()

    async def test_change_submit_stores_technical_requirements_on_purchase_request(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="M260013-P3-steel.xlsx", status="parsed")

        with (
            patch.object(DesignChangeSubmitService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_change_submit_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060005"),
            ),
            patch(
                "module_admin.service.design_upload_import_service.MoldDao.get_mold_by_mold_no",
                AsyncMock(return_value=None),
            ),
        ):
            await DesignChangeSubmitService.submit_change_services(
                db=db,
                session_id=2,
                mold_code="M260013-P3",
                sheet_type="steel",
                change_type="PROCESS_ABNORMAL",
                change_sub_type="machining",
                reason="need change",
                urgency="high",
                preview_rows=[{
                    "item_name": "Upper Plate",
                    "spec_raw": "1400L*1450W*40T",
                    "qty": 1,
                    "tech_requirements": {
                        "requirements": ["flatness <= 0.2"],
                        "tolerance_table": [{"seq": 1, "spec": "500-", "length_tol": "+0.3/+0.6"}],
                    },
                }],
                user_id=1,
                user_name="admin",
            )

        purchase_request = db.added[0]
        detail = db.added[1]
        self.assertEqual(purchase_request.tech_requirements["requirements"][0], "flatness <= 0.2")
        self.assertIsNone(detail.remark)

    async def test_change_submit_reads_request_id_before_commit_expiration(self):
        db = ExpiringFakeDb()
        session = SimpleNamespace(file_name="M260013-P3-steel.xlsx", status="parsed")

        with (
            patch.object(DesignChangeSubmitService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_change_submit_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060007"),
            ),
            patch(
                "module_admin.service.design_upload_import_service.MoldDao.get_mold_by_mold_no",
                AsyncMock(return_value=None),
            ),
            patch("module_admin.service.design_change_submit_service.PurchaseRequest", ExpiringPurchaseRequest),
        ):
            result = await DesignChangeSubmitService.submit_change_services(
                db=db,
                session_id=3,
                mold_code="M260013-P3",
                sheet_type="steel",
                change_type="PROCESS_ABNORMAL",
                change_sub_type="machining",
                reason="need change",
                urgency="high",
                preview_rows=[{"item_name": "Upper Plate", "spec_raw": "1400L*1450W*40T", "qty": 1}],
                user_id=1,
                user_name="admin",
            )

        self.assertEqual(result["requestId"], 2001)


if __name__ == "__main__":
    unittest.main()
