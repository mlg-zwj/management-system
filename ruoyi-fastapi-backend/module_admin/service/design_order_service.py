from datetime import datetime
from decimal import Decimal
import json

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.purchase_request_detail_scrap_decision_dao import PurchaseRequestDetailScrapDecisionDao
from module_admin.dao.design_order_draft_dao import DesignOrderDraftDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.scrap_inventory_dao import ScrapInventoryDao
from module_admin.dao.scrap_inventory_flow_dao import ScrapInventoryFlowDao
from module_admin.dao.workflow_dao import WorkflowDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_request_detail_scrap_decision_do import PurchaseRequestDetailScrapDecision
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.scrap_inventory_do import ScrapInventory
from module_admin.entity.do.scrap_inventory_flow_do import ScrapInventoryFlow
from module_admin.entity.do.purchase_supplier_arrival_confirm_do import (
    PurchaseSupplierArrivalConfirm,
    PurchaseSupplierArrivalConfirmDetail,
)
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
    PurchaseSupplierDeliveryException,
)
from module_admin.entity.do.workflow_do import ProcessInstance, TodoTask
from module_admin.entity.vo.design_order_vo import (
    DesignOrderDetailModel,
    DesignOrderItemDetailModel,
    DesignOrderItemScrapDecisionModel,
    DesignOrderItemUpdateModel,
    DesignOrderModel,
    DesignOrderPageQueryModel,
    DesignOrderStageNodeModel,
    DesignOrderSummaryModel,
)
from module_admin.entity.vo.workflow_vo import StartProcessModel
from module_admin.entity.vo.workflow_vo import ApproveModel
from module_admin.service.material_service import MaterialService
from module_admin.service.design_agent_sync_service import DesignAgentSyncService
from module_admin.service.procurement_agent_intake_task_sync_service import (
    ProcurementAgentIntakeTaskSyncService,
)
from module_admin.service.purchase_supplier_ai_dispatch_lifecycle_service import (
    PurchaseSupplierAiDispatchLifecycleService,
)
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from module_admin.service.workflow_service import WorkflowService


