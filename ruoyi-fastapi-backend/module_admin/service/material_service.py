import re
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.entity.do.material_do import Material
from module_admin.entity.vo.material_supplier_vo import MaterialSupplierModel
from module_admin.entity.vo.material_vo import MaterialModel, MaterialPageQueryModel, DeleteMaterialModel
from module_admin.service.material_supplier_service import MaterialSupplierService
from exceptions.exception import ServiceException


class MaterialService:
    STATUS_ACTIVE = 'active'
    STATUS_DISABLED = 'disabled'

    MATERIAL_TYPE_STANDARD = 'standard'
    MATERIAL_TYPE_CUSTOM = 'custom'

    MATERIAL_CATEGORY_HARDWARE = 'hardware_standard'
    MATERIAL_CATEGORY_STEEL = 'steel_plate'
    MATERIAL_CATEGORY_AUXILIARY = 'auxiliary'
    MATERIAL_CATEGORY_PROJECT = 'project_custom'
    MATERIAL_CATEGORY_OUTSOURCE = 'outsource_supply'
    MATERIAL_CATEGORY_MOLD = 'mold'
    MATERIAL_CATEGORY_TRIAL = 'trial_material'
    MATERIAL_CATEGORY_FIXED_ASSET = 'fixed_asset'
    MATERIAL_CATEGORY_OFFICE_SUPPLY = 'office_supply'
    MATERIAL_CATEGORY_SERVICE = 'service'
    MATERIAL_CATEGORY_MISC = 'misc'
    MATERIAL_CATEGORY_PACKAGING = 'packaging_material'

    INVENTORY_MODE_BY_MATERIAL = 'by_material'
    INVENTORY_MODE_BY_INSTANCE = 'by_instance'

    OWNERSHIP_MODE_DIRECT_ASSIGN = 'direct_assign'
    OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND = 'allocate_after_inbound'

    MATERIAL_NO_PREFIX_MAP = {
        MATERIAL_CATEGORY_STEEL: 'GL',
        MATERIAL_CATEGORY_HARDWARE: 'WJ',
        MATERIAL_CATEGORY_AUXILIARY: 'FL',
        MATERIAL_CATEGORY_PROJECT: 'XM',
        MATERIAL_CATEGORY_OUTSOURCE: 'WW',
        MATERIAL_CATEGORY_MOLD: 'MJ',
        MATERIAL_CATEGORY_TRIAL: 'SM',
        MATERIAL_CATEGORY_FIXED_ASSET: 'GD',
        MATERIAL_CATEGORY_OFFICE_SUPPLY: 'BG',
        MATERIAL_CATEGORY_SERVICE: 'FW',
        MATERIAL_CATEGORY_MISC: 'ZX',
        MATERIAL_CATEGORY_PACKAGING: 'BZ',
    }

    DIMENSION_CONTROL_NONE = 'none'
    DIMENSION_CONTROL_SIZE_ONLY = 'size_only'
    DIMENSION_CONTROL_SIZE_WEIGHT = 'size_weight'

    CATEGORY_LABEL_MAP = {
        MATERIAL_CATEGORY_HARDWARE: '\u4e94\u91d1',
        MATERIAL_CATEGORY_STEEL: '\u94a2\u6599',
        MATERIAL_CATEGORY_AUXILIARY: '\u8f85\u6599',
        MATERIAL_CATEGORY_PROJECT: '\u9879\u76ee\u5b9a\u5236',
        MATERIAL_CATEGORY_OUTSOURCE: '\u59d4\u5916\u4f9b\u6599',
        MATERIAL_CATEGORY_MOLD: '\u6a21\u5177',
        MATERIAL_CATEGORY_TRIAL: '\u8bd5\u6a21\u6599',
        MATERIAL_CATEGORY_FIXED_ASSET: '\u56fa\u5b9a\u8d44\u4ea7',
        MATERIAL_CATEGORY_OFFICE_SUPPLY: '\u529e\u516c\u7528\u54c1',
        MATERIAL_CATEGORY_SERVICE: '\u670d\u52a1',
        MATERIAL_CATEGORY_MISC: '\u6742\u9879',
        MATERIAL_CATEGORY_PACKAGING: '\u5305\u88c5\u7269\u6599',
    }

    OWNERSHIP_MODE_LABEL_MAP = {
        OWNERSHIP_MODE_DIRECT_ASSIGN: '\u76f4\u63a5\u5f52\u5c5e',
        OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND: '\u5206\u914d\u53ef\u7528',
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
        if '\u6a21\u5177' in normalized or lowered == cls.MATERIAL_CATEGORY_MOLD:
            return cls.MATERIAL_CATEGORY_MOLD
        if '\u8bd5\u6a21' in normalized or lowered == cls.MATERIAL_CATEGORY_TRIAL:
            return cls.MATERIAL_CATEGORY_TRIAL
        if '\u56fa\u5b9a\u8d44\u4ea7' in normalized or lowered == cls.MATERIAL_CATEGORY_FIXED_ASSET:
            return cls.MATERIAL_CATEGORY_FIXED_ASSET
        if '\u529e\u516c\u7528\u54c1' in normalized or lowered == cls.MATERIAL_CATEGORY_OFFICE_SUPPLY:
            return cls.MATERIAL_CATEGORY_OFFICE_SUPPLY
        if '\u670d\u52a1' in normalized or lowered == cls.MATERIAL_CATEGORY_SERVICE:
            return cls.MATERIAL_CATEGORY_SERVICE
        if '\u6742\u9879' in normalized or lowered == cls.MATERIAL_CATEGORY_MISC:
            return cls.MATERIAL_CATEGORY_MISC
        if '\u5305\u88c5\u7269\u6599' in normalized or '\u5305\u88c5' in normalized or lowered == cls.MATERIAL_CATEGORY_PACKAGING:
            return cls.MATERIAL_CATEGORY_PACKAGING
        if '\u751f\u4ea7\u76f8\u5173' in normalized:
            return cls.MATERIAL_CATEGORY_AUXILIARY
        if '\u4e94\u91d1\u4ef6' in normalized:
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
    def normalize_ownership_mode(cls, raw_value: str | None, *, material_category: str | None = None) -> str:
        if cls.normalize_material_category(material_category) == cls.MATERIAL_CATEGORY_STEEL:
            return cls.OWNERSHIP_MODE_DIRECT_ASSIGN
        normalized = cls._clean_text(raw_value).lower()
        if normalized in {cls.OWNERSHIP_MODE_DIRECT_ASSIGN, cls.OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND}:
            return normalized
        if normalized in {'direct', 'direct_assignment', 'assign'}:
            return cls.OWNERSHIP_MODE_DIRECT_ASSIGN
        if normalized in {'allocation', 'allocate', 'after_inbound'}:
            return cls.OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND
        return cls.OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND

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
    def label_ownership_mode(cls, ownership_mode: str | None) -> str:
        normalized = cls.normalize_ownership_mode(ownership_mode)
        return cls.OWNERSHIP_MODE_LABEL_MAP.get(normalized, normalized)

    @classmethod
    def normalize_density(cls, value: Decimal | float | int | str | None) -> Decimal | None:
        if value in (None, ''):
            return None
        try:
            return Decimal(str(value)).quantize(Decimal('0.0001'))
        except Exception:
            return None

    @classmethod
    def resolve_material_no_prefix(cls, material_category: str | None) -> str:
        normalized = cls.normalize_material_category(material_category)
        return cls.MATERIAL_NO_PREFIX_MAP.get(normalized, 'WL')

    @classmethod
    async def generate_material_no(cls, db: AsyncSession, material_category: str | None) -> str:
        prefix = cls.resolve_material_no_prefix(material_category)
        latest_material_no = await MaterialDao.get_latest_material_no_by_prefix(db, prefix)
        next_sequence = 1
        if latest_material_no and latest_material_no.startswith(prefix):
            suffix = latest_material_no[len(prefix):]
            if suffix.isdigit():
                next_sequence = int(suffix) + 1
        return f'{prefix}{next_sequence:06d}'

    @classmethod
    def _normalize_identity_text(cls, value: object, *, uppercase: bool = True) -> str:
        text = str(value or '').strip()
        if not text:
            return '-'
        return text.upper() if uppercase else text

    @classmethod
    def _normalize_identity_dimension(cls, value: object) -> str:
        if value in (None, ''):
            return '-'
        try:
            decimal_value = Decimal(str(value))
        except Exception:
            return cls._normalize_identity_text(value, uppercase=False)
        text = format(decimal_value, 'f')
        if '.' in text:
            text = text.rstrip('0').rstrip('.')
        return text or '0'

    @classmethod
    def build_inventory_identity_key(
        cls,
        *,
        mold_no: object,
        board_part_code: object,
        material_token: object,
        scope_type: object = None,
        shared_group_code: object = None,
        length: object = None,
        width: object = None,
        height: object = None,
        specification: object = None,
    ) -> str:
        return '|'.join(
            [
                f'mold:{cls._normalize_identity_text(mold_no)}',
                f'part:{cls._normalize_identity_text(board_part_code)}',
                f'material:{cls._normalize_identity_text(material_token)}',
                f'scope:{cls._normalize_identity_text(scope_type)}',
                f'group:{cls._normalize_identity_text(shared_group_code)}',
                (
                    'size:'
                    f'{cls._normalize_identity_dimension(length)}x'
                    f'{cls._normalize_identity_dimension(width)}x'
                    f'{cls._normalize_identity_dimension(height)}'
                ),
                f'spec:{cls._normalize_identity_text(specification, uppercase=False)}',
            ]
        )

    @classmethod
    def _parse_dimension_signature_from_specification(cls, specification: object) -> tuple[str | None, str | None, str | None]:
        text = str(specification or '').strip()
        if not text or text == '-':
            return None, None, None
        matches = re.findall(r'\d+(?:\.\d+)?', text)
        if len(matches) < 3:
            return None, None, None
        return tuple(cls._normalize_identity_dimension(value) for value in matches[:3])

    @classmethod
    def _resolve_dimension_signature(
        cls,
        *,
        length: object = None,
        width: object = None,
        height: object = None,
        specification: object = None,
    ) -> tuple[str | None, str | None, str | None]:
        values = (length, width, height)
        if any(value not in (None, '') for value in values):
            return tuple(cls._normalize_identity_dimension(value) for value in values)
        return cls._parse_dimension_signature_from_specification(specification)

    @classmethod
    def _parse_inventory_identity_key(cls, identity_key: str | None) -> dict[str, str | None]:
        normalized = str(identity_key or '').strip()
        parsed = {
            'mold_no': None,
            'board_part_code': None,
            'material_token': None,
            'scope_type': None,
            'shared_group_code': None,
            'length': None,
            'width': None,
            'height': None,
            'specification': None,
        }
        if not normalized:
            return parsed

        if normalized.startswith('mold:'):
            for segment in normalized.split('|'):
                if ':' not in segment:
                    continue
                key, value = segment.split(':', 1)
                cleaned_value = str(value or '').strip()
                if cleaned_value == '-':
                    cleaned_value = None
                if key == 'mold':
                    parsed['mold_no'] = cleaned_value
                elif key == 'part':
                    parsed['board_part_code'] = cleaned_value
                elif key == 'material':
                    parsed['material_token'] = cleaned_value
                elif key == 'scope':
                    parsed['scope_type'] = cleaned_value
                elif key == 'group':
                    parsed['shared_group_code'] = cleaned_value
                elif key == 'size' and cleaned_value:
                    dims = cleaned_value.split('x')
                    if len(dims) == 3:
                        parsed['length'] = None if dims[0] == '-' else dims[0]
                        parsed['width'] = None if dims[1] == '-' else dims[1]
                        parsed['height'] = None if dims[2] == '-' else dims[2]
                elif key == 'spec':
                    parsed['specification'] = cleaned_value
            return parsed

        legacy_segments = normalized.split('|')
        if len(legacy_segments) >= 7:
            parsed['material_token'] = cls._clean_text(legacy_segments[0]) or None
            parsed['scope_type'] = cls._clean_text(legacy_segments[1]) or None
            parsed['shared_group_code'] = cls._clean_text(legacy_segments[2]) or None
            parsed['board_part_code'] = cls._clean_text(legacy_segments[3]) or None
            parsed['length'] = cls._clean_text(legacy_segments[4]) or None
            parsed['width'] = cls._clean_text(legacy_segments[5]) or None
            parsed['height'] = cls._clean_text(legacy_segments[6]) or None
            for segment in legacy_segments[7:]:
                if segment.startswith('mold:'):
                    mold_value = segment.split(':', 1)[1].strip()
                    parsed['mold_no'] = mold_value or None
            return parsed

        return parsed

    @classmethod
    def resolve_material_token_from_identity(cls, identity_key: str | None) -> str | None:
        parsed_identity = cls._parse_inventory_identity_key(identity_key)
        token = cls._clean_text(parsed_identity.get('material_token'))
        return token or None

    @classmethod
    def _candidate_matches_identity(
        cls,
        candidate: Material,
        *,
        material_token: str | None,
        board_part_code: str | None,
        length: object = None,
        width: object = None,
        height: object = None,
        specification: object = None,
    ) -> bool:
        requested_material_token = cls._normalize_identity_text(material_token) if material_token else None
        requested_dimensions = cls._resolve_dimension_signature(
            length=length,
            width=width,
            height=height,
            specification=specification,
        )

        candidate_identity = cls._parse_inventory_identity_key(getattr(candidate, 'inventory_identity_key', None))
        candidate_material_token = (
            candidate_identity.get('material_token')
            or getattr(candidate, 'material_name', None)
            or getattr(candidate, 'material_no', None)
        )
        candidate_dimensions = cls._resolve_dimension_signature(
            length=candidate_identity.get('length'),
            width=candidate_identity.get('width'),
            height=candidate_identity.get('height'),
            specification=getattr(candidate, 'specification', None),
        )

        if requested_material_token and cls._normalize_identity_text(candidate_material_token) != requested_material_token:
            return False
        if any(value is not None for value in requested_dimensions):
            return candidate_dimensions == requested_dimensions
        return True

    @classmethod
    async def _resolve_existing_material_by_mold_priority(
        cls,
        db: AsyncSession,
        *,
        identity_key: str,
        specification: str | None,
        mold_id: int | None,
        part_id: int | None,
    ) -> Material | None:
        parsed_identity = cls._parse_inventory_identity_key(identity_key)
        resolved_mold_id = int(mold_id) if mold_id is not None else None
        resolved_part_id = int(part_id) if part_id is not None else None

        if resolved_mold_id is None and parsed_identity.get('mold_no'):
            mold = await MoldDao.get_mold_by_mold_no(db, str(parsed_identity['mold_no']))
            if mold and getattr(mold, 'id', None) is not None:
                resolved_mold_id = int(mold.id)

        if resolved_mold_id is None:
            return None

        if resolved_part_id is None and parsed_identity.get('board_part_code'):
            part = await PartDao.get_part_by_mold_and_part_no(db, resolved_mold_id, str(parsed_identity['board_part_code']))
            if part and getattr(part, 'id', None) is not None:
                resolved_part_id = int(part.id)

        if resolved_part_id is None:
            return None

        candidates = await MaterialDao.list_by_mold_part(db, resolved_mold_id, resolved_part_id)
        for candidate in candidates:
            if cls._candidate_matches_identity(
                candidate,
                material_token=parsed_identity.get('material_token'),
                board_part_code=parsed_identity.get('board_part_code'),
                length=parsed_identity.get('length'),
                width=parsed_identity.get('width'),
                height=parsed_identity.get('height'),
                specification=parsed_identity.get('specification') or specification,
            ):
                return candidate
        return None

    @classmethod
    async def _resolve_existing_material_by_mold_part_no(
        cls,
        db: AsyncSession,
        *,
        identity_key: str,
        specification: str | None,
        material_category: str | None,
    ) -> Material | None:
        if cls.normalize_material_category(material_category) != cls.MATERIAL_CATEGORY_STEEL:
            return None

        parsed_identity = cls._parse_inventory_identity_key(identity_key)
        mold_no = cls._clean_text(parsed_identity.get('mold_no'))
        part_no = cls._clean_text(parsed_identity.get('board_part_code'))
        if not mold_no or not part_no:
            return None

        mold = await MoldDao.get_mold_by_mold_no(db, mold_no)
        if not mold or getattr(mold, 'id', None) is None:
            return None

        part = await PartDao.get_part_by_mold_and_part_no(db, int(mold.id), part_no)
        if not part or getattr(part, 'id', None) is None:
            return None

        candidates = await MaterialDao.list_by_mold_part(db, int(mold.id), int(part.id))
        return candidates[0] if candidates else None

    @classmethod
    async def resolve_material_by_identity(
        cls,
        db: AsyncSession,
        *,
        identity_key: str,
        material_name: str | None,
        material_category: str | None,
        material_type: str | None,
        ownership_mode: str | None,
        specification: str | None,
        unit: str | None,
        mold_id: int | None,
        part_id: int | None,
        created_by: int | None = None,
    ) -> Material:
        existing = await cls._resolve_existing_material_by_mold_part_no(
            db,
            identity_key=identity_key,
            specification=specification,
            material_category=material_category,
        )
        if existing:
            return existing

        existing = await MaterialDao.get_by_inventory_identity_key(db, identity_key)
        if existing:
            return existing

        normalized_category = cls.normalize_material_category(material_category)
        model = MaterialModel(
            material_no=await cls.generate_material_no(db, normalized_category),
            material_name=cls._clean_text(material_name) or identity_key,
            material_category=normalized_category,
            material_type=material_type,
            ownership_mode=ownership_mode,
            inventory_mode=cls.INVENTORY_MODE_BY_INSTANCE,
            is_standard=0,
            mold_id=mold_id,
            part_id=part_id,
            inventory_identity_key=identity_key,
            specification=specification,
            unit=unit,
            stock_quantity=Decimal('0'),
            safety_stock=Decimal('0'),
            status=cls.STATUS_ACTIVE,
            created_by=created_by,
        )
        normalized_model = cls.normalize_model(model)
        return await MaterialDao.add(db, normalized_model)

    @classmethod
    def normalize_model(cls, model: MaterialModel) -> MaterialModel:
        material_category = cls.normalize_material_category(model.material_category or model.category)
        material_type = cls.normalize_material_type(
            model.material_type or (cls.MATERIAL_TYPE_CUSTOM if material_category == cls.MATERIAL_CATEGORY_STEEL else None)
        )
        inventory_mode = cls.normalize_inventory_mode(model.inventory_mode, material_category=material_category)
        ownership_mode = cls.normalize_ownership_mode(model.ownership_mode, material_category=material_category)
        dimension_control_mode = cls.normalize_dimension_control_mode(
            model.dimension_control_mode,
            material_category=material_category,
        )
        is_standard = cls.normalize_is_standard(model.is_standard, material_type=material_type)
        if material_category == cls.MATERIAL_CATEGORY_STEEL:
            is_standard = 0
            ownership_mode = cls.OWNERSHIP_MODE_DIRECT_ASSIGN
        category_label = cls.label_material_category(material_category)
        return model.model_copy(
            update={
                'category': category_label,
                'material_category': material_category,
                'material_type': material_type,
                'inventory_mode': inventory_mode,
                'ownership_mode': ownership_mode,
                'dimension_control_mode': dimension_control_mode,
                'is_standard': is_standard,
                'mold_id': int(model.mold_id) if model.mold_id not in (None, '') else None,
                'part_id': int(model.part_id) if model.part_id not in (None, '') else None,
                'density': cls.normalize_density(model.density),
            }
        )

    @classmethod
    async def _normalize_binding_relations(cls, db: AsyncSession, model: MaterialModel) -> MaterialModel:
        mold_id = int(model.mold_id) if model.mold_id not in (None, '') else None
        part_id = int(model.part_id) if model.part_id not in (None, '') else None

        if part_id is not None:
            part = await PartDao.get_part_by_id(db, part_id)
            if not part or int(getattr(part, 'is_deleted', 0) or 0) == 1:
                raise ServiceException(message='绑定零件不存在')
            part_mold_id = int(part.mold_id) if getattr(part, 'mold_id', None) is not None else None
            if mold_id is not None and part_mold_id is not None and mold_id != part_mold_id:
                raise ServiceException(message='所选零件不属于当前模具')
            mold_id = mold_id or part_mold_id

        if mold_id is not None:
            mold = await MoldDao.get_mold_by_id(db, mold_id)
            if not mold or int(getattr(mold, 'is_deleted', 0) or 0) == 1:
                raise ServiceException(message='绑定模具不存在')

        return model.model_copy(
            update={
                'mold_id': mold_id,
                'part_id': part_id,
            }
        )

    @classmethod
    async def prepare_model_for_create(cls, db: AsyncSession, model: MaterialModel) -> MaterialModel:
        normalized_model = await cls._normalize_binding_relations(db, cls.normalize_model(model))
        material_no = cls._clean_text(normalized_model.material_no)
        normalized_model = normalized_model.model_copy(update={'status': normalized_model.status or cls.STATUS_ACTIVE})
        if material_no:
            return normalized_model.model_copy(update={'material_no': material_no})
        generated_material_no = await cls.generate_material_no(db, normalized_model.material_category)
        return normalized_model.model_copy(update={'material_no': generated_material_no})

    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: MaterialPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await MaterialDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, material_id: int) -> dict[str, Any] | None:
        result = await MaterialDao.get_detail_by_id(db, material_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: MaterialModel) -> Material:
        normalized_model = await cls.prepare_model_for_create(db, model)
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
        normalized_model = await cls._normalize_binding_relations(db, cls.normalize_model(model))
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
            material_ids = [int(i) for i in id_list]
            usage_summary = await cls.get_material_usage_summary(db, material_ids)
            blocked_ids = [material_id for material_id, usage in usage_summary.items() if usage.get('total_usage_count', 0) > 0]
            if blocked_ids:
                raise ServiceException(message='该物料已被采购、入库、批次或预留等业务使用，请执行停用')
            await MaterialDao.delete(db, material_ids)
            await db.commit()

    @classmethod
    async def get_material_usage_summary(cls, db: AsyncSession, material_ids: list[int]) -> dict[int, dict[str, int]]:
        return await MaterialDao.get_usage_summary(db, material_ids)

    @classmethod
    async def disable_services(cls, db: AsyncSession, material_id: int, reason: str | None, user_id: int | None) -> None:
        material = await MaterialDao.get_by_id(db, material_id)
        if not material:
            raise ServiceException(message='物料不存在')
        await MaterialDao.edit(
            db,
            {
                'id': material_id,
                'status': cls.STATUS_DISABLED,
                'disabled_reason': cls._clean_text(reason) or None,
                'disabled_at': datetime.now(),
                'disabled_by': user_id,
            },
        )
        await db.commit()

    @classmethod
    async def enable_services(cls, db: AsyncSession, material_id: int, user_id: int | None) -> None:
        material = await MaterialDao.get_by_id(db, material_id)
        if not material:
            raise ServiceException(message='物料不存在')
        await MaterialDao.edit(
            db,
            {
                'id': material_id,
                'status': cls.STATUS_ACTIVE,
                'disabled_reason': None,
                'disabled_at': None,
                'disabled_by': None,
            },
        )
        await db.commit()
