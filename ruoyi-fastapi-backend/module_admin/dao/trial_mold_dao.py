from typing import Any

from sqlalchemy import delete, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.trial_mold_do import TrialMold, Delivery
from module_admin.entity.vo.trial_mold_vo import (
    TrialMoldModel,
    TrialMoldPageQueryModel,
    DeliveryModel,
    DeliveryPageQueryModel,
)


class TrialMoldDao:
    @classmethod
    async def get_trial_mold_list(cls, db: AsyncSession, query_object: TrialMoldPageQueryModel, is_page: bool = False) -> PageModel | list[TrialMoldModel]:
        query = select(TrialMold).where(TrialMold.is_deleted == 0)
        if query_object.trial_no:
            query = query.where(TrialMold.trial_no.like(f'%{query_object.trial_no}%'))
        if query_object.mold_no:
            query = query.where(TrialMold.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.mold_name:
            query = query.where(TrialMold.mold_name.like(f'%{query_object.mold_name}%'))
        if query_object.trial_type:
            query = query.where(TrialMold.trial_type == query_object.trial_type)
        if query_object.status:
            query = query.where(TrialMold.status == query_object.status)
        query = query.order_by(TrialMold.created_at.desc())
        if is_page:
            count_query = select(func.count()).select_from(TrialMold).where(TrialMold.is_deleted == 0)
            if query_object.trial_no:
                count_query = count_query.where(TrialMold.trial_no.like(f'%{query_object.trial_no}%'))
            if query_object.mold_no:
                count_query = count_query.where(TrialMold.mold_no.like(f'%{query_object.mold_no}%'))
            if query_object.mold_name:
                count_query = count_query.where(TrialMold.mold_name.like(f'%{query_object.mold_name}%'))
            if query_object.trial_type:
                count_query = count_query.where(TrialMold.trial_type == query_object.trial_type)
            if query_object.status:
                count_query = count_query.where(TrialMold.status == query_object.status)
            total = await db.scalar(count_query) or 0
            query = query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            records = (await db.execute(query)).scalars().all()
            has_next = total > query_object.page_num * query_object.page_size
            return PageModel(
                rows=[TrialMoldModel.model_validate(r) for r in records],
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                total=total,
                hasNext=has_next
            )
        else:
            records = (await db.execute(query)).scalars().all()
            return [TrialMoldModel.model_validate(r) for r in records]

    @classmethod
    async def get_trial_mold_by_id(cls, db: AsyncSession, trial_id: int) -> TrialMold | None:
        trial = await db.execute(select(TrialMold).where(TrialMold.id == trial_id, TrialMold.is_deleted == 0))
        return trial.scalar_one_or_none()

    @classmethod
    async def add_trial_mold_dao(cls, db: AsyncSession, trial: TrialMold) -> TrialMold:
        db.add(trial)
        await db.flush()
        return trial

    @classmethod
    async def update_trial_mold_dao(cls, db: AsyncSession, trial: dict) -> None:
        await db.execute(
            TrialMold.__table__.update().where(TrialMold.id == trial['id']).values(**trial)
        )

    @classmethod
    async def delete_trial_mold_dao(cls, db: AsyncSession, trial_ids: list[int]) -> None:
        await db.execute(delete(TrialMold).where(TrialMold.id.in_(trial_ids)))


class DeliveryDao:
    @classmethod
    async def get_delivery_list(cls, db: AsyncSession, query_object: DeliveryPageQueryModel, is_page: bool = False) -> PageModel | list[DeliveryModel]:
        query = select(Delivery).where(Delivery.is_deleted == 0)
        if query_object.delivery_no:
            query = query.where(Delivery.delivery_no.like(f'%{query_object.delivery_no}%'))
        if query_object.mold_id is not None:
            query = query.where(Delivery.mold_id == query_object.mold_id)
        if query_object.mold_no:
            query = query.where(Delivery.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.mold_name:
            query = query.where(Delivery.mold_name.like(f'%{query_object.mold_name}%'))
        if query_object.customer_name:
            query = query.where(Delivery.customer_name.like(f'%{query_object.customer_name}%'))
        if query_object.status:
            query = query.where(Delivery.status == query_object.status)
        if query_object.acceptance_result is not None:
            query = query.where(Delivery.acceptance_result == query_object.acceptance_result)
        query = query.order_by(Delivery.created_at.desc())
        if is_page:
            count_query = select(func.count()).select_from(Delivery).where(Delivery.is_deleted == 0)
            if query_object.delivery_no:
                count_query = count_query.where(Delivery.delivery_no.like(f'%{query_object.delivery_no}%'))
            if query_object.mold_id is not None:
                count_query = count_query.where(Delivery.mold_id == query_object.mold_id)
            if query_object.mold_no:
                count_query = count_query.where(Delivery.mold_no.like(f'%{query_object.mold_no}%'))
            if query_object.mold_name:
                count_query = count_query.where(Delivery.mold_name.like(f'%{query_object.mold_name}%'))
            if query_object.customer_name:
                count_query = count_query.where(Delivery.customer_name.like(f'%{query_object.customer_name}%'))
            if query_object.status:
                count_query = count_query.where(Delivery.status == query_object.status)
            if query_object.acceptance_result is not None:
                count_query = count_query.where(Delivery.acceptance_result == query_object.acceptance_result)
            total = await db.scalar(count_query) or 0
            query = query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            records = (await db.execute(query)).scalars().all()
            has_next = total > query_object.page_num * query_object.page_size
            return PageModel(
                rows=[DeliveryModel.model_validate(r) for r in records],
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                total=total,
                hasNext=has_next
            )
        else:
            records = (await db.execute(query)).scalars().all()
            return [DeliveryModel.model_validate(r) for r in records]

    @classmethod
    async def get_delivery_by_id(cls, db: AsyncSession, delivery_id: int) -> Delivery | None:
        delivery = await db.execute(select(Delivery).where(Delivery.id == delivery_id, Delivery.is_deleted == 0))
        return delivery.scalar_one_or_none()

    @classmethod
    async def add_delivery_dao(cls, db: AsyncSession, delivery: Delivery) -> Delivery:
        db.add(delivery)
        await db.flush()
        return delivery

    @classmethod
    async def update_delivery_dao(cls, db: AsyncSession, delivery: dict) -> None:
        await db.execute(
            Delivery.__table__.update().where(Delivery.id == delivery['id']).values(**delivery)
        )

    @classmethod
    async def delete_delivery_dao(cls, db: AsyncSession, delivery_ids: list[int]) -> None:
        await db.execute(delete(Delivery).where(Delivery.id.in_(delivery_ids)))
