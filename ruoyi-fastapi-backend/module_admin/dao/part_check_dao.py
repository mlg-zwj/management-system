from typing import Any

from sqlalchemy import delete, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.part_check_do import PartCheckRecord, PartCheckDetail
from module_admin.entity.vo.part_check_vo import (
    PartCheckRecordModel,
    PartCheckRecordPageQueryModel,
    PartCheckDetailModel,
    PartCheckDetailPageQueryModel,
)


class PartCheckRecordDao:
    @classmethod
    async def get_record_list(cls, db: AsyncSession, query_object: PartCheckRecordPageQueryModel, is_page: bool = False) -> PageModel | list[PartCheckRecordModel]:
        query = select(PartCheckRecord).where(PartCheckRecord.is_deleted == 0)
        if query_object.check_no:
            query = query.where(PartCheckRecord.check_no.like(f'%{query_object.check_no}%'))
        if query_object.mold_no:
            query = query.where(PartCheckRecord.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.mold_name:
            query = query.where(PartCheckRecord.mold_name.like(f'%{query_object.mold_name}%'))
        if query_object.check_result is not None:
            query = query.where(PartCheckRecord.check_result == query_object.check_result)
        if query_object.status is not None:
            query = query.where(PartCheckRecord.status == query_object.status)
        query = query.order_by(PartCheckRecord.created_at.desc())
        if is_page:
            count_query = select(func.count()).select_from(PartCheckRecord).where(PartCheckRecord.is_deleted == 0)
            if query_object.check_no:
                count_query = count_query.where(PartCheckRecord.check_no.like(f'%{query_object.check_no}%'))
            if query_object.mold_no:
                count_query = count_query.where(PartCheckRecord.mold_no.like(f'%{query_object.mold_no}%'))
            if query_object.mold_name:
                count_query = count_query.where(PartCheckRecord.mold_name.like(f'%{query_object.mold_name}%'))
            if query_object.check_result is not None:
                count_query = count_query.where(PartCheckRecord.check_result == query_object.check_result)
            if query_object.status is not None:
                count_query = count_query.where(PartCheckRecord.status == query_object.status)
            total = await db.scalar(count_query) or 0
            query = query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            records = (await db.execute(query)).scalars().all()
            has_next = total > query_object.page_num * query_object.page_size
            return PageModel(
                rows=[PartCheckRecordModel.model_validate(r) for r in records],
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                total=total,
                hasNext=has_next
            )
        else:
            records = (await db.execute(query)).scalars().all()
            return [PartCheckRecordModel.model_validate(r) for r in records]

    @classmethod
    async def get_record_by_id(cls, db: AsyncSession, record_id: int) -> PartCheckRecord | None:
        record = await db.execute(select(PartCheckRecord).where(PartCheckRecord.id == record_id, PartCheckRecord.is_deleted == 0))
        return record.scalar_one_or_none()

    @classmethod
    async def add_record_dao(cls, db: AsyncSession, record: PartCheckRecord) -> PartCheckRecord:
        db.add(record)
        await db.flush()
        return record

    @classmethod
    async def delete_record_dao(cls, db: AsyncSession, record_ids: list[int]) -> None:
        await db.execute(delete(PartCheckRecord).where(PartCheckRecord.id.in_(record_ids)))


class PartCheckDetailDao:
    @classmethod
    async def get_detail_list(cls, db: AsyncSession, query_object: PartCheckDetailPageQueryModel, is_page: bool = False) -> PageModel | list[PartCheckDetailModel]:
        query = select(PartCheckDetail)
        if query_object.record_id:
            query = query.where(PartCheckDetail.record_id == query_object.record_id)
        if query_object.part_no:
            query = query.where(PartCheckDetail.part_no.like(f'%{query_object.part_no}%'))
        if query_object.part_name:
            query = query.where(PartCheckDetail.part_name.like(f'%{query_object.part_name}%'))
        if query_object.is_complete is not None:
            query = query.where(PartCheckDetail.is_complete == query_object.is_complete)
        query = query.order_by(PartCheckDetail.created_at.desc())
        if is_page:
            count_query = select(func.count()).select_from(PartCheckDetail)
            if query_object.record_id:
                count_query = count_query.where(PartCheckDetail.record_id == query_object.record_id)
            if query_object.part_no:
                count_query = count_query.where(PartCheckDetail.part_no.like(f'%{query_object.part_no}%'))
            if query_object.part_name:
                count_query = count_query.where(PartCheckDetail.part_name.like(f'%{query_object.part_name}%'))
            if query_object.is_complete is not None:
                count_query = count_query.where(PartCheckDetail.is_complete == query_object.is_complete)
            total = await db.scalar(count_query) or 0
            query = query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            details = (await db.execute(query)).scalars().all()
            has_next = total > query_object.page_num * query_object.page_size
            return PageModel(
                rows=[PartCheckDetailModel.model_validate(d) for d in details],
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                total=total,
                hasNext=has_next
            )
        else:
            details = (await db.execute(query)).scalars().all()
            return [PartCheckDetailModel.model_validate(d) for d in details]

    @classmethod
    async def add_details_dao(cls, db: AsyncSession, details: list[PartCheckDetail]) -> None:
        db.add_all(details)

    @classmethod
    async def delete_detail_by_record_dao(cls, db: AsyncSession, record_id: int) -> None:
        await db.execute(delete(PartCheckDetail).where(PartCheckDetail.record_id == record_id))
