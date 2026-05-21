from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_density_do import MaterialDensity
from module_admin.entity.vo.design_density_vo import DesignDensityQueryModel
from utils.page_util import PageUtil


class DesignDensityDao:
    @staticmethod
    def _is_memory_db(db: Any) -> bool:
        return hasattr(db, "rows") and isinstance(getattr(db, "rows"), list)

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query: DesignDensityQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        if cls._is_memory_db(db):
            rows = list(getattr(db, "rows"))
            keyword = str(query.material_mark or "").strip().lower()
            if keyword:
                rows = [row for row in rows if keyword in str(getattr(row, "material_mark", "")).lower()]
            rows.sort(key=lambda row: int(getattr(row, "id", 0) or 0), reverse=True)
            data = [
                {
                    "id": getattr(row, "id", None),
                    "materialMark": getattr(row, "material_mark", None),
                    "density": getattr(row, "density", None),
                    "createdAt": getattr(row, "created_at", None),
                    "updatedAt": getattr(row, "updated_at", None),
                }
                for row in rows
            ]
            return PageUtil.get_page_obj(data, query.page_num, query.page_size) if is_page else data

        statement = select(MaterialDensity).where(
            MaterialDensity.material_mark.like(f"%{query.material_mark}%") if query.material_mark else True
        ).order_by(MaterialDensity.id.desc())
        return await PageUtil.paginate(db, statement, query.page_num, query.page_size, is_page)

    @classmethod
    async def get_all(cls, db: AsyncSession) -> list[MaterialDensity]:
        if cls._is_memory_db(db):
            return list(getattr(db, "rows"))
        result = await db.execute(select(MaterialDensity).order_by(MaterialDensity.id.desc()))
        return list(result.scalars().all())

    @classmethod
    async def get_by_id(cls, db: AsyncSession, density_id: int) -> MaterialDensity | None:
        if cls._is_memory_db(db):
            return next((row for row in getattr(db, "rows") if int(getattr(row, "id", 0) or 0) == density_id), None)
        return await db.get(MaterialDensity, density_id)

    @classmethod
    async def add(cls, db: AsyncSession, entity: MaterialDensity) -> MaterialDensity:
        if cls._is_memory_db(db):
            rows = getattr(db, "rows")
            entity.id = max([int(getattr(row, "id", 0) or 0) for row in rows] + [0]) + 1
            entity.created_at = entity.created_at or datetime.now()
            entity.updated_at = entity.updated_at or datetime.now()
            rows.append(entity)
            getattr(db, "added", []).append(entity)
            return entity
        db.add(entity)
        await db.flush()
        return entity

    @classmethod
    async def edit(cls, db: AsyncSession, density_id: int, payload: dict[str, Any]) -> None:
        if cls._is_memory_db(db):
            entity = await cls.get_by_id(db, density_id)
            if entity is None:
                return
            for key, value in payload.items():
                setattr(entity, key, value)
            entity.updated_at = datetime.now()
            return
        await db.execute(update(MaterialDensity).where(MaterialDensity.id == density_id).values(**payload))

    @classmethod
    async def delete(cls, db: AsyncSession, density_id: int) -> None:
        if cls._is_memory_db(db):
            rows = getattr(db, "rows")
            db.rows = [row for row in rows if int(getattr(row, "id", 0) or 0) != density_id]
            return
        await db.execute(delete(MaterialDensity).where(MaterialDensity.id == density_id))

