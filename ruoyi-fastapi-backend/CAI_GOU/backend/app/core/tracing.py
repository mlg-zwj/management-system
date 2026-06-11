"""OpenTelemetry 链路追踪辅助函数和本地 trace id 生成。"""

from __future__ import annotations

from uuid import uuid4

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider

_configured = False


def configure_tracing(service_name: str) -> None:
    """为当前服务进程安装一次 tracer provider。"""

    global _configured

    if _configured:
        return

    provider = TracerProvider(
        resource=Resource.create(
            {
                "service.name": service_name,
            }
        )
    )
    trace.set_tracer_provider(provider)
    _configured = True


def get_tracer():
    return trace.get_tracer("platform1")


def new_trace_id() -> str:
    return uuid4().hex
