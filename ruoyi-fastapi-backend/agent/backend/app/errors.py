"""由应用层转换为 API 错误响应的领域异常。"""

from __future__ import annotations


class AppError(Exception):
    """携带稳定错误码和逻辑层标识的应用基础异常。"""

    def __init__(
        self,
        message: str,
        *,
        error_code: str,
        layer: str,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.layer = layer


class SessionNotFoundError(AppError):
    def __init__(self, session_id: str) -> None:
        super().__init__(
            f"Session not found: {session_id}",
            error_code="SESSION_NOT_FOUND",
            layer="agent",
        )
