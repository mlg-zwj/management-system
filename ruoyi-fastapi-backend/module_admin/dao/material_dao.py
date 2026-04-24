from typing import Any

from sqlalchemy import and_, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from common.vo import PageModel
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.material_vo import MaterialModel, MaterialPageQueryModel
from utils.page_util import PageUtil


class MaterialDao:
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        statements = [
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS material_type VARCHAR(50)",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS material_category VARCHAR(50)",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS inventory_mode VARCHAR(50)",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS ownership_mode VARCHAR(50)",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS is_standard SMALLINT DEFAULT 1",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS mold_id BIGINT",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS part_id BIGINT",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300)",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS dimension_control_mode VARCHAR(50)",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS density NUMERIC(10, 4)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @staticmethod
    def _detail_query():
        material_columns = [getattr(Material, column.name) for column in Material.__table__.columns]
        bound_part = aliased(Part)
        derived_part = aliased(Part)
        derived_part_code = func.nullif(func.split_part(func.coalesce(Material.inventory_identity_key, ''), '|', 4), '-')
        return (
            select(
                *material_columns,
                Mold.mold_no.label('mold_no'),
                Mold.mold_name.label('mold_name'),
                func.coalesce(bound_part.part_no, derived_part.part_no).label('board_part_code'),
                func.coalesce(bound_part.part_name, derived_part.part_name).label('board_part_name'),
            )
            .select_from(Material)
            .outerjoin(Mold, and_(Material.mold_id == Mold.id, Mold.is_deleted == 0))
            .outerjoin(bound_part, and_(Material.part_id == bound_part.id, bound_part.is_deleted == 0))
            .outerjoin(
                derived_part,
                and_(
                    Material.part_id.is_(None),
                    Material.mold_id == derived_part.mold_id,
                    derived_part.part_no == derived_part_code,
                    derived_part.is_deleted == 0,
                ),
            )
        )

    @staticmethod
    def _material_column_names() -> set[str]:
        return {column.name for column in Material.__table__.columns}

    @classmethod
    async def get_by_id(cls, db: AsyncSession, material_id: int) -> Material | None:
        await cls.ensure_schema(db)
        result = (
            await db.execute(
                select(Material).where(
                    Material.id == material_id,
                    Material.is_deleted == 0,
                )
            )
        ).scalars().first()
        return result

    @classmethod
    async def get_detail_by_id(cls, db: AsyncSession, material_id: int) -> dict[str, Any] | None:
        await cls.ensure_schema(db)
        result = (
            await db.execute(
                cls._detail_query().where(
                    Material.id == material_id,
                    Material.is_deleted == 0,
                )
            )
        ).mappings().first()
        return dict(result) if result else None

    @classmethod
    async def get_by_ids(cls, db: AsyncSession, material_ids: list[int]) -> list[Material]:
        await cls.ensure_schema(db)
        if not material_ids:
            return []
        result = await db.execute(select(Material).where(Material.id.in_(material_ids), Material.is_deleted == 0))
        return list(result.scalars().all())

    @classmethod
    async def get_by_ids_for_update(cls, db: AsyncSession, material_ids: list[int]) -> list[Material]:
        await cls.ensure_schema(db)
        if not material_ids:
            return []
        result = await db.execute(
            select(Material)
            .where(Material.id.in_(material_ids), Material.is_deleted == 0)
            .with_for_update()
        )
        return list(result.scalars().all())

    @classmethod
    async def get_by_no(cls, db: AsyncSession, material_no: str) -> Material | None:
        await cls.ensure_schema(db)
        result = (await db.execute(select(Material).where(Material.material_no == material_no))).scalars().first()
        return result

    @classmethod
    async def get_by_inventory_identity_key(cls, db: AsyncSession, inventory_identity_key: str) -> Material | None:
        await cls.ensure_schema(db)
        if not str(inventory_identity_key or '').strip():
            return None
        result = (
            await db.execute(
                select(Material).where(
                    Material.inventory_identity_key == inventory_identity_key,
                    Material.is_deleted == 0,
                )
            )
        ).scalars().first()
        return result

    @classmethod
    async def get_latest_material_no_by_prefix(cls, db: AsyncSession, prefix: str) -> str | None:
        await cls.ensure_schema(db)
        if not str(prefix or '').strip():
            return None
        result = (
            await db.execute(
                select(Material.material_no)
                .where(
                    Material.material_no.like(f'{prefix}%'),
                    Material.is_deleted == 0,
                )
                .order_by(Material.material_no.desc())
                .limit(1)
            )
        ).scalars().first()
        return result

    @classmethod
    async def get_list(
        cls, db: AsyncSession, query_object: MaterialPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_schema(db)
        query_category = query_object.material_category or query_object.category
        query = (
            cls._detail_query()
            .where(
                Material.material_no.like(f'%{query_object.material_no}%') if query_object.material_no else True,
                Material.material_name.like(f'%{query_object.material_name}%') if query_object.material_name else True,
                Material.material_category == query_category if query_category else True,
                Material.material_type == query_object.material_type if query_object.material_type else True,
                Material.inventory_mode == query_object.inventory_mode if query_object.inventory_mode else True,
                Material.ownership_mode == query_object.ownership_mode if query_object.ownership_mode else True,
                Material.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
                Material.part_id == query_object.part_id if query_object.part_id is not None else True,
                Material.is_deleted == 0,
            )
            .order_by(Material.id.desc())
            .distinct()
        )
        result = await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)
        return result

    @classmethod
    async def add(cls, db: AsyncSession, model: MaterialModel) -> Material:
        await cls.ensure_schema(db)
        db_obj = Material(
            material_no=model.material_no,
            material_name=model.material_name,
            category=model.category,
            material_type=model.material_type,
            material_category=model.material_category,
            inventory_mode=model.inventory_mode,
            ownership_mode=model.ownership_mode,
            is_standard=model.is_standard,
            mold_id=model.mold_id,
            part_id=model.part_id,
            inventory_identity_key=model.inventory_identity_key,
            dimension_control_mode=model.dimension_control_mode,
            density=model.density,
            specification=model.specification,
            unit=model.unit,
            unit_price=model.unit_price,
            stock_quantity=model.stock_quantity or 0,
            safety_stock=model.safety_stock or 0,
            supplier_id=model.supplier_id,
            supplier_name=model.supplier_name,
            remark=model.remark,
            created_by=model.created_by,
        )
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit(cls, db: AsyncSession, data: dict) -> None:
        await cls.ensure_schema(db)
        allowed_columns = cls._material_column_names()
        update_data = {key: value for key, value in data.items() if key in allowed_columns}
        await db.execute(update(Material).where(Material.id == data.get('id')).values(**update_data))

    @classmethod
    async def delete(cls, db: AsyncSession, ids: list[int]) -> None:
        await cls.ensure_schema(db)
        await db.execute(update(Material).where(Material.id.in_(ids)).values(is_deleted=1))
