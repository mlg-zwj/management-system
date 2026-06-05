from typing import Any

from sqlalchemy import and_, delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from common.vo import PageModel
from module_admin.entity.do.bom_do import Bom
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_requirement_do import MaterialRequirement
from module_admin.entity.do.material_supplier_do import MaterialSupplier
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.vo.material_vo import MaterialModel, MaterialPageQueryModel
from utils.page_util import PageUtil


class MaterialDao:
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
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
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'active'",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS disabled_reason VARCHAR(500)",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS disabled_at TIMESTAMP",
            "ALTER TABLE material ADD COLUMN IF NOT EXISTS disabled_by BIGINT",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @staticmethod
    def _detail_query():
        material_columns = [getattr(Material, column.name) for column in Material.__table__.columns]
        bound_part = aliased(Part)
        return (
            select(
                *material_columns,
                Mold.mold_no.label('mold_no'),
                Mold.mold_name.label('mold_name'),
                bound_part.part_no.label('board_part_code'),
                bound_part.part_name.label('board_part_name'),
            )
            .select_from(Material)
            .outerjoin(Mold, and_(Material.mold_id == Mold.id, Mold.is_deleted == 0))
            .outerjoin(bound_part, and_(Material.part_id == bound_part.id, bound_part.is_deleted == 0))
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
    async def list_by_mold_part(cls, db: AsyncSession, mold_id: int, part_id: int) -> list[Material]:
        await cls.ensure_schema(db)
        result = await db.execute(
            select(Material)
            .where(
                Material.mold_id == mold_id,
                Material.part_id == part_id,
                Material.is_deleted == 0,
            )
            .order_by(Material.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def get_stock_by_mold_part_no(cls, db: AsyncSession, mold_no: str, part_no: str) -> list[dict[str, Any]]:
        """通过模具编号+零件编号查询物料库存（join mold/part 表匹配字符串编号）"""
        await cls.ensure_schema(db)
        bound_part = aliased(Part)
        result = await db.execute(
            select(
                Material.id,
                Material.material_no,
                Material.material_name,
                Material.stock_quantity,
                Material.specification,
            )
            .select_from(Material)
            .outerjoin(Mold, and_(Material.mold_id == Mold.id, Mold.is_deleted == 0))
            .outerjoin(bound_part, and_(Material.part_id == bound_part.id, bound_part.is_deleted == 0))
            .where(
                Material.is_deleted == 0,
                Material.status == 'active',
                func.upper(func.trim(Mold.mold_no)) == func.upper(func.trim(mold_no)),
                func.upper(func.trim(bound_part.part_no)) == func.upper(func.trim(part_no)),
            )
        )
        return [dict(row) for row in result.mappings().all()]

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
                Material.status == query_object.status if query_object.status else True,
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
            status=model.status or 'active',
            disabled_reason=model.disabled_reason,
            disabled_at=model.disabled_at,
            disabled_by=model.disabled_by,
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

    @classmethod
    async def delete_by_mold_ids(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        if not mold_ids:
            return
        await db.execute(
            update(Material)
            .where(
                Material.mold_id.in_(mold_ids),
                Material.is_deleted == 0,
            )
            .values(is_deleted=1)
        )

    @classmethod
    async def delete_by_part_ids(cls, db: AsyncSession, part_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        if not part_ids:
            return
        await db.execute(
            update(Material)
            .where(
                Material.part_id.in_(part_ids),
                Material.is_deleted == 0,
            )
            .values(is_deleted=1)
        )

    @classmethod
    async def get_usage_summary(cls, db: AsyncSession, material_ids: list[int]) -> dict[int, dict[str, int]]:
        await cls.ensure_schema(db)
        valid_material_ids = [int(material_id) for material_id in material_ids if material_id is not None]
        if not valid_material_ids:
            return {}

        summary_map = {
            material_id: {
                'material_batch_count': 0,
                'material_inbound_detail_count': 0,
                'purchase_request_detail_count': 0,
                'purchase_order_detail_count': 0,
                'work_order_material_reservation_count': 0,
                'total_usage_count': 0,
            }
            for material_id in valid_material_ids
        }

        async def _collect_counts(model, key: str, *, extra_conditions: tuple = ()) -> None:
            result = await db.execute(
                select(model.material_id, func.count())
                .where(model.material_id.in_(valid_material_ids), *extra_conditions)
                .group_by(model.material_id)
            )
            for material_id, count in result.all():
                normalized_id = int(material_id)
                summary_map[normalized_id][key] = int(count or 0)

        await _collect_counts(MaterialBatch, 'material_batch_count')
        await _collect_counts(MaterialInboundDetail, 'material_inbound_detail_count')
        await _collect_counts(PurchaseRequestDetail, 'purchase_request_detail_count')
        await _collect_counts(PurchaseOrderDetail, 'purchase_order_detail_count')
        await _collect_counts(
            WorkOrderMaterialReservation,
            'work_order_material_reservation_count',
            extra_conditions=(func.coalesce(WorkOrderMaterialReservation.is_deleted, 0) == 0,),
        )

        for material_id, summary in summary_map.items():
            summary['total_usage_count'] = sum(
                value for key, value in summary.items() if key != 'total_usage_count'
            )
        return summary_map

    @classmethod
    async def get_cleanup_relation_summary(cls, db: AsyncSession, material_ids: list[int]) -> dict[int, dict[str, int]]:
        usage_summary = await cls.get_usage_summary(db, material_ids)
        valid_material_ids = [int(material_id) for material_id in material_ids if material_id is not None]
        summary_map = {
            material_id: {
                **usage_summary.get(
                    material_id,
                    {
                        'material_batch_count': 0,
                        'material_inbound_detail_count': 0,
                        'purchase_request_detail_count': 0,
                        'purchase_order_detail_count': 0,
                        'work_order_material_reservation_count': 0,
                        'total_usage_count': 0,
                    },
                ),
                'bom_count': 0,
                'material_requirement_count': 0,
                'material_supplier_count': 0,
                'total_relation_count': 0,
            }
            for material_id in valid_material_ids
        }

        async def _collect_counts(model, key: str, *, extra_conditions: tuple = ()) -> None:
            result = await db.execute(
                select(model.material_id, func.count())
                .where(model.material_id.in_(valid_material_ids), *extra_conditions)
                .group_by(model.material_id)
            )
            for material_id, count in result.all():
                summary_map[int(material_id)][key] = int(count or 0)

        await _collect_counts(Bom, 'bom_count', extra_conditions=(func.coalesce(Bom.is_deleted, 0) == 0,))
        await _collect_counts(
            MaterialRequirement,
            'material_requirement_count',
            extra_conditions=(func.coalesce(MaterialRequirement.is_deleted, 0) == 0,),
        )
        await _collect_counts(
            MaterialSupplier,
            'material_supplier_count',
            extra_conditions=(func.coalesce(MaterialSupplier.is_deleted, 0) == 0,),
        )

        for material_id, summary in summary_map.items():
            summary['total_relation_count'] = (
                int(summary.get('total_usage_count', 0))
                + int(summary.get('bom_count', 0))
                + int(summary.get('material_requirement_count', 0))
                + int(summary.get('material_supplier_count', 0))
            )
        return summary_map

    @classmethod
    async def scan_orphan_candidates(cls, db: AsyncSession) -> list[dict[str, Any]]:
        await cls.ensure_schema(db)
        result = await db.execute(
            select(
                Material.id,
                Material.material_no,
                Material.material_name,
                Material.mold_id,
                Material.part_id,
                Mold.id.label('matched_mold_id'),
                Part.id.label('matched_part_id'),
            )
            .select_from(Material)
            .outerjoin(Mold, and_(Material.mold_id == Mold.id, Mold.is_deleted == 0))
            .outerjoin(Part, and_(Material.part_id == Part.id, Part.is_deleted == 0))
            .where(
                Material.is_deleted == 0,
                or_(
                    and_(Material.mold_id.is_not(None), Mold.id.is_(None)),
                    and_(Material.part_id.is_not(None), Part.id.is_(None)),
                ),
            )
            .order_by(Material.id.desc())
        )
        rows: list[dict[str, Any]] = []
        for row in result.mappings().all():
            row_dict = dict(row)
            rows.append(
                {
                    'id': row_dict.get('id'),
                    'material_no': row_dict.get('material_no'),
                    'material_name': row_dict.get('material_name'),
                    'mold_id': row_dict.get('mold_id'),
                    'part_id': row_dict.get('part_id'),
                    'orphan_mold': row_dict.get('mold_id') is not None and row_dict.get('matched_mold_id') is None,
                    'orphan_part': row_dict.get('part_id') is not None and row_dict.get('matched_part_id') is None,
                }
            )
        return rows

    @classmethod
    async def hard_delete(cls, db: AsyncSession, material_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        if not material_ids:
            return
        await db.execute(delete(Material).where(Material.id.in_(material_ids)))
