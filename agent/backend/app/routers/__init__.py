from backend.app.platform.tasks.router import router as agent_tasks_router
from backend.app.platform.workflows.router import router as agent_workflows_router
from backend.app.routers.auth import router as auth_router
from backend.app.routers.buyer_procurement_tasks import (
    external_router as external_buyer_procurement_tasks_router,
)
from backend.app.routers.buyer_procurement_tasks import router as buyer_procurement_tasks_router
from backend.app.routers.debug_procurement import router as debug_procurement_router
from backend.app.routers.external_procurement import router as external_procurement_router
from backend.app.routers.external_design_sync import router as external_design_sync_router
from backend.app.routers.external_role_messages import router as external_role_messages_router
from backend.app.routers.erp_public_files import router as erp_public_files_router
from backend.app.routers.files import router as files_router
from backend.app.routers.messages import router as messages_router
from backend.app.routers.procurement import router as procurement_router
from backend.app.routers.procurement_ai_compat import router as procurement_ai_compat_router
from backend.app.routers.procurement_orders import router as procurement_orders_router
from backend.app.routers.procurement_supplier_orders import (
    router as procurement_supplier_orders_router,
)
from backend.app.routers.procurement_traces import router as procurement_traces_router
from backend.app.routers.role_notifications import router as role_notifications_router
from backend.app.routers.scheduling import router as scheduling_router
from backend.app.routers.sessions import router as sessions_router
from backend.app.routers.sse import router as sse_router
from backend.app.routers.supplier_inquiries import router as supplier_inquiries_router

__all__ = [
    "agent_tasks_router",
    "agent_workflows_router",
    "auth_router",
    "buyer_procurement_tasks_router",
    "debug_procurement_router",
    "external_buyer_procurement_tasks_router",
    "external_design_sync_router",
    "external_procurement_router",
    "external_role_messages_router",
    "erp_public_files_router",
    "files_router",
    "messages_router",
    "procurement_router",
    "procurement_ai_compat_router",
    "procurement_orders_router",
    "procurement_supplier_orders_router",
    "procurement_traces_router",
    "role_notifications_router",
    "scheduling_router",
    "sessions_router",
    "supplier_inquiries_router",
    "sse_router",
]
