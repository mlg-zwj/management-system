from typing import Any

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from config.env import DataBaseConfig
from exceptions.exception import ServiceException
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.part_vo import PartModel, PartPageQueryModel
from utils.page_util import PageUtil


class PartDao:
    """
    Part data access layer.
    """

    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        required_columns = [
            'nc_program_status',
            'nc_program_status_label',
            'nc_program_check_message',
            'nc_program_missing_names',
            'nc_program_verified_at',
            'nc_program_check_source',
            'nc_program_check_version',
        ]
        existing_columns = await cls._get_table_columns(db, 'part')
        missing_columns = [column for column in required_columns if column not in existing_columns]
        if missing_columns:
            raise ServiceException(
                message=(
                    'part 表缺少 NC 校验相关字段：'
                    f'{", ".join(missing_columns)}，请先执行数据库变更后再重试'
                )
            )
        cls._schema_ready = True

    @classmethod
    async def _get_table_columns(cls, db: AsyncSession, table_name: str) -> set[str]:
        schema_condition = "table_schema = current_schema()" if DataBaseConfig.db_type == 'postgresql' else "table_schema = DATABASE()"
        rows = (
            await db.execute(
                text(
                    f"""
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE {schema_condition}
                      AND table_name = :table_name
                    """
                ),
                {'table_name': table_name},
            )
        ).all()
        return {
            str(row[0]).strip()
            for row in rows
            if row and row[0] is not None
        }

    @classmethod
    async def get_part_by_id(cls, db: AsyncSession, part_id: int) -> Part | None:
        await cls.ensure_schema(db)
        return (await db.execute(select(Part).where(Part.id == part_id))).scalars().first()

    @classmethod
    async def get_part_by_mold_and_part_no(
        cls,
        db: AsyncSession,
        mold_id: int | None,
        part_no: str,
        *,
        include_deleted: bool = False,
    ) -> Part | None:
        await cls.ensure_schema(db)
        if not part_no:
            return None
        conditions = [Part.part_no == part_no]
        if mold_id is None:
            conditions.append(Part.mold_id.is_(None))
        else:
            conditions.append(Part.mold_id == mold_id)
        if not include_deleted:
            conditions.append(Part.is_deleted == 0)
        return (await db.execute(select(Part).where(*conditions).order_by(Part.id.desc()))).scalars().first()

    @classmethod
    async def get_part_by_part_no(cls, db: AsyncSession, part_no: str) -> Part | None:
        await cls.ensure_schema(db)
        if not part_no:
            return None
        return (await db.execute(select(Part).where(Part.part_no == part_no, Part.is_deleted == 0))).scalars().first()

    @classmethod
    async def get_part_by_part_no_any(cls, db: AsyncSession, part_no: str) -> Part | None:
        await cls.ensure_schema(db)
        if not part_no:
            return None
        return (await db.execute(select(Part).where(Part.part_no == part_no).order_by(Part.id.desc()))).scalars().first()

    @classmethod
    async def get_part_list_by_ids(cls, db: AsyncSession, part_ids: list[int]) -> list[Part]:
        await cls.ensure_schema(db)
        if not part_ids:
            return []
        result = await db.execute(select(Part).where(Part.id.in_(part_ids), Part.is_deleted == 0))
        return list(result.scalars().all())

    @classmethod
    async def get_part_list_by_mold_id(cls, db: AsyncSession, mold_id: int) -> list[Part]:
        await cls.ensure_schema(db)
        if mold_id is None:
            return []
        result = await db.execute(
            select(Part).where(Part.mold_id == mold_id, Part.is_deleted == 0).order_by(Part.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_parts_by_mold_ids(cls, db: AsyncSession, mold_ids: list[int]) -> list[Part]:
        await cls.ensure_schema(db)
        if not mold_ids:
            return []
        result = await db.execute(
            select(Part).where(Part.mold_id.in_(mold_ids), Part.is_deleted == 0).order_by(Part.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_part_list(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_schema(db)
        part_columns = [getattr(Part, column.name) for column in Part.__table__.columns]
        query = (
            select(*part_columns)
            .where(
                Part.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                Part.part_name.like(f'%{query_object.part_name}%') if query_object.part_name else True,
                Part.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                Part.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                Part.category.like(f'%{query_object.category}%') if query_object.category else True,
                Part.is_deleted == 0,
            )
            .order_by(Part.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_part_dao(cls, db: AsyncSession, part: PartModel) -> Part:
        await cls.ensure_schema(db)
        db_part = Part(**part.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_part)
        await db.flush()
        return db_part

    @classmethod
    async def edit_part_dao(cls, db: AsyncSession, part: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(update(Part).where(Part.id == part.get('id')).values(**part))

    @classmethod
    async def delete_part_dao(cls, db: AsyncSession, part_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        await db.execute(update(Part).where(Part.id.in_(part_ids)).values(is_deleted=1))

    @classmethod
    async def delete_parts_by_mold_ids_hard(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        if not mold_ids:
            return
        await db.execute(delete(Part).where(Part.mold_id.in_(mold_ids)))
