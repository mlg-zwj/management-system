from datetime import datetime
import inspect
import re
from types import SimpleNamespace

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.delivery_change_do import DeliveryChange
from module_admin.entity.do.design_change_do import DesignChange
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.procure_price_do import (
    ProcureHardwarePrice,
    ProcureSteelLongFeeRule,
    ProcureSteelPrice,
    ProcureSteelPriceSupplier,
)
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryException,
)
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionAutoRouteResultModel,
    PurchaseDecisionSplitSubmitResultModel,
    PurchaseDecisionSubmitGroupModel,
)
from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchGroupAssignmentModel,
    PurchaseWorkbenchHistoryItemModel,
    PurchaseWorkbenchMetricModel,
    PurchaseWorkbenchNodeHistoryModel,
    PurchaseWorkbenchOverviewNodeModel,
    PurchaseWorkbenchOverviewRowModel,
    PurchaseWorkbenchSplitDetailItemModel,
    PurchaseWorkbenchSplitDetailModel,
    PurchaseWorkbenchSplitGroupModel,
    PurchaseWorkbenchSplitRowModel,
    PurchaseWorkbenchSummaryModel,
    PurchaseWorkbenchTodoItemModel,
)
from module_admin.service.purchase_order_service import PurchaseOrderService
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService


