from decimal import Decimal
from typing import Any

from sqlalchemy import and_, case, delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.bom_do import Bom
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.vo.bom_vo import BomModel, BomPageQueryModel, BomReportQueryModel
from utils.common_util import CamelCaseUtil
from utils.page_util import PageUtil


class BomDao:
    """
    物料清单管理模块数据库操作层
    """
    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        statements = [
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS length NUMERIC(14, 3)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS width NUMERIC(14, 3)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS height NUMERIC(14, 3)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS weight NUMERIC(14, 3)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS heat_treatment VARCHAR(100)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS material_unit_price NUMERIC(14, 2)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS material_fee NUMERIC(14, 2)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS heat_treatment_unit_price NUMERIC(14, 2)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS heat_treatment_fee NUMERIC(14, 2)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS process_name VARCHAR(200)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS processing_fee NUMERIC(14, 2)",
            "ALTER TABLE bom ADD COLUMN IF NOT EXISTS total_amount NUMERIC(14, 2)",
        ]
        for statement in statements:
            await db.execute(text(statement))

    @staticmethod
    def _material_name_expr():
        return func.coalesce(func.nullif(Bom.material_name, ''), Material.material_name)

    @staticmethod
    def _specification_expr():
        return func.coalesce(func.nullif(Bom.specification, ''), Material.specification)

    @staticmethod
    def _unit_expr():
        return func.coalesce(func.nullif(Bom.unit, ''), Material.unit)

    @staticmethod
    def _stock_quantity_expr():
        return func.coalesce(Material.stock_quantity, Bom.stock_quantity, 0)

    @staticmethod
    def _allocation_summary_subquery():
        allocation_quantity_expr = func.coalesce(InboundAllocation.allocated_quantity, 0)
        return (
            select(
                InboundAllocation.bom_id.label('bom_id'),
                func.coalesce(func.sum(allocation_quantity_expr), 0).label('assigned_quantity'),
                func.coalesce(
                    func.sum(case((func.coalesce(InboundAllocation.status, 0) == 0, allocation_quantity_expr), else_=0)),
                    0,
                ).label('allocated_available_quantity'),
                func.coalesce(
                    func.sum(case((func.coalesce(InboundAllocation.status, 0) == 1, allocation_quantity_expr), else_=0)),
                    0,
                ).label('issued_quantity'),
                func.coalesce(
                    func.sum(case((func.coalesce(InboundAllocation.status, 0) == 2, allocation_quantity_expr), else_=0)),
                    0,
                ).label('consumed_quantity'),
            )
            .where(InboundAllocation.bom_id.is_not(None))
            .group_by(InboundAllocation.bom_id)
            .subquery()
        )

    @staticmethod
    def _part_reservation_subquery():
        active_reserved_expr = func.greatest(
            0,
            func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
            - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
        )
        return (
            select(
                WorkOrderMaterialReservation.mold_id.label('mold_id'),
                WorkOrderMaterialReservation.part_id.label('part_id'),
                WorkOrderMaterialReservation.material_id.label('material_id'),
                func.coalesce(func.sum(active_reserved_expr), 0).label('reserved_quantity'),
            )
            .where(
                WorkOrderMaterialReservation.is_deleted == 0,
                WorkOrderMaterialReservation.reservation_status == 0,
                WorkOrderMaterialReservation.mold_id.is_not(None),
                WorkOrderMaterialReservation.part_id.is_not(None),
                WorkOrder.is_deleted == 0,
                func.coalesce(WorkOrder.status, -1) != 4,
            )
            .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
            .group_by(
                WorkOrderMaterialReservation.mold_id,
                WorkOrderMaterialReservation.part_id,
                WorkOrderMaterialReservation.material_id,
            )
            .subquery()
        )

    @staticmethod
    def _mold_reservation_subquery():
        active_reserved_expr = func.greatest(
            0,
            func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
            - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
        )
        return (
            select(
                WorkOrderMaterialReservation.mold_id.label('mold_id'),
                WorkOrderMaterialReservation.material_id.label('material_id'),
                func.coalesce(func.sum(active_reserved_expr), 0).label('reserved_quantity'),
            )
            .where(
                WorkOrderMaterialReservation.is_deleted == 0,
                WorkOrderMaterialReservation.reservation_status == 0,
                WorkOrderMaterialReservation.mold_id.is_not(None),
                WorkOrder.is_deleted == 0,
                func.coalesce(WorkOrder.status, -1) != 4,
            )
            .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
            .group_by(WorkOrderMaterialReservation.mold_id, WorkOrderMaterialReservation.material_id)
            .subquery()
        )

    @staticmethod
    def _allocated_quantity_expr():
        return func.coalesce(Bom.allocated_quantity, 0)

    @staticmethod
    def _base_shortage_quantity_expr(quantity_expr, stock_quantity_expr):
        return func.greatest(0, func.coalesce(quantity_expr, 0) - func.coalesce(stock_quantity_expr, 0))

    @classmethod
    def _shortage_quantity_expr(cls, stock_quantity_expr):
        return cls._base_shortage_quantity_expr(Bom.quantity, stock_quantity_expr)

    @classmethod
    def _purchase_request_subquery(cls):
        return (
            select(
                PurchaseRequestDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(PurchaseRequestDetail.quantity), 0).label('requested_quantity'),
            )
            .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
            .where(PurchaseRequestDetail.bom_id.is_not(None))
            .where(PurchaseRequest.status != 4)
            .group_by(PurchaseRequestDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _purchase_order_subquery(cls):
        return (
            select(
                PurchaseOrderDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                func.max(PurchaseOrderDetail.latest_expected_date).label('latest_expected_date'),
            )
            .where(PurchaseOrderDetail.bom_id.is_not(None))
            .group_by(PurchaseOrderDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _material_inbound_subquery(cls):
        inbound_quantity_expr = func.coalesce(MaterialInboundDetail.qualified_quantity, MaterialInboundDetail.inbound_quantity, 0)
        return (
            select(
                MaterialInboundDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(inbound_quantity_expr), 0).label('inbound_quantity'),
            )
            .join(MaterialInbound, MaterialInboundDetail.inbound_id == MaterialInbound.id)
            .where(MaterialInboundDetail.bom_id.is_not(None))
            .where(func.coalesce(MaterialInbound.status, 0) == 1)
            .where(func.coalesce(MaterialInbound.is_deleted, 0) != 1)
            .group_by(MaterialInboundDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _supplier_delivery_subquery(cls):
        return (
            select(
                PurchaseOrderDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.delivery_qty, 0)), 0).label(
                    'supplier_delivery_quantity'
                ),
                func.coalesce(func.sum(func.coalesce(PurchaseSupplierDeliveryDetail.received_qty, 0)), 0).label(
                    'supplier_received_quantity'
                ),
                func.max(PurchaseSupplierDelivery.expected_arrival_time).label('supplier_latest_expected_date'),
            )
            .join(
                PurchaseSupplierDeliveryDetail,
                PurchaseSupplierDeliveryDetail.purchase_order_detail_id == PurchaseOrderDetail.id,
            )
            .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
            .where(PurchaseOrderDetail.bom_id.is_not(None))
            .where(func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1)
            .where(func.coalesce(PurchaseSupplierDelivery.status, '') != 'cancelled')
            .group_by(PurchaseOrderDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _direct_delivery_subquery(cls):
        return (
            select(
                PurchaseOrderDetail.bom_id.label('bom_id'),
                func.coalesce(func.sum(func.coalesce(PurchaseDirectDelivery.delivery_qty, 0)), 0).label(
                    'direct_delivery_quantity'
                ),
                func.coalesce(func.sum(func.coalesce(PurchaseDirectDelivery.company_confirmed_qty, 0)), 0).label(
                    'direct_confirmed_quantity'
                ),
                func.max(PurchaseDirectDelivery.supplier_delivery_time).label('direct_latest_expected_date'),
            )
            .join(PurchaseDirectDelivery, PurchaseDirectDelivery.purchase_order_detail_id == PurchaseOrderDetail.id)
            .where(PurchaseOrderDetail.bom_id.is_not(None))
            .where(func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1)
            .where(func.coalesce(PurchaseDirectDelivery.status, '') != 'cancelled')
            .group_by(PurchaseOrderDetail.bom_id)
            .subquery()
        )

    @classmethod
    def _apply_common_filters(
        cls,
        query,
        query_object: BomPageQueryModel | BomReportQueryModel,
        material_name_expr,
    ):
        material_no = getattr(query_object, 'material_no', None)
        return query.where(
            Bom.bom_no.like(f'%{query_object.bom_no}%') if query_object.bom_no else True,
            Bom.mold_id == query_object.mold_id if query_object.mold_id is not None else True,
            Bom.part_id == query_object.part_id if query_object.part_id is not None else True,
            Material.material_no.like(f'%{material_no}%') if material_no else True,
            material_name_expr.like(f'%{query_object.material_name}%') if query_object.material_name else True,
            Bom.is_deleted == 0,
        )

    @staticmethod
    def _active_mold_join_condition():
        return and_(Bom.mold_id == Mold.id, Mold.is_deleted == 0)

    @staticmethod
    def _active_part_join_condition():
        return and_(Bom.part_id == Part.id, Part.is_deleted == 0)

    @staticmethod
    def _active_material_join_condition():
        return and_(Bom.material_id == Material.id, Material.is_deleted == 0)

    @staticmethod
    def _valid_bom_reference_condition(include_part: bool = False):
        condition = Mold.id.is_not(None)
        if include_part:
            condition = and_(condition, or_(Bom.part_id.is_(None), Part.id.is_not(None)))
        return condition

    @classmethod
    def _build_detail_query(cls, query_object: BomPageQueryModel | BomReportQueryModel | None = None):
        material_name_expr = cls._material_name_expr()
        specification_expr = cls._specification_expr()
        unit_expr = cls._unit_expr()
        total_stock_quantity_expr = cls._stock_quantity_expr()
        allocation_summary_subquery = cls._allocation_summary_subquery()
        part_reservation_subquery = cls._part_reservation_subquery()
        mold_reservation_subquery = cls._mold_reservation_subquery()
        assigned_quantity_expr = func.coalesce(allocation_summary_subquery.c.assigned_quantity, 0)
        allocated_available_quantity_expr = func.coalesce(
            allocation_summary_subquery.c.allocated_available_quantity, 0
        )
        issued_quantity_expr = func.coalesce(allocation_summary_subquery.c.issued_quantity, 0)
        consumed_quantity_expr = func.coalesce(allocation_summary_subquery.c.consumed_quantity, 0)
        reserved_quantity_expr = case(
            (
                Bom.part_id.is_not(None),
                func.coalesce(part_reservation_subquery.c.reserved_quantity, 0),
            ),
            else_=func.coalesce(mold_reservation_subquery.c.reserved_quantity, 0),
        )
        available_quantity_expr = func.greatest(0, allocated_available_quantity_expr - reserved_quantity_expr)
        unassigned_quantity_expr = func.greatest(0, total_stock_quantity_expr - allocated_available_quantity_expr)
        shortage_quantity_expr = cls._shortage_quantity_expr(available_quantity_expr)

        query = (
            select(
                Bom.id,
                Bom.bom_no,
                Bom.mold_id,
                Mold.mold_no.label('mold_no'),
                Mold.mold_name.label('mold_name'),
                Bom.part_id,
                Part.part_no.label('part_no'),
                Part.part_name.label('part_name'),
                Bom.material_id,
                Material.material_no.label('material_no'),
                Material.category.label('material_category'),
                material_name_expr.label('material_name'),
                specification_expr.label('specification'),
                Bom.length,
                Bom.width,
                Bom.height,
                Bom.quantity,
                unit_expr.label('unit'),
                Bom.weight,
                Bom.heat_treatment,
                Bom.material_unit_price,
                Bom.material_fee,
                Bom.heat_treatment_unit_price,
                Bom.heat_treatment_fee,
                Bom.process_name,
                Bom.processing_fee,
                Bom.total_amount,
                total_stock_quantity_expr.label('stock_quantity'),
                total_stock_quantity_expr.label('total_stock_quantity'),
                assigned_quantity_expr.label('assigned_quantity'),
                available_quantity_expr.label('available_quantity'),
                unassigned_quantity_expr.label('unassigned_quantity'),
                reserved_quantity_expr.label('reserved_quantity'),
                issued_quantity_expr.label('issued_quantity'),
                consumed_quantity_expr.label('consumed_quantity'),
                shortage_quantity_expr.label('shortage_quantity'),
                assigned_quantity_expr.label('allocated_quantity'),
                Bom.is_purchased,
                Bom.purchase_id,
                Bom.expected_date,
                Bom.remark,
                Bom.created_at,
                Bom.updated_at,
                Bom.is_deleted,
                Bom.created_by,
                Bom.updated_by,
            )
            .outerjoin(Mold, cls._active_mold_join_condition())
            .outerjoin(Part, cls._active_part_join_condition())
            .outerjoin(Material, cls._active_material_join_condition())
            .outerjoin(allocation_summary_subquery, allocation_summary_subquery.c.bom_id == Bom.id)
            .outerjoin(
                part_reservation_subquery,
                and_(
                    part_reservation_subquery.c.mold_id == Bom.mold_id,
                    part_reservation_subquery.c.part_id == Bom.part_id,
                    part_reservation_subquery.c.material_id == Bom.material_id,
                ),
            )
            .outerjoin(
                mold_reservation_subquery,
                and_(
                    mold_reservation_subquery.c.mold_id == Bom.mold_id,
                    mold_reservation_subquery.c.material_id == Bom.material_id,
                ),
            )
            .where(cls._valid_bom_reference_condition(include_part=True))
        )
        if query_object is not None:
            query = cls._apply_common_filters(query, query_object, material_name_expr)
        return query.order_by(Bom.id.desc()).distinct()

    @staticmethod
    def _normalize_numeric_fields(item: dict[str, Any]) -> dict[str, Any]:
        item['quantity'] = item.get('quantity') if item.get('quantity') is not None else Decimal('0')
        numeric_key_groups = [
            ('stockQuantity', 'stock_quantity'),
            ('totalStockQuantity', 'total_stock_quantity'),
            ('assignedQuantity', 'assigned_quantity'),
            ('availableQuantity', 'available_quantity'),
            ('unassignedQuantity', 'unassigned_quantity'),
            ('reservedQuantity', 'reserved_quantity'),
            ('issuedQuantity', 'issued_quantity'),
            ('consumedQuantity', 'consumed_quantity'),
            ('shortageQuantity', 'shortage_quantity'),
            ('allocatedQuantity', 'allocated_quantity'),
        ]
        for camel_key, snake_key in numeric_key_groups:
            active_key = camel_key if camel_key in item else snake_key if snake_key in item else None
            if active_key:
                item[active_key] = item.get(active_key) if item.get(active_key) is not None else Decimal('0')
        return item

    @staticmethod
    def _finalize_rows(result: PageModel | list[dict[str, Any]]) -> PageModel | list[dict[str, Any]]:
        if isinstance(result, PageModel):
            for item in result.rows:
                BomDao._normalize_numeric_fields(item)
            return result

        if not result:
            return result

        for item in result:
            BomDao._normalize_numeric_fields(item)

        first_item = result[0]
        has_snake_case_keys = any(key in first_item for key in ('stock_quantity', 'shortage_quantity', 'allocated_quantity'))
        return CamelCaseUtil.transform_result(result) if has_snake_case_keys else result

    @classmethod
    async def get_bom_by_id(cls, db: AsyncSession, bom_id: int) -> Bom | None:
        """
        根据BOM id获取BOM实体信息
        """
        await cls.ensure_schema(db)
        return (await db.execute(select(Bom).where(Bom.id == bom_id))).scalars().first()

    @classmethod
    async def get_boms_by_ids(cls, db: AsyncSession, bom_ids: list[int]) -> list[Bom]:
        if not bom_ids:
            return []
        await cls.ensure_schema(db)
        result = await db.execute(select(Bom).where(Bom.id.in_(bom_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_boms_by_material_ids(cls, db: AsyncSession, material_ids: list[int]) -> list[Bom]:
        if not material_ids:
            return []
        await cls.ensure_schema(db)
        result = await db.execute(select(Bom).where(Bom.material_id.in_(material_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_boms_by_part_ids(cls, db: AsyncSession, part_ids: list[int]) -> list[Bom]:
        if not part_ids:
            return []
        await cls.ensure_schema(db)
        result = await db.execute(select(Bom).where(Bom.part_id.in_(part_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_boms_by_mold_ids(cls, db: AsyncSession, mold_ids: list[int]) -> list[Bom]:
        if not mold_ids:
            return []
        await cls.ensure_schema(db)
        result = await db.execute(select(Bom).where(Bom.mold_id.in_(mold_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_common_boms_by_mold_ids(cls, db: AsyncSession, mold_ids: list[int]) -> list[Bom]:
        if not mold_ids:
            return []
        await cls.ensure_schema(db)
        result = await db.execute(
            select(Bom).where(Bom.mold_id.in_(mold_ids), Bom.part_id.is_(None), Bom.is_deleted == 0)
        )
        return result.scalars().all()

    @classmethod
    async def get_bom_detail(cls, db: AsyncSession, bom_id: int) -> dict[str, Any] | None:
        """
        根据BOM id获取BOM详情信息
        """
        await cls.ensure_schema(db)
        query = cls._build_detail_query().where(Bom.id == bom_id)
        result = await db.execute(query)
        row = result.mappings().first()
        if not row:
            return None
        detail = dict(row)
        detail['quantity'] = detail.get('quantity') or Decimal('0')
        detail['stock_quantity'] = detail.get('stock_quantity') or Decimal('0')
        detail['total_stock_quantity'] = detail.get('total_stock_quantity') or Decimal('0')
        detail['assigned_quantity'] = detail.get('assigned_quantity') or Decimal('0')
        detail['available_quantity'] = detail.get('available_quantity') or Decimal('0')
        detail['unassigned_quantity'] = detail.get('unassigned_quantity') or Decimal('0')
        detail['reserved_quantity'] = detail.get('reserved_quantity') or Decimal('0')
        detail['issued_quantity'] = detail.get('issued_quantity') or Decimal('0')
        detail['consumed_quantity'] = detail.get('consumed_quantity') or Decimal('0')
        detail['shortage_quantity'] = detail.get('shortage_quantity') or Decimal('0')
        detail['allocated_quantity'] = detail.get('allocated_quantity') or Decimal('0')
        return CamelCaseUtil.transform_result(detail)

    @classmethod
    async def get_bom_list(
        cls, db: AsyncSession, query_object: BomPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        """
        根据查询参数获取BOM列表信息
        """
        await cls.ensure_schema(db)
        query = cls._build_detail_query(query_object)
        bom_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return cls._finalize_rows(bom_list)

    @classmethod
    async def add_bom_dao(cls, db: AsyncSession, bom: BomModel) -> Bom:
        """
        新增物料清单数据库操作
        """
        await cls.ensure_schema(db)
        exclude_keys = {
            'id',
            'created_at',
            'updated_at',
            'mold_name',
            'mold_no',
            'part_name',
            'part_no',
            'material_no',
            'purchase_status',
            'total_stock_quantity',
            'assigned_quantity',
            'available_quantity',
            'unassigned_quantity',
            'reserved_quantity',
            'issued_quantity',
            'consumed_quantity',
            'allocated_quantity',
        }
        allowed_columns = {column.name for column in Bom.__table__.columns}
        payload = (
            bom.model_dump(exclude=exclude_keys, exclude_none=True)
        )
        payload = {key: value for key, value in payload.items() if key in allowed_columns}
        db_bom = Bom(**payload)
        db.add(db_bom)
        await db.flush()
        return db_bom

    @classmethod
    async def edit_bom_dao(cls, db: AsyncSession, bom: dict) -> None:
        """
        编辑物料清单数据库操作
        """
        await cls.ensure_schema(db)
        exclude_keys = {
            'id',
            'mold_name',
            'mold_no',
            'part_name',
            'part_no',
            'material_no',
            'purchase_status',
            'total_stock_quantity',
            'assigned_quantity',
            'available_quantity',
            'unassigned_quantity',
            'reserved_quantity',
            'issued_quantity',
            'consumed_quantity',
            'shortage_quantity',
            'allocated_quantity',
        }
        allowed_columns = {column.name for column in Bom.__table__.columns}
        filtered_bom = {k: v for k, v in bom.items() if k not in exclude_keys and k in allowed_columns}
        await db.execute(update(Bom).where(Bom.id == bom.get('id')).values(**filtered_bom))

    @classmethod
    async def delete_bom_dao(cls, db: AsyncSession, bom_ids: list[int]) -> None:
        """
        删除物料清单数据库操作
        """
        await cls.ensure_schema(db)
        await db.execute(delete(Bom).where(Bom.id.in_(bom_ids)))

    @classmethod
    async def delete_boms_by_mold_ids_hard(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        if not mold_ids:
            return
        await cls.ensure_schema(db)
        await db.execute(delete(Bom).where(Bom.mold_id.in_(mold_ids)))

    @classmethod
    async def delete_boms_by_part_ids_hard(cls, db: AsyncSession, part_ids: list[int]) -> None:
        if not part_ids:
            return
        await cls.ensure_schema(db)
        await db.execute(delete(Bom).where(Bom.part_id.in_(part_ids)))

    @classmethod
    async def get_bom_shortage_by_mold_id(
        cls, db: AsyncSession, mold_id: int, part_id: int | None = None
    ) -> list[dict[str, Any]]:
        """
        根据模具ID获取BOM缺料信息
        """
        await cls.ensure_schema(db)
        report_query = BomReportQueryModel(mold_id=mold_id, part_id=part_id)
        return await cls.get_purchase_progress_report(db, report_query)

    @classmethod
    async def get_bom_by_unique_key(
        cls, db: AsyncSession, mold_id: int, part_id: int | None, material_id: int, exclude_id: int | None = None
    ) -> Bom | None:
        await cls.ensure_schema(db)
        query = select(Bom).where(
            Bom.mold_id == mold_id,
            Bom.material_id == material_id,
            Bom.part_id == part_id if part_id is not None else Bom.part_id.is_(None),
            Bom.is_deleted == 0,
        )
        if exclude_id is not None:
            query = query.where(Bom.id != exclude_id)
        return (await db.execute(query)).scalars().first()

    @classmethod
    async def has_related_records(cls, db: AsyncSession, bom_ids: list[int]) -> bool:
        if not bom_ids:
            return False
        await cls.ensure_schema(db)

        statements = (
            select(func.count()).select_from(PurchaseRequestDetail).where(PurchaseRequestDetail.bom_id.in_(bom_ids)),
            select(func.count()).select_from(PurchaseOrderDetail).where(PurchaseOrderDetail.bom_id.in_(bom_ids)),
            select(func.count()).select_from(MaterialInboundDetail).where(MaterialInboundDetail.bom_id.in_(bom_ids)),
            select(func.count()).select_from(InboundAllocation).where(InboundAllocation.bom_id.in_(bom_ids)),
        )
        for statement in statements:
            if (await db.scalar(statement) or 0) > 0:
                return True
        return False

    @classmethod
    async def get_mold_summary_report(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict[str, Any]]:
        await cls.ensure_schema(db)
        detail_subquery = cls._build_detail_query(query_object).subquery()
        quantity_sum_expr = func.coalesce(func.sum(detail_subquery.c.quantity), 0)
        total_stock_quantity_expr = func.max(func.coalesce(detail_subquery.c.total_stock_quantity, 0))
        assigned_quantity_expr = func.coalesce(func.sum(detail_subquery.c.assigned_quantity), 0)
        available_quantity_expr = func.coalesce(func.sum(detail_subquery.c.available_quantity), 0)
        reserved_quantity_expr = func.coalesce(func.sum(detail_subquery.c.reserved_quantity), 0)
        unassigned_quantity_expr = func.greatest(0, total_stock_quantity_expr - available_quantity_expr - reserved_quantity_expr)
        shortage_quantity_expr = func.coalesce(func.sum(detail_subquery.c.shortage_quantity), 0)

        query = (
            select(
                detail_subquery.c.mold_id,
                detail_subquery.c.mold_name,
                detail_subquery.c.material_id,
                func.max(detail_subquery.c.material_no).label('material_no'),
                func.max(detail_subquery.c.material_category).label('material_category'),
                detail_subquery.c.material_name,
                detail_subquery.c.specification,
                detail_subquery.c.unit,
                func.count(detail_subquery.c.id).label('bom_count'),
                quantity_sum_expr.label('total_quantity'),
                total_stock_quantity_expr.label('stock_quantity'),
                total_stock_quantity_expr.label('total_stock_quantity'),
                assigned_quantity_expr.label('assigned_quantity'),
                available_quantity_expr.label('available_quantity'),
                unassigned_quantity_expr.label('unassigned_quantity'),
                reserved_quantity_expr.label('reserved_quantity'),
                shortage_quantity_expr.label('shortage_quantity'),
                assigned_quantity_expr.label('allocated_quantity'),
                func.max(detail_subquery.c.is_purchased).label('is_purchased'),
                func.max(detail_subquery.c.expected_date).label('expected_date'),
            )
            .select_from(detail_subquery)
        )
        query = query.group_by(
            detail_subquery.c.mold_id,
            detail_subquery.c.mold_name,
            detail_subquery.c.material_id,
            detail_subquery.c.material_name,
            detail_subquery.c.specification,
            detail_subquery.c.unit,
        ).order_by(detail_subquery.c.mold_name.asc(), detail_subquery.c.material_name.asc())

        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return cls._finalize_rows(rows)

    @classmethod
    async def get_material_summary_report(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict[str, Any]]:
        await cls.ensure_schema(db)
        detail_subquery = cls._build_detail_query(query_object).subquery()
        quantity_sum_expr = func.coalesce(func.sum(detail_subquery.c.quantity), 0)
        total_stock_quantity_expr = func.max(func.coalesce(detail_subquery.c.total_stock_quantity, 0))
        assigned_quantity_expr = func.coalesce(func.sum(detail_subquery.c.assigned_quantity), 0)
        available_quantity_expr = func.coalesce(func.sum(detail_subquery.c.available_quantity), 0)
        reserved_quantity_expr = func.coalesce(func.sum(detail_subquery.c.reserved_quantity), 0)
        unassigned_quantity_expr = func.greatest(0, total_stock_quantity_expr - available_quantity_expr - reserved_quantity_expr)
        shortage_quantity_expr = func.coalesce(func.sum(detail_subquery.c.shortage_quantity), 0)

        query = (
            select(
                func.max(detail_subquery.c.material_id).label('material_id'),
                func.max(detail_subquery.c.material_no).label('material_no'),
                func.max(detail_subquery.c.material_category).label('material_category'),
                detail_subquery.c.material_name,
                detail_subquery.c.specification,
                detail_subquery.c.unit,
                func.count(detail_subquery.c.id).label('bom_count'),
                func.count(func.distinct(detail_subquery.c.mold_id)).label('mold_count'),
                quantity_sum_expr.label('total_quantity'),
                total_stock_quantity_expr.label('stock_quantity'),
                total_stock_quantity_expr.label('total_stock_quantity'),
                assigned_quantity_expr.label('assigned_quantity'),
                available_quantity_expr.label('available_quantity'),
                unassigned_quantity_expr.label('unassigned_quantity'),
                reserved_quantity_expr.label('reserved_quantity'),
                shortage_quantity_expr.label('shortage_quantity'),
                assigned_quantity_expr.label('allocated_quantity'),
                func.max(detail_subquery.c.is_purchased).label('is_purchased'),
                func.max(detail_subquery.c.expected_date).label('expected_date'),
            )
            .select_from(detail_subquery)
        )
        query = query.group_by(
            detail_subquery.c.material_name,
            detail_subquery.c.specification,
            detail_subquery.c.unit,
        ).order_by(detail_subquery.c.material_name.asc())

        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return cls._finalize_rows(rows)

    @classmethod
    async def get_purchase_progress_report(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict[str, Any]]:
        await cls.ensure_schema(db)
        request_subquery = cls._purchase_request_subquery()
        order_subquery = cls._purchase_order_subquery()
        inbound_subquery = cls._material_inbound_subquery()
        supplier_delivery_subquery = cls._supplier_delivery_subquery()
        direct_delivery_subquery = cls._direct_delivery_subquery()
        material_name_expr = cls._material_name_expr()
        specification_expr = cls._specification_expr()
        unit_expr = cls._unit_expr()
        total_stock_quantity_expr = cls._stock_quantity_expr()
        allocation_summary_subquery = cls._allocation_summary_subquery()
        part_reservation_subquery = cls._part_reservation_subquery()
        mold_reservation_subquery = cls._mold_reservation_subquery()
        assigned_quantity_expr = func.coalesce(allocation_summary_subquery.c.assigned_quantity, 0)
        allocated_available_quantity_expr = func.coalesce(
            allocation_summary_subquery.c.allocated_available_quantity, 0
        )
        reserved_quantity_expr = case(
            (
                Bom.part_id.is_not(None),
                func.coalesce(part_reservation_subquery.c.reserved_quantity, 0),
            ),
            else_=func.coalesce(mold_reservation_subquery.c.reserved_quantity, 0),
        )
        available_quantity_expr = func.greatest(0, allocated_available_quantity_expr - reserved_quantity_expr)
        unassigned_quantity_expr = func.greatest(0, total_stock_quantity_expr - allocated_available_quantity_expr)
        shortage_quantity_expr = cls._shortage_quantity_expr(available_quantity_expr)
        supplier_in_transit_expr = func.greatest(
            0,
            func.coalesce(supplier_delivery_subquery.c.supplier_delivery_quantity, 0)
            - func.coalesce(supplier_delivery_subquery.c.supplier_received_quantity, 0),
        )
        direct_in_transit_expr = func.greatest(
            0,
            func.coalesce(direct_delivery_subquery.c.direct_delivery_quantity, 0)
            - func.coalesce(direct_delivery_subquery.c.direct_confirmed_quantity, 0),
        )
        supplier_expected_expr = case(
            (
                supplier_in_transit_expr > 0,
                supplier_delivery_subquery.c.supplier_latest_expected_date,
            ),
            else_=None,
        )
        direct_expected_expr = case(
            (
                direct_in_transit_expr > 0,
                direct_delivery_subquery.c.direct_latest_expected_date,
            ),
            else_=None,
        )
        latest_expected_expr = func.coalesce(
            func.greatest(supplier_expected_expr, direct_expected_expr),
            supplier_expected_expr,
            direct_expected_expr,
            order_subquery.c.latest_expected_date,
            Bom.expected_date,
        )

        query = (
            select(
                Bom.id.label('bom_id'),
                Bom.id.label('id'),
                Bom.bom_no,
                Bom.mold_id,
                Mold.mold_name.label('mold_name'),
                Bom.part_id,
                Part.part_no.label('part_no'),
                Part.part_name.label('part_name'),
                Bom.material_id,
                Material.material_no.label('material_no'),
                material_name_expr.label('material_name'),
                specification_expr.label('specification'),
                unit_expr.label('unit'),
                Bom.quantity.label('required_quantity'),
                total_stock_quantity_expr.label('stock_quantity'),
                total_stock_quantity_expr.label('total_stock_quantity'),
                assigned_quantity_expr.label('assigned_quantity'),
                available_quantity_expr.label('available_quantity'),
                unassigned_quantity_expr.label('unassigned_quantity'),
                reserved_quantity_expr.label('reserved_quantity'),
                shortage_quantity_expr.label('shortage_quantity'),
                assigned_quantity_expr.label('allocated_quantity'),
                func.coalesce(request_subquery.c.requested_quantity, 0).label('requested_quantity'),
                func.coalesce(order_subquery.c.ordered_quantity, 0).label('ordered_quantity'),
                latest_expected_expr.label('latest_expected_date'),
                func.coalesce(inbound_subquery.c.inbound_quantity, 0).label('inbound_quantity'),
                func.coalesce(supplier_delivery_subquery.c.supplier_delivery_quantity, 0).label(
                    'supplier_delivery_quantity'
                ),
                func.coalesce(supplier_delivery_subquery.c.supplier_received_quantity, 0).label(
                    'supplier_received_quantity'
                ),
                func.coalesce(direct_delivery_subquery.c.direct_delivery_quantity, 0).label('direct_delivery_quantity'),
                func.coalesce(direct_delivery_subquery.c.direct_confirmed_quantity, 0).label(
                    'direct_confirmed_quantity'
                ),
                Bom.is_purchased,
                Bom.expected_date,
            )
            .outerjoin(Mold, cls._active_mold_join_condition())
            .outerjoin(Part, cls._active_part_join_condition())
            .outerjoin(Material, cls._active_material_join_condition())
            .outerjoin(allocation_summary_subquery, allocation_summary_subquery.c.bom_id == Bom.id)
            .outerjoin(
                part_reservation_subquery,
                and_(
                    part_reservation_subquery.c.mold_id == Bom.mold_id,
                    part_reservation_subquery.c.part_id == Bom.part_id,
                    part_reservation_subquery.c.material_id == Bom.material_id,
                ),
            )
            .outerjoin(
                mold_reservation_subquery,
                and_(
                    mold_reservation_subquery.c.mold_id == Bom.mold_id,
                    mold_reservation_subquery.c.material_id == Bom.material_id,
                ),
            )
            .outerjoin(request_subquery, request_subquery.c.bom_id == Bom.id)
            .outerjoin(order_subquery, order_subquery.c.bom_id == Bom.id)
            .outerjoin(inbound_subquery, inbound_subquery.c.bom_id == Bom.id)
            .outerjoin(supplier_delivery_subquery, supplier_delivery_subquery.c.bom_id == Bom.id)
            .outerjoin(direct_delivery_subquery, direct_delivery_subquery.c.bom_id == Bom.id)
            .where(cls._valid_bom_reference_condition(include_part=True))
        )
        query = cls._apply_common_filters(query, query_object, material_name_expr).order_by(Bom.id.desc())
        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return cls._finalize_rows(rows)
