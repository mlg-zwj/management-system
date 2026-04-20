from datetime import datetime

from sqlalchemy import update, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.vo.work_order_material_reservation_vo import WorkOrderMaterialReservationModel


class WorkOrderMaterialReservationDao:
    @classmethod
    async def batch_add(
        cls, db: AsyncSession, reservations: list[WorkOrderMaterialReservationModel]
    ) -> list[WorkOrderMaterialReservation]:
        db_rows: list[WorkOrderMaterialReservation] = []
        for reservation in reservations:
            db_row = WorkOrderMaterialReservation(
                **reservation.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
            )
            db.add(db_row)
            db_rows.append(db_row)
        await db.flush()
        return db_rows

    @classmethod
    async def get_by_work_order_ids(
        cls,
        db: AsyncSession,
        work_order_ids: list[int],
        *,
        include_released: bool = True,
    ) -> list[WorkOrderMaterialReservation]:
        if not work_order_ids:
            return []
        query = select(WorkOrderMaterialReservation).where(
            WorkOrderMaterialReservation.work_order_id.in_(work_order_ids),
            WorkOrderMaterialReservation.is_deleted == 0,
        )
        if not include_released:
            query = query.where(WorkOrderMaterialReservation.reservation_status == 0)
        query = query.order_by(
            WorkOrderMaterialReservation.work_order_id.asc(),
            WorkOrderMaterialReservation.id.asc(),
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def release_active_by_work_order_ids(
        cls,
        db: AsyncSession,
        work_order_ids: list[int],
        *,
        released_by: int | None = None,
        release_reason: str | None = None,
    ) -> int:
        if not work_order_ids:
            return 0
        result = await db.execute(
            update(WorkOrderMaterialReservation)
            .where(
                WorkOrderMaterialReservation.work_order_id.in_(work_order_ids),
                WorkOrderMaterialReservation.is_deleted == 0,
                WorkOrderMaterialReservation.reservation_status == 0,
            )
            .values(
                reservation_status=1,
                released_quantity=WorkOrderMaterialReservation.reserved_quantity,
                release_reason=release_reason,
                released_at=datetime.now(),
                released_by=released_by,
                updated_at=datetime.now(),
                updated_by=released_by,
            )
        )
        return int(result.rowcount or 0)
