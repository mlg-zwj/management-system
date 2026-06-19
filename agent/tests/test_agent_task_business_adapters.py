from __future__ import annotations

from datetime import datetime, timezone

from backend.app.modules.approval.adapters.task_projection import approval_payload_to_agent_task
from backend.app.modules.outsource.adapters.task_projection import outsource_payload_to_agent_task
from backend.app.modules.quality.adapters.task_projection import quality_payload_to_agent_task
from backend.app.modules.warehouse.adapters.task_projection import warehouse_payload_to_agent_task
from backend.app.platform.tasks.projection import normalize_task_status
from backend.app.platform.tasks.schemas import AgentTaskCreate


def test_warehouse_payload_maps_to_inbound_task() -> None:
    task = warehouse_payload_to_agent_task(
        {
            "inboundNo": "IN-20260618-001",
            "orderNo": "PO-1",
            "status": "arrival_pending",
            "warehouseName": "一号仓",
            "expectedArrivalTime": "2026-06-18T09:30:00+00:00",
            "details": [{"materialName": "钢板", "quantity": 2}],
        }
    )

    assert task.domain == "warehouse"
    assert task.task_type == "warehouse_inbound_confirm"
    assert task.source_system == "erp"
    assert task.source_biz_type == "warehouse_task"
    assert task.source_biz_id == "IN-20260618-001"
    assert task.role_key == "warehouse_user"
    assert task.status == "pending"
    assert task.title == "入库确认：IN-20260618-001"
    assert task.due_at == datetime(2026, 6, 18, 9, 30, tzinfo=timezone.utc)
    assert task.payload["warehouse"]["warehouseName"] == "一号仓"
    assert AgentTaskCreate.model_validate(task.model_dump()).domain == "warehouse"


def test_approval_payload_allows_role_override_and_step_identity() -> None:
    task = approval_payload_to_agent_task(
        {
            "approvalNo": "APR-1",
            "stepId": "step-1",
            "workflowId": "workflow-1",
            "roleKey": "design_manager",
            "approvalStatus": "待审批",
            "applicantName": "张三",
            "details": [{"itemName": "采购申请", "reason": "超预算"}],
        }
    )

    assert task.domain == "approval"
    assert task.task_type == "approval_step"
    assert task.source_biz_id == "step-1"
    assert task.role_key == "design_manager"
    assert task.status == "pending"
    assert task.title == "审批任务：APR-1"
    assert task.payload["approval"]["workflowId"] == "workflow-1"


def test_quality_payload_maps_issue_to_quality_user() -> None:
    task = quality_payload_to_agent_task(
        {
            "qualityNo": "QC-1",
            "qualityStatus": "quality_hold",
            "severity": "high",
            "ownerName": "质检员",
            "defects": [{"partName": "零件A", "defectQty": 3, "reason": "尺寸超差"}],
        }
    )

    assert task.domain == "quality"
    assert task.task_type == "quality_issue"
    assert task.source_biz_type == "quality_task"
    assert task.source_biz_id == "QC-1"
    assert task.role_key == "quality_user"
    assert task.status == "waiting_external"
    assert task.title == "质量异常：QC-1"
    assert task.payload["quality"]["severity"] == "high"


def test_quality_inspection_pending_status_stays_pending() -> None:
    task = quality_payload_to_agent_task(
        {
            "inspectionNo": "QI-1",
            "inspectionStatus": "inspection_pending",
        }
    )

    assert task.status == "pending"


def test_outsource_payload_maps_exception_to_outsource_manager() -> None:
    task = outsource_payload_to_agent_task(
        {
            "processOrderNo": "EO-1",
            "exceptionStatus": "exception_reported",
            "priority": "5",
            "processorName": "加工方A",
            "expectedRecoveryAt": "2026-06-19T10:00:00Z",
            "exceptions": [{"partName": "零件B", "processName": "精加工", "reason": "延期"}],
        }
    )

    assert task.domain == "outsource"
    assert task.task_type == "outsource_exception"
    assert task.source_biz_type == "outsource_task"
    assert task.source_biz_id == "EO-1"
    assert task.role_key == "outsource_manager"
    assert task.status == "waiting_external"
    assert task.priority == 5
    assert task.title == "委外异常：EO-1"
    assert task.correlation_id == "EO-1"
    assert task.payload["outsource"]["processorName"] == "加工方A"


def test_business_status_normalization_covers_common_values() -> None:
    assert normalize_task_status("处理中") == "in_progress"
    assert normalize_task_status("已通过") == "approved"
    assert normalize_task_status("supplier_timeout") == "waiting_external"
    assert normalize_task_status("unknown", default="waiting_external") == (
        "waiting_external"
    )
