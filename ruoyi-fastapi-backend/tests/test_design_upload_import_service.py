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

from module_admin.service.design_upload_import_service import DesignUploadImportService


class FakeDb:
    def __init__(self):
        self.added = []
        self.flush = AsyncMock()
        self.commit = AsyncMock()
        self.execute = AsyncMock()

    def add(self, obj):
        if getattr(obj, "id", None) is None and obj.__class__.__name__ == "PurchaseRequest":
            obj.id = 1001
        self.added.append(obj)


class DesignUploadImportServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_confirm_import_creates_purchase_request_and_details(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="M260013-P3--20260122料单.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060001"),
            ),
        ):
            result = await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=1,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[{
                    "item_code_full": "U1-01",
                    "item_name": "上托板",
                    "material_mark": "45#",
                    "spec_raw": "1400L*1450W*40T",
                    "qty": 1,
                    "unit": "件",
                    "material_type": "方料",
                    "brand": "国产",
                    "post_treatment": "否",
                    "weight": 637.42,
                    "remark": "",
                }],
                user_id=1,
                user_name="admin",
            )

        self.assertEqual(result["requestNo"], "PR202605060001")
        self.assertEqual(result["createdMode"], "new_request")
        self.assertEqual(session.status, "imported")
        self.assertEqual(len(db.added), 2)
        detail = db.added[1]
        self.assertEqual(detail.material_no, "U1-01")
        self.assertEqual(detail.material_name, "上托板")
        self.assertEqual(detail.specification, "1400L*1450W*40T")
        self.assertEqual(detail.material_category, "钢料")
        self.assertEqual(detail.material_mark, "45#")
        self.assertEqual(detail.material_type, "方料")
        self.assertEqual(detail.brand, "国产")
        self.assertEqual(detail.post_treatment, "否")
        self.assertEqual(detail.weight, 637.42)
        db.commit.assert_awaited_once()

    async def test_confirm_import_does_not_run_runtime_schema_patch(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="M260013-P3--20260122料单.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060002"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=2,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[{"item_name": "上托板", "spec_raw": "1400L*1450W*40T", "qty": 1}],
                user_id=1,
                user_name="admin",
            )

        db.execute.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
