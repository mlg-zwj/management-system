"""FastAPI 应用入口。

本模块负责装配全局运行时能力：配置、日志、链路追踪、中间件、
异常处理、路由注册和健康检查接口。
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, suppress
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from structlog.contextvars import bind_contextvars, clear_contextvars

from backend.app.auth_db.schema import init_auth_database
from backend.app.config.settings import get_settings
from backend.app.core.logging import configure_logging, make_logger
from backend.app.core.tracing import configure_tracing, new_trace_id
from backend.app.errors import AppError
from backend.app.modules.procurement.dependencies import get_procurement_maintenance_workflow
from backend.app.routers import (
    agent_tasks_router,
    agent_workflows_router,
    auth_router,
    buyer_procurement_tasks_router,
    debug_procurement_router,
    external_buyer_procurement_tasks_router,
    external_design_sync_router,
    external_procurement_router,
    external_role_messages_router,
    erp_public_files_router,
    files_router,
    messages_router,
    procurement_orders_router,
    procurement_ai_compat_router,
    procurement_supplier_orders_router,
    procurement_traces_router,
    procurement_router,
    role_notifications_router,
    scheduling_router,
    sessions_router,
    sse_router,
    supplier_inquiries_router,
)

settings = get_settings()
configure_logging(settings.service_name, settings.env, settings.log_level)
configure_tracing(settings.service_name)

logger = make_logger("api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """初始化请求处理前必须准备好的资源。"""
    await init_auth_database()
    worker_task: asyncio.Task[None] | None = None
    if settings.procurement_worker_enabled:
        worker_task = asyncio.create_task(_procurement_worker_loop())
    try:
        yield
    finally:
        if worker_task is not None:
            worker_task.cancel()
            with suppress(asyncio.CancelledError):
                await worker_task


async def _procurement_worker_loop() -> None:
    maintenance = get_procurement_maintenance_workflow()
    interval = max(settings.procurement_worker_interval_seconds, 5)
    while True:
        try:
            result = await maintenance.run_maintenance_tick(settings)
            if any(result.values()):
                logger.info("procurement_worker_tick", **result)
        except Exception:
            logger.exception("procurement_worker_failed")
        await asyncio.sleep(interval)


app = FastAPI(title="Agent", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
if settings.is_dev:
    app.include_router(debug_procurement_router)
app.include_router(agent_tasks_router)
app.include_router(agent_workflows_router)
app.include_router(external_buyer_procurement_tasks_router)
app.include_router(external_design_sync_router)
app.include_router(external_procurement_router)
app.include_router(external_role_messages_router)
app.include_router(erp_public_files_router)
app.include_router(files_router)
app.include_router(messages_router)
app.include_router(buyer_procurement_tasks_router)
app.include_router(procurement_orders_router)
app.include_router(procurement_ai_compat_router)
app.include_router(procurement_supplier_orders_router)
app.include_router(procurement_traces_router)
app.include_router(procurement_router)
app.include_router(role_notifications_router)
app.include_router(scheduling_router)
app.include_router(sessions_router)
app.include_router(supplier_inquiries_router)
app.include_router(sse_router)


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=404 if exc.error_code == "SESSION_NOT_FOUND" else 400,
        content={
            "error_code": exc.error_code,
            "layer": exc.layer,
            "message": exc.message,
        },
    )


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    """为每个请求绑定追踪上下文，并记录一次请求完成日志。"""
    trace_id = request.headers.get("x-trace-id") or new_trace_id()
    clear_contextvars()
    bind_contextvars(
        trace_id=trace_id,
        method=request.method,
        path=request.url.path,
    )
    started_at = perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        logger.exception("request_failed")
        clear_contextvars()
        raise

    duration_ms = round((perf_counter() - started_at) * 1000, 2)
    response.headers["x-trace-id"] = trace_id
    logger.info(
        "request_completed",
        status_code=response.status_code,
        duration_ms=duration_ms,
    )
    clear_contextvars()
    return response


@app.get("/health")
async def health() -> dict[str, str]:
    logger.info("health_checked")
    return {"status": "ok"}
