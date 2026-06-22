"""Dev-only cleanup for Agent-side procurement order data.

This script intentionally does not touch the ERP authority database. It clears
only Agent projection/order/task/session data used by the procurement workbench.

Examples:
  python scripts/dev/cleanup_procurement_orders.py
  python scripts/dev/cleanup_procurement_orders.py --confirm
  python scripts/dev/cleanup_procurement_orders.py --confirm --include-inquiries
"""

# ruff: noqa: E402

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from redis.asyncio import Redis
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.config.settings import get_settings
from backend.app.db.models import (
    AgentSession,
    AgentTask,
    AgentTaskEvent,
    ExternalCallbackOutbox,
    ProcurementFollowupTask,
    ProcurementOrderException,
    ProcurementOrderSupplier,
    ProcurementPurchaseOrder,
    ProcurementSupplierInquiry,
    ProcurementTraceEvent,
    SessionEvent,
)
from backend.app.services.session_state import DELETED_SESSION_STATUS, DELETED_SESSION_TITLE

UTC = timezone.utc

ORDER_BOUND_SESSION_KINDS = {
    "buyer_supplier_order",
    "supplier_order_followup",
    "supplier_order_session",
}

PROCUREMENT_SESSION_LIST_KEYS = {
    "buyer_procurement_tasks",
    "buyer_procurement_task_history",
    "buyer_quote_notifications",
    "buyer_supplier_reply_notifications",
    "supplier_orders",
    "supplier_order_sessions",
}

PROCUREMENT_SESSION_PAYLOAD_KEYS = {
    "supplier_order",
    "supplierOrder",
    "supplier_order_id",
    "supplierOrderId",
    "orderSupplierId",
    "purchaseOrderId",
}

PROCUREMENT_CALLBACK_AGGREGATE_TYPES = {
    "procurement_purchase_order",
    "procurement_order_supplier",
}

PROCUREMENT_TASK_SOURCE_TYPES = {
    "buyer_procurement_task",
    "procurement_order_supplier",
}

PROCUREMENT_SESSION_EVENT_PREFIXES = (
    "workflow.procurement.",
    "workflow.buyer.",
)


@dataclass(slots=True)
class SessionCleanupChange:
    session_id: str
    action: str
    next_title: str | None
    next_state: dict[str, Any]


@dataclass(slots=True)
class CleanupResult:
    dry_run: bool
    database_url: str
    deleted_counts: dict[str, int] = field(default_factory=dict)
    session_updates: int = 0
    session_soft_deletes: int = 0
    cache_deleted: int = 0
    cache_error: str | None = None
    remaining_counts: dict[str, int] = field(default_factory=dict)
    changed_session_ids: list[str] = field(default_factory=list, repr=False)

    def as_dict(self) -> dict[str, Any]:
        return {
            "dryRun": self.dry_run,
            "databaseUrl": redact_url(self.database_url),
            "deletedCounts": self.deleted_counts,
            "sessionUpdates": self.session_updates,
            "sessionSoftDeletes": self.session_soft_deletes,
            "cacheDeleted": self.cache_deleted,
            "cacheError": self.cache_error,
            "remainingCounts": self.remaining_counts,
        }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Clear Agent-side procurement order data for local development.",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Apply cleanup. Without this flag the script only prints a dry-run plan.",
    )
    parser.add_argument(
        "--database-url",
        help="Override Agent DATABASE_URL. Defaults to env or root Docker dev DB.",
    )
    parser.add_argument(
        "--redis-url",
        help="Override Redis URL used only for clearing stale session caches.",
    )
    parser.add_argument(
        "--include-inquiries",
        action="store_true",
        help="Also delete procurement_supplier_inquiries.",
    )
    parser.add_argument(
        "--keep-agent-tasks",
        action="store_true",
        help="Keep unified agent_tasks rows for domain/source procurement.",
    )
    parser.add_argument(
        "--keep-order-sessions",
        action="store_true",
        help="Do not soft-delete order-bound sessions; only clear embedded order payloads.",
    )
    parser.add_argument(
        "--skip-redis-cache",
        action="store_true",
        help="Do not delete Redis session cache keys after DB state updates.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON output.",
    )
    return parser