class PurchaseWorkbenchService:
    """Purchase workbench summary service."""

    ACTIVE_REQUEST_STATUSES = (1, 2)
    OPEN_DESIGN_CHANGE_STATUSES = (1, 2, 3, 4)
    OPEN_DELIVERY_CHANGE_STATUSES = ('draft', 'pending', 'approved', 'processing')
    SUPPLEMENT_REQUEST_TYPES = (2,)
    SUPPLEMENT_REQUEST_STATUSES = (0, 1, 2)
    OVERVIEW_NODE_TITLES = {
        'request': '采购申请',
        'split': '拆单分组',
        'decision': '采购决策',
        'pricing': '定价确认',
        'order': '采购订单',
        'delivery': '发货执行',
        'arrival': '到货确认',
        'inbound': '入库确认',
        'exception': '异常处理',
    }

    @staticmethod
    def _to_number(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @classmethod
    def _resolve_steel_length(cls, *, length, specification: str | None) -> float | None:
        if length is not None and length != '':
            return cls._to_number(length)
        normalized_specification = cls._clean_text(specification)
        if not normalized_specification:
            return None
        dimensions = re.findall(r'\d+(?:\.\d+)?', normalized_specification)
        if not dimensions:
            return None
        return max(cls._to_number(item) for item in dimensions)

    @classmethod
    def _has_split_supplier(cls, row: dict) -> bool:
        supplier_id = row.get('supplier_id')
        try:
            return supplier_id is not None and int(supplier_id) > 0
        except (TypeError, ValueError):
            return False

    @classmethod
    def _is_split_candidate(cls, row: dict) -> bool:
        return cls._to_number(row.get('remaining_quantity')) > 0

    @classmethod
    def _is_request_split_allowed(cls, row: dict) -> bool:
        if 'request_status' not in row:
            return True
        try:
            return int(row.get('request_status') or -1) in cls.ACTIVE_REQUEST_STATUSES
        except (TypeError, ValueError):
            return False

    @classmethod
    def _filter_split_allowed_rows(cls, rows: list[dict]) -> list[dict]:
        return [row for row in rows if cls._is_request_split_allowed(row)]

    @classmethod
    async def _load_request_detail_rows(cls, db: AsyncSession, *, include_all_statuses: bool = False) -> list[dict]:
        conditions = [PurchaseRequest.is_deleted == 0]
        if not include_all_statuses:
            conditions.append(PurchaseRequest.status.in_(cls.ACTIVE_REQUEST_STATUSES))
        rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.id.label('detail_id'),
                    PurchaseRequestDetail.request_id.label('request_id'),
                    PurchaseRequest.request_no.label('request_no'),
                    PurchaseRequest.expected_date.label('expected_date'),
                    PurchaseRequest.status.label('request_status'),
                    PurchaseRequest.approval_time.label('approval_time'),
                    PurchaseRequest.remark.label('request_remark'),
                    PurchaseRequestDetail.material_no.label('material_no'),
                    PurchaseRequestDetail.material_name.label('material_name'),
                    PurchaseRequestDetail.specification.label('specification'),
                    PurchaseRequestDetail.material_mark.label('material_mark'),
                    PurchaseRequestDetail.brand.label('brand'),
                    PurchaseRequestDetail.length.label('length'),
                    PurchaseRequestDetail.quantity.label('quantity'),
                    PurchaseRequestDetail.weight.label('weight'),
                    PurchaseRequestDetail.unit_price.label('unit_price'),
                    PurchaseRequestDetail.total_price.label('total_price'),
                    PurchaseRequestDetail.supplier_id.label('supplier_id'),
                    PurchaseRequestDetail.supplier_name.label('supplier_name'),
                    PurchaseRequestDetail.supplier_confirmed_flag.label('supplier_confirmed_flag'),
                    PurchaseRequestDetail.final_price_source.label('final_price_source'),
                    PurchaseRequestDetail.material_category.label('material_category'),
                    PurchaseRequestDetail.procurement_strategy.label('procurement_strategy'),
                    PurchaseRequestDetail.mold_id.label('mold_id'),
                    PurchaseRequestDetail.mold_no.label('mold_no'),
                    PurchaseRequestDetail.part_name.label('part_name'),
                    PurchaseRequestDetail.remark.label('detail_remark'),
                )
                .select_from(PurchaseRequestDetail)
                .join(PurchaseRequest, PurchaseRequest.id == PurchaseRequestDetail.request_id)
                .where(*conditions)
                .order_by(PurchaseRequest.expected_date.asc().nullslast(), PurchaseRequestDetail.id.asc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_order_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseOrder.id.label('order_id'),
                    PurchaseOrder.order_no.label('order_no'),
                    PurchaseOrder.status.label('status'),
                    PurchaseOrder.supplier_confirm_status.label('supplier_confirm_status'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                    PurchaseOrder.project_no.label('project_no'),
                    PurchaseOrder.contract_no.label('contract_no'),
                    PurchaseOrder.created_at.label('created_at'),
                    PurchaseOrder.expected_date.label('expected_date'),
                )
                .where(
                    PurchaseOrder.is_deleted == 0,
                    PurchaseOrder.mold_id.is_not(None),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_delivery_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('delivery_id'),
                    PurchaseSupplierDelivery.delivery_no.label('delivery_no'),
                    PurchaseSupplierDelivery.status.label('status'),
                    PurchaseSupplierDelivery.purchase_order_id.label('purchase_order_id'),
                    PurchaseSupplierDelivery.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDelivery.created_at.label('created_at'),
                    PurchaseSupplierDelivery.delivery_time.label('delivery_time'),
                    PurchaseSupplierDelivery.expected_arrival_time.label('expected_arrival_time'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                )
                .select_from(PurchaseSupplierDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
                .where(
                    PurchaseSupplierDelivery.is_deleted == 0,
                    PurchaseOrder.is_deleted == 0,
                    PurchaseOrder.mold_id.is_not(None),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_inbound_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    MaterialInbound.id.label('inbound_id'),
                    MaterialInbound.inbound_no.label('inbound_no'),
                    MaterialInbound.status.label('status'),
                    MaterialInbound.created_at.label('created_at'),
                    MaterialInbound.inbound_date.label('inbound_date'),
                    MaterialInbound.order_no.label('order_no'),
                    MaterialInboundDetail.mold_id.label('mold_id'),
                    MaterialInboundDetail.mold_no.label('mold_no'),
                )
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(MaterialInboundDetail.mold_id.is_not(None))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_exception_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryException.id.label('exception_id'),
                    PurchaseSupplierDeliveryException.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDeliveryException.process_status.label('process_status'),
                    PurchaseSupplierDeliveryException.created_at.label('created_at'),
                    PurchaseSupplierDeliveryException.material_name.label('material_name'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                )
                .select_from(PurchaseSupplierDeliveryException)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDeliveryException.purchase_order_id)
                .where(PurchaseOrder.mold_id.is_not(None))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_mold_overview_rows(cls, db: AsyncSession, mold_ids: list[int]) -> list[dict]:
        normalized_ids = [int(item) for item in mold_ids if item is not None]
        if not normalized_ids:
            return []
        rows = (
            await db.execute(
                select(
                    Mold.id.label('mold_id'),
                    Mold.mold_no.label('mold_no'),
                    Mold.project_no.label('project_no'),
                )
                .where(
                    Mold.is_deleted == 0,
                    Mold.id.in_(normalized_ids),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_ordered_quantity_map(cls, db: AsyncSession, request_detail_ids: list[int]) -> dict[int, float]:
        normalized_ids = [int(item) for item in request_detail_ids if item is not None]
        if not normalized_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.request_detail_id.label('request_detail_id'),
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                )
                .where(PurchaseOrderDetail.request_detail_id.in_(normalized_ids))
                .group_by(PurchaseOrderDetail.request_detail_id)
            )
        ).mappings().all()
        return {
            int(row.get('request_detail_id')): cls._to_number(row.get('ordered_quantity'))
            for row in rows
            if row.get('request_detail_id') is not None
        }

    @classmethod
    def _decorate_request_rows(cls, detail_rows: list[dict], ordered_quantity_map: dict[int, float]) -> list[dict]:
        decorated_rows: list[dict] = []
        for row in detail_rows:
            detail_id = int(row.get('detail_id') or 0)
            quantity = cls._to_number(row.get('quantity'))
            ordered_quantity = ordered_quantity_map.get(detail_id, 0.0)
            remaining_quantity = round(max(quantity - ordered_quantity, 0), 3)
            decorated_rows.append(
                {
                    **row,
                    'quantity': quantity,
                    'ordered_quantity': ordered_quantity,
                    'remaining_quantity': remaining_quantity,
                }
            )
        return decorated_rows

    @classmethod
    async def _filter_ungrouped_rows(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        grouped_detail_ids = await PurchaseRequestSplitGroupDao.list_grouped_request_detail_ids(db)
        if not grouped_detail_ids:
            return rows
        return [
            row
            for row in rows
            if int(row.get('detail_id') or 0) not in grouped_detail_ids
        ]

    @staticmethod
    def _optional_int(value) -> int | None:
        if value is None or value == '':
            return None
        return int(value)

    @classmethod
    def _derive_biz_type(cls, row: dict) -> str:
        return cls._clean_text(row.get('biz_type')) or cls._clean_text(row.get('material_category')) or 'general'

    @classmethod
    def _derive_category_name(cls, row: dict) -> str:
        return (
            cls._clean_text(row.get('category_name'))
            or cls._clean_text(row.get('legacy_category_name'))
            or cls._clean_text(row.get('material_category'))
            or 'unmatched'
        )

    @classmethod
    def _is_steel_biz_type(cls, biz_type: str | None) -> bool:
        normalized = (cls._clean_text(biz_type) or '').lower()
        return normalized in {'steel', 'steel_plate'}

    @classmethod
    def _is_hardware_biz_type(cls, biz_type: str | None) -> bool:
        normalized = (cls._clean_text(biz_type) or '').lower()
        return normalized in {'hardware', 'hardware_standard'}

    @classmethod
    def _has_effective_hardware_price(cls, row: dict) -> bool:
        unit_price = row.get('unit_price')
        try:
            normalized_price = float(unit_price)
        except (TypeError, ValueError):
            normalized_price = 0.0
        return normalized_price > 0 and cls._optional_int(row.get('supplier_id')) is not None

    @classmethod
    def _resolve_hardware_price_status(cls, row: dict, *, biz_type: str | None) -> str | None:
        if not cls._is_hardware_biz_type(biz_type):
            return None
        return 'priced' if cls._has_effective_hardware_price(row) else 'unpriced'

    @staticmethod
    def _price_status_label(price_status: str | None) -> str | None:
        return {
            'priced': '有价格',
            'unpriced': '无价格',
        }.get(price_status)

    @staticmethod
    def _process_type_label(process_type: str | None) -> str | None:
        return {
            'direct_order': '可直接下单',
            'inquiry_required': '需先询价',
        }.get(process_type)

    @staticmethod
    def _action_label(action_type: str | None) -> str | None:
        return {
            'order': '生成订单',
            'inquiry': '发起询价',
            'split': '拆单处理',
        }.get(action_type)

    @classmethod
    def _resolve_split_status_label(cls, group: dict) -> str:
        process_type = cls._clean_text(group.get('process_type'))
        if process_type == 'direct_order':
            return '待下单'
        if process_type == 'inquiry_required':
            return '待询价'
        status = cls._clean_text(group.get('split_status'))
        if status == 'pending_pricing_confirm':
            return '待定价确认'
        if status == 'pending_supplier_decision':
            return '待供应商决策'
        return '待拆单'

    @classmethod
    def _calculate_remaining_weight(cls, row: dict) -> float:
        total_weight = cls._to_number(row.get('weight'))
        if total_weight <= 0:
            return 0.0
        total_quantity = cls._to_number(row.get('quantity'))
        remaining_quantity = cls._to_number(row.get('remaining_quantity'))
        if total_quantity <= 0:
            return total_weight
        return round(total_weight * remaining_quantity / total_quantity, 3)

    @classmethod
    def _calculate_split_total_price(
        cls,
        row: dict,
        *,
        unit_price: float | None,
        biz_type: str | None,
        long_fee_price: float | None = None,
    ) -> float:
        normalized_unit_price = float(unit_price or 0)
        if cls._is_steel_biz_type(biz_type):
            weight_amount = cls._calculate_remaining_weight(row) * normalized_unit_price
            long_fee_amount = cls._to_number(row.get('remaining_quantity')) * float(long_fee_price or 0)
            return round(weight_amount + long_fee_amount, 2)
        return round(cls._to_number(row.get('remaining_quantity')) * normalized_unit_price, 2)

    @classmethod
    def _resolve_split_exception(cls, row: dict, *, biz_type: str | None, has_supplier_candidates: bool, unit_price: float | None) -> tuple[str, bool, str | None, str | None]:
        if not has_supplier_candidates:
            return (
                'pending_supplier_decision',
                True,
                'supplier_candidate_missing',
                'No supplier candidates available',
            )
        if cls._is_steel_biz_type(biz_type) and unit_price is None:
            return (
                'pending_pricing_confirm',
                True,
                'steel_price_missing',
                'No approved steel weight price matched',
            )
        return 'grouped', False, None, None

    @classmethod
    async def _load_active_steel_price_rows(
        cls,
        db: AsyncSession,
        *,
        material_mark: str | None,
    ) -> list[ProcureSteelPrice]:
        normalized_mark = cls._clean_text(material_mark)
        if not normalized_mark or not hasattr(db, 'execute'):
            return []
        result = await db.execute(
            select(ProcureSteelPrice)
            .where(
                func.upper(ProcureSteelPrice.material_mark) == func.upper(normalized_mark),
                ProcureSteelPrice.effective_status == 'active',
                ProcureSteelPrice.approval_status == 'approved',
                ProcureSteelPrice.is_deleted == 0,
            )
            .order_by(ProcureSteelPrice.unit_price.asc(), ProcureSteelPrice.id.asc())
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return []
        rows = scalars_result.all()
        if inspect.isawaitable(rows):
            rows = await rows
        return await cls._attach_steel_price_supplier_ids(db, list(rows))

    @classmethod
    async def _load_active_hardware_price_rows(
        cls,
        db: AsyncSession,
        *,
        material_no: str | None,
        material_name: str | None,
    ) -> list[ProcureHardwarePrice]:
        normalized_no = cls._clean_text(material_no)
        normalized_name = cls._clean_text(material_name)
        if not (normalized_no or normalized_name) or not hasattr(db, 'execute'):
            return []
        conditions = [
            ProcureHardwarePrice.effective_status == 'active',
            ProcureHardwarePrice.approval_status == 'approved',
            ProcureHardwarePrice.is_deleted == 0,
        ]
        if normalized_no and normalized_name:
            conditions.append(
                or_(
                    func.upper(ProcureHardwarePrice.material_no) == func.upper(normalized_no),
                    func.upper(ProcureHardwarePrice.material_name) == func.upper(normalized_name),
                )
            )
        elif normalized_no:
            conditions.append(func.upper(ProcureHardwarePrice.material_no) == func.upper(normalized_no))
        else:
            conditions.append(func.upper(ProcureHardwarePrice.material_name) == func.upper(normalized_name))
        result = await db.execute(
            select(ProcureHardwarePrice)
            .where(*conditions)
            .order_by(ProcureHardwarePrice.unit_price.asc(), ProcureHardwarePrice.id.asc())
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return []
        rows = scalars_result.all()
        if inspect.isawaitable(rows):
            rows = await rows
        return list(rows)

    @classmethod
    def _hardware_price_matches(cls, price_row: ProcureHardwarePrice, row: dict) -> bool:
        row_no = cls._clean_text(row.get('material_no'))
        price_no = cls._clean_text(getattr(price_row, 'material_no', None))
        if row_no and price_no and row_no.lower() != price_no.lower():
            return False
        row_name = cls._clean_text(row.get('material_name'))
        price_name = cls._clean_text(getattr(price_row, 'material_name', None))
        if row_name and price_name and row_name.lower() != price_name.lower():
            return False
        row_spec = cls._clean_text(row.get('specification'))
        price_spec = cls._clean_text(getattr(price_row, 'specification', None))
        if row_spec and price_spec and row_spec.lower() != price_spec.lower():
            return False
        row_brand = cls._clean_text(row.get('brand'))
        price_brand = cls._clean_text(getattr(price_row, 'brand', None))
        if row_brand and price_brand and row_brand.lower() != price_brand.lower():
            return False
        return True

    @classmethod
    def _pick_lowest_hardware_price_row(
        cls,
        price_rows: list[ProcureHardwarePrice],
        *,
        row: dict,
        supplier_id: int | None = None,
    ):
        scoped_rows = [
            price_row
            for price_row in price_rows
            if cls._hardware_price_matches(price_row, row)
            and (
                supplier_id is None
                or getattr(price_row, 'supplier_id', None) is None
                or int(getattr(price_row, 'supplier_id')) == int(supplier_id)
            )
        ]
        if not scoped_rows and supplier_id is not None:
            scoped_rows = [price_row for price_row in price_rows if cls._hardware_price_matches(price_row, row)]
        if not scoped_rows:
            return None
        return min(
            scoped_rows,
            key=lambda item: (
                float(getattr(item, 'unit_price', 0) or 0),
                int(getattr(item, 'id', 0) or 0),
            ),
        )

    @classmethod
    async def _attach_steel_price_supplier_ids(cls, db: AsyncSession, rows: list[ProcureSteelPrice]) -> list[ProcureSteelPrice]:
        if not rows or not hasattr(db, 'execute'):
            return rows
        price_ids = [
            int(getattr(item, 'id'))
            for item in rows
            if getattr(item, 'id', None) is not None
        ]
        if not price_ids:
            return rows
        result = await db.execute(
            select(ProcureSteelPriceSupplier).where(
                ProcureSteelPriceSupplier.steel_price_id.in_(price_ids),
                ProcureSteelPriceSupplier.is_deleted == 0,
            )
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return rows
        supplier_rows = scalars_result.all()
        if inspect.isawaitable(supplier_rows):
            supplier_rows = await supplier_rows
        supplier_map: dict[int, list[int]] = {}
        for supplier_row in supplier_rows:
            price_id = getattr(supplier_row, 'steel_price_id', None)
            supplier_id = getattr(supplier_row, 'supplier_id', None)
            if price_id is None or supplier_id is None:
                continue
            supplier_map.setdefault(int(price_id), []).append(int(supplier_id))
        for row in rows:
            price_id = getattr(row, 'id', None)
            if price_id is None:
                continue
            bound_supplier_ids = supplier_map.get(int(price_id), [])
            if bound_supplier_ids:
                setattr(row, 'supplier_ids', bound_supplier_ids)
        return rows

    @classmethod
    def _steel_price_supplier_ids(cls, row) -> set[int]:
        supplier_ids: set[int] = set()
        raw_supplier_ids = getattr(row, 'supplier_ids', None)
        if isinstance(raw_supplier_ids, (list, tuple, set)):
            for item in raw_supplier_ids:
                if item is not None:
                    supplier_ids.add(int(item))
        supplier_list = getattr(row, 'supplier_list', None)
        if isinstance(supplier_list, list):
            for item in supplier_list:
                supplier_id = item.get('supplierId') if isinstance(item, dict) else getattr(item, 'supplier_id', None)
                if supplier_id is not None:
                    supplier_ids.add(int(supplier_id))
        supplier_id = getattr(row, 'supplier_id', None)
        if supplier_id is not None:
            supplier_ids.add(int(supplier_id))
        return supplier_ids

    @classmethod
    def _steel_price_applies_to_supplier(cls, row, supplier_id: int | None) -> bool:
        if supplier_id is None:
            return True
        supplier_ids = cls._steel_price_supplier_ids(row)
        return int(supplier_id) in supplier_ids if supplier_ids else False

    @classmethod
    async def _load_active_steel_long_fee_rules(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int | None,
        material_mark: str | None,
    ) -> list[ProcureSteelLongFeeRule]:
        normalized_mark = cls._clean_text(material_mark)
        if supplier_id is None or not normalized_mark or not hasattr(db, 'execute'):
            return []
        result = await db.execute(
            select(ProcureSteelLongFeeRule)
            .where(
                ProcureSteelLongFeeRule.supplier_id == int(supplier_id),
                func.upper(ProcureSteelLongFeeRule.material_mark) == func.upper(normalized_mark),
                ProcureSteelLongFeeRule.effective_status == 'active',
                ProcureSteelLongFeeRule.approval_status == 'approved',
                ProcureSteelLongFeeRule.is_deleted == 0,
            )
            .order_by(ProcureSteelLongFeeRule.length_start.asc(), ProcureSteelLongFeeRule.id.asc())
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return []
        rows = scalars_result.all()
        if inspect.isawaitable(rows):
            rows = await rows
        return list(rows)

    @classmethod
    def _pick_lowest_steel_price_row(
        cls,
        price_rows: list[ProcureSteelPrice],
        *,
        specification: str | None,
        supplier_id: int | None = None,
        require_supplier_match: bool = False,
    ):
        del specification
        scoped_rows = [
            row
            for row in price_rows
            if cls._steel_price_applies_to_supplier(row, supplier_id)
        ]
        if not scoped_rows and supplier_id is not None and not require_supplier_match:
            scoped_rows = price_rows
        if not scoped_rows:
            return None
        return min(
            scoped_rows,
            key=lambda row: (
                float(getattr(row, 'unit_price', 0) or 0),
                int(getattr(row, 'id', 0) or 0),
            ),
        )

    @classmethod
    def _pick_matching_steel_long_fee_rule(
        cls,
        fee_rules: list[ProcureSteelLongFeeRule],
        *,
        length: float | None,
    ):
        if length is None:
            return None
        for rule in fee_rules:
            try:
                start = float(getattr(rule, 'length_start', 0) or 0)
                end = float(getattr(rule, 'length_end', 0) or 0)
            except (TypeError, ValueError):
                continue
            if start <= float(length) < end:
                return rule
        return None

    @classmethod
    async def _enrich_rows_with_split_pricing(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        steel_price_cache: dict[str, list[ProcureSteelPrice]] = {}
        hardware_price_cache: dict[str, list[ProcureHardwarePrice]] = {}
        enriched_rows: list[dict] = []
        for row in rows:
            enriched_row = dict(row)
            biz_type = cls._derive_biz_type(enriched_row)
            unit_price = float(enriched_row.get('unit_price')) if enriched_row.get('unit_price') is not None else None
            final_price_source = cls._clean_text(enriched_row.get('final_price_source')) or None
            if unit_price is None and cls._is_steel_biz_type(biz_type):
                material_mark = cls._clean_text(enriched_row.get('material_mark'))
                if material_mark:
                    if material_mark not in steel_price_cache:
                        steel_price_cache[material_mark] = await cls._load_active_steel_price_rows(
                            db,
                            material_mark=material_mark,
                        )
                    matched_price = cls._pick_lowest_steel_price_row(
                        steel_price_cache.get(material_mark, []),
                        specification=enriched_row.get('specification'),
                        supplier_id=cls._optional_int(enriched_row.get('supplier_id')),
                    )
                    if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                        base_unit_price = float(matched_price.unit_price)
                        matched_fee_rule = await cls._load_active_steel_long_fee_rules(
                            db,
                            supplier_id=getattr(matched_price, 'supplier_id', None),
                            material_mark=material_mark,
                        )
                        selected_fee_rule = cls._pick_matching_steel_long_fee_rule(
                            matched_fee_rule,
                            length=cls._resolve_steel_length(
                                length=enriched_row.get('length'),
                                specification=enriched_row.get('specification'),
                            ),
                        )
                        long_fee_price = (
                            float(getattr(selected_fee_rule, 'fee_price', 0) or 0) if selected_fee_rule is not None else 0.0
                        )
                        unit_price = base_unit_price
                        final_price_source = (
                            final_price_source or ('steel_weight_price+steel_long_fee' if long_fee_price else 'steel_weight_price')
                        )
                        enriched_row['steel_base_unit_price'] = base_unit_price
                        enriched_row['steel_long_fee_rule_id'] = (
                            int(getattr(selected_fee_rule, 'id')) if selected_fee_rule is not None else None
                        )
                        enriched_row['steel_long_fee_price'] = long_fee_price if long_fee_price else None
            if unit_price is None and cls._is_hardware_biz_type(biz_type):
                material_no = cls._clean_text(enriched_row.get('material_no'))
                material_name = cls._clean_text(enriched_row.get('material_name'))
                cache_key = f"{(material_no or '').upper()}|{(material_name or '').upper()}"
                if cache_key not in hardware_price_cache:
                    hardware_price_cache[cache_key] = await cls._load_active_hardware_price_rows(
                        db,
                        material_no=material_no,
                        material_name=material_name,
                    )
                matched_price = cls._pick_lowest_hardware_price_row(
                    hardware_price_cache.get(cache_key, []),
                    row=enriched_row,
                    supplier_id=cls._optional_int(enriched_row.get('supplier_id')),
                )
                if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                    unit_price = float(getattr(matched_price, 'unit_price'))
                    final_price_source = final_price_source or f"hardware_price:{getattr(matched_price, 'id', '')}"
                    if enriched_row.get('supplier_id') is None and getattr(matched_price, 'supplier_id', None) is not None:
                        enriched_row['supplier_id'] = int(getattr(matched_price, 'supplier_id'))
                        enriched_row['supplier_name'] = cls._clean_text(getattr(matched_price, 'supplier_name', None))
            enriched_row['unit_price'] = unit_price
            enriched_row['final_price_source'] = final_price_source
            enriched_row['total_price'] = cls._calculate_split_total_price(
                enriched_row,
                unit_price=unit_price,
                biz_type=biz_type,
                long_fee_price=enriched_row.get('steel_long_fee_price'),
            )
            enriched_rows.append(enriched_row)
        return enriched_rows

    @classmethod
    async def _enrich_hardware_rows_with_split_pricing(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        hardware_indexes = [
            index
            for index, row in enumerate(rows)
            if cls._is_hardware_biz_type(cls._derive_biz_type(row))
        ]
        if not hardware_indexes:
            return rows
        hardware_rows = [rows[index] for index in hardware_indexes]
        enriched_hardware_rows = await cls._enrich_rows_with_split_pricing(db, hardware_rows)
        result = [dict(row) for row in rows]
        for index, enriched_row in zip(hardware_indexes, enriched_hardware_rows):
            result[index] = enriched_row
        return result

    @classmethod
    def _split_rule_keywords(cls, value: str | None) -> list[str]:
        text = cls._clean_text(value)
        if not text:
            return []
        normalized = (
            text.replace('，', ',')
            .replace('、', ',')
            .replace(';', ',')
            .replace('\n', ',')
            .replace('\r', ',')
            .replace('\t', ',')
        )
        result: list[str] = []
        for item in normalized.split(','):
            keyword = cls._clean_text(item)
            if keyword and keyword not in result:
                result.append(keyword)
        return result

    @classmethod
    def _is_fallback_keyword_rule(cls, rule) -> bool:
        keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
        fallback_keywords = {'剩余其它', '剩余其他', '其它', '其他'}
        return any(
            keyword in fallback_keywords or any(marker in keyword for marker in fallback_keywords)
            for keyword in keywords
        )

    @classmethod
    def _match_rule_keywords(cls, row: dict, rule) -> list[str]:
        keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
        if not keywords:
            return []
        fields = [
            row.get('material_no'),
            row.get('material_name'),
            row.get('specification'),
            row.get('material_mark'),
            row.get('part_name'),
            row.get('mold_no'),
        ]
        detail_fields = [field for field in (cls._clean_text(item) for item in fields) if field]
        if not detail_fields:
            return []
        detail_text = ' | '.join(detail_fields).lower()
        is_exact = int(getattr(rule, 'is_exact', 0) or 0) == 1
        matched: list[str] = []
        for keyword in keywords:
            keyword_text = keyword.lower()
            if is_exact:
                if any(field.lower() == keyword_text for field in detail_fields):
                    matched.append(keyword)
            elif keyword_text in detail_text:
                matched.append(keyword)
        if not matched and cls._is_fallback_keyword_rule(rule):
            matched.append('fallback')
        return matched

    @classmethod
    def _select_row_match_rules(cls, row: dict, rules: list) -> tuple[object | None, list[str], list]:
        specific_matches: list[tuple[object, list[str]]] = []
        fallback_matches: list[tuple[object, list[str]]] = []

        for rule in rules:
            matched_keywords = cls._match_rule_keywords(row, rule)
            rule_keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
            if rule_keywords and not matched_keywords:
                continue
            if matched_keywords == ['fallback']:
                fallback_matches.append((rule, matched_keywords))
            else:
                specific_matches.append((rule, matched_keywords))

        selected_matches = specific_matches if specific_matches else fallback_matches
        if not selected_matches:
            return None, [], []

        matched_rule, matched_keywords = selected_matches[-1]
        matched_rules = [rule for rule, _ in selected_matches]
        return matched_rule, matched_keywords, matched_rules

    @classmethod
    def _build_rule_candidate_supplier_snapshot(cls, rules: list) -> tuple[list[dict], str | None]:
        candidates: list[dict] = []
        seen_supplier_ids: set[int] = set()
        for rule in rules:
            supplier_id = cls._optional_int(getattr(rule, 'supplier_id', None))
            if supplier_id is None or supplier_id in seen_supplier_ids:
                continue
            seen_supplier_ids.add(supplier_id)
            supplier_name = cls._clean_text(getattr(rule, 'supplier_name', None)) or f'Supplier#{supplier_id}'
            candidates.append(
                {
                    'supplier_id': supplier_id,
                    'supplier_name': supplier_name,
                    'match_rule_id': int(rule.id) if getattr(rule, 'id', None) is not None else None,
                    'priority': int(getattr(rule, 'priority', 100) or 100),
                }
            )
        candidates.sort(key=lambda item: (int(item.get('priority') or 100), item.get('supplier_name') or ''))
        summary = ', '.join(item['supplier_name'] for item in candidates[:3]) if candidates else None
        return candidates, summary

    @classmethod
    async def _decorate_rule_match_snapshots(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        if not rows:
            return []
        if not hasattr(db, 'execute'):
            return [
                {
                    **row,
                    'category_name': cls._derive_category_name(row),
                    'match_rule_ids': row.get('match_rule_ids') or [],
                    'candidate_suppliers': row.get('candidate_suppliers') or [],
                    'candidate_supplier_summary': row.get('candidate_supplier_summary'),
                    'match_reason': cls._clean_text(row.get('match_reason'))
                    or ('待人工分组' if row.get('supplier_id') is None else None),
                }
                for row in rows
            ]
        rule_cache: dict[tuple[str | None, int | None], list] = {}
        decorated_rows: list[dict] = []
        for row in rows:
            material_category = cls._clean_text(row.get('material_category')) or None
            material_id = cls._optional_int(row.get('material_id'))
            cache_key = (material_category, material_id)
            if cache_key not in rule_cache:
                rule_cache[cache_key] = await PurchaseRequestSupplierCandidateDao.list_rules(
                    db,
                    material_category,
                    material_id,
                )
            matched_rule, matched_keywords, matched_rules = cls._select_row_match_rules(row, rule_cache[cache_key])
            if matched_rule:
                category_name = (
                    cls._clean_text(getattr(matched_rule, 'category_name', None))
                    or cls._clean_text(getattr(matched_rule, 'legacy_category_name', None))
                    or material_category
                    or 'matched'
                )
                match_keyword = '、'.join(matched_keywords) if matched_keywords else None
                match_reason = f'命中规则#{int(matched_rule.id)}'
                if match_keyword:
                    match_reason = f'{match_reason}: {match_keyword}'
                decorated_rows.append(
                    {
                        **row,
                        'category_name': category_name,
                        'match_keyword': match_keyword,
                        'match_rule_id': int(matched_rule.id),
                        'match_rule_ids': [
                            int(rule.id) for rule in matched_rules if getattr(rule, 'id', None) is not None
                        ],
                        'match_reason': match_reason,
                        'candidate_suppliers': [],
                        'candidate_supplier_summary': None,
                    }
                )
            else:
                decorated_rows.append(
                    {
                        **row,
                        'category_name': cls._derive_category_name(row),
                        'match_keyword': None,
                        'match_rule_id': None,
                        'match_rule_ids': [],
                        'match_reason': cls._clean_text(row.get('match_reason'))
                        or ('待人工分组' if row.get('supplier_id') is None else None),
                        'candidate_suppliers': [],
                        'candidate_supplier_summary': None,
                    }
                )
        return decorated_rows

    @classmethod
    def _build_group_key(
        cls,
        *,
        supplier_id: int | None,
        mold_id: int | None,
        receive_mode: str,
        biz_type: str | None = None,
        category_name: str | None = None,
        mold_no: str | None = None,
        price_status: str | None = None,
    ) -> str:
        normalized_biz_type = cls._clean_text(biz_type) or 'general'
        normalized_category = cls._clean_text(category_name) or 'unmatched'
        normalized_mold = str(mold_id) if mold_id is not None else (cls._clean_text(mold_no) or 'no_mold')
        base_key = f'pc:{normalized_biz_type}:{normalized_category}:{normalized_mold}:{receive_mode}'
        if cls._is_hardware_biz_type(normalized_biz_type) and price_status:
            supplier_suffix = f':supplier:{supplier_id}' if price_status == 'priced' and supplier_id is not None else ''
            return f'{base_key}:hw_price:{price_status}{supplier_suffix}'
        return base_key

    @classmethod
    def _build_split_candidates_from_workbench_rows(cls, ready_rows: list[dict]) -> list[dict]:
        candidates: list[dict] = []
        for row in ready_rows:
            mold_id = row.get('mold_id')
            remaining_quantity = cls._to_number(row.get('remaining_quantity'))
            if remaining_quantity <= 0:
                continue
            receive_mode = cls._clean_text(row.get('receive_mode')) or 'company_warehouse'
            normalized_mold_id = cls._optional_int(mold_id)
            biz_type = cls._derive_biz_type(row)
            category_name = cls._derive_category_name(row)
            price_status = cls._resolve_hardware_price_status(row, biz_type=biz_type)
            process_type = None if price_status == 'priced' else 'inquiry_required' if price_status == 'unpriced' else None
            action_type = 'inquiry' if process_type == 'inquiry_required' else 'split'
            supplier_id = cls._optional_int(row.get('supplier_id')) if price_status == 'priced' else None
            supplier_name = cls._clean_text(row.get('supplier_name')) if supplier_id is not None else None
            unit_price = float(row.get('unit_price')) if price_status == 'priced' and row.get('unit_price') is not None else None
            total_price = (
                cls._calculate_split_total_price(row, unit_price=unit_price, biz_type=biz_type)
                if price_status == 'priced'
                else 0.0
            )
            split_status = 'grouped'
            abnormal_flag = False
            abnormal_reason = None
            abnormal_note = None
            if price_status == 'unpriced':
                split_status = 'pending_pricing_confirm'
                abnormal_flag = True
                abnormal_reason = 'hardware_price_missing'
                abnormal_note = 'No approved hardware price matched'
            group_key = cls._build_group_key(
                supplier_id=supplier_id,
                mold_id=normalized_mold_id,
                receive_mode=receive_mode,
                biz_type=biz_type,
                category_name=category_name,
                mold_no=row.get('mold_no'),
                price_status=price_status,
            )
            candidates.append(
                {
                    'request_detail_id': int(row.get('detail_id')),
                    'request_id': int(row.get('request_id')),
                    'request_no': row.get('request_no'),
                    'request_expected_date': row.get('expected_date') or row.get('request_expected_date'),
                    'supplier_id': supplier_id,
                    'supplier_name': supplier_name,
                    'mold_id': normalized_mold_id,
                    'mold_no': row.get('mold_no'),
                    'group_key': group_key,
                    'biz_type': biz_type,
                    'category_name': category_name,
                    'price_status': price_status,
                    'price_status_label': cls._price_status_label(price_status),
                    'price_source': row.get('final_price_source'),
                    'process_type': process_type,
                    'process_type_label': cls._process_type_label(process_type),
                    'action_type': action_type,
                    'action_label': cls._action_label(action_type),
                    'match_rule_ids': row.get('match_rule_ids') or [],
                    'candidate_suppliers': [],
                    'candidate_supplier_summary': None,
                    'split_status': split_status,
                    'abnormal_flag': abnormal_flag,
                    'abnormal_reason': abnormal_reason,
                    'abnormal_note': abnormal_note,
                    'receive_mode': receive_mode,
                    'receive_party_type': 'company',
                    'receive_party_id': None,
                    'receive_party_name': None,
                    'receive_site_id': row.get('receive_site_id'),
                    'receive_site_name': row.get('receive_site_name'),
                    'receive_site_type': row.get('receive_site_type'),
                    'receive_address_snapshot': row.get('receive_address_snapshot'),
                    'material_id': row.get('material_id'),
                    'material_no': row.get('material_no'),
                    'material_name': row.get('material_name'),
                    'specification': row.get('specification'),
                    'material_mark': row.get('material_mark'),
                    'match_keyword': row.get('match_keyword'),
                    'match_rule_id': row.get('match_rule_id'),
                    'match_reason': row.get('match_reason') or '待人工分组',
                    'unit': row.get('unit'),
                    'part_id': row.get('part_id'),
                    'part_name': row.get('part_name'),
                    'weight': cls._to_number(row.get('weight')),
                    'quantity': cls._to_number(row.get('quantity')),
                    'ordered_quantity': cls._to_number(row.get('ordered_quantity')),
                    'remaining_quantity': remaining_quantity,
                    'unit_price': unit_price,
                    'total_price': total_price,
                }
            )
        return candidates

    @classmethod
    def _build_workbench_split_groups(cls, candidates: list[dict]) -> list[dict]:
        grouped: dict[str, dict] = {}
        for item in candidates:
            group_key = item.get('group_key') or cls._build_group_key(
                supplier_id=item.get('supplier_id'),
                mold_id=item.get('mold_id'),
                receive_mode=str(item.get('receive_mode') or 'company_warehouse'),
                biz_type=item.get('biz_type'),
                category_name=item.get('category_name'),
                mold_no=item.get('mold_no'),
            )
            group = grouped.get(group_key)
            if not group:
                group = {
                    'group_key': group_key,
                    'group_name': item.get('category_name') or item.get('material_name') or group_key,
                    'supplier_id': item.get('supplier_id'),
                    'supplier_name': item.get('supplier_name'),
                    'mold_id': item.get('mold_id'),
                    'mold_no': item.get('mold_no'),
                    'biz_type': item.get('biz_type'),
                    'category_name': item.get('category_name'),
                    'price_status': item.get('price_status'),
                    'price_status_label': item.get('price_status_label'),
                    'process_type': item.get('process_type'),
                    'process_type_label': item.get('process_type_label'),
                    'action_type': item.get('action_type'),
                    'action_label': item.get('action_label'),
                    'match_rule_ids': [],
                    'candidate_suppliers': [],
                    'candidate_supplier_names': set(),
                    'split_status': item.get('split_status') or 'grouped',
                    'abnormal_flag': bool(item.get('abnormal_flag', False)),
                    'abnormal_reason': item.get('abnormal_reason'),
                    'abnormal_note': item.get('abnormal_note'),
                    'receive_mode': item.get('receive_mode') or 'company_warehouse',
                    'receive_party_type': item.get('receive_party_type'),
                    'receive_party_id': item.get('receive_party_id'),
                    'receive_party_name': item.get('receive_party_name'),
                    'receive_site_id': item.get('receive_site_id'),
                    'receive_site_name': item.get('receive_site_name'),
                    'receive_site_type': item.get('receive_site_type'),
                    'receive_address_snapshot': item.get('receive_address_snapshot'),
                    'request_ids': set(),
                    'request_nos': set(),
                    'request_expected_dates': set(),
                    'detail_count': 0,
                    'total_quantity': 0.0,
                    'total_amount': 0.0,
                    'suggested_price': None,
                    'final_confirmed_price': None,
                    'pricing_mode': None,
                    'pricing_remark': None,
                    'group_status': None,
                    'details': [],
                }
                grouped[group_key] = group

            request_id = item.get('request_id')
            request_no = item.get('request_no')
            request_expected_date = item.get('request_expected_date')
            if request_id is not None:
                group['request_ids'].add(int(request_id))
            if request_no:
                group['request_nos'].add(str(request_no))
            if request_expected_date is not None:
                group['request_expected_dates'].add(request_expected_date)
            if item.get('match_rule_id') is not None and item.get('match_rule_id') not in group['match_rule_ids']:
                group['match_rule_ids'].append(item.get('match_rule_id'))
            if item.get('split_status') == 'pending_pricing_confirm':
                group['split_status'] = 'pending_pricing_confirm'
            elif group.get('split_status') != 'pending_pricing_confirm' and item.get('split_status') == 'pending_supplier_decision':
                group['split_status'] = 'pending_supplier_decision'
            if item.get('abnormal_flag'):
                group['abnormal_flag'] = True
                group['abnormal_reason'] = item.get('abnormal_reason') or group.get('abnormal_reason')
                group['abnormal_note'] = item.get('abnormal_note') or group.get('abnormal_note')

            group['detail_count'] += 1
            group['total_quantity'] += float(item.get('remaining_quantity') or 0)
            group['total_amount'] += float(item.get('total_price') or 0)
            group['details'].append(item)

        result: list[dict] = []
        for group in grouped.values():
            group['request_ids'] = sorted(group['request_ids'])
            group['request_nos'] = sorted(group['request_nos'])
            group['request_id'] = group['request_ids'][0] if group['request_ids'] else None
            group['request_no'] = group['request_nos'][0] if group['request_nos'] else None
            group['request_expected_dates'] = sorted(group['request_expected_dates'])
            group['match_rule_ids'] = sorted(int(item) for item in group['match_rule_ids'] if item is not None)
            group['candidate_supplier_names'] = []
            group['candidate_supplier_summary'] = None
            group['total_quantity'] = round(group['total_quantity'], 3)
            group_total_amount = round(group['total_amount'], 2)
            if group.get('price_status') == 'priced' and cls._is_hardware_biz_type(group.get('biz_type')):
                group['total_amount'] = group_total_amount
                group['suggested_price'] = group_total_amount
                group['final_confirmed_price'] = None
                group['pricing_mode'] = 'hardware_price'
                group['pricing_remark'] = 'Hardware price matched during split; pending manual supplier decision'
                group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
                group['split_status'] = 'pending_supplier_decision'
                group['abnormal_flag'] = False
                group['abnormal_reason'] = None
                group['abnormal_note'] = None
            elif group.get('price_status') == 'unpriced' and cls._is_hardware_biz_type(group.get('biz_type')):
                group['total_amount'] = 0.0
                group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
            else:
                group['total_amount'] = 0.0
            group['details'] = sorted(
                group['details'],
                key=lambda item: (item.get('request_no') or '', int(item.get('request_detail_id') or 0)),
            )
            result.append(group)

        result.sort(
            key=lambda item: (
                item.get('supplier_name') or '',
                item.get('biz_type') or '',
                item.get('category_name') or '',
                item.get('mold_no') or '',
                item.get('receive_mode') or '',
                int(item.get('supplier_id') or 0),
                int(item.get('mold_id') or 0),
            )
        )
        return result

    @classmethod
    async def _persist_group_supplier_candidates(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        groups: list[dict],
        persisted_groups: list,
        operator_id: int | None,
    ) -> dict[int, list[dict]]:
        candidate_payloads_by_group_id: dict[int, list[dict]] = {}
        if not groups or not persisted_groups:
            return candidate_payloads_by_group_id
        if not hasattr(db, 'execute'):
            return candidate_payloads_by_group_id
        for group, persisted_group in zip(groups, persisted_groups):
            group_id = int(persisted_group['id']) if isinstance(persisted_group, dict) else int(persisted_group.id)
            request_id = (
                group.get('request_id')
                or (group.get('request_ids') or [None])[0]
                or (persisted_group.get('request_id') if isinstance(persisted_group, dict) else getattr(persisted_group, 'request_id', None))
            )
            group_for_builder = {**group, 'id': group_id, 'request_id': request_id}
            await PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id(db, group_id)
            payloads = await PurchaseGroupSupplierCandidateService.build_payloads(
                db,
                group=group_for_builder,
                details=group.get('details', []),
                operator_id=operator_id,
            )
            candidate_payloads_by_group_id[group_id] = payloads
            for payload in payloads:
                await PurchaseRequestSupplierCandidateDao.add_group_candidate(db, payload)
        return candidate_payloads_by_group_id

    @classmethod
    def _build_auto_route_user(cls, operator_id: int | None, operator_name: str | None):
        return SimpleNamespace(
            roles=['purchaser'],
            user=SimpleNamespace(
                user_id=int(operator_id or 0),
                nick_name=operator_name,
                user_name=operator_name or 'system',
                admin=int(operator_id or 0) == 1,
                role=[],
            ),
        )

    @classmethod
    def _persisted_group_id(cls, persisted_group) -> int:
        return int(persisted_group['id']) if isinstance(persisted_group, dict) else int(persisted_group.id)

    @classmethod
    def _persisted_group_no(cls, persisted_group) -> str | None:
        return str(persisted_group.get('group_no')) if isinstance(persisted_group, dict) else getattr(persisted_group, 'group_no', None)

    @classmethod
    def _auto_route_supplier_ids(cls, group: dict, candidate_payloads: list[dict]) -> list[int]:
        supplier_ids: list[int] = []
        if group.get('supplier_id') is not None:
            supplier_ids.append(int(group['supplier_id']))
        for payload in candidate_payloads:
            partner_id = payload.get('partner_id')
            if partner_id is not None:
                supplier_ids.append(int(partner_id))
        result = []
        seen = set()
        for supplier_id in supplier_ids:
            if supplier_id in seen:
                continue
            seen.add(supplier_id)
            result.append(supplier_id)
        return result

    @classmethod
    def _auto_route_strategy(cls, group: dict) -> str:
        if (
            group.get('process_type') == 'direct_order'
            or group.get('final_confirmed_price') is not None
            or group.get('price_status') == 'priced'
        ):
            return 'direct_order'
        return 'inquiry'

    @classmethod
    async def _auto_route_confirmed_split_groups(
        cls,
        db: AsyncSession,
        *,
        groups: list[dict],
        persisted_groups: list,
        candidate_payloads_by_group_id: dict[int, list[dict]],
        operator_id: int | None,
        operator_name: str | None,
    ) -> list[PurchaseDecisionAutoRouteResultModel]:
        if not groups or not persisted_groups:
            return []

        from module_admin.service.procurement_agent_action_service import ProcurementAgentActionService

        current_user = cls._build_auto_route_user(operator_id, operator_name)
        route_results: list[PurchaseDecisionAutoRouteResultModel] = []
        for group, persisted_group in zip(groups, persisted_groups):
            group_id = cls._persisted_group_id(persisted_group)
            group_no = cls._persisted_group_no(persisted_group)
            candidate_payloads = candidate_payloads_by_group_id.get(group_id, [])
            supplier_ids = cls._auto_route_supplier_ids(group, candidate_payloads)
            strategy = cls._auto_route_strategy(group)
            if not supplier_ids:
                route_results.append(
                    PurchaseDecisionAutoRouteResultModel(
                        group_id=group_id,
                        group_no=group_no,
                        strategy=strategy,
                        status='failed',
                        message='自动路由缺少候选供应商',
                    )
                )
                continue

            payload = {
                'requestKey': f'auto-route:split:{group_id}:{strategy}',
                'groupId': group_id,
                'supplierIds': supplier_ids,
                'deliveryDate': group.get('delivery_date'),
                'pricingMode': group.get('pricing_mode'),
                'suggestedPrice': group.get('suggested_price'),
                'finalConfirmedPrice': group.get('final_confirmed_price'),
                'pricingRemark': group.get('pricing_remark') or '拆单完成后系统自动决策路由',
            }
            try:
                if strategy == 'direct_order':
                    payload['supplierId'] = supplier_ids[0]
                    payload['createOrder'] = True
                    result = await ProcurementAgentActionService.award_supplier_acceptance(
                        db,
                        payload=payload,
                        current_user=current_user,
                    )
                    order_payload = result.get('order') or {}
                    order_rows = order_payload.get('orders') if isinstance(order_payload, dict) else []
                    first_order = order_rows[0] if isinstance(order_rows, list) and order_rows else {}
                    route_results.append(
                        PurchaseDecisionAutoRouteResultModel(
                            group_id=group_id,
                            group_no=group_no,
                            strategy='direct_order',
                            status='routed',
                            message='已有价格，已自动生成采购订单并派发供应商接单',
                            dispatch_id=result.get('dispatchId'),
                            order_id=result.get('orderId'),
                            order_no=first_order.get('orderNo') or first_order.get('order_no'),
                        )
                    )
                else:
                    payload['autoAwardPriced'] = True
                    result = await ProcurementAgentActionService.dispatch_quote(
                        db,
                        payload=payload,
                        current_user=current_user,
                    )
                    auto_routed = bool(result.get('autoRouted'))
                    route_preview = result.get('routePreview') or {}
                    route_status = route_preview.get('routeStatus') or result.get('routeReason')
                    if result.get('blocked') or route_status == 'blocked':
                        route_results.append(
                            PurchaseDecisionAutoRouteResultModel(
                                group_id=group_id,
                                group_no=group_no,
                                strategy='inquiry',
                                status='blocked',
                                message='ERP 路由预览阻断，需人工处理',
                            )
                        )
                        continue
                    if result.get('manualReview') or route_status == 'manual_review':
                        route_results.append(
                            PurchaseDecisionAutoRouteResultModel(
                                group_id=group_id,
                                group_no=group_no,
                                strategy='inquiry',
                                status='manual_review',
                                message='ERP 路由预览要求人工复核，未自动发布询价',
                            )
                        )
                        continue
                    route_results.append(
                        PurchaseDecisionAutoRouteResultModel(
                            group_id=group_id,
                            group_no=group_no,
                            strategy='direct_order' if auto_routed else 'inquiry',
                            status='routed',
                            message='路由预览发现已有价格，已自动派单' if auto_routed else '无完整价格，已自动发布询价',
                            dispatch_id=result.get('dispatchId'),
                            dispatch_ids=[int(item) for item in result.get('dispatchIds', [])],
                            order_id=result.get('orderId'),
                            order_no=(result.get('order') or {}).get('orders', [{}])[0].get('orderNo')
                            if isinstance(result.get('order'), dict) and (result.get('order') or {}).get('orders')
                            else None,
                        )
                    )
            except Exception as exc:
                if hasattr(db, 'rollback'):
                    await db.rollback()
                route_results.append(
                    PurchaseDecisionAutoRouteResultModel(
                        group_id=group_id,
                        group_no=group_no,
                        strategy=strategy,
                        status='failed',
                        message=str(exc),
                    )
                )
        return route_results

    @classmethod
    def _build_workbench_group_model(cls, group: dict) -> PurchaseWorkbenchSplitGroupModel:
        group_key = cls._build_group_key(
            supplier_id=None,
            mold_id=cls._optional_int(group.get('mold_id')),
            receive_mode=str(group.get('receive_mode') or 'company_warehouse'),
            biz_type=group.get('biz_type'),
            category_name=group.get('category_name'),
            mold_no=group.get('mold_no'),
        )
        return PurchaseWorkbenchSplitGroupModel(
            groupKey=group.get('group_key') or group_key,
            supplierId=None,
            supplierName=None,
            candidateSupplierSummary=None,
            moldId=cls._optional_int(group.get('mold_id')),
            moldNo=group.get('mold_no'),
            bizType=group.get('biz_type'),
            categoryName=group.get('category_name'),
            splitStatus=group.get('split_status'),
            splitStatusLabel=cls._resolve_split_status_label(group),
            groupStatus=group.get('group_status'),
            priceStatus=group.get('price_status'),
            priceStatusLabel=group.get('price_status_label') or cls._price_status_label(group.get('price_status')),
            processType=group.get('process_type'),
            processTypeLabel=group.get('process_type_label') or cls._process_type_label(group.get('process_type')),
            actionType=group.get('action_type'),
            actionLabel=group.get('action_label') or cls._action_label(group.get('action_type')),
            receiveMode=group.get('receive_mode') or 'company_warehouse',
            receiveSiteId=cls._optional_int(group.get('receive_site_id')),
            receiveSiteName=group.get('receive_site_name'),
            receiveSiteType=group.get('receive_site_type'),
            receiveAddressSnapshot=group.get('receive_address_snapshot'),
            detailCount=int(group.get('detail_count') or 0),
            totalQuantity=cls._to_number(group.get('total_quantity')),
            totalAmount=cls._to_number(group.get('total_amount')),
            detailIds=[int(item.get('request_detail_id')) for item in group.get('details', []) if item.get('request_detail_id') is not None],
        )

    @classmethod
    def _build_workbench_pending_detail(cls, row: dict) -> PurchaseWorkbenchSplitDetailItemModel:
        biz_type = cls._derive_biz_type(row)
        price_status = cls._resolve_hardware_price_status(row, biz_type=biz_type)
        process_type = None if price_status == 'priced' else 'inquiry_required' if price_status == 'unpriced' else None
        return PurchaseWorkbenchSplitDetailItemModel(
            requestDetailId=int(row.get('detail_id')),
            requestId=int(row.get('request_id')),
            requestNo=row.get('request_no'),
            materialNo=row.get('material_no'),
            materialName=row.get('material_name'),
            specification=row.get('specification'),
            supplierId=None,
            supplierName=None,
            candidateSupplierSummary=None,
            moldId=int(row.get('mold_id')) if row.get('mold_id') is not None else None,
            moldNo=row.get('mold_no'),
            bizType=biz_type,
            priceStatus=price_status,
            priceStatusLabel=cls._price_status_label(price_status),
            processType=process_type,
            processTypeLabel=cls._process_type_label(process_type),
            receiveMode=cls._clean_text(row.get('receive_mode')) or 'company_warehouse',
            quantity=cls._to_number(row.get('quantity')),
            orderedQuantity=cls._to_number(row.get('ordered_quantity')),
            remainingQuantity=cls._to_number(row.get('remaining_quantity')),
            weight=cls._to_number(row.get('weight')),
            unitPrice=float(row.get('unit_price')) if price_status == 'priced' and row.get('unit_price') is not None else None,
            totalAmount=(
                cls._calculate_split_total_price(row, unit_price=float(row.get('unit_price')), biz_type=biz_type)
                if price_status == 'priced' and row.get('unit_price') is not None
                else 0
            ),
        )

    @classmethod
    def _build_split_workbench_row(cls, request_id: int, rows: list[dict]) -> PurchaseWorkbenchSplitRowModel:
        request_no = cls._clean_text(rows[0].get('request_no')) if rows else None
        mold_nos = sorted({cls._clean_text(row.get('mold_no')) for row in rows if cls._clean_text(row.get('mold_no'))})
        hardware_rows = [row for row in rows if cls._is_hardware_biz_type(cls._derive_biz_type(row))]
        price_statuses = [
            cls._resolve_hardware_price_status(row, biz_type=cls._derive_biz_type(row))
            for row in hardware_rows
        ]
        priced_count = len([item for item in price_statuses if item == 'priced'])
        unpriced_count = len([item for item in price_statuses if item == 'unpriced'])
        price_summary = None
        process_summary = None
        split_status_label = '待拆单'
        action_type = 'split'
        if hardware_rows:
            if priced_count and not unpriced_count:
                price_summary = '有价格'
                process_summary = '需人工决策'
                split_status_label = '待供应商决策'
                action_type = 'split'
            elif unpriced_count and not priced_count:
                price_summary = '无价格'
                process_summary = '需先询价'
                split_status_label = '待询价确认'
                action_type = 'inquiry'
            else:
                price_summary = f'有价{priced_count} / 无价{unpriced_count}'
                process_summary = '需拆分处理'
                split_status_label = '待分组处理'
        supplier_names = sorted(
            {
                cls._clean_text(supplier.get('supplier_name'))
                for row in rows
                for supplier in (row.get('candidate_suppliers') or [])
                if cls._clean_text(supplier.get('supplier_name'))
            }
        )
        expected_dates = [row.get('expected_date') or row.get('request_expected_date') for row in rows]
        normalized_expected_dates = [item for item in expected_dates if item is not None]
        return PurchaseWorkbenchSplitRowModel(
            requestId=int(request_id),
            requestNo=request_no,
            moldNo=mold_nos[0] if len(mold_nos) == 1 else '多模具',
            expectedDate=min(normalized_expected_dates) if normalized_expected_dates else None,
            quantity=round(sum(cls._to_number(row.get('remaining_quantity')) for row in rows), 3),
            pendingDetailCount=len(rows),
            supplierSummary='、'.join(supplier_names[:3]) if supplier_names else None,
            splitStatusLabel=split_status_label,
            priceSummary=price_summary,
            processSummary=process_summary,
            actionType=action_type,
            actionLabel={
                'order': '下单处理',
                'inquiry': '询价处理',
                'split': '拆单处理',
            }.get(action_type, '拆单处理'),
        )

    @classmethod
    def _build_overview_node(cls, code: str, status_label: str, status_type: str, history_count: int) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewNodeModel(
            code=code,
            title=cls.OVERVIEW_NODE_TITLES[code],
            statusLabel=status_label,
            statusType=status_type,
            historyCount=int(history_count),
        )

    @staticmethod
    def _request_status_label(status: int | None) -> tuple[str, str]:
        normalized = int(status or 0)
        label = PurchaseStatusRegistry.label_request_status(normalized)
        mapping = {
            PurchaseStatusRegistry.REQUEST_STATUS_PENDING: 'warning',
            PurchaseStatusRegistry.REQUEST_STATUS_APPROVED: 'primary',
            PurchaseStatusRegistry.REQUEST_STATUS_PURCHASING: 'primary',
            PurchaseStatusRegistry.REQUEST_STATUS_FINISHED: 'success',
            PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @staticmethod
    def _order_status_label(status: int | None) -> tuple[str, str]:
        normalized = int(status or 0)
        label = PurchaseStatusRegistry.label_order_status(normalized)
        mapping = {
            PurchaseStatusRegistry.ORDER_STATUS_PENDING: 'warning',
            PurchaseStatusRegistry.ORDER_STATUS_CONFIRMED: 'primary',
            PurchaseStatusRegistry.ORDER_STATUS_PARTIAL_INBOUND: 'primary',
            PurchaseStatusRegistry.ORDER_STATUS_FINISHED: 'success',
            PurchaseStatusRegistry.ORDER_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @staticmethod
    def _delivery_status_label(status: str | None) -> tuple[str, str]:
        normalized = str(status or '').strip()
        label = PurchaseStatusRegistry.label_delivery_status(normalized)
        mapping = {
            PurchaseStatusRegistry.DELIVERY_STATUS_SHIPPING: 'warning',
            PurchaseStatusRegistry.DELIVERY_STATUS_PARTIAL_RECEIVED: 'primary',
            PurchaseStatusRegistry.DELIVERY_STATUS_RECEIVED: 'success',
            PurchaseStatusRegistry.DELIVERY_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @staticmethod
    def _inbound_status_label(status: int | None) -> tuple[str, str]:
        normalized = int(status or 0)
        label = PurchaseStatusRegistry.label_inbound_status(normalized)
        mapping = {
            PurchaseStatusRegistry.INBOUND_STATUS_PENDING: 'warning',
            PurchaseStatusRegistry.INBOUND_STATUS_FINISHED: 'success',
            PurchaseStatusRegistry.INBOUND_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @classmethod
    def _build_request_node(cls, rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        request_rows = {int(row['request_id']): row for row in rows if row.get('request_id') is not None}
        if not request_rows:
            return cls._build_overview_node('request', '未开始', 'info', 0)
        statuses = [int(row.get('request_status') or 0) for row in request_rows.values()]
        if PurchaseStatusRegistry.REQUEST_STATUS_PENDING in statuses:
            label, type_ = ('待审批', 'warning')
        elif PurchaseStatusRegistry.REQUEST_STATUS_PURCHASING in statuses:
            label, type_ = ('采购中', 'primary')
        elif PurchaseStatusRegistry.REQUEST_STATUS_APPROVED in statuses:
            label, type_ = ('已审批', 'primary')
        elif all(status == PurchaseStatusRegistry.REQUEST_STATUS_FINISHED for status in statuses):
            label, type_ = ('已完成', 'success')
        else:
            label, type_ = (
                PurchaseStatusRegistry.label_request_status(PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED),
                'info',
            )
        return cls._build_overview_node('request', label, type_, len(request_rows))

    @classmethod
    def _build_split_node(cls, request_rows: list[dict], order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        request_count = len({int(row['request_id']) for row in request_rows if row.get('request_id') is not None})
        ready_rows = [
            row
            for row in request_rows
            if cls._is_split_candidate(row)
        ]
        ready_request_count = len({int(row['request_id']) for row in ready_rows if row.get('request_id') is not None})
        order_count = len({int(row['order_id']) for row in order_rows if row.get('order_id') is not None})
        if request_count == 0:
            return cls._build_overview_node('split', '未开始', 'info', 0)
        if ready_request_count > 0 and order_count == 0:
            return cls._build_overview_node('split', '待拆单', 'warning', ready_request_count)
        if ready_request_count > 0 and order_count > 0:
            return cls._build_overview_node('split', '部分拆单', 'primary', max(order_count, ready_request_count))
        if order_count > 0:
            return cls._build_overview_node('split', '已拆单', 'success', order_count)
        return cls._build_overview_node('split', '未进入', 'info', request_count)

    @classmethod
    def _build_decision_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not request_rows:
            return cls._build_overview_node('decision', '未开始', 'info', 0)
        total = len(request_rows)
        confirmed = len(
            [
                row
                for row in request_rows
                if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
            ]
        )
        if confirmed == 0:
            return cls._build_overview_node('decision', '待决策', 'warning', total)
        if confirmed < total:
            return cls._build_overview_node('decision', '部分确认', 'primary', total)
        return cls._build_overview_node('decision', '已确认', 'success', total)

    @classmethod
    def _build_pricing_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        confirmed_rows = [
            row
            for row in request_rows
            if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
        ]
        if not confirmed_rows:
            return cls._build_overview_node('pricing', '未开始', 'info', 0)
        priced = len([row for row in confirmed_rows if cls._clean_text(row.get('final_price_source'))])
        if priced == 0:
            return cls._build_overview_node('pricing', '待定价', 'warning', len(confirmed_rows))
        if priced < len(confirmed_rows):
            return cls._build_overview_node('pricing', '部分确认', 'primary', len(confirmed_rows))
        return cls._build_overview_node('pricing', '已确认', 'success', len(confirmed_rows))

    @classmethod
    def _build_order_node(cls, order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not order_rows:
            return cls._build_overview_node('order', '未生成', 'info', 0)
        statuses = {int(row.get('status') or 0) for row in order_rows}
        if statuses == {PurchaseStatusRegistry.ORDER_STATUS_FINISHED}:
            return cls._build_overview_node('order', '已完成', 'success', len(order_rows))
        if statuses == {PurchaseStatusRegistry.ORDER_STATUS_CANCELLED}:
            return cls._build_overview_node('order', '已取消', 'info', len(order_rows))
        if PurchaseStatusRegistry.ORDER_STATUS_PARTIAL_INBOUND in statuses:
            return cls._build_overview_node('order', '部分执行', 'primary', len(order_rows))
        return cls._build_overview_node('order', '已生成', 'primary', len(order_rows))

    @classmethod
    def _build_delivery_node(cls, delivery_rows: list[dict], order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not order_rows:
            return cls._build_overview_node('delivery', '未开始', 'info', 0)
        if not delivery_rows:
            return cls._build_overview_node('delivery', '未发货', 'warning', 0)
        order_count = len({int(row['order_id']) for row in order_rows if row.get('order_id') is not None})
        delivery_order_count = len({int(row['purchase_order_id']) for row in delivery_rows if row.get('purchase_order_id') is not None})
        if delivery_order_count < order_count:
            return cls._build_overview_node('delivery', '部分发货', 'primary', len(delivery_rows))
        return cls._build_overview_node('delivery', '已发货', 'success', len(delivery_rows))

    @classmethod
    def _build_arrival_node(cls, delivery_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not delivery_rows:
            return cls._build_overview_node('arrival', '未开始', 'info', 0)
        statuses = {str(row.get('status') or '') for row in delivery_rows}
        if statuses == {PurchaseStatusRegistry.DELIVERY_STATUS_RECEIVED}:
            return cls._build_overview_node('arrival', '已到货', 'success', len(delivery_rows))
        if PurchaseStatusRegistry.DELIVERY_STATUS_PARTIAL_RECEIVED in statuses:
            return cls._build_overview_node('arrival', '部分到货', 'primary', len(delivery_rows))
        return cls._build_overview_node('arrival', '待到货', 'warning', len(delivery_rows))

    @classmethod
    def _build_inbound_node(cls, inbound_rows: list[dict], delivery_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        inbound_count = len({int(row['inbound_id']) for row in inbound_rows if row.get('inbound_id') is not None})
        if inbound_count == 0:
            if delivery_rows:
                return cls._build_overview_node('inbound', '未入库', 'warning', 0)
            return cls._build_overview_node('inbound', '未开始', 'info', 0)
        statuses = {int(row.get('status') or 0) for row in inbound_rows}
        if statuses == {PurchaseStatusRegistry.INBOUND_STATUS_FINISHED}:
            return cls._build_overview_node('inbound', '已入库', 'success', inbound_count)
        if 0 in statuses:
            return cls._build_overview_node('inbound', '待入库', 'warning', inbound_count)
        return cls._build_overview_node('inbound', '部分入库', 'primary', inbound_count)

    @classmethod
    def _build_exception_node(cls, exception_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not exception_rows:
            return cls._build_overview_node('exception', '正常', 'success', 0)
        open_count = len([row for row in exception_rows if str(row.get('process_status') or '') != 'closed'])
        if open_count > 0:
            return cls._build_overview_node('exception', '异常', 'danger', len(exception_rows))
        return cls._build_overview_node('exception', '已关闭', 'info', len(exception_rows))

    @classmethod
    def _build_overview_history_item(
        cls,
        *,
        item_id: str,
        record_no: str,
        status_label: str,
        event_time,
        summary: str | None,
        path: str,
        query: dict[str, str] | None = None,
    ) -> PurchaseWorkbenchHistoryItemModel:
        return PurchaseWorkbenchHistoryItemModel(
            id=item_id,
            recordNo=record_no,
            statusLabel=status_label,
            eventTime=event_time,
            summary=summary,
            path=path,
            query=query or {},
        )

    @classmethod
    def _find_group_by_key(cls, groups: list[dict], target_group_key: str) -> dict | None:
        for group in groups:
            group_key = group.get('group_key') or cls._build_group_key(
                supplier_id=None,
                mold_id=cls._optional_int(group.get('mold_id')),
                receive_mode=str(group.get('receive_mode') or 'company_warehouse'),
                biz_type=group.get('biz_type'),
                category_name=group.get('category_name'),
                mold_no=group.get('mold_no'),
            )
            if group_key == target_group_key:
                return group
        return None

    @classmethod
    def _apply_group_assignments(
        cls, groups: list[dict], assignments: list[PurchaseWorkbenchGroupAssignmentModel] | list[dict]
    ) -> list[dict]:
        if not assignments:
            return [
                {
                    **group,
                    'delivery_date': (
                        sorted(item for item in (group.get('request_expected_dates') or []) if item is not None)[0]
                        if any(item is not None for item in (group.get('request_expected_dates') or []))
                        else group.get('delivery_date')
                    ),
                }
                for group in groups
            ]
        normalized_groups = [
            {
                **group,
                'details': [dict(item) for item in group.get('details', [])],
            }
            for group in groups
        ]
        detail_lookup: dict[int, tuple[dict, dict]] = {}
        for group in normalized_groups:
            for detail in group.get('details', []):
                request_detail_id = detail.get('request_detail_id')
                if request_detail_id is not None:
                    detail_lookup[int(request_detail_id)] = (group, detail)

        for raw_assignment in assignments:
            assignment = (
                raw_assignment
                if isinstance(raw_assignment, PurchaseWorkbenchGroupAssignmentModel)
                else PurchaseWorkbenchGroupAssignmentModel(**raw_assignment)
            )
            request_detail_id = int(assignment.requestDetailId)
            current_group_detail = detail_lookup.get(request_detail_id)
            if not current_group_detail:
                raise ValueError(f'待拆明细不存在: {request_detail_id}')
            target_group = cls._find_group_by_key(normalized_groups, assignment.targetGroupKey)
            if not target_group:
                raise ValueError(f'目标分组不存在: {assignment.targetGroupKey}')
            source_group, detail = current_group_detail
            if (
                cls._is_hardware_biz_type(detail.get('biz_type'))
                and source_group.get('price_status') != target_group.get('price_status')
            ):
                raise ValueError('五金有价格和无价格明细不能合并到同一拆单组')
            if source_group is target_group:
                if assignment.receiveSiteId is not None:
                    target_group['receive_site_id'] = int(assignment.receiveSiteId)
                    target_group['receive_site_name'] = assignment.receiveSiteName
                    target_group['receive_site_type'] = assignment.receiveSiteType
                    target_group['receive_address_snapshot'] = assignment.receiveAddressSnapshot
                continue
            source_group['details'] = [item for item in source_group.get('details', []) if int(item.get('request_detail_id') or 0) != request_detail_id]
            target_group.setdefault('details', []).append(detail)
            detail['supplier_id'] = target_group['supplier_id']
            detail['supplier_name'] = target_group.get('supplier_name')
            detail['mold_id'] = target_group['mold_id']
            detail['mold_no'] = target_group.get('mold_no')
            detail['receive_mode'] = target_group.get('receive_mode') or 'company_warehouse'
            if assignment.receiveSiteId is not None:
                target_group['receive_site_id'] = int(assignment.receiveSiteId)
                target_group['receive_site_name'] = assignment.receiveSiteName
                target_group['receive_site_type'] = assignment.receiveSiteType
                target_group['receive_address_snapshot'] = assignment.receiveAddressSnapshot
            detail_lookup[request_detail_id] = (target_group, detail)

        recalculated_groups: list[dict] = []
        for group in normalized_groups:
            details = sorted(
                group.get('details', []),
                key=lambda item: (item.get('request_no') or '', int(item.get('request_detail_id') or 0)),
            )
            if not details:
                continue
            request_ids = sorted({int(item['request_id']) for item in details if item.get('request_id') is not None})
            request_nos = sorted({str(item['request_no']) for item in details if item.get('request_no')})
            request_expected_dates = sorted(
                {item['request_expected_date'] for item in details if item.get('request_expected_date') is not None}
            )
            total_amount = round(sum(float(item.get('total_price') or 0) for item in details), 2)
            recalculated_group = {
                **group,
                'details': details,
                'request_ids': request_ids,
                'request_nos': request_nos,
                'request_expected_dates': request_expected_dates,
                'delivery_date': request_expected_dates[0] if request_expected_dates else group.get('delivery_date'),
                'detail_count': len(details),
                'total_quantity': round(sum(float(item.get('remaining_quantity') or 0) for item in details), 3),
                'total_amount': total_amount,
            }
            if recalculated_group.get('price_status') == 'priced' and cls._is_hardware_biz_type(recalculated_group.get('biz_type')):
                recalculated_group['suggested_price'] = total_amount
                recalculated_group['final_confirmed_price'] = None
                recalculated_group['pricing_mode'] = 'hardware_price'
                recalculated_group['pricing_remark'] = 'Hardware price matched during split; pending manual supplier decision'
                recalculated_group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
                recalculated_group['split_status'] = 'pending_supplier_decision'
                recalculated_group['abnormal_flag'] = False
                recalculated_group['abnormal_reason'] = None
                recalculated_group['abnormal_note'] = None
            elif recalculated_group.get('price_status') == 'unpriced' and cls._is_hardware_biz_type(recalculated_group.get('biz_type')):
                recalculated_group['total_amount'] = 0.0
                recalculated_group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
            else:
                recalculated_group['total_amount'] = 0.0
            recalculated_groups.append(recalculated_group)
        return recalculated_groups

    @classmethod
    def _validate_split_groups_have_receive_sites(cls, groups: list[dict]) -> None:
        if not groups:
            raise ValueError('请先为所有拆单分组选择收货点')
        missing_groups = [
            group
            for group in groups
            if group.get('details') and cls._optional_int(group.get('receive_site_id')) is None
        ]
        if missing_groups:
            raise ValueError('请先为所有拆单分组选择收货点')

    @classmethod
    def _build_detail_title(cls, row: dict) -> str:
        material_name = cls._clean_text(row.get('material_name'))
        material_no = cls._clean_text(row.get('material_no'))
        if material_name and material_no:
            return f'{material_name} / {material_no}'
        return material_name or material_no or f"明细#{row.get('detail_id')}"

    @classmethod
    def _build_detail_subtitle(cls, row: dict) -> str | None:
        pieces: list[str] = []
        request_no = cls._clean_text(row.get('request_no'))
        mold_no = cls._clean_text(row.get('mold_no'))
        supplier_name = cls._clean_text(row.get('supplier_name'))
        if request_no:
            pieces.append(f'申请:{request_no}')
        if mold_no:
            pieces.append(f'模具:{mold_no}')
        if supplier_name:
            pieces.append(f'供应商:{supplier_name}')
        return ' | '.join(pieces) if pieces else None

    @classmethod
    def _build_request_item(
        cls,
        row: dict,
        *,
        badge: str | None,
        focus: str,
        action_label: str = '去处理',
    ) -> PurchaseWorkbenchTodoItemModel:
        query = {
            'focus': focus,
            'requestId': str(row.get('request_id') or ''),
            'requestDetailId': str(row.get('detail_id') or ''),
        }
        if focus == 'decision':
            query['autoOpenDecision'] = '1'
        return PurchaseWorkbenchTodoItemModel(
            id=f"request-detail-{row.get('detail_id')}",
            title=cls._build_detail_title(row),
            subtitle=cls._build_detail_subtitle(row),
            badge=badge,
            path='/purchase/request',
            query=query,
            action_label=action_label,
        )

    @classmethod
    async def get_split_workbench_detail_services(cls, db: AsyncSession, request_id: int) -> PurchaseWorkbenchSplitDetailModel:
        detail_rows = await cls._load_request_detail_rows(db, include_all_statuses=True)
        scoped_rows = [row for row in detail_rows if int(row.get('request_id') or 0) == int(request_id)]
        if scoped_rows and not any(cls._is_request_split_allowed(row) for row in scoped_rows):
            raise ValueError('采购申请审批通过后才能进入拆单分组')
        scoped_rows = cls._filter_split_allowed_rows(scoped_rows)
        ordered_quantity_map = await cls._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in scoped_rows if row.get('detail_id') is not None],
        )
        request_rows = cls._decorate_request_rows(scoped_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if cls._is_split_candidate(row)
        ]
        ready_rows = await cls._filter_ungrouped_rows(db, ready_rows)
        ready_rows = await cls._decorate_rule_match_snapshots(db, ready_rows)
        ready_rows = await cls._enrich_hardware_rows_with_split_pricing(db, ready_rows)
        if not ready_rows:
            raise ValueError('当前申请没有可拆单明细')
        candidates = cls._build_split_candidates_from_workbench_rows(ready_rows)
        groups = cls._build_workbench_split_groups(candidates)
        return PurchaseWorkbenchSplitDetailModel(
            requestId=int(request_id),
            requestNo=ready_rows[0].get('request_no'),
            pendingDetails=[cls._build_workbench_pending_detail(row) for row in ready_rows],
            groups=[cls._build_workbench_group_model(group) for group in groups],
        )

    @classmethod
    async def list_split_workbench_rows_services(cls, db: AsyncSession) -> list[PurchaseWorkbenchSplitRowModel]:
        detail_rows = await cls._load_request_detail_rows(db, include_all_statuses=True)
        detail_rows = cls._filter_split_allowed_rows(detail_rows)
        ordered_quantity_map = await cls._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = cls._decorate_request_rows(detail_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if cls._is_split_candidate(row)
        ]
        ready_rows = await cls._filter_ungrouped_rows(db, ready_rows)
        ready_rows = await cls._decorate_rule_match_snapshots(db, ready_rows)
        ready_rows = await cls._enrich_hardware_rows_with_split_pricing(db, ready_rows)
        grouped_rows: dict[int, list[dict]] = {}
        for row in ready_rows:
            request_id = int(row.get('request_id'))
            grouped_rows.setdefault(request_id, []).append(row)
        result = [
            cls._build_split_workbench_row(request_id, rows)
            for request_id, rows in sorted(grouped_rows.items(), key=lambda item: item[0])
        ]
        return result

    @classmethod
    async def list_mold_overview_rows_services(cls, db: AsyncSession) -> list[PurchaseWorkbenchOverviewRowModel]:
        detail_rows = await cls._load_request_detail_rows(db)
        ordered_quantity_map = await cls._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = cls._decorate_request_rows(detail_rows, ordered_quantity_map)
        order_rows = await cls._load_order_overview_rows(db)
        delivery_rows = await cls._load_delivery_overview_rows(db)
        inbound_rows = await cls._load_inbound_overview_rows(db)
        exception_rows = await cls._load_exception_overview_rows(db)

        mold_ids = sorted(
            {
                int(item)
                for item in [
                    *[row.get('mold_id') for row in request_rows],
                    *[row.get('mold_id') for row in order_rows],
                    *[row.get('mold_id') for row in delivery_rows],
                    *[row.get('mold_id') for row in inbound_rows],
                    *[row.get('mold_id') for row in exception_rows],
                ]
                if item is not None
            }
        )
        mold_meta_rows = await cls._load_mold_overview_rows(db, mold_ids)
        mold_meta_map = {int(row['mold_id']): row for row in mold_meta_rows if row.get('mold_id') is not None}

        result: list[PurchaseWorkbenchOverviewRowModel] = []
        for mold_id in mold_ids:
            mold_request_rows = [row for row in request_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_order_rows = [row for row in order_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_delivery_rows = [row for row in delivery_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_inbound_rows = [row for row in inbound_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_exception_rows = [row for row in exception_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_meta = mold_meta_map.get(mold_id, {})
            mold_no = (
                cls._clean_text(mold_meta.get('mold_no'))
                or next((cls._clean_text(row.get('mold_no')) for row in mold_request_rows if cls._clean_text(row.get('mold_no'))), None)
                or next((cls._clean_text(row.get('mold_no')) for row in mold_order_rows if cls._clean_text(row.get('mold_no'))), None)
                or f'模具#{mold_id}'
            )
            project_no = cls._clean_text(mold_meta.get('project_no')) or next(
                (cls._clean_text(row.get('project_no')) for row in mold_order_rows if cls._clean_text(row.get('project_no'))),
                None,
            )
            contract_no = next(
                (cls._clean_text(row.get('contract_no')) for row in mold_order_rows if cls._clean_text(row.get('contract_no'))),
                None,
            )
            nodes = [
                cls._build_request_node(mold_request_rows),
                cls._build_split_node(mold_request_rows, mold_order_rows),
                cls._build_decision_node(mold_request_rows),
                cls._build_pricing_node(mold_request_rows),
                cls._build_order_node(mold_order_rows),
                cls._build_delivery_node(mold_delivery_rows, mold_order_rows),
                cls._build_arrival_node(mold_delivery_rows),
                cls._build_inbound_node(mold_inbound_rows, mold_delivery_rows),
                cls._build_exception_node(mold_exception_rows),
            ]
            result.append(
                PurchaseWorkbenchOverviewRowModel(
                    moldId=mold_id,
                    moldNo=mold_no,
                    projectNo=project_no,
                    contractNo=contract_no,
                    nodes=nodes,
                )
            )
        return result

    @classmethod
    async def get_mold_node_history_services(
        cls, db: AsyncSession, *, mold_id: int, node_code: str
    ) -> PurchaseWorkbenchNodeHistoryModel:
        if node_code not in cls.OVERVIEW_NODE_TITLES:
            raise ValueError(f'不支持的节点: {node_code}')

        if node_code == 'order':
            order_rows = [row for row in await cls._load_order_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            node = cls._build_order_node(order_rows)
            mold_no = next((row.get('mold_no') for row in order_rows if row.get('mold_no')), None)
            items = [
                cls._build_overview_history_item(
                    item_id=f"order-{row.get('order_id')}",
                    record_no=row.get('order_no') or f"采购单#{row.get('order_id')}",
                    status_label=cls._order_status_label(row.get('status'))[0],
                    event_time=row.get('created_at') or row.get('expected_date'),
                    summary='采购订单历史',
                    path='/purchase/order',
                    query={'orderNo': str(row.get('order_no') or '')},
                )
                for row in order_rows
            ]
            return PurchaseWorkbenchNodeHistoryModel(
                moldId=mold_id,
                moldNo=mold_no,
                nodeCode=node_code,
                nodeTitle=cls.OVERVIEW_NODE_TITLES[node_code],
                currentStatusLabel=node.statusLabel,
                historyCount=len(items),
                items=items,
            )

        detail_rows = await cls._load_request_detail_rows(db)
        ordered_quantity_map = await cls._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = [
            row for row in cls._decorate_request_rows(detail_rows, ordered_quantity_map) if int(row.get('mold_id') or 0) == mold_id
        ]
        mold_no = next((row.get('mold_no') for row in request_rows if row.get('mold_no')), None)

        if node_code == 'request':
            request_map = {}
            for row in request_rows:
                request_map.setdefault(int(row['request_id']), []).append(row)
            items = []
            for request_id, rows in request_map.items():
                status_label = cls._request_status_label(rows[0].get('request_status'))[0]
                items.append(
                    cls._build_overview_history_item(
                        item_id=f"request-{request_id}",
                        record_no=rows[0].get('request_no') or f"申请#{request_id}",
                        status_label=status_label,
                        event_time=rows[0].get('approval_time') or rows[0].get('expected_date'),
                        summary=f"明细 {len(rows)} 条",
                        path='/purchase/request',
                        query={'autoOpen': '1', 'requestId': str(request_id)},
                    )
                )
            node = cls._build_request_node(request_rows)
        elif node_code == 'split':
            order_rows = [row for row in await cls._load_order_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            request_map = {}
            for row in request_rows:
                if cls._is_split_candidate(row):
                    request_map.setdefault(int(row['request_id']), []).append(row)
            items = []
            for request_id, rows in request_map.items():
                items.append(
                    cls._build_overview_history_item(
                        item_id=f"split-{request_id}",
                        record_no=rows[0].get('request_no') or f"申请#{request_id}",
                        status_label='待拆单',
                        event_time=rows[0].get('expected_date'),
                        summary=f"待拆明细 {len(rows)} 条",
                        path='/purchase/split-workbench/index',
                        query={'requestId': str(request_id)},
                    )
                )
            node = cls._build_split_node(request_rows, order_rows)
        elif node_code == 'decision':
            items = [
                cls._build_overview_history_item(
                    item_id=f"decision-{row.get('detail_id')}",
                    record_no=row.get('request_no') or f"明细#{row.get('detail_id')}",
                    status_label=
                    '已确认'
                    if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
                    else '待决策',
                    event_time=row.get('approval_time') or row.get('expected_date'),
                    summary=row.get('material_name') or row.get('material_no'),
                    path='/purchase/request',
                    query={'autoOpenDecision': '1', 'requestId': str(row.get('request_id') or '')},
                )
                for row in request_rows
            ]
            node = cls._build_decision_node(request_rows)
        elif node_code == 'pricing':
            items = [
                cls._build_overview_history_item(
                    item_id=f"pricing-{row.get('detail_id')}",
                    record_no=row.get('request_no') or f"明细#{row.get('detail_id')}",
                    status_label='已确认' if cls._clean_text(row.get('final_price_source')) else '待定价',
                    event_time=row.get('approval_time') or row.get('expected_date'),
                    summary=row.get('material_name') or row.get('material_no'),
                    path='/purchase/request',
                    query={'focus': 'pricing', 'requestId': str(row.get('request_id') or '')},
                )
                for row in request_rows
                if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
            ]
            node = cls._build_pricing_node(request_rows)
        elif node_code == 'delivery':
            order_rows = [row for row in await cls._load_order_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            delivery_rows = [row for row in await cls._load_delivery_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"delivery-{row.get('delivery_id')}",
                    record_no=row.get('delivery_no') or f"发货#{row.get('delivery_id')}",
                    status_label=cls._delivery_status_label(str(row.get('status') or ''))[0],
                    event_time=row.get('delivery_time') or row.get('created_at'),
                    summary=row.get('purchase_order_no'),
                    path='/purchase/arrival-confirm',
                    query={'focus': 'arrival', 'deliveryNo': str(row.get('delivery_no') or '')},
                )
                for row in delivery_rows
            ]
            node = cls._build_delivery_node(delivery_rows, order_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in delivery_rows if row.get('mold_no')), None)
        elif node_code == 'arrival':
            delivery_rows = [row for row in await cls._load_delivery_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"arrival-{row.get('delivery_id')}",
                    record_no=row.get('delivery_no') or f"到货#{row.get('delivery_id')}",
                    status_label=cls._delivery_status_label(row.get('status'))[0],
                    event_time=row.get('expected_arrival_time') or row.get('delivery_time') or row.get('created_at'),
                    summary=row.get('purchase_order_no'),
                    path='/purchase/arrival-confirm',
                    query={'focus': 'arrival', 'deliveryNo': str(row.get('delivery_no') or '')},
                )
                for row in delivery_rows
            ]
            node = cls._build_arrival_node(delivery_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in delivery_rows if row.get('mold_no')), None)
        elif node_code == 'inbound':
            delivery_rows = [row for row in await cls._load_delivery_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            inbound_rows = [row for row in await cls._load_inbound_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"inbound-{row.get('inbound_id')}",
                    record_no=row.get('inbound_no') or f"入库#{row.get('inbound_id')}",
                    status_label=cls._inbound_status_label(row.get('status'))[0],
                    event_time=row.get('inbound_date') or row.get('created_at'),
                    summary=row.get('order_no'),
                    path='/warehouse/inbound',
                    query={'autoOpen': '1', 'inboundId': str(row.get('inbound_id') or '')},
                )
                for row in inbound_rows
            ]
            node = cls._build_inbound_node(inbound_rows, delivery_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in inbound_rows if row.get('mold_no')), None)
        elif node_code == 'exception':
            exception_rows = [row for row in await cls._load_exception_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"exception-{row.get('exception_id')}",
                    record_no=row.get('purchase_order_no') or f"异常#{row.get('exception_id')}",
                    status_label='已关闭' if str(row.get('process_status') or '') == 'closed' else '异常处理中',
                    event_time=row.get('created_at'),
                    summary=row.get('material_name'),
                    path='/purchase/supplierDeliveryException',
                    query={'focus': 'exception', 'purchaseOrderNo': str(row.get('purchase_order_no') or '')},
                )
                for row in exception_rows
            ]
            node = cls._build_exception_node(exception_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in exception_rows if row.get('mold_no')), None)
        else:
            items = []
            node = cls._build_overview_node(node_code, '未开始', 'info', 0)

        return PurchaseWorkbenchNodeHistoryModel(
            moldId=mold_id,
            moldNo=mold_no,
            nodeCode=node_code,
            nodeTitle=cls.OVERVIEW_NODE_TITLES[node_code],
            currentStatusLabel=node.statusLabel,
            historyCount=len(items),
            items=items,
        )

    @classmethod
    async def confirm_split_workbench_services(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        assignments: list[PurchaseWorkbenchGroupAssignmentModel] | list[dict] | None = None,
        operator_id: int | None = None,
        operator_name: str | None = None,
        auto_route: bool = True,
    ) -> PurchaseDecisionSplitSubmitResultModel:
        detail_rows = await cls._load_request_detail_rows(db, include_all_statuses=True)
        scoped_rows = [row for row in detail_rows if int(row.get('request_id') or 0) == int(request_id)]
        if scoped_rows and not any(cls._is_request_split_allowed(row) for row in scoped_rows):
            raise ValueError('采购申请审批通过后才能进入拆单分组')
        scoped_rows = cls._filter_split_allowed_rows(scoped_rows)
        ordered_quantity_map = await cls._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in scoped_rows if row.get('detail_id') is not None],
        )
        request_rows = cls._decorate_request_rows(scoped_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if cls._is_split_candidate(row)
        ]
        ready_rows = await cls._filter_ungrouped_rows(db, ready_rows)
        ready_rows = await cls._decorate_rule_match_snapshots(db, ready_rows)
        ready_rows = await cls._enrich_hardware_rows_with_split_pricing(db, ready_rows)
        if not ready_rows:
            raise ValueError('当前申请没有可拆单明细')
        candidates = cls._build_split_candidates_from_workbench_rows(ready_rows)
        groups = cls._build_workbench_split_groups(candidates)
        final_groups = cls._apply_group_assignments(groups, assignments or [])
        cls._validate_split_groups_have_receive_sites(final_groups)
        persisted_groups = []
        for group in final_groups:
            persisted_groups.append(
                await PurchaseRequestSplitGroupDao.create_group(
                    db,
                    request_id=request_id,
                    group=group,
                    operator_id=operator_id,
                )
            )
        candidate_payloads_by_group_id = await cls._persist_group_supplier_candidates(
            db,
            request_id=request_id,
            groups=final_groups,
            persisted_groups=persisted_groups,
            operator_id=operator_id,
        )
        if not isinstance(candidate_payloads_by_group_id, dict):
            candidate_payloads_by_group_id = {}
        await db.commit()
        auto_route_results = []
        if auto_route:
            # Agent 会在后续流程中路由/派单；ERP 页面默认仍保持一键拆单自动路由。
            auto_route_results = await cls._auto_route_confirmed_split_groups(
                db,
                groups=final_groups,
                persisted_groups=persisted_groups,
                candidate_payloads_by_group_id=candidate_payloads_by_group_id or {},
                operator_id=operator_id,
                operator_name=operator_name,
            )
        return PurchaseDecisionSplitSubmitResultModel(
            request_id=int(request_id),
            group_count=len(persisted_groups),
            groups=[
                PurchaseDecisionSubmitGroupModel(
                    group_id=int(item['id']) if isinstance(item, dict) else int(item.id),
                    group_no=str(item['group_no']) if isinstance(item, dict) else str(item.group_no),
                )
                for item in persisted_groups
            ],
            auto_route_results=auto_route_results,
        )

    @classmethod
    async def _load_arrival_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('delivery_id'),
                    PurchaseSupplierDelivery.delivery_no.label('delivery_no'),
                    PurchaseSupplierDelivery.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDelivery.partner_name.label('partner_name'),
                    PurchaseSupplierDelivery.delivery_qty.label('delivery_qty'),
                    PurchaseSupplierDelivery.received_qty.label('received_qty'),
                    PurchaseSupplierDelivery.return_qty.label('return_qty'),
                    PurchaseSupplierDelivery.expected_arrival_time.label('expected_arrival_time'),
                    PurchaseSupplierDelivery.status.label('status'),
                )
                .where(
                    PurchaseSupplierDelivery.is_deleted == 0,
                    PurchaseSupplierDelivery.status.in_(
                        (
                            PurchaseStatusRegistry.DELIVERY_STATUS_SHIPPING,
                            PurchaseStatusRegistry.DELIVERY_STATUS_PARTIAL_RECEIVED,
                        )
                    ),
                )
                .order_by(
                    PurchaseSupplierDelivery.expected_arrival_time.asc().nullslast(),
                    PurchaseSupplierDelivery.id.desc(),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_arrival_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        pending_qty = round(
            max(
                cls._to_number(row.get('delivery_qty'))
                - cls._to_number(row.get('received_qty'))
                - cls._to_number(row.get('return_qty')),
                0,
            ),
            3,
        )
        subtitle_pieces: list[str] = []
        purchase_order_no = cls._clean_text(row.get('purchase_order_no'))
        partner_name = cls._clean_text(row.get('partner_name'))
        if purchase_order_no:
            subtitle_pieces.append(f'采购单:{purchase_order_no}')
        if partner_name:
            subtitle_pieces.append(f'供应商:{partner_name}')
        return PurchaseWorkbenchTodoItemModel(
            id=f"delivery-{row.get('delivery_id')}",
            title=cls._clean_text(row.get('delivery_no')) or f"发货单#{row.get('delivery_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge=f'待处理 {pending_qty:g}',
            path='/purchase/arrival-confirm',
            query={
                'focus': 'arrival',
                'deliveryNo': cls._clean_text(row.get('delivery_no')) or '',
            },
            action_label='去跟进',
        )

    @classmethod
    async def _load_exception_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryException.id.label('exception_id'),
                    PurchaseSupplierDeliveryException.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDeliveryException.partner_name.label('partner_name'),
                    PurchaseSupplierDeliveryException.material_name.label('material_name'),
                    PurchaseSupplierDeliveryException.exception_qty.label('exception_qty'),
                    PurchaseSupplierDeliveryException.exception_type.label('exception_type'),
                    PurchaseSupplierDeliveryException.process_status.label('process_status'),
                )
                .where(PurchaseSupplierDeliveryException.process_status != 'closed')
                .order_by(PurchaseSupplierDeliveryException.created_at.desc(), PurchaseSupplierDeliveryException.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_design_change_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    DesignChange.id.label('change_id'),
                    DesignChange.change_no.label('change_no'),
                    DesignChange.change_name.label('change_name'),
                    DesignChange.status.label('status'),
                    DesignChange.mold_id.label('mold_id'),
                    DesignChange.mold_no.label('mold_no'),
                    DesignChange.created_at.label('created_at'),
                )
                .where(
                    DesignChange.is_deleted == 0,
                    DesignChange.status.in_(cls.OPEN_DESIGN_CHANGE_STATUSES),
                )
                .order_by(DesignChange.created_at.desc().nullslast(), DesignChange.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_delivery_change_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    DeliveryChange.id.label('change_id'),
                    DeliveryChange.change_no.label('change_no'),
                    DeliveryChange.change_type.label('change_type'),
                    DeliveryChange.status.label('status'),
                    DeliveryChange.target_type.label('target_type'),
                    DeliveryChange.target_no.label('target_no'),
                    DeliveryChange.target_name.label('target_name'),
                    DeliveryChange.created_at.label('created_at'),
                )
                .where(
                    DeliveryChange.is_deleted == 0,
                    DeliveryChange.status.in_(cls.OPEN_DELIVERY_CHANGE_STATUSES),
                )
                .order_by(DeliveryChange.created_at.desc().nullslast(), DeliveryChange.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_supplement_request_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseRequest.id.label('request_id'),
                    PurchaseRequest.request_no.label('request_no'),
                    PurchaseRequest.request_type.label('request_type'),
                    PurchaseRequest.source_type.label('source_type'),
                    PurchaseRequest.change_reason_type.label('change_reason_type'),
                    PurchaseRequest.change_reason_text.label('change_reason_text'),
                    PurchaseRequest.abnormal_flag.label('abnormal_flag'),
                    PurchaseRequest.abnormal_reason.label('abnormal_reason'),
                    PurchaseRequest.created_at.label('created_at'),
                    func.max(PurchaseRequestDetail.mold_id).label('mold_id'),
                    func.max(PurchaseRequestDetail.mold_no).label('mold_no'),
                )
                .select_from(PurchaseRequest)
                .join(PurchaseRequestDetail, PurchaseRequestDetail.request_id == PurchaseRequest.id, isouter=True)
                .where(
                    PurchaseRequest.is_deleted == 0,
                    PurchaseRequest.request_type.in_(cls.SUPPLEMENT_REQUEST_TYPES),
                    PurchaseRequest.status.in_(cls.SUPPLEMENT_REQUEST_STATUSES),
                )
                .group_by(
                    PurchaseRequest.id,
                    PurchaseRequest.request_no,
                    PurchaseRequest.request_type,
                    PurchaseRequest.source_type,
                    PurchaseRequest.change_reason_type,
                    PurchaseRequest.change_reason_text,
                    PurchaseRequest.abnormal_flag,
                    PurchaseRequest.abnormal_reason,
                    PurchaseRequest.created_at,
                )
                .order_by(PurchaseRequest.created_at.desc().nullslast(), PurchaseRequest.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_exception_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        subtitle_pieces: list[str] = []
        purchase_order_no = cls._clean_text(row.get('purchase_order_no'))
        partner_name = cls._clean_text(row.get('partner_name'))
        if purchase_order_no:
            subtitle_pieces.append(f'采购单:{purchase_order_no}')
        if partner_name:
            subtitle_pieces.append(f'供应商:{partner_name}')
        exception_qty = cls._to_number(row.get('exception_qty'))
        return PurchaseWorkbenchTodoItemModel(
            id=f"exception-{row.get('exception_id')}",
            title=cls._clean_text(row.get('material_name')) or f"异常#{row.get('exception_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge=f'异常 {exception_qty:g}',
            path='/purchase/supplierDeliveryException',
            query={
                'focus': 'exception',
                'purchaseOrderNo': cls._clean_text(row.get('purchase_order_no')) or '',
            },
            action_label='去处理',
        )

    @staticmethod
    def _design_change_status_label(status: int | None) -> str:
        mapping = {
            1: '草稿',
            2: '待评审',
            3: '待确认',
            4: '执行中',
            5: '已完成',
            6: '已取消',
        }
        try:
            normalized = int(status or 0)
        except (TypeError, ValueError):
            normalized = 0
        return mapping.get(normalized, str(status or '-'))

    @staticmethod
    def _delivery_change_status_label(status: str | None) -> str:
        mapping = {
            'draft': '草稿',
            'pending': '待审批',
            'approved': '已通过',
            'rejected': '已拒绝',
            'processing': '处理中',
            'closed': '已关闭',
            'cancelled': '已取消',
        }
        normalized = str(status or '').strip()
        return mapping.get(normalized, normalized or '-')

    @classmethod
    def _build_design_change_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        mold_no = cls._clean_text(row.get('mold_no'))
        subtitle = f'模具:{mold_no}' if mold_no else None
        return PurchaseWorkbenchTodoItemModel(
            id=f"design-change-{row.get('change_id')}",
            title=cls._clean_text(row.get('change_name')) or cls._clean_text(row.get('change_no')) or f"设变#{row.get('change_id')}",
            subtitle=subtitle,
            badge=cls._design_change_status_label(row.get('status')),
            path='/designChange/apply',
            query={
                'focus': 'design-change',
                'changeNo': cls._clean_text(row.get('change_no')) or '',
            },
            action_label='去复核',
        )

    @classmethod
    def _build_delivery_change_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        target_text = cls._clean_text(row.get('target_no')) or cls._clean_text(row.get('target_name'))
        return PurchaseWorkbenchTodoItemModel(
            id=f"delivery-change-{row.get('change_id')}",
            title=cls._clean_text(row.get('change_no')) or f"交期变更#{row.get('change_id')}",
            subtitle=target_text,
            badge=cls._delivery_change_status_label(row.get('status')),
            path='/system/deliveryChange',
            query={
                'focus': 'delivery-change',
                'changeNo': cls._clean_text(row.get('change_no')) or '',
            },
            action_label='去处理',
        )

    @classmethod
    def _build_supplement_request_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        subtitle_pieces: list[str] = []
        mold_no = cls._clean_text(row.get('mold_no'))
        reason = cls._clean_text(row.get('change_reason_text')) or cls._clean_text(row.get('abnormal_reason'))
        if mold_no:
            subtitle_pieces.append(f'模具:{mold_no}')
        if reason:
            subtitle_pieces.append(reason)
        return PurchaseWorkbenchTodoItemModel(
            id=f"supplement-request-{row.get('request_id')}",
            title=cls._clean_text(row.get('request_no')) or f"补采申请#{row.get('request_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge='旁路补采',
            path='/purchase/request',
            query={
                'focus': 'supplement',
                'requestId': str(row.get('request_id') or ''),
                'autoOpen': '1',
            },
            action_label='去跟进',
        )

    @classmethod
    async def get_summary_services(cls, db: AsyncSession) -> PurchaseWorkbenchSummaryModel:
        detail_rows = await cls._load_request_detail_rows(db)
        ordered_quantity_map = await cls._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = cls._decorate_request_rows(detail_rows, ordered_quantity_map)
        request_rows = await cls._enrich_rows_with_split_pricing(db, request_rows)

        pending_decision_rows = [
            row
            for row in request_rows
            if not cls._has_split_supplier(row) and row.get('remaining_quantity', 0) > 0
        ]
        ready_split_rows = [
            row
            for row in request_rows
            if cls._is_split_candidate(row)
        ]
        pending_pricing_rows = [
            row
            for row in ready_split_rows
            if not cls._clean_text(row.get('final_price_source'))
        ]

        arrival_rows = await cls._load_arrival_rows(db)
        exception_rows = await cls._load_exception_rows(db)
        design_change_rows = await cls._load_design_change_rows(db)
        delivery_change_rows = await cls._load_delivery_change_rows(db)
        supplement_request_rows = await cls._load_supplement_request_rows(db)
        enhancement_items = [
            *[cls._build_design_change_item(row) for row in design_change_rows],
            *[cls._build_delivery_change_item(row) for row in delivery_change_rows],
            *[cls._build_supplement_request_item(row) for row in supplement_request_rows],
            *[cls._build_exception_item(row) for row in exception_rows],
        ]

        metrics = [
            PurchaseWorkbenchMetricModel(
                code='pending_split',
                title='待拆单',
                count=len(ready_split_rows),
                description='已确认最终供应商、仍有剩余可下单数量的采购明细',
                path='/purchase/request',
                query={'focus': 'split'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_decision',
                title='待供应商决策',
                count=len(pending_decision_rows),
                description='已审批采购申请中尚未确认最终供应商的采购明细',
                path='/purchase/request',
                query={'focus': 'decision'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_pricing',
                title='待定价确认',
                count=len(pending_pricing_rows),
                description='已确认供应商但尚未补充定价来源的采购明细',
                path='/purchase/request',
                query={'focus': 'pricing'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_arrival',
                title='待到货确认',
                count=len(arrival_rows),
                description='供应商已发货、待到货确认或部分到货确认的发货单',
                path='/purchase/arrival-confirm',
                query={'focus': 'arrival'},
            ),
            PurchaseWorkbenchMetricModel(
                code='open_exception',
                title='待跟进异常记录',
                count=len(exception_rows),
                description='尚未关闭的发货异常或退回记录',
                path='/purchase/supplierDeliveryException',
                query={'focus': 'exception'},
            ),
            PurchaseWorkbenchMetricModel(
                code='open_enhancement',
                title='流程增强待办',
                count=len(enhancement_items),
                description='异常旁路、设计变更、追加采购、交期变更等事项，挂回既有采购主链处理',
                path='/purchase/workbench',
                query={'focus': 'enhancement'},
            ),
        ]

        return PurchaseWorkbenchSummaryModel(
            generatedAt=datetime.now(),
            metrics=metrics,
            decisionItems=[
                cls._build_request_item(row, badge=f"待决策 {row.get('remaining_quantity', 0):g}", focus='decision')
                for row in pending_decision_rows[:8]
            ],
            splitItems=[
                cls._build_request_item(row, badge=f"待拆单 {row.get('remaining_quantity', 0):g}", focus='split', action_label='去拆单')
                for row in ready_split_rows[:8]
            ],
            pricingItems=[
                cls._build_request_item(row, badge='待定价', focus='pricing', action_label='去确认')
                for row in pending_pricing_rows[:8]
            ],
            arrivalItems=[cls._build_arrival_item(row) for row in arrival_rows[:8]],
            exceptionItems=[cls._build_exception_item(row) for row in exception_rows[:8]],
            enhancementItems=enhancement_items[:8],
        )
