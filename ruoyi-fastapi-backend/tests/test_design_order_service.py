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
        ):
            result = await DesignOrderService.approve_design_order_services(fake_db, 18, 7)

        self.assertEqual(result["approvalStatus"], "pending")
        self.assertEqual(request.workflow_instance_id, 8801)
        self.assertEqual(request.approval_status, "pending")
        start_process.assert_awaited_once()
        fake_db.commit.assert_awaited_once()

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
