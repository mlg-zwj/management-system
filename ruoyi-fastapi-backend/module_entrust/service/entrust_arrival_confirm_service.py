from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_entrust.entity.do.entrust_do import (
    EntrustOutsourceOrder,
    EntrustProductShipment,
    EntrustProductShipmentLine,
    EntrustProject,
    EntrustSupplier,
)
from module_entrust.entity.vo.entrust_arrival_confirm_vo import (
    EntrustArrivalConfirmDetailItemModel,
    EntrustArrivalConfirmDetailModel,
    EntrustArrivalConfirmPageQueryModel,
    EntrustArrivalConfirmRowModel,
    EntrustArrivalConfirmSubmitModel,
    EntrustArrivalConfirmSubmitResultModel,
    EntrustInboundConfirmModel,
    EntrustInboundConfirmResultModel,
)
from module_entrust.service.order_fulfillment_constants import ORDER_STATUS_OPEN
from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
from utils.page_util import PageUtil

_OUTSOURCE_LABELS = {
    'part': '零件委外',
    'operation': '工序委外',
}

_ARRIVAL_LABELS = {
    'pending_arrival_confirm': '待到货确认',
    'partial_arrival_confirmed': '部分到货确认',
    'arrival_confirmed': '到货确认完成',
}


class EntrustArrivalConfirmService:
    ARRIVAL_PENDING = 'pending_arrival_confirm'
    ARRIVAL_PARTIAL = 'partial_arrival_confirmed'
    ARRIVAL_CONFIRMED = 'arrival_confirmed'

    @staticmethod
    def _clean_text(value) -> str:
        return str(value or '').strip()

    @staticmethod
    def _to_int(value) -> int:
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return 0

    @classmethod
    def _outsource_label(cls, outsource_type: str | None) -> str:
        key = cls._clean_text(outsource_type) or 'part'
        return _OUTSOURCE_LABELS.get(key, key)

    @classmethod
    def _end_operation_label(cls, value: bool | None) -> str:
        if value is True:
            return '是'
        if value is False:
            return '否'
        return '-'

    @classmethod
    def _build_arrival_status(cls, delivery_qty: int, arrival_confirmed_qty: int, arrival_exception_qty: int) -> str:
        processed_qty = arrival_confirmed_qty + arrival_exception_qty
        if processed_qty <= 0:
            return cls.ARRIVAL_PENDING
        if processed_qty < delivery_qty:
            return cls.ARRIVAL_PARTIAL
        return cls.ARRIVAL_CONFIRMED

    @classmethod
    def _build_line_snapshot(cls, line: EntrustProductShipmentLine) -> dict:
        delivery_qty = cls._to_int(line.qty)
        arrival_confirmed_qty = cls._to_int(line.arrival_confirmed_qty)
        arrival_exception_qty = cls._to_int(line.arrival_exception_qty)
        inbound_received_qty = cls._to_int(line.inbound_received_qty)
        return_qty = cls._to_int(line.return_qty)
        return {
            'delivery_qty': delivery_qty,
            'arrival_confirmed_qty': arrival_confirmed_qty,
            'arrival_exception_qty': arrival_exception_qty,
            'pending_arrival_qty': max(delivery_qty - arrival_confirmed_qty - arrival_exception_qty, 0),
            'inbound_received_qty': inbound_received_qty,
            'return_qty': return_qty,
            'pending_inbound_qty': max(arrival_confirmed_qty - inbound_received_qty - return_qty, 0),
        }

    @classmethod
    def _aggregate_lines(cls, lines: list[EntrustProductShipmentLine]) -> dict:
        totals = {
            'delivery_qty': 0,
            'arrival_confirmed_qty': 0,
            'arrival_exception_qty': 0,
            'pending_arrival_qty': 0,
            'inbound_received_qty': 0,
            'return_qty': 0,
            'pending_inbound_qty': 0,
        }
        for line in lines:
            snap = cls._build_line_snapshot(line)
            for key in totals:
                totals[key] += snap[key]
        arrival_status = cls._build_arrival_status(
            totals['delivery_qty'],
            totals['arrival_confirmed_qty'],
            totals['arrival_exception_qty'],
        )
        totals['arrival_status'] = arrival_status
        totals['arrival_status_label'] = _ARRIVAL_LABELS.get(arrival_status, arrival_status)
        return totals

    @classmethod
    async def _load_shipment_lines(cls, db: AsyncSession, shipment_id: int) -> list[EntrustProductShipmentLine]:
        return (await db.execute(
            select(EntrustProductShipmentLine)
            .where(EntrustProductShipmentLine.shipment_id == shipment_id)
            .order_by(EntrustProductShipmentLine.id)
        )).scalars().all()

    @classmethod
    async def list_arrival_shipments_services(
        cls,
        db: AsyncSession,
        query_object: EntrustArrivalConfirmPageQueryModel,
        is_page: bool = True,
    ) -> PageModel | list[EntrustArrivalConfirmRowModel]:
        filters = []
        if query_object.order_no:
            filters.append(EntrustOutsourceOrder.order_no.like(f'%{query_object.order_no}%'))
        if query_object.supplier_id is not None:
            filters.append(EntrustOutsourceOrder.supplier_id == query_object.supplier_id)

        stmt = (
            select(EntrustProductShipment)
            .where(
                EntrustProductShipment.status != 'cancelled',
                EntrustProductShipment.shipment_no.like(f'%{query_object.shipment_no}%')
                if query_object.shipment_no else True,
                or_(
                    EntrustProductShipment.arrival_status == query_object.arrival_status,
                    EntrustProductShipment.arrival_status.is_(None),
                ) if query_object.arrival_status == cls.ARRIVAL_PENDING else (
                    EntrustProductShipment.arrival_status == query_object.arrival_status
                    if query_object.arrival_status else True
                ),
            )
            .order_by(EntrustProductShipment.shipped_at.desc().nullslast(), EntrustProductShipment.id.desc())
        )
        if filters:
            stmt = stmt.where(
                EntrustProductShipment.order_id.in_(
                    select(EntrustOutsourceOrder.id).where(*filters)
                )
            )
        result = await PageUtil.paginate(db, stmt, query_object.page_num, query_object.page_size, is_page)
        rows = result.rows if is_page else result
        output = []
        for row in rows:
            shipment_id = int(row.get('id') or 0)
            if not shipment_id:
                continue
            shipment = (await db.execute(
                select(EntrustProductShipment).where(EntrustProductShipment.id == shipment_id)
            )).scalar_one_or_none()
            if not shipment:
                continue
            order = (await db.execute(
                select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == shipment.order_id)
            )).scalar_one_or_none()
            supplier_name = None
            if order:
                supplier_name = (await db.execute(
                    select(EntrustSupplier.name).where(EntrustSupplier.id == order.supplier_id)
                )).scalar_one_or_none()
            lines = await cls._load_shipment_lines(db, shipment_id)
            totals = cls._aggregate_lines(lines)
            outsource_type = shipment.outsource_type or (order.outsource_type if order else None)
            output.append(EntrustArrivalConfirmRowModel(
                id=shipment_id,
                shipment_no=shipment.shipment_no,
                order_no=order.order_no if order else None,
                order_id=order.id if order else None,
                supplier_name=supplier_name,
                outsource_type=outsource_type,
                outsource_type_label=cls._outsource_label(outsource_type),
                delivery_qty=totals['delivery_qty'],
                arrival_confirmed_qty=totals['arrival_confirmed_qty'],
                arrival_exception_qty=totals['arrival_exception_qty'],
                pending_arrival_qty=totals['pending_arrival_qty'],
                pending_inbound_qty=totals['pending_inbound_qty'],
                inbound_received_qty=totals['inbound_received_qty'],
                return_qty=totals['return_qty'],
                logistics_no=shipment.tracking_no,
                delivery_time=shipment.shipped_at,
                arrival_status=totals['arrival_status'],
                arrival_status_label=totals['arrival_status_label'],
            ))
        if is_page:
            result.rows = [item.model_dump(by_alias=True) for item in output]
            return result
        return [item.model_dump(by_alias=True) for item in output]

    @classmethod
    async def get_arrival_shipment_detail_services(
        cls, db: AsyncSession, shipment_id: int,
    ) -> EntrustArrivalConfirmDetailModel:
        row = (await db.execute(
            select(
                EntrustProductShipment,
                EntrustOutsourceOrder.order_no,
                EntrustOutsourceOrder.id.label('order_id'),
                EntrustSupplier.name.label('supplier_name'),
            )
            .join(EntrustOutsourceOrder, EntrustOutsourceOrder.id == EntrustProductShipment.order_id)
            .outerjoin(EntrustSupplier, EntrustSupplier.id == EntrustOutsourceOrder.supplier_id)
            .where(EntrustProductShipment.id == shipment_id)
        )).mappings().first()
        if not row:
            raise ValueError('成品发货单不存在')

        shipment = row['EntrustProductShipment']
        lines = await cls._load_shipment_lines(db, shipment_id)
        totals = cls._aggregate_lines(lines)
        outsource_type = shipment.outsource_type

        return EntrustArrivalConfirmDetailModel(
            id=int(shipment.id),
            shipment_no=shipment.shipment_no,
            order_no=row.get('order_no'),
            order_id=row.get('order_id'),
            supplier_name=row.get('supplier_name'),
            outsource_type=outsource_type,
            outsource_type_label=cls._outsource_label(outsource_type),
            logistics_no=shipment.tracking_no,
            delivery_time=shipment.shipped_at,
            delivery_qty=totals['delivery_qty'],
            arrival_confirmed_qty=totals['arrival_confirmed_qty'],
            arrival_exception_qty=totals['arrival_exception_qty'],
            pending_arrival_qty=totals['pending_arrival_qty'],
            pending_inbound_qty=totals['pending_inbound_qty'],
            inbound_received_qty=totals['inbound_received_qty'],
            return_qty=totals['return_qty'],
            arrival_status=totals['arrival_status'],
            arrival_status_label=totals['arrival_status_label'],
            details=[
                EntrustArrivalConfirmDetailItemModel(
                    id=int(line.id),
                    order_no=row.get('order_no'),
                    mold_no=line.mold_no,
                    part_no=line.part_no,
                    part_name=line.part_name,
                    is_end_operation=line.is_end_operation,
                    is_end_operation_label=cls._end_operation_label(line.is_end_operation),
                    target_warehouse='成品库' if (outsource_type == 'part' or line.is_end_operation is True) else '半成品库',
                    **cls._build_line_snapshot(line),
                )
                for line in lines
            ],
        )

    @classmethod
    async def confirm_arrival_services(
        cls,
        db: AsyncSession,
        *,
        shipment_id: int,
        payload: EntrustArrivalConfirmSubmitModel,
        operator_id: int,
    ) -> EntrustArrivalConfirmSubmitResultModel:
        shipment = (await db.execute(
            select(EntrustProductShipment).where(EntrustProductShipment.id == shipment_id)
        )).scalar_one_or_none()
        if not shipment:
            raise ValueError('成品发货单不存在')
        if shipment.status == 'cancelled':
            raise ValueError('已取消发货单不能做到货确认')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == shipment.order_id)
        )).scalar_one_or_none()
        if not order:
            raise ValueError('工单不存在')

        lines = await cls._load_shipment_lines(db, shipment_id)
        line_map = {int(line.id): line for line in lines}
        now = datetime.now()

        for submit_item in payload.confirm_details:
            line = line_map.get(int(submit_item.shipment_line_id))
            if line is None:
                raise ValueError(f'发货明细不存在: {submit_item.shipment_line_id}')

            snap = cls._build_line_snapshot(line)
            confirmed = cls._to_int(submit_item.confirmed_arrival_qty)
            missing = cls._to_int(submit_item.missing_qty)
            damaged = cls._to_int(submit_item.damaged_qty)
            submit_processed = confirmed + missing + damaged
            if submit_processed <= 0:
                raise ValueError('请至少填写一条大于 0 的到货确认数量')
            if submit_processed > snap['pending_arrival_qty']:
                raise ValueError(
                    f'零件 {line.part_no} 本次确认数量不能超过待确认数量 {snap["pending_arrival_qty"]}'
                )

            line.arrival_confirmed_qty = snap['arrival_confirmed_qty'] + confirmed
            line.arrival_exception_qty = snap['arrival_exception_qty'] + missing + damaged
            line.received_at = now
            if line.arrival_confirmed_qty + line.arrival_exception_qty >= line.qty:
                line.receipt_status = 'received' if line.arrival_exception_qty == 0 else 'problem'
            elif line.arrival_confirmed_qty > 0:
                line.receipt_status = 'partial'
            if missing + damaged > 0:
                note = cls._clean_text(submit_item.remark) or f'缺失{missing} 破损{damaged}'
                line.problem_note = note

        totals = cls._aggregate_lines(lines)
        shipment.arrival_confirmed_qty = totals['arrival_confirmed_qty']
        shipment.arrival_exception_qty = totals['arrival_exception_qty']
        shipment.arrival_status = totals['arrival_status']
        shipment.status = 'in_transit' if totals['arrival_status'] != cls.ARRIVAL_CONFIRMED else 'arrival_confirmed'
        order.updated_at = now
        await db.flush()

        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order.id, action='arrival_confirm', target_type='shipment',
            target_id=shipment_id,
            detail=f'采购到货确认 {shipment.shipment_no}，备注: {cls._clean_text(payload.remark) or "-"}',
            operator_id=operator_id,
        )
        from module_entrust.service.chat_notify_service import ChatNotifyService
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=operator_id,
            actor_side='our',
            content=f'【系统】我方已确认成品到货，单号 {shipment.shipment_no}',
            event='product_arrival_confirm',
            extra={'shipment_id': shipment_id, 'shipment_no': shipment.shipment_no},
        )
        await OrderFulfillmentService.recalc_stage(db, order)
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)

        return EntrustArrivalConfirmSubmitResultModel(
            shipment_id=shipment_id,
            arrival_status=totals['arrival_status'],
            confirmed_at=now,
        )

    @classmethod
    async def confirm_inbound_services(
        cls,
        db: AsyncSession,
        *,
        shipment_id: int,
        payload: EntrustInboundConfirmModel,
        operator_id: int,
    ) -> EntrustInboundConfirmResultModel:
        shipment = (await db.execute(
            select(EntrustProductShipment).where(EntrustProductShipment.id == shipment_id)
        )).scalar_one_or_none()
        if not shipment:
            raise ValueError('成品发货单不存在')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == shipment.order_id)
        )).scalar_one_or_none()
        if not order:
            raise ValueError('工单不存在')

        project_id = order.project_id
        outsource_type = shipment.outsource_type or order.outsource_type or 'part'
        if project_id and not shipment.outsource_type:
            proj_type = (await db.execute(
                select(EntrustProject.outsource_type).where(EntrustProject.id == project_id)
            )).scalar_one_or_none()
            if proj_type:
                outsource_type = proj_type

        lines = await cls._load_shipment_lines(db, shipment_id)
        line_map = {int(line.id): line for line in lines}
        now = datetime.now()
        sync_items = []

        for item in payload.inbound_details:
            line = line_map.get(int(item.shipment_line_id))
            if line is None:
                raise ValueError(f'发货明细不存在: {item.shipment_line_id}')
            snap = cls._build_line_snapshot(line)
            inbound_qty = cls._to_int(item.inbound_qty)
            if inbound_qty <= 0:
                continue
            if inbound_qty > snap['pending_inbound_qty']:
                raise ValueError(
                    f'零件 {line.part_no} 入库数量不能超过待入库数量 {snap["pending_inbound_qty"]}'
                )
            line.inbound_received_qty = snap['inbound_received_qty'] + inbound_qty
            sync_items.append({
                'line_id': line.id,
                'received_qty': inbound_qty,
                'receipt_status': 'received',
                'is_end_operation': line.is_end_operation,
            })

        if not sync_items:
            raise ValueError('请至少填写一条入库数量')

        totals = cls._aggregate_lines(lines)
        shipment.inbound_received_qty = totals['inbound_received_qty']
        order.updated_at = now
        await db.flush()

        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order.id, action='inbound_confirm', target_type='shipment',
            target_id=shipment_id,
            detail=f'仓储入库确认 {shipment.shipment_no}',
            operator_id=operator_id,
        )
        await OrderFulfillmentService.recalc_stage(db, order)

        _tracking = shipment.tracking_no
        _order_no = order.order_no
        _project_id = project_id
        await db.commit()

        from module_entrust.service.inventory_sync_service import sync_receipt_to_inventory
        await sync_receipt_to_inventory(
            db, _tracking, _order_no, _project_id,
            sync_items, operator_id, outsource_type=outsource_type,
        )

        return EntrustInboundConfirmResultModel(
            shipment_id=shipment_id,
            inbound_count=len(sync_items),
            confirmed_at=now,
        )

    @classmethod
    async def list_supplier_options(cls, db: AsyncSession) -> list[dict]:
        rows = (await db.execute(
            select(EntrustSupplier.id, EntrustSupplier.name)
            .where(
                EntrustSupplier.status == 'active',
                EntrustSupplier.supplier_type == 'processor',
            )
            .order_by(EntrustSupplier.name)
        )).all()
        return [{'id': r.id, 'name': r.name} for r in rows]

    @classmethod
    async def list_pending_inbound_shipments(cls, db: AsyncSession, supplier_id: int | None = None) -> list[dict]:
        """查询已到货确认、尚有待入库数量的成品发货单（供仓储入库使用）"""
        filters = [
            EntrustProductShipment.status != 'cancelled',
            or_(
                EntrustProductShipment.arrival_status == cls.ARRIVAL_CONFIRMED,
                EntrustProductShipment.arrival_status == cls.ARRIVAL_PARTIAL,
            ),
        ]
        if supplier_id:
            filters.append(EntrustOutsourceOrder.supplier_id == supplier_id)

        stmt = (
            select(
                EntrustProductShipment,
                EntrustOutsourceOrder.order_no,
                EntrustOutsourceOrder.supplier_id,
                EntrustSupplier.name.label('supplier_name'),
            )
            .join(EntrustOutsourceOrder, EntrustOutsourceOrder.id == EntrustProductShipment.order_id)
            .outerjoin(EntrustSupplier, EntrustSupplier.id == EntrustOutsourceOrder.supplier_id)
            .where(*filters)
            .order_by(EntrustProductShipment.shipped_at.desc().nullslast())
        )
        rows = (await db.execute(stmt)).mappings().all()
        result = []
        for row in rows:
            shipment = row['EntrustProductShipment']
            lines = await cls._load_shipment_lines(db, int(shipment.id))
            totals = cls._aggregate_lines(lines)
            pending = totals['pending_inbound_qty']
            if pending <= 0:
                continue
            outsource_type = shipment.outsource_type
            result.append({
                'id': int(shipment.id),
                'batchNo': shipment.shipment_no,
                'batch_no': shipment.shipment_no,
                'outsourceScope': outsource_type,
                'outsource_scope': outsource_type,
                'status': 1,
                'supplierId': row.get('supplier_id'),
                'supplier_id': row.get('supplier_id'),
                'supplierName': row.get('supplier_name'),
                'supplier_name': row.get('supplier_name'),
                'itemCount': len([l for l in lines if cls._to_int(l.qty) > 0]),
                'item_count': len([l for l in lines if cls._to_int(l.qty) > 0]),
                'totalQuantity': totals['delivery_qty'],
                'total_quantity': totals['delivery_qty'],
                'moldNo': lines[0].mold_no if lines else None,
                'mold_no': lines[0].mold_no if lines else None,
                'pendingInboundQty': pending,
                'pending_inbound_qty': pending,
                'orderNo': row.get('order_no'),
                'order_no': row.get('order_no'),
            })
        return result

    @classmethod
    async def get_pending_inbound_lines(cls, db: AsyncSession, shipment_id: int) -> list[dict]:
        """查询指定发货单中待入库的明细行（供仓储入库使用）"""
        shipment = (await db.execute(
            select(EntrustProductShipment).where(EntrustProductShipment.id == shipment_id)
        )).scalar_one_or_none()
        if not shipment:
            raise ValueError('成品发货单不存在')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == shipment.order_id)
        )).scalar_one_or_none()

        lines = await cls._load_shipment_lines(db, shipment_id)
        outsource_type = shipment.outsource_type
        result = []
        for line in lines:
            snap = cls._build_line_snapshot(line)
            remaining = snap['pending_inbound_qty']
            if remaining <= 0:
                continue
            is_last = line.is_end_operation
            result.append({
                'id': int(line.id),
                'batchId': shipment_id,
                'batch_id': shipment_id,
                'batchNo': shipment.shipment_no,
                'batch_no': shipment.shipment_no,
                'outsourceOrderId': order.id if order else None,
                'outsource_order_id': order.id if order else None,
                'outsourceScope': outsource_type,
                'outsource_scope': outsource_type,
                'isLastOperation': is_last,
                'is_last_operation': is_last,
                'processId': None,
                'process_id': None,
                'processName': None,
                'process_name': None,
                'operationId': None,
                'operation_id': None,
                'operationName': None,
                'operation_name': None,
                'partNo': line.part_no,
                'part_no': line.part_no,
                'partName': line.part_name,
                'part_name': line.part_name,
                'materialNo': line.part_no,
                'material_no': line.part_no,
                'materialName': line.part_name,
                'material_name': line.part_name,
                'moldNo': line.mold_no,
                'mold_no': line.mold_no,
                'quantity': remaining,
                'totalQuantity': remaining,
                'total_quantity': remaining,
                'unit': '件',
                'unitPrice': None,
                'unit_price': None,
                'orderNo': order.order_no if order else None,
                'order_no': order.order_no if order else None,
            })
        return result
