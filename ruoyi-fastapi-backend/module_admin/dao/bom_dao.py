from decimal import Decimal
from typing import Any

from sqlalchemy import and_, case, delete, func, or_, select, update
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
from module_admin.entity.vo.bom_vo import BomModel, BomPageQueryModel, BomReportQueryModel
from utils.common_util import CamelCaseUtil
from utils.page_util import PageUtil


class BomDao:
    """
    物料清单管理模块数据库操作层
    """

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
        stock_quantity_expr = cls._stock_quantity_expr()
        allocated_quantity_expr = cls._allocated_quantity_expr()
        shortage_quantity_expr = cls._shortage_quantity_expr(stock_quantity_expr)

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
                material_name_expr.label('material_name'),
                specification_expr.label('specification'),
                Bom.quantity,
                unit_expr.label('unit'),
                stock_quantity_expr.label('stock_quantity'),
                shortage_quantity_expr.label('shortage_quantity'),
                allocated_quantity_expr.label('allocated_quantity'),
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
            .where(cls._valid_bom_reference_condition(include_part=True))
        )
        if query_object is not None:
            query = cls._apply_common_filters(query, query_object, material_name_expr)
        return query.order_by(Bom.id.desc()).distinct()

    @staticmethod
    def _normalize_numeric_fields(item: dict[str, Any]) -> dict[str, Any]:
        item['quantity'] = item.get('quantity') if item.get('quantity') is not None else Decimal('0')

        stock_key = 'stockQuantity' if 'stockQuantity' in item else 'stock_quantity'
        shortage_key = 'shortageQuantity' if 'shortageQuantity' in item else 'shortage_quantity'
        allocated_key = 'allocatedQuantity' if 'allocatedQuantity' in item else 'allocated_quantity'

        item[stock_key] = item.get(stock_key) if item.get(stock_key) is not None else Decimal('0')
        item[shortage_key] = item.get(shortage_key) if item.get(shortage_key) is not None else Decimal('0')
        item[allocated_key] = item.get(allocated_key) if item.get(allocated_key) is not None else Decimal('0')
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
        return (await db.execute(select(Bom).where(Bom.id == bom_id))).scalars().first()

    @classmethod
    async def get_boms_by_ids(cls, db: AsyncSession, bom_ids: list[int]) -> list[Bom]:
        if not bom_ids:
            return []
        result = await db.execute(select(Bom).where(Bom.id.in_(bom_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_boms_by_material_ids(cls, db: AsyncSession, material_ids: list[int]) -> list[Bom]:
        if not material_ids:
            return []
        result = await db.execute(select(Bom).where(Bom.material_id.in_(material_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_boms_by_part_ids(cls, db: AsyncSession, part_ids: list[int]) -> list[Bom]:
        if not part_ids:
            return []
        result = await db.execute(select(Bom).where(Bom.part_id.in_(part_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_boms_by_mold_ids(cls, db: AsyncSession, mold_ids: list[int]) -> list[Bom]:
        if not mold_ids:
            return []
        result = await db.execute(select(Bom).where(Bom.mold_id.in_(mold_ids), Bom.is_deleted == 0))
        return result.scalars().all()

    @classmethod
    async def get_common_boms_by_mold_ids(cls, db: AsyncSession, mold_ids: list[int]) -> list[Bom]:
        if not mold_ids:
            return []
        result = await db.execute(
            select(Bom).where(Bom.mold_id.in_(mold_ids), Bom.part_id.is_(None), Bom.is_deleted == 0)
        )
        return result.scalars().all()

    @classmethod
    async def get_bom_detail(cls, db: AsyncSession, bom_id: int) -> dict[str, Any] | None:
        """
        根据BOM id获取BOM详情信息
        """
        query = cls._build_detail_query().where(Bom.id == bom_id)
        result = await db.execute(query)
        row = result.mappings().first()
        if not row:
            return None
        detail = dict(row)
        detail['quantity'] = detail.get('quantity') or Decimal('0')
        detail['stock_quantity'] = detail.get('stock_quantity') or Decimal('0')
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
        db_bom = Bom(
            **bom.model_dump(
                exclude={
                    'id',
                    'created_at',
                    'updated_at',
                    'mold_name',
                    'part_name',
                    'material_no',
                    'purchase_status',
                    'shortage_quantity',
                    'allocated_quantity',
                },
                exclude_none=True,
            )
        )
        db.add(db_bom)
        await db.flush()
        return db_bom

    @classmethod
    async def edit_bom_dao(cls, db: AsyncSession, bom: dict) -> None:
        """
        编辑物料清单数据库操作
        """
        exclude_keys = {
            'id',
            'mold_name',
            'part_name',
            'material_no',
            'purchase_status',
            'shortage_quantity',
            'allocated_quantity',
        }
        filtered_bom = {k: v for k, v in bom.items() if k not in exclude_keys}
        await db.execute(update(Bom).where(Bom.id == bom.get('id')).values(**filtered_bom))

    @classmethod
    async def delete_bom_dao(cls, db: AsyncSession, bom_ids: list[int]) -> None:
        """
        删除物料清单数据库操作
        """
        await db.execute(delete(Bom).where(Bom.id.in_(bom_ids)))

    @classmethod
    async def delete_boms_by_mold_ids_hard(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        if not mold_ids:
            return
        await db.execute(delete(Bom).where(Bom.mold_id.in_(mold_ids)))

    @classmethod
    async def delete_boms_by_part_ids_hard(cls, db: AsyncSession, part_ids: list[int]) -> None:
        if not part_ids:
            return
        await db.execute(delete(Bom).where(Bom.part_id.in_(part_ids)))

    @classmethod
    async def get_bom_shortage_by_mold_id(
        cls, db: AsyncSession, mold_id: int, part_id: int | None = None
    ) -> list[dict[str, Any]]:
        """
        根据模具ID获取BOM缺料信息
        """
        report_query = BomReportQueryModel(mold_id=mold_id, part_id=part_id)
        return await cls.get_purchase_progress_report(db, report_query)

    @classmethod
    async def get_bom_by_unique_key(
        cls, db: AsyncSession, mold_id: int, part_id: int | None, material_id: int, exclude_id: int | None = None
    ) -> Bom | None:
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
        material_name_expr = cls._material_name_expr()
        specification_expr = cls._specification_expr()
        unit_expr = cls._unit_expr()
        stock_quantity_expr = cls._stock_quantity_expr()
        allocated_quantity_expr = cls._allocated_quantity_expr()
        quantity_sum_expr = func.coalesce(func.sum(Bom.quantity), 0)
        shortage_quantity_expr = cls._base_shortage_quantity_expr(quantity_sum_expr, stock_quantity_expr)

        query = (
            select(
                Bom.mold_id,
                Mold.mold_name.label('mold_name'),
                Bom.material_id,
                Material.material_no.label('material_no'),
                Material.category.label('material_category'),
                material_name_expr.label('material_name'),
                specification_expr.label('specification'),
                unit_expr.label('unit'),
                func.count(Bom.id).label('bom_count'),
                quantity_sum_expr.label('total_quantity'),
                stock_quantity_expr.label('stock_quantity'),
                shortage_quantity_expr.label('shortage_quantity'),
                func.coalesce(func.sum(allocated_quantity_expr), 0).label('allocated_quantity'),
                func.max(Bom.is_purchased).label('is_purchased'),
                func.max(Bom.expected_date).label('expected_date'),
            )
            .outerjoin(Mold, cls._active_mold_join_condition())
            .outerjoin(Material, cls._active_material_join_condition())
            .where(cls._valid_bom_reference_condition())
        )
        query = cls._apply_common_filters(query, query_object, material_name_expr)
        query = query.group_by(
            Bom.mold_id,
            Mold.mold_name,
            Bom.material_id,
            Material.material_no,
            Material.category,
            material_name_expr,
            specification_expr,
            unit_expr,
            stock_quantity_expr,
        ).order_by(Mold.mold_name.asc(), material_name_expr.asc())

        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return cls._finalize_rows(rows)

    @classmethod
    async def get_material_summary_report(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict[str, Any]]:
        material_name_expr = cls._material_name_expr()
        specification_expr = cls._specification_expr()
        unit_expr = cls._unit_expr()
        stock_quantity_expr = cls._stock_quantity_expr()
        allocated_quantity_expr = cls._allocated_quantity_expr()
        quantity_sum_expr = func.coalesce(func.sum(Bom.quantity), 0)
        shortage_quantity_expr = cls._base_shortage_quantity_expr(quantity_sum_expr, stock_quantity_expr)

        query = (
            select(
                func.max(Bom.material_id).label('material_id'),
                func.max(Material.material_no).label('material_no'),
                func.max(Material.category).label('material_category'),
                material_name_expr.label('material_name'),
                specification_expr.label('specification'),
                unit_expr.label('unit'),
                func.count(Bom.id).label('bom_count'),
                func.count(func.distinct(Bom.mold_id)).label('mold_count'),
                quantity_sum_expr.label('total_quantity'),
                func.max(stock_quantity_expr).label('stock_quantity'),
                cls._base_shortage_quantity_expr(quantity_sum_expr, func.max(stock_quantity_expr)).label('shortage_quantity'),
                func.coalesce(func.sum(allocated_quantity_expr), 0).label('allocated_quantity'),
                func.max(Bom.is_purchased).label('is_purchased'),
                func.max(Bom.expected_date).label('expected_date'),
            )
            .outerjoin(Mold, cls._active_mold_join_condition())
            .outerjoin(Material, cls._active_material_join_condition())
            .where(cls._valid_bom_reference_condition())
        )
        query = cls._apply_common_filters(query, query_object, material_name_expr)
        query = query.group_by(
            material_name_expr,
            specification_expr,
            unit_expr,
        ).order_by(material_name_expr.asc())

        result = await db.execute(query)
        rows = [dict(row) for row in result.mappings().all()]
        return cls._finalize_rows(rows)

    @classmethod
    async def get_purchase_progress_report(
        cls, db: AsyncSession, query_object: BomReportQueryModel
    ) -> list[dict[str, Any]]:
        request_subquery = cls._purchase_request_subquery()
        order_subquery = cls._purchase_order_subquery()
        inbound_subquery = cls._material_inbound_subquery()
        supplier_delivery_subquery = cls._supplier_delivery_subquery()
        direct_delivery_subquery = cls._direct_delivery_subquery()
        material_name_expr = cls._material_name_expr()
        specification_expr = cls._specification_expr()
        unit_expr = cls._unit_expr()
        stock_quantity_expr = cls._stock_quantity_expr()
        shortage_quantity_expr = cls._shortage_quantity_expr(stock_quantity_expr)
        allocated_quantity_expr = cls._allocated_quantity_expr()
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
                stock_quantity_expr.label('stock_quantity'),
                shortage_quantity_expr.label('shortage_quantity'),
                allocated_quantity_expr.label('allocated_quantity'),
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
