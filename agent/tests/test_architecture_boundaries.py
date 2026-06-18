from __future__ import annotations

import re
from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = AGENT_ROOT.parent
FRONTEND_SRC = AGENT_ROOT / "frontend" / "src"
BACKEND_APP = AGENT_ROOT / "backend" / "app"
DEVELOPER_DOCS = PROJECT_ROOT / "docs" / "开发者"


def test_developer_docs_are_indexed_and_cover_current_targets() -> None:
    required_files = [
        "README.md",
        "2026-06-18_最终目标与阶段验收路线.md",
        "2026-06-18_多人并行开发规则.md",
        "2026-06-18_大文件迁移与事件化协作计划.md",
        "2026-06-18_模块分工与Ownership.md",
        "2026-06-18_任务与Workflow开发模板.md",
    ]

    for file_name in required_files:
        assert (DEVELOPER_DOCS / file_name).exists(), file_name

    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    docs_rules = (PROJECT_ROOT / "docs" / "2026-06-18_文档结构与维护流程.md").read_text(
        encoding="utf-8"
    )
    roadmap = (DEVELOPER_DOCS / "2026-06-18_最终目标与阶段验收路线.md").read_text(
        encoding="utf-8"
    )

    assert "开发者/README.md" in docs_index
    assert "docs/开发者/" in docs_index
    assert "开发者/" in docs_rules
    assert "旧能力完整运行" in roadmap
    assert "多人员并行开发" in roadmap


def test_controlled_files_are_declared_in_developer_rules() -> None:
    rules = (DEVELOPER_DOCS / "2026-06-18_多人并行开发规则.md").read_text(
        encoding="utf-8"
    )

    controlled_files = [
        "agent/frontend/src/components/SessionConversation.tsx",
        "agent/frontend/src/components/TaskCenter.tsx",
        "agent/backend/app/agent/service.py",
        "agent/backend/app/services/procurement_orders.py",
        "agent/backend/app/services/buyer_procurement_tasks.py",
        "agent/backend/app/routers/procurement_orders.py",
    ]
    for file_name in controlled_files:
        assert file_name in rules


def test_task_center_shell_does_not_import_business_module_cards_directly() -> None:
    task_center = (FRONTEND_SRC / "components" / "TaskCenter.tsx").read_text(
        encoding="utf-8"
    )

    direct_business_imports = [
        "@/modules/procurement/",
        "@/modules/supplier/",
        "@/modules/warehouse/",
        "@/modules/approval/",
        "@/modules/outsource/",
        "@/modules/quality/",
    ]
    for import_path in direct_business_imports:
        assert import_path not in task_center
    assert "@/modules/taskCards/registerDefaultTaskCards" in task_center


def test_frontend_business_modules_do_not_cross_import_each_other() -> None:
    modules_root = FRONTEND_SRC / "modules"
    business_modules = {
        path.name
        for path in modules_root.iterdir()
        if path.is_dir() and path.name not in {"taskCards"}
    }
    import_pattern = re.compile(r"@/modules/([A-Za-z0-9_-]+)/")

    for module_dir in modules_root.iterdir():
        if not module_dir.is_dir() or module_dir.name == "taskCards":
            continue
        for source_file in module_dir.rglob("*"):
            if source_file.suffix not in {".ts", ".tsx"}:
                continue
            content = source_file.read_text(encoding="utf-8")
            imported_modules = set(import_pattern.findall(content))
            illegal_imports = sorted(
                item
                for item in imported_modules
                if item in business_modules and item != module_dir.name
            )
            assert illegal_imports == [], f"{source_file} imports {illegal_imports}"


def test_frontend_platform_tasks_do_not_depend_on_business_modules() -> None:
    platform_tasks = FRONTEND_SRC / "platform" / "tasks"

    for source_file in platform_tasks.rglob("*"):
        if source_file.suffix not in {".ts", ".tsx"}:
            continue
        content = source_file.read_text(encoding="utf-8")
        assert "@/modules/" not in content, source_file


def test_backend_workflow_platform_does_not_depend_on_legacy_procurement_flow() -> None:
    workflow_platform = BACKEND_APP / "platform" / "workflows"
    forbidden_imports = [
        "backend.app.services.procurement_orders",
        "backend.app.services.buyer_procurement_tasks",
        "backend.app.workflow.procurement",
    ]

    for source_file in workflow_platform.rglob("*.py"):
        content = source_file.read_text(encoding="utf-8")
        for import_path in forbidden_imports:
            assert import_path not in content, source_file


def test_backend_platform_does_not_depend_on_business_modules() -> None:
    platform_root = BACKEND_APP / "platform"

    for source_file in platform_root.rglob("*.py"):
        content = source_file.read_text(encoding="utf-8")
        assert "backend.app.modules." not in content, source_file


def test_backend_business_modules_do_not_depend_on_agent_service_or_cross_modules() -> None:
    modules_root = BACKEND_APP / "modules"
    if not modules_root.exists():
        return
    module_names = {path.name for path in modules_root.iterdir() if path.is_dir()}
    import_pattern = re.compile(r"backend\.app\.modules\.([A-Za-z0-9_]+)\.")

    for module_dir in modules_root.iterdir():
        if not module_dir.is_dir():
            continue
        for source_file in module_dir.rglob("*.py"):
            content = source_file.read_text(encoding="utf-8")
            assert "backend.app.agent.service" not in content, source_file
            imported_modules = set(import_pattern.findall(content))
            illegal_imports = sorted(
                item
                for item in imported_modules
                if item in module_names and item != module_dir.name
            )
            assert illegal_imports == [], f"{source_file} imports {illegal_imports}"


def test_controlled_big_files_do_not_exceed_current_growth_budget() -> None:
    line_budgets = {
        "agent/backend/app/agent/service.py": 11123,
        "agent/backend/app/services/procurement_orders.py": 4003,
        "agent/backend/app/services/buyer_procurement_tasks.py": 2880,
        "agent/backend/app/routers/procurement_orders.py": 1283,
        "agent/frontend/src/components/SessionConversation.tsx": 15206,
    }

    for relative_path, budget in line_budgets.items():
        path = PROJECT_ROOT / relative_path
        line_count = len(path.read_text(encoding="utf-8").splitlines())
        assert line_count <= budget, f"{relative_path}: {line_count} > {budget}"
