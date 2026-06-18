from pathlib import Path

FRONTEND_ROOT = Path(__file__).resolve().parents[1] / "frontend" / "src"


def test_task_center_page_uses_unified_task_queue() -> None:
    component = (FRONTEND_ROOT / "components" / "TaskCenter.tsx").read_text(encoding="utf-8")

    assert "useTaskQueue" in component
    assert "taskCardRegistry" in component
    assert "ensureDefaultTaskCardsRegistered" in component
    assert "GenericAgentTaskCard" in component
    assert (
        "const { tasks, status, loading, emptyState, errorState, refresh } = useTaskQueue"
        in component
    )
    assert "status: requestStatus" in component
    assert "limit: 100" in component
    assert 'domain: "procurement"' not in component
    assert "role_key:" not in component
    assert "waiting_external" in component
    assert "AgentTaskStatus" in component


def test_tasks_route_and_sidebar_entry_exist() -> None:
    page = (FRONTEND_ROOT / "app" / "tasks" / "page.tsx").read_text(encoding="utf-8")
    sidebar = (FRONTEND_ROOT / "components" / "AppSidebar.tsx").read_text(encoding="utf-8")

    assert "<TaskCenter />" in page
    assert "任务中心" in sidebar
    assert 'embeddedHref("/tasks")' in sidebar
    assert 'pathname === "/tasks"' in sidebar


def test_default_task_cards_are_registered_by_business_module() -> None:
    registry = (FRONTEND_ROOT / "modules" / "taskCards" / "registerDefaultTaskCards.ts").read_text(
        encoding="utf-8",
    )

    assert "ProcurementIntakeTaskCard" in registry
    assert "SupplierOrderTaskCard" in registry
    assert "WarehouseTaskCard" in registry
    assert "ApprovalStepTaskCard" in registry
    assert "QualityIssueTaskCard" in registry
    assert "OutsourceExceptionTaskCard" in registry
    assert 'taskType: "procurement_intake"' in registry
    assert 'taskType: "supplier_order_response"' in registry
    assert 'taskType: "warehouse_inbound_confirm"' in registry
    assert 'taskType: "warehouse_inventory_check"' in registry
    assert 'taskType: "approval_step"' in registry
    assert 'taskType: "procurement_exception_approval"' in registry
    assert 'taskType: "quality_issue"' in registry
    assert 'taskType: "quality_inspection"' in registry
    assert 'taskType: "outsource_exception"' in registry
    assert 'taskType: "outsource_followup"' in registry


def test_task_card_templates_keep_business_cards_out_of_task_center_shell() -> None:
    task_center = (FRONTEND_ROOT / "components" / "TaskCenter.tsx").read_text(encoding="utf-8")
    template = (
        FRONTEND_ROOT / "platform" / "tasks" / "cards" / "TaskCardTemplate.tsx"
    ).read_text(encoding="utf-8")
    procurement_card = (
        FRONTEND_ROOT / "modules" / "procurement" / "taskCards" / "ProcurementIntakeTaskCard.tsx"
    ).read_text(encoding="utf-8")
    supplier_card = (
        FRONTEND_ROOT / "modules" / "supplier" / "taskCards" / "SupplierOrderTaskCard.tsx"
    ).read_text(encoding="utf-8")
    warehouse_card = (
        FRONTEND_ROOT / "modules" / "warehouse" / "taskCards" / "WarehouseTaskCard.tsx"
    ).read_text(encoding="utf-8")
    approval_card = (
        FRONTEND_ROOT / "modules" / "approval" / "taskCards" / "ApprovalStepTaskCard.tsx"
    ).read_text(encoding="utf-8")
    quality_card = (
        FRONTEND_ROOT / "modules" / "quality" / "taskCards" / "QualityIssueTaskCard.tsx"
    ).read_text(encoding="utf-8")
    outsource_card = (
        FRONTEND_ROOT / "modules" / "outsource" / "taskCards" / "OutsourceExceptionTaskCard.tsx"
    ).read_text(encoding="utf-8")

    assert "TaskCardFrame" in template
    assert "TaskCardDetailTable" in template
    assert "料单明细" not in task_center
    assert "固定分组" not in task_center
    assert "入库确认" not in task_center
    assert "审批任务" not in task_center
    assert "质量异常" not in task_center
    assert "委外异常" not in task_center
    assert "固定分组" in procurement_card
    assert "料单明细" in supplier_card
    assert "入库确认" in warehouse_card
    assert "审批任务" in approval_card
    assert "质量异常" in quality_card
    assert "委外异常" in outsource_card


def test_approval_card_submits_workflow_step_actions() -> None:
    approval_card = (
        FRONTEND_ROOT / "modules" / "approval" / "taskCards" / "ApprovalStepTaskCard.tsx"
    ).read_text(encoding="utf-8")

    assert "transitionWorkflowStep" in approval_card
    assert 'submit("approved")' in approval_card
    assert 'submit("rejected")' in approval_card
