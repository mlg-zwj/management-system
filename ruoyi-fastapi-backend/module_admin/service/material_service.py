from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_dao import MaterialDao
from module_admin.entity.do.material_do import Material
from module_admin.entity.vo.material_supplier_vo import MaterialSupplierModel
from module_admin.entity.vo.material_vo import MaterialModel, MaterialPageQueryModel, DeleteMaterialModel
from module_admin.service.material_supplier_service import MaterialSupplierService


class MaterialService:
    MATERIAL_TYPE_STANDARD = 'standard'
    MATERIAL_TYPE_CUSTOM = 'custom'

    MATERIAL_CATEGORY_HARDWARE = 'hardware_standard'
    MATERIAL_CATEGORY_STEEL = 'steel_plate'
    MATERIAL_CATEGORY_AUXILIARY = 'auxiliary'
    MATERIAL_CATEGORY_PROJECT = 'project_custom'
    MATERIAL_CATEGORY_OUTSOURCE = 'outsource_supply'

    INVENTORY_MODE_BY_MATERIAL = 'by_material'
    INVENTORY_MODE_BY_INSTANCE = 'by_instance'

    DIMENSION_CONTROL_NONE = 'none'
    DIMENSION_CONTROL_SIZE_ONLY = 'size_only'
    DIMENSION_CONTROL_SIZE_WEIGHT = 'size_weight'

    CATEGORY_LABEL_MAP = {
        MATERIAL_CATEGORY_HARDWARE: '\u4e94\u91d1',
        MATERIAL_CATEGORY_STEEL: '\u94a2\u6599',
        MATERIAL_CATEGORY_AUXILIARY: '\u8f85\u6599',
        MATERIAL_CATEGORY_PROJECT: '\u9879\u76ee\u5b9a\u5236',
        MATERIAL_CATEGORY_OUTSOURCE: '\u59d4\u5916\u4f9b\u6599',
    }

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def normalize_material_type(cls, raw_value: str | None) -> str:
        normalized = cls._clean_text(raw_value).lower()
        if normalized in {cls.MATERIAL_TYPE_STANDARD, cls.MATERIAL_TYPE_CUSTOM}:
            return normalized
        if normalized in {'standard_material', 'normal', 'common'}:
            return cls.MATERIAL_TYPE_STANDARD
        if normalized in {'custom_archive', 'customized', 'instance_archive'}:
            return cls.MATERIAL_TYPE_CUSTOM
        if '\u5b9a\u5236' in str(raw_value or '') or 'custom' in normalized:
            return cls.MATERIAL_TYPE_CUSTOM
        return cls.MATERIAL_TYPE_STANDARD

    @classmethod
    def normalize_material_category(cls, raw_value: str | None) -> str:
        normalized = cls._clean_text(raw_value)
        lowered = normalized.lower()
        if lowered in cls.CATEGORY_LABEL_MAP:
            return lowered
        if not normalized:
            return cls.MATERIAL_CATEGORY_HARDWARE
        if '\u8f85' in normalized or '\u8017\u6750' in normalized or 'aux' in lowered:
            return cls.MATERIAL_CATEGORY_AUXILIARY
        if (
            '\u94a2' in normalized
            or '\u6750' in normalized
            or 'steel' in lowered
            or 'plate' in lowered
            or '\u6a21\u67b6' in normalized
        ):
            return cls.MATERIAL_CATEGORY_STEEL
        if '\u9879\u76ee' in normalized or '\u5b9a\u5236' in normalized or 'custom' in lowered or 'project' in lowered:
            return cls.MATERIAL_CATEGORY_PROJECT
        if '\u59d4\u5916' in normalized or 'outsource' in lowered:
            return cls.MATERIAL_CATEGORY_OUTSOURCE
        return cls.MATERIAL_CATEGORY_HARDWARE

    @classmethod
    def normalize_inventory_mode(cls, raw_value: str | None, *, material_category: str | None = None) -> str:
        normalized = cls._clean_text(raw_value).lower()
        if normalized in {cls.INVENTORY_MODE_BY_MATERIAL, cls.INVENTORY_MODE_BY_INSTANCE}:
            return normalized
        if normalized in {'material', 'standard'}:
            return cls.INVENTORY_MODE_BY_MATERIAL
        if normalized in {'instance', 'custom'}:
            return cls.INVENTORY_MODE_BY_INSTANCE
        if cls.normalize_material_category(material_category) == cls.MATERIAL_CATEGORY_STEEL:
            return cls.INVENTORY_MODE_BY_INSTANCE
        return cls.INVENTORY_MODE_BY_MATERIAL

    @classmethod
    def normalize_dimension_control_mode(cls, raw_value: str | None, *, material_category: str | None = None) -> str:
        normalized = cls._clean_text(raw_value).lower()
        if normalized in {
            cls.DIMENSION_CONTROL_NONE,
            cls.DIMENSION_CONTROL_SIZE_ONLY,
            cls.DIMENSION_CONTROL_SIZE_WEIGHT,
        }:
            return normalized
        if normalized in {'dimension', 'size'}:
            return cls.DIMENSION_CONTROL_SIZE_ONLY
        if normalized in {'dimension_weight', 'size_and_weight', 'weight'}:
            return cls.DIMENSION_CONTROL_SIZE_WEIGHT
        if cls.normalize_material_category(material_category) == cls.MATERIAL_CATEGORY_STEEL:
            return cls.DIMENSION_CONTROL_SIZE_WEIGHT
        return cls.DIMENSION_CONTROL_NONE

    @classmethod
    def normalize_is_standard(cls, value: int | str | None, *, material_type: str | None = None) -> int:
        if value in (0, 1):
            return int(value)
        normalized = cls._clean_text(str(value) if value is not None else None).lower()
        if normalized in {'0', 'false', 'no', 'n'}:
            return 0
        if normalized in {'1', 'true', 'yes', 'y'}:
            return 1
        return 0 if cls.normalize_material_type(material_type) == cls.MATERIAL_TYPE_CUSTOM else 1

    @classmethod
    def label_material_category(cls, material_category: str | None) -> str:
        normalized = cls.normalize_material_category(material_category)
        return cls.CATEGORY_LABEL_MAP.get(normalized, normalized)

    @classmethod
    def normalize_density(cls, value: Decimal | float | int | str | None) -> Decimal | None:
        if value in (None, ''):
            return None
        try:
            return Decimal(str(value)).quantize(Decimal('0.0001'))
        except Exception:
            return None

    @classmethod
    def normalize_model(cls, model: MaterialModel) -> MaterialModel:
        material_category = cls.normalize_material_category(model.material_category or model.category)
        material_type = cls.normalize_material_type(
            model.material_type or (cls.MATERIAL_TYPE_CUSTOM if material_category == cls.MATERIAL_CATEGORY_STEEL else None)
        )
        inventory_mode = cls.normalize_inventory_mode(model.inventory_mode, material_category=material_category)
        dimension_control_mode = cls.normalize_dimension_control_mode(
            model.dimension_control_mode,
            material_category=material_category,
        )
        is_standard = cls.normalize_is_standard(model.is_standard, material_type=material_type)
        if material_category == cls.MATERIAL_CATEGORY_STEEL:
            is_standard = 0
        category_label = cls.label_material_category(material_category)
        return model.model_copy(
            update={
                'category': category_label,
                'material_category': material_category,
                'material_type': material_type,
                'inventory_mode': inventory_mode,
                'dimension_control_mode': dimension_control_mode,
                'is_standard': is_standard,
                'density': cls.normalize_density(model.density),
            }
        )

    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: MaterialPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await MaterialDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, material_id: int) -> Material | None:
        result = await MaterialDao.get_by_id(db, material_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: MaterialModel) -> Material:
        normalized_model = cls.normalize_model(model)
        result = await MaterialDao.add(db, normalized_model)
        if result.id is not None and normalized_model.supplier_id is not None:
            await MaterialSupplierService.add_services(
                db,
                MaterialSupplierModel(
                    material_id=int(result.id),
                    supplier_id=int(normalized_model.supplier_id),
                    is_default=1,
                    priority=1,
                    unit_price=normalized_model.unit_price,
                    status='active',
                    created_by=normalized_model.created_by,
                ),
            )
            return result
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: MaterialModel) -> None:
        normalized_model = cls.normalize_model(model)
        data = normalized_model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'created_by'})
        await MaterialDao.edit(db, data)
        if normalized_model.id is not None and normalized_model.supplier_id is not None:
            relations = await MaterialSupplierService.get_options_by_material_services(db, int(normalized_model.id))
            exists = next((item for item in relations if item.supplier_id == normalized_model.supplier_id), None)
            if exists and exists.id is not None:
                await MaterialSupplierService.edit_services(
                    db,
                    MaterialSupplierModel(
                        id=exists.id,
                        material_id=int(normalized_model.id),
                        supplier_id=int(normalized_model.supplier_id),
                        is_default=1,
                        priority=exists.priority or 1,
                        unit_price=exists.unit_price,
                        lead_days=exists.lead_days,
                        min_order_qty=exists.min_order_qty,
                        status=exists.status or 'active',
                        remark=exists.remark,
                    ),
                )
                return
            await MaterialSupplierService.add_services(
                db,
                MaterialSupplierModel(
                    material_id=int(normalized_model.id),
                    supplier_id=int(normalized_model.supplier_id),
                    is_default=1,
                    priority=1,
                    unit_price=normalized_model.unit_price,
                    status='active',
                ),
            )
            return
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteMaterialModel) -> None:
        id_list = delete_model.ids.split(',') if delete_model.ids else []
        if id_list:
            await MaterialDao.delete(db, [int(i) for i in id_list])
            await db.commit()
