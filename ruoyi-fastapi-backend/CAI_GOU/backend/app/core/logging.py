"""API、Agent、LLM 和基础设施层使用的结构化日志配置。"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

import structlog

_LOG_LEVELS = {
    "debug": 10,
    "info": 20,
    "warning": 30,
    "error": 40,
    "critical": 50,
}

_service_name = "platform1-backend"
_env = "dev"


def _level_to_int(log_level: str) -> int:
    return _LOG_LEVELS.get(log_level.lower(), 20)


def _add_service_context(
    _logger: Any,
    _method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    event_dict.setdefault("service", _service_name)
    event_dict.setdefault("env", _env)
    return event_dict


def configure_logging(service_name: str, env: str, log_level: str = "info") -> None:
    """为当前进程配置标准日志和 structlog 处理链。"""

    global _service_name, _env

    _service_name = service_name
    _env = env
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _add_service_context,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", key="ts"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(_level_to_int(log_level)),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def make_logger(layer: str):
    """创建带有应用层标识的绑定 logger。"""

    return structlog.get_logger().bind(layer=layer, service=_service_name)
