from datetime import datetime
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_requirement_dao import MaterialRequirementDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.vo.bom_vo import BomModel, BomPageQueryModel, BomReportQueryModel, DeleteBomModel
from module_admin.entity.vo.material_vo import MaterialModel
from module_admin.service.material_requirement_service import MaterialRequirementService
from module_admin.service.material_service import MaterialService


class BomService:
    """
    物料清单管理模块服务层
    """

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
