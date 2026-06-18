from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, case, cast, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.production_preplan_order_do import ProductionPreplanOrder
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.production_preplan_order_vo import (
    ProductionPreplanCandidateQueryModel,
    ProductionPreplanOrderModel,
    ProductionPreplanOrderPageQueryModel,
)
from utils.page_util import PageUtil


class ProductionPreplanOrderDao:
    """Production preplan order data access layer."""

    ACTIVE_STATUSES = {"pending_material", "preplanned"}
    REQUIRED_SCHEMA_COLUMNS = (
        "material_arrival_at",
        "status",
        "converted_work_order_id",
        "converted_work_order_no",
        "remote_demand_name",
        "remote_sync_status",
        "remote_sync_message",
        "last_synced_at",
        "scheduling_session_id",
        "scheduling_session_code",
        "scheduling_decision",
        "capacity_status",
        "outsource_decision_status",
        "outsource_suggestion_count",
        "mandatory_outsource_count",
        "promotable_task_count",
        "scheduling_decision_summary",
        "scheduling_decision_payload",
        "scheduling_decision_at",
        "discard_reason",
    )
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            existing_columns_result = await db.execute(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                      AND table_name = 'production_preplan_order'
                      AND column_name = ANY(:column_names)
                    """
                ),
                {"column_names": list(cls.REQUIRED_SCHEMA_COLUMNS)},
            )
            existing_columns = {str(row[0]) for row in existing_columns_result.all()}
            if all(column_name in existing_columns for column_name in cls.REQUIRED_SCHEMA_COLUMNS):
                return
            cls._schema_ready = False
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS public.production_preplan_order (
                id bigserial PRIMARY KEY,
                preplan_no varchar(50) NOT NULL UNIQUE,
                project_id bigint,
                project_no varchar(50),
                mold_id bigint,
                mold_no varchar(50),
                mold_name varchar(200),
                part_id bigint,
                part_no varchar(50),
                part_name varchar(200),
                quantity numeric(10, 3) NOT NULL DEFAULT 0,
                process_id bigint,
                process_name varchar(200),
                plan_hours numeric(10, 2),
                reserve_hours numeric(10, 2),
                planned_due_time timestamp,
                material_status varchar(32) NOT NULL DEFAULT 'pending_material',
                material_eta timestamp,
                material_arrival_at timestamp,
                status varchar(32) NOT NULL DEFAULT 'pending_material',
                converted_work_order_id bigint,
                converted_work_order_no varchar(50),
                remote_demand_name varchar(100),
                remote_sync_status varchar(32),
                remote_sync_message text,
                last_synced_at timestamp,
                scheduling_session_id varchar(64),
                scheduling_session_code varchar(64),
                scheduling_decision varchar(32),
                capacity_status varchar(32),
                outsource_decision_status varchar(32),
                outsource_suggestion_count integer,
                mandatory_outsource_count integer,
                promotable_task_count integer,
                scheduling_decision_summary text,
                scheduling_decision_payload text,
                scheduling_decision_at timestamp,
                discard_reason text,
                remark text,
                created_by bigint,
                updated_by bigint,
                created_at timestamp DEFAULT now(),
                updated_at timestamp DEFAULT now(),
                is_deleted smallint DEFAULT 0
            )
        """))
        statements = [
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS material_arrival_at timestamp",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS status varchar(32) NOT NULL DEFAULT 'pending_material'",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS converted_work_order_id bigint",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS converted_work_order_no varchar(50)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS remote_demand_name varchar(100)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS remote_sync_status varchar(32)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS remote_sync_message text",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS last_synced_at timestamp",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS scheduling_session_id varchar(64)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS scheduling_session_code varchar(64)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS scheduling_decision varchar(32)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS capacity_status varchar(32)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS outsource_decision_status varchar(32)",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS outsource_suggestion_count integer",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS mandatory_outsource_count integer",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS promotable_task_count integer",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS scheduling_decision_summary text",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS scheduling_decision_payload text",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS scheduling_decision_at timestamp",
            "ALTER TABLE public.production_preplan_order ADD COLUMN IF NOT EXISTS discard_reason text",
            "CREATE INDEX IF NOT EXISTS idx_production_preplan_order_status ON public.production_preplan_order (status, created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_production_preplan_order_part ON public.production_preplan_order (part_id, status)",
            "CREATE INDEX IF NOT EXISTS idx_production_preplan_order_mold ON public.production_preplan_order (mold_id)",
            "CREATE INDEX IF NOT EXISTS idx_production_preplan_order_decision ON public.production_preplan_order (scheduling_decision, scheduling_decision_at DESC)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @classmethod
    def _filter_columns(cls, data: dict[str, Any], *, exclude: set[str] | None = None) -> dict[str, Any]:
        columns = set(ProductionPreplanOrder.__table__.columns.keys())
        excluded = exclude or set()
        return {key: value for key, value in data.items() if key in columns and key not in excluded}

    @classmethod
    async def get_preplan_order_list(
        cls,
        db: AsyncSession,
        query_object: ProductionPreplanOrderPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_schema(db)
        query = (
            select(ProductionPreplanOrder)
            .where(
                ProductionPreplanOrder.preplan_no.like(f"%{query_object.preplan_no}%")
                if query_object.preplan_no
                else True,
                ProductionPreplanOrder.project_no.like(f"%{query_object.project_no}%")
                if query_object.project_no
                else True,
                ProductionPreplanOrder.mold_no.like(f"%{query_object.mold_no}%")
                if query_object.mold_no
                else True,
                ProductionPreplanOrder.part_no.like(f"%{query_object.part_no}%")
                if query_object.part_no
                else True,
                ProductionPreplanOrder.part_name.like(f"%{query_object.part_name}%")
                if query_object.part_name
                else True,
                ProductionPreplanOrder.status == query_object.status
                if query_object.status
                else ProductionPreplanOrder.status.in_(list(cls.ACTIVE_STATUSES)),
                ProductionPreplanOrder.material_status == query_object.material_status
                if query_object.material_status
                else True,
                ProductionPreplanOrder.remote_sync_status == query_object.remote_sync_status
                if query_object.remote_sync_status
                else True,
                ProductionPreplanOrder.is_deleted == 0,
            )
            .order_by(ProductionPreplanOrder.id.desc())
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def get_by_id(cls, db: AsyncSession, preplan_order_id: int) -> ProductionPreplanOrder | None:
        await cls.ensure_schema(db)
        result = await db.execute(
            select(ProductionPreplanOrder).where(
                ProductionPreplanOrder.id == int(preplan_order_id),
                ProductionPreplanOrder.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_by_preplan_no_or_remote_demand_name(
        cls,
        db: AsyncSession,
        value: str,
    ) -> ProductionPreplanOrder | None:
        await cls.ensure_schema(db)
        normalized_value = str(value or "").strip()
        if not normalized_value:
            return None
        result = await db.execute(
            select(ProductionPreplanOrder).where(
                or_(
                    ProductionPreplanOrder.preplan_no == normalized_value,
                    ProductionPreplanOrder.remote_demand_name == normalized_value,
                ),
                ProductionPreplanOrder.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_list_by_preplan_nos_or_remote_demand_names(
        cls,
        db: AsyncSession,
        values: list[str],
    ) -> list[ProductionPreplanOrder]:
        await cls.ensure_schema(db)
        normalized_values = sorted({str(item or "").strip() for item in values if str(item or "").strip()})
        if not normalized_values:
            return []
        result = await db.execute(
            select(ProductionPreplanOrder)
            .where(
                or_(
                    ProductionPreplanOrder.preplan_no.in_(normalized_values),
                    ProductionPreplanOrder.remote_demand_name.in_(normalized_values),
                ),
                ProductionPreplanOrder.is_deleted == 0,
            )
            .order_by(ProductionPreplanOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_list_by_ids(cls, db: AsyncSession, ids: list[int]) -> list[ProductionPreplanOrder]:
        await cls.ensure_schema(db)
        normalized_ids = [int(item) for item in ids if item is not None]
        if not normalized_ids:
            return []
        result = await db.execute(
            select(ProductionPreplanOrder)
            .where(ProductionPreplanOrder.id.in_(normalized_ids), ProductionPreplanOrder.is_deleted == 0)
            .order_by(ProductionPreplanOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_preplan_order(cls, db: AsyncSession, item: ProductionPreplanOrderModel) -> ProductionPreplanOrder:
        await cls.ensure_schema(db)
        payload = cls._filter_columns(item.model_dump(exclude={"id", "created_at", "updated_at"}, exclude_none=True))
        db_item = ProductionPreplanOrder(**payload)
        db.add(db_item)
        await db.flush()
        return db_item

    @classmethod
    async def batch_add_preplan_orders(
        cls, db: AsyncSession, items: list[ProductionPreplanOrderModel]
    ) -> list[ProductionPreplanOrder]:
        await cls.ensure_schema(db)
        db_items: list[ProductionPreplanOrder] = []
        for item in items:
            payload = cls._filter_columns(item.model_dump(exclude={"id", "created_at", "updated_at"}, exclude_none=True))
            db_item = ProductionPreplanOrder(**payload)
            db.add(db_item)
            db_items.append(db_item)
        await db.flush()
        return db_items

    @classmethod
    async def update_preplan_order(cls, db: AsyncSession, item_id: int, payload: dict[str, Any]) -> None:
        await cls.ensure_schema(db)
        update_payload = cls._filter_columns(payload, exclude={"id"})
        if not update_payload:
            return
        update_payload["updated_at"] = update_payload.get("updated_at") or datetime.now()
        await db.execute(
            update(ProductionPreplanOrder).where(ProductionPreplanOrder.id == int(item_id)).values(**update_payload)
        )

    @classmethod
    async def count_today_preplan_orders(cls, db: AsyncSession, date_prefix: str) -> int:
        await cls.ensure_schema(db)
        prefix = f"PP{date_prefix}"
        result = await db.execute(
            select(func.max(ProductionPreplanOrder.preplan_no)).where(
                ProductionPreplanOrder.preplan_no.like(f"{prefix}%")
            )
        )
        max_preplan_no = result.scalar()
        if not max_preplan_no:
            return 0
        suffix = str(max_preplan_no)[len(prefix):]
        try:
            return int(suffix or 0)
        except (TypeError, ValueError):
            return 0

    @classmethod
    async def get_open_preplan_counts_by_part_ids(cls, db: AsyncSession, part_ids: list[int]) -> dict[int, int]:
        await cls.ensure_schema(db)
        normalized_part_ids = [int(item) for item in part_ids if item is not None]
        if not normalized_part_ids:
            return {}
        result = await db.execute(
            select(ProductionPreplanOrder.part_id, func.count(ProductionPreplanOrder.id))
            .where(
                ProductionPreplanOrder.part_id.in_(normalized_part_ids),
                ProductionPreplanOrder.status.in_(list(cls.ACTIVE_STATUSES)),
                ProductionPreplanOrder.is_deleted == 0,
            )
            .group_by(ProductionPreplanOrder.part_id)
        )
        return {int(row[0]): int(row[1] or 0) for row in result.all() if row[0] is not None}

    @classmethod
    async def get_open_preplan_orders_by_part_ids(
        cls, db: AsyncSession, part_ids: list[int]
    ) -> list[ProductionPreplanOrder]:
        await cls.ensure_schema(db)
        normalized_part_ids = [int(item) for item in part_ids if item is not None]
        if not normalized_part_ids:
            return []
        result = await db.execute(
            select(ProductionPreplanOrder)
            .where(
                ProductionPreplanOrder.part_id.in_(normalized_part_ids),
                ProductionPreplanOrder.status.in_(list(cls.ACTIVE_STATUSES)),
                ProductionPreplanOrder.is_deleted == 0,
            )
            .order_by(ProductionPreplanOrder.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_preplan_candidates(
        cls, db: AsyncSession, query_object: ProductionPreplanCandidateQueryModel
    ) -> list[dict[str, Any]]:
        await cls.ensure_schema(db)
        keyword = str(query_object.keyword or "").strip()
        process_id_expr = case(
            (or_(Part.process_id.is_(None), Part.process_id == ""), None),
            else_=cast(Part.process_id, BigInteger),
        )
        operation_summary = (
            select(
                ProcessOperation.process_id.label("process_id"),
                func.count(ProcessOperation.id).label("operation_count"),
                func.coalesce(func.sum(func.coalesce(ProcessOperation.hours, 0)), 0).label("plan_hours"),
                func.coalesce(func.sum(func.coalesce(ProcessOperation.reserve_hours, 0)), 0).label("reserve_hours"),
            )
            .where(ProcessOperation.is_deleted == 0)
            .group_by(ProcessOperation.process_id)
            .subquery()
        )
        formal_work_order_summary = (
            select(
                WorkOrder.part_id.label("part_id"),
                func.count(WorkOrder.id).label("formal_work_order_count"),
            )
            .where(WorkOrder.is_deleted == 0, WorkOrder.part_id.is_not(None))
            .group_by(WorkOrder.part_id)
            .subquery()
        )
        query = (
            select(
                Mold.project_id.label("project_id"),
                Mold.project_no.label("project_no"),
                Mold.id.label("mold_id"),
                Mold.mold_no.label("mold_no"),
                Mold.mold_name.label("mold_name"),
                Mold.priority.label("mold_priority"),
                Part.id.label("part_id"),
                Part.part_no.label("part_no"),
                Part.part_name.label("part_name"),
                func.coalesce(Part.quantity, 0).label("quantity"),
                process_id_expr.label("process_id"),
                Part.process_name.label("process_name"),
                func.coalesce(operation_summary.c.operation_count, 0).label("operation_count"),
                func.coalesce(operation_summary.c.plan_hours, 0).label("plan_hours"),
                func.coalesce(operation_summary.c.reserve_hours, 0).label("reserve_hours"),
                func.coalesce(formal_work_order_summary.c.formal_work_order_count, 0).label(
                    "formal_work_order_count"
                ),
            )
            .select_from(Part)
            .join(Mold, Mold.id == Part.mold_id)
            .outerjoin(operation_summary, operation_summary.c.process_id == process_id_expr)
            .outerjoin(formal_work_order_summary, formal_work_order_summary.c.part_id == Part.id)
            .where(
                Part.is_deleted == 0,
                Mold.is_deleted == 0,
                Mold.project_no.like(f"%{query_object.project_no}%") if query_object.project_no else True,
                Mold.mold_no.like(f"%{query_object.mold_no}%") if query_object.mold_no else True,
                Part.part_no.like(f"%{query_object.part_no}%") if query_object.part_no else True,
                Part.part_name.like(f"%{query_object.part_name}%") if query_object.part_name else True,
                or_(
                    Mold.project_no.like(f"%{keyword}%"),
                    Mold.mold_no.like(f"%{keyword}%"),
                    Mold.mold_name.like(f"%{keyword}%"),
                    Part.part_no.like(f"%{keyword}%"),
                    Part.part_name.like(f"%{keyword}%"),
                )
                if keyword
                else True,
            )
            .order_by(Mold.priority.desc().nullslast(), Mold.id.desc(), Part.id.desc())
            .limit(1000)
        )
        result = await db.execute(query)
        return [dict(row) for row in result.mappings().all()]
