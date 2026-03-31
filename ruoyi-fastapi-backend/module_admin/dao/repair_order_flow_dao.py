from sqlalchemy import desc, select, update
from sqlalchemy.ext.asyncio import AsyncSession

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
        db_obj = RepairOrderPlan(**plan)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def update_plan(cls, db: AsyncSession, plan_id: int, update_data: dict) -> None:
        await db.execute(update(RepairOrderPlan).where(RepairOrderPlan.id == plan_id).values(**update_data))

    @classmethod
    async def add_review(cls, db: AsyncSession, review: dict) -> RepairOrderReview:
        db_obj = RepairOrderReview(**review)
        db.add(db_obj)
        await db.flush()
        return db_obj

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
        db_obj = RepairOrderProgress(**progress)
        db.add(db_obj)
        await db.flush()
        return db_obj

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
        db_obj = RepairOrderAcceptance(**acceptance)
        db.add(db_obj)
        await db.flush()
        return db_obj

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
        db_obj = RepairOrderActionLog(**action)
        db.add(db_obj)
        await db.flush()
        return db_obj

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
