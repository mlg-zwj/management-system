import io
import re
from datetime import datetime
from decimal import Decimal

from sqlalchemy import String, and_, case, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_requirement_dao import MaterialRequirementDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.process_do import Process
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.vo.bom_vo import BomModel, BomPageQueryModel, BomReportQueryModel, DeleteBomModel
from module_admin.entity.vo.material_vo import MaterialModel
from module_admin.entity.vo.part_vo import PartModel
from module_admin.service.material_requirement_service import MaterialRequirementService
from module_admin.service.material_service import MaterialService


class BomService:
    """
    物料清单管理模块服务层
    """
    BOM_EXCEL_HEADERS = [
        '序号',
        '名称',
        '编号',
        '材质',
        '长',
        '宽',
        '高',
        '数量',
        '重量',
        '热处理',
        '材料单价',
        '材料费',
        '热处理单价',
        '热处理费',
        '工艺',
        '加工费',
        '总计',
    ]

    @staticmethod
    def _to_decimal(value) -> Decimal:
        if value is None or value == '':
            return Decimal('0')
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @classmethod
    def _to_decimal_or_none(cls, value) -> Decimal | None:
        text = str(value or '').strip()
        if not text:
            return None
        text = text.replace(',', '')
        try:
            return Decimal(text)
        except Exception:
            return None

    @classmethod
    def _decimal_text(cls, value, precision: int = 2) -> str:
        if value in (None, ''):
            return ''
        try:
            decimal_value = Decimal(str(value))
        except Exception:
            return str(value)
        normalized = decimal_value.quantize(Decimal('1.' + ('0' * precision)))
        return f'{normalized:.{precision}f}'

    @classmethod
    def _plain_decimal_text(cls, value) -> str:
        if value in (None, ''):
            return ''
        try:
            decimal_value = Decimal(str(value))
        except Exception:
            return str(value)
        text = format(decimal_value.normalize(), 'f')
        if '.' in text:
            text = text.rstrip('0').rstrip('.')
        return text or '0'

    @classmethod
    def _number_value(cls, value):
        if value in (None, ''):
            return None
        try:
            decimal_value = Decimal(str(value))
        except Exception:
            return value
        if decimal_value == decimal_value.to_integral_value():
            return int(decimal_value)
        return float(decimal_value)

    @staticmethod
    def _dimension_text(row: dict) -> str:
        spec = str(row.get('specification') or '').strip()
        if spec:
            return spec
        values = [row.get('length'), row.get('width'), row.get('height')]
        cleaned = [BomService._plain_decimal_text(item) for item in values if item not in (None, '')]
        return ' x '.join(cleaned)

    @classmethod
    def _parse_dimension(cls, value) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
        text = str(value or '').strip()
        if not text:
            return None, None, None
        parts = re.split(r'\s*[×xX*]\s*', text)
        numbers = [cls._to_decimal_or_none(item) for item in parts[:3]]
        numbers.extend([None] * (3 - len(numbers)))
        return numbers[0], numbers[1], numbers[2]

    @classmethod
    async def _try_create_shared_group_requirement_from_existing_material(
        cls, db: AsyncSession, bom: BomModel
    ) -> bool:
        if not bom.material_id or not bom.part_id or not bom.mold_id:
            return False

        material = await MaterialDao.get_by_id(db, int(bom.material_id))
        if not material or MaterialService.normalize_material_category(getattr(material, 'material_category', None)) != MaterialService.MATERIAL_CATEGORY_STEEL:
            return False

        owner_part_id = getattr(material, 'part_id', None)
        if owner_part_id is None or int(owner_part_id) == int(bom.part_id):
            return False

        owner_part = await PartDao.get_part_by_id(db, int(owner_part_id))
        current_part = await PartDao.get_part_by_id(db, int(bom.part_id))
        if not owner_part or not current_part:
            return False

        owner_part_no = cls._clean_text(getattr(owner_part, 'part_no', None))
        current_part_no = cls._clean_text(getattr(current_part, 'part_no', None))
        owner_part_name = cls._clean_text(getattr(owner_part, 'part_name', None))
        current_part_name = cls._clean_text(getattr(current_part, 'part_name', None))
        if not owner_part_no or not current_part_no:
            return False

        material_detail = await MaterialDao.get_detail_by_id(db, int(bom.material_id))
        detail_source = material_detail or {
            'material_name': getattr(material, 'material_name', None),
            'specification': getattr(material, 'specification', None),
            'unit': getattr(material, 'unit', None),
        }

        requirement_rows = await MaterialRequirementDao.list_requirements_by_mold_id(db, int(bom.mold_id))
        owner_requirement = next(
            (
                row for row in requirement_rows
                if str(getattr(row, 'scope_type', None) or '').strip() == 'shared_group'
                and cls._clean_text(getattr(row, 'board_part_code', None)) == owner_part_no
                and cls._clean_text(getattr(row, 'shared_group_code', None)) == owner_part_no
            ),
            None,
        )

        if owner_requirement is None:
            snapshot = MaterialRequirementService._build_requirement_snapshot(
                material_name=cls._clean_text(detail_source.get('material_name')),
                scope_type='shared_group',
                shared_group_code=owner_part_no,
                board_part_code=owner_part_no,
                length=MaterialRequirementService._parse_decimal(getattr(owner_part, 'length', None)),
                width=MaterialRequirementService._parse_decimal(getattr(owner_part, 'width', None)),
                height=MaterialRequirementService._parse_decimal(getattr(owner_part, 'height', None)),
            )
            owner_requirement = await MaterialRequirementDao.add_requirement_dao(
                db,
                {
                    'mold_id': int(bom.mold_id),
                    'part_id': int(owner_part_id),
                    'scope_type': 'shared_group',
                    'shared_group_code': owner_part_no,
                    'source_type': 'manual_shared_group',
                    'board_part_code': owner_part_no,
                    'board_part_name': owner_part_name,
                    'material_id': int(bom.material_id),
                    'material_no': getattr(material, 'material_no', None),
                    'material_name': snapshot['material_name'],
                    'material_category': snapshot['material_category'],
                    'material_specification': detail_source.get('specification'),
                    'unit': cls._clean_text(detail_source.get('unit')) or snapshot['unit'],
                    'board_type_label': snapshot['board_type_label'],
                    'inventory_identity_key': snapshot['inventory_identity_key'],
                    'length': MaterialRequirementService._parse_decimal(getattr(owner_part, 'length', None)),
                    'width': MaterialRequirementService._parse_decimal(getattr(owner_part, 'width', None)),
                    'height': MaterialRequirementService._parse_decimal(getattr(owner_part, 'height', None)),
                    'weight': MaterialRequirementService._parse_decimal(getattr(owner_part, 'weight', None)),
                    'quantity': cls._to_decimal(bom.quantity),
                    'remark': cls._clean_text(bom.remark),
                    'created_by': bom.created_by or bom.updated_by,
                },
            )
            await MaterialRequirementDao.add_requirement_part_link_dao(
                db,
                {
                    'requirement_id': int(owner_requirement.id),
                    'part_id': int(owner_part_id),
                    'source_part_code': owner_part_no,
                    'source_part_name': owner_part_name,
                    'share_ratio': Decimal('1.0000'),
                    'required_quantity': cls._to_decimal(bom.quantity),
                    'created_by': bom.created_by or bom.updated_by,
                },
            )

        shared_material_id = getattr(owner_requirement, 'material_id', None) or getattr(material, 'id', None) or int(bom.material_id)
        shared_material_no = getattr(owner_requirement, 'material_no', None) or getattr(material, 'material_no', None)
        shared_material_name = getattr(owner_requirement, 'material_name', None) or cls._clean_text(detail_source.get('material_name'))
        shared_material_category = getattr(owner_requirement, 'material_category', None) or MaterialService.MATERIAL_CATEGORY_STEEL
        shared_material_specification = (
            getattr(owner_requirement, 'material_specification', None) or detail_source.get('specification')
        )
        shared_unit = cls._clean_text(getattr(owner_requirement, 'unit', None)) or cls._clean_text(detail_source.get('unit'))
        shared_inventory_identity_key = getattr(owner_requirement, 'inventory_identity_key', None)
        shared_length = MaterialRequirementService._parse_decimal(getattr(owner_requirement, 'length', None))
        shared_width = MaterialRequirementService._parse_decimal(getattr(owner_requirement, 'width', None))
        shared_height = MaterialRequirementService._parse_decimal(getattr(owner_requirement, 'height', None))
        shared_weight = MaterialRequirementService._parse_decimal(getattr(owner_requirement, 'weight', None))
        shared_remark = cls._clean_text(getattr(owner_requirement, 'remark', None)) or cls._clean_text(bom.remark)
        shared_payload = {
            'mold_id': int(bom.mold_id),
            'part_id': int(bom.part_id),
            'scope_type': 'shared_group',
            'shared_group_code': owner_part_no,
            'source_type': 'manual_shared_group',
            'source_job_id': getattr(owner_requirement, 'source_job_id', None),
            'source_subgraph_id': getattr(owner_requirement, 'source_subgraph_id', None),
            'board_part_code': owner_part_no,
            'board_part_name': owner_part_name,
            'material_id': int(shared_material_id) if shared_material_id is not None else None,
            'material_no': shared_material_no,
            'material_name': shared_material_name,
            'material_category': shared_material_category,
            'material_specification': shared_material_specification,
            'unit': shared_unit,
            'board_type_label': getattr(owner_requirement, 'board_type_label', None)
            or MaterialRequirementService._build_board_type_label('shared_group'),
            'inventory_identity_key': shared_inventory_identity_key,
            'length': shared_length,
            'width': shared_width,
            'height': shared_height,
            'weight': shared_weight,
            'quantity': Decimal('0'),
            'remark': shared_remark,
        }

        current_requirement = next(
            (
                row for row in requirement_rows
                if str(getattr(row, 'scope_type', None) or '').strip() == 'shared_group'
                and getattr(row, 'part_id', None) is not None
                and int(getattr(row, 'part_id')) == int(bom.part_id)
                and cls._clean_text(getattr(row, 'shared_group_code', None)) == owner_part_no
            ),
            None,
        )
        if current_requirement is None:
            current_requirement = await MaterialRequirementDao.add_requirement_dao(
                db,
                {
                    **shared_payload,
                    'created_by': bom.created_by or bom.updated_by,
                },
            )
            await MaterialRequirementDao.add_requirement_part_link_dao(
                db,
                {
                    'requirement_id': int(current_requirement.id),
                    'part_id': int(bom.part_id),
                    'source_part_code': current_part_no,
                    'source_part_name': current_part_name,
                    'share_ratio': Decimal('0.0000'),
                    'required_quantity': Decimal('0'),
                    'created_by': bom.created_by or bom.updated_by,
                },
            )
        else:
            await MaterialRequirementDao.edit_requirement_dao(
                db,
                int(current_requirement.id),
                {
                    **shared_payload,
                    'updated_by': bom.updated_by or bom.created_by,
                },
            )

        return True

    @classmethod
    async def _ensure_material_for_bom(cls, db: AsyncSession, bom: BomModel) -> None:
        if bom.material_id:
            return

        material_no = cls._clean_text(bom.material_no) or cls._clean_text(bom.bom_no)
        material_name = cls._clean_text(bom.material_name)
        specification = cls._clean_text(bom.specification)
        unit = cls._clean_text(bom.unit)

        if not material_no:
            raise ServiceException(message='物料编号不能为空')

        existing_material = await MaterialDao.get_by_no(db, material_no)
        if existing_material and int(getattr(existing_material, 'is_deleted', 0) or 0) == 0:
            bom.material_id = int(existing_material.id)
            bom.material_no = getattr(existing_material, 'material_no', None)
            return

        if not material_name:
            raise ServiceException(message='新建物料时物料名称不能为空')
        if not unit:
            raise ServiceException(message='新建物料时单位不能为空')

        normalized_material = await MaterialService.prepare_model_for_create(
            db,
            MaterialModel(
                material_no=material_no,
                material_name=material_name,
                material_category=MaterialService.MATERIAL_CATEGORY_HARDWARE,
                category=MaterialService.label_material_category(MaterialService.MATERIAL_CATEGORY_HARDWARE),
                material_type=MaterialService.MATERIAL_TYPE_STANDARD,
                inventory_mode=MaterialService.INVENTORY_MODE_BY_MATERIAL,
                ownership_mode=MaterialService.OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND,
                is_standard=1,
                mold_id=bom.mold_id,
                part_id=bom.part_id,
                specification=specification,
                unit=unit,
                stock_quantity=Decimal('0'),
                safety_stock=Decimal('0'),
                remark=cls._clean_text(bom.remark),
                created_by=bom.created_by or bom.updated_by,
            ),
        )
        created_material = await MaterialDao.add(db, normalized_material)
        bom.material_id = int(created_material.id)
        bom.material_no = created_material.material_no

    @classmethod
    async def sync_bom_shortage_by_bom_ids(
        cls, db: AsyncSession, bom_ids: set[int] | list[int], updated_by: int | None = None
    ) -> set[int]:
        valid_bom_ids = {int(bom_id) for bom_id in bom_ids if bom_id is not None}
        if not valid_bom_ids:
            return set()

        bom_list = await BomDao.get_boms_by_ids(db, list(valid_bom_ids))
        if not bom_list:
            return set()

        material_ids = {int(bom.material_id) for bom in bom_list if bom.material_id is not None}
        return await cls.sync_bom_shortage_by_material_ids(db, material_ids, updated_by=updated_by)

    @classmethod
    async def sync_bom_shortage_by_material_ids(
        cls, db: AsyncSession, material_ids: set[int] | list[int], updated_by: int | None = None
    ) -> set[int]:
        valid_material_ids = {int(material_id) for material_id in material_ids if material_id is not None}
        if not valid_material_ids:
            return set()
        bom_list = await BomDao.get_boms_by_material_ids(db, list(valid_material_ids))
        if not bom_list:
            return set()

        material_rows = (
            await db.execute(select(Material.id, Material.stock_quantity).where(Material.id.in_(valid_material_ids)))
        ).all()
        material_stock_map = {
            int(material_id): cls._to_decimal(stock_quantity)
            for material_id, stock_quantity in material_rows
            if material_id is not None
        }
        bom_ids = [int(bom.id) for bom in bom_list if bom.id is not None]
        allocation_rows = (
            await db.execute(
                select(
                    InboundAllocation.bom_id,
                    func.coalesce(
                        func.sum(
                            case(
                                (func.coalesce(InboundAllocation.status, 0) == 0, InboundAllocation.allocated_quantity),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('available_quantity'),
                )
                .where(InboundAllocation.bom_id.in_(bom_ids))
                .group_by(InboundAllocation.bom_id)
            )
        ).all()
        available_quantity_map = {
            int(bom_id): cls._to_decimal(available_quantity)
            for bom_id, available_quantity in allocation_rows
            if bom_id is not None
        }
        part_reservation_rows = (
            await db.execute(
                select(
                    WorkOrderMaterialReservation.mold_id,
                    WorkOrderMaterialReservation.part_id,
                    WorkOrderMaterialReservation.material_id,
                    func.coalesce(
                        func.sum(
                            func.greatest(
                                0,
                                func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
                                - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
                            )
                        ),
                        0,
                    ).label('reserved_quantity'),
                )
                .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
                .where(
                    WorkOrderMaterialReservation.is_deleted == 0,
                    WorkOrderMaterialReservation.reservation_status == 0,
                    WorkOrderMaterialReservation.mold_id.is_not(None),
                    WorkOrderMaterialReservation.part_id.is_not(None),
                    WorkOrderMaterialReservation.material_id.in_(valid_material_ids),
                    WorkOrder.is_deleted == 0,
                    func.coalesce(WorkOrder.status, -1) != 4,
                )
                .group_by(
                    WorkOrderMaterialReservation.mold_id,
                    WorkOrderMaterialReservation.part_id,
                    WorkOrderMaterialReservation.material_id,
                )
            )
        ).all()
        part_reservation_map = {
            (int(mold_id), int(part_id), int(material_id)): cls._to_decimal(reserved_quantity)
            for mold_id, part_id, material_id, reserved_quantity in part_reservation_rows
            if mold_id is not None and part_id is not None and material_id is not None
        }
        mold_reservation_rows = (
            await db.execute(
                select(
                    WorkOrderMaterialReservation.mold_id,
                    WorkOrderMaterialReservation.material_id,
                    func.coalesce(
                        func.sum(
                            func.greatest(
                                0,
                                func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
                                - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
                            )
                        ),
                        0,
                    ).label('reserved_quantity'),
                )
                .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
                .where(
                    WorkOrderMaterialReservation.is_deleted == 0,
                    WorkOrderMaterialReservation.reservation_status == 0,
                    WorkOrderMaterialReservation.mold_id.is_not(None),
                    WorkOrderMaterialReservation.material_id.in_(valid_material_ids),
                    WorkOrder.is_deleted == 0,
                    func.coalesce(WorkOrder.status, -1) != 4,
                )
                .group_by(
                    WorkOrderMaterialReservation.mold_id,
                    WorkOrderMaterialReservation.material_id,
                )
            )
        ).all()
        mold_reservation_map = {
            (int(mold_id), int(material_id)): cls._to_decimal(reserved_quantity)
            for mold_id, material_id, reserved_quantity in mold_reservation_rows
            if mold_id is not None and material_id is not None
        }

        affected_mold_ids: set[int] = set()
        now = datetime.now()

        for bom in bom_list:
            if bom.material_id is None or bom.id is None:
                continue
            material_id = int(bom.material_id)
            stock_quantity = material_stock_map.get(material_id, Decimal('0'))
            available_quantity = available_quantity_map.get(int(bom.id), Decimal('0'))
            reserved_quantity = Decimal('0')
            if bom.mold_id is not None:
                mold_id = int(bom.mold_id)
                if bom.part_id is not None:
                    reserved_quantity = part_reservation_map.get(
                        (mold_id, int(bom.part_id), material_id),
                        Decimal('0'),
                    )
                else:
                    reserved_quantity = mold_reservation_map.get((mold_id, material_id), Decimal('0'))
            net_available_quantity = max(Decimal('0'), available_quantity - reserved_quantity)
            quantity = cls._to_decimal(bom.quantity)

            bom.stock_quantity = stock_quantity
            bom.shortage_quantity = max(Decimal('0'), quantity - net_available_quantity)
            bom.updated_at = now
            if updated_by is not None:
                bom.updated_by = updated_by
            if bom.mold_id is not None:
                affected_mold_ids.add(int(bom.mold_id))

        return affected_mold_ids

    @classmethod
    async def sync_mold_material_complete_by_mold_ids(
        cls, db: AsyncSession, mold_ids: set[int] | list[int], updated_by: int | None = None
    ) -> None:
        valid_mold_ids = {int(mold_id) for mold_id in mold_ids if mold_id is not None}
        if not valid_mold_ids:
            return

        bom_list = await BomDao.get_boms_by_mold_ids(db, list(valid_mold_ids))
        bom_map: dict[int, list] = {mold_id: [] for mold_id in valid_mold_ids}
        for bom in bom_list:
            if bom.mold_id is not None:
                bom_map.setdefault(int(bom.mold_id), []).append(bom)

        now = datetime.now()
        for mold_id in valid_mold_ids:
            mold = await MoldDao.get_mold_by_id(db, mold_id)
            if not mold:
                continue
            mold_boms = bom_map.get(mold_id, [])
            is_complete = 1 if mold_boms and all(cls._to_decimal(bom.shortage_quantity) <= 0 for bom in mold_boms) else 0

            mold.material_complete = is_complete
            if is_complete == 1:
                mold.material_complete_date = mold.material_complete_date or now
            else:
                mold.material_complete_date = None
            mold.updated_at = now
            if updated_by is not None:
                mold.updated_by = updated_by

    @classmethod
    async def sync_bom_and_mold_material_complete_by_material_ids(
        cls, db: AsyncSession, material_ids: set[int] | list[int], updated_by: int | None = None
    ) -> set[int]:
        affected_mold_ids = await cls.sync_bom_shortage_by_material_ids(db, material_ids, updated_by=updated_by)
        await cls.sync_mold_material_complete_by_mold_ids(db, affected_mold_ids, updated_by=updated_by)
        return affected_mold_ids

    @classmethod
    async def sync_bom_and_mold_material_complete_by_bom_ids(
        cls, db: AsyncSession, bom_ids: set[int] | list[int], updated_by: int | None = None
    ) -> set[int]:
        affected_mold_ids = await cls.sync_bom_shortage_by_bom_ids(db, bom_ids, updated_by=updated_by)
        await cls.sync_mold_material_complete_by_mold_ids(db, affected_mold_ids, updated_by=updated_by)
        return affected_mold_ids

    @classmethod
    def _resolve_purchase_status(cls, row: dict) -> str:
        shortage_quantity = cls._to_decimal(row.get('shortageQuantity') or row.get('shortage_quantity'))
        required_quantity = cls._to_decimal(
            row.get('requiredQuantity')
            or row.get('required_quantity')
            or row.get('totalQuantity')
            or row.get('total_quantity')
            or row.get('quantity')
        )
        total_stock_quantity = cls._to_decimal(
            row.get('totalStockQuantity')
            or row.get('total_stock_quantity')
            or row.get('stockQuantity')
            or row.get('stock_quantity')
        )
        available_quantity = cls._to_decimal(row.get('availableQuantity') or row.get('available_quantity'))
        requested_quantity = cls._to_decimal(row.get('requestedQuantity') or row.get('requested_quantity'))
        ordered_quantity = cls._to_decimal(row.get('orderedQuantity') or row.get('ordered_quantity'))
        inbound_quantity = cls._to_decimal(row.get('inboundQuantity') or row.get('inbound_quantity'))
        is_purchased = int(row.get('isPurchased') or row.get('is_purchased') or 0)
        stock_gap_quantity = max(Decimal('0'), required_quantity - total_stock_quantity)

        if shortage_quantity <= 0:
            return '库存充足'
        if stock_gap_quantity <= 0 and available_quantity < required_quantity:
            return '待分配'
        if stock_gap_quantity > 0 and inbound_quantity >= stock_gap_quantity:
            return '已满足'
        if inbound_quantity > 0:
            return '部分到货'
        if ordered_quantity > 0:
            return '已下单'
        if requested_quantity > 0 or is_purchased == 1:
            return '已请购'
        return '待采购'

    @classmethod
    def _resolve_open_purchase_quantity(cls, row: dict) -> Decimal:
        requested_quantity = cls._to_decimal(row.get('requestedQuantity') or row.get('requested_quantity'))
        ordered_quantity = cls._to_decimal(row.get('orderedQuantity') or row.get('ordered_quantity'))
        inbound_quantity = cls._to_decimal(row.get('inboundQuantity') or row.get('inbound_quantity'))
        return max(Decimal('0'), max(requested_quantity, ordered_quantity) - inbound_quantity)

    @classmethod
    def _resolve_unallocated_inbound_quantity(cls, row: dict) -> Decimal:
        inbound_quantity = cls._to_decimal(row.get('inboundQuantity') or row.get('inbound_quantity'))
        allocated_quantity = cls._to_decimal(row.get('allocatedQuantity') or row.get('allocated_quantity'))
        return max(Decimal('0'), inbound_quantity - allocated_quantity)

    @classmethod
    def _resolve_in_transit_quantity(cls, row: dict) -> Decimal:
        supplier_delivery_quantity = cls._to_decimal(
            row.get('supplierDeliveryQuantity') or row.get('supplier_delivery_quantity')
        )
        supplier_received_quantity = cls._to_decimal(
            row.get('supplierReceivedQuantity') or row.get('supplier_received_quantity')
        )
        direct_delivery_quantity = cls._to_decimal(row.get('directDeliveryQuantity') or row.get('direct_delivery_quantity'))
        direct_confirmed_quantity = cls._to_decimal(
            row.get('directConfirmedQuantity') or row.get('direct_confirmed_quantity')
        )
        supplier_in_transit_quantity = max(Decimal('0'), supplier_delivery_quantity - supplier_received_quantity)
        direct_in_transit_quantity = max(Decimal('0'), direct_delivery_quantity - direct_confirmed_quantity)
        return supplier_in_transit_quantity + direct_in_transit_quantity

    @classmethod
    def _resolve_pending_purchase_quantity(cls, row: dict) -> Decimal:
        required_quantity = cls._to_decimal(
            row.get('requiredQuantity')
            or row.get('required_quantity')
            or row.get('totalQuantity')
            or row.get('total_quantity')
            or row.get('quantity')
        )
        total_stock_quantity = cls._to_decimal(
            row.get('totalStockQuantity')
            or row.get('total_stock_quantity')
            or row.get('stockQuantity')
            or row.get('stock_quantity')
        )
        stock_gap_quantity = max(Decimal('0'), required_quantity - total_stock_quantity)
        open_purchase_quantity = cls._resolve_open_purchase_quantity(row)
        return max(Decimal('0'), stock_gap_quantity - open_purchase_quantity)

    @classmethod
    def _decorate_purchase_status(cls, rows: list[dict]) -> list[dict]:
        for row in rows:
            row['purchaseStatus'] = cls._resolve_purchase_status(row)
            row['openPurchaseQuantity'] = cls._resolve_open_purchase_quantity(row)
            row['unallocatedInboundQuantity'] = cls._resolve_unallocated_inbound_quantity(row)
            row['inTransitQuantity'] = cls._resolve_in_transit_quantity(row)
            row['pendingPurchaseQuantity'] = cls._resolve_pending_purchase_quantity(row)
        return rows

    @classmethod
    def _decorate_page_or_rows(cls, result: PageModel | list[dict]) -> PageModel | list[dict]:
        if isinstance(result, PageModel):
            result.rows = cls._decorate_purchase_status(result.rows)
            return result
        return cls._decorate_purchase_status(result)

    @classmethod
    async def _validate_and_prepare_bom(
        cls, db: AsyncSession, bom: BomModel, exclude_id: int | None = None
    ) -> None:
        if not bom.mold_id:
            raise ServiceException(message='关联模具不能为空')
        if not bom.material_id:
            raise ServiceException(message='关联物料不能为空')
        if cls._to_decimal(bom.quantity) <= 0:
            raise ServiceException(message='需求数量必须大于 0')

        mold = await MoldDao.get_mold_by_id(db, bom.mold_id)
        if not mold:
            raise ServiceException(message='关联模具不存在')

        if bom.part_id:
            part = await PartDao.get_part_by_id(db, bom.part_id)
            if not part:
                raise ServiceException(message='关联零件不存在')
            if part.mold_id != bom.mold_id:
                raise ServiceException(message='关联零件不属于当前模具')

        material = await MaterialDao.get_by_id(db, bom.material_id)
        if not material:
            raise ServiceException(message='关联物料不存在')

        duplicate = await BomDao.get_bom_by_unique_key(db, bom.mold_id, bom.part_id, bom.material_id, exclude_id)
        if duplicate:
            raise ServiceException(message='当前模具/零件下已存在相同物料的 BOM 记录')

        bom.material_name = material.material_name
        bom.specification = material.specification
        bom.unit = material.unit
        bom.stock_quantity = material.stock_quantity or Decimal('0')
        bom.shortage_quantity = max(Decimal('0'), cls._to_decimal(bom.quantity))
        bom.allocated_quantity = bom.allocated_quantity or Decimal('0')

    @classmethod
    async def _validate_and_prepare_bom(
        cls, db: AsyncSession, bom: BomModel, exclude_id: int | None = None
    ) -> None:
        if not bom.mold_id:
            raise ServiceException(message='关联模具不能为空')
        if cls._to_decimal(bom.quantity) <= 0:
            raise ServiceException(message='需求数量必须大于0')

        mold = await MoldDao.get_mold_by_id(db, bom.mold_id)
        if not mold:
            raise ServiceException(message='关联模具不存在')

        if bom.part_id:
            part = await PartDao.get_part_by_id(db, bom.part_id)
            if not part:
                raise ServiceException(message='关联零件不存在')
            if part.mold_id != bom.mold_id:
                raise ServiceException(message='关联零件不属于当前模具')

        await cls._ensure_material_for_bom(db, bom)
        if not bom.material_id:
            raise ServiceException(message='关联物料不能为空')

        material = await MaterialDao.get_by_id(db, bom.material_id)
        if not material:
            raise ServiceException(message='关联物料不存在')

        duplicate = await BomDao.get_bom_by_unique_key(db, bom.mold_id, bom.part_id, bom.material_id, exclude_id)
        if duplicate:
            raise ServiceException(message='当前模具/零件下已存在相同物料的BOM记录')

        bom.material_no = material.material_no
        bom.bom_no = material.material_no
        bom.material_name = material.material_name
        bom.specification = material.specification
        bom.unit = material.unit
        bom.stock_quantity = material.stock_quantity or Decimal('0')
        bom.shortage_quantity = max(Decimal('0'), cls._to_decimal(bom.quantity))
        bom.allocated_quantity = bom.allocated_quantity or Decimal('0')

    @classmethod
    async def get_bom_list_services(
        cls, db: AsyncSession, query_object: BomPageQueryModel, is_page: bool = False
    ) -> PageModel | list[BomModel]:
        """
        获取物料清单列表信息
        """
        result = await BomDao.get_bom_list(db, query_object, is_page)
        return cls._decorate_page_or_rows(result)

    @classmethod
    async def add_bom_services(cls, db: AsyncSession, bom: BomModel) -> None:
        """
        新增物料清单信息
        """
        await cls._validate_and_prepare_bom(db, bom)
        if await cls._try_create_shared_group_requirement_from_existing_material(db, bom):
            await db.commit()
            return
        db_bom = await BomDao.add_bom_dao(db, bom)
        await cls.sync_bom_and_mold_material_complete_by_material_ids(
            db,
            {int(db_bom.material_id)} if db_bom.material_id is not None else set(),
            updated_by=bom.created_by,
        )
        await db.commit()

    @classmethod
    async def edit_bom_services(cls, db: AsyncSession, bom: BomModel) -> None:
        """
        编辑物料清单信息
        """
        if not bom.id:
            raise ServiceException(message='BOM ID 不能为空')
        original_bom = await BomDao.get_bom_by_id(db, int(bom.id))
        await cls._validate_and_prepare_bom(db, bom, exclude_id=bom.id)
        bom_dict = bom.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await BomDao.edit_bom_dao(db, bom_dict)
        affected_material_ids: set[int] = set()
        if original_bom and original_bom.material_id is not None:
            affected_material_ids.add(int(original_bom.material_id))
        if bom.material_id is not None:
            affected_material_ids.add(int(bom.material_id))
        affected_mold_ids = await cls.sync_bom_shortage_by_material_ids(
            db,
            affected_material_ids,
            updated_by=bom.updated_by,
        )
        if original_bom and original_bom.mold_id is not None:
            affected_mold_ids.add(int(original_bom.mold_id))
        if bom.mold_id is not None:
            affected_mold_ids.add(int(bom.mold_id))
        await cls.sync_mold_material_complete_by_mold_ids(db, affected_mold_ids, updated_by=bom.updated_by)
        await db.commit()

    @classmethod
    async def delete_bom_services(cls, db: AsyncSession, delete_bom: DeleteBomModel) -> None:
        """
        删除物料清单信息
        """
        bom_id_list = delete_bom.ids.split(',') if delete_bom.ids else []
        if bom_id_list:
            bom_ids = [int(bom_id) for bom_id in bom_id_list]
            if await BomDao.has_related_records(db, bom_ids):
                raise ServiceException(message='当前 BOM 已被采购、入库或分配流程引用，无法删除')
            bom_list = await BomDao.get_boms_by_ids(db, bom_ids)
            affected_material_ids = {int(bom.material_id) for bom in bom_list if bom.material_id is not None}
            affected_mold_ids = {int(bom.mold_id) for bom in bom_list if bom.mold_id is not None}
            await BomDao.delete_bom_dao(db, bom_ids)
            affected_mold_ids.update(await cls.sync_bom_shortage_by_material_ids(db, affected_material_ids))
            await cls.sync_mold_material_complete_by_mold_ids(db, affected_mold_ids)
            await db.commit()

    @classmethod
    async def get_bom_detail_services(cls, db: AsyncSession, bom_id: int) -> dict | None:
        """
        获取物料清单详细信息
        """
        detail = await BomDao.get_bom_detail(db, bom_id)
        if not detail:
            return None
        return cls._decorate_purchase_status([detail])[0]

    @classmethod
    async def get_bom_shortage_by_mold_services(
        cls, db: AsyncSession, mold_id: int, part_id: int | None = None
    ) -> list[dict]:
        """
        根据模具 ID 获取 BOM 缺料信息
        """
        rows = await BomDao.get_bom_shortage_by_mold_id(db, mold_id, part_id=part_id)
        return cls._decorate_purchase_status(rows)

    @classmethod
    async def export_bom_by_mold_services(cls, db: AsyncSession, mold_id: int) -> bytes:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold or int(getattr(mold, 'is_deleted', 0) or 0) == 1:
            raise ServiceException(message='模具不存在')

        bom_rows = await BomDao.get_bom_list(
            db,
            BomPageQueryModel(page_num=1, page_size=10000, mold_id=mold_id),
            is_page=False,
        )
        requirement_rows = await cls._build_requirement_export_rows(db, mold_id, bom_rows)
        rows = cls._normalize_export_source_rows([*bom_rows, *requirement_rows])

        wb = Workbook()
        ws = wb.active
        ws.title = 'BOM工艺清单'
        thin = Side(style='thin', color='B7CDE3')
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        title_font = Font(name='Microsoft YaHei', size=18, bold=True)
        header_font = Font(name='Microsoft YaHei', size=10, bold=True)
        normal_font = Font(name='Microsoft YaHei', size=10)
        label_fill = PatternFill('solid', fgColor='F5F7FA')
        table_fill = PatternFill('solid', fgColor='EAF5FF')

        widths = [6, 18, 14, 12, 10, 10, 10, 10, 10, 12, 12, 12, 14, 12, 34, 12, 12]
        for index, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(index)].width = width

        def style(row: int, col: int, *, font=None, fill=None, align=None) -> None:
            cell = ws.cell(row=row, column=col)
            cell.border = border
            cell.font = font or normal_font
            cell.alignment = align or Alignment(horizontal='center', vertical='center', wrap_text=True)
            if fill:
                cell.fill = fill

        def merge(row: int, start_col: int, end_col: int, value, *, font=None, fill=None, align=None) -> None:
            ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
            ws.cell(row=row, column=start_col, value=value)
            for col in range(start_col, end_col + 1):
                style(row, col, font=font, fill=fill, align=align)

        now_text = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        bom_no = f"MJBOM{datetime.now().strftime('%Y%m%d%H%M%S')}"
        merge(1, 1, 3, 'RUILIJIE Metal', font=Font(name='Arial', size=16, bold=True))
        merge(1, 4, 14, f'{mold.mold_no or mold.mold_name or ""}  -  BOM工艺清单', font=title_font)
        merge(1, 15, 17, f'单号：{bom_no}', font=Font(name='Microsoft YaHei', size=9))

        summary_rows = [
            ('提交人', '', '提交部门', '', '提交日期', now_text),
            ('U9核算组织', '瑞利来-模具事业部', 'U9料品大类', '模具成品套件', '', ''),
            ('U9模具套件号', (mold.project_no or '').split('.')[0] if getattr(mold, 'project_no', None) else '', 'U9模号', mold.mold_no or '', '', ''),
            ('整单备注', '', '', '', '', ''),
            ('附件', '', '', '', '', ''),
        ]
        current_row = 2
        for item in summary_rows:
            merge(current_row, 1, 3, item[0], fill=label_fill, font=header_font)
            merge(current_row, 4, 6, item[1])
            merge(current_row, 7, 9, item[2], fill=label_fill, font=header_font)
            merge(current_row, 10, 12, item[3])
            merge(current_row, 13, 14, item[4], fill=label_fill, font=header_font)
            merge(current_row, 15, 17, item[5])
            current_row += 1

        merge(current_row, 1, 17, '明细表    Excel导入', fill=PatternFill('solid', fgColor='D9FFF6'), font=header_font, align=Alignment(horizontal='left', vertical='center'))
        current_row += 1
        header_row = current_row
        for col, header in enumerate(cls.BOM_EXCEL_HEADERS, start=1):
            ws.cell(header_row, col, header)
            style(header_row, col, fill=table_fill, font=header_font)
        current_row += 1

        total_quantity = Decimal('0')
        total_material_fee = Decimal('0')
        total_heat_fee = Decimal('0')
        total_processing_fee = Decimal('0')
        total_amount = Decimal('0')
        has_material_fee = False
        has_heat_fee = False
        has_processing_fee = False
        has_total_amount = False
        for index, row in enumerate(rows, start=1):
            length = row.get('length')
            width = row.get('width')
            height = row.get('height')
            if not any(item not in (None, '') for item in (length, width, height)):
                length, width, height = cls._parse_dimension(row.get('specification'))
            quantity = cls._to_decimal(row.get('quantity'))
            material_fee_source = cls._first_value(row, 'materialFee', 'material_fee')
            heat_fee_source = cls._first_value(row, 'heatTreatmentFee', 'heat_treatment_fee')
            processing_fee_source = cls._first_value(row, 'processingFee', 'processing_fee')
            amount_source = cls._first_value(row, 'totalAmount', 'total_amount')
            material_fee = cls._to_decimal(material_fee_source)
            heat_fee = cls._to_decimal(heat_fee_source)
            processing_fee = cls._to_decimal(processing_fee_source)
            amount = cls._to_decimal(amount_source)
            has_material_fee = has_material_fee or material_fee_source not in (None, '')
            has_heat_fee = has_heat_fee or heat_fee_source not in (None, '')
            has_processing_fee = has_processing_fee or processing_fee_source not in (None, '')
            has_total_amount = has_total_amount or amount_source not in (None, '')
            total_quantity += quantity
            total_material_fee += material_fee
            total_heat_fee += heat_fee
            total_processing_fee += processing_fee
            total_amount += amount
            values = [
                index,
                row.get('partName') or row.get('part_name') or row.get('materialName') or row.get('material_name'),
                row.get('partNo') or row.get('part_no') or row.get('materialNo') or row.get('material_no'),
                row.get('materialName') or row.get('material_name'),
                cls._number_value(length),
                cls._number_value(width),
                cls._number_value(height),
                cls._number_value(quantity),
                cls._number_value(row.get('weight')),
                row.get('heatTreatment') or row.get('heat_treatment'),
                cls._number_value(row.get('materialUnitPrice') or row.get('material_unit_price')),
                cls._number_value(material_fee_source),
                cls._number_value(row.get('heatTreatmentUnitPrice') or row.get('heat_treatment_unit_price')),
                cls._number_value(heat_fee_source),
                row.get('processName') or row.get('process_name'),
                cls._number_value(processing_fee_source),
                cls._number_value(amount_source),
            ]
            for col, value in enumerate(values, start=1):
                ws.cell(current_row, col, value)
                align = Alignment(horizontal='center', vertical='center', wrap_text=False) if col == 15 else None
                style(current_row, col, align=align)
            current_row += 1

        summary_values = [
            '',
            '',
            '',
            '',
            '',
            '',
            '',
            cls._number_value(total_quantity),
            '',
            '',
            '',
            cls._number_value(total_material_fee) if has_material_fee else None,
            '',
            cls._number_value(total_heat_fee) if has_heat_fee else None,
            '',
            cls._number_value(total_processing_fee) if has_processing_fee else None,
            cls._number_value(total_amount) if has_total_amount else None,
        ]
        for col, value in enumerate(summary_values, start=1):
            ws.cell(current_row, col, value)
            style(current_row, col, fill=PatternFill('solid', fgColor='FFF2CC'), font=header_font)

        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    @classmethod
    async def append_related_bom_sheet_services(
        cls, db: AsyncSession, workbook_bytes: bytes, source_rows: list[dict]
    ) -> bytes:
        part_ids = sorted({
            int(part_id)
            for part_id in (
                cls._first_value(row, 'partId', 'part_id')
                for row in source_rows
            )
            if part_id is not None
        })
        if not part_ids:
            return workbook_bytes

        rows = await cls._build_related_bom_export_rows(db, part_ids)
        wb = load_workbook(io.BytesIO(workbook_bytes))
        sheet_name = cls._unique_bom_sheet_name(wb, '相关BOM')
        ws = wb.create_sheet(sheet_name)
        cls._write_bom_rows_sheet(ws, rows, title='相关BOM信息')
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    @classmethod
    async def _build_related_bom_export_rows(cls, db: AsyncSession, part_ids: list[int]) -> list[dict]:
        normalized_part_ids = sorted({int(part_id) for part_id in part_ids if part_id is not None})
        if not normalized_part_ids:
            return []
        part_rows = await db.execute(
            select(Part.id, Part.mold_id).where(Part.id.in_(normalized_part_ids), Part.is_deleted == 0)
        )
        mold_ids = sorted({
            int(mold_id)
            for _, mold_id in part_rows.all()
            if mold_id is not None
        })
        related_rows: list[dict] = []
        for mold_id in mold_ids:
            bom_rows = await BomDao.get_bom_list(
                db,
                BomPageQueryModel(page_num=1, page_size=10000, mold_id=mold_id),
                is_page=False,
            )
            requirement_rows = await cls._build_requirement_export_rows(db, mold_id, bom_rows)
            for row in [*bom_rows, *requirement_rows]:
                part_id = cls._first_value(row, 'partId', 'part_id')
                if part_id is not None and int(part_id) in normalized_part_ids:
                    related_rows.append(row)
        return cls._normalize_export_source_rows(related_rows)

    @staticmethod
    def _unique_bom_sheet_name(wb, preferred_name: str) -> str:
        name = preferred_name[:31] or '相关BOM'
        if name not in wb.sheetnames:
            return name
        base = name[:28]
        index = 2
        while f'{base}_{index}' in wb.sheetnames:
            index += 1
        return f'{base}_{index}'[:31]

    @classmethod
    def _write_bom_rows_sheet(cls, ws, rows: list[dict], title: str = '相关BOM信息') -> None:
        ws.title = ws.title or '相关BOM'
        thin = Side(style='thin', color='B7CDE3')
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        title_font = Font(name='Microsoft YaHei', size=18, bold=True)
        header_font = Font(name='Microsoft YaHei', size=10, bold=True)
        normal_font = Font(name='Microsoft YaHei', size=10)
        table_fill = PatternFill('solid', fgColor='EAF5FF')
        summary_fill = PatternFill('solid', fgColor='FFF2CC')

        widths = [6, 18, 14, 12, 10, 10, 10, 10, 10, 12, 12, 12, 14, 12, 34, 12, 12]
        for index, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(index)].width = width

        def style(row: int, col: int, *, font=None, fill=None, align=None) -> None:
            cell = ws.cell(row=row, column=col)
            cell.border = border
            cell.font = font or normal_font
            cell.alignment = align or Alignment(horizontal='center', vertical='center', wrap_text=True)
            if fill:
                cell.fill = fill

        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=17)
        ws.cell(row=1, column=1, value=title)
        for col in range(1, 18):
            style(1, col, font=title_font)

        header_row = 3
        for col, header in enumerate(cls.BOM_EXCEL_HEADERS, start=1):
            ws.cell(header_row, col, header)
            style(header_row, col, fill=table_fill, font=header_font)

        current_row = header_row + 1
        total_quantity = Decimal('0')
        total_material_fee = Decimal('0')
        total_heat_fee = Decimal('0')
        total_processing_fee = Decimal('0')
        total_amount = Decimal('0')
        has_material_fee = False
        has_heat_fee = False
        has_processing_fee = False
        has_total_amount = False
        for index, row in enumerate(rows, start=1):
            length = row.get('length')
            width = row.get('width')
            height = row.get('height')
            if not any(item not in (None, '') for item in (length, width, height)):
                length, width, height = cls._parse_dimension(row.get('specification'))
            quantity = cls._to_decimal(row.get('quantity'))
            material_fee_source = cls._first_value(row, 'materialFee', 'material_fee')
            heat_fee_source = cls._first_value(row, 'heatTreatmentFee', 'heat_treatment_fee')
            processing_fee_source = cls._first_value(row, 'processingFee', 'processing_fee')
            amount_source = cls._first_value(row, 'totalAmount', 'total_amount')
            material_fee = cls._to_decimal(material_fee_source)
            heat_fee = cls._to_decimal(heat_fee_source)
            processing_fee = cls._to_decimal(processing_fee_source)
            amount = cls._to_decimal(amount_source)
            has_material_fee = has_material_fee or material_fee_source not in (None, '')
            has_heat_fee = has_heat_fee or heat_fee_source not in (None, '')
            has_processing_fee = has_processing_fee or processing_fee_source not in (None, '')
            has_total_amount = has_total_amount or amount_source not in (None, '')
            total_quantity += quantity
            total_material_fee += material_fee
            total_heat_fee += heat_fee
            total_processing_fee += processing_fee
            total_amount += amount
            values = [
                index,
                row.get('partName') or row.get('part_name') or row.get('materialName') or row.get('material_name'),
                row.get('partNo') or row.get('part_no') or row.get('materialNo') or row.get('material_no'),
                row.get('materialName') or row.get('material_name'),
                cls._number_value(length),
                cls._number_value(width),
                cls._number_value(height),
                cls._number_value(quantity),
                cls._number_value(row.get('weight')),
                row.get('heatTreatment') or row.get('heat_treatment'),
                cls._number_value(row.get('materialUnitPrice') or row.get('material_unit_price')),
                cls._number_value(material_fee_source),
                cls._number_value(row.get('heatTreatmentUnitPrice') or row.get('heat_treatment_unit_price')),
                cls._number_value(heat_fee_source),
                row.get('processName') or row.get('process_name'),
                cls._number_value(processing_fee_source),
                cls._number_value(amount_source),
            ]
            for col, value in enumerate(values, start=1):
                ws.cell(current_row, col, value)
                align = Alignment(horizontal='center', vertical='center', wrap_text=False) if col == 15 else None
                style(current_row, col, align=align)
            current_row += 1

        summary_values = [
            '', '', '', '', '', '', '',
            cls._number_value(total_quantity),
            '', '', '',
            cls._number_value(total_material_fee) if has_material_fee else None,
            '',
            cls._number_value(total_heat_fee) if has_heat_fee else None,
            '',
            cls._number_value(total_processing_fee) if has_processing_fee else None,
            cls._number_value(total_amount) if has_total_amount else None,
        ]
        for col, value in enumerate(summary_values, start=1):
            ws.cell(current_row, col, value)
            style(current_row, col, fill=summary_fill, font=header_font)

    @classmethod
    def _find_bom_header_row(cls, ws) -> tuple[int, dict[str, int]]:
        for row_index in range(1, min(ws.max_row, 30) + 1):
            headers = {
                str(ws.cell(row_index, col).value or '').strip(): col
                for col in range(1, ws.max_column + 1)
                if str(ws.cell(row_index, col).value or '').strip()
            }
            if {'序号', '名称', '编号', '材质'}.issubset(set(headers)):
                return row_index, headers
        raise ServiceException(message='未找到BOM明细表头，请确认Excel包含“序号、名称、编号、材质”等列')

    @classmethod
    def _excel_cell(cls, ws, row_index: int, headers: dict[str, int], header: str):
        col = headers.get(header)
        if not col:
            return None
        return ws.cell(row_index, col).value

    @classmethod
    def _first_value(cls, row: dict, *keys):
        for key in keys:
            value = row.get(key)
            if value not in (None, ''):
                return value
        return None

    @classmethod
    def _normalize_export_source_rows(cls, rows: list[dict]) -> list[dict]:
        normalized_rows = []
        for row in rows:
            length = cls._first_value(row, 'length')
            width = cls._first_value(row, 'width')
            height = cls._first_value(row, 'height')
            if not any(item not in (None, '') for item in (length, width, height)):
                length, width, height = cls._parse_dimension(cls._first_value(row, 'specification', 'materialSpecification', 'material_specification'))
            normalized_rows.append(
                {
                    **row,
                    'part_name': cls._first_value(row, 'partName', 'part_name', 'boardPartName', 'board_part_name', 'materialName', 'material_name'),
                    'part_no': cls._first_value(row, 'partNo', 'part_no', 'boardPartCode', 'board_part_code', 'materialNo', 'material_no'),
                    'material_name': cls._first_value(row, 'materialName', 'material_name'),
                    'length': length,
                    'width': width,
                    'height': height,
                    'quantity': cls._first_value(row, 'quantity'),
                    'weight': cls._first_value(row, 'weight'),
                    'heat_treatment': cls._first_value(row, 'heatTreatment', 'heat_treatment'),
                    'material_unit_price': cls._first_value(row, 'materialUnitPrice', 'material_unit_price'),
                    'material_fee': cls._first_value(row, 'materialFee', 'material_fee'),
                    'heat_treatment_unit_price': cls._first_value(row, 'heatTreatmentUnitPrice', 'heat_treatment_unit_price'),
                    'heat_treatment_fee': cls._first_value(row, 'heatTreatmentFee', 'heat_treatment_fee'),
                    'process_name': cls._first_value(row, 'processName', 'process_name'),
                    'processing_fee': cls._first_value(row, 'processingFee', 'processing_fee'),
                    'total_amount': cls._first_value(row, 'totalAmount', 'total_amount'),
                }
            )
        return normalized_rows

    @classmethod
    async def _build_requirement_export_rows(cls, db: AsyncSession, mold_id: int, existing_rows: list[dict]) -> list[dict]:
        existing_keys = {
            (
                str(cls._first_value(row, 'partId', 'part_id') or ''),
                str(cls._first_value(row, 'materialId', 'material_id') or ''),
            )
            for row in existing_rows
        }
        requirement_models = await MaterialRequirementService.get_requirement_list_by_mold_id_services(db, mold_id)
        part_ids = [
            int(model.part_id)
            for model in requirement_models
            if getattr(model, 'part_id', None) is not None
        ]
        process_route_map = await cls._build_part_process_route_map(db, part_ids)
        export_rows: list[dict] = []
        seen_keys: set[tuple[str, str, str]] = set()
        for model in requirement_models:
            row = model.model_dump(by_alias=True)
            quantity = cls._to_decimal(cls._first_value(row, 'quantity'))
            if quantity <= 0:
                continue
            part_id = cls._first_value(row, 'partId', 'part_id')
            material_id = cls._first_value(row, 'materialId', 'material_id')
            if (str(part_id or ''), str(material_id or '')) in existing_keys:
                continue
            part_no = cls._first_value(row, 'boardPartCode', 'board_part_code', 'sharedGroupCode', 'shared_group_code')
            part_name = cls._first_value(row, 'boardPartName', 'board_part_name')
            material_name = cls._first_value(row, 'materialName', 'material_name')
            row_key = (str(part_no or ''), str(material_name or ''), str(cls._first_value(row, 'materialSpecification', 'material_specification') or ''))
            if row_key in seen_keys:
                continue
            seen_keys.add(row_key)
            export_rows.append(
                {
                    'part_id': part_id,
                    'material_id': material_id,
                    'part_no': part_no,
                    'part_name': part_name,
                    'material_no': cls._first_value(row, 'materialNo', 'material_no'),
                    'material_name': material_name,
                    'specification': cls._first_value(row, 'materialSpecification', 'material_specification'),
                    'length': cls._first_value(row, 'length'),
                    'width': cls._first_value(row, 'width'),
                    'height': cls._first_value(row, 'height'),
                    'quantity': quantity,
                    'unit': cls._first_value(row, 'unit') or '张',
                    'weight': cls._first_value(row, 'weight'),
                    'process_name': process_route_map.get(int(part_id)) if part_id is not None else None,
                }
            )
        return export_rows

    @classmethod
    async def _build_part_process_route_map(cls, db: AsyncSession, part_ids: list[int]) -> dict[int, str]:
        normalized_part_ids = sorted({int(part_id) for part_id in part_ids if part_id is not None})
        if not normalized_part_ids:
            return {}
        result = await db.execute(
            select(
                Part.id,
                Operation.operation_no,
                Operation.operation_name,
            )
            .select_from(Part)
            .join(Process, cast(Process.id, String) == Part.process_id)
            .join(
                ProcessOperation,
                and_(ProcessOperation.process_id == Process.id, ProcessOperation.is_deleted == 0),
            )
            .join(Operation, and_(Operation.id == ProcessOperation.operation_id, Operation.is_deleted == 0))
            .where(Part.id.in_(normalized_part_ids), Part.is_deleted == 0, Process.is_deleted == 0)
            .order_by(Part.id.asc(), ProcessOperation.sequence.asc(), ProcessOperation.id.asc())
        )
        route_parts: dict[int, list[str]] = {}
        for part_id, operation_no, operation_name in result.all():
            route_value = str(operation_no or operation_name or '').strip()
            if route_value:
                route_parts.setdefault(int(part_id), []).append(route_value)
        route_map = {
            part_id: '-'.join(operation_values)
            for part_id, operation_values in route_parts.items()
        }
        return route_map

    @classmethod
    async def _ensure_import_part(cls, db: AsyncSession, mold, row: dict, user_id: int | None):
        part_no = cls._clean_text(row.get('part_no'))
        part_name = cls._clean_text(row.get('part_name')) or part_no
        if not part_no:
            raise ServiceException(message=f"第{row.get('row_index')}行零件编号不能为空")
        part = await PartDao.get_part_by_mold_and_part_no(db, int(mold.id), part_no)
        if part:
            update_payload = {}
            if part_name and getattr(part, 'part_name', None) != part_name:
                update_payload['part_name'] = part_name
            for key in ('length', 'width', 'height', 'weight', 'process_name', 'material'):
                value = row.get(key)
                if value not in (None, ''):
                    update_payload[key] = value
            if update_payload:
                update_payload.update({'id': part.id, 'updated_by': user_id, 'updated_at': datetime.now()})
                await PartDao.edit_part_dao(db, update_payload)
            return part
        return await PartDao.add_part_dao(
            db,
            PartModel(
                part_no=part_no,
                part_name=part_name or part_no,
                mold_id=int(mold.id),
                mold_no=mold.mold_no,
                material=row.get('material_name'),
                weight=row.get('weight'),
                dimension=row.get('specification'),
                length=row.get('length'),
                width=row.get('width'),
                height=row.get('height'),
                quantity=int(cls._to_decimal(row.get('quantity')) or 1),
                process_name=row.get('process_name'),
                status='pending',
                is_deleted=0,
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )

    @classmethod
    async def _ensure_import_material(cls, db: AsyncSession, mold, part, row: dict, user_id: int | None):
        material_name = cls._clean_text(row.get('material_name'))
        if not material_name:
            raise ServiceException(message=f"第{row.get('row_index')}行材质不能为空")
        specification = cls._clean_text(row.get('specification')) or cls._dimension_text(row)
        result = await db.execute(
            select(Material).where(
                Material.mold_id == int(mold.id),
                Material.part_id == int(part.id),
                Material.material_name == material_name,
                Material.specification == specification,
                Material.is_deleted == 0,
            ).order_by(Material.id.desc())
        )
        material = result.scalars().first()
        if material:
            update_data = {'id': material.id}
            if row.get('material_unit_price') is not None:
                update_data['unit_price'] = row.get('material_unit_price')
            if update_data.keys() != {'id'}:
                update_data['updated_by'] = user_id
                update_data['updated_at'] = datetime.now()
                await MaterialDao.edit(db, update_data)
            return material
        normalized = await MaterialService.prepare_model_for_create(
            db,
            MaterialModel(
                material_name=material_name,
                material_category=MaterialService.MATERIAL_CATEGORY_STEEL,
                material_type=MaterialService.MATERIAL_TYPE_CUSTOM,
                mold_id=int(mold.id),
                part_id=int(part.id),
                specification=specification,
                unit=row.get('unit') or 'PCS',
                unit_price=row.get('material_unit_price'),
                stock_quantity=Decimal('0'),
                safety_stock=Decimal('0'),
                status=MaterialService.STATUS_ACTIVE,
                created_by=user_id,
            ),
        )
        return await MaterialDao.add(db, normalized)

    @classmethod
    def _build_import_rows(cls, content: bytes) -> list[dict]:
        wb = load_workbook(io.BytesIO(content), data_only=True, read_only=True)
        ws = wb.active
        header_row, headers = cls._find_bom_header_row(ws)
        rows = []
        for row_index in range(header_row + 1, ws.max_row + 1):
            part_no = cls._clean_text(cls._excel_cell(ws, row_index, headers, '编号'))
            part_name = cls._clean_text(cls._excel_cell(ws, row_index, headers, '名称'))
            material_name = cls._clean_text(cls._excel_cell(ws, row_index, headers, '材质'))
            if not any([part_no, part_name, material_name]):
                continue
            length = cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '长'))
            width = cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '宽'))
            height = cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '高'))
            specification = cls._dimension_text({'length': length, 'width': width, 'height': height})
            rows.append(
                {
                    'row_index': row_index,
                    'part_name': part_name,
                    'part_no': part_no,
                    'material_name': material_name,
                    'length': length,
                    'width': width,
                    'height': height,
                    'specification': specification,
                    'quantity': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '数量')) or Decimal('1'),
                    'unit': 'PCS',
                    'weight': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '重量')),
                    'heat_treatment': cls._clean_text(cls._excel_cell(ws, row_index, headers, '热处理')),
                    'material_unit_price': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '材料单价')),
                    'material_fee': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '材料费')),
                    'heat_treatment_unit_price': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '热处理单价')),
                    'heat_treatment_fee': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '热处理费')),
                    'process_name': cls._clean_text(cls._excel_cell(ws, row_index, headers, '工艺')),
                    'processing_fee': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '加工费')),
                    'total_amount': cls._to_decimal_or_none(cls._excel_cell(ws, row_index, headers, '总计')),
                }
            )
        return rows

    @classmethod
    async def import_bom_by_mold_services(cls, db: AsyncSession, mold_id: int, content: bytes, user_id: int | None = None) -> dict:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold or int(getattr(mold, 'is_deleted', 0) or 0) == 1:
            raise ServiceException(message='模具不存在')
        import_rows = cls._build_import_rows(content)
        if not import_rows:
            raise ServiceException(message='Excel中没有可导入的BOM明细')

        created_count = 0
        updated_count = 0
        material_ids: set[int] = set()
        for row in import_rows:
            part = await cls._ensure_import_part(db, mold, row, user_id)
            material = await cls._ensure_import_material(db, mold, part, row, user_id)
            material_ids.add(int(material.id))
            existing_bom = await BomDao.get_bom_by_unique_key(db, int(mold.id), int(part.id), int(material.id))
            bom_model = BomModel(
                id=int(existing_bom.id) if existing_bom else None,
                bom_no=material.material_no,
                mold_id=int(mold.id),
                part_id=int(part.id),
                material_id=int(material.id),
                material_no=material.material_no,
                material_name=material.material_name,
                specification=material.specification,
                length=row.get('length'),
                width=row.get('width'),
                height=row.get('height'),
                quantity=row.get('quantity'),
                unit=material.unit or row.get('unit') or 'PCS',
                weight=row.get('weight'),
                heat_treatment=row.get('heat_treatment'),
                material_unit_price=row.get('material_unit_price'),
                material_fee=row.get('material_fee'),
                heat_treatment_unit_price=row.get('heat_treatment_unit_price'),
                heat_treatment_fee=row.get('heat_treatment_fee'),
                process_name=row.get('process_name'),
                processing_fee=row.get('processing_fee'),
                total_amount=row.get('total_amount'),
                is_purchased=0,
                remark=None,
                created_by=user_id,
                updated_by=user_id,
            )
            await cls._validate_and_prepare_bom(db, bom_model, exclude_id=int(existing_bom.id) if existing_bom else None)
            payload = bom_model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
            if existing_bom:
                payload['id'] = int(existing_bom.id)
                payload['updated_at'] = datetime.now()
                await BomDao.edit_bom_dao(db, payload)
                updated_count += 1
            else:
                bom_model.created_at = datetime.now()
                await BomDao.add_bom_dao(db, bom_model)
                created_count += 1

        affected_mold_ids = await cls.sync_bom_shortage_by_material_ids(db, material_ids, updated_by=user_id)
        affected_mold_ids.add(int(mold.id))
        await cls.sync_mold_material_complete_by_mold_ids(db, affected_mold_ids, updated_by=user_id)
        await db.commit()
        return {'total': len(import_rows), 'created': created_count, 'updated': updated_count}

    @classmethod
    async def get_bom_mold_summary_report_services(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict]:
        rows = await BomDao.get_mold_summary_report(db, query_object)
        return cls._decorate_purchase_status(rows)

    @classmethod
    async def get_bom_material_summary_report_services(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict]:
        rows = await BomDao.get_material_summary_report(db, query_object)
        return cls._decorate_purchase_status(rows)

    @classmethod
    async def get_bom_purchase_progress_report_services(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict]:
        rows = await BomDao.get_purchase_progress_report(db, query_object)
        return cls._decorate_purchase_status(rows)

    @classmethod
    async def get_bom_pending_purchase_report_services(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict]:
        rows = await cls.get_bom_purchase_progress_report_services(db, query_object)
        pending_rows = []
        for row in rows:
            pending_purchase_quantity = cls._to_decimal(
                row.get('pendingPurchaseQuantity') or row.get('pending_purchase_quantity')
            )
            if pending_purchase_quantity <= 0:
                continue
            purchase_status = row.get('purchaseStatus')
            if query_object.purchase_status and query_object.purchase_status != purchase_status:
                continue
            row['pendingPurchaseQuantity'] = pending_purchase_quantity
            pending_rows.append(row)
        return pending_rows
