"""Agent skills used by role-gated chat commands."""

from backend.app.agent.skills.registry import (
    available_skill_tools,
    build_skill_router_system_prompt,
)
from backend.app.agent.skills.procurement_query import (
    build_procurement_query_request,
    run_procurement_query_skill,
)
from backend.app.agent.skills.outsource_query import (
    build_outsource_query_request,
    run_outsource_query_skill,
)
from backend.app.agent.skills.outsource_actions import (
    available_outsource_action_specs,
    run_outsource_action_sequence,
    run_outsource_action_skill,
)
from backend.app.agent.skills.outsource_followup import run_outsource_followup_skill
from backend.app.agent.skills.outsource_exception import run_outsource_exception_skill
from backend.app.agent.skills.warehouse_query import (
    build_warehouse_query_request,
    run_warehouse_query_skill,
    warehouse_list_result,
)
from backend.app.agent.skills.part_status_query import (
    build_part_status_query_request,
    run_part_status_query_skill,
)
from backend.app.agent.skills.account_permission_query import (
    apply_account_permission_change,
    run_account_permission_query_skill,
)
from backend.app.agent.skills.scheduling_query import (
    build_scheduling_query_request,
    run_scheduling_query_skill,
)
from backend.app.agent.skills.scheduling_action import (
    run_scheduling_action_skill,
)
from backend.app.agent.skills.erp_context import (
    normalize_erp_context,
    run_erp_context_skill,
)
from backend.app.agent.skills.procurement_actions import (
    available_procurement_action_specs,
    run_procurement_action_skill,
)
from backend.app.agent.skills.procurement_approval import (
    read_procurement_approval_context,
    run_procurement_approval_action,
    run_procurement_approval_query,
)
from backend.app.agent.skills.purchase_approval import (
    read_purchase_approval_context,
    run_purchase_approval_action,
    run_purchase_approval_query,
)
from backend.app.agent.skills.price_approval import (
    read_price_approval_context,
    run_price_approval_action,
    run_price_approval_query,
)

__all__ = [
    "available_skill_tools",
    "available_procurement_action_specs",
    "available_outsource_action_specs",
    "build_procurement_query_request",
    "build_scheduling_query_request",
    "build_outsource_query_request",
    "build_part_status_query_request",
    "build_warehouse_query_request",
    "build_skill_router_system_prompt",
    "apply_account_permission_change",
    "normalize_erp_context",
    "read_procurement_approval_context",
    "read_price_approval_context",
    "read_purchase_approval_context",
    "run_erp_context_skill",
    "run_procurement_approval_action",
    "run_procurement_approval_query",
    "run_price_approval_action",
    "run_price_approval_query",
    "run_procurement_action_skill",
    "run_procurement_query_skill",
    "run_scheduling_action_skill",
    "run_scheduling_query_skill",
    "run_outsource_action_sequence",
    "run_outsource_action_skill",
    "run_outsource_exception_skill",
    "run_outsource_followup_skill",
    "run_outsource_query_skill",
    "run_part_status_query_skill",
    "run_account_permission_query_skill",
    "run_warehouse_query_skill",
    "run_purchase_approval_action",
    "run_purchase_approval_query",
    "warehouse_list_result",
]
