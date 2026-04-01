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
from utils.page_util import PageUtil


class PartCheckRecordDao:
    @staticmethod
    def _normalize_record_time(record: PartCheckRecord | dict[str, Any]) -> PartCheckRecord | dict[str, Any]:
        if isinstance(record, dict):
            check_time = record.get('checkTime') or record.get('check_time')
            created_at = record.get('createdAt') or record.get('created_at')
            # 检查 check_time 是否有效
            if check_time:
                # 尝试解析日期
                from datetime import datetime
                try:
                    # 处理字符串格式的日期
                    if isinstance(check_time, str):
                        # 尝试解析ISO格式的日期字符串
                        dt = datetime.fromisoformat(check_time.replace('Z', '+00:00'))
                        if dt.year <= 1970:
                            record['checkTime'] = created_at
                            record['check_time'] = created_at
                    else:
                        # 处理 datetime 对象
                        year = getattr(check_time, 'year', None)
                        if year is not None and year <= 1970:
                            record['checkTime'] = created_at
                            record['check_time'] = created_at
                except (ValueError, AttributeError):
                    # 解析失败，使用创建时间
                    record['checkTime'] = created_at
                    record['check_time'] = created_at
            else:
                # 没有检查时间，使用创建时间
                record['checkTime'] = created_at
                record['check_time'] = created_at
            return record

        check_time = getattr(record, 'check_time', None)
        created_at = getattr(record, 'created_at', None)
        if check_time is None or getattr(check_time, 'year', 1971) <= 1970:
            record.check_time = created_at
        return record

    @classmethod
    async def get_record_list(cls, db: AsyncSession, query_object: PartCheckRecordPageQueryModel, is_page: bool = False) -> PageModel | list[dict[str, Any]]:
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
        record_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        if hasattr(record_list, 'rows'):
            record_list.rows = [cls._normalize_record_time(item) for item in record_list.rows]
        elif isinstance(record_list, list):
            record_list = [cls._normalize_record_time(item) for item in record_list]
        return record_list

    @classmethod
    async def get_record_by_id(cls, db: AsyncSession, record_id: int) -> PartCheckRecord | None:
        record = await db.execute(select(PartCheckRecord).where(PartCheckRecord.id == record_id, PartCheckRecord.is_deleted == 0))
        result = record.scalar_one_or_none()
        return cls._normalize_record_time(result) if result else None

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
