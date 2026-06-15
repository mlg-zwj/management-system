"""
委外工单履约 — 原料/成品收发、阶段推进、看板
"""
import time
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustOutsourceOrder,
    EntrustOutsourceRequest,
    EntrustQuotation,
    EntrustSupplier,
    EntrustProject,
    EntrustOrderPart,
    EntrustMaterialShipment,
    EntrustMaterialShipmentLine,
    EntrustProductShipment,
    EntrustProductShipmentLine,
    EntrustProductionProgress,
)
from module_entrust.service.order_fulfillment_constants import (
    ORDER_STATUS_OPEN,
    ORDER_STATUS_CLOSED,
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_REJECTED,
    ORDER_STATUS_RETURNING,
    ORDER_STAGES,
    ACTIVE_ORDER_STATUSES,
    QUOTE_META_PART_NO,
)
from module_entrust.service.supplier_service import SupplierService


class OrderFulfillmentService:
    """工单收货/发货与阶段管理"""

    @staticmethod
    def _part_key(item: dict) -> str:
        return str(item.get('part_no') or item.get('part_code') or '').strip()

    @staticmethod
    def build_order_parts(scope_json: list | None, lines_json: list | None, material_required: bool) -> list[dict]:
        """合并 scope_json 与报价 lines 生成零件行"""
        scope_map: dict[str, dict] = {}
        for item in scope_json or []:
            key = OrderFulfillmentService._part_key(item)
            if not key or key == QUOTE_META_PART_NO:
                continue
            scope_map[key] = item

        line_map: dict[str, dict] = {}
        for line in lines_json or []:
            key = OrderFulfillmentService._part_key(line)
            if not key or key == QUOTE_META_PART_NO:
                continue
            line_map[key] = line

        keys = list(dict.fromkeys(list(scope_map.keys()) + list(line_map.keys())))
        parts = []
        for key in keys:
            scope = scope_map.get(key, {})
            line = line_map.get(key, {})
            qty = line.get('qty') or scope.get('qty') or 1
            try:
                qty = int(qty)
            except (TypeError, ValueError):
                qty = 1
            processes = scope.get('processes') or scope.get('process_list')
            parts.append({
                'part_no': key,
                'part_name': line.get('part_name') or scope.get('part_name') or key,
                'mold_code': line.get('mold_code') or scope.get('mold_code'),
                'order_qty': max(qty, 1),
                'processes_json': processes if processes else None,
                'material_required': 1 if material_required else 0,
            })
        return parts

    @staticmethod
    async def init_order_parts(db: AsyncSession, order: EntrustOutsourceOrder, material_preparation: str):
        """接单后初始化工单零件行"""
        existing = (await db.execute(
            select(func.count()).select_from(EntrustOrderPart).where(EntrustOrderPart.order_id == order.id)
        )).scalar()
        if existing:
            return

        scope_json = None
        lines_json = None
        if order.request_id:
            req = (await db.execute(
                select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == order.request_id)
            )).scalar_one_or_none()
            if req:
                scope_json = req.scope_json
                material_preparation = req.material_preparation or material_preparation
        if order.quotation_id:
            quote = (await db.execute(
                select(EntrustQuotation).where(EntrustQuotation.id == order.quotation_id)
            )).scalar_one_or_none()
            if quote:
                lines_json = quote.lines_json

        material_required = material_preparation != 'supplier'
        for p in OrderFulfillmentService.build_order_parts(scope_json, lines_json, material_required):
            db.add(EntrustOrderPart(
                order_id=order.id,
                part_no=p['part_no'],
                part_name=p['part_name'],
                mold_code=p['mold_code'],
                order_qty=p['order_qty'],
                processes_json=p['processes_json'],
                material_required=p['material_required'],
            ))
        await db.flush()

    @staticmethod
    async def on_order_accepted(db: AsyncSession, order: EntrustOutsourceOrder, material_preparation: str):
        """接单：初始化零件行并设置阶段"""
        await OrderFulfillmentService.init_order_parts(db, order, material_preparation)
        if material_preparation == 'supplier':
            order.stage = 'producing'
        else:
            order.stage = 'material_receiving'
        order.status = ORDER_STATUS_OPEN
        order.updated_at = datetime.now()

    @staticmethod
    async def _material_shipped_qty(db: AsyncSession, order_part_id: int) -> int:
        return (await db.execute(
            select(func.coalesce(func.sum(EntrustMaterialShipmentLine.qty), 0)).where(
                EntrustMaterialShipmentLine.order_part_id == order_part_id
            )
        )).scalar() or 0

    @staticmethod
    async def calc_material_supply_ship_status(db: AsyncSession, order_id: int) -> str:
        """
        工单级委外方原料供料发货状态（加工商视角）：
        not_required / not_shipped / partial / shipped
        """
        parts = (await db.execute(
            select(EntrustOrderPart).where(
                EntrustOrderPart.order_id == order_id,
                EntrustOrderPart.material_required == 1,
            )
        )).scalars().all()
        if not parts:
            return 'not_required'

        any_shipped = False
        all_shipped = True
        for part in parts:
            shipped = int(await OrderFulfillmentService._material_shipped_qty(db, part.id) or 0)
            order_qty = int(part.order_qty or 0)
            if shipped > 0:
                any_shipped = True
            if shipped < order_qty:
                all_shipped = False

        if not any_shipped:
            return 'not_shipped'
        if all_shipped:
            return 'shipped'
        return 'partial'

    @staticmethod
    async def _material_received_qty(db: AsyncSession, order_part_id: int) -> int:
        return (await db.execute(
            select(func.coalesce(func.sum(EntrustMaterialShipmentLine.received_qty), 0)).where(
                EntrustMaterialShipmentLine.order_part_id == order_part_id,
                EntrustMaterialShipmentLine.receipt_status.in_(['received', 'partial']),
            )
        )).scalar() or 0

    @staticmethod
    async def _product_shipped_qty(db: AsyncSession, order_part_id: int) -> int:
        return (await db.execute(
            select(func.coalesce(func.sum(EntrustProductShipmentLine.qty), 0)).where(
                EntrustProductShipmentLine.order_part_id == order_part_id
            )
        )).scalar() or 0

    @staticmethod
    async def _product_received_qty(db: AsyncSession, order_part_id: int) -> int:
        return (await db.execute(
            select(func.coalesce(func.sum(EntrustProductShipmentLine.inbound_received_qty), 0)).where(
                EntrustProductShipmentLine.order_part_id == order_part_id,
            )
        )).scalar() or 0

    @staticmethod
    async def _all_material_received(db: AsyncSession, order_id: int) -> bool:
        parts = (await db.execute(
            select(EntrustOrderPart).where(
                EntrustOrderPart.order_id == order_id,
                EntrustOrderPart.material_required == 1,
            )
        )).scalars().all()
        if not parts:
            return True
        for p in parts:
            received = await OrderFulfillmentService._material_received_qty(db, p.id)
            if received < p.order_qty:
                return False
        return True

    @staticmethod
    async def _all_product_received(db: AsyncSession, order_id: int) -> bool:
        parts = (await db.execute(
            select(EntrustOrderPart).where(EntrustOrderPart.order_id == order_id)
        )).scalars().all()
        if not parts:
            return False
        for p in parts:
            received = await OrderFulfillmentService._product_received_qty(db, p.id)
            if received < p.order_qty:
                return False
        return True

    @staticmethod
    async def _has_any_material_received(db: AsyncSession, order_id: int) -> bool:
        return (await db.execute(
            select(func.count()).select_from(EntrustMaterialShipmentLine).where(
                EntrustMaterialShipmentLine.receipt_status.in_(['received', 'partial']),
                EntrustMaterialShipmentLine.shipment_id.in_(
                    select(EntrustMaterialShipment.id).where(
                        EntrustMaterialShipment.order_id == order_id
                    )
                ),
            )
        )).scalar() > 0

    @staticmethod
    async def recalc_stage(db: AsyncSession, order: EntrustOutsourceOrder):
        """按规则自动推进 stage（不覆盖 rejected/closed/cancelled）"""
        if order.status != ORDER_STATUS_OPEN:
            return
        if order.stage == 'pending_accept':
            return

        parts = (await db.execute(
            select(EntrustOrderPart).where(EntrustOrderPart.order_id == order.id)
        )).scalars().all()
        needs_material = any(p.material_required for p in parts)

        prod_ship_count = (await db.execute(
            select(func.count()).select_from(EntrustProductShipment).where(
                EntrustProductShipment.order_id == order.id
            )
        )).scalar()

        # 无成品发货时不应处于 shipping（纠正误操作或历史数据）
        if prod_ship_count == 0 and order.stage == 'shipping':
            if needs_material and not await OrderFulfillmentService._has_any_material_received(db, order.id):
                order.stage = 'material_receiving'
            else:
                order.stage = 'producing'
            order.updated_at = datetime.now()
            return

        if needs_material and order.stage in ('accepted', 'material_receiving'):
            mat_ship_count = (await db.execute(
                select(func.count()).select_from(EntrustMaterialShipment).where(
                    EntrustMaterialShipment.order_id == order.id
                )
            )).scalar()
            if mat_ship_count == 0:
                order.stage = 'material_receiving'
                return
            if await OrderFulfillmentService._has_any_material_received(db, order.id):
                order.stage = 'producing'
                order.updated_at = datetime.now()
                return
            order.stage = 'material_receiving'
            return

        if prod_ship_count > 0 and order.stage in ('producing', 'shipping'):
            if await OrderFulfillmentService._all_product_received(db, order.id):
                order.stage = 'delivered'
                order.status = ORDER_STATUS_CLOSED
                order.actual_delivery_date = datetime.now()
            else:
                order.stage = 'shipping'
            order.updated_at = datetime.now()

    @staticmethod
    async def force_stage(db: AsyncSession, order_id: int, stage: str, user_id: int):
        if stage not in ORDER_STAGES:
            raise ValueError(f'无效阶段: {stage}')
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order:
            raise ValueError('工单不存在')
        order.stage = stage
        if stage == 'delivered':
            order.status = ORDER_STATUS_CLOSED
            order.actual_delivery_date = datetime.now()
        elif order.status == ORDER_STATUS_REJECTED:
            pass
        else:
            order.status = ORDER_STATUS_OPEN
        order.updated_at = datetime.now()
        order.remark = (order.remark or '') + f'\n[管理员强制阶段→{stage} by {user_id}]'
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order_id, action='change_stage', target_type='order',
            detail=f'管理员强制阶段→{stage}', operator_id=user_id,
            change_before=order.stage, change_after=stage,
        )
        await db.commit()
        await db.refresh(order)
        return order

    @staticmethod
    async def ensure_order_parts(db: AsyncSession, order: EntrustOutsourceOrder) -> None:
        """历史工单或未走新接单流程时，按需补全零件行"""
        count = (await db.execute(
            select(func.count()).select_from(EntrustOrderPart).where(EntrustOrderPart.order_id == order.id)
        )).scalar()
        if count:
            return
        material_preparation = 'our_side'
        if order.request_id:
            req = (await db.execute(
                select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == order.request_id)
            )).scalar_one_or_none()
            if req:
                material_preparation = req.material_preparation or material_preparation
        await OrderFulfillmentService.init_order_parts(db, order, material_preparation)
        if (
            order.status == ORDER_STATUS_OPEN
            and order.stage == 'accepted'
            and material_preparation != 'supplier'
        ):
            order.stage = 'material_receiving'
            order.updated_at = datetime.now()

    @staticmethod
    async def get_order_parts_detail(db: AsyncSession, order_id: int) -> list[dict]:
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order:
            return []
        await OrderFulfillmentService.ensure_order_parts(db, order)
        await db.commit()

        # 获取委外类型
        project = (await db.execute(
            select(EntrustProject).where(EntrustProject.id == order.project_id)
        )).scalar_one_or_none() if order.project_id else None
        outsource_type = order.outsource_type or (project.outsource_type if project else 'part')

        parts = (await db.execute(
            select(EntrustOrderPart).where(EntrustOrderPart.order_id == order_id).order_by(EntrustOrderPart.id)
        )).scalars().all()

        # 批量查询 is_end_operation 标志
        from module_entrust.utils.upload_line_lookup import build_end_operation_map
        end_op_map = {}
        if project and outsource_type == 'operation':
            lookup_pairs = [(p.mold_code, p.part_no) for p in parts if p.mold_code and p.part_no]
            end_op_map = await build_end_operation_map(db, project_id=project.id, parts=lookup_pairs)

        result = []
        for p in parts:
            shipped = await OrderFulfillmentService._material_shipped_qty(db, p.id)
            received = await OrderFulfillmentService._material_received_qty(db, p.id)
            prod_shipped = await OrderFulfillmentService._product_shipped_qty(db, p.id)
            prod_received = await OrderFulfillmentService._product_received_qty(db, p.id)

            is_end_op = end_op_map.get(((p.mold_code or '').strip().upper(), (p.part_no or '').strip().upper())) if end_op_map else None
            if outsource_type == 'part' or is_end_op is True:
                target_warehouse = '成品库'
            else:
                target_warehouse = '半成品库'

            result.append({
                'id': p.id,
                'part_no': p.part_no,
                'part_name': p.part_name,
                'mold_code': p.mold_code,
                'order_qty': p.order_qty,
                'material_required': bool(p.material_required),
                'processes_json': p.processes_json,
                'material_shipped_qty': shipped,
                'material_received_qty': received,
                'product_shipped_qty': prod_shipped,
                'product_received_qty': prod_received,
                'outsource_type': outsource_type,
                'is_end_operation': is_end_op,
                'target_warehouse': target_warehouse,
            })
        return result

    @staticmethod
    async def _gen_shipment_no(prefix: str, order_id: int) -> str:
        return f'{prefix}-{order_id}-{int(time.time()) % 100000:05d}'

    @staticmethod
    async def create_material_shipment(
        db: AsyncSession,
        order_id: int,
        lines: list[dict],
        logistics_company: str | None,
        tracking_no: str | None,
        shipped_at: datetime | None,
        remark: str | None,
        user_id: int,
    ):
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order or order.status != ORDER_STATUS_OPEN:
            raise ValueError('工单不存在或已结束')
        if order.stage not in ('accepted', 'material_receiving', 'producing'):
            raise ValueError('当前阶段不允许录入原料发货')

        await OrderFulfillmentService.ensure_order_parts(db, order)

        shipment = EntrustMaterialShipment(
            order_id=order_id,
            shipment_no=await OrderFulfillmentService._gen_shipment_no('MS', order_id),
            logistics_company=logistics_company,
            tracking_no=tracking_no,
            shipped_at=shipped_at or datetime.now(),
            remark=remark,
            created_by=user_id,
        )
        db.add(shipment)
        await db.flush()

        for ln in lines:
            part_id = ln.get('order_part_id')
            qty = int(ln.get('qty') or 0)
            if not part_id or qty <= 0:
                continue
            part = (await db.execute(
                select(EntrustOrderPart).where(
                    EntrustOrderPart.id == part_id,
                    EntrustOrderPart.order_id == order_id,
                )
            )).scalar_one_or_none()
            if not part or not part.material_required:
                continue
            db.add(EntrustMaterialShipmentLine(
                shipment_id=shipment.id,
                order_part_id=part_id,
                qty=qty,
            ))

        if order.stage == 'accepted':
            order.stage = 'material_receiving'
        order.updated_at = datetime.now()
        await db.flush()
        await OrderFulfillmentService.recalc_stage(db, order)
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order_id, action='ship', target_type='shipment',
            target_id=shipment.id, detail=f'录入原料发货 {shipment.shipment_no}',
            operator_id=user_id,
        )
        from module_entrust.service.chat_notify_service import ChatNotifyService
        detail = f'单号 {shipment.shipment_no}'
        if tracking_no:
            detail += f'，物流 {logistics_company or ""} {tracking_no}'.strip()
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=user_id,
            actor_side='our',
            content=f'【系统】我方已录入原料发货，{detail}',
            event='material_ship',
            extra={'shipment_id': shipment.id, 'shipment_no': shipment.shipment_no},
        )
        from module_entrust.service.todo_service import SupplierTodoService
        await SupplierTodoService.create_material_receipt_todo_for_shipment(
            db, order=order, shipment=shipment, created_by=user_id,
        )
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)
        await db.refresh(shipment)
        return shipment

    @staticmethod
    async def list_material_shipments(db: AsyncSession, order_id: int) -> list[dict]:
        ships = (await db.execute(
            select(EntrustMaterialShipment).where(
                EntrustMaterialShipment.order_id == order_id
            ).order_by(EntrustMaterialShipment.created_at.desc())
        )).scalars().all()
        result = []
        for s in ships:
            lines = (await db.execute(
                select(EntrustMaterialShipmentLine, EntrustOrderPart)
                .join(EntrustOrderPart, EntrustOrderPart.id == EntrustMaterialShipmentLine.order_part_id)
                .where(EntrustMaterialShipmentLine.shipment_id == s.id)
            )).all()
            result.append({
                'id': s.id,
                'order_id': s.order_id,
                'shipment_no': s.shipment_no,
                'logistics_company': s.logistics_company,
                'tracking_no': s.tracking_no,
                'shipped_at': s.shipped_at.isoformat() if s.shipped_at else None,
                'remark': s.remark,
                'created_at': s.created_at.isoformat() if s.created_at else None,
                'lines': [{
                    'id': ln.id,
                    'order_part_id': ln.order_part_id,
                    'part_no': p.part_no,
                    'part_name': p.part_name,
                    'qty': ln.qty,
                    'receipt_status': ln.receipt_status,
                    'received_qty': ln.received_qty,
                    'problem_note': ln.problem_note,
                } for ln, p in lines],
            })
        return result

    @staticmethod
    async def confirm_material_receipt(
        db: AsyncSession,
        shipment_id: int,
        line_receipts: list[dict],
        supplier_user_id: int,
    ):
        sup = await SupplierService.resolve_supplier_for_user(db, supplier_user_id)
        if not sup:
            raise ValueError('当前账号未关联加工方')

        shipment = (await db.execute(
            select(EntrustMaterialShipment).where(EntrustMaterialShipment.id == shipment_id)
        )).scalar_one_or_none()
        if not shipment:
            raise ValueError('发货单不存在')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == shipment.order_id)
        )).scalar_one_or_none()
        if not order or order.supplier_id != sup.id:
            raise ValueError('无权操作此发货单')

        flow_candidates = []
        for item in line_receipts:
            line_id = item.get('line_id')
            status = item.get('receipt_status', 'received')
            received_qty = int(item.get('received_qty') or 0)
            problem_note = item.get('problem_note')
            line = (await db.execute(
                select(EntrustMaterialShipmentLine).where(
                    EntrustMaterialShipmentLine.id == line_id,
                    EntrustMaterialShipmentLine.shipment_id == shipment_id,
                )
            )).scalar_one_or_none()
            if not line:
                continue
            if line.receipt_status == 'received':
                continue
            line.receipt_status = status
            line.received_qty = min(received_qty, line.qty) if status != 'problem' else received_qty
            line.received_at = datetime.now()
            line.problem_note = problem_note
            if (shipment.source_type or '') == 'purchase_direct' and status in ('received', 'partial') and line.received_qty > 0:
                flow_candidates.append(line)

        if flow_candidates:
            from module_admin.service.material_stock_flow_service import MaterialStockFlowService

            for line in flow_candidates:
                part = (await db.execute(
                    select(EntrustOrderPart).where(EntrustOrderPart.id == line.order_part_id)
                )).scalar_one_or_none()
                if not part:
                    continue
                await MaterialStockFlowService.ensure_purchase_direct_outsource_flows(
                    db,
                    shipment=shipment,
                    line=line,
                    order=order,
                    part=part,
                    supplier=sup,
                    quantity=line.received_qty,
                    operator_id=supplier_user_id,
                    operator_name=getattr(sup, 'name', None),
                )

        order.updated_at = datetime.now()
        await db.flush()
        await OrderFulfillmentService.recalc_stage(db, order)
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order.id, action='receive', target_type='shipment',
            target_id=shipment_id, detail=f'加工商确认原料收货 {shipment.shipment_no}',
            operator_id=supplier_user_id,
        )
        from module_entrust.service.chat_notify_service import ChatNotifyService
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=supplier_user_id,
            actor_side='supplier',
            content=f'【系统】加工方已确认原料收货，单号 {shipment.shipment_no}',
            event='material_receipt',
            extra={'shipment_id': shipment_id, 'shipment_no': shipment.shipment_no},
        )
        from module_entrust.service.todo_service import SupplierTodoService
        await SupplierTodoService.complete_material_receipt_todos_for_shipment(
            db, shipment_id=shipment_id, supplier_id=int(sup.id),
        )
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)
        return True

    @staticmethod
    async def create_product_shipment(
        db: AsyncSession,
        order_id: int,
        lines: list[dict],
        logistics_company: str | None,
        tracking_no: str | None,
        ship_from: str | None,
        ship_to: str | None,
        shipped_at: datetime | None,
        remark: str | None,
        supplier_user_id: int,
    ):
        sup = await SupplierService.resolve_supplier_for_user(db, supplier_user_id)
        if not sup:
            raise ValueError('当前账号未关联加工方')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order or order.supplier_id != sup.id:
            raise ValueError('工单不存在或无权操作')
        if order.status != ORDER_STATUS_OPEN:
            raise ValueError('工单已结束')
        if order.stage not in ('producing', 'shipping'):
            raise ValueError('当前阶段不允许成品发货，请先完成原料收货并进入生产中')

        await OrderFulfillmentService.ensure_order_parts(db, order)
        parts = (await db.execute(
            select(EntrustOrderPart).where(EntrustOrderPart.order_id == order_id)
        )).scalars().all()
        if any(p.material_required for p in parts):
            if not await OrderFulfillmentService._has_any_material_received(db, order_id):
                raise ValueError('原料尚未收货确认，不可成品发货')

        from module_entrust.entity.do.entrust_do import EntrustProject
        from module_entrust.utils.upload_line_lookup import lookup_upload_line_flags

        project = None
        if order.project_id:
            project = (await db.execute(
                select(EntrustProject).where(EntrustProject.id == order.project_id)
            )).scalar_one_or_none()
        outsource_type = order.outsource_type or (project.outsource_type if project else 'part')

        shipment = EntrustProductShipment(
            order_id=order_id,
            shipment_no=await OrderFulfillmentService._gen_shipment_no('PS', order_id),
            logistics_company=logistics_company,
            tracking_no=tracking_no,
            ship_from=ship_from,
            ship_to=ship_to,
            shipped_at=shipped_at or datetime.now(),
            remark=remark,
            created_by=supplier_user_id,
            status='in_transit',
            outsource_type=outsource_type,
            arrival_status='pending_arrival_confirm',
        )
        db.add(shipment)
        await db.flush()

        for ln in lines:
            part_id = ln.get('order_part_id')
            qty = int(ln.get('qty') or 0)
            if not part_id or qty <= 0:
                continue
            part = (await db.execute(
                select(EntrustOrderPart).where(
                    EntrustOrderPart.id == part_id,
                    EntrustOrderPart.order_id == order_id,
                )
            )).scalar_one_or_none()
            if not part:
                continue
            flags = await lookup_upload_line_flags(
                db,
                project_id=order.project_id,
                mold_code=part.mold_code,
                part_no=part.part_no,
            )
            db.add(EntrustProductShipmentLine(
                shipment_id=shipment.id,
                order_part_id=part_id,
                part_no=part.part_no,
                part_name=part.part_name,
                mold_no=part.mold_code,
                is_end_operation=flags.get('is_end_operation'),
                qty=qty,
            ))

        order.stage = 'shipping'
        order.updated_at = datetime.now()
        await db.flush()
        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order_id, action='ship', target_type='shipment',
            target_id=shipment.id, detail=f'加工商成品发货 {shipment.shipment_no}',
            operator_id=supplier_user_id,
        )
        from module_entrust.service.chat_notify_service import ChatNotifyService
        detail = f'单号 {shipment.shipment_no}'
        if tracking_no:
            detail += f'，物流 {logistics_company or ""} {tracking_no}'.strip()
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=supplier_user_id,
            actor_side='supplier',
            content=f'【系统】加工方已提交成品发货，{detail}',
            event='product_ship',
            extra={'shipment_id': shipment.id, 'shipment_no': shipment.shipment_no},
        )
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)
        await db.refresh(shipment)
        return shipment

    @staticmethod
    async def list_product_shipments(db: AsyncSession, order_id: int) -> list[dict]:
        ships = (await db.execute(
            select(EntrustProductShipment).where(
                EntrustProductShipment.order_id == order_id
            ).order_by(EntrustProductShipment.created_at.desc())
        )).scalars().all()
        result = []
        for s in ships:
            lines = (await db.execute(
                select(EntrustProductShipmentLine).where(
                    EntrustProductShipmentLine.shipment_id == s.id
                )
            )).scalars().all()
            result.append({
                'id': s.id,
                'order_id': s.order_id,
                'shipment_no': s.shipment_no,
                'logistics_company': s.logistics_company,
                'tracking_no': s.tracking_no,
                'ship_from': s.ship_from,
                'ship_to': s.ship_to,
                'shipped_at': s.shipped_at.isoformat() if s.shipped_at else None,
                'status': s.status,
                'outsource_type': s.outsource_type,
                'arrival_status': s.arrival_status,
                'remark': s.remark,
                'created_at': s.created_at.isoformat() if s.created_at else None,
                'lines': [{
                    'id': ln.id,
                    'order_part_id': ln.order_part_id,
                    'part_no': ln.part_no,
                    'part_name': ln.part_name,
                    'mold_no': ln.mold_no,
                    'is_end_operation': ln.is_end_operation,
                    'qty': ln.qty,
                    'arrival_confirmed_qty': ln.arrival_confirmed_qty,
                    'arrival_exception_qty': ln.arrival_exception_qty,
                    'inbound_received_qty': ln.inbound_received_qty,
                    'receipt_status': ln.receipt_status,
                    'received_qty': ln.received_qty,
                    'problem_note': ln.problem_note,
                } for ln in lines],
            })
        return result

    @staticmethod
    async def confirm_product_receipt(
        db: AsyncSession,
        shipment_id: int,
        line_receipts: list[dict],
        user_id: int | None = None,
    ):
        """兼容旧接口：转为到货确认（不再直接入库）"""
        from module_entrust.entity.vo.entrust_arrival_confirm_vo import (
            EntrustArrivalConfirmSubmitItemModel,
            EntrustArrivalConfirmSubmitModel,
        )
        from module_entrust.service.entrust_arrival_confirm_service import EntrustArrivalConfirmService

        confirm_details = []
        for item in line_receipts:
            line_id = item.get('line_id')
            if not line_id:
                continue
            status = item.get('receipt_status', 'received')
            received_qty = int(item.get('received_qty') or 0)
            if status == 'problem':
                confirm_details.append(EntrustArrivalConfirmSubmitItemModel(
                    shipment_line_id=int(line_id),
                    confirmed_arrival_qty=0,
                    missing_qty=received_qty,
                    damaged_qty=0,
                    remark=item.get('problem_note'),
                ))
            else:
                confirm_details.append(EntrustArrivalConfirmSubmitItemModel(
                    shipment_line_id=int(line_id),
                    confirmed_arrival_qty=received_qty,
                    missing_qty=0,
                    damaged_qty=0,
                    remark=item.get('problem_note'),
                ))
        if not confirm_details:
            raise ValueError('请至少填写一条到货确认明细')
        await EntrustArrivalConfirmService.confirm_arrival_services(
            db,
            shipment_id=shipment_id,
            payload=EntrustArrivalConfirmSubmitModel(confirm_details=confirm_details),
            operator_id=user_id or 0,
        )
        return True

    @staticmethod
    async def get_dashboard(db: AsyncSession) -> dict:
        """总看板统计"""
        stage_counts = {}
        for st in ORDER_STAGES:
            c = (await db.execute(
                select(func.count()).select_from(EntrustOutsourceOrder).where(
                    EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
                    EntrustOutsourceOrder.stage == st,
                )
            )).scalar()
            stage_counts[st] = c

        open_total = (await db.execute(
            select(func.count()).select_from(EntrustOutsourceOrder).where(
                EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
            )
        )).scalar()

        pending_mat = (await db.execute(
            select(func.count()).select_from(EntrustOutsourceOrder).where(
                EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
                EntrustOutsourceOrder.stage == 'material_receiving',
            )
        )).scalar()

        pending_ship = (await db.execute(
            select(func.count()).select_from(EntrustOutsourceOrder).where(
                EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
                EntrustOutsourceOrder.stage == 'shipping',
            )
        )).scalar()

        recent = (await db.execute(
            select(EntrustOutsourceOrder)
            .where(EntrustOutsourceOrder.status == ORDER_STATUS_OPEN)
            .order_by(EntrustOutsourceOrder.updated_at.desc())
            .limit(20)
        )).scalars().all()

        recent_list = []
        for o in recent:
            proj_name = ''
            if o.project_id:
                proj = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == o.project_id)
                )).scalar_one_or_none()
                proj_name = proj.name if proj else ''
            sup_name = ''
            if o.supplier_id:
                sup = (await db.execute(
                    select(EntrustSupplier).where(EntrustSupplier.id == o.supplier_id)
                )).scalar_one_or_none()
                sup_name = sup.name if sup else ''
            recent_list.append({
                'id': o.id,
                'order_no': o.order_no,
                'status': o.status,
                'stage': o.stage,
                'project_name': proj_name,
                'supplier_name': sup_name,
                'updated_at': o.updated_at.isoformat() if o.updated_at else None,
            })

        return {
            'open_total': open_total,
            'pending_material_receiving': pending_mat,
            'pending_product_receipt': pending_ship,
            'stage_counts': stage_counts,
            'recent_orders': recent_list,
        }

    @staticmethod
    async def list_open_orders_for_fulfillment(db: AsyncSession, stage: str | None = None) -> list[dict]:
        stmt = select(EntrustOutsourceOrder).where(
            EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
            EntrustOutsourceOrder.stage != 'pending_accept',
        )
        if stage:
            stmt = stmt.where(EntrustOutsourceOrder.stage == stage)
        stmt = stmt.order_by(EntrustOutsourceOrder.updated_at.desc())
        orders = (await db.execute(stmt)).scalars().all()
        result = []
        for o in orders:
            proj_name = sup_name = ''
            material_preparation = None
            if o.project_id:
                proj = (await db.execute(
                    select(EntrustProject).where(EntrustProject.id == o.project_id)
                )).scalar_one_or_none()
                proj_name = proj.name if proj else ''
            if o.supplier_id:
                sup = (await db.execute(
                    select(EntrustSupplier).where(EntrustSupplier.id == o.supplier_id)
                )).scalar_one_or_none()
                sup_name = sup.name if sup else ''
            if o.request_id:
                req = (await db.execute(
                    select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == o.request_id)
                )).scalar_one_or_none()
                if req:
                    material_preparation = req.material_preparation
            result.append({
                'id': o.id,
                'order_no': o.order_no,
                'status': o.status,
                'stage': o.stage,
                'project_name': proj_name,
                'supplier_name': sup_name,
                'material_preparation': material_preparation,
            })
        return result

    # ── 撤单 ──────────────────────────────────────────────

    @classmethod
    async def _has_any_shipments(cls, db: AsyncSession, order_id: int) -> bool:
        """是否存在原料发货单"""
        return (await db.execute(
            select(func.count()).select_from(EntrustMaterialShipment).where(
                EntrustMaterialShipment.order_id == order_id,
                EntrustMaterialShipment.delivery_status != 'cancelled',
            )
        )).scalar() > 0

    @classmethod
    async def _has_any_material_received_for_cancel(cls, db: AsyncSession, order_id: int) -> bool:
        """是否存在已被加工商确认收货的原料（receipt_status in received/partial）"""
        return (await db.execute(
            select(func.count()).select_from(EntrustMaterialShipmentLine).where(
                EntrustMaterialShipmentLine.receipt_status.in_(['received', 'partial']),
                EntrustMaterialShipmentLine.shipment_id.in_(
                    select(EntrustMaterialShipment.id).where(
                        EntrustMaterialShipment.order_id == order_id,
                        EntrustMaterialShipment.delivery_status != 'cancelled',
                    )
                ),
            )
        )).scalar() > 0

    @classmethod
    async def _has_any_product_shipped(cls, db: AsyncSession, order_id: int) -> bool:
        """是否存在成品发货"""
        return (await db.execute(
            select(func.count()).select_from(EntrustProductShipment).where(
                EntrustProductShipment.order_id == order_id,
            )
        )).scalar() > 0

    @classmethod
    async def _has_any_production_progress(cls, db: AsyncSession, order_id: int) -> bool:
        """加工商是否上报过生产进度"""
        return (await db.execute(
            select(func.count()).select_from(EntrustProductionProgress).where(
                EntrustProductionProgress.order_id == order_id,
            )
        )).scalar() > 0

    @classmethod
    async def get_cancel_info(cls, db: AsyncSession, order_id: int) -> dict:
        """
        返回撤单前置信息，判断属于哪种场景：
          scenario 1: 未发货 → 直接撤单
          scenario 2: 已发货但加工商未确认收货 → 撤单 + 立即恢复库存
          加工商已确认收货 / 成品已发货 → 不允许撤单
        """
        order = await db.get(EntrustOutsourceOrder, order_id)
        if not order:
            raise ValueError('工单不存在')
        if order.status != ORDER_STATUS_OPEN:
            return {'can_cancel': False, 'message': '工单已结束，无法撤单。'}
        if order.stage in ('shipping', 'delivered'):
            return {'can_cancel': False, 'message': '成品已发货/已交付，不允许撤单。'}

        has_shipments = await cls._has_any_shipments(db, order_id)
        has_received = await cls._has_any_material_received_for_cancel(db, order_id)
        has_product = await cls._has_any_product_shipped(db, order_id)

        # 成品已发不允许撤
        if has_product:
            return {'can_cancel': False, 'message': '已有成品发货记录，不允许撤单。'}

        # 加工商已确认收货 = 已进入生产，不允许撤单
        if has_received:
            return {'can_cancel': False, 'message': '加工商已确认收货，已进入生产阶段，不允许撤单。'}

        if not has_shipments:
            # 场景1: 无发货，直接撤
            return {
                'can_cancel': True,
                'scenario': 1,
                'message': '尚未发货，可直接撤单，撤单后将通知加工商。',
            }
        else:
            # 场景2: 已发货但加工商未确认收货，立即恢复库存
            return {
                'can_cancel': True,
                'scenario': 2,
                'message': '已发货但加工商尚未确认收货，撤单后将立即恢复库存，并通知加工商。',
            }

    @classmethod
    async def cancel_order(
        cls,
        db: AsyncSession,
        order_id: int,
        reason: str | None,
        operator_id: int,
    ) -> dict:
        order = await db.get(EntrustOutsourceOrder, order_id)
        if not order:
            raise ValueError('工单不存在')
        if order.status != ORDER_STATUS_OPEN:
            raise ValueError('工单状态不允许撤单')
        if order.stage in ('shipping', 'delivered'):
            raise ValueError('成品已发货/已交付，不允许撤单')

        has_product = await cls._has_any_product_shipped(db, order_id)
        if has_product:
            raise ValueError('已有成品发货记录，不允许撤单')

        # 加工商已确认收货 = 已进入生产，不允许撤单
        has_received = await cls._has_any_material_received_for_cancel(db, order_id)
        if has_received:
            raise ValueError('加工商已确认收货，已进入生产阶段，不允许撤单')

        old_stage = order.stage
        has_shipments = await cls._has_any_shipments(db, order_id)

        # 判断场景
        scenario = 1 if not has_shipments else 2

        from module_entrust.service.operation_log_service import OperationLogService
        from module_entrust.service.material_supply_service import MaterialSupplyService

        if scenario == 1:
            # ── 场景1: 直接撤单 ──
            order.status = ORDER_STATUS_CANCELLED
            order.updated_at = datetime.now()
            # 也需要取消采购直发记录（可能存在独立的 PurchaseDirectDelivery）
            changed_po_ids = await MaterialSupplyService.cancel_purchase_direct_for_order(db, order_id, updated_by=operator_id)
            detail_parts = [f'直接撤单（未发货）：阶段={old_stage}，原因={reason or "无"}']
            if changed_po_ids:
                detail_parts.append(f'采购直发取消：{changed_po_ids}')
            await OperationLogService.add_log(
                db, action='cancel_order', order_id=order_id,
                target_type='entrust_outsource_order', target_id=order_id,
                detail='；'.join(detail_parts),
                operator_id=operator_id,
            )

        else:
            # ── 场景2: 撤单 + 立即恢复库存 ──
            order.status = ORDER_STATUS_CANCELLED
            order.updated_at = datetime.now()

            # 恢复物料库/半成品库库存
            restore_result = await MaterialSupplyService.restore_inventory_for_order(db, order_id)

            # 处理采购直发
            changed_po_ids = await MaterialSupplyService.cancel_purchase_direct_for_order(db, order_id, updated_by=operator_id)

            detail_parts = [f'撤单并恢复库存（已发货未收货）：阶段={old_stage}，原因={reason or "无"}']
            if restore_result.get('restored_lines'):
                detail_parts.append(f'恢复库存行数：{len(restore_result["restored_lines"])}')
            if changed_po_ids:
                detail_parts.append(f'采购直发改公司仓库：{changed_po_ids}')

            await OperationLogService.add_log(
                db, action='cancel_order', order_id=order_id,
                target_type='entrust_outsource_order', target_id=order_id,
                detail='；'.join(detail_parts),
                operator_id=operator_id,
            )

        # 通知加工商
        from module_entrust.service.chat_notify_service import ChatNotifyService
        try:
            notify_msg = f'【系统】工单 {order.order_no} 已被撤单'
            if reason:
                notify_msg += f'，原因：{reason}'
            ws = await ChatNotifyService.notify_order(
                db, order,
                actor_user_id=operator_id,
                actor_side='our',
                content=notify_msg,
                event='cancel_order',
            )
            await db.commit()
            await ChatNotifyService.push_after_commit(ws)
        except Exception:
            await db.commit()

        return {
            'id': order.id,
            'order_no': order.order_no,
            'old_stage': old_stage,
            'status': order.status,
            'scenario': scenario,
        }

    # ── 退货到货确认 ──────────────────────────────────────

    @classmethod
    async def confirm_return_received(
        cls,
        db: AsyncSession,
        order_id: int,
        operator_id: int,
    ) -> dict:
        """
        场景3退货到货确认：恢复库存，关闭工单。
        仅 returning 状态可操作。
        """
        order = await db.get(EntrustOutsourceOrder, order_id)
        if not order:
            raise ValueError('工单不存在')
        if order.status != ORDER_STATUS_RETURNING:
            raise ValueError('工单不在退货中状态，无法确认退货到货')

        from module_entrust.service.material_supply_service import MaterialSupplyService
        from module_entrust.service.operation_log_service import OperationLogService

        # 恢复物料库/半成品库库存
        restore_result = await MaterialSupplyService.restore_inventory_for_order(db, order_id)

        # 关闭工单
        order.status = ORDER_STATUS_CANCELLED
        order.updated_at = datetime.now()

        detail_parts = ['退货到货确认，库存已恢复，工单关闭']
        if restore_result.get('restored_lines'):
            detail_parts.append(f'恢复库存行数：{len(restore_result["restored_lines"])}')

        await OperationLogService.add_log(
            db, action='confirm_return', order_id=order_id,
            target_type='entrust_outsource_order', target_id=order_id,
            detail='；'.join(detail_parts),
            operator_id=operator_id,
        )

        # 通知
        from module_entrust.service.chat_notify_service import ChatNotifyService
        try:
            ws = await ChatNotifyService.notify_order(
                db, order,
                actor_user_id=operator_id,
                actor_side='our',
                content=f'【系统】工单 {order.order_no} 退货已确认到货，库存已恢复，工单已关闭。',
                event='return_confirmed',
            )
            await db.commit()
            await ChatNotifyService.push_after_commit(ws)
        except Exception:
            await db.commit()

        return {
            'id': order.id,
            'order_no': order.order_no,
            'status': ORDER_STATUS_CANCELLED,
            'restored_lines': restore_result.get('restored_lines', []),
        }

