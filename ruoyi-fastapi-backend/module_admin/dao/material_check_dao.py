from typing import Any

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_check_record_do import MaterialCheckRecord
from module_admin.entity.do.material_check_detail_do import MaterialCheckDetail
from module_admin.entity.vo.material_check_vo import (
    MaterialCheckRecordPageQueryModel,
    MaterialCheckDetailPageQueryModel,
)
from utils.page_util import PageUtil


class MaterialCheckRecordDao:
    """
    物料齐套检查记录数据库操作层
    """

    @staticmethod
    def _normalize_record_time(record: MaterialCheckRecord | dict[str, Any]) -> MaterialCheckRecord | dict[str, Any]:
        if isinstance(record, dict):
            check_time = record.get('checkTime') or record.get('check_time')
            created_at = record.get('createdAt') or record.get('created_at')
            year = getattr(check_time, 'year', None)
            if check_time is None or (year is not None and year <= 1970):
                record['checkTime'] = created_at
                record['check_time'] = created_at
            return record

        check_time = getattr(record, 'check_time', None)
        created_at = getattr(record, 'created_at', None)
        if check_time is None or getattr(check_time, 'year', 1971) <= 1970:
            record.check_time = created_at
        return record

    @classmethod
    async def get_record_by_id(cls, db: AsyncSession, record_id: int) -> MaterialCheckRecord | None:
        record_info = (
            await db.execute(select(MaterialCheckRecord).where(MaterialCheckRecord.id == record_id))
        ).scalars().first()
        return cls._normalize_record_time(record_info) if record_info else None

    @classmethod
    async def get_record_list(
        cls, db: AsyncSession, query_object: MaterialCheckRecordPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(MaterialCheckRecord)
            .where(
                MaterialCheckRecord.check_no.like(f'%{query_object.check_no}%') if query_object.check_no else True,
                MaterialCheckRecord.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                MaterialCheckRecord.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                MaterialCheckRecord.project_id == query_object.project_id if query_object.project_id is not None else True,
                MaterialCheckRecord.status == query_object.status if query_object.status is not None else True,
                MaterialCheckRecord.check_result == query_object.check_result
                if query_object.check_result is not None
                else True,
                MaterialCheckRecord.is_deleted == 0,
            )
            .order_by(MaterialCheckRecord.id.desc())
            .distinct()
        )
        record_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        if hasattr(record_list, 'rows'):
          record_list.rows = [cls._normalize_record_time(item) for item in record_list.rows]
        elif isinstance(record_list, list):
          record_list = [cls._normalize_record_time(item) for item in record_list]
        return record_list

    @classmethod
    async def add_record_dao(cls, db: AsyncSession, record: MaterialCheckRecord) -> MaterialCheckRecord:
        db.add(record)
        await db.flush()
        return record

    @classmethod
    async def edit_record_dao(cls, db: AsyncSession, record: dict) -> None:
        await db.execute(
            update(MaterialCheckRecord).where(MaterialCheckRecord.id == record.get('id')).values(**record)
        )

    @classmethod
    async def delete_record_dao(cls, db: AsyncSession, record_ids: list[int]) -> None:
        await db.execute(delete(MaterialCheckRecord).where(MaterialCheckRecord.id.in_(record_ids)))


class MaterialCheckDetailDao:
    """
    物料齐套检查明细数据库操作层
    """

    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        statements = [
            "ALTER TABLE material_check_detail ADD COLUMN IF NOT EXISTS total_stock_quantity NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE material_check_detail ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE material_check_detail ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE material_check_detail ADD COLUMN IF NOT EXISTS reserved_quantity NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE material_check_detail ADD COLUMN IF NOT EXISTS issued_quantity NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE material_check_detail ADD COLUMN IF NOT EXISTS consumed_quantity NUMERIC(10, 3) DEFAULT 0",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @classmethod
    async def get_detail_list(
        cls, db: AsyncSession, query_object: MaterialCheckDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_schema(db)
        query = (
            select(MaterialCheckDetail)
            .where(
                MaterialCheckDetail.record_id == query_object.record_id if query_object.record_id is not None else True,
                MaterialCheckDetail.check_no.like(f'%{query_object.check_no}%') if query_object.check_no else True,
                MaterialCheckDetail.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
                MaterialCheckDetail.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                MaterialCheckDetail.is_complete == query_object.is_complete if query_object.is_complete is not None else True,
            )
            .order_by(MaterialCheckDetail.id.asc())
            .distinct()
        )
        detail_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return detail_list

    @classmethod
    async def add_detail_dao(cls, db: AsyncSession, detail: MaterialCheckDetail) -> MaterialCheckDetail:
        await cls.ensure_schema(db)
        db.add(detail)
        await db.flush()
        return detail

    @classmethod
    async def add_details_dao(cls, db: AsyncSession, details: list[MaterialCheckDetail]) -> None:
        await cls.ensure_schema(db)
        db.add_all(details)
        await db.flush()

    @classmethod
    async def delete_detail_by_record_dao(cls, db: AsyncSession, record_id: int) -> None:
        await cls.ensure_schema(db)
        await db.execute(delete(MaterialCheckDetail).where(MaterialCheckDetail.record_id == record_id))
