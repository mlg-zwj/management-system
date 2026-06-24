import sys
import types
import unittest
from datetime import datetime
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

material_supplier_service_stub = types.ModuleType("module_admin.service.material_supplier_service")
material_supplier_service_stub.MaterialSupplierService = types.SimpleNamespace(
    add_services=AsyncMock(),
    edit_services=AsyncMock(),
    get_options_by_material_services=AsyncMock(return_value=[]),
)
sys.modules["module_admin.service.material_supplier_service"] = material_supplier_service_stub


def _normalize_material_category(value):
    mapping = {
        "钢料": "steel_plate",
        "五金": "hardware_standard",
        "其他": "auxiliary",
        "steel": "steel_plate",
        "hardware": "hardware_standard",
    }
    return mapping.get(value, value)


def _normalize_procurement_strategy(value):
    return _normalize_material_category(value)


purchase_request_detail_service_stub = types.ModuleType("module_admin.service.purchase_request_detail_service")
purchase_request_detail_service_stub.PurchaseRequestDetailService = types.SimpleNamespace(
    _normalize_material_category=_normalize_material_category,
    _normalize_procurement_strategy=_normalize_procurement_strategy,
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
        if getattr(obj, "id", None) is None and obj.__class__.__name__ == "DesignOrderDraft":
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
                obj.id = 1001


class DesignUploadImportServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.material_resolver_patch = patch(
            "module_admin.service.design_upload_import_service.MaterialService.resolve_material_by_identity",
            AsyncMock(return_value=SimpleNamespace(id=None, material_no=None)),
        )
        self.material_resolver_mock = self.material_resolver_patch.start()
        self.mold_lookup_patch = patch(
            "module_admin.service.design_upload_import_service.MoldDao.get_mold_by_mold_no",
            AsyncMock(return_value=None),
        )
        self.mold_lookup_mock = self.mold_lookup_patch.start()
        self.part_lookup_patch = patch(
            "module_admin.service.design_upload_import_service.PartDao.get_part_by_mold_and_part_no",
            AsyncMock(return_value=None),
        )
        self.part_lookup_mock = self.part_lookup_patch.start()
        self.workflow_patch = patch(
            "module_admin.service.design_upload_import_service.WorkflowService.start_process_services",
            AsyncMock(return_value=SimpleNamespace(id=6601, current_node_name="design_review")),
        )
        self.start_design_workflow_mock = self.workflow_patch.start()

    async def asyncTearDown(self):
        self.workflow_patch.stop()
        self.part_lookup_patch.stop()
        self.mold_lookup_patch.stop()
        self.material_resolver_patch.stop()

    def test_purchase_request_has_design_order_type_field(self):
        from module_admin.entity.do.purchase_request_do import PurchaseRequest

        columns = PurchaseRequest.__table__.columns.keys()
        self.assertIn("design_order_type", columns)

    def test_build_detail_remark_keeps_drawing_preview_fields(self):
        remark = DesignUploadImportService._build_detail_remark(
            {
                "drawing_flag": "有图",
                "drawing_preview_url": "/design/upload/standard-drawing-preview?fileName=A01.png",
                "drawing_download_url": "/design/upload/standard-drawing-download?fileName=A01.png",
                "drawing_file_name": "A01.png",
                "remark": "加急",
            }
        )

        self.assertEqual(
            remark,
            "图纸:有图 | 图纸预览:/design/upload/standard-drawing-preview?fileName=A01.png | "
            "图纸下载:/design/upload/standard-drawing-download?fileName=A01.png | 图纸文件:A01.png | 加急",
        )

    def test_resolve_design_approval_process_code_routes_new_model_and_repair(self):
        self.assertEqual(
            DesignUploadImportService._resolve_design_approval_process_code("new_model"),
            "design_new_model_approval",
        )
        self.assertEqual(
            DesignUploadImportService._resolve_design_approval_process_code("repair_other"),
            "design_modify_model_approval",
        )

    def test_purchase_request_detail_has_steel_process_fields(self):
        from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail

        columns = PurchaseRequestDetail.__table__.columns.keys()
        self.assertIn("milling_surface", columns)
        self.assertIn("grinding", columns)
        self.assertIn("chamfer_c", columns)
        self.assertIn("angle_degree", columns)
        self.assertIn("deep_cooling", columns)

    def test_design_import_material_identity_uses_item_code_as_board_part_code(self):
        row = {
            "item_code_full": "DIE-01",
            "item_name": "Lower Plate",
            "material_mark": "Cr12MoV",
            "spec_raw": "10L*20W*30T",
            "qty": 1,
            "unit": "件",
        }

        identity = DesignUploadImportService.build_import_material_identity(
            mold_code="MOLD-001",
            sheet_type="steel",
            row=row,
        )

        self.assertEqual(identity["board_part_code"], "DIE-01")
        self.assertEqual(identity["material_token"], "Cr12MoV")
        self.assertTrue(identity["inventory_identity_key"].startswith("mold:MOLD-001|part:DIE-01|material:CR12MOV"))

    async def test_confirm_import_creates_purchase_request_and_returns_request_no(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060001"),
            ),
        ):
            result = await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=12,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[
                    {
                        "item_code_full": "U1-01",
                        "item_name": "Upper Plate",
                        "material_mark": "45#",
                        "spec_raw": "1400L*1450W*40T",
                        "qty": 1,
                        "unit": "pcs",
                        "weight": 637.42,
                    }
                ],
                user_id=1,
                user_name="admin",
                expected_date="2026-06-05",
            )

        self.assertEqual(result["requestId"], 1001)
        self.assertEqual(result["requestNo"], "PR202605060001")
        self.assertEqual(result["createdMode"], "new_request")
        self.assertNotIn("draftNo", result)
        self.assertEqual(len(db.added), 2)
        request = db.added[0]
        detail = db.added[1]
        self.assertEqual(request.__class__.__name__, "PurchaseRequest")
        self.assertEqual(request.request_no, "PR202605060001")
        self.assertEqual(request.approval_status, "design_pending")
        self.assertEqual(request.workflow_instance_id, 6601)
        self.assertEqual(request.current_stage_code, "approval_confirm")
        self.assertEqual(request.expected_date.strftime("%Y-%m-%d"), "2026-06-05")
        self.assertEqual(detail.request_id, 1001)
        self.assertEqual(detail.request_no, "PR202605060001")
        self.assertEqual(detail.material_no, "U1-01")
        self.assertEqual(session.status, "imported")
        self.start_design_workflow_mock.assert_awaited()
        db.commit.assert_awaited_once()

    @unittest.skip("two-stage flow stores upload data as a design draft; details are created after design approval")
    async def test_confirm_import_does_not_create_material_master_rows(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060012"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=12,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[
                    {
                        "item_code_full": "U1-01",
                        "item_name": "Upper Plate",
                        "material_mark": "45#",
                        "spec_raw": "1400L*1450W*40T",
                        "qty": 1,
                        "unit": "pcs",
                        "weight": 637.42,
                    }
                ],
                user_id=1,
                user_name="admin",
            )

        detail = db.added[1]
        self.material_resolver_mock.assert_not_awaited()
        self.assertIsNone(detail.material_id)
        self.assertEqual(detail.board_part_code, "U1-01")
        self.assertEqual(detail.board_part_name, "Upper Plate")
        self.assertEqual(detail.material_no, "U1-01")
        self.assertEqual(detail.material_name, "Upper Plate")

    @unittest.skip("two-stage flow stores upload data as a design draft; details are created after design approval")
    async def test_confirm_import_binds_request_detail_to_mold_and_part(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")
        self.mold_lookup_mock.return_value = SimpleNamespace(id=921367)
        self.part_lookup_mock.return_value = SimpleNamespace(id=923455)

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605270001"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=27,
                mold_code="M250238-P4",
                sheet_type="steel",
                preview_rows=[
                    {
                        "item_code_full": "U2-01",
                        "item_name": "Upper Spacer",
                        "material_mark": "45#",
                        "spec_raw": "1130L*280.998W*50T",
                        "qty": 1,
                        "unit": "pcs",
                        "weight": 124.4,
                    }
                ],
                user_id=1,
                user_name="admin",
            )

        detail = db.added[1]
        self.mold_lookup_mock.assert_awaited_once_with(db, "M250238-P4")
        self.part_lookup_mock.assert_awaited_once_with(db, 921367, "U2-01")
        self.material_resolver_mock.assert_not_awaited()
        self.assertIsNone(detail.material_id)
        self.assertEqual(detail.mold_id, 921367)
        self.assertEqual(detail.part_id, 923455)

    @unittest.skip("two-stage flow stores upload data as a design draft; details are created after design approval")
    async def test_confirm_import_normalizes_steel_material_category_and_strategy_codes(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="steel.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060010"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=10,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[{"item_name": "Upper Plate", "spec_raw": "1400L*1450W*40T", "qty": 1}],
                user_id=1,
                user_name="admin",
            )

        detail = db.added[1]
        self.assertEqual(detail.material_category, "steel_plate")
        self.assertEqual(detail.procurement_strategy, "steel_plate")

    @unittest.skip("two-stage flow stores upload data as a design draft; details are created after design approval")
    async def test_confirm_import_normalizes_hardware_material_category_and_strategy_codes(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060011"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=11,
                mold_code="M250230-P1",
                sheet_type="hardware",
                preview_rows=[{"item_code_full": "GP-20-120", "item_name": "GuidePin", "spec_raw": "20x120", "qty": 2}],
                user_id=1,
                user_name="admin",
            )

        detail = db.added[1]
        self.assertEqual(detail.material_category, "hardware_standard")
        self.assertEqual(detail.procurement_strategy, "hardware_standard")

    @unittest.skip("two-stage flow stores upload data as a design draft; details are created after design approval")
    async def test_confirm_import_creates_purchase_request_and_details(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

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
                preview_rows=[
                    {
                        "item_code_full": "U1-01",
                        "item_name": "Upper Plate",
                        "material_mark": "45#",
                        "spec_raw": "1400L*1450W*40T",
                        "qty": 1,
                        "unit": "pcs",
                        "material_type": "bar",
                        "brand": "domestic",
                        "post_treatment": "no",
                        "weight": 637.42,
                        "remark": "",
                    }
                ],
                user_id=1,
                user_name="admin",
                design_order_type="new_model",
                urgency_level="normal",
            )

        self.assertEqual(result["requestNo"], "PR202605060001")
        self.assertEqual(result["createdMode"], "new_request")
        self.assertEqual(session.status, "imported")
        self.assertEqual(len(db.added), 2)
        detail = db.added[1]
        self.assertEqual(detail.material_no, "U1-01")
        self.assertEqual(detail.material_name, "Upper Plate")
        self.assertEqual(detail.specification, "1400L*1450W*40T")
        self.assertEqual(detail.material_category, "steel_plate")
        self.assertEqual(detail.procurement_strategy, "steel_plate")
        self.assertEqual(detail.material_mark, "45#")
        self.assertEqual(detail.material_type, "bar")
        self.assertEqual(detail.brand, "domestic")
        self.assertEqual(detail.post_treatment, "no")
        self.assertEqual(detail.weight, 637.42)
        self.assertEqual(db.added[0].design_order_type, "new_model")
        self.assertEqual(db.added[0].urgency_level, "normal")
        db.commit.assert_awaited_once()

    @unittest.skip("two-stage flow stores upload data as a design draft; purchase request is created after design approval")
    async def test_confirm_import_keeps_legacy_process_abnormal_reason_under_repair_other(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605260001"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=26,
                mold_code="M250238-P4",
                sheet_type="hardware",
                preview_rows=[{"item_code_full": "GP-20-120", "item_name": "GuidePin", "spec_raw": "20x120", "qty": 2}],
                user_id=1,
                user_name="admin",
                design_order_type="process_abnormal",
                design_order_sub_type="machining",
                urgency_level="normal",
            )

        purchase_request = db.added[0]
        self.assertEqual(purchase_request.design_order_type, "repair_other")
        self.assertEqual(purchase_request.change_reason_type, "PROCESS_ABNORMAL")
        self.assertEqual(purchase_request.change_reason_sub_type, "machining")

    @unittest.skip("two-stage flow stores upload data as a design draft; purchase request is created after design approval")
    async def test_confirm_import_normalizes_hardware_legacy_order_type_to_repair_other(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605300001"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=30,
                mold_code="M250238-P4",
                sheet_type="hardware",
                preview_rows=[{"item_code_full": "GP-20-120", "item_name": "GuidePin", "spec_raw": "20x120", "qty": 2}],
                user_id=1,
                user_name="admin",
                design_order_type="customer_change",
                urgency_level="normal",
            )

        purchase_request = db.added[0]
        self.assertEqual(purchase_request.design_order_type, "repair_other")
        self.assertIsNone(purchase_request.change_reason_type)

    @unittest.skip("two-stage flow stores upload data as a design draft; details are created after design approval")
    async def test_confirm_import_cleans_material_mark_to_uppercase(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060013"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=13,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[
                    {
                        "item_code_full": "UB-03",
                        "item_name": "Upper Plate",
                        "material_mark": " Cr12MoV ",
                        "spec_raw": "110L*65W*20T",
                        "qty": 1,
                        "unit": "pcs",
                        "weight": 1.1,
                    }
                ],
                user_id=1,
                user_name="admin",
            )

        detail = db.added[1]
        self.assertEqual(detail.material_mark, "CR12MOV")
        self.assertTrue(detail.material_id is None)

    async def test_confirm_import_reports_invalid_steel_spec_when_density_exists(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060014"),
            ),
            patch(
                "module_admin.service.design_upload_import_service.DesignUploadParseService._load_steel_density_map",
                AsyncMock(return_value={"CR12MOV": 7.85}),
            ),
        ):
            with self.assertRaises(Exception) as context:
                await DesignUploadImportService.confirm_import_services(
                    db=db,
                    session_id=14,
                    mold_code="M260013-P3",
                    sheet_type="steel",
                    preview_rows=[
                        {
                            "item_code_full": "DIE-01",
                            "item_name": "Lower Plate",
                            "material_mark": "CR12MOV",
                            "spec_raw": "706.526L*705.79L*70.46T",
                            "qty": 1,
                            "unit": "pcs",
                            "weight": None,
                        }
                    ],
                    user_id=1,
                    user_name="admin",
                )

        self.assertIn("规格格式异常", str(context.exception))
        self.assertIn("DIE-01", str(context.exception))
        self.assertEqual(db.added, [])

    @unittest.skip("two-stage flow stores upload data as a design draft; purchase request is created after design approval")
    async def test_confirm_import_stores_technical_requirements_on_purchase_request(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060004"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=5,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[
                    {
                        "item_code_full": "U1-01",
                        "item_name": "Upper Plate",
                        "spec_raw": "1400L*1450W*40T",
                        "qty": 1,
                        "tech_requirements": {
                            "requirements": ["flatness <= 0.2", "stamp height 8mm"],
                            "tolerance_table": [{"seq": 1, "spec": "500-", "length_tol": "+0.3/+0.6"}],
                        },
                    }
                ],
                user_id=1,
                user_name="admin",
            )

        purchase_request = db.added[0]
        detail = db.added[1]
        self.assertEqual(purchase_request.tech_requirements["requirements"][0], "flatness <= 0.2")
        self.assertEqual(purchase_request.tech_requirements["tolerance_table"][0]["length_tol"], "+0.3/+0.6")
        self.assertIsNone(detail.remark)

    @unittest.skip("two-stage flow stores upload data as a design draft; purchase request is created after design approval")
    async def test_confirm_import_marks_append_request_mode_and_reason(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060003"),
            ),
        ):
            result = await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=3,
                mold_code="M250230-P1",
                sheet_type="hardware",
                preview_rows=[
                    {
                        "item_code_full": "GP-20-120",
                        "item_name": "GuidePin",
                        "spec_raw": "20x120",
                        "qty": 2,
                        "unit": "pcs",
                        "brand": "MISUMI",
                        "remark": "append",
                    }
                ],
                user_id=1,
                user_name="admin",
                import_mode="append_request",
            )

        self.assertEqual(result["createdMode"], "append_request")
        purchase_request = db.added[0]
        detail = db.added[1]
        self.assertEqual(purchase_request.source_type, "hardware:append_request")
        self.assertIn("append_request", purchase_request.remark)
        self.assertEqual(detail.material_category, "hardware_standard")
        self.assertEqual(detail.procurement_strategy, "hardware_standard")

    @unittest.skip("two-stage flow stores upload data as a design draft; details are created after design approval")
    async def test_confirm_import_persists_hardware_drawing_in_detail_remark(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060005"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=8,
                mold_code="M250230-P1",
                sheet_type="hardware",
                preview_rows=[
                    {
                        "item_name": "GuidePin",
                        "spec_raw": "20x120",
                        "qty": 2,
                        "brand": "MISUMI",
                        "drawing_flag": "HAS_DRAWING",
                        "remark": "STANDARD_PART",
                    }
                ],
                user_id=1,
                user_name="admin",
            )

        detail = db.added[1]
        self.assertEqual(detail.remark, "图纸:HAS_DRAWING | STANDARD_PART")

    async def test_confirm_import_rejects_change_submit_mode(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)):
            with self.assertRaises(Exception) as context:
                await DesignUploadImportService.confirm_import_services(
                    db=db,
                    session_id=4,
                    mold_code="M250230-P1",
                    sheet_type="hardware",
                    preview_rows=[],
                    user_id=1,
                    user_name="admin",
                    import_mode="change_submit",
                )

        self.assertIn("change-submit", str(context.exception))
        self.assertEqual(db.added, [])

    async def test_confirm_import_rejects_invalid_hardware_item_code_without_ai_check(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)):
            with self.assertRaises(Exception) as context:
                await DesignUploadImportService.confirm_import_services(
                    db=db,
                    session_id=8,
                    mold_code="M250230-P1",
                    sheet_type="hardware",
                    preview_rows=[
                        {
                            "rowIndex": 1,
                            "item_code_full": "Φ10",
                            "item_name": "导柱",
                            "spec_raw": "Φ10*80",
                            "qty": 2,
                            "brand": "MISUMI",
                        }
                    ],
                    user_id=1,
                    user_name="admin",
                )

        self.assertIn("五金编号无效", str(context.exception))
        self.assertEqual(db.added, [])

    async def disabled_test_confirm_import_rejects_existing_purchase_context(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)):
            with self.assertRaises(Exception) as context:
                await DesignUploadImportService.confirm_import_services(
                    db=db,
                    session_id=7,
                    mold_code="M250230-P1",
                    sheet_type="hardware",
                    preview_rows=[],
                    user_id=1,
                    user_name="admin",
                    import_mode="append_request",
                    has_existing_purchase_context=True,
                )

        self.assertIn("change-submit", str(context.exception))
        self.assertEqual(db.added, [])

    @unittest.skip("two-stage flow uses design draft DAO during import")
    async def test_confirm_import_does_not_run_runtime_schema_patch(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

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
                preview_rows=[{"item_name": "Upper Plate", "spec_raw": "1400L*1450W*40T", "qty": 1}],
                user_id=1,
                user_name="admin",
            )

        db.execute.assert_not_awaited()

    async def test_confirm_import_rejects_duplicate_fingerprint(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch.object(
                DesignUploadImportService,
                "_get_duplicate_upload_context",
                AsyncMock(return_value={"isDuplicate": True, "requestNo": "PR-OLD"}),
            ),
        ):
            with self.assertRaises(Exception) as context:
                await DesignUploadImportService.confirm_import_services(
                    db=db,
                    session_id=7,
                    mold_code="M260013-P3",
                    sheet_type="steel",
                    preview_rows=[{"item_name": "A", "spec_raw": "100L*50W*10T", "qty": 1, "material_mark": "45#"}],
                    user_id=1,
                    user_name="admin",
                )

        self.assertIn("duplicate upload", str(context.exception))
        self.assertEqual(db.added, [])

    @unittest.skip("two-stage flow returns draft ID instead of purchase request ID")
    async def test_confirm_import_reads_request_id_before_commit_expiration(self):
        db = ExpiringFakeDb()
        session = SimpleNamespace(file_name="material.xlsx", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605060006"),
            ),
            patch("module_admin.service.design_upload_import_service.PurchaseRequest", ExpiringPurchaseRequest),
        ):
            result = await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=6,
                mold_code="M260013-P3",
                sheet_type="steel",
                preview_rows=[{"item_name": "Upper Plate", "spec_raw": "1400L*1450W*40T", "qty": 1}],
                user_id=1,
                user_name="admin",
            )

        self.assertEqual(result["requestId"], 1001)

    def test_build_expected_date_uses_preview_row_count_threshold(self):
        with patch("module_admin.service.design_upload_import_service.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime(2026, 5, 30, 12, 0, 0)
            self.assertEqual(
                DesignUploadImportService._build_expected_date([{"qty": 1} for _ in range(9)]).strftime("%Y-%m-%d"),
                "2026-06-01",
            )
            self.assertEqual(
                DesignUploadImportService._build_expected_date([{"qty": 1} for _ in range(10)]).strftime("%Y-%m-%d"),
                "2026-06-02",
            )

    def test_build_expected_date_uses_sheet_and_order_type_rules(self):
        with patch("module_admin.service.design_upload_import_service.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime(2026, 5, 30, 12, 0, 0)
            self.assertEqual(
                DesignUploadImportService._build_expected_date(
                    [{"qty": 1}],
                    sheet_type="hardware",
                    design_order_type="new_model",
                ).strftime("%Y-%m-%d"),
                "2026-06-14",
            )
            self.assertEqual(
                DesignUploadImportService._build_expected_date(
                    [{"qty": 1} for _ in range(9)],
                    sheet_type="steel",
                    design_order_type="repair_other",
                ).strftime("%Y-%m-%d"),
                "2026-05-31",
            )
            self.assertEqual(
                DesignUploadImportService._build_expected_date(
                    [{"qty": 1} for _ in range(10)],
                    sheet_type="steel",
                    design_order_type="repair_other",
                ).strftime("%Y-%m-%d"),
                "2026-06-02",
            )
            self.assertIsNone(
                DesignUploadImportService._build_expected_date(
                    [{"qty": 1}],
                    sheet_type="hardware",
                    design_order_type="repair_other",
                )
            )

    def test_build_expected_date_ignores_total_quantity(self):
        with patch("module_admin.service.design_upload_import_service.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime(2026, 5, 30, 12, 0, 0)
            expected_date = DesignUploadImportService._build_expected_date([{"qty": 20}, {"qty": 20}])

        self.assertEqual(expected_date.strftime("%Y-%m-%d"), "2026-06-01")

    async def test_confirm_import_uses_designer_expected_date(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605310001"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=31,
                mold_code="M250230-P1",
                sheet_type="hardware",
                preview_rows=[{"item_code_full": "GP-20-120", "item_name": "GuidePin", "spec_raw": "20x120", "qty": 2}],
                user_id=1,
                user_name="admin",
                expected_date="2026-06-05",
            )

        purchase_request = db.added[0]
        self.assertEqual(purchase_request.expected_date.strftime("%Y-%m-%d"), "2026-06-05")

    async def test_confirm_import_keeps_hardware_repair_expected_date_empty_when_not_provided(self):
        db = FakeDb()
        session = SimpleNamespace(file_name="hardware.csv", status="parsed")

        with (
            patch.object(DesignUploadImportService, "_load_session", AsyncMock(return_value=session)),
            patch(
                "module_admin.service.design_upload_import_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR202605310002"),
            ),
        ):
            await DesignUploadImportService.confirm_import_services(
                db=db,
                session_id=32,
                mold_code="M250230-P1",
                sheet_type="hardware",
                preview_rows=[{"item_code_full": "GP-20-120", "item_name": "GuidePin", "spec_raw": "20x120", "qty": 2}],
                user_id=1,
                user_name="admin",
                design_order_type="repair_other",
                expected_date=None,
            )

        purchase_request = db.added[0]
        self.assertIsNone(purchase_request.expected_date)


if __name__ == "__main__":
    unittest.main()