class DesignOrderService:
    LEGACY_DESIGN_APPROVAL_PROCESS_CODE = "design_order_approval"
    DESIGN_NEW_MODEL_PROCESS_CODE = "design_new_model_approval"
    DESIGN_MODIFY_MODEL_PROCESS_CODE = "design_modify_model_approval"
    DESIGN_TEMPLATE_PROCESS_CODES = {
        DESIGN_NEW_MODEL_PROCESS_CODE,
        DESIGN_MODIFY_MODEL_PROCESS_CODE,
    }

    CATEGORY_LABELS = {
        "steel": "钢料",
        "hardware": "五金",
    }

    CHANGE_SUBTYPE_LABELS = {
        "design": "设计异常",
        "machining": "加工异常",
        "outsource": "外协异常",
        "assembly": "组立异常",
        "trial": "试模异常",
        "other": "其他异常",
    }

    UNIFIED_STAGE_DEFINITIONS = [
        ("upload_import", "上传导入"),
        ("approval_confirm", "审批确认"),
        ("split_group", "拆单分组"),
        ("supplier_decision", "供应商决策"),
        ("place_order", "下单"),
        ("follow_up", "跟单催货"),
        ("shipping_logistics", "发货物流"),
        ("receiving_inspection", "收货验收"),
        ("finish_inbound", "完工入库"),
    ]

    DIRECT_EDITABLE_STAGES = {"upload_import", "approval_confirm", "split_group", "supplier_decision"}
    SUPPLIER_COMMUNICATION_STAGES = {"place_order", "follow_up"}
    SHIPPING_LOCKED_STAGES = {"shipping_logistics", "receiving_inspection", "finish_inbound", "cancelled"}
    SCRAP_DECISION_LABELS = {
        "use": "已使用闲置料",
        "partial": "已部分使用闲置料",
        "skip": "不使用闲置料",
    }
    SCRAP_DECISION_USED_LABELS = {
        "use": "已使用闲置料",
        "partial": "已部分使用闲置料",
    }

    @staticmethod
    def _to_number(value) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _clean_text(cls, value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @classmethod
    async def _notify_agent_design_status(
        cls,
        request: PurchaseRequest | None,
        *,
        status: str,
        comment: str | None = None,
    ) -> None:
        if request is None:
            return
        await DesignAgentSyncService.notify_design_status(
            {
                "status": status,
                "requestId": getattr(request, "id", None),
                "designOrderId": getattr(request, "id", None),
                "requestNo": getattr(request, "request_no", None),
                "orderNo": getattr(request, "request_no", None),
                "moldNo": getattr(request, "mold_no", None),
                "comment": comment,
                "reason": comment,
            }
        )

    @classmethod
    async def _notify_agent_procurement_task_deleted(
        cls,
        request: PurchaseRequest | None,
        *,
        status: str,
        reason: str | None = None,
    ) -> None:
        if request is None:
            return
        await ProcurementAgentIntakeTaskSyncService.notify_task_deleted(
            {
                "requestId": getattr(request, "id", None),
                "externalRequestId": getattr(request, "id", None),
                "requestNo": getattr(request, "request_no", None),
                "requestKey": f"purchase-approval:{getattr(request, 'id', '')}",
                "status": status,
                "reason": reason,
            },
            status=status,
        )

    @classmethod
    def _match_text(cls, value) -> str:
        return str(value or "").strip().lower()

    @classmethod
    def _to_decimal(cls, value) -> Decimal:
        try:
            return Decimal(str(value or 0))
        except Exception:
            return Decimal("0")

    @classmethod
    def _format_size(cls, row: dict) -> str:
        values = [row.get("length"), row.get("width"), row.get("height")]
        if not any(value not in (None, "") for value in values):
            return "-"
        parts = []
        for value in values:
            number_value = cls._to_decimal(value)
            text = format(number_value, "f")
            if "." in text:
                text = text.rstrip("0").rstrip(".")
            parts.append(text or "0")
        return "x".join(parts)

    @classmethod
    def _identity_fields_match(cls, detail: dict, scrap: ScrapInventory) -> bool:
        detail_no = cls._match_text(detail.get("material_no"))
        scrap_no = cls._match_text(getattr(scrap, "material_no", None))
        if detail_no and scrap_no:
            return detail_no == scrap_no

        detail_name = cls._match_text(detail.get("material_name"))
        scrap_name = cls._match_text(getattr(scrap, "material_name", None))
        if detail_name and scrap_name and detail_name != scrap_name:
            return False

        detail_spec = cls._match_text(detail.get("specification"))
        scrap_spec = cls._match_text(getattr(scrap, "specification", None))
        if detail_spec and scrap_spec and detail_spec != scrap_spec:
            return False

        detail_mark = cls._match_text(detail.get("material_mark"))
        scrap_mark = cls._match_text(getattr(scrap, "material_mark", None))
        if detail_mark and scrap_mark and detail_mark != scrap_mark:
            return False

        return bool((detail_name and scrap_name) or (detail_spec and scrap_spec) or (detail_mark and scrap_mark))

    @classmethod
    def _steel_material_mark_match(cls, detail: dict, scrap: ScrapInventory) -> bool:
        detail_mark = cls._match_text(detail.get("material_mark"))
        scrap_mark = cls._match_text(getattr(scrap, "material_mark", None))
        return bool(detail_mark and scrap_mark and detail_mark == scrap_mark)

    @classmethod
    def _steel_size_covers(cls, detail: dict, scrap: ScrapInventory) -> bool:
        for field in ("length", "width", "height"):
            required_value = cls._to_decimal(detail.get(field))
            if required_value <= 0:
                continue
            scrap_value = cls._to_decimal(getattr(scrap, field, None))
            if scrap_value < required_value:
                return False
        return True

    @classmethod
    def _build_scrap_match_payload(cls, detail: dict, scraps: list[ScrapInventory]) -> dict:
        material_category = MaterialService.normalize_material_category(detail.get("material_category"))
        matched_candidates: list[dict] = []
        for scrap in scraps:
            if cls._to_decimal(getattr(scrap, "available_quantity", None)) <= 0:
                continue
            if MaterialService.normalize_material_category(getattr(scrap, "material_category", None)) != material_category:
                continue
            if material_category == MaterialService.MATERIAL_CATEGORY_STEEL:
                if not cls._steel_material_mark_match(detail, scrap):
                    continue
                if not cls._steel_size_covers(detail, scrap):
                    continue
            elif not cls._identity_fields_match(detail, scrap):
                continue

            available_quantity = cls._to_decimal(getattr(scrap, "available_quantity", None))
            requested_quantity = cls._to_decimal(detail.get("quantity"))
            suggested_quantity = min(available_quantity, requested_quantity) if requested_quantity > 0 else available_quantity
            matched_candidates.append(
                {
                    "id": getattr(scrap, "id", None),
                    "scrapNo": getattr(scrap, "scrap_no", None),
                    "scrapCategory": getattr(scrap, "scrap_category", None),
                    "materialNo": getattr(scrap, "material_no", None),
                    "materialName": getattr(scrap, "material_name", None),
                    "materialMark": getattr(scrap, "material_mark", None),
                    "specification": getattr(scrap, "specification", None),
                    "availableQuantity": float(available_quantity),
                    "suggestedQuantity": float(suggested_quantity),
                    "size": cls._format_size(
                        {
                            "length": getattr(scrap, "length", None),
                            "width": getattr(scrap, "width", None),
                            "height": getattr(scrap, "height", None),
                        }
                    ),
                    "matchNote": (
                        f"钢料尺寸可覆盖：闲置料{cls._format_size({'length': getattr(scrap, 'length', None), 'width': getattr(scrap, 'width', None), 'height': getattr(scrap, 'height', None)})}"
                        f" >= 需求{cls._format_size(detail)}"
                        if material_category == MaterialService.MATERIAL_CATEGORY_STEEL
                        else "五金字段匹配"
                    ),
                }
            )

        matched_candidates.sort(key=lambda item: item.get("availableQuantity") or 0, reverse=True)
        if not matched_candidates:
            return {
                "scrap_match_available": False,
                "scrap_match_summary": None,
                "scrap_match_candidates": [],
            }

        total_available = sum(float(item.get("availableQuantity") or 0) for item in matched_candidates)
        return {
            "scrap_match_available": True,
            "scrap_match_summary": f"有{len(matched_candidates)}条闲置料可匹配，可用数量{total_available:g}，请确认是否使用闲置料后再下单",
            "scrap_match_candidates": matched_candidates[:3],
        }

    @classmethod
    def _find_scrap_by_id(cls, scraps: list[ScrapInventory] | None, scrap_inventory_id) -> ScrapInventory | None:
        if scrap_inventory_id in (None, ""):
            return None
        try:
            target_id = int(scrap_inventory_id)
        except (TypeError, ValueError):
            return None
        for scrap in scraps or []:
            try:
                if int(getattr(scrap, "id", 0) or 0) == target_id:
                    return scrap
            except (TypeError, ValueError):
                continue
        return None

    @classmethod
    async def _load_available_scraps_for_detail_rows(
        cls, db: AsyncSession, detail_rows: list[dict]
    ) -> list[ScrapInventory]:
        categories = {
            MaterialService.normalize_material_category(row.get("material_category"))
            for row in detail_rows
            if cls._to_number(row.get("ordered_quantity")) <= 0
        }
        categories = {
            category
            for category in categories
            if category in {MaterialService.MATERIAL_CATEGORY_STEEL, MaterialService.MATERIAL_CATEGORY_HARDWARE}
        }
        if not categories:
            return []
        rows = (
            await db.execute(
                select(ScrapInventory).where(
                    ScrapInventory.is_deleted == 0,
                    ScrapInventory.status == "available",
                    ScrapInventory.available_quantity > 0,
                    ScrapInventory.material_category.in_(categories),
                )
            )
        ).scalars().all()
        return list(rows)

    @classmethod
    def _extract_sheet_type(cls, source_type: str | None) -> str:
        raw = str(source_type or "").strip().lower()
        return raw.split(":", 1)[0] if raw else ""

    @classmethod
    def _build_type_label(cls, source_type: str | None) -> str:
        return cls.CATEGORY_LABELS.get(cls._extract_sheet_type(source_type), "-")

    @classmethod
    def _build_source_label(
        cls,
        source_type: str | None,
        change_reason_type: str | None,
        change_reason_sub_type: str | None,
    ) -> str:
        raw_source_type = str(source_type or "").strip().lower()
        change_type = str(change_reason_type or "").strip().upper()
        change_sub_type = str(change_reason_sub_type or "").strip().lower()

        if raw_source_type.endswith(":change_submit"):
            if change_type == "CUSTOMER_ECN":
                return "客户设变"
            if change_type == "PROCESS_ABNORMAL":
                return cls.CHANGE_SUBTYPE_LABELS.get(change_sub_type, "过程异常")
            if change_type == "PROCESS_IMPROVE":
                return "制程改善"
            return "变更"
        if raw_source_type.endswith(":append_request"):
            return "追加"
        return "首批"

    @classmethod
    def _build_amount_display(cls, total_amount: Decimal | float | int | None) -> str:
        if total_amount is None:
            return "-"
        amount = float(total_amount)
        return "-" if abs(amount) < 0.000001 else f"{amount:.2f}"

    @classmethod
    def _build_stage_progress_payload(
        cls,
        *,
        request_status: int | None,
        split_group_count: int | None,
        supplier_decision_done: bool,
        purchase_order_count: int | None,
        accepted_order_count: int | None,
        delivery_count: int | None,
        arrival_count: int | None,
        inbound_count: int | None,
    ) -> dict:
        purchase_order_count = int(purchase_order_count or 0)
        delivery_count = int(delivery_count or 0)
        arrival_count = int(arrival_count or 0)
        inbound_count = int(inbound_count or 0)
        completion_flags = {
            "upload_import": True,
            "approval_confirm": int(request_status or 0) >= 1,
            "split_group": int(split_group_count or 0) > 0,
            "supplier_decision": supplier_decision_done or purchase_order_count > 0,
            "place_order": purchase_order_count > 0,
            "follow_up": delivery_count > 0 or arrival_count > 0 or inbound_count > 0,
            "shipping_logistics": arrival_count > 0 or inbound_count > 0,
            "receiving_inspection": inbound_count > 0,
            "finish_inbound": inbound_count > 0,
        }

        current_stage_code = None
        current_stage_label = None
        nodes: list[dict] = []
        current_found = False
        for index, (code, label) in enumerate(cls.UNIFIED_STAGE_DEFINITIONS, start=1):
            completed = completion_flags.get(code, False)
            if completed:
                status = "completed"
            elif not current_found:
                status = "current"
                current_found = True
                current_stage_code = code
                current_stage_label = label
            else:
                status = "pending"
            nodes.append(
                DesignOrderStageNodeModel(
                    code=code,
                    label=label,
                    step=index,
                    status=status,
                ).model_dump(by_alias=True)
            )

        if current_stage_code is None:
            current_stage_code = "finish_inbound"
            current_stage_label = "完工入库"

        return {
            "currentStageCode": current_stage_code,
            "currentStageLabel": current_stage_label,
            "nodes": nodes,
        }

    @classmethod
    def _progress_from_persisted_snapshot(cls, row: dict) -> dict | None:
        stage_snapshot = row.get("stage_snapshot")
        current_stage_code = row.get("current_stage_code")
        if not stage_snapshot or not current_stage_code or not isinstance(stage_snapshot, dict):
            return None

        raw_nodes = list(stage_snapshot.get("nodes", []))
        node_map = {
            str(node.get("code") or "").strip(): node
            for node in raw_nodes
            if str(node.get("code") or "").strip()
        }

        nodes: list[dict] = []
        for index, (code, label) in enumerate(cls.UNIFIED_STAGE_DEFINITIONS, start=1):
            raw_node = node_map.get(code, {})
            status = str(raw_node.get("status") or "").strip()
            completed = bool(raw_node.get("completed"))
            if not status:
                if completed:
                    status = "completed"
                elif code == current_stage_code:
                    status = "current"
                else:
                    status = "pending"
            nodes.append(
                DesignOrderStageNodeModel(
                    code=code,
                    label=str(raw_node.get("label") or label),
                    step=index,
                    status=status,
                ).model_dump(by_alias=True)
            )

        current_stage_label = next(
            (
                str(node.get("label"))
                for node in nodes
                if str(node.get("code") or "").strip() == str(current_stage_code).strip()
            ),
            UnifiedProcurementFlowService.stage_label(str(current_stage_code)) or str(current_stage_code),
        )
        return {
            "currentStageCode": current_stage_code,
            "currentStageLabel": current_stage_label,
            "nodes": nodes,
        }

    @classmethod
    def _build_live_stage_progress_payload(cls, row: dict) -> dict:
        return cls._build_stage_progress_payload(
            request_status=row.get("status"),
            split_group_count=row.get("split_group_count"),
            supplier_decision_done=bool(row.get("supplier_decision_done")),
            purchase_order_count=row.get("purchase_order_count"),
            accepted_order_count=row.get("accepted_order_count"),
            delivery_count=row.get("delivery_count"),
            arrival_count=row.get("arrival_count"),
            inbound_count=row.get("inbound_count"),
        )

    @classmethod
    def _resolve_stage_progress_payload(cls, row: dict) -> dict:
        snapshot_payload = cls._progress_from_persisted_snapshot(row)
        return snapshot_payload or cls._build_live_stage_progress_payload(row)

    @classmethod
    def _resolve_order_status_label(cls, row: dict, progress_payload: dict | None = None) -> str:
        if str(row.get("approval_status") or "").strip() == "rejected":
            return "已驳回"
        if int(row.get("status") or 0) == 4:
            return "已取消"
        if row.get("current_stage_code") and row.get("stage_snapshot"):
            label = (progress_payload or {}).get("currentStageLabel")
            return str(label or "").strip() or str(
                UnifiedProcurementFlowService.stage_label(row.get("current_stage_code")) or row.get("current_stage_code")
            )
        return cls._build_order_status_label(
            request_status=row.get("status"),
            purchase_order_count=row.get("purchase_order_count"),
            accepted_order_count=row.get("accepted_order_count"),
            delivery_count=row.get("delivery_count"),
            arrival_count=row.get("arrival_count"),
            inbound_count=row.get("inbound_count"),
        )

    @classmethod
    def _can_design_approve(cls, row: dict) -> bool:
        if int(row.get("status") or 0) != 0:
            return False
        approval_status = str(row.get("approval_status") or "").strip()
        if approval_status in {"pending", "approved", "design_approved", "converted", "cancelled"}:
            return False
        if int(row.get("purchase_order_count") or 0) > 0:
            return False
        return True

    @classmethod
    def _resolve_design_approval_process_code(cls, design_order_type: str | None) -> str:
        normalized = str(design_order_type or "").strip()
        if not normalized:
            return cls.LEGACY_DESIGN_APPROVAL_PROCESS_CODE
        if normalized == "new_model":
            return cls.DESIGN_NEW_MODEL_PROCESS_CODE
        return cls.DESIGN_MODIFY_MODEL_PROCESS_CODE

    @classmethod
    def _can_design_approve_for_user(
        cls,
        row: dict,
        *,
        user_id: int | None = None,
        is_admin: bool = False,
    ) -> bool:
        if not cls._can_design_approve(row):
            return False
        if is_admin:
            return True
        assignee_ids = row.get("pending_approval_assignee_ids")
        if assignee_ids is None:
            return True
        if user_id is None:
            return False
        try:
            current_user_id = int(user_id)
        except (TypeError, ValueError):
            return False
        normalized_assignee_ids = set()
        for item in assignee_ids:
            if item in (None, ""):
                continue
            try:
                normalized_assignee_ids.add(int(item))
            except (TypeError, ValueError):
                continue
        return current_user_id in normalized_assignee_ids

    @classmethod
    def _build_order_status_label(
        cls,
        *,
        request_status: int | None,
        purchase_order_count: int | None,
        accepted_order_count: int | None,
        delivery_count: int | None,
        arrival_count: int | None,
        inbound_count: int | None,
    ) -> str:
        if int(request_status or 0) == 4:
            return "已取消"
        if int(inbound_count or 0) > 0:
            return "完工入库"
        if int(arrival_count or 0) > 0:
            return "收货验收"
        if int(delivery_count or 0) > 0:
            return "发货物流"
        if int(accepted_order_count or 0) > 0:
            return "跟单中"
        if int(purchase_order_count or 0) > 0:
            return "已下单"
        return "待下单"

    @classmethod
    def _build_item_status_label(
        cls,
        *,
        ordered_quantity: float | int | Decimal | None,
        inbound_quantity: float | int | Decimal | None,
        arrival_confirmed_quantity: float | int | Decimal | None,
        has_supplier_exception: bool,
    ) -> str:
        if has_supplier_exception:
            return "异常中"
        if cls._to_number(inbound_quantity) > 0:
            return "已入库"
        if cls._to_number(arrival_confirmed_quantity) > 0:
            return "已收货"
        if cls._to_number(ordered_quantity) > 0:
            return "跟单中"
        return "待下单"

    @classmethod
    def _build_detail_summary(cls, item_rows: list[dict]) -> dict:
        completed_count = 0
        tracking_count = 0
        arrived_count = 0
        pending_order_count = 0

        for item in item_rows:
            status_label = str(item.get("statusLabel") or "").strip()
            if status_label == "已入库":
                completed_count += 1
            elif status_label in {"跟单中", "异常中"}:
                tracking_count += 1
            elif status_label in {"已收货", "已发货"}:
                arrived_count += 1
            elif status_label == "待下单":
                pending_order_count += 1

        return DesignOrderSummaryModel(
            completed_count=completed_count,
            tracking_count=tracking_count,
            arrived_count=arrived_count,
            pending_order_count=pending_order_count,
            total_count=len(item_rows),
        ).model_dump(by_alias=True)

    @classmethod
    def _resolve_item_editability(cls, current_stage_code: str | None) -> dict:
        stage_code = str(current_stage_code or "").strip()
        if stage_code in cls.DIRECT_EDITABLE_STAGES:
            return {"editable": True, "editBlockedReason": None}
        if stage_code in cls.SUPPLIER_COMMUNICATION_STAGES:
            return {"editable": False, "editBlockedReason": "当前阶段请先联系供应商沟通修改"}
        if stage_code in cls.SHIPPING_LOCKED_STAGES:
            return {"editable": False, "editBlockedReason": "发货后禁止修改"}
        return {"editable": False, "editBlockedReason": "当前阶段不允许修改"}

    @classmethod
    def _effective_item_stage_code(cls, request_stage_code: str | None, row: dict) -> str | None:
        if cls._to_number(row.get("ordered_quantity")) <= 0:
            return "supplier_decision"
        return request_stage_code

    @classmethod
    def _serialize_item_detail(
        cls,
        row: dict,
        *,
        seq: int,
        request_stage_code: str | None,
        scraps: list[ScrapInventory] | None = None,
        scrap_decision: PurchaseRequestDetailScrapDecision | None = None,
    ) -> dict:
        effective_stage_code = cls._effective_item_stage_code(request_stage_code, row)
        editability = cls._resolve_item_editability(effective_stage_code)
        status_label = row.get("status_label") or cls._build_item_status_label(
            ordered_quantity=row.get("ordered_quantity"),
            inbound_quantity=row.get("inbound_quantity"),
            arrival_confirmed_quantity=row.get("arrival_confirmed_quantity"),
            has_supplier_exception=bool(row.get("has_supplier_exception")),
        )
        if (
            scrap_decision
            and getattr(scrap_decision, "status", None) == "used"
            and cls._to_number(row.get("ordered_quantity")) <= 0
        ):
            status_label = "已用闲置"
        if (
            scrap_decision
            and getattr(scrap_decision, "status", None) == "active"
            and cls._to_number(getattr(scrap_decision, "purchase_quantity_after_deduction", None)) <= 0
            and cls._to_number(row.get("ordered_quantity")) <= 0
        ):
            status_label = "已用闲置"
        scrap_match_payload = (
            cls._build_scrap_match_payload(row, scraps or [])
            if cls._to_number(row.get("ordered_quantity")) <= 0
            and getattr(scrap_decision, "status", None) != "used"
            else {
                "scrap_match_available": False,
                "scrap_match_summary": None,
                "scrap_match_candidates": [],
            }
        )
        selected_scrap = cls._find_scrap_by_id(
            scraps,
            getattr(scrap_decision, "scrap_inventory_id", None),
        )
        return DesignOrderItemDetailModel(
            id=row.get("id"),
            seq=seq,
            material_no=row.get("material_no"),
            material_name=row.get("material_name"),
            material_mark=row.get("material_mark"),
            specification=row.get("specification"),
            material_category=row.get("material_category"),
            length=cls._to_number(row.get("length")) if row.get("length") is not None else None,
            width=cls._to_number(row.get("width")) if row.get("width") is not None else None,
            height=cls._to_number(row.get("height")) if row.get("height") is not None else None,
            quantity=cls._to_number(row.get("quantity")),
            status_label=status_label,
            supplier_name=row.get("supplier_name"),
            editable=editability["editable"],
            edit_blocked_reason=editability["editBlockedReason"],
            modify_reason=row.get("design_change_impact_note"),
            request_stage_code=effective_stage_code,
            scrap_decision_id=getattr(scrap_decision, "id", None),
            scrap_decision=getattr(scrap_decision, "decision", None),
            scrap_decision_status=getattr(scrap_decision, "status", None),
            scrap_decision_label=(
                cls.SCRAP_DECISION_USED_LABELS.get(getattr(scrap_decision, "decision", None), None)
                if scrap_decision and getattr(scrap_decision, "status", None) == "used"
                else
                cls.SCRAP_DECISION_LABELS.get(getattr(scrap_decision, "decision", None), None)
                if scrap_decision and getattr(scrap_decision, "status", None) in {"active", "skipped"}
                else None
            ),
            scrap_inventory_id=getattr(scrap_decision, "scrap_inventory_id", None),
            scrap_inventory_no=(
                getattr(selected_scrap, "scrap_no", None) or getattr(selected_scrap, "material_no", None)
            ),
            scrap_inventory_name=getattr(selected_scrap, "material_name", None),
            scrap_inventory_specification=getattr(selected_scrap, "specification", None),
            scrap_reserved_quantity=(
                cls._to_number(getattr(scrap_decision, "used_quantity", None))
                if scrap_decision
                else None
            ),
            purchase_quantity_after_deduction=(
                cls._to_number(getattr(scrap_decision, "purchase_quantity_after_deduction", None))
                if scrap_decision
                else None
            ),
            **scrap_match_payload,
        ).model_dump(by_alias=True)

    @classmethod
    def _serialize_design_order_row(
        cls,
        row: dict,
        *,
        user_id: int | None = None,
        is_admin: bool = False,
    ) -> dict:
        request_id = row.get("id")
        request_no = row.get("request_no")
        source_type = row.get("source_type")
        progress_payload = cls._resolve_stage_progress_payload(row)
        total_amount = row.get("total_amount")
        source_label = cls._build_source_label(
            source_type,
            row.get("change_reason_type"),
            row.get("change_reason_sub_type"),
        )

        return DesignOrderModel(
            id=request_id,
            request_id=request_id,
            order_no=request_no,
            request_no=request_no,
            mold_no=row.get("mold_no") or "-",
            type_label=cls._build_type_label(source_type),
            item_count=max(0, int(row.get("detail_count") or 0) - int(row.get("idle_covered_count") or 0)),
            source_type=source_label,
            source_label=source_label,
            status_label=cls._resolve_order_status_label(row, progress_payload),
            approval_status=row.get("approval_status"),
            current_stage_code=progress_payload.get("currentStageCode"),
            can_design_approve=cls._can_design_approve_for_user(
                row,
                user_id=user_id,
                is_admin=is_admin,
            ),
            purchase_order_count=int(row.get("purchase_order_count") or 0),
            total_amount=float(total_amount) if total_amount is not None else None,
            amount_display=cls._build_amount_display(total_amount),
            created_at=row.get("created_at"),
        ).model_dump(by_alias=True)

    @classmethod
    async def _query_design_order_rows(
        cls,
        db: AsyncSession,
        query_object: DesignOrderPageQueryModel,
        is_page: bool,
    ) -> PageModel | list[dict]:
        detail_subquery = (
            select(
                PurchaseRequestDetail.request_id.label("request_id"),
                func.count(PurchaseRequestDetail.id).label("detail_count"),
                func.max(PurchaseRequestDetail.mold_no).label("mold_no"),
            )
            .group_by(PurchaseRequestDetail.request_id)
            .subquery()
        )
        idle_covered_subquery = (
            select(
                PurchaseRequestDetail.request_id.label("request_id"),
                func.count(func.distinct(PurchaseRequestDetail.id)).label("idle_covered_count"),
            )
            .select_from(PurchaseRequestDetail)
            .join(
                PurchaseRequestDetailScrapDecision,
                PurchaseRequestDetailScrapDecision.request_detail_id == PurchaseRequestDetail.id,
            )
            .where(
                PurchaseRequestDetailScrapDecision.status.in_(["active", "used"]),
                PurchaseRequestDetailScrapDecision.purchase_quantity_after_deduction <= 0,
            )
            .group_by(PurchaseRequestDetail.request_id)
            .subquery()
        )
        order_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(PurchaseOrder.id).label("purchase_order_count"),
                func.sum(case((PurchaseOrder.supplier_confirm_status == 1, 1), else_=0)).label("accepted_order_count"),
            )
            .where(or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0))
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        split_subquery = (
            select(
                PurchaseRequestSplitGroup.request_id.label("request_id"),
                func.count(PurchaseRequestSplitGroup.id).label("split_group_count"),
                func.sum(
                    case(
                        (
                            or_(
                                PurchaseRequestSplitGroup.decision_confirmed_at.is_not(None),
                                PurchaseRequestSplitGroup.supplier_id.is_not(None),
                                PurchaseRequestSplitGroup.final_confirmed_price.is_not(None),
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ).label("supplier_decision_done_count"),
            )
            .where(or_(PurchaseRequestSplitGroup.is_deleted.is_(None), PurchaseRequestSplitGroup.is_deleted == 0))
            .group_by(PurchaseRequestSplitGroup.request_id)
            .subquery()
        )
        delivery_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(func.distinct(PurchaseSupplierDelivery.id)).label("delivery_count"),
            )
            .select_from(PurchaseSupplierDelivery)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
            .where(
                or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
            )
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        arrival_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(func.distinct(PurchaseSupplierArrivalConfirm.id)).label("arrival_count"),
            )
            .select_from(PurchaseSupplierArrivalConfirm)
            .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierArrivalConfirm.delivery_id)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
            .where(
                or_(PurchaseSupplierArrivalConfirm.is_deleted.is_(None), PurchaseSupplierArrivalConfirm.is_deleted == 0),
                or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
            )
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        inbound_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(func.distinct(MaterialInbound.id)).label("inbound_count"),
            )
            .select_from(MaterialInbound)
            .join(PurchaseOrder, PurchaseOrder.id == MaterialInbound.order_id)
            .where(
                or_(MaterialInbound.is_deleted.is_(None), MaterialInbound.is_deleted == 0),
                or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
            )
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        pending_approval_task_subquery = (
            select(
                ProcessInstance.business_id.label("request_id"),
                func.array_agg(TodoTask.assignee_id).label("pending_approval_assignee_ids"),
            )
            .select_from(ProcessInstance)
            .join(TodoTask, TodoTask.instance_id == ProcessInstance.id)
            .where(
                ProcessInstance.business_type == "design_order",
                ProcessInstance.status == "pending",
                ProcessInstance.is_deleted == 0,
                TodoTask.status == "pending",
                TodoTask.is_deleted == 0,
            )
            .group_by(ProcessInstance.business_id)
            .subquery()
        )

        base_query = (
            select(
                PurchaseRequest.id,
                PurchaseRequest.request_no,
                PurchaseRequest.status,
                PurchaseRequest.approval_status,
                PurchaseRequest.source_type,
                PurchaseRequest.change_reason_type,
                PurchaseRequest.change_reason_sub_type,
                PurchaseRequest.total_amount,
                PurchaseRequest.created_at,
                PurchaseRequest.current_stage_code,
                PurchaseRequest.stage_snapshot,
                PurchaseRequest.abnormal_flag,
                PurchaseRequest.abnormal_reason,
                func.coalesce(detail_subquery.c.detail_count, 0).label("detail_count"),
                func.coalesce(idle_covered_subquery.c.idle_covered_count, 0).label("idle_covered_count"),
                detail_subquery.c.mold_no.label("mold_no"),
                func.coalesce(order_subquery.c.purchase_order_count, 0).label("purchase_order_count"),
                func.coalesce(order_subquery.c.accepted_order_count, 0).label("accepted_order_count"),
                func.coalesce(split_subquery.c.split_group_count, 0).label("split_group_count"),
                (func.coalesce(split_subquery.c.supplier_decision_done_count, 0) > 0).label("supplier_decision_done"),
                func.coalesce(delivery_subquery.c.delivery_count, 0).label("delivery_count"),
                func.coalesce(arrival_subquery.c.arrival_count, 0).label("arrival_count"),
                func.coalesce(inbound_subquery.c.inbound_count, 0).label("inbound_count"),
                pending_approval_task_subquery.c.pending_approval_assignee_ids,
            )
            .outerjoin(detail_subquery, detail_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(idle_covered_subquery, idle_covered_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(order_subquery, order_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(split_subquery, split_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(delivery_subquery, delivery_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(arrival_subquery, arrival_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(inbound_subquery, inbound_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(pending_approval_task_subquery, pending_approval_task_subquery.c.request_id == PurchaseRequest.id)
            .where(
                and_(
                    PurchaseRequest.source_system == "design_upload",
                    or_(PurchaseRequest.is_deleted.is_(None), PurchaseRequest.is_deleted == 0),
                )
            )
        )

        keyword = str(query_object.keyword or "").strip()
        if keyword:
            like_value = f"%{keyword}%"
            base_query = base_query.where(
                or_(
                    PurchaseRequest.request_no.ilike(like_value),
                    func.coalesce(detail_subquery.c.mold_no, "").ilike(like_value),
                )
            )

        if bool(getattr(query_object, "design_todo_only", False)):
            base_query = base_query.where(
                and_(
                    or_(PurchaseRequest.status.is_(None), PurchaseRequest.status == 0),
                    or_(
                        PurchaseRequest.approval_status.is_(None),
                        PurchaseRequest.approval_status == "design_pending",
                    ),
                    func.coalesce(order_subquery.c.purchase_order_count, 0) == 0,
                )
            )

        status = str(query_object.status or "").strip()
        if status:
            status_cases = {
                "待下单": and_(
                    func.coalesce(order_subquery.c.purchase_order_count, 0) == 0,
                    PurchaseRequest.status != 4,
                ),
                "跟单催货": func.coalesce(order_subquery.c.accepted_order_count, 0) > 0,
                "跟单中": func.coalesce(order_subquery.c.accepted_order_count, 0) > 0,
                "已下单": and_(
                    func.coalesce(order_subquery.c.purchase_order_count, 0) > 0,
                    func.coalesce(order_subquery.c.accepted_order_count, 0) == 0,
                ),
                "发货物流": and_(
                    func.coalesce(delivery_subquery.c.delivery_count, 0) > 0,
                    func.coalesce(arrival_subquery.c.arrival_count, 0) == 0,
                    func.coalesce(inbound_subquery.c.inbound_count, 0) == 0,
                ),
                "收货验收": and_(
                    func.coalesce(arrival_subquery.c.arrival_count, 0) > 0,
                    func.coalesce(inbound_subquery.c.inbound_count, 0) == 0,
                ),
                "完工入库": func.coalesce(inbound_subquery.c.inbound_count, 0) > 0,
                "已取消": PurchaseRequest.status == 4,
            }
            condition = status_cases.get(status)
            if condition is not None:
                base_query = base_query.where(condition)

        base_query = base_query.order_by(PurchaseRequest.created_at.desc(), PurchaseRequest.id.desc())

        if not is_page:
            result = await db.execute(base_query)
            return [dict(row._mapping) for row in result.all()]

        count_subquery = base_query.subquery()
        total_result = await db.execute(select(func.count()).select_from(count_subquery))
        total = int(total_result.scalar() or 0)

        paged_query = base_query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
        row_result = await db.execute(paged_query)
        rows = [dict(row._mapping) for row in row_result.all()]
        return PageModel(
            rows=rows,
            pageNum=query_object.page_num,
            pageSize=query_object.page_size,
            total=total,
            hasNext=query_object.page_num * query_object.page_size < total,
        )

    @classmethod
    async def _query_design_order_detail_header(cls, db: AsyncSession, request_id: int) -> dict | None:
        detail_subquery = (
            select(
                PurchaseRequestDetail.request_id.label("request_id"),
                func.count(PurchaseRequestDetail.id).label("detail_count"),
                func.max(PurchaseRequestDetail.mold_no).label("mold_no"),
            )
            .group_by(PurchaseRequestDetail.request_id)
            .subquery()
        )
        idle_covered_subquery = (
            select(
                PurchaseRequestDetail.request_id.label("request_id"),
                func.count(func.distinct(PurchaseRequestDetail.id)).label("idle_covered_count"),
            )
            .select_from(PurchaseRequestDetail)
            .join(
                PurchaseRequestDetailScrapDecision,
                PurchaseRequestDetailScrapDecision.request_detail_id == PurchaseRequestDetail.id,
            )
            .where(
                PurchaseRequestDetailScrapDecision.status.in_(["active", "used"]),
                PurchaseRequestDetailScrapDecision.purchase_quantity_after_deduction <= 0,
            )
            .group_by(PurchaseRequestDetail.request_id)
            .subquery()
        )
        split_subquery = (
            select(
                PurchaseRequestSplitGroup.request_id.label("request_id"),
                func.count(PurchaseRequestSplitGroup.id).label("split_group_count"),
                func.sum(
                    case(
                        (
                            or_(
                                PurchaseRequestSplitGroup.decision_confirmed_at.is_not(None),
                                PurchaseRequestSplitGroup.supplier_id.is_not(None),
                                PurchaseRequestSplitGroup.final_confirmed_price.is_not(None),
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ).label("supplier_decision_done_count"),
            )
            .where(or_(PurchaseRequestSplitGroup.is_deleted.is_(None), PurchaseRequestSplitGroup.is_deleted == 0))
            .group_by(PurchaseRequestSplitGroup.request_id)
            .subquery()
        )
        order_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(PurchaseOrder.id).label("purchase_order_count"),
                func.sum(case((PurchaseOrder.supplier_confirm_status == 1, 1), else_=0)).label("accepted_order_count"),
            )
            .where(or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0))
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        delivery_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(func.distinct(PurchaseSupplierDelivery.id)).label("delivery_count"),
            )
            .select_from(PurchaseSupplierDelivery)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
            .where(
                or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
            )
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        arrival_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(func.distinct(PurchaseSupplierArrivalConfirm.id)).label("arrival_count"),
            )
            .select_from(PurchaseSupplierArrivalConfirm)
            .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierArrivalConfirm.delivery_id)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
            .where(
                or_(PurchaseSupplierArrivalConfirm.is_deleted.is_(None), PurchaseSupplierArrivalConfirm.is_deleted == 0),
                or_(PurchaseSupplierDelivery.is_deleted.is_(None), PurchaseSupplierDelivery.is_deleted == 0),
                or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
            )
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        inbound_subquery = (
            select(
                PurchaseOrder.request_id.label("request_id"),
                func.count(func.distinct(MaterialInbound.id)).label("inbound_count"),
            )
            .select_from(MaterialInbound)
            .join(PurchaseOrder, PurchaseOrder.id == MaterialInbound.order_id)
            .where(
                or_(MaterialInbound.is_deleted.is_(None), MaterialInbound.is_deleted == 0),
                or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
            )
            .group_by(PurchaseOrder.request_id)
            .subquery()
        )
        pending_approval_task_subquery = (
            select(
                ProcessInstance.business_id.label("request_id"),
                func.array_agg(TodoTask.assignee_id).label("pending_approval_assignee_ids"),
            )
            .select_from(ProcessInstance)
            .join(TodoTask, TodoTask.instance_id == ProcessInstance.id)
            .where(
                ProcessInstance.business_type == "design_order",
                ProcessInstance.status == "pending",
                ProcessInstance.is_deleted == 0,
                TodoTask.status == "pending",
                TodoTask.is_deleted == 0,
            )
            .group_by(ProcessInstance.business_id)
            .subquery()
        )

        result = await db.execute(
            select(
                PurchaseRequest.id,
                PurchaseRequest.request_no,
                PurchaseRequest.status,
                PurchaseRequest.approval_status,
                PurchaseRequest.source_type,
                PurchaseRequest.change_reason_type,
                PurchaseRequest.change_reason_sub_type,
                PurchaseRequest.total_amount,
                PurchaseRequest.created_at,
                PurchaseRequest.current_stage_code,
                PurchaseRequest.stage_snapshot,
                PurchaseRequest.abnormal_flag,
                PurchaseRequest.abnormal_reason,
                func.coalesce(detail_subquery.c.detail_count, 0).label("detail_count"),
                func.coalesce(idle_covered_subquery.c.idle_covered_count, 0).label("idle_covered_count"),
                detail_subquery.c.mold_no.label("mold_no"),
                func.coalesce(split_subquery.c.split_group_count, 0).label("split_group_count"),
                (func.coalesce(split_subquery.c.supplier_decision_done_count, 0) > 0).label("supplier_decision_done"),
                func.coalesce(order_subquery.c.purchase_order_count, 0).label("purchase_order_count"),
                func.coalesce(order_subquery.c.accepted_order_count, 0).label("accepted_order_count"),
                func.coalesce(delivery_subquery.c.delivery_count, 0).label("delivery_count"),
                func.coalesce(arrival_subquery.c.arrival_count, 0).label("arrival_count"),
                func.coalesce(inbound_subquery.c.inbound_count, 0).label("inbound_count"),
                pending_approval_task_subquery.c.pending_approval_assignee_ids,
            )
            .outerjoin(detail_subquery, detail_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(idle_covered_subquery, idle_covered_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(split_subquery, split_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(order_subquery, order_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(delivery_subquery, delivery_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(arrival_subquery, arrival_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(inbound_subquery, inbound_subquery.c.request_id == PurchaseRequest.id)
            .outerjoin(pending_approval_task_subquery, pending_approval_task_subquery.c.request_id == PurchaseRequest.id)
            .where(
                PurchaseRequest.id == request_id,
                PurchaseRequest.source_system == "design_upload",
                or_(PurchaseRequest.is_deleted.is_(None), PurchaseRequest.is_deleted == 0),
            )
        )
        row = result.mappings().first()
        return dict(row) if row else None

    @classmethod
    async def _query_design_order_detail_rows(cls, db: AsyncSession, request_id: int) -> list[dict]:
        order_detail_subquery = (
            select(
                PurchaseOrderDetail.request_detail_id.label("request_detail_id"),
                func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label("ordered_quantity"),
            )
            .select_from(PurchaseOrderDetail)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
            .where(or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0))
            .group_by(PurchaseOrderDetail.request_detail_id)
            .subquery()
        )
        arrival_detail_subquery = (
            select(
                PurchaseOrderDetail.request_detail_id.label("request_detail_id"),
                func.coalesce(func.sum(PurchaseSupplierArrivalConfirmDetail.confirmed_arrival_qty), 0).label(
                    "arrival_confirmed_quantity"
                ),
            )
            .select_from(PurchaseSupplierArrivalConfirmDetail)
            .join(
                PurchaseSupplierDeliveryDetail,
                PurchaseSupplierDeliveryDetail.id == PurchaseSupplierArrivalConfirmDetail.delivery_detail_id,
            )
            .join(PurchaseOrderDetail, PurchaseOrderDetail.id == PurchaseSupplierDeliveryDetail.purchase_order_detail_id)
            .group_by(PurchaseOrderDetail.request_detail_id)
            .subquery()
        )
        inbound_detail_subquery = (
            select(
                PurchaseOrderDetail.request_detail_id.label("request_detail_id"),
                func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0).label("inbound_quantity"),
            )
            .select_from(MaterialInboundDetail)
            .join(PurchaseOrderDetail, PurchaseOrderDetail.id == MaterialInboundDetail.order_detail_id)
            .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
            .where(
                or_(MaterialInbound.is_deleted.is_(None), MaterialInbound.is_deleted == 0),
                MaterialInbound.status == 1,
            )
            .group_by(PurchaseOrderDetail.request_detail_id)
            .subquery()
        )
        exception_subquery = (
            select(
                PurchaseOrderDetail.request_detail_id.label("request_detail_id"),
                func.count(PurchaseSupplierDeliveryException.id).label("exception_count"),
            )
            .select_from(PurchaseSupplierDeliveryException)
            .join(PurchaseOrderDetail, PurchaseOrderDetail.id == PurchaseSupplierDeliveryException.purchase_order_detail_id)
            .group_by(PurchaseOrderDetail.request_detail_id)
            .subquery()
        )

        rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.id,
                    PurchaseRequestDetail.material_no,
                    PurchaseRequestDetail.material_name,
                    PurchaseRequestDetail.material_mark,
                    PurchaseRequestDetail.specification,
                    PurchaseRequestDetail.material_category,
                    PurchaseRequestDetail.length,
                    PurchaseRequestDetail.width,
                    PurchaseRequestDetail.height,
                    PurchaseRequestDetail.design_change_impact_note,
                    PurchaseRequestDetail.quantity,
                    PurchaseRequestDetail.supplier_name,
                    func.coalesce(order_detail_subquery.c.ordered_quantity, 0).label("ordered_quantity"),
                    func.coalesce(arrival_detail_subquery.c.arrival_confirmed_quantity, 0).label(
                        "arrival_confirmed_quantity"
                    ),
                    func.coalesce(inbound_detail_subquery.c.inbound_quantity, 0).label("inbound_quantity"),
                    (func.coalesce(exception_subquery.c.exception_count, 0) > 0).label("has_supplier_exception"),
                )
                .select_from(PurchaseRequestDetail)
                .outerjoin(order_detail_subquery, order_detail_subquery.c.request_detail_id == PurchaseRequestDetail.id)
                .outerjoin(arrival_detail_subquery, arrival_detail_subquery.c.request_detail_id == PurchaseRequestDetail.id)
                .outerjoin(inbound_detail_subquery, inbound_detail_subquery.c.request_detail_id == PurchaseRequestDetail.id)
                .outerjoin(exception_subquery, exception_subquery.c.request_detail_id == PurchaseRequestDetail.id)
                .where(PurchaseRequestDetail.request_id == request_id)
                .order_by(PurchaseRequestDetail.id.asc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _query_design_order_item_for_update(cls, db: AsyncSession, detail_id: int) -> dict | None:
        if hasattr(db, "get") and not hasattr(db, "execute"):
            detail = await db.get(PurchaseRequestDetail, detail_id)
            if not detail:
                return None
            request = getattr(detail, "request", None)
            return {
                "detail": detail,
                "request_stage_code": getattr(request, "current_stage_code", None),
                "source_system": getattr(request, "source_system", None),
            }

        result = await db.execute(
            select(
                PurchaseRequestDetail,
                PurchaseRequest.current_stage_code.label("request_stage_code"),
                PurchaseRequest.source_system.label("source_system"),
            )
            .join(PurchaseRequest, PurchaseRequest.id == PurchaseRequestDetail.request_id)
            .where(PurchaseRequestDetail.id == detail_id)
        )
        row = result.first()
        if not row:
            return None
        return {
            "detail": row[0],
            "request_stage_code": row.request_stage_code,
            "source_system": row.source_system,
        }

    @classmethod
    def _loads_json(cls, value, default):
        if value in (None, ""):
            return default
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(str(value))
        except Exception:
            return default

    @classmethod
    def _draft_status_label(cls, status: str | None) -> str:
        return {
            "pending": "审批确认",
            "approved": "已审批",
            "converted": "已转采购",
            "rejected": "已驳回",
            "cancelled": "已取消",
        }.get(str(status or "").strip(), "审批确认")

    @classmethod
    def _serialize_design_order_draft_row(cls, draft) -> dict:
        parsed_rows = cls._loads_json(getattr(draft, "parsed_payload_json", None), [])
        draft_id = int(getattr(draft, "id", 0) or 0)
        source_type = getattr(draft, "sheet_type", None)
        status = getattr(draft, "status", None)
        converted_request_no = getattr(draft, "converted_request_no", None)
        display_no = converted_request_no or getattr(draft, "draft_no", None)
        return DesignOrderModel(
            id=draft_id,
            request_id=draft_id,
            order_no=display_no,
            request_no=converted_request_no,
            mold_no=getattr(draft, "mold_code", None) or "-",
            type_label=cls._build_type_label(source_type),
            item_count=len(parsed_rows or []),
            source_type=cls._build_source_label(source_type, None, None),
            source_label=cls._build_source_label(source_type, None, None),
            status_label=cls._draft_status_label(status),
            approval_status=status,
            purchase_order_count=0,
            total_amount=0,
            amount_display="-",
            created_at=getattr(draft, "created_at", None),
        ).model_dump(by_alias=True)

    @classmethod
    def _build_draft_match_row(cls, row: dict, sheet_type: str | None, seq: int) -> dict:
        material_category = (
            MaterialService.MATERIAL_CATEGORY_STEEL
            if str(sheet_type or "").strip().lower() == "steel"
            else MaterialService.MATERIAL_CATEGORY_HARDWARE
        )
        return {
            "id": seq,
            "material_no": str(row.get("item_code_full") or row.get("materialNo") or "").strip() or None,
            "material_name": str(row.get("item_name") or row.get("materialName") or "").strip() or None,
            "material_mark": str(row.get("material_mark") or "").strip() or None,
            "specification": str(row.get("spec_raw") or row.get("specification") or "").strip() or None,
            "material_category": material_category,
            "length": row.get("length"),
            "width": row.get("width"),
            "height": row.get("height"),
            "quantity": row.get("qty", row.get("quantity")),
            "ordered_quantity": 0,
        }

    @classmethod
    def _serialize_draft_preview_item(
        cls,
        row: dict,
        seq: int,
        *,
        sheet_type: str | None = None,
        scraps: list[ScrapInventory] | None = None,
    ) -> dict:
        match_row = cls._build_draft_match_row(row, sheet_type, seq)
        scrap_match_payload = cls._build_scrap_match_payload(match_row, scraps or [])
        scrap_decision = str(row.get("_scrap_decision") or "").strip().lower()
        scrap_decision_status = str(row.get("_scrap_decision_status") or "").strip().lower()
        scrap_decision_label = (
            cls.SCRAP_DECISION_LABELS.get(scrap_decision)
            if scrap_decision_status in {"active", "skipped"}
            else None
        )
        remaining_quantity = match_row.get("quantity")
        if scrap_decision_status == "active":
            remaining_quantity = row.get("_scrap_purchase_quantity_after_deduction")
        status_label = "待审批"
        if scrap_decision_status == "active" and cls._to_number(remaining_quantity) <= 0:
            status_label = "已用闲置"
        selected_scrap = cls._find_scrap_by_id(scraps, row.get("_scrap_inventory_id"))
        return DesignOrderItemDetailModel(
            id=seq,
            seq=seq,
            material_no=match_row.get("material_no"),
            material_name=match_row.get("material_name"),
            material_mark=match_row.get("material_mark"),
            specification=match_row.get("specification"),
            material_category=match_row.get("material_category"),
            length=match_row.get("length"),
            width=match_row.get("width"),
            height=match_row.get("height"),
            quantity=remaining_quantity,
            status_label=status_label,
            supplier_name=None,
            editable=False,
            edit_blocked_reason="设计主管审批通过后才允许进入采购流程",
            request_stage_code="approval_confirm",
            scrap_decision=scrap_decision or None,
            scrap_decision_status=scrap_decision_status or None,
            scrap_decision_label=scrap_decision_label,
            scrap_inventory_id=row.get("_scrap_inventory_id"),
            scrap_inventory_no=(
                getattr(selected_scrap, "scrap_no", None) or getattr(selected_scrap, "material_no", None)
            ),
            scrap_inventory_name=getattr(selected_scrap, "material_name", None),
            scrap_inventory_specification=getattr(selected_scrap, "specification", None),
            scrap_reserved_quantity=cls._to_number(row.get("_scrap_reserved_quantity")),
            purchase_quantity_after_deduction=cls._to_number(row.get("_scrap_purchase_quantity_after_deduction")),
            is_draft_item=True,
            **scrap_match_payload,
        ).model_dump(by_alias=True)

    @classmethod
    async def _build_draft_detail_payload(cls, db: AsyncSession, draft) -> dict:
        parsed_rows = cls._loads_json(getattr(draft, "parsed_payload_json", None), [])
        sheet_type = getattr(draft, "sheet_type", None)
        draft_match_rows = [
            cls._build_draft_match_row(row, sheet_type, index)
            for index, row in enumerate(parsed_rows or [], start=1)
        ]
        available_scraps = await cls._load_available_scraps_for_detail_rows(db, draft_match_rows)
        pending_order_count = 0
        for row in parsed_rows or []:
            if str(row.get("_scrap_decision_status") or "").strip().lower() != "active":
                pending_order_count += 1
            elif cls._to_number(row.get("_scrap_purchase_quantity_after_deduction")) > 0:
                pending_order_count += 1
        nodes = [
            DesignOrderStageNodeModel(code="upload_import", label="上传导入", step=1, status="completed"),
            DesignOrderStageNodeModel(code="approval_confirm", label="审批确认", step=2, status="current"),
            DesignOrderStageNodeModel(code="split_group", label="拆单分组", step=3, status="pending"),
            DesignOrderStageNodeModel(code="supplier_decision", label="供应商决策", step=4, status="pending"),
            DesignOrderStageNodeModel(code="place_order", label="下单", step=5, status="pending"),
            DesignOrderStageNodeModel(code="follow_up", label="跟单催货", step=6, status="pending"),
            DesignOrderStageNodeModel(code="shipping_logistics", label="发货物流", step=7, status="pending"),
            DesignOrderStageNodeModel(code="receiving_inspection", label="收货验收", step=8, status="pending"),
            DesignOrderStageNodeModel(code="finish_inbound", label="完工入库", step=9, status="pending"),
        ]
        status = getattr(draft, "status", None)
        detail_model = DesignOrderDetailModel(
            request_id=int(getattr(draft, "id", 0) or 0),
            order_no=getattr(draft, "converted_request_no", None) or getattr(draft, "draft_no", None),
            mold_no=getattr(draft, "mold_code", None) or "-",
            type_label=cls._build_type_label(sheet_type),
            source_label=cls._build_source_label(sheet_type, None, None),
            current_status_label=cls._draft_status_label(status),
            current_stage_code="approval_confirm",
            current_stage_label="审批确认",
            approval_status=status,
            can_design_approve=status == "pending",
            converted_request_id=getattr(draft, "converted_request_id", None),
            converted_request_no=getattr(draft, "converted_request_no", None),
            created_at=getattr(draft, "created_at", None),
            nodes=nodes,
            summary=DesignOrderSummaryModel(
                pending_order_count=pending_order_count,
                total_count=len(parsed_rows or []),
            ),
            items=[
                DesignOrderItemDetailModel.model_validate(
                    cls._serialize_draft_preview_item(row, index, sheet_type=sheet_type, scraps=available_scraps)
                )
                for index, row in enumerate(parsed_rows or [], start=1)
            ],
        )
        return detail_model.model_dump(by_alias=True)

    @classmethod
    async def _release_draft_row_scrap_reservation(
        cls,
        db: AsyncSession,
        row: dict,
        user_id: int | None,
        *,
        draft_id: int,
        release_reason: str,
    ) -> None:
        if str(row.get("_scrap_decision_status") or "").strip().lower() != "active":
            return
        scrap_inventory_id = row.get("_scrap_inventory_id")
        used_quantity = cls._to_decimal(row.get("_scrap_reserved_quantity"))
        if scrap_inventory_id is None or used_quantity <= 0:
            return
        scrap = await ScrapInventoryDao.get_by_id_for_update(db, int(scrap_inventory_id))
        if not scrap:
            return
        before_available = cls._to_decimal(getattr(scrap, "available_quantity", None))
        before_reserved = cls._to_decimal(getattr(scrap, "reserved_quantity", None))
        after_available = before_available + used_quantity
        after_reserved = max(Decimal("0"), before_reserved - used_quantity)
        await ScrapInventoryDao.edit(
            db,
            int(scrap.id),
            {
                "available_quantity": after_available,
                "reserved_quantity": after_reserved,
                "status": "available",
                "updated_by": user_id,
                "updated_at": datetime.now(),
            },
        )
        await ScrapInventoryFlowDao.add(
            db,
            ScrapInventoryFlow(
                scrap_inventory_id=int(scrap.id),
                flow_type="release",
                quantity=used_quantity,
                before_quantity=before_available,
                after_quantity=after_available,
                business_type="design_order_draft",
                business_id=draft_id,
                remark=release_reason,
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )

    @classmethod
    def _clear_draft_row_scrap_decision(cls, row: dict) -> None:
        for key in (
            "_scrap_decision",
            "_scrap_decision_status",
            "_scrap_inventory_id",
            "_scrap_reserved_quantity",
            "_scrap_purchase_quantity_after_deduction",
            "_scrap_matched_quantity",
            "_scrap_match_note",
        ):
            row.pop(key, None)

    @classmethod
    async def save_draft_scrap_decision_services(
        cls,
        db: AsyncSession,
        draft_id: int,
        seq: int,
        decision_model: DesignOrderItemScrapDecisionModel,
        user_id: int | None,
    ) -> dict:
        draft = await DesignOrderDraftDao.get_draft_by_id(db, draft_id)
        if not draft or getattr(draft, "status", None) != "pending":
            raise ServiceException(message="设计草稿不存在或当前状态不能选择闲置料")
        rows = cls._loads_json(getattr(draft, "parsed_payload_json", None), [])
        row_index = int(seq) - 1
        if row_index < 0 or row_index >= len(rows):
            raise ServiceException(message="设计草稿明细不存在")

        row = rows[row_index]
        await cls._release_draft_row_scrap_reservation(
            db,
            row,
            user_id,
            draft_id=int(draft_id),
            release_reason="重新选择设计草稿闲置料",
        )
        cls._clear_draft_row_scrap_decision(row)

        decision = str(decision_model.decision or "").strip().lower()
        match_row = cls._build_draft_match_row(row, getattr(draft, "sheet_type", None), int(seq))
        detail_quantity = cls._to_decimal(match_row.get("quantity"))
        if detail_quantity <= 0:
            raise ServiceException(message="明细数量必须大于0")

        if decision in {"skip", "none", "no_use"}:
            row.update(
                {
                    "_scrap_decision": "skip",
                    "_scrap_decision_status": "skipped",
                    "_scrap_reserved_quantity": 0,
                    "_scrap_purchase_quantity_after_deduction": float(detail_quantity),
                    "_scrap_match_note": cls._clean_text(decision_model.match_note) or "不使用闲置料",
                }
            )
            await DesignOrderDraftDao.update_draft(
                db,
                int(draft_id),
                {
                    "parsed_payload_json": json.dumps(rows, ensure_ascii=False),
                    "updated_by": user_id,
                    "updated_at": datetime.now(),
                },
            )
            await db.commit()
            return {"draftId": int(draft_id), "seq": int(seq), "decision": "skip", "status": "skipped"}

        if decision not in {"use", "partial"}:
            raise ServiceException(message="闲置料决策只能是使用、部分使用或不使用")
        if decision_model.scrap_inventory_id is None:
            raise ServiceException(message="请选择闲置库存")

        scrap = await ScrapInventoryDao.get_by_id_for_update(db, int(decision_model.scrap_inventory_id))
        if not scrap or getattr(scrap, "status", None) not in {"available", "reserved"}:
            raise ServiceException(message="闲置库存不存在或不可用")
        match_payload = cls._build_scrap_match_payload(match_row, [scrap])
        if not match_payload.get("scrap_match_available"):
            raise ServiceException(message="所选闲置库存与当前明细不匹配")

        available_quantity = cls._to_decimal(getattr(scrap, "available_quantity", None))
        used_quantity = (
            cls._to_decimal(decision_model.used_quantity)
            if decision_model.used_quantity is not None
            else detail_quantity
        )
        if used_quantity <= 0:
            raise ServiceException(message="使用闲置料数量必须大于0")
        if used_quantity > detail_quantity:
            raise ServiceException(message="使用闲置料数量不能超过需求数量")
        if used_quantity > available_quantity:
            raise ServiceException(message="使用闲置料数量不能超过闲置库存可用数量")
        if decision == "use" and used_quantity < detail_quantity:
            raise ServiceException(message="完全使用闲置料必须覆盖需求数量，数量不足请选择部分使用")

        before_available = available_quantity
        before_reserved = cls._to_decimal(getattr(scrap, "reserved_quantity", None))
        after_available = before_available - used_quantity
        after_reserved = before_reserved + used_quantity
        await ScrapInventoryDao.edit(
            db,
            int(scrap.id),
            {
                "available_quantity": after_available,
                "reserved_quantity": after_reserved,
                "status": "reserved" if after_available <= 0 else "available",
                "updated_by": user_id,
                "updated_at": datetime.now(),
            },
        )
        await ScrapInventoryFlowDao.add(
            db,
            ScrapInventoryFlow(
                scrap_inventory_id=int(scrap.id),
                flow_type="reserve",
                quantity=used_quantity,
                before_quantity=before_available,
                after_quantity=after_available,
                business_type="design_order_draft",
                business_id=int(draft_id),
                remark=cls._clean_text(decision_model.match_note) or f"设计草稿占用闲置料: row {seq}",
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )

        purchase_quantity_after_deduction = max(Decimal("0"), detail_quantity - used_quantity)
        row.update(
            {
                "_scrap_decision": decision,
                "_scrap_decision_status": "active",
                "_scrap_inventory_id": int(scrap.id),
                "_scrap_reserved_quantity": float(used_quantity),
                "_scrap_purchase_quantity_after_deduction": float(purchase_quantity_after_deduction),
                "_scrap_matched_quantity": float(available_quantity),
                "_scrap_match_note": cls._clean_text(decision_model.match_note),
            }
        )
        await DesignOrderDraftDao.update_draft(
            db,
            int(draft_id),
            {
                "parsed_payload_json": json.dumps(rows, ensure_ascii=False),
                "updated_by": user_id,
                "updated_at": datetime.now(),
            },
        )
        await db.commit()
        return {
            "draftId": int(draft_id),
            "seq": int(seq),
            "decision": decision,
            "status": "active",
            "usedQuantity": float(used_quantity),
            "purchaseQuantityAfterDeduction": float(purchase_quantity_after_deduction),
        }

    @classmethod
    async def release_draft_scrap_decision_services(
        cls,
        db: AsyncSession,
        draft_id: int,
        seq: int,
        user_id: int | None,
    ) -> dict:
        draft = await DesignOrderDraftDao.get_draft_by_id(db, draft_id)
        if not draft or getattr(draft, "status", None) != "pending":
            raise ServiceException(message="设计草稿不存在或当前状态不能释放闲置料")
        rows = cls._loads_json(getattr(draft, "parsed_payload_json", None), [])
        row_index = int(seq) - 1
        if row_index < 0 or row_index >= len(rows):
            raise ServiceException(message="设计草稿明细不存在")
        row = rows[row_index]
        active = str(row.get("_scrap_decision_status") or "").strip().lower() == "active"
        if active:
            await cls._release_draft_row_scrap_reservation(
                db,
                row,
                user_id,
                draft_id=int(draft_id),
                release_reason="取消设计草稿闲置料选择",
            )
        cls._clear_draft_row_scrap_decision(row)
        await DesignOrderDraftDao.update_draft(
            db,
            int(draft_id),
            {
                "parsed_payload_json": json.dumps(rows, ensure_ascii=False),
                "updated_by": user_id,
                "updated_at": datetime.now(),
            },
        )
        await db.commit()
        return {"draftId": int(draft_id), "seq": int(seq), "released": active}

    @classmethod
    async def _create_scrap_decisions_from_draft_rows(
        cls,
        db: AsyncSession,
        rows: list[dict],
        details: list[PurchaseRequestDetail],
        user_id: int | None,
    ) -> int:
        created_count = 0
        for row, detail in zip(rows, details):
            detail_id = getattr(detail, "id", None)
            if detail_id is None:
                continue
            status = str(row.get("_scrap_decision_status") or "").strip().lower()
            decision = str(row.get("_scrap_decision") or "").strip().lower()
            detail_quantity = cls._to_decimal(getattr(detail, "quantity", None))
            if status == "skipped" and decision == "skip":
                await PurchaseRequestDetailScrapDecisionDao.add(
                    db,
                    PurchaseRequestDetailScrapDecision(
                        request_detail_id=int(detail_id),
                        scrap_inventory_id=None,
                        decision="skip",
                        matched_quantity=Decimal("0"),
                        used_quantity=Decimal("0"),
                        purchase_quantity_after_deduction=detail_quantity,
                        match_score=Decimal("0"),
                        match_note=cls._clean_text(row.get("_scrap_match_note")) or "不使用闲置料",
                        status="skipped",
                        created_by=user_id,
                        created_at=datetime.now(),
                    ),
                )
                created_count += 1
            elif status == "active" and decision in {"use", "partial"} and row.get("_scrap_inventory_id") is not None:
                await PurchaseRequestDetailScrapDecisionDao.add(
                    db,
                    PurchaseRequestDetailScrapDecision(
                        request_detail_id=int(detail_id),
                        scrap_inventory_id=int(row.get("_scrap_inventory_id")),
                        decision=decision,
                        matched_quantity=cls._to_decimal(row.get("_scrap_matched_quantity")),
                        used_quantity=cls._to_decimal(row.get("_scrap_reserved_quantity")),
                        purchase_quantity_after_deduction=cls._to_decimal(
                            row.get("_scrap_purchase_quantity_after_deduction")
                        ),
                        match_score=Decimal("100"),
                        match_note=cls._clean_text(row.get("_scrap_match_note")),
                        status="active",
                        created_by=user_id,
                        created_at=datetime.now(),
                    ),
                )
                created_count += 1
        return created_count

    @classmethod
    async def get_design_order_list_services(
        cls,
        db: AsyncSession,
        query_object: DesignOrderPageQueryModel,
        is_page: bool = False,
        user_id: int | None = None,
        is_admin: bool = False,
    ) -> PageModel | list[dict]:
        raw_result = await cls._query_design_order_rows(db, query_object, is_page)
        draft_rows = []
        if hasattr(db, "execute"):
            draft_result = await DesignOrderDraftDao.list_drafts(db, query_object, is_page=False)
            draft_rows = [
                cls._serialize_design_order_draft_row(draft)
                for draft in draft_result
                if getattr(draft, "status", None) in {"pending", "rejected", "cancelled"}
            ]
        if isinstance(raw_result, PageModel):
            raw_result.rows = draft_rows + [
                cls._serialize_design_order_row(row, user_id=user_id, is_admin=is_admin)
                for row in list(raw_result.rows or [])
            ]
            raw_result.total = int(raw_result.total or 0) + len(draft_rows)
            return raw_result
        return draft_rows + [
            cls._serialize_design_order_row(row, user_id=user_id, is_admin=is_admin)
            for row in raw_result
        ]

    @classmethod
    async def get_design_order_detail_services(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int | None = None,
        is_admin: bool = False,
    ) -> dict:
        if hasattr(db, "execute"):
            draft = await DesignOrderDraftDao.get_draft_by_id(db, request_id)
            if draft and getattr(draft, "status", None) in {"pending", "rejected", "cancelled"}:
                return await cls._build_draft_detail_payload(db, draft)
            if draft and getattr(draft, "status", None) == "converted" and getattr(draft, "converted_request_id", None):
                request_id = int(getattr(draft, "converted_request_id"))

        header = await cls._query_design_order_detail_header(db, request_id)
        if not header:
            raise ServiceException(message="设计订单不存在")

        detail_rows = await cls._query_design_order_detail_rows(db, request_id)
        progress_payload = cls._resolve_stage_progress_payload(header)
        available_scraps = await cls._load_available_scraps_for_detail_rows(db, detail_rows)
        latest_decisions = await PurchaseRequestDetailScrapDecisionDao.get_latest_by_detail_ids(
            db,
            [int(row["id"]) for row in detail_rows if row.get("id") is not None],
        )
        decision_map = {int(item.request_detail_id): item for item in latest_decisions}

        serialized_items = [
            cls._serialize_item_detail(
                row,
                seq=index,
                request_stage_code=progress_payload.get("currentStageCode"),
                scraps=available_scraps,
                scrap_decision=decision_map.get(int(row["id"])) if row.get("id") is not None else None,
            )
            for index, row in enumerate(detail_rows, start=1)
        ]

        detail_model = DesignOrderDetailModel(
            request_id=int(header.get("id")),
            order_no=header.get("request_no"),
            mold_no=header.get("mold_no") or "-",
            type_label=cls._build_type_label(header.get("source_type")),
            source_label=cls._build_source_label(
                header.get("source_type"),
                header.get("change_reason_type"),
                header.get("change_reason_sub_type"),
            ),
            current_status_label=cls._resolve_order_status_label(header, progress_payload),
            current_stage_code=progress_payload.get("currentStageCode"),
            current_stage_label=progress_payload.get("currentStageLabel"),
            approval_status=header.get("approval_status"),
            can_design_approve=cls._can_design_approve_for_user(
                header,
                user_id=user_id,
                is_admin=is_admin,
            ),
            abnormal_flag=bool(header.get("abnormal_flag")),
            abnormal_reason=header.get("abnormal_reason"),
            created_at=header.get("created_at"),
            nodes=[DesignOrderStageNodeModel.model_validate(node) for node in progress_payload.get("nodes", [])],
            summary=DesignOrderSummaryModel.model_validate(cls._build_detail_summary(serialized_items)),
            items=[DesignOrderItemDetailModel.model_validate(item) for item in serialized_items],
        )
        return detail_model.model_dump(by_alias=True)

    @classmethod
    async def approve_design_order_services(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int | None,
        user_name: str | None = None,
        is_admin: bool = False,
    ) -> dict:
        draft = await DesignOrderDraftDao.get_draft_by_id(db, request_id) if hasattr(db, "execute") else None
        if draft and getattr(draft, "status", None) == "pending":
            from module_admin.service.design_upload_import_service import DesignUploadImportService
            from module_admin.service.purchase_request_service import PurchaseRequestService

            preview_rows = cls._loads_json(getattr(draft, "parsed_payload_json", None), [])
            if not preview_rows:
                raise ServiceException(message="设计草稿明细为空，不能转采购申请")
            request_no = await PurchaseRequestService.generate_request_no(db)
            sheet_type = getattr(draft, "sheet_type", None)
            source_type = sheet_type
            remark = getattr(draft, "remark", None)
            if isinstance(remark, str) and "source_type=" in remark:
                source_type = remark.split("source_type=", 1)[1].split(";", 1)[0].strip() or source_type
            request = PurchaseRequest(
                request_no=request_no,
                request_type=1,
                title=f"{getattr(draft, 'mold_code', None) or 'UNKNOWN-MOLD'} design upload purchase request",
                status=0,
                applicant_id=getattr(draft, "created_by", None),
                applicant_name=str(getattr(draft, "created_by", None) or "设计上传"),
                design_order_type=getattr(draft, "design_order_type", None),
                change_reason_type="PROCESS_ABNORMAL" if getattr(draft, "design_order_sub_type", None) else None,
                change_reason_sub_type=getattr(draft, "design_order_sub_type", None),
                urgency_level=getattr(draft, "urgency_level", None),
                expected_date=getattr(draft, "expected_date", None),
                workflow_instance_id=None,
                approval_status=None,
                current_stage_code="approval_confirm",
                stage_snapshot=UnifiedProcurementFlowService._build_snapshot({"upload_import"}, "approval_confirm"),
                source_system="design_upload",
                source_type=source_type,
                source_file_name=getattr(draft, "file_name", None),
                tech_requirements=cls._loads_json(getattr(draft, "tech_requirements_json", None), None),
                remark=f"converted_from_draft={getattr(draft, 'draft_no', '')}",
                created_at=datetime.now(),
                created_by=getattr(draft, "created_by", None),
            )
            db.add(request)
            await db.flush()
            purchase_request_id = int(getattr(request, "id", 0) or 0)
            created_details = await DesignUploadImportService.create_request_details(
                db,
                purchase_request_id,
                request_no,
                getattr(draft, "mold_code", None),
                sheet_type,
                preview_rows,
                user_id,
            )
            await cls._create_scrap_decisions_from_draft_rows(db, preview_rows, created_details, user_id)
            now = datetime.now()
            instance = await WorkflowService.start_process_services(
                db,
                StartProcessModel(
                    process_code="purchase_request_approval",
                    business_type="purchase_request",
                    business_id=purchase_request_id,
                    business_no=request_no,
                    title=getattr(request, "title", None) or f"采购申请审批-{request_no}",
                ),
                user_id or int(getattr(request, "applicant_id", 0) or 0) or 0,
                str(user_id or getattr(request, "applicant_name", None) or "系统"),
            )
            request.approval_status = "pending"
            request.workflow_instance_id = instance.id
            request.current_stage_code = "approval_confirm"
            request.stage_snapshot = UnifiedProcurementFlowService._build_snapshot({"upload_import"}, "approval_confirm")
            request.updated_by = user_id
            request.updated_at = now
            await DesignOrderDraftDao.update_draft(
                db,
                int(getattr(draft, "id")),
                {
                    "status": "converted",
                    "approval_user_id": user_id,
                    "approval_time": now,
                    "converted_request_id": purchase_request_id,
                    "converted_request_no": request_no,
                    "updated_by": user_id,
                    "updated_at": now,
                },
            )
            await db.commit()
            return {"draftId": int(getattr(draft, "id")), "requestId": purchase_request_id, "requestNo": request_no, "approvalStatus": "pending"}

        header = await cls._query_design_order_detail_header(db, request_id)
        if not header:
            raise ServiceException(message="设计订单不存在")
        if not cls._can_design_approve(header):
            raise ServiceException(message="当前设计订单不能重复转采购审批")

        request = await db.get(PurchaseRequest, request_id)
        if not request or getattr(request, "source_system", None) != "design_upload":
            raise ServiceException(message="设计订单不存在")
        instance = await cls._ensure_design_approval_workflow(db, request, user_id, user_name)
        pending_tasks = await WorkflowDao.get_pending_tasks_by_instance(db, int(instance.id))
        current_user_task = next(
            (task for task in pending_tasks if int(getattr(task, "assignee_id", 0) or 0) == int(user_id or 0)),
            None,
        )
        approval_task = current_user_task or (pending_tasks[0] if is_admin and pending_tasks else None)
        if not approval_task:
            raise ServiceException(message="当前用户没有可处理的设计审批任务")
        await WorkflowService.approve_services(
            db,
            ApproveModel(task_id=int(approval_task.id), action="approve", comment="设计审批通过"),
            int(user_id or 0),
            str(user_name or user_id or "系统"),
            is_admin=is_admin,
        )
        await db.commit()
        return {"requestId": request_id, "approvalStatus": "pending", "workflowInstanceId": request.workflow_instance_id}

    @classmethod
    async def resubmit_design_order_services(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int | None,
        user_name: str | None = None,
    ) -> dict:
        draft = await DesignOrderDraftDao.get_draft_by_id(db, request_id) if hasattr(db, "execute") else None
        live_request_id = int(request_id)
        if draft:
            draft_status = str(getattr(draft, "status", None) or "").strip()
            converted_request_id = getattr(draft, "converted_request_id", None)
            if draft_status == "rejected":
                now = datetime.now()
                await DesignOrderDraftDao.update_draft(
                    db,
                    int(getattr(draft, "id")),
                    {
                        "status": "pending",
                        "reject_reason": None,
                        "approval_user_id": None,
                        "approval_user_name": None,
                        "approval_time": None,
                        "updated_by": user_id,
                        "updated_at": now,
                    },
                )
                await db.commit()
                await DesignAgentSyncService.notify_design_status(
                    {
                        "status": "resubmitted",
                        "requestId": getattr(draft, "id", None),
                        "designOrderId": getattr(draft, "id", None),
                        "requestNo": getattr(draft, "draft_no", None),
                        "orderNo": getattr(draft, "draft_no", None),
                    }
                )
                return {
                    "draftId": int(getattr(draft, "id")),
                    "approvalStatus": "pending",
                    "currentStageCode": "approval_confirm",
                }
            if draft_status == "converted" and converted_request_id:
                live_request_id = int(converted_request_id)
            elif draft_status:
                raise ServiceException(message="只有已驳回的设计草稿才能重新提交")

        request = await db.get(PurchaseRequest, live_request_id)
        if not request or getattr(request, "source_system", None) != "design_upload":
            raise ServiceException(message="设计订单不存在")
        if str(getattr(request, "approval_status", None) or "").strip() != "rejected":
            raise ServiceException(message="只有已驳回的设计订单才能重新提交")

        detail_ids = await cls._query_design_order_detail_ids(db, int(live_request_id))
        if await cls._has_purchase_order_details(db, detail_ids):
            raise ServiceException(message="已下单的设计订单不能重新提交")

        now = datetime.now()
        request.status = 0
        request.approval_status = "design_pending"
        request.approval_comment = None
        request.approval_id = None
        request.approval_name = None
        request.approval_time = None
        request.last_approval_time = None
        request.current_stage_code = "approval_confirm"
        request.stage_snapshot = UnifiedProcurementFlowService._build_snapshot(
            {"upload_import"},
            "approval_confirm",
        )
        request.updated_by = user_id
        request.updated_at = now

        instance = await cls._ensure_design_approval_workflow(db, request, user_id, user_name)
        request.workflow_instance_id = instance.id
        await db.commit()
        await cls._notify_agent_design_status(request, status="resubmitted")
        return {
            "requestId": int(live_request_id),
            "approvalStatus": "design_pending",
            "workflowInstanceId": int(instance.id),
            "currentStageCode": "approval_confirm",
        }

    @classmethod
    async def _ensure_design_approval_workflow(
        cls,
        db: AsyncSession,
        request: PurchaseRequest,
        user_id: int | None,
        user_name: str | None,
    ) -> ProcessInstance:
        request_id = int(getattr(request, "id", 0) or 0)
        instance = await WorkflowDao.get_process_instance_by_business(db, "design_order", request_id)
        if instance and getattr(instance, "status", None) == "pending":
            if getattr(request, "workflow_instance_id", None) != getattr(instance, "id", None):
                request.workflow_instance_id = instance.id
                request.updated_by = user_id
                request.updated_at = datetime.now()
            return instance
        process_code = cls._resolve_design_approval_process_code(getattr(request, "design_order_type", None))
        instance = await WorkflowService.start_process_services(
            db,
            StartProcessModel(
                process_code=process_code,
                business_type="design_order",
                business_id=request_id,
                business_no=getattr(request, "request_no", None),
                title=getattr(request, "title", None) or f"设计订单审批-{getattr(request, 'request_no', request_id)}",
            ),
            user_id or int(getattr(request, "applicant_id", 0) or 0) or 0,
            str(user_name or getattr(request, "applicant_name", None) or user_id or "系统"),
        )
        request.workflow_instance_id = instance.id
        request.updated_by = user_id
        request.updated_at = datetime.now()
        return instance

    @classmethod
    async def on_design_workflow_approved(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int,
        user_name: str,
        comment: str | None = None,
        process_code: str | None = None,
    ) -> None:
        request = await db.get(PurchaseRequest, int(request_id))
        if not request or getattr(request, "source_system", None) != "design_upload":
            raise ValueError("设计订单不存在")
        approval_status = str(getattr(request, "approval_status", None) or "").strip()
        if approval_status == "approved" and int(getattr(request, "status", 0) or 0) >= 1:
            return

        cls._mark_design_template_workflow_approved(request, user_id, user_name, comment)
        await cls._notify_agent_design_status(request, status="approval_approved", comment=comment)

    @classmethod
    async def on_design_manager_node_approved(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int,
        user_name: str,
        comment: str | None = None,
    ) -> None:
        request = await db.get(PurchaseRequest, int(request_id))
        if not request or getattr(request, "source_system", None) != "design_upload":
            raise ValueError("设计订单不存在")
        approval_status = str(getattr(request, "approval_status", None) or "").strip()
        if approval_status in {"approved", "design_approved", "converted"} or int(getattr(request, "status", 0) or 0) >= 1:
            return

        now = datetime.now()
        request.approval_status = "pending"
        request.approval_comment = comment
        request.last_approval_time = now
        request.current_stage_code = "approval_confirm"
        request.stage_snapshot = UnifiedProcurementFlowService._build_snapshot(
            {"upload_import"},
            "approval_confirm",
        )
        request.updated_by = user_id
        request.updated_at = now

    @classmethod
    def _mark_design_template_workflow_approved(
        cls,
        request: PurchaseRequest,
        user_id: int,
        user_name: str,
        comment: str | None = None,
    ) -> None:
        now = datetime.now()
        flow_fields = UnifiedProcurementFlowService.build_request_flow_fields(
            request_status=1,
            approval_status="approved",
            split_group_count=0,
            supplier_decision_done=False,
            purchase_order_count=0,
            accepted_order_count=0,
            delivery_count=0,
            arrival_count=0,
            inbound_count=0,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
        )
        request.status = 1
        request.approval_status = "approved"
        request.approval_comment = comment
        request.approval_id = user_id
        request.approval_name = user_name
        request.approval_time = now
        request.last_approval_time = now
        request.current_stage_code = flow_fields["current_stage_code"]
        request.stage_snapshot = flow_fields["stage_snapshot"]
        request.abnormal_flag = flow_fields["abnormal_flag"]
        request.abnormal_reason = flow_fields["abnormal_reason"]
        request.abnormal_note = flow_fields["abnormal_note"]
        request.updated_by = user_id
        request.updated_at = now

    @classmethod
    async def on_design_workflow_rejected(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int,
        user_name: str,
        comment: str | None = None,
    ) -> None:
        request = await db.get(PurchaseRequest, int(request_id))
        if not request or getattr(request, "source_system", None) != "design_upload":
            raise ValueError("设计订单不存在")
        now = datetime.now()
        reject_comment = (comment or "").strip() or "设计审批驳回"
        detail_ids = await cls._query_design_order_detail_ids(db, int(request_id))
        await cls._release_active_scrap_decisions_for_details(db, detail_ids, user_id)
        await PurchaseRequestSplitGroupDao.delete_groups_by_request_ids(db, [int(request_id)], operator_id=user_id)
        request.status = 4
        request.approval_status = "rejected"
        request.approval_comment = reject_comment
        request.approval_id = user_id
        request.approval_name = user_name
        request.approval_time = now
        request.last_approval_time = now
        request.current_stage_code = "cancelled"
        request.stage_snapshot = None
        request.updated_by = user_id
        request.updated_at = now
        await cls._notify_agent_design_status(request, status="approval_rejected", comment=reject_comment)
        await cls._notify_agent_procurement_task_deleted(
            request,
            status="rejected",
            reason=reject_comment,
        )

    @classmethod
    async def reject_design_order_services(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int | None,
        comment: str | None = None,
    ) -> dict:
        header = await cls._query_design_order_detail_header(db, request_id)
        if not header:
            raise ServiceException(message="设计订单不存在")
        if not cls._can_design_approve(header):
            raise ServiceException(message="当前设计订单不能驳回")

        request = await db.get(PurchaseRequest, request_id)
        if not request or getattr(request, "source_system", None) != "design_upload":
            raise ServiceException(message="设计订单不存在")

        detail_ids = await cls._query_design_order_detail_ids(db, int(request_id))
        if await cls._has_purchase_order_details(db, detail_ids):
            raise ServiceException(message="已下单的设计订单不能驳回")

        now = datetime.now()
        reject_comment = (comment or "").strip() or "设计主管驳回"
        released_count = await cls._release_active_scrap_decisions_for_details(db, detail_ids, user_id)
        closed_ai_dispatch_count = await PurchaseSupplierAiDispatchLifecycleService.close_dispatches_for_purchase_request(
            db,
            request_id=int(request_id),
            request_no=getattr(request, "request_no", None),
            closed_reason=reject_comment,
            operator_id=user_id,
        )
        await PurchaseRequestSplitGroupDao.delete_groups_by_request_ids(db, [int(request_id)], operator_id=user_id)
        cancelled_workflow_count = await cls._cancel_pending_workflows_for_request(db, int(request_id))

        request.status = 4
        request.approval_status = "rejected"
        request.approval_comment = reject_comment
        request.last_approval_time = now
        request.current_stage_code = "cancelled"
        request.stage_snapshot = None
        request.updated_by = user_id
        request.updated_at = now
        await db.commit()
        await cls._notify_agent_design_status(request, status="approval_rejected", comment=reject_comment)
        await cls._notify_agent_procurement_task_deleted(
            request,
            status="rejected",
            reason=reject_comment,
        )
        return {
            "requestId": int(request_id),
            "approvalStatus": "rejected",
            "comment": reject_comment,
            "releasedIdleDecisionCount": released_count,
            "cancelledWorkflowCount": cancelled_workflow_count,
            "closedAiDispatchCount": closed_ai_dispatch_count,
        }

    @classmethod
    async def _query_design_order_detail_ids(cls, db: AsyncSession, request_id: int) -> list[int]:
        result = await db.execute(
            select(PurchaseRequestDetail.id)
            .where(PurchaseRequestDetail.request_id == int(request_id))
            .order_by(PurchaseRequestDetail.id.asc())
        )
        return [int(item) for item in result.scalars().all() if item is not None]

    @classmethod
    async def _has_purchase_order_details(cls, db: AsyncSession, detail_ids: list[int]) -> bool:
        if not detail_ids:
            return False
        result = await db.execute(
            select(func.count(PurchaseOrderDetail.id))
            .select_from(PurchaseOrderDetail)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
            .where(
                PurchaseOrderDetail.request_detail_id.in_(detail_ids),
                or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
            )
        )
        return int(result.scalar() or 0) > 0

    @classmethod
    async def _release_active_scrap_decisions_for_details(
        cls,
        db: AsyncSession,
        detail_ids: list[int],
        user_id: int | None,
    ) -> int:
        active_decisions = await PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_ids(db, detail_ids)
        for decision in active_decisions:
            await cls._release_scrap_decision(db, decision, user_id, release_reason="设计订单删除释放闲置料占用")
        return len(active_decisions)

    @classmethod
    async def _cancel_pending_workflows_for_request(cls, db: AsyncSession, request_id: int) -> int:
        result = await db.execute(
            select(ProcessInstance).where(
                ProcessInstance.business_type.in_(("design_order", "purchase_request")),
                ProcessInstance.business_id == int(request_id),
                ProcessInstance.status == "pending",
                ProcessInstance.is_deleted == 0,
            )
        )
        instances = list(result.scalars().all())
        now = datetime.now()
        for instance in instances:
            instance.status = "cancelled"
            instance.end_time = now
            instance.updated_at = now
            await WorkflowDao.cancel_todo_tasks_by_instance(db, int(instance.id))
        return len(instances)

    @classmethod
    async def delete_design_order_services(
        cls,
        db: AsyncSession,
        request_id: int,
        user_id: int | None,
    ) -> dict:
        draft = await DesignOrderDraftDao.get_draft_by_id(db, request_id) if hasattr(db, "execute") else None
        if draft and getattr(draft, "status", None) in {"pending", "rejected", "cancelled"}:
            rows = cls._loads_json(getattr(draft, "parsed_payload_json", None), [])
            released_count = 0
            for row in rows:
                if str(row.get("_scrap_decision_status") or "").strip().lower() == "active":
                    await cls._release_draft_row_scrap_reservation(
                        db,
                        row,
                        user_id,
                        draft_id=int(request_id),
                        release_reason="设计草稿删除释放闲置料占用",
                    )
                    released_count += 1
            await DesignOrderDraftDao.update_draft(
                db,
                int(request_id),
                {
                    "status": "cancelled",
                    "parsed_payload_json": json.dumps(rows, ensure_ascii=False),
                    "updated_by": user_id,
                    "updated_at": datetime.now(),
                    "is_deleted": 1,
                },
            )
            await db.commit()
            return {
                "requestId": int(request_id),
                "deleted": True,
                "releasedIdleDecisionCount": released_count,
                "cancelledWorkflowCount": 0,
            }

        request = await db.get(PurchaseRequest, int(request_id))
        if (
            not request
            or getattr(request, "source_system", None) != "design_upload"
            or int(getattr(request, "is_deleted", 0) or 0) == 1
        ):
            raise ServiceException(message="设计订单不存在")

        detail_ids = await cls._query_design_order_detail_ids(db, int(request_id))
        if await cls._has_purchase_order_details(db, detail_ids):
            raise ServiceException(message="已下单的设计订单不能删除")

        released_count = await cls._release_active_scrap_decisions_for_details(db, detail_ids, user_id)
        closed_ai_dispatch_count = await PurchaseSupplierAiDispatchLifecycleService.close_dispatches_for_purchase_request(
            db,
            request_id=int(request_id),
            request_no=getattr(request, "request_no", None),
            closed_reason="设计订单删除",
            operator_id=user_id,
        )
        await PurchaseRequestSplitGroupDao.delete_groups_by_request_ids(db, [int(request_id)], operator_id=user_id)
        cancelled_workflow_count = await cls._cancel_pending_workflows_for_request(db, int(request_id))

        now = datetime.now()
        request.status = 4
        request.approval_status = "cancelled"
        request.approval_comment = "设计订单删除"
        request.last_approval_time = now
        request.current_stage_code = "cancelled"
        request.stage_snapshot = None
        request.is_deleted = 1
        request.updated_by = user_id
        request.updated_at = now
        await db.commit()
        await cls._notify_agent_procurement_task_deleted(
            request,
            status="deleted",
            reason="设计订单删除",
        )
        return {
            "requestId": int(request_id),
            "deleted": True,
            "releasedIdleDecisionCount": released_count,
            "cancelledWorkflowCount": cancelled_workflow_count,
            "closedAiDispatchCount": closed_ai_dispatch_count,
        }

    @classmethod
    def _build_detail_match_row_from_entity(cls, detail: PurchaseRequestDetail) -> dict:
        return {
            "id": getattr(detail, "id", None),
            "material_no": getattr(detail, "material_no", None),
            "material_name": getattr(detail, "material_name", None),
            "material_mark": getattr(detail, "material_mark", None),
            "specification": getattr(detail, "specification", None),
            "material_category": getattr(detail, "material_category", None),
            "length": getattr(detail, "length", None),
            "width": getattr(detail, "width", None),
            "height": getattr(detail, "height", None),
            "quantity": getattr(detail, "quantity", None),
            "ordered_quantity": getattr(detail, "ordered_quantity", None),
        }

    @classmethod
    async def _release_scrap_decision(
        cls,
        db: AsyncSession,
        decision: PurchaseRequestDetailScrapDecision,
        user_id: int | None,
        *,
        release_reason: str,
    ) -> None:
        used_quantity = cls._to_decimal(getattr(decision, "used_quantity", None))
        scrap_inventory_id = getattr(decision, "scrap_inventory_id", None)
        if scrap_inventory_id is not None and used_quantity > 0:
            scrap = await ScrapInventoryDao.get_by_id_for_update(db, int(scrap_inventory_id))
            if scrap:
                before_available = cls._to_decimal(getattr(scrap, "available_quantity", None))
                before_reserved = cls._to_decimal(getattr(scrap, "reserved_quantity", None))
                after_available = before_available + used_quantity
                after_reserved = max(Decimal("0"), before_reserved - used_quantity)
                await ScrapInventoryDao.edit(
                    db,
                    int(scrap.id),
                    {
                        "available_quantity": after_available,
                        "reserved_quantity": after_reserved,
                        "status": "available",
                        "updated_by": user_id,
                        "updated_at": datetime.now(),
                    },
                )
                await ScrapInventoryFlowDao.add(
                    db,
                    ScrapInventoryFlow(
                        scrap_inventory_id=int(scrap.id),
                        flow_type="release",
                        quantity=used_quantity,
                        before_quantity=before_available,
                        after_quantity=after_available,
                        business_type="purchase_request_detail",
                        business_id=getattr(decision, "request_detail_id", None),
                        remark=release_reason,
                        created_by=user_id,
                        created_at=datetime.now(),
                    ),
                )

        await PurchaseRequestDetailScrapDecisionDao.update_values(
            db,
            int(decision.id),
            {
                "status": "released",
                "updated_by": user_id,
                "updated_at": datetime.now(),
            },
        )

    @classmethod
    async def save_scrap_decision_services(
        cls,
        db: AsyncSession,
        detail_id: int,
        decision_model: DesignOrderItemScrapDecisionModel,
        user_id: int | None,
    ) -> dict:
        detail = await db.get(PurchaseRequestDetail, detail_id)
        if not detail:
            raise ServiceException(message="设计订单明细不存在")

        active_decision = await PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_id(db, detail_id)
        if active_decision:
            await cls._release_scrap_decision(db, active_decision, user_id, release_reason="重新选择闲置料决策")

        decision = str(decision_model.decision or "").strip().lower()
        detail_quantity = cls._to_decimal(getattr(detail, "quantity", None))
        if detail_quantity <= 0:
            raise ServiceException(message="明细数量必须大于0")
        ordered_quantity = cls._to_decimal(
            (
                await db.execute(
                    select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0))
                    .select_from(PurchaseOrderDetail)
                    .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
                    .where(
                        PurchaseOrderDetail.request_detail_id == detail_id,
                        or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    )
                )
            ).scalar()
        )
        if ordered_quantity > 0:
            raise ServiceException(message="已下单明细不能选择闲置料")

        if decision in {"skip", "none", "no_use"}:
            entity = await PurchaseRequestDetailScrapDecisionDao.add(
                db,
                PurchaseRequestDetailScrapDecision(
                    request_detail_id=detail_id,
                    scrap_inventory_id=None,
                    decision="skip",
                    matched_quantity=Decimal("0"),
                    used_quantity=Decimal("0"),
                    purchase_quantity_after_deduction=detail_quantity,
                    match_score=Decimal("0"),
                    match_note=cls._clean_text(decision_model.match_note) or "不使用闲置料",
                    status="skipped",
                    created_by=user_id,
                    created_at=datetime.now(),
                ),
            )
            await db.commit()
            return {"id": entity.id, "decision": "skip", "status": "skipped"}

        if decision not in {"use", "partial"}:
            raise ServiceException(message="闲置料决策只能是使用、部分使用或不使用")
        if decision_model.scrap_inventory_id is None:
            raise ServiceException(message="请选择闲置库存")

        scrap = await ScrapInventoryDao.get_by_id_for_update(db, int(decision_model.scrap_inventory_id))
        if not scrap or getattr(scrap, "status", None) not in {"available", "reserved"}:
            raise ServiceException(message="闲置库存不存在或不可用")

        match_payload = cls._build_scrap_match_payload(cls._build_detail_match_row_from_entity(detail), [scrap])
        if not match_payload.get("scrap_match_available"):
            raise ServiceException(message="所选闲置库存与当前明细不匹配")

        available_quantity = cls._to_decimal(getattr(scrap, "available_quantity", None))
        used_quantity = (
            cls._to_decimal(decision_model.used_quantity)
            if decision_model.used_quantity is not None
            else detail_quantity
        )
        if used_quantity <= 0:
            raise ServiceException(message="使用闲置料数量必须大于0")
        if used_quantity > detail_quantity:
            raise ServiceException(message="使用闲置料数量不能超过需求数量")
        if used_quantity > available_quantity:
            raise ServiceException(message="使用闲置料数量不能超过闲置库存可用数量")
        if decision == "use" and used_quantity < detail_quantity:
            raise ServiceException(message="完全使用闲置料必须覆盖需求数量，数量不足请选择部分使用")

        before_available = available_quantity
        before_reserved = cls._to_decimal(getattr(scrap, "reserved_quantity", None))
        after_available = before_available - used_quantity
        after_reserved = before_reserved + used_quantity
        await ScrapInventoryDao.edit(
            db,
            int(scrap.id),
            {
                "available_quantity": after_available,
                "reserved_quantity": after_reserved,
                "status": "reserved" if after_available <= 0 else "available",
                "updated_by": user_id,
                "updated_at": datetime.now(),
            },
        )
        await ScrapInventoryFlowDao.add(
            db,
            ScrapInventoryFlow(
                scrap_inventory_id=int(scrap.id),
                flow_type="reserve",
                quantity=used_quantity,
                before_quantity=before_available,
                after_quantity=after_available,
                business_type="purchase_request_detail",
                business_id=detail_id,
                remark=cls._clean_text(decision_model.match_note) or "设计订单占用闲置料",
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )

        purchase_quantity_after_deduction = max(Decimal("0"), detail_quantity - used_quantity)
        entity = await PurchaseRequestDetailScrapDecisionDao.add(
            db,
            PurchaseRequestDetailScrapDecision(
                request_detail_id=detail_id,
                scrap_inventory_id=int(scrap.id),
                decision=decision,
                matched_quantity=available_quantity,
                used_quantity=used_quantity,
                purchase_quantity_after_deduction=purchase_quantity_after_deduction,
                match_score=Decimal("100"),
                match_note=cls._clean_text(decision_model.match_note),
                status="active",
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )
        await db.commit()
        return {
            "id": entity.id,
            "decision": decision,
            "status": "active",
            "usedQuantity": float(used_quantity),
            "purchaseQuantityAfterDeduction": float(purchase_quantity_after_deduction),
        }

    @classmethod
    async def release_scrap_decision_services(
        cls,
        db: AsyncSession,
        detail_id: int,
        user_id: int | None,
    ) -> dict:
        active_decision = await PurchaseRequestDetailScrapDecisionDao.get_active_by_detail_id(db, detail_id)
        if not active_decision:
            return {"released": False}
        ordered_quantity = cls._to_decimal(
            (
                await db.execute(
                    select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0))
                    .select_from(PurchaseOrderDetail)
                    .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
                    .where(
                        PurchaseOrderDetail.request_detail_id == detail_id,
                        or_(PurchaseOrder.is_deleted.is_(None), PurchaseOrder.is_deleted == 0),
                    )
                )
            ).scalar()
        )
        if ordered_quantity > 0:
            raise ServiceException(message="已下单明细不能释放闲置料")
        await cls._release_scrap_decision(db, active_decision, user_id, release_reason="取消闲置料选择")
        await db.commit()
        return {"released": True}

    @classmethod
    async def update_design_order_item_services(
        cls,
        db: AsyncSession,
        detail_id: int,
        update_model: DesignOrderItemUpdateModel,
        current_user_id: int | None,
    ) -> dict:
        modify_reason = cls._clean_text(getattr(update_model, "modify_reason", None))
        if not modify_reason:
            raise ServiceException(message="修改原因不能为空")

        context = await cls._query_design_order_item_for_update(db, detail_id)
        if not context:
            raise ServiceException(message="设计订单明细不存在")

        detail = context["detail"]
        request_stage_code = context["request_stage_code"]
        source_system = context["source_system"]
        if source_system != "design_upload":
            raise ServiceException(message="设计订单明细不存在")

        effective_stage_code = cls._effective_item_stage_code(
            request_stage_code,
            {
                "ordered_quantity": getattr(detail, "ordered_quantity", None),
                "inbound_quantity": getattr(detail, "inbound_quantity", None),
            },
        )
        editability = cls._resolve_item_editability(effective_stage_code)
        if not editability["editable"]:
            raise ServiceException(message=editability["editBlockedReason"])

        material_mark = cls._clean_text(getattr(update_model, "material_mark", None))
        specification = cls._clean_text(getattr(update_model, "specification", None))
        current_material_mark = cls._clean_text(getattr(detail, "material_mark", None))
        current_specification = cls._clean_text(getattr(detail, "specification", None))
        if material_mark == current_material_mark and specification == current_specification:
            raise ServiceException(message="未检测到变更")

        detail.material_mark = material_mark
        detail.specification = specification
        detail.design_change_impact_note = modify_reason
        detail.updated_by = current_user_id
        detail.updated_at = datetime.now()

        await db.commit()
        await db.refresh(detail)

        row_payload = {
            "id": detail.id,
            "material_no": getattr(detail, "material_no", None),
            "material_name": getattr(detail, "material_name", None),
            "material_mark": getattr(detail, "material_mark", None),
            "specification": getattr(detail, "specification", None),
            "design_change_impact_note": getattr(detail, "design_change_impact_note", None),
            "quantity": getattr(detail, "quantity", None),
            "supplier_name": getattr(detail, "supplier_name", None),
            "ordered_quantity": getattr(detail, "ordered_quantity", None),
            "arrival_confirmed_quantity": 0,
            "inbound_quantity": getattr(detail, "inbound_quantity", None),
            "has_supplier_exception": False,
            "status_label": cls._build_item_status_label(
                ordered_quantity=getattr(detail, "ordered_quantity", None),
                inbound_quantity=getattr(detail, "inbound_quantity", None),
                arrival_confirmed_quantity=0,
                has_supplier_exception=False,
            ),
        }
        return cls._serialize_item_detail(row_payload, seq=0, request_stage_code=request_stage_code)
