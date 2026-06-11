from __future__ import annotations

__all__ = ["AgentMessageResponse", "AgentService"]


def __getattr__(name: str):
    if name in __all__:
        from backend.app.agent.service import AgentMessageResponse, AgentService

        exports = {
            "AgentMessageResponse": AgentMessageResponse,
            "AgentService": AgentService,
        }
        return exports[name]
    raise AttributeError(f"module 'backend.app.agent' has no attribute {name!r}")
