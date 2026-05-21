from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.design_density_dao import DesignDensityDao
from module_admin.entity.do.material_density_do import MaterialDensity
from module_admin.entity.vo.design_density_vo import DesignDensityQueryModel, DesignDensitySaveModel
from module_admin.service.design_upload_parse_service import DesignUploadParseService


class DesignDensityService:
    @classmethod
    def normalize_material_mark(cls, value: str | None) -> str:
        text = DesignUploadParseService._normalize_text(str(value or ""))
        return text.upper().replace(" ", "")

    @classmethod
    def validate_density_value(cls, value: Any) -> Decimal:
        try:
            density = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            raise ServiceException("density must be a valid number")
        if density <= 0:
            raise ServiceException("density must be greater than 0")
        return density.quantize(Decimal("0.0001"))

    @classmethod
    async def _assert_unique_material_mark(
        cls,
        db: AsyncSession,
        material_mark: str,
        *,
        exclude_id: int | None = None,
    ) -> None:
        normalized = cls.normalize_material_mark(material_mark)
        if not normalized:
            raise ServiceException("material mark is required")
        rows = await DesignDensityDao.get_all(db)
        for row in rows:
            row_id = int(getattr(row, "id", 0) or 0)
            if exclude_id is not None and row_id == exclude_id:
                continue
            if cls.normalize_material_mark(getattr(row, "material_mark", None)) == normalized:
                raise ServiceException("material mark already exists")

    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query: DesignDensityQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        return await DesignDensityDao.get_list(db, query, is_page)

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, density_id: int) -> MaterialDensity | None:
        return await DesignDensityDao.get_by_id(db, density_id)

    @classmethod
    async def add_services(cls, db: AsyncSession, model: DesignDensitySaveModel, user_id: int | None = None) -> MaterialDensity:
        del user_id
        material_mark = DesignUploadParseService._normalize_text(model.material_mark)
        if not material_mark:
            raise ServiceException("material mark is required")
        await cls._assert_unique_material_mark(db, material_mark)
        entity = MaterialDensity(
            material_mark=material_mark,
            density=cls.validate_density_value(model.density),
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        result = await DesignDensityDao.add(db, entity)
        await db.commit()
        return result

    @classmethod
    async def edit_services(
        cls, db: AsyncSession, density_id: int, model: DesignDensitySaveModel, user_id: int | None = None
    ) -> None:
        del user_id
        current = await DesignDensityDao.get_by_id(db, density_id)
        if not current:
            raise ServiceException("density record not found")
        material_mark = DesignUploadParseService._normalize_text(model.material_mark)
        if not material_mark:
            raise ServiceException("material mark is required")
        await cls._assert_unique_material_mark(db, material_mark, exclude_id=density_id)
        await DesignDensityDao.edit(
            db,
            density_id,
            {
                "material_mark": material_mark,
                "density": cls.validate_density_value(model.density),
                "updated_at": datetime.now(),
            },
        )
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, density_id: int) -> None:
        current = await DesignDensityDao.get_by_id(db, density_id)
        if not current:
            raise ServiceException("density record not found")
        await DesignDensityDao.delete(db, density_id)
        await db.commit()

