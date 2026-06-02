from typing import Any

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.part_inventory_do import PartInventory
from module_admin.entity.vo.part_inventory_vo import PartInventoryModel, PartInventoryPageQueryModel
from utils.page_util import PageUtil


class PartInventoryDao:
    """Part inventory data access layer."""

    @staticmethod
    def _column_names() -> set[str]:
        return {column.name for column in PartInventory.__table__.columns}

    @classmethod
    async def get_part_inventory_by_id(cls, db: AsyncSession, part_inventory_id: int) -> PartInventory | None:
        return (
            await db.execute(
                select(PartInventory).where(
                    PartInventory.id == part_inventory_id,
                )
            )
        ).scalars().first()

    @classmethod
    async def get_part_inventory_by_callback_ref(
        cls, db: AsyncSession, callback_ref: str, source_type: str | None = None
    ) -> PartInventory | None:
        conditions = [PartInventory.callback_ref == callback_ref]
        if source_type:
            conditions.append(PartInventory.source_type == source_type)
        return (await db.execute(select(PartInventory).where(*conditions).order_by(PartInventory.id.desc()))).scalars().first()

    @classmethod
    async def get_part_inventory_list_by_ids(
        cls, db: AsyncSession, part_inventory_ids: list[int]
    ) -> list[PartInventory]:
        if not part_inventory_ids:
            return []
        rows = (
            await db.execute(
                select(PartInventory).where(
                    PartInventory.id.in_(part_inventory_ids),
                )
            )
        ).scalars().all()
        return list(rows)

    @classmethod
    async def get_part_inventory_list(
        cls, db: AsyncSession, query_object: PartInventoryPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(PartInventory)
            .where(
                PartInventory.inventory_no.like(f'%{query_object.inventory_no}%')
                if query_object.inventory_no
                else True,
                PartInventory.inventory_type == query_object.inventory_type if query_object.inventory_type else True,
                PartInventory.warehouse_id == query_object.warehouse_id
                if query_object.warehouse_id is not None
                else True,
                PartInventory.warehouse_no.like(f'%{query_object.warehouse_no}%')
                if query_object.warehouse_no
                else True,
                PartInventory.warehouse_name.like(f'%{query_object.warehouse_name}%')
                if query_object.warehouse_name
                else True,
                PartInventory.project_no.like(f'%{query_object.project_no}%') if query_object.project_no else True,
                PartInventory.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                PartInventory.mold_name.like(f'%{query_object.mold_name}%') if query_object.mold_name else True,
                PartInventory.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                PartInventory.part_name.like(f'%{query_object.part_name}%') if query_object.part_name else True,
                PartInventory.completed_operation_text.like(f'%{query_object.completed_operation_text}%')
                if query_object.completed_operation_text
                else True,
                PartInventory.delivery_no.like(f'%{query_object.delivery_no}%') if query_object.delivery_no else True,
                PartInventory.source_type == query_object.source_type if query_object.source_type else True,
                PartInventory.source_no.like(f'%{query_object.source_no}%') if query_object.source_no else True,
                PartInventory.status == query_object.status if query_object.status else True,
                PartInventory.inventory_status == query_object.inventory_status if query_object.inventory_status else True,
                PartInventory.quality_status == query_object.quality_status if query_object.quality_status else True,
                PartInventory.callback_ref == query_object.callback_ref if query_object.callback_ref else True,
                PartInventory.source_system == query_object.source_system if query_object.source_system else True,
                PartInventory.source_order_no.like(f'%{query_object.source_order_no}%')
                if query_object.source_order_no
                else True,
                PartInventory.created_at >= query_object.begin_time if query_object.begin_time else True,
                PartInventory.created_at <= query_object.end_time if query_object.end_time else True,
            )
            .order_by(PartInventory.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_part_inventory_dao(cls, db: AsyncSession, part_inventory: PartInventoryModel) -> PartInventory:
        allowed_columns = cls._column_names()
        payload = {
            key: value
            for key, value in part_inventory.model_dump(
                exclude={'id', 'inventory_type_label', 'status_label', 'source_type_label', 'created_at', 'updated_at'},
                exclude_none=True,
            ).items()
            if key in allowed_columns
        }
        db_part_inventory = PartInventory(**payload)
        db.add(db_part_inventory)
        await db.flush()
        return db_part_inventory

    @classmethod
    async def get_latest_inventory_no_by_prefix(cls, db: AsyncSession, prefix: str) -> str | None:
        result = await db.execute(
            text(
                """
                SELECT inventory_no
                FROM part_inventory
                WHERE inventory_no LIKE :prefix
                ORDER BY inventory_no DESC
                LIMIT 1
                """
            ),
            {'prefix': f'{prefix}%'},
        )
        return result.scalar_one_or_none()

    @classmethod
    async def edit_part_inventory_dao(cls, db: AsyncSession, part_inventory: dict) -> None:
        allowed_columns = cls._column_names()
        payload = {key: value for key, value in part_inventory.items() if key in allowed_columns and key != 'id'}
        await db.execute(update(PartInventory).where(PartInventory.id == part_inventory.get('id')).values(**payload))

    @classmethod
    async def update_quantity_and_status(
        cls,
        db: AsyncSession,
        inventory_id: int,
        *,
        quantity,
        inventory_status: str | None = None,
        quality_status: str | None = None,
    ) -> None:
        payload = {'quantity': quantity}
        if inventory_status is not None:
            payload['inventory_status'] = inventory_status
        if quality_status is not None:
            payload['quality_status'] = quality_status
            payload['status'] = quality_status
        await db.execute(update(PartInventory).where(PartInventory.id == inventory_id).values(**payload))

    @classmethod
    async def delete_part_inventory_dao(
        cls, db: AsyncSession, part_inventory_ids: list[int], updated_by: int | None = None
    ) -> None:
        await db.execute(delete(PartInventory).where(PartInventory.id.in_(part_inventory_ids)))

    @classmethod
    async def delete_finished_inventory_by_work_report_ids(cls, db: AsyncSession, work_report_ids: list[int]) -> None:
        if not work_report_ids:
            return
        await db.execute(
            text(
                """
                DELETE FROM part_inventory
                 WHERE inventory_type = 'finished'
                   AND source_type = 'production'
                   AND completed_operation_json ->> 'source' = 'work_report_quality'
                   AND (completed_operation_json ->> 'workReportId')::bigint = ANY(:work_report_ids)
                """
            ),
            {'work_report_ids': work_report_ids},
        )
