import sys
import types
import unittest
import json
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

from common.vo import PageModel
from module_admin.service.design_order_service import DesignOrderService


class DesignOrderServiceTestCase(unittest.IsolatedAsyncioTestCase):
    def test_resolve_item_editability_allows_pending_stages(self):
        result = DesignOrderService._resolve_item_editability("supplier_decision")
        self.assertTrue(result["editable"])
        self.assertIsNone(result["editBlockedReason"])

    def test_resolve_item_editability_blocks_supplier_communication_stages(self):
        result = DesignOrderService._resolve_item_editability("follow_up")
        self.assertFalse(result["editable"])
        self.assertEqual(result["editBlockedReason"], "当前阶段请先联系供应商沟通修改")

    def test_resolve_item_editability_blocks_shipping_and_after(self):
        result = DesignOrderService._resolve_item_editability("shipping_logistics")
        self.assertFalse(result["editable"])
        self.assertEqual(result["editBlockedReason"], "发货后禁止修改")

    def test_build_stage_progress_payload_marks_supplier_decision_as_current(self):
        payload = DesignOrderService._build_stage_progress_payload(
            request_status=1,
            split_group_count=2,
            supplier_decision_done=False,
            purchase_order_count=0,
            accepted_order_count=0,
            delivery_count=0,
            arrival_count=0,
            inbound_count=0,
        )
        self.assertEqual(payload["currentStageCode"], "supplier_decision")
        self.assertEqual(payload["currentStageLabel"], "供应商决策")
        self.assertEqual(payload["nodes"][3]["status"], "current")

    def test_build_item_status_label_prefers_inbound_then_arrival_then_tracking(self):
        self.assertEqual(
            DesignOrderService._build_item_status_label(
                ordered_quantity=1,
                inbound_quantity=1,
                arrival_confirmed_quantity=1,
                has_supplier_exception=False,
            ),
            "已入库",
        )
        self.assertEqual(
            DesignOrderService._build_item_status_label(
                ordered_quantity=1,
                inbound_quantity=0,
                arrival_confirmed_quantity=1,
                has_supplier_exception=False,
            ),
            "已收货",
        )
        self.assertEqual(
            DesignOrderService._build_item_status_label(
                ordered_quantity=1,
                inbound_quantity=0,
                arrival_confirmed_quantity=0,
                has_supplier_exception=False,
            ),
            "跟单中",
        )
        self.assertEqual(
            DesignOrderService._build_item_status_label(
                ordered_quantity=0,
                inbound_quantity=0,
                arrival_confirmed_quantity=0,
                has_supplier_exception=False,
            ),
            "待下单",
        )

    def test_can_design_approve_blocks_design_approved_status(self):
        self.assertFalse(
            DesignOrderService._can_design_approve(
                {
                    "status": 0,
                    "approval_status": "design_approved",
                    "purchase_order_count": 0,
                }
            )
        )

    def test_resolve_design_approval_process_code_routes_by_order_type(self):
        self.assertEqual(
            DesignOrderService._resolve_design_approval_process_code("new_model"),
            "design_new_model_approval",
        )
        self.assertEqual(
            DesignOrderService._resolve_design_approval_process_code("repair_other"),
            "design_modify_model_approval",
        )
        self.assertEqual(
            DesignOrderService._resolve_design_approval_process_code(None),
            "design_order_approval",
        )

    def test_build_detail_summary_groups_items_by_unified_status(self):
        summary = DesignOrderService._build_detail_summary(
            [
                {"statusLabel": "已入库"},
                {"statusLabel": "跟单中"},
                {"statusLabel": "已收货"},
                {"statusLabel": "待下单"},
                {"statusLabel": "异常中"},
            ]
        )
        self.assertEqual(summary["completedCount"], 1)
        self.assertEqual(summary["trackingCount"], 2)
        self.assertEqual(summary["arrivedCount"], 1)
        self.assertEqual(summary["pendingOrderCount"], 1)
        self.assertEqual(summary["totalCount"], 5)

    async def test_get_design_order_list_services_maps_first_batch_pending_orders(self):
        query_model = types.SimpleNamespace(page_num=1, page_size=20)
        raw_page = PageModel(
            rows=[
                {
                    "id": 12,
                    "request_no": "PR202605080001",
                    "mold_no": "M260013.P3",
                    "source_type": "steel",
                    "change_reason_type": None,
                    "change_reason_sub_type": None,
                    "detail_count": 64,
                    "total_amount": None,
                    "created_at": datetime(2026, 5, 8, 9, 11),
                    "split_group_count": 1,
                    "supplier_decision_done": True,
                    "purchase_order_count": 0,
                    "accepted_order_count": 0,
                    "delivery_count": 0,
                    "arrival_count": 0,
                    "inbound_count": 0,
                }
            ],
            pageNum=1,
            pageSize=20,
            total=1,
            hasNext=False,
        )
        with patch.object(DesignOrderService, "_query_design_order_rows", AsyncMock(return_value=raw_page)):
            result = await DesignOrderService.get_design_order_list_services(
                db=object(),
                query_object=query_model,
                is_page=True,
            )
        self.assertEqual(result.rows[0]["typeLabel"], "钢料")
        self.assertEqual(result.rows[0]["sourceLabel"], "首批")
        self.assertEqual(result.rows[0]["statusLabel"], "待下单")

    async def test_get_design_order_list_services_maps_change_submit_tracking_orders(self):
        query_model = types.SimpleNamespace(page_num=1, page_size=20)
        raw_page = PageModel(
            rows=[
                {
                    "id": 18,
                    "request_no": "PR202605080018",
                    "mold_no": "M260013.P3",
                    "source_type": "hardware:change_submit",
                    "change_reason_type": "PROCESS_ABNORMAL",
                    "change_reason_sub_type": "machining",
                    "detail_count": 40,
                    "total_amount": 0,
                    "created_at": datetime(2026, 5, 8, 17, 11),
                    "split_group_count": 1,
                    "supplier_decision_done": True,
                    "purchase_order_count": 1,
                    "accepted_order_count": 1,
                    "delivery_count": 0,
                    "arrival_count": 0,
                    "inbound_count": 0,
                }
            ],
            pageNum=1,
            pageSize=20,
            total=1,
            hasNext=False,
        )
        with patch.object(DesignOrderService, "_query_design_order_rows", AsyncMock(return_value=raw_page)):
            result = await DesignOrderService.get_design_order_list_services(
                db=object(),
                query_object=query_model,
                is_page=True,
            )
        self.assertEqual(result.rows[0]["typeLabel"], "五金")
        self.assertEqual(result.rows[0]["sourceLabel"], "加工异常")
        self.assertEqual(result.rows[0]["statusLabel"], "跟单中")

    async def test_get_design_order_list_services_uses_persisted_min_progress_for_status_label(self):
        query_model = types.SimpleNamespace(page_num=1, page_size=20)
        raw_page = PageModel(
            rows=[
                {
                    "id": 78,
                    "request_no": "PR20260522165453",
                    "mold_no": "M260013-P3",
                    "source_type": "steel",
                    "change_reason_type": None,
                    "change_reason_sub_type": None,
                    "detail_count": 64,
                    "total_amount": 0,
                    "created_at": datetime(2026, 5, 22, 16, 54),
                    "split_group_count": 2,
                    "supplier_decision_done": True,
                    "purchase_order_count": 1,
                    "accepted_order_count": 1,
                    "delivery_count": 2,
                    "arrival_count": 2,
                    "inbound_count": 2,
                    "current_stage_code": "split_group",
                    "stage_snapshot": {
                        "currentStageCode": "split_group",
                        "nodes": [
                            {"code": "upload_import", "label": "上传导入", "status": "completed", "completed": True},
                            {"code": "approval_confirm", "label": "审批确认", "status": "completed", "completed": True},
                            {"code": "split_group", "label": "拆单分组", "status": "current", "completed": False},
                        ],
                    },
                }
            ],
            pageNum=1,
            pageSize=20,
            total=1,
            hasNext=False,
        )
        with patch.object(DesignOrderService, "_query_design_order_rows", AsyncMock(return_value=raw_page)):
            result = await DesignOrderService.get_design_order_list_services(
                db=object(),
                query_object=query_model,
                is_page=True,
            )
        self.assertEqual(result.rows[0]["statusLabel"], "拆单分组")

    def test_serialize_design_order_row_exposes_design_todo_flags(self):
        row = {
            "id": 88,
            "request_no": "PR20260611192011",
            "status": 0,
            "approval_status": "design_pending",
            "mold_no": "M260013.P3",
            "source_type": "steel",
            "change_reason_type": None,
            "change_reason_sub_type": None,
            "detail_count": 2,
            "idle_covered_count": 0,
            "total_amount": 0,
            "created_at": datetime(2026, 6, 11, 19, 20),
            "split_group_count": 0,
            "supplier_decision_done": False,
            "purchase_order_count": 0,
            "accepted_order_count": 0,
            "delivery_count": 0,
            "arrival_count": 0,
            "inbound_count": 0,
            "current_stage_code": "approval_confirm",
            "stage_snapshot": {
                "currentStageCode": "approval_confirm",
                "nodes": [
                    {"code": "upload_import", "label": "上传导入", "status": "completed", "completed": True},
                    {"code": "approval_confirm", "label": "审批确认", "status": "current", "completed": False},
                ],
            },
        }

        result = DesignOrderService._serialize_design_order_row(row)
        self.assertEqual(result["approvalStatus"], "design_pending")
        self.assertEqual(result["currentStageCode"], "approval_confirm")
        self.assertTrue(result["canDesignApprove"])

        result_for_unassigned_user = DesignOrderService._serialize_design_order_row(
            {**row, "pending_approval_assignee_ids": [10002, 10005]},
            user_id=1,
        )
        self.assertFalse(result_for_unassigned_user["canDesignApprove"])

        result_for_assignee = DesignOrderService._serialize_design_order_row(
            {**row, "pending_approval_assignee_ids": [10002, 10005]},
            user_id=10002,
        )
        self.assertTrue(result_for_assignee["canDesignApprove"])

        result_for_admin = DesignOrderService._serialize_design_order_row(
            {**row, "pending_approval_assignee_ids": [10002, 10005]},
            user_id=1,
            is_admin=True,
        )
        self.assertTrue(result_for_admin["canDesignApprove"])

        result_after_transfer = DesignOrderService._serialize_design_order_row(
            {**row, "approval_status": "pending"}
        )
        self.assertFalse(result_after_transfer["canDesignApprove"])

    async def test_get_design_order_detail_services_uses_persisted_min_progress_over_live_max_progress(self):
        header_row = {
            "id": 18,
            "request_no": "PR202605080018",
            "status": 1,
            "source_type": "hardware:change_submit",
            "change_reason_type": "PROCESS_ABNORMAL",
            "change_reason_sub_type": "machining",
            "total_amount": 0,
            "created_at": datetime(2026, 5, 8, 17, 11),
            "mold_no": "M260013.P3",
            "detail_count": 1,
            "split_group_count": 1,
            "purchase_order_count": 1,
            "accepted_order_count": 1,
            "delivery_count": 2,
            "arrival_count": 2,
            "inbound_count": 2,
            "supplier_decision_done": True,
            "current_stage_code": "split_group",
            "stage_snapshot": {
                "currentStageCode": "split_group",
                "nodes": [
                    {"code": "upload_import", "label": "上传导入", "status": "completed", "completed": True},
                    {"code": "approval_confirm", "label": "审批确认", "status": "completed", "completed": True},
                    {"code": "split_group", "label": "拆单分组", "status": "current", "completed": False},
                ],
            },
            "abnormal_flag": False,
            "abnormal_reason": None,
        }
        detail_rows = [
            {
                "id": 101,
                "material_no": "U1-01",
                "material_name": "上托板",
                "material_mark": "45#",
                "specification": "1400L*1450W*40T",
                "quantity": 1,
                "supplier_name": "S02.0080",
                "ordered_quantity": 1,
                "arrival_confirmed_quantity": 1,
                "inbound_quantity": 1,
                "has_supplier_exception": False,
                "design_change_impact_note": None,
            }
        ]
        with (
            patch.object(DesignOrderService, "_query_design_order_detail_header", AsyncMock(return_value=header_row)),
            patch.object(DesignOrderService, "_query_design_order_detail_rows", AsyncMock(return_value=detail_rows)),
            patch.object(DesignOrderService, "_load_available_scraps_for_detail_rows", AsyncMock(return_value=[])),
            patch(
                "module_admin.service.design_order_service.PurchaseRequestDetailScrapDecisionDao.get_latest_by_detail_ids",
                AsyncMock(return_value=[]),
            ),
        ):
            result = await DesignOrderService.get_design_order_detail_services(object(), 18)
        self.assertEqual(result["currentStageCode"], "split_group")
        self.assertEqual(result["currentStageLabel"], "拆单分组")
        self.assertEqual(result["currentStatusLabel"], "拆单分组")

    async def test_get_design_order_detail_services_returns_unified_detail_payload(self):
        header_row = {
            "id": 18,
            "request_no": "PR202605080018",
            "status": 1,
            "source_type": "hardware:change_submit",
            "change_reason_type": "PROCESS_ABNORMAL",
            "change_reason_sub_type": "machining",
            "total_amount": 0,
            "created_at": datetime(2026, 5, 8, 17, 11),
            "mold_no": "M260013.P3",
            "detail_count": 2,
            "split_group_count": 1,
            "purchase_order_count": 1,
            "accepted_order_count": 1,
            "delivery_count": 0,
            "arrival_count": 0,
            "inbound_count": 0,
            "supplier_decision_done": True,
            "current_stage_code": "follow_up",
        }
        detail_rows = [
            {
                "id": 101,
                "material_no": "U1-01",
                "material_name": "上托板",
                "material_mark": "45#",
                "specification": "1400L*1450W*40T",
                "quantity": 1,
                "supplier_name": "S02.0080",
                "ordered_quantity": 1,
                "arrival_confirmed_quantity": 0,
                "inbound_quantity": 0,
                "has_supplier_exception": False,
                "design_change_impact_note": None,
            },
            {
                "id": 102,
                "material_no": "UB-01",
                "material_name": "上垫板",
                "material_mark": "45#",
                "specification": "50L*150W*85.8T",
                "quantity": 4,
                "supplier_name": "S02.0080",
                "ordered_quantity": 0,
                "arrival_confirmed_quantity": 0,
                "inbound_quantity": 0,
                "has_supplier_exception": False,
                "design_change_impact_note": None,
            },
        ]
        with (
            patch.object(DesignOrderService, "_query_design_order_detail_header", AsyncMock(return_value=header_row)),
            patch.object(DesignOrderService, "_query_design_order_detail_rows", AsyncMock(return_value=detail_rows)),
            patch.object(DesignOrderService, "_load_available_scraps_for_detail_rows", AsyncMock(return_value=[])),
            patch(
                "module_admin.service.design_order_service.PurchaseRequestDetailScrapDecisionDao.get_latest_by_detail_ids",
                AsyncMock(return_value=[]),
            ),
        ):
            result = await DesignOrderService.get_design_order_detail_services(object(), 18)
        self.assertEqual(result["currentStageCode"], "follow_up")
        self.assertEqual(result["currentStageLabel"], "跟单催货")
        self.assertEqual(result["currentStatusLabel"], "跟单中")
        self.assertEqual(result["items"][0]["statusLabel"], "跟单中")
        self.assertEqual(result["items"][1]["statusLabel"], "待下单")
        self.assertFalse(result["items"][0]["editable"])
        self.assertEqual(result["items"][0]["editBlockedReason"], "当前阶段请先联系供应商沟通修改")
        self.assertTrue(result["items"][1]["editable"])

    async def test_get_design_order_detail_services_matches_idle_material_for_draft_rows(self):
        draft = SimpleNamespace(
            id=88,
            draft_no="DOD20260611152027",
            converted_request_no=None,
            mold_code="M250238-P4",
            sheet_type="steel",
            status="pending",
            converted_request_id=None,
            created_at=datetime(2026, 6, 11, 15, 20, 27),
            parsed_payload_json=json.dumps(
                [
                    {
                        "item_code_full": "B2-02",
                        "item_name": "Down Spacer",
                        "material_mark": "45#",
                        "spec_raw": "1650L*261W*101T",
                        "length": 1650,
                        "width": 261,
                        "height": 101,
                        "qty": 1,
                    }
                ]
            ),
            tech_requirements_json=None,
        )
        scrap = SimpleNamespace(
            id=9001,
            scrap_no="XL20260611001",
            scrap_category="steel_scrap",
            material_category="steel_plate",
            material_no="",
            material_name="Down Spacer",
            material_mark="45#",
            specification="1700L*300W*110T",
            length=1700,
            width=300,
            height=110,
            available_quantity=1,
        )
        fake_db = SimpleNamespace(execute=AsyncMock())

        with (
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.get_draft_by_id",
                AsyncMock(return_value=draft),
            ),
            patch.object(DesignOrderService, "_load_available_scraps_for_detail_rows", AsyncMock(return_value=[scrap])),
        ):
            result = await DesignOrderService.get_design_order_detail_services(fake_db, 88)

        self.assertEqual(result["orderNo"], "DOD20260611152027")
        self.assertTrue(result["items"][0]["isDraftItem"])
        self.assertTrue(result["items"][0]["scrapMatchAvailable"])
        self.assertEqual(result["items"][0]["scrapMatchCandidates"][0]["id"], 9001)

    async def test_get_design_order_detail_services_deducts_draft_idle_quantity(self):
        draft = SimpleNamespace(
            id=88,
            draft_no="DOD20260611152027",
            converted_request_no=None,
            mold_code="M250238-P4",
            sheet_type="steel",
            status="pending",
            converted_request_id=None,
            created_at=datetime(2026, 6, 11, 15, 20, 27),
            parsed_payload_json=json.dumps(
                [
                    {
                        "item_code_full": "B2-02",
                        "item_name": "Down Spacer",
                        "material_mark": "45#",
                        "spec_raw": "1650L*261W*101T",
                        "length": 1650,
                        "width": 261,
                        "height": 101,
                        "qty": 1,
                        "_scrap_decision": "use",
                        "_scrap_decision_status": "active",
                        "_scrap_inventory_id": 9001,
                        "_scrap_reserved_quantity": 1,
                        "_scrap_purchase_quantity_after_deduction": 0,
                    }
                ]
            ),
            tech_requirements_json=None,
        )
        fake_db = SimpleNamespace(execute=AsyncMock())

        with (
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.get_draft_by_id",
                AsyncMock(return_value=draft),
            ),
            patch.object(DesignOrderService, "_load_available_scraps_for_detail_rows", AsyncMock(return_value=[])),
        ):
            result = await DesignOrderService.get_design_order_detail_services(fake_db, 88)

        self.assertEqual(result["summary"]["pendingOrderCount"], 0)
        self.assertEqual(result["summary"]["totalCount"], 1)
        self.assertEqual(result["items"][0]["quantity"], 0.0)
        self.assertEqual(result["items"][0]["statusLabel"], "已用闲置")
        self.assertEqual(result["items"][0]["purchaseQuantityAfterDeduction"], 0.0)

    async def test_save_draft_scrap_decision_reserves_idle_material_and_updates_draft(self):
        rows = [
            {
                "item_code_full": "B2-02",
                "item_name": "Down Spacer",
                "material_mark": "45#",
                "spec_raw": "1650L*261W*101T",
                "length": 1650,
                "width": 261,
                "height": 101,
                "qty": 1,
            }
        ]
        draft = SimpleNamespace(
            id=88,
            sheet_type="steel",
            status="pending",
            parsed_payload_json=json.dumps(rows),
        )
        scrap = SimpleNamespace(
            id=9001,
            scrap_no="XL20260611001",
            scrap_category="steel_scrap",
            material_category="steel_plate",
            material_no="",
            material_name="Down Spacer",
            material_mark="45#",
            specification="1700L*300W*110T",
            length=1700,
            width=300,
            height=110,
            available_quantity=1,
            reserved_quantity=0,
            status="available",
        )
        fake_db = SimpleNamespace(commit=AsyncMock())

        with (
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.get_draft_by_id",
                AsyncMock(return_value=draft),
            ),
            patch(
                "module_admin.service.design_order_service.ScrapInventoryDao.get_by_id_for_update",
                AsyncMock(return_value=scrap),
            ),
            patch("module_admin.service.design_order_service.ScrapInventoryDao.edit", AsyncMock()) as edit_scrap,
            patch("module_admin.service.design_order_service.ScrapInventoryFlowDao.add", AsyncMock()) as add_flow,
            patch("module_admin.service.design_order_service.DesignOrderDraftDao.update_draft", AsyncMock()) as update_draft,
        ):
            result = await DesignOrderService.save_draft_scrap_decision_services(
                fake_db,
                88,
                1,
                SimpleNamespace(decision="use", scrap_inventory_id=9001, used_quantity=1, match_note="ok"),
                7,
            )

        self.assertEqual(result["status"], "active")
        self.assertEqual(result["usedQuantity"], 1.0)
        edit_scrap.assert_awaited_once()
        add_flow.assert_awaited_once()
        update_payload = update_draft.await_args.args[2]
        updated_rows = json.loads(update_payload["parsed_payload_json"])
        self.assertEqual(updated_rows[0]["_scrap_decision"], "use")
        self.assertEqual(updated_rows[0]["_scrap_decision_status"], "active")
        self.assertEqual(updated_rows[0]["_scrap_inventory_id"], 9001)
        fake_db.commit.assert_awaited_once()

    async def test_update_design_order_item_services_rejects_empty_modify_reason(self):
        with self.assertRaises(Exception) as context:
            await DesignOrderService.update_design_order_item_services(
                db=object(),
                detail_id=101,
                update_model=SimpleNamespace(material_mark="P20", specification="50*150*85.8T", modify_reason=" "),
                current_user_id=7,
            )
        self.assertEqual(getattr(context.exception, "message", ""), "修改原因不能为空")

    async def test_update_design_order_item_services_rejects_follow_up_stage(self):
        detail = SimpleNamespace(
            id=101,
            material_mark="45#",
            specification="1400L*1450W*40T",
            ordered_quantity=1,
            inbound_quantity=0,
            request=SimpleNamespace(id=18, source_system="design_upload", current_stage_code="follow_up"),
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=detail), commit=AsyncMock(), refresh=AsyncMock())
        with self.assertRaises(Exception) as context:
            await DesignOrderService.update_design_order_item_services(
                db=fake_db,
                detail_id=101,
                update_model=SimpleNamespace(material_mark="P20", specification="50*150*85.8T", modify_reason="设计变更"),
                current_user_id=7,
            )
        self.assertEqual(getattr(context.exception, "message", ""), "当前阶段请先联系供应商沟通修改")

    async def test_update_design_order_item_services_updates_allowed_stage_detail(self):
        request = SimpleNamespace(id=18, source_system="design_upload", current_stage_code="supplier_decision")
        detail = SimpleNamespace(
            id=101,
            material_no="U1-01",
            material_name="上托板",
            material_mark="45#",
            specification="1400L*1450W*40T",
            quantity=1,
            supplier_name="S02.0080",
            ordered_quantity=0,
            inbound_quantity=0,
            design_change_impact_note=None,
            request=request,
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=detail), commit=AsyncMock(), refresh=AsyncMock())
        result = await DesignOrderService.update_design_order_item_services(
            db=fake_db,
            detail_id=101,
            update_model=SimpleNamespace(material_mark="P20", specification="50*150*85.8T", modify_reason="设计变更"),
            current_user_id=7,
        )
        self.assertEqual(detail.material_mark, "P20")
        self.assertEqual(detail.specification, "50*150*85.8T")
        self.assertEqual(detail.design_change_impact_note, "设计变更")
        self.assertEqual(result["materialMark"], "P20")
        self.assertEqual(result["modifyReason"], "设计变更")

    async def test_approve_design_order_allows_unselected_idle_matches(self):
        request = SimpleNamespace(
            id=18,
            request_no="PR202606040001",
            title="设计上传测试",
            source_system="design_upload",
            applicant_id=7,
            applicant_name="admin",
            approval_status=None,
            workflow_instance_id=None,
            current_stage_code="upload_import",
            stage_snapshot=None,
            updated_by=None,
            updated_at=None,
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=request), commit=AsyncMock())
        header = {
            "id": 18,
            "status": 0,
            "approval_status": None,
            "purchase_order_count": 0,
        }

        with (
            patch.object(DesignOrderService, "_query_design_order_detail_header", AsyncMock(return_value=header)),
            patch.object(
                DesignOrderService,
                "_query_design_order_detail_rows",
                AsyncMock(side_effect=AssertionError("闲置料未选择时不应阻止转采购审批")),
            ),
            patch(
                "module_admin.service.design_order_service.WorkflowService.start_process_services",
                AsyncMock(return_value=SimpleNamespace(id=8801)),
            ) as start_process,
            patch(
                "module_admin.service.design_order_service.WorkflowDao.get_process_instance_by_business",
                AsyncMock(return_value=SimpleNamespace(id=8801, status="pending")),
            ),
            patch(
                "module_admin.service.design_order_service.WorkflowDao.get_pending_tasks_by_instance",
                AsyncMock(return_value=[SimpleNamespace(id=9901, assignee_id=7)]),
            ),
            patch(
                "module_admin.service.design_order_service.WorkflowService.approve_services",
                AsyncMock(),
            ) as approve_workflow,
        ):
            result = await DesignOrderService.approve_design_order_services(fake_db, 18, 7)

        self.assertEqual(result["approvalStatus"], "pending")
        self.assertEqual(request.workflow_instance_id, 8801)
        self.assertIsNone(request.approval_status)
        start_process.assert_not_awaited()
        approve_workflow.assert_awaited_once()
        fake_db.commit.assert_awaited_once()

    async def test_approve_design_order_admin_can_handle_role_assigned_task(self):
        request = SimpleNamespace(
            id=18,
            request_no="PR202606040001",
            title="设计上传测试",
            source_system="design_upload",
            applicant_id=7,
            applicant_name="admin",
            approval_status="design_pending",
            workflow_instance_id=8801,
            current_stage_code="approval_confirm",
            stage_snapshot=None,
            updated_by=None,
            updated_at=None,
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=request), commit=AsyncMock())
        header = {
            "id": 18,
            "status": 0,
            "approval_status": "design_pending",
            "purchase_order_count": 0,
            "pending_approval_assignee_ids": [10002, 10005],
        }

        with (
            patch.object(DesignOrderService, "_query_design_order_detail_header", AsyncMock(return_value=header)),
            patch(
                "module_admin.service.design_order_service.WorkflowDao.get_process_instance_by_business",
                AsyncMock(return_value=SimpleNamespace(id=8801, status="pending")),
            ),
            patch(
                "module_admin.service.design_order_service.WorkflowDao.get_pending_tasks_by_instance",
                AsyncMock(return_value=[SimpleNamespace(id=9901, assignee_id=10002)]),
            ),
            patch(
                "module_admin.service.design_order_service.WorkflowService.approve_services",
                AsyncMock(),
            ) as approve_workflow,
        ):
            result = await DesignOrderService.approve_design_order_services(
                fake_db,
                18,
                1,
                "admin",
                is_admin=True,
            )

        self.assertEqual(result["approvalStatus"], "pending")
        approve_args = approve_workflow.await_args
        self.assertEqual(approve_args.args[1].task_id, 9901)
        self.assertTrue(approve_args.kwargs["is_admin"])
        fake_db.commit.assert_awaited_once()

    async def test_approve_design_order_converted_draft_starts_purchase_approval_workflow(self):
        draft = SimpleNamespace(
            id=88,
            draft_no="DOD20260611152027",
            status="pending",
            parsed_payload_json=json.dumps([{"item_name": "Down Spacer", "spec_raw": "1650L*261W*101T", "qty": 1}]),
            sheet_type="steel",
            mold_code="M250238-P4",
            remark="source_type=steel",
            file_name="upload.xlsx",
            tech_requirements_json=None,
            design_order_type="new_model",
            design_order_sub_type=None,
            urgency_level="normal",
            expected_date=None,
            created_by=7,
        )
        added = []

        def add(obj):
            if obj.__class__.__name__ == "PurchaseRequest":
                obj.id = 3301
            added.append(obj)

        fake_db = SimpleNamespace(add=add, flush=AsyncMock(), commit=AsyncMock(), execute=AsyncMock())

        with (
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.get_draft_by_id",
                AsyncMock(return_value=draft),
            ),
            patch(
                "module_admin.service.purchase_request_service.PurchaseRequestService.generate_request_no",
                AsyncMock(return_value="PR20260611171754"),
            ),
            patch(
                "module_admin.service.design_upload_import_service.DesignUploadImportService.create_request_details",
                AsyncMock(return_value=[]),
            ),
            patch.object(DesignOrderService, "_create_scrap_decisions_from_draft_rows", AsyncMock(return_value=0)),
            patch(
                "module_admin.service.design_order_service.WorkflowService.start_process_services",
                AsyncMock(return_value=SimpleNamespace(id=9901)),
            ) as start_process,
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.update_draft",
                AsyncMock(),
            ) as update_draft,
        ):
            result = await DesignOrderService.approve_design_order_services(fake_db, 88, 7)

        request = added[0]
        self.assertEqual(result["approvalStatus"], "pending")
        self.assertEqual(result["requestId"], 3301)
        self.assertEqual(request.approval_status, "pending")
        self.assertEqual(request.workflow_instance_id, 9901)
        self.assertEqual(request.current_stage_code, "approval_confirm")
        start_process.assert_awaited_once()
        update_payload = update_draft.await_args.args[2]
        self.assertEqual(update_payload["status"], "converted")
        self.assertEqual(update_payload["converted_request_id"], 3301)
        fake_db.commit.assert_awaited_once()

    async def test_resubmit_design_order_reopens_rejected_draft(self):
        draft = SimpleNamespace(
            id=88,
            status="rejected",
            converted_request_id=None,
        )
        fake_db = SimpleNamespace(execute=AsyncMock(), commit=AsyncMock())

        with (
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.get_draft_by_id",
                AsyncMock(return_value=draft),
            ),
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.update_draft",
                AsyncMock(),
            ) as update_draft,
        ):
            result = await DesignOrderService.resubmit_design_order_services(fake_db, 88, 7, "alice")

        self.assertEqual(result["approvalStatus"], "pending")
        update_payload = update_draft.await_args.args[2]
        self.assertEqual(update_payload["status"], "pending")
        self.assertIsNone(update_payload["reject_reason"])
        self.assertIsNone(update_payload["approval_time"])
        fake_db.commit.assert_awaited_once()

    async def test_resubmit_design_order_restarts_rejected_design_workflow(self):
        draft = None
        request = SimpleNamespace(
            id=18,
            request_no="PR202606040001",
            title="design upload",
            source_system="design_upload",
            status=4,
            approval_status="rejected",
            approval_comment="missing drawing",
            approval_id=9,
            approval_name="manager",
            approval_time=datetime.now(),
            last_approval_time=datetime.now(),
            current_stage_code="cancelled",
            stage_snapshot=None,
            workflow_instance_id=6601,
            applicant_id=7,
            applicant_name="alice",
            design_order_type="new_model",
            updated_by=None,
            updated_at=None,
        )
        fake_db = SimpleNamespace(execute=AsyncMock(), get=AsyncMock(return_value=request), commit=AsyncMock())

        with (
            patch(
                "module_admin.service.design_order_service.DesignOrderDraftDao.get_draft_by_id",
                AsyncMock(return_value=draft),
            ),
            patch.object(DesignOrderService, "_query_design_order_detail_ids", AsyncMock(return_value=[101])),
            patch.object(DesignOrderService, "_has_purchase_order_details", AsyncMock(return_value=False)),
            patch(
                "module_admin.service.design_order_service.WorkflowDao.get_process_instance_by_business",
                AsyncMock(return_value=None),
            ),
            patch(
                "module_admin.service.design_order_service.WorkflowService.start_process_services",
                AsyncMock(return_value=SimpleNamespace(id=8801)),
            ) as start_process,
        ):
            result = await DesignOrderService.resubmit_design_order_services(fake_db, 18, 7, "alice")

        self.assertEqual(result["approvalStatus"], "design_pending")
        self.assertEqual(result["workflowInstanceId"], 8801)
        self.assertEqual(request.status, 0)
        self.assertEqual(request.approval_status, "design_pending")
        self.assertIsNone(request.approval_comment)
        self.assertIsNone(request.approval_id)
        self.assertEqual(request.current_stage_code, "approval_confirm")
        self.assertEqual(request.workflow_instance_id, 8801)
        start_process.assert_awaited_once()
        fake_db.commit.assert_awaited_once()

    async def test_design_workflow_approved_marks_request_approved_without_purchase_workflow(self):
        request = SimpleNamespace(
            id=18,
            request_no="PR202606040001",
            title="设计上传测试",
            source_system="design_upload",
            status=0,
            approval_status="design_pending",
            workflow_instance_id=6601,
            approval_comment=None,
            current_stage_code="approval_confirm",
            stage_snapshot=None,
            updated_by=None,
            updated_at=None,
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=request))

        with patch(
            "module_admin.service.design_order_service.WorkflowService.start_process_services",
            AsyncMock(),
        ) as start_process:
            await DesignOrderService.on_design_workflow_approved(fake_db, 18, 7, "alice", "同意")

        start_process.assert_not_awaited()
        self.assertEqual(request.status, 1)
        self.assertEqual(request.approval_status, "approved")
        self.assertEqual(request.approval_comment, "同意")
        self.assertEqual(request.approval_id, 7)
        self.assertEqual(request.approval_name, "alice")
        self.assertEqual(request.workflow_instance_id, 6601)
        self.assertEqual(request.current_stage_code, "split_group")

    async def test_design_template_workflow_approved_marks_request_approved_without_purchase_workflow(self):
        request = SimpleNamespace(
            id=18,
            request_no="PR202606040001",
            title="设计上传测试",
            source_system="design_upload",
            status=0,
            approval_status="design_pending",
            workflow_instance_id=6601,
            approval_comment=None,
            approval_id=None,
            approval_name=None,
            approval_time=None,
            last_approval_time=None,
            current_stage_code="approval_confirm",
            stage_snapshot=None,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            updated_by=None,
            updated_at=None,
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=request))

        with patch(
            "module_admin.service.design_order_service.WorkflowService.start_process_services",
            AsyncMock(),
        ) as start_process:
            await DesignOrderService.on_design_workflow_approved(
                fake_db,
                18,
                7,
                "alice",
                "同意",
                "design_new_model_approval",
            )

        start_process.assert_not_awaited()
        self.assertEqual(request.status, 1)
        self.assertEqual(request.approval_status, "approved")
        self.assertEqual(request.approval_comment, "同意")
        self.assertEqual(request.approval_id, 7)
        self.assertEqual(request.approval_name, "alice")
        self.assertEqual(request.workflow_instance_id, 6601)
        self.assertEqual(request.current_stage_code, "split_group")

    async def test_reject_design_order_marks_request_rejected(self):
        request = SimpleNamespace(
            id=18,
            source_system="design_upload",
            is_deleted=0,
            status=0,
            approval_status=None,
            approval_comment=None,
            last_approval_time=None,
            current_stage_code="upload_import",
            stage_snapshot={"currentStageCode": "upload_import"},
            updated_by=None,
            updated_at=None,
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=request), commit=AsyncMock())
        header = {
            "id": 18,
            "status": 0,
            "approval_status": None,
            "purchase_order_count": 0,
        }

        with (
            patch.object(DesignOrderService, "_query_design_order_detail_header", AsyncMock(return_value=header)),
            patch.object(DesignOrderService, "_query_design_order_detail_ids", AsyncMock(return_value=[101, 102])),
            patch.object(DesignOrderService, "_has_purchase_order_details", AsyncMock(return_value=False)),
            patch.object(
                DesignOrderService,
                "_release_active_scrap_decisions_for_details",
                AsyncMock(return_value=1),
            ) as release_decisions,
            patch(
                "module_admin.service.design_order_service.PurchaseSupplierAiDispatchLifecycleService.close_dispatches_for_purchase_request",
                AsyncMock(return_value=2),
            ) as close_dispatches,
            patch(
                "module_admin.service.design_order_service.PurchaseRequestSplitGroupDao.delete_groups_by_request_ids",
                AsyncMock(),
            ) as delete_groups,
            patch.object(DesignOrderService, "_cancel_pending_workflows_for_request", AsyncMock(return_value=0)) as cancel_workflows,
        ):
            result = await DesignOrderService.reject_design_order_services(fake_db, 18, 7, "资料不完整")

        self.assertEqual(result["approvalStatus"], "rejected")
        self.assertEqual(result["comment"], "资料不完整")
        self.assertEqual(result["closedAiDispatchCount"], 2)
        self.assertEqual(request.status, 4)
        self.assertEqual(request.approval_status, "rejected")
        self.assertEqual(request.approval_comment, "资料不完整")
        self.assertEqual(request.current_stage_code, "cancelled")
        release_decisions.assert_awaited_once_with(fake_db, [101, 102], 7)
        close_dispatches.assert_awaited_once_with(
            fake_db,
            request_id=18,
            request_no=None,
            closed_reason="资料不完整",
            operator_id=7,
        )
        delete_groups.assert_awaited_once_with(fake_db, [18], operator_id=7)
        cancel_workflows.assert_awaited_once_with(fake_db, 18)
        fake_db.commit.assert_awaited_once()

    async def test_delete_design_order_releases_idle_and_soft_deletes_request(self):
        request = SimpleNamespace(
            id=18,
            source_system="design_upload",
            is_deleted=0,
            status=0,
            approval_status=None,
            approval_comment=None,
            last_approval_time=None,
            current_stage_code="approval_confirm",
            stage_snapshot={"currentStageCode": "approval_confirm"},
            updated_by=None,
            updated_at=None,
        )
        fake_db = SimpleNamespace(get=AsyncMock(return_value=request), commit=AsyncMock())

        with (
            patch.object(DesignOrderService, "_query_design_order_detail_ids", AsyncMock(return_value=[101, 102])),
            patch.object(DesignOrderService, "_has_purchase_order_details", AsyncMock(return_value=False)),
            patch.object(
                DesignOrderService,
                "_release_active_scrap_decisions_for_details",
                AsyncMock(return_value=2),
            ) as release_decisions,
            patch(
                "module_admin.service.design_order_service.PurchaseSupplierAiDispatchLifecycleService.close_dispatches_for_purchase_request",
                AsyncMock(return_value=3),
            ) as close_dispatches,
            patch(
                "module_admin.service.design_order_service.PurchaseRequestSplitGroupDao.delete_groups_by_request_ids",
                AsyncMock(),
            ) as delete_groups,
            patch.object(DesignOrderService, "_cancel_pending_workflows_for_request", AsyncMock(return_value=1)) as cancel_workflows,
        ):
            result = await DesignOrderService.delete_design_order_services(fake_db, 18, 7)

        self.assertTrue(result["deleted"])
        self.assertEqual(result["releasedIdleDecisionCount"], 2)
        self.assertEqual(result["cancelledWorkflowCount"], 1)
        self.assertEqual(result["closedAiDispatchCount"], 3)
        self.assertEqual(request.status, 4)
        self.assertEqual(request.approval_status, "cancelled")
        self.assertEqual(request.current_stage_code, "cancelled")
        self.assertEqual(request.is_deleted, 1)
        release_decisions.assert_awaited_once_with(fake_db, [101, 102], 7)
        close_dispatches.assert_awaited_once_with(
            fake_db,
            request_id=18,
            request_no=None,
            closed_reason="设计订单删除",
            operator_id=7,
        )
        delete_groups.assert_awaited_once_with(fake_db, [18], operator_id=7)
        cancel_workflows.assert_awaited_once_with(fake_db, 18)
        fake_db.commit.assert_awaited_once()

    async def test_delete_design_order_rejects_ordered_request(self):
        request = SimpleNamespace(id=18, source_system="design_upload", is_deleted=0)
        fake_db = SimpleNamespace(get=AsyncMock(return_value=request), commit=AsyncMock())

        with (
            patch.object(DesignOrderService, "_query_design_order_detail_ids", AsyncMock(return_value=[101])),
            patch.object(DesignOrderService, "_has_purchase_order_details", AsyncMock(return_value=True)),
        ):
            with self.assertRaises(Exception) as context:
                await DesignOrderService.delete_design_order_services(fake_db, 18, 7)

        self.assertEqual(getattr(context.exception, "message", ""), "已下单的设计订单不能删除")
        fake_db.commit.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
