"""业务角色待办 provider 默认注册入口。"""

from backend.app.modules.role_queue.register_default_role_queue_providers import (
    ensure_default_role_queue_providers_registered,
)

__all__ = ["ensure_default_role_queue_providers_registered"]