async def run_cleanup(args: argparse.Namespace) -> CleanupResult:
    database_url = resolve_database_url(args.database_url)
    engine = create_async_engine(database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    try:
        async with session_factory() as session:
            result = await cleanup_procurement_orders(
                session,
                database_url=database_url,
                confirm=args.confirm,
                include_inquiries=args.include_inquiries,
                include_agent_tasks=not args.keep_agent_tasks,
                keep_order_sessions=args.keep_order_sessions,
            )
            if args.confirm and not args.skip_redis_cache:
                redis_url = resolve_redis_url(args.redis_url)
                cache_deleted, cache_error = await delete_session_cache_keys(
                    redis_url,
                    result.changed_session_ids,
                )
                result.cache_deleted = cache_deleted
                result.cache_error = cache_error
            return result
    finally:
        await engine.dispose()


async def cleanup_procurement_orders(
    session: AsyncSession,
    *,
    database_url: str,
    confirm: bool,
    include_inquiries: bool,
    include_agent_tasks: bool,
    keep_order_sessions: bool,
) -> CleanupResult:
    before_counts = await count_procurement_rows(
        session,
        include_inquiries=include_inquiries,
        include_agent_tasks=include_agent_tasks,
    )
    session_changes = await plan_procurement_session_cleanup(
        session,
        keep_order_sessions=keep_order_sessions,
    )

    result = CleanupResult(
        dry_run=not confirm,
        database_url=database_url,
        deleted_counts=before_counts,
        session_updates=sum(1 for item in session_changes if item.action == "update"),
        session_soft_deletes=sum(1 for item in session_changes if item.action == "soft_delete"),
        changed_session_ids=[item.session_id for item in session_changes],
    )
    if not confirm:
        await session.rollback()
        return result

    await delete_procurement_rows(
        session,
        include_inquiries=include_inquiries,
        include_agent_tasks=include_agent_tasks,
    )
    for change in session_changes:
        row = await session.get(AgentSession, UUID(change.session_id))
        if row is None:
            continue
        row.title = change.next_title
        row.state = change.next_state
    await session.commit()
    result.remaining_counts = await count_procurement_rows(
        session,
        include_inquiries=include_inquiries,
        include_agent_tasks=include_agent_tasks,
    )
    return result


async def count_procurement_rows(
    session: AsyncSession,
    *,
    include_inquiries: bool,
    include_agent_tasks: bool,
) -> dict[str, int]:
    counts = {
        "session_events": await count_rows(
            session,
            SessionEvent,
            procurement_session_event_clause(),
        ),
        "external_callback_outbox": await count_rows(
            session,
            ExternalCallbackOutbox,
            ExternalCallbackOutbox.aggregate_type.in_(PROCUREMENT_CALLBACK_AGGREGATE_TYPES),
        ),
        "procurement_followup_tasks": await count_rows(session, ProcurementFollowupTask),
        "procurement_order_exceptions": await count_rows(session, ProcurementOrderException),
        "procurement_order_suppliers": await count_rows(session, ProcurementOrderSupplier),
        "procurement_purchase_orders": await count_rows(session, ProcurementPurchaseOrder),
        "procurement_trace_events": await count_rows(session, ProcurementTraceEvent),
    }
    if include_agent_tasks:
        task_clause = procurement_agent_task_clause()
        task_ids = select(AgentTask.id).where(task_clause)
        counts["agent_task_events"] = await count_rows(
            session,
            AgentTaskEvent,
            AgentTaskEvent.task_id.in_(task_ids),
        )
        counts["agent_tasks"] = await count_rows(session, AgentTask, task_clause)
    if include_inquiries:
        counts["procurement_supplier_inquiries"] = await count_rows(
            session,
            ProcurementSupplierInquiry,
        )
    return counts


async def count_rows(session: AsyncSession, model: Any, clause: Any | None = None) -> int:
    stmt = select(func.count()).select_from(model)
    if clause is not None:
        stmt = stmt.where(clause)
    return int(await session.scalar(stmt) or 0)


async def delete_procurement_rows(
    session: AsyncSession,
    *,
    include_inquiries: bool,
    include_agent_tasks: bool,
) -> None:
    if include_agent_tasks:
        task_ids = select(AgentTask.id).where(procurement_agent_task_clause())
        await session.execute(delete(AgentTaskEvent).where(AgentTaskEvent.task_id.in_(task_ids)))
        await session.execute(delete(AgentTask).where(procurement_agent_task_clause()))

    await session.execute(delete(SessionEvent).where(procurement_session_event_clause()))
    await session.execute(
        delete(ExternalCallbackOutbox).where(
            ExternalCallbackOutbox.aggregate_type.in_(PROCUREMENT_CALLBACK_AGGREGATE_TYPES)
        )
    )
    if include_inquiries:
        await session.execute(delete(ProcurementSupplierInquiry))
    await session.execute(delete(ProcurementTraceEvent))
    await session.execute(delete(ProcurementFollowupTask))
    await session.execute(delete(ProcurementOrderException))
    await session.execute(delete(ProcurementOrderSupplier))
    await session.execute(delete(ProcurementPurchaseOrder))


async def plan_procurement_session_cleanup(
    session: AsyncSession,
    *,
    keep_order_sessions: bool,
) -> list[SessionCleanupChange]:
    result = await session.execute(select(AgentSession))
    changes: list[SessionCleanupChange] = []
    now_iso = datetime.now(UTC).isoformat()
    for row in result.scalars().all():
        next_title, next_state, changed, action = cleanup_procurement_session_state(
            row.title,
            dict(row.state or {}),
            now_iso=now_iso,
            keep_order_sessions=keep_order_sessions,
        )
        if changed:
            changes.append(
                SessionCleanupChange(
                    session_id=str(row.id),
                    action=action,
                    next_title=next_title,
                    next_state=next_state,
                )
            )
    return changes


def cleanup_procurement_session_state(
    title: str | None,
    state: dict[str, Any],
    *,
    now_iso: str,
    keep_order_sessions: bool,
) -> tuple[str | None, dict[str, Any], bool, str]:
    if is_order_bound_session(state) and not keep_order_sessions:
        return (
            DELETED_SESSION_TITLE,
            {"status": DELETED_SESSION_STATUS, "deleted_at": now_iso},
            True,
            "soft_delete",
        )

    next_state = dict(state)
    changed = False
    for key in PROCUREMENT_SESSION_LIST_KEYS:
        if key in next_state and next_state.get(key) != []:
            next_state[key] = []
            changed = True
    for key in PROCUREMENT_SESSION_PAYLOAD_KEYS:
        if key in next_state:
            next_state.pop(key, None)
            changed = True

    kind = str(next_state.get("sessionKind") or "")
    role_key = str(
        next_state.get("roleResidentKey")
        or next_state.get("roleContextKey")
        or next_state.get("agent_profile")
        or ""
    ).strip().lower()

    if kind == "supplier_resident" or role_key == "supplier":
        if next_state.get("supplier_orders") != []:
            next_state["supplier_orders"] = []
            changed = True
        messages = next_state.get("messages")
        if isinstance(messages, list):
            filtered = [
                item
                for item in messages
                if not (isinstance(item, dict) and item.get("supplierOrderId"))
            ]
            if filtered != messages:
                next_state["messages"] = filtered
                changed = True
        if next_state.get("status") == "supplier_resident_active":
            next_state["status"] = "supplier_resident_idle"
            changed = True

    if role_key in {"purchase_user", "buyer", "purchase_manager"}:
        for key in (
            "buyer_procurement_tasks",
            "buyer_procurement_task_history",
            "buyer_quote_notifications",
            "buyer_supplier_reply_notifications",
            "supplier_order_sessions",
        ):
            if next_state.get(key) != []:
                next_state[key] = []
                changed = True

    return title, next_state, changed, "update"


def is_order_bound_session(state: dict[str, Any]) -> bool:
    kind = str(state.get("sessionKind") or "")
    if kind in ORDER_BOUND_SESSION_KINDS:
        return True
    if state.get("status") == "supplier_order_session":
        return True
    return bool(
        state.get("supplier_order_id")
        or state.get("supplierOrderId")
        or state.get("orderSupplierId")
        and (state.get("supplier_order") or state.get("supplierOrder"))
    )


def procurement_agent_task_clause() -> Any:
    return or_(
        AgentTask.domain == "procurement",
        AgentTask.source_biz_type.in_(PROCUREMENT_TASK_SOURCE_TYPES),
    )


def procurement_session_event_clause() -> Any:
    return or_(
        *(SessionEvent.type.like(f"{prefix}%") for prefix in PROCUREMENT_SESSION_EVENT_PREFIXES)
    )


async def delete_session_cache_keys(
    redis_url: str,
    session_ids: list[str],
) -> tuple[int, str | None]:
    if not session_ids:
        return 0, None
    redis = Redis.from_url(redis_url, decode_responses=True)
    try:
        keys = [f"agent:session:{session_id}" for session_id in session_ids]
        deleted = await redis.delete(*keys)
        return int(deleted or 0), None
    except Exception as exc:  # noqa: BLE001 - dev cleanup should report cache failure.
        return 0, str(exc)
    finally:
        await redis.aclose()


def resolve_database_url(explicit: str | None, env: dict[str, str] | None = None) -> str:
    values = os.environ if env is None else env
    if explicit:
        return explicit
    if values.get("DATABASE_URL"):
        return str(values["DATABASE_URL"])
    if (REPO_ROOT / "docker-compose.dev.yml").exists():
        port = values.get("ERP_DEV_POSTGRES_PORT") or "15432"
        return f"postgresql+asyncpg://agent:agent@127.0.0.1:{port}/agent"
    return get_settings().database_url


def resolve_redis_url(explicit: str | None, env: dict[str, str] | None = None) -> str:
    values = os.environ if env is None else env
    if explicit:
        return explicit
    if values.get("REDIS_URL"):
        return str(values["REDIS_URL"])
    if (REPO_ROOT / "docker-compose.dev.yml").exists():
        host = values.get("ERP_REDIS_HOST") or "192.168.3.5"
        port = values.get("ERP_REDIS_PORT") or values.get("ERP_DEV_REDIS_PORT") or "16379"
        return f"redis://{host}:{port}/0"
    return get_settings().redis_url


def redact_url(url: str) -> str:
    if "://" not in url or "@" not in url:
        return url
    scheme, rest = url.split("://", 1)
    credentials, host = rest.split("@", 1)
    if ":" not in credentials:
        return f"{scheme}://***@{host}"
    user, _password = credentials.split(":", 1)
    return f"{scheme}://{user}:***@{host}"


def print_result(result: CleanupResult) -> None:
    mode = "DRY RUN" if result.dry_run else "APPLIED"
    print(f"Mode: {mode}")
    print(f"Database: {redact_url(result.database_url)}")
    print("Rows:")
    for key, value in result.deleted_counts.items():
        print(f"  {key}: {value}")
    print(f"Session updates: {result.session_updates}")
    print(f"Session soft deletes: {result.session_soft_deletes}")
    if not result.dry_run:
        print(f"Redis cache keys deleted: {result.cache_deleted}")
        if result.cache_error:
            print(f"Redis cache cleanup error: {result.cache_error}")
        print("Remaining rows:")
        for key, value in result.remaining_counts.items():
            print(f"  {key}: {value}")
    else:
        print("No data was deleted. Re-run with --confirm to apply.")


async def main_async(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = await run_cleanup(args)
    if args.json:
        print(json.dumps(result.as_dict(), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print_result(result)
    return 0


def main() -> int:
    return asyncio.run(main_async())


if __name__ == "__main__":
    raise SystemExit(main())
