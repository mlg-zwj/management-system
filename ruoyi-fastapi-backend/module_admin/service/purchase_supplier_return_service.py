from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.material_batch_dao import MaterialBatchDao
from module_admin.dao.material_stock_flow_dao import MaterialStockFlowDao
from module_admin.dao.purchase_supplier_delivery_dao import PurchaseSupplierDeliveryExceptionDao
from module_admin.dao.purchase_supplier_return_dao import PurchaseSupplierReturnDao
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_stock_flow_do import MaterialStockFlow
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturnDetail
from module_admin.entity.vo.purchase_supplier_return_vo import (
    PurchaseSupplierReturnCreateModel,
    PurchaseSupplierReturnCreateResultModel,
    PurchaseSupplierReturnDetailModel,
    PurchaseSupplierReturnModel,
    PurchaseSupplierReturnSummaryLineModel,
    PurchaseSupplierReturnSummaryModel,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryExceptionModel
from module_admin.service.material_inbound_service import MaterialInboundService
from module_admin.service.material_stock_flow_service import MaterialStockFlowService


class PurchaseSupplierReturnService:
    STATUS_CONFIRMED = 'confirmed'
    BUSINESS_SUPPLIER_RETURN = 'supplier_return'

    @staticmethod
    def _to_decimal(value) -> Decimal:
        if value in (None, ''):
            return Decimal('0')
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    @classmethod
    def _to_float(cls, value) -> float:
        return float(cls._to_decimal(value).quantize(Decimal('0.001')))

    @staticmethod
    def _clean_text(value) -> str:
        return str(value or '').strip()

    @classmethod
    def _effective_inbound_qty(cls, detail: MaterialInboundDetail) -> Decimal:
        qualified_qty = cls._to_decimal(getattr(detail, 'qualified_quantity', None))
        inbound_qty = cls._to_decimal(getattr(detail, 'inbound_quantity', None))
        return qualified_qty if qualified_qty > 0 else inbound_qty

    @classmethod
    async def _get_inbound(cls, db: AsyncSession, inbound_id: int) -> MaterialInbound:
        inbound = (
            await db.execute(select(MaterialInbound).where(MaterialInbound.id == int(inbound_id)))
        ).scalars().first()
        if not inbound:
            raise ValueError('入库单不存在')
        if int(inbound.status or 0) != 1:
            raise ValueError('只有已确认入库的单据才能发起供应商退货')
        return inbound

    @classmethod
    async def _get_inbound_details(cls, db: AsyncSession, inbound_id: int) -> list[MaterialInboundDetail]:
        rows = await db.execute(
            select(MaterialInboundDetail)
            .where(MaterialInboundDetail.inbound_id == int(inbound_id))
            .order_by(MaterialInboundDetail.id.asc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def _get_batch_by_inbound_detail_id_for_update(
        cls,
        db: AsyncSession,
        inbound_detail_id: int,
    ) -> MaterialBatch | None:
        row = await db.execute(
            select(MaterialBatch)
            .where(MaterialBatch.inbound_detail_id == int(inbound_detail_id))
            .order_by(MaterialBatch.id.asc())
            .with_for_update()
        )
        return row.scalars().first()

    @classmethod
    def _return_detail_to_model(
        cls,
        detail: PurchaseSupplierReturnDetail,
    ) -> PurchaseSupplierReturnDetailModel:
        return PurchaseSupplierReturnDetailModel.model_validate(detail, from_attributes=True)

    @classmethod
    async def get_summary_services(cls, db: AsyncSession, inbound_id: int) -> PurchaseSupplierReturnSummaryModel:
        inbound = await cls._get_inbound(db, inbound_id)
        details = await cls._get_inbound_details(db, inbound_id)
        detail_ids = [int(item.id) for item in details if item.id is not None]
        returned_map = await PurchaseSupplierReturnDao.get_returned_summary_by_inbound_detail_ids(db, detail_ids)
        batch_rows = (
            await db.execute(select(MaterialBatch).where(MaterialBatch.inbound_detail_id.in_(detail_ids)))
        ).scalars().all() if detail_ids else []
        batch_map = {int(item.inbound_detail_id): item for item in batch_rows if item.inbound_detail_id is not None}

        lines: list[PurchaseSupplierReturnSummaryLineModel] = []
        for detail in details:
            if detail.id is None:
                continue
            detail_id = int(detail.id)
            inbound_qty = cls._effective_inbound_qty(detail)
            returned_qty = cls._to_decimal(returned_map.get(detail_id, {}).get('returned_qty'))
            batch = batch_map.get(detail_id)
            batch_remaining_qty = cls._to_decimal(getattr(batch, 'remaining_quantity', 0))
            gross_returnable_qty = max(inbound_qty - returned_qty, Decimal('0'))
            returnable_qty = min(gross_returnable_qty, batch_remaining_qty)
            lines.append(
                PurchaseSupplierReturnSummaryLineModel(
                    inbound_detail_id=detail_id,
                    material_id=getattr(detail, 'material_id', None),
                    material_no=getattr(detail, 'material_no', None),
                    material_name=getattr(detail, 'material_name', None),
                    batch_no=getattr(batch, 'batch_no', None) or getattr(detail, 'batch_no', None),
                    inbound_qty=cls._to_float(inbound_qty),
                    batch_remaining_qty=cls._to_float(batch_remaining_qty),
                    returned_qty=cls._to_float(returned_qty),
                    returnable_qty=cls._to_float(returnable_qty),
                )
            )

        return_headers = await PurchaseSupplierReturnDao.list_returns_by_inbound_id(db, inbound_id)
        return_models: list[PurchaseSupplierReturnModel] = []
        for header in return_headers:
            header_model = PurchaseSupplierReturnModel.model_validate(header, from_attributes=True)
            header_details = await PurchaseSupplierReturnDao.list_details_by_return_id(db, int(header.id))
            header_model.details = [cls._return_detail_to_model(item) for item in header_details]
            return_models.append(header_model)

        return PurchaseSupplierReturnSummaryModel(
            inbound_id=int(inbound_id),
            inbound_no=getattr(inbound, 'inbound_no', None),
            returnable_total_qty=cls._to_float(sum(cls._to_decimal(item.returnable_qty) for item in lines)),
            returned_total_qty=cls._to_float(sum(cls._to_decimal(item.returned_qty) for item in lines)),
            lines=lines,
            returns=return_models,
        )

    @classmethod
    async def create_return_services(
        cls,
        db: AsyncSession,
        inbound_id: int,
        payload: PurchaseSupplierReturnCreateModel,
        *,
        operator_id: int | None,
        operator_name: str | None,
    ) -> PurchaseSupplierReturnCreateResultModel:
        inbound = await cls._get_inbound(db, inbound_id)
        details = await cls._get_inbound_details(db, inbound_id)
        detail_map = {int(item.id): item for item in details if item.id is not None}
        if not payload.details:
            raise ValueError('请至少填写一条退货明细')

        returned_map = await PurchaseSupplierReturnDao.get_returned_summary_by_inbound_detail_ids(
            db,
            [int(item.inbound_detail_id) for item in payload.details],
        )
        return_no = await PurchaseSupplierReturnDao.generate_return_no(db)
        now = datetime.now()
        header = await PurchaseSupplierReturnDao.add_return(
            db,
            {
                'return_no': return_no,
                'inbound_id': int(inbound_id),
                'inbound_no': getattr(inbound, 'inbound_no', None),
                'order_id': getattr(inbound, 'order_id', None),
                'order_no': getattr(inbound, 'order_no', None),
                'supplier_id': getattr(inbound, 'partner_id', None),
                'supplier_name': getattr(inbound, 'partner_name', None),
                'status': cls.STATUS_CONFIRMED,
                'returned_at': now,
                'created_by': operator_id,
                'updated_by': operator_id,
                'remark': cls._clean_text(payload.remark) or None,
                'created_at': now,
                'updated_at': now,
                'is_deleted': 0,
            },
        )

        affected_material_ids: set[int] = set()
        supplier_delivery_ids: set[int] = set()
        synced_order_detail_ids: set[int] = set()
        for item in payload.details:
            detail = detail_map.get(int(item.inbound_detail_id))
            if detail is None:
                raise ValueError(f'入库明细不存在或不属于当前入库单: {item.inbound_detail_id}')
            if detail.supplier_delivery_id is None or detail.supplier_delivery_detail_id is None:
                raise ValueError(f'入库明细[{item.inbound_detail_id}]未关联供应商发货明细，不能按供应商退货处理')

            return_qty = cls._to_decimal(item.return_qty)
            inbound_qty = cls._effective_inbound_qty(detail)
            already_returned_qty = cls._to_decimal(
                returned_map.get(int(item.inbound_detail_id), {}).get('returned_qty')
            )
            remaining_returnable_qty = max(inbound_qty - already_returned_qty, Decimal('0'))
            batch = await cls._get_batch_by_inbound_detail_id_for_update(db, int(item.inbound_detail_id))
            if not batch:
                raise ValueError(f'入库明细[{item.inbound_detail_id}]没有可退批次库存')
            batch_remaining_qty = cls._to_decimal(getattr(batch, 'remaining_quantity', 0))
            returnable_qty = min(remaining_returnable_qty, batch_remaining_qty)
            if return_qty <= 0:
                raise ValueError('退货数量必须大于0')
            if return_qty > returnable_qty:
                raise ValueError(
                    f'物料[{detail.material_name or detail.material_no or item.inbound_detail_id}]退货数量不能超过可退数量{returnable_qty:g}'
                )

            next_remaining_qty = batch_remaining_qty - return_qty
            next_unassigned_qty = max(cls._to_decimal(getattr(batch, 'unassigned_quantity', 0)) - return_qty, Decimal('0'))
            assigned_qty = cls._to_decimal(getattr(batch, 'assigned_quantity', 0))
            if next_unassigned_qty <= 0 and next_remaining_qty > 0:
                assigned_qty = min(assigned_qty, next_remaining_qty)
            await MaterialBatchDao.update_material_batch_values(
                db,
                int(batch.id),
                {
                    'remaining_quantity': next_remaining_qty,
                    'unassigned_quantity': next_unassigned_qty,
                    'assigned_quantity': assigned_qty,
                    'status': 'depleted' if next_remaining_qty <= 0 else 'available',
                    'updated_at': now,
                },
            )

            return_detail = await PurchaseSupplierReturnDao.add_return_detail(
                db,
                {
                    'return_id': int(header.id),
                    'inbound_id': int(inbound_id),
                    'inbound_detail_id': int(detail.id),
                    'material_batch_id': int(batch.id),
                    'batch_no': getattr(batch, 'batch_no', None) or getattr(detail, 'batch_no', None),
                    'supplier_delivery_id': getattr(detail, 'supplier_delivery_id', None),
                    'supplier_delivery_detail_id': getattr(detail, 'supplier_delivery_detail_id', None),
                    'order_id': getattr(detail, 'order_id', None),
                    'order_no': getattr(detail, 'order_no', None),
                    'order_detail_id': getattr(detail, 'order_detail_id', None),
                    'material_id': getattr(detail, 'material_id', None),
                    'material_no': getattr(detail, 'material_no', None),
                    'material_name': getattr(detail, 'material_name', None),
                    'specification': getattr(detail, 'specification', None),
                    'unit': getattr(detail, 'unit', None),
                    'inbound_qty': inbound_qty,
                    'return_qty': return_qty,
                    'reissued_qty': Decimal('0'),
                    'unit_price': getattr(detail, 'unit_price', None),
                    'mold_id': getattr(detail, 'mold_id', None),
                    'mold_no': getattr(detail, 'mold_no', None),
                    'part_id': getattr(detail, 'part_id', None),
                    'part_name': getattr(detail, 'part_name', None),
                    'warehouse': getattr(inbound, 'warehouse', None),
                    'reason': cls._clean_text(item.reason) or None,
                    'remark': cls._clean_text(item.remark) or None,
                    'created_at': now,
                    'updated_at': now,
                },
            )
            await MaterialStockFlowDao.add(
                db,
                MaterialStockFlow(
                    flow_no=await MaterialStockFlowService._generate_flow_no(db, 'MSO'),
                    flow_type=MaterialStockFlowService.FLOW_OUTBOUND,
                    business_type=cls.BUSINESS_SUPPLIER_RETURN,
                    outbound_flag='supplier_return',
                    source_type='purchase_supplier_return',
                    source_id=int(header.id),
                    source_no=return_no,
                    source_line_id=int(return_detail.id),
                    material_id=getattr(detail, 'material_id', None),
                    material_no=getattr(detail, 'material_no', None),
                    material_name=getattr(detail, 'material_name', None),
                    specification=getattr(detail, 'specification', None),
                    unit=getattr(detail, 'unit', None),
                    quantity=return_qty,
                    supplier_id=getattr(inbound, 'partner_id', None),
                    supplier_name=getattr(inbound, 'partner_name', None),
                    order_id=getattr(detail, 'order_id', None),
                    order_no=getattr(detail, 'order_no', None),
                    mold_no=getattr(detail, 'mold_no', None),
                    part_name=getattr(detail, 'part_name', None),
                    operator_id=operator_id,
                    operator_name=operator_name,
                    flow_time=now,
                    remark=cls._clean_text(item.reason) or cls._clean_text(payload.remark) or 'supplier return',
                ),
            )
            await PurchaseSupplierDeliveryExceptionDao.add(
                db,
                PurchaseSupplierDeliveryExceptionModel(
                    delivery_id=getattr(detail, 'supplier_delivery_id', None),
                    delivery_detail_id=getattr(detail, 'supplier_delivery_detail_id', None),
                    purchase_order_id=getattr(detail, 'order_id', None),
                    purchase_order_no=getattr(detail, 'order_no', None),
                    purchase_order_detail_id=getattr(detail, 'order_detail_id', None),
                    partner_id=getattr(inbound, 'partner_id', None),
                    partner_name=getattr(inbound, 'partner_name', None),
                    material_id=getattr(detail, 'material_id', None),
                    material_no=getattr(detail, 'material_no', None),
                    material_name=getattr(detail, 'material_name', None),
                    exception_qty=cls._to_float(return_qty),
                    exception_type='post_inbound_return',
                    remark=cls._clean_text(item.reason) or f'入库后退货，退货单 {return_no}',
                    process_status='created',
                    created_by=operator_id,
                    created_at=now,
                ),
            )
            if detail.material_id is not None:
                affected_material_ids.add(int(detail.material_id))
            if detail.supplier_delivery_id is not None:
                supplier_delivery_ids.add(int(detail.supplier_delivery_id))
            if detail.order_detail_id is not None:
                synced_order_detail_ids.add(int(detail.order_detail_id))

        await MaterialInboundService._refresh_material_stock(db, affected_material_ids)
        await MaterialInboundService._sync_purchase_order_tracking(db, synced_order_detail_ids)
        if supplier_delivery_ids:
            from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

            await PurchaseSupplierDeliveryService.sync_delivery_tracking(db, supplier_delivery_ids)
        await db.commit()
        return PurchaseSupplierReturnCreateResultModel(return_id=int(header.id), return_no=return_no)
