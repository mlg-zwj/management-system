"""
供料处理 Service：根据委外类型+工序位置判断供料来源，
创建原料发货单（物料库/半成品库/采购直发）
"""
import time
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustOutsourceOrder,
    EntrustProject,
    EntrustSupplier,
    EntrustOrderPart,
    EntrustMaterialShipment,
    EntrustMaterialShipmentLine,
    EntrustUploadBatch,
    EntrustUploadLine,
)
from module_entrust.service.order_fulfillment_constants import (
    ORDER_STATUS_OPEN,
)

logger = logging.getLogger(__name__)


class MaterialSupplyService:
    """供料处理：根据委外类型+工序位置自动判断供料来源"""

    # ------------------------------------------------------------------
    # 供料判断规则
    # ------------------------------------------------------------------
    @staticmethod
    def determine_source_type(
        outsource_type: str,
        is_first_operation: Optional[bool],
    ) -> str:
        """
        根据委外类型和是否第一道工序判断供料来源。

        规则：
          - 零件委外(part) → 物料库(material_stock)
          - 工序委外(operation) + 第一道工序 → 物料库(material_stock)
          - 工序委外(operation) + 非第一道工序 → 半成品库(semi_finished_stock)

        Returns:
            'material_stock' | 'semi_finished_stock'
        """
        if outsource_type == 'operation' and is_first_operation is False:
            return 'semi_finished_stock'
        return 'material_stock'

    @staticmethod
    def get_allowed_sources(outsource_type: str, is_first_operation: Optional[bool]) -> list[str]:
        """
        返回该零件可选的供料来源列表。

        规则：
          - 零件委外 → [物料库, 采购直发]
          - 工序委外 + 第一道 → [物料库, 采购直发]
          - 工序委外 + 非第一道 → [半成品库]
        """
        if outsource_type == 'operation' and is_first_operation is False:
            return ['semi_finished_stock']
        return ['material_stock', 'purchase_direct']

    # ------------------------------------------------------------------
    # 查询供料处理数据（工单维度）
    # ------------------------------------------------------------------
    @staticmethod
    async def get_supply_info(db: AsyncSession, order_id: int) -> dict:
        """
        获取某工单的供料处理完整信息：
        - 工单基本信息
        - 加工商名称+地址
        - 项目委外类型
        - 各零件的供料来源判断、发货状态
        """
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order:
            raise ValueError('工单不存在')

        # 加工商信息
        supplier = (await db.execute(
            select(EntrustSupplier).where(EntrustSupplier.id == order.supplier_id)
        )).scalar_one_or_none()
        supplier_info = None
        if supplier:
            supplier_info = {
                'id': supplier.id,
                'name': supplier.name,
                'contact_name': supplier.contact_name,
                'contact_phone': supplier.contact_phone,
                'province': supplier.province,
                'city': supplier.city,
                'district': supplier.district,
                'address': supplier.address,
            }

        # 项目信息 → 委外类型
        project = (await db.execute(
            select(EntrustProject).where(EntrustProject.id == order.project_id)
        )).scalar_one_or_none() if order.project_id else None
        outsource_type = order.outsource_type or (project.outsource_type if project else 'part')

        # 确保零件行存在
        from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
        await OrderFulfillmentService.ensure_order_parts(db, order)
        await db.flush()

        # 零件行
        parts = (await db.execute(
            select(EntrustOrderPart).where(
                EntrustOrderPart.order_id == order_id
            ).order_by(EntrustOrderPart.id)
        )).scalars().all()

        # 查询排产推送的 is_first_operation 信息（通过 upload_batch.project_id + part_no 关联）
        first_op_map = {}
        if project and outsource_type == 'operation':
            upload_lines = (await db.execute(
                select(EntrustUploadLine)
                .join(EntrustUploadBatch, EntrustUploadLine.batch_id == EntrustUploadBatch.id)
                .where(
                    EntrustUploadBatch.project_id == project.id,
                    EntrustUploadLine.is_first_operation.isnot(None),
                )
            )).scalars().all()
            for ul in upload_lines:
                if ul.part_no and ul.is_first_operation is not None:
                    first_op_map[ul.part_no] = ul.is_first_operation

        parts_data = []
        for p in parts:
            # 已发货数量（从 shipment lines 汇总）
            shipped_qty = (await db.execute(
                select(func.coalesce(func.sum(EntrustMaterialShipmentLine.qty), 0)).where(
                    EntrustMaterialShipmentLine.order_part_id == p.id
                )
            )).scalar() or 0

            is_first = first_op_map.get(p.part_no)
            default_source = MaterialSupplyService.determine_source_type(outsource_type, is_first)
            allowed_sources = MaterialSupplyService.get_allowed_sources(outsource_type, is_first)

            # 发货状态
            if not p.material_required:
                ship_status = 'not_required'
            elif shipped_qty <= 0:
                ship_status = 'not_shipped'
            elif shipped_qty < p.order_qty:
                ship_status = 'partial'
            else:
                ship_status = 'shipped'

            parts_data.append({
                'id': p.id,
                'part_no': p.part_no,
                'part_name': p.part_name,
                'mold_code': p.mold_code,
                'order_qty': p.order_qty,
                'material_required': bool(p.material_required),
                'shipped_qty': shipped_qty,
                'remaining_qty': max(p.order_qty - shipped_qty, 0),
                'is_first_operation': is_first,
                'default_source_type': default_source,
                'allowed_sources': allowed_sources,
                'ship_status': ship_status,
            })

        # 已有发货记录
        shipments = await MaterialSupplyService._list_shipments(db, order_id)

        return {
            'order': {
                'id': order.id,
                'order_no': order.order_no,
                'status': order.status,
                'stage': order.stage,
                'outsource_type': outsource_type,
            },
            'project': {
                'id': project.id,
                'name': project.name,
                'project_no': project.project_no,
                'outsource_type': outsource_type,
            } if project else None,
            'supplier': supplier_info,
            'parts': parts_data,
            'shipments': shipments,
        }

    # ------------------------------------------------------------------
    # 创建供料发货
    # ------------------------------------------------------------------
    @staticmethod
    async def create_supply_shipment(
        db: AsyncSession,
        order_id: int,
        lines: list[dict],
        source_type: str,
        logistics_company: Optional[str] = None,
        tracking_no: Optional[str] = None,
        remark: Optional[str] = None,
        user_id: int = 0,
    ) -> dict:
        """
        创建供料发货单。

        Args:
            order_id: 工单ID
            lines: [{order_part_id, qty}]
            source_type: material_stock / semi_finished_stock / purchase_direct
            logistics_company: 物流公司
            tracking_no: 运单号
            remark: 备注
            user_id: 操作人
        """
        if source_type not in ('material_stock', 'semi_finished_stock', 'purchase_direct'):
            raise ValueError(f'无效的供料来源: {source_type}')

        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order or order.status != ORDER_STATUS_OPEN:
            raise ValueError('工单不存在或已结束')
        if order.stage not in ('accepted', 'material_receiving', 'producing'):
            raise ValueError('当前阶段不允许录入原料发货')

        # 项目委外类型
        project = (await db.execute(
            select(EntrustProject).where(EntrustProject.id == order.project_id)
        )).scalar_one_or_none() if order.project_id else None
        outsource_type = order.outsource_type or (project.outsource_type if project else 'part')

        # 确保零件行
        from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
        await OrderFulfillmentService.ensure_order_parts(db, order)

        # 创建发货单头
        shipment_no = f'SU-{order_id}-{int(time.time()) % 100000:05d}'
        shipment = EntrustMaterialShipment(
            order_id=order_id,
            shipment_no=shipment_no,
            logistics_company=logistics_company,
            tracking_no=tracking_no,
            shipped_at=datetime.now(),
            remark=remark,
            created_by=user_id,
            source_type=source_type,
        )
        db.add(shipment)
        await db.flush()

        created_lines = []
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

            # 校验供料来源是否被允许
            is_first = None
            if project and outsource_type == 'operation':
                upload_line = (await db.execute(
                    select(EntrustUploadLine)
                    .join(EntrustUploadBatch, EntrustUploadLine.batch_id == EntrustUploadBatch.id)
                    .where(
                        EntrustUploadBatch.project_id == project.id,
                        EntrustUploadLine.part_no == part.part_no,
                        EntrustUploadLine.is_first_operation.isnot(None),
                    ).limit(1)
                )).scalar_one_or_none()
                if upload_line:
                    is_first = upload_line.is_first_operation

            allowed = MaterialSupplyService.get_allowed_sources(outsource_type, is_first)
            if source_type not in allowed:
                raise ValueError(
                    f'零件 {part.part_no} 不允许使用供料来源 {source_type}，'
                    f'可选来源：{allowed}'
                )

            # 已发货数量校验
            shipped_qty = (await db.execute(
                select(func.coalesce(func.sum(EntrustMaterialShipmentLine.qty), 0)).where(
                    EntrustMaterialShipmentLine.order_part_id == part_id
                )
            )).scalar() or 0
            if shipped_qty + qty > part.order_qty:
                raise ValueError(
                    f'零件 {part.part_no} 发货数量超限：'
                    f'已发 {shipped_qty}，本次 {qty}，需求 {part.order_qty}'
                )

            db.add(EntrustMaterialShipmentLine(
                shipment_id=shipment.id,
                order_part_id=part_id,
                qty=qty,
            ))
            created_lines.append({
                'order_part_id': part_id,
                'part_no': part.part_no,
                'qty': qty,
            })

        if not created_lines:
            raise ValueError('没有有效的发货明细')

        # 更新工单阶段
        if order.stage == 'accepted':
            order.stage = 'material_receiving'
        order.updated_at = datetime.now()
        await db.flush()

        from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
        await OrderFulfillmentService.recalc_stage(db, order)

        # 操作日志
        from module_entrust.service.operation_log_service import OperationLogService
        await OperationLogService.add_log(
            db, order_id=order_id, action='ship', target_type='shipment',
            target_id=shipment.id,
            detail=f'供料发货 {shipment_no}，来源：{source_type}',
            operator_id=user_id,
        )

        # 通知
        from module_entrust.service.chat_notify_service import ChatNotifyService
        source_label = {
            'material_stock': '物料库',
            'semi_finished_stock': '半成品库',
            'purchase_direct': '采购直发',
        }.get(source_type, source_type)
        detail = f'单号 {shipment_no}，来源：{source_label}'
        if tracking_no:
            detail += f'，物流 {logistics_company or ""} {tracking_no}'.strip()
        ws = await ChatNotifyService.notify_order(
            db, order,
            actor_user_id=user_id,
            actor_side='our',
            content=f'【系统】我方已录入原料发货（{source_label}），{detail}',
            event='material_ship',
            extra={'shipment_id': shipment.id, 'shipment_no': shipment_no, 'source_type': source_type},
        )
        await db.commit()
        await ChatNotifyService.push_after_commit(ws)

        logger.info(f'[供料发货] order={order_id} shipment={shipment.id} source={source_type} lines={len(created_lines)}')

        return {
            'shipment_id': shipment.id,
            'shipment_no': shipment_no,
            'source_type': source_type,
            'lines': created_lines,
        }

    # ------------------------------------------------------------------
    # 查询发货记录
    # ------------------------------------------------------------------
    @staticmethod
    async def _list_shipments(db: AsyncSession, order_id: int) -> list[dict]:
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
                'shipment_no': s.shipment_no,
                'source_type': s.source_type or 'material_stock',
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
    async def list_shipments(db: AsyncSession, order_id: int) -> list[dict]:
        return await MaterialSupplyService._list_shipments(db, order_id)
