from sqlalchemy import desc, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import DataBaseConfig
from module_admin.entity.do.repair_order_flow_do import (
    RepairOrderAcceptance,
    RepairOrderActionLog,
    RepairOrderPlan,
    RepairOrderProgress,
    RepairOrderReview,
)


class RepairOrderFlowDao:
    """
    Repair order flow data access.
    """

    _SEQUENCE_SYNC_TABLES = frozenset(
        {
            RepairOrderPlan.__tablename__,
            RepairOrderReview.__tablename__,
            RepairOrderProgress.__tablename__,
            RepairOrderAcceptance.__tablename__,
            RepairOrderActionLog.__tablename__,
        }
    )

    @classmethod
    async def _add_with_sequence_repair(cls, db: AsyncSession, model, payload: dict):
        try:
            return await cls._flush_model(db, model, payload)
        except IntegrityError as exc:
            if not cls._is_sequence_conflict(exc, model.__tablename__):
                raise

        await cls._sync_identity_sequence(db, model.__tablename__)
        return await cls._flush_model(db, model, payload)

    @classmethod
    async def _flush_model(cls, db: AsyncSession, model, payload: dict):
        async with db.begin_nested():
            db_obj = model(**payload)
            db.add(db_obj)
            await db.flush()
            return db_obj

    @classmethod
    def _is_sequence_conflict(cls, exc: IntegrityError, table_name: str) -> bool:
        if DataBaseConfig.db_type != 'postgresql':
            return False
        error_text = str(getattr(exc, 'orig', exc))
        return f'"{table_name}_pkey"' in error_text

    @classmethod
    async def _sync_identity_sequence(cls, db: AsyncSession, table_name: str, column_name: str = 'id') -> None:
        if DataBaseConfig.db_type != 'postgresql':
            return
        if table_name not in cls._SEQUENCE_SYNC_TABLES or column_name != 'id':
            raise ValueError(f'unsupported sequence sync target: {table_name}.{column_name}')

        await db.execute(
            text(
                f"""
                SELECT setval(
                    pg_get_serial_sequence('public.{table_name}', '{column_name}'),
                    COALESCE((SELECT MAX({column_name}) FROM public.{table_name}), 0) + 1,
                    false
                )
                """
            )
        )

    @classmethod
    async def get_plan_list(cls, db: AsyncSession, repair_order_id: int) -> list[RepairOrderPlan]:
        result = (
            await db.execute(
                select(RepairOrderPlan)
                .where(RepairOrderPlan.repair_order_id == repair_order_id)
                .order_by(desc(RepairOrderPlan.plan_version), desc(RepairOrderPlan.id))
            )
        ).scalars().all()
        return list(result)

    @classmethod
    async def get_current_plan(cls, db: AsyncSession, repair_order_id: int) -> RepairOrderPlan | None:
        result = (
            await db.execute(
                select(RepairOrderPlan)
                .where(RepairOrderPlan.repair_order_id == repair_order_id, RepairOrderPlan.is_current == 1)
                .order_by(desc(RepairOrderPlan.plan_version), desc(RepairOrderPlan.id))
            )
        ).scalars().first()
        return result

    @classmethod
    async def get_next_plan_version(cls, db: AsyncSession, repair_order_id: int) -> int:
        plans = await cls.get_plan_list(db, repair_order_id)
        return (plans[0].plan_version if plans else 0) + 1

    @classmethod
    async def clear_current_plan_flag(cls, db: AsyncSession, repair_order_id: int) -> None:
        await db.execute(
            update(RepairOrderPlan)
            .where(RepairOrderPlan.repair_order_id == repair_order_id, RepairOrderPlan.is_current == 1)
            .values(is_current=0)
        )

    @classmethod
    async def add_plan(cls, db: AsyncSession, plan: dict) -> RepairOrderPlan:
        return await cls._add_with_sequence_repair(db, RepairOrderPlan, plan)

    @classmethod
    async def update_plan(cls, db: AsyncSession, plan_id: int, update_data: dict) -> None:
        await db.execute(update(RepairOrderPlan).where(RepairOrderPlan.id == plan_id).values(**update_data))

    @classmethod
    async def add_review(cls, db: AsyncSession, review: dict) -> RepairOrderReview:
        return await cls._add_with_sequence_repair(db, RepairOrderReview, review)

    @classmethod
    async def get_review_list(cls, db: AsyncSession, repair_order_id: int) -> list[RepairOrderReview]:
        result = (
            await db.execute(
                select(RepairOrderReview)
                .where(RepairOrderReview.repair_order_id == repair_order_id)
                .order_by(desc(RepairOrderReview.id))
            )
        ).scalars().all()
        return list(result)

    @classmethod
    async def add_progress(cls, db: AsyncSession, progress: dict) -> RepairOrderProgress:
        return await cls._add_with_sequence_repair(db, RepairOrderProgress, progress)

    @classmethod
    async def get_progress_list(cls, db: AsyncSession, repair_order_id: int) -> list[RepairOrderProgress]:
        result = (
            await db.execute(
                select(RepairOrderProgress)
                .where(RepairOrderProgress.repair_order_id == repair_order_id)
                .order_by(desc(RepairOrderProgress.id))
            )
        ).scalars().all()
        return list(result)

    @classmethod
    async def add_acceptance(cls, db: AsyncSession, acceptance: dict) -> RepairOrderAcceptance:
        return await cls._add_with_sequence_repair(db, RepairOrderAcceptance, acceptance)

    @classmethod
    async def get_acceptance_list(cls, db: AsyncSession, repair_order_id: int) -> list[RepairOrderAcceptance]:
        result = (
            await db.execute(
                select(RepairOrderAcceptance)
                .where(RepairOrderAcceptance.repair_order_id == repair_order_id)
                .order_by(desc(RepairOrderAcceptance.id))
            )
        ).scalars().all()
        return list(result)

    @classmethod
    async def add_action_log(cls, db: AsyncSession, action: dict) -> RepairOrderActionLog:
        return await cls._add_with_sequence_repair(db, RepairOrderActionLog, action)

    @classmethod
    async def get_action_log_list(cls, db: AsyncSession, repair_order_id: int) -> list[RepairOrderActionLog]:
        result = (
            await db.execute(
                select(RepairOrderActionLog)
                .where(RepairOrderActionLog.repair_order_id == repair_order_id)
                .order_by(desc(RepairOrderActionLog.id))
            )
        ).scalars().all()
        return list(result)
