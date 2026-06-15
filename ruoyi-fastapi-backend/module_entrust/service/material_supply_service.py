"""
供料处理 Service：根据委外类型+工序位置判断供料来源，
创建原料发货单（物料库/半成品库/采购直发）
"""
import time
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import and_, func, or_, select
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
from module_admin.dao.material_dao import MaterialDao
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.part_inventory_do import PartInventory
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.part_do import Part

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

    @staticmethod
    def _normalize_mold_key(mold_no: str | None) -> str:
        from module_entrust.service.drawing_service import normalize_mold_code

        raw = str(mold_no or '').strip()
        if not raw:
            return ''
        return normalize_mold_code(raw).strip().upper()

    @staticmethod
    def _normalize_part_key(part_no: str | None) -> str:
        return str(part_no or '').strip().upper()

    @staticmethod
    def _purchase_mold_match_clause(mold_key: str):
        return or_(
            func.upper(func.trim(PurchaseOrder.mold_no)) == mold_key,
            func.upper(func.trim(PurchaseOrderDetail.mold_no)) == mold_key,
        )

    @staticmethod
    def _purchase_part_match_clause(part_key: str):
        return or_(
            func.upper(func.trim(PurchaseOrderDetail.material_no)) == part_key,
            func.upper(func.trim(Part.part_no)) == part_key,
        )

    @classmethod
    async def _sum_purchase_qty_by_mold_part(
        cls,
        db: AsyncSession,
        mold_code: str | None,
        part_no: str | None,
    ) -> float:
        """汇总采购订单明细订购数量：模具号 + 物料编码(或零件主数据编号)。"""
        mold_key = cls._normalize_mold_key(mold_code)
        part_key = cls._normalize_part_key(part_no)
        if not mold_key or not part_key:
            return 0.0
        total = (await db.execute(
            select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0))
            .select_from(PurchaseOrderDetail)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
            .outerjoin(
                Part,
                and_(Part.id == PurchaseOrderDetail.part_id, Part.is_deleted == 0),
            )
            .where(
                PurchaseOrder.status.in_([1, 2, 3]),
                func.coalesce(PurchaseOrder.is_deleted, 0) == 0,
                cls._purchase_mold_match_clause(mold_key),
                cls._purchase_part_match_clause(part_key),
            )
        )).scalar() or 0

        # 扣除供应商已发货数量
        shipped_map = await cls._build_supplier_delivered_map(db, {(mold_key, part_key)})
        shipped = shipped_map.get((mold_key, part_key), 0)

        return max(float(total) - shipped, 0)

    @classmethod
    async def _find_purchase_order_info(
        cls,
        db: AsyncSession,
        mold_code: str | None,
        part_no: str | None,
    ) -> list[dict]:
        """查询关联的采购订单信息列表（订单号、供应商名称、数量）。"""
        mold_key = cls._normalize_mold_key(mold_code)
        part_key = cls._normalize_part_key(part_no)
        if not mold_key or not part_key:
            return []
        rows = (await db.execute(
            select(
                PurchaseOrder.order_no.label('order_no'),
                PurchaseOrder.partner_name.label('partner_name'),
                PurchaseOrderDetail.quantity,
            )
            .select_from(PurchaseOrderDetail)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
            .outerjoin(
                Part,
                and_(Part.id == PurchaseOrderDetail.part_id, Part.is_deleted == 0),
            )
            .where(
                PurchaseOrder.status.in_([1, 2, 3]),
                func.coalesce(PurchaseOrder.is_deleted, 0) == 0,
                cls._purchase_mold_match_clause(mold_key),
                cls._purchase_part_match_clause(part_key),
            )
            .order_by(PurchaseOrderDetail.id.desc())
        )).all()
        return [
            {
                'order_no': r.order_no,
                'partner_name': r.partner_name,
                'quantity': float(r.quantity or 0),
            }
            for r in rows
        ]

    @classmethod
    async def _find_latest_purchase_order_detail_row(
        cls,
        db: AsyncSession,
        mold_code: str | None,
        part_no: str | None,
    ):
        """按模具号 + 物料编码/零件号查找最近一条已确认采购订单明细。"""
        mold_key = cls._normalize_mold_key(mold_code)
        part_key = cls._normalize_part_key(part_no)
        if not mold_key or not part_key:
            return None
        return (await db.execute(
            select(
                PurchaseOrderDetail,
                PurchaseOrder.partner_id.label('partner_id'),
                PurchaseOrder.partner_name.label('partner_name'),
                PurchaseOrder.order_no.label('order_no'),
            )
            .select_from(PurchaseOrderDetail)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
            .outerjoin(
                Part,
                and_(Part.id == PurchaseOrderDetail.part_id, Part.is_deleted == 0),
            )
            .where(
                PurchaseOrder.status.in_([1, 2, 3]),
                func.coalesce(PurchaseOrder.is_deleted, 0) == 0,
                cls._purchase_mold_match_clause(mold_key),
                cls._purchase_part_match_clause(part_key),
            )
            .order_by(PurchaseOrderDetail.id.desc())
            .limit(1)
        )).first()

    @classmethod
    async def _build_purchase_qty_map(
        cls,
        db: AsyncSession,
        parts: list[EntrustOrderPart],
    ) -> dict[tuple[str, str], float]:
        """批量构建 (模具号, 零件号) -> 采购订购数量 映射。"""
        wanted_keys: set[tuple[str, str]] = set()
        mold_keys: set[str] = set()
        for part in parts:
            mold_key = cls._normalize_mold_key(part.mold_code)
            part_key = cls._normalize_part_key(part.part_no)
            if mold_key and part_key:
                wanted_keys.add((mold_key, part_key))
                mold_keys.add(mold_key)
        if not wanted_keys:
            return {}

        mold_filters = [cls._purchase_mold_match_clause(mk) for mk in mold_keys]
        rows = (await db.execute(
            select(
                PurchaseOrder.mold_no.label('order_mold_no'),
                PurchaseOrderDetail.mold_no.label('detail_mold_no'),
                PurchaseOrderDetail.material_no,
                Part.part_no,
                PurchaseOrderDetail.quantity,
            )
            .select_from(PurchaseOrderDetail)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
            .outerjoin(
                Part,
                and_(Part.id == PurchaseOrderDetail.part_id, Part.is_deleted == 0),
            )
            .where(
                PurchaseOrder.status.in_([1, 2, 3]),
                func.coalesce(PurchaseOrder.is_deleted, 0) == 0,
                or_(*mold_filters),
            )
        )).all()

        purchase_map: dict[tuple[str, str], float] = {}
        for row in rows:
            row_mold = cls._normalize_mold_key(row.order_mold_no or row.detail_mold_no)
            part_key = cls._normalize_part_key(row.material_no)
            if not part_key:
                part_key = cls._normalize_part_key(row.part_no)
            if not row_mold or not part_key:
                continue
            key = (row_mold, part_key)
            if key in wanted_keys:
                purchase_map[key] = purchase_map.get(key, 0) + float(row.quantity or 0)

        # 扣除供应商已发货数量（非取消状态的发货单），防止撤单后采购数量仍显示原值
        shipped_map = await cls._build_supplier_delivered_map(db, wanted_keys)
        for key in list(purchase_map.keys()):
            shipped = shipped_map.get(key, 0)
            purchase_map[key] = max(purchase_map[key] - shipped, 0)

        return purchase_map

    @classmethod
    async def _build_supplier_delivered_map(
        cls,
        db: AsyncSession,
        wanted_keys: set[tuple[str, str]],
    ) -> dict[tuple[str, str], float]:
        """查询供应商已发货数量（非取消状态），按 (模具号, 零件号) 映射。"""
        if not wanted_keys:
            return {}

        from module_admin.entity.do.purchase_supplier_delivery_do import (
            PurchaseSupplierDelivery as PSD,
            PurchaseSupplierDeliveryDetail as PSDD,
        )

        rows = (await db.execute(
            select(
                PurchaseOrder.mold_no.label('order_mold_no'),
                PurchaseOrderDetail.mold_no.label('detail_mold_no'),
                PurchaseOrderDetail.material_no,
                Part.part_no,
                func.coalesce(func.sum(PSDD.delivery_qty), 0).label('shipped_qty'),
            )
            .select_from(PSDD)
            .join(PSD, PSD.id == PSDD.delivery_id)
            .join(PurchaseOrderDetail, PurchaseOrderDetail.id == PSDD.purchase_order_detail_id)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
            .outerjoin(Part, and_(Part.id == PurchaseOrderDetail.part_id, Part.is_deleted == 0))
            .where(
                PSD.status != 'cancelled',
                func.coalesce(PSD.is_deleted, 0) == 0,
            )
            .group_by(
                PurchaseOrder.mold_no,
                PurchaseOrderDetail.mold_no,
                PurchaseOrderDetail.material_no,
                Part.part_no,
            )
        )).all()

        shipped_map: dict[tuple[str, str], float] = {}
        for row in rows:
            row_mold = cls._normalize_mold_key(row.order_mold_no or row.detail_mold_no)
            part_key = cls._normalize_part_key(row.material_no)
            if not part_key:
                part_key = cls._normalize_part_key(row.part_no)
            if not row_mold or not part_key:
                continue
            key = (row_mold, part_key)
            if key in wanted_keys:
                shipped_map[key] = shipped_map.get(key, 0) + float(row.shipped_qty or 0)
        return shipped_map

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

        # 批量查询采购数量：按采购订单模具号 + 明细物料编码/零件号（与采购订单页一致）
        purchase_map = await MaterialSupplyService._build_purchase_qty_map(db, parts)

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

            # 按允许的供料来源查询对应库存
            inventory_qty = 0
            semi_finished_qty = 0
            purchase_qty = 0

            if 'material_stock' in allowed_sources and p.mold_code and p.part_no:
                material_rows = await MaterialDao.get_stock_by_mold_part_no(db, p.mold_code, p.part_no)
                if material_rows:
                    inventory_qty = sum(float(r.get('stock_quantity') or 0) for r in material_rows)

            if 'semi_finished_stock' in allowed_sources and p.mold_code and p.part_no:
                semi_rows = (await db.execute(
                    select(func.coalesce(func.sum(PartInventory.quantity), 0)).where(
                        PartInventory.inventory_type == 'semi_finished',
                        PartInventory.inventory_status == 'available',
                        func.upper(func.trim(PartInventory.mold_no)) == func.upper(func.trim(p.mold_code)),
                        func.upper(func.trim(PartInventory.part_no)) == func.upper(func.trim(p.part_no)),
                    )
                )).scalar() or 0
                semi_finished_qty = float(semi_rows)

            if 'purchase_direct' in allowed_sources:
                mold_key = MaterialSupplyService._normalize_mold_key(p.mold_code)
                part_key = MaterialSupplyService._normalize_part_key(p.part_no)
                purchase_qty = purchase_map.get((mold_key, part_key), 0)

            # 查询关联的采购订单信息（订单号+供应商）
            purchase_orders = []
            if 'purchase_direct' in allowed_sources and p.mold_code and p.part_no:
                purchase_orders = await MaterialSupplyService._find_purchase_order_info(db, p.mold_code, p.part_no)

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
                'inventory_qty': inventory_qty,
                'semi_finished_qty': semi_finished_qty,
                'purchase_qty': purchase_qty,
                'purchase_orders': purchase_orders,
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

        # 查询加工商信息（用于采购直发地址填充）
        supplier = (await db.execute(
            select(EntrustSupplier).where(EntrustSupplier.id == order.supplier_id)
        )).scalar_one_or_none()

        # 创建发货单头
        shipment_no = f'SU-{order_id}-{int(time.time()) % 100000:05d}'

        # 采购直发：填充加工商地址信息
        ship_to_name = None
        ship_to_address = None
        ship_to_contact = None
        ship_to_phone = None
        delivery_status = 'shipped'

        if source_type == 'purchase_direct' and supplier:
            ship_to_name = supplier.name
            ship_to_contact = supplier.contact_name
            ship_to_phone = supplier.contact_phone
            parts_addr = [getattr(supplier, k, '') or '' for k in ('province', 'city', 'district', 'address')]
            ship_to_address = ''.join(parts_addr).strip() or None
            delivery_status = 'pending'  # 采购直发需要等待供应商实际发货

        shipment = EntrustMaterialShipment(
            order_id=order_id,
            shipment_no=shipment_no,
            logistics_company=logistics_company,
            tracking_no=tracking_no,
            shipped_at=datetime.now(),
            remark=remark,
            created_by=user_id,
            source_type=source_type,
            ship_to_name=ship_to_name,
            ship_to_address=ship_to_address,
            ship_to_contact=ship_to_contact,
            ship_to_phone=ship_to_phone,
            delivery_status=delivery_status,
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

            # 采购直发时，强制校验物料库优先：物料库有库存时不能跳过走采购直发
            if source_type == 'purchase_direct' and 'material_stock' in allowed and part.mold_code and part.part_no:
                material_rows = await MaterialDao.get_stock_by_mold_part_no(db, part.mold_code, part.part_no)
                total_stock = sum(float(r.get('stock_quantity') or 0) for r in material_rows)
                if total_stock > 0:
                    raise ValueError(
                        f'零件 {part.part_no} 物料库还有 {total_stock} 件库存，'
                        f'必须优先从物料库发货，不能直接走采购直发'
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

            # 库存校验与扣减
            if source_type == 'material_stock' and part.mold_code and part.part_no:
                material_rows = await MaterialDao.get_stock_by_mold_part_no(db, part.mold_code, part.part_no)
                total_stock = sum(float(r.get('stock_quantity') or 0) for r in material_rows)
                if total_stock < qty:
                    raise ValueError(
                        f'零件 {part.part_no} 物料库存不足：'
                        f'库存 {total_stock}，本次发货 {qty}'
                    )
                # 扣减物料库存（按记录依次扣减）
                remaining = qty
                for mr in material_rows:
                    if remaining <= 0:
                        break
                    mat_obj = (await db.execute(
                        select(Material).where(Material.id == mr['id'])
                    )).scalar_one_or_none()
                    if not mat_obj:
                        continue
                    deduct = min(remaining, float(mat_obj.stock_quantity or 0))
                    mat_obj.stock_quantity = float(mat_obj.stock_quantity or 0) - deduct
                    remaining -= deduct

            elif source_type == 'semi_finished_stock' and part.mold_code and part.part_no:
                semi_rows = (await db.execute(
                    select(PartInventory).where(
                        PartInventory.inventory_type == 'semi_finished',
                        PartInventory.inventory_status == 'available',
                        func.upper(func.trim(PartInventory.mold_no)) == func.upper(func.trim(part.mold_code)),
                        func.upper(func.trim(PartInventory.part_no)) == func.upper(func.trim(part.part_no)),
                        PartInventory.quantity > 0,
                    ).order_by(PartInventory.id.asc())
                )).scalars().all()
                total_sf = sum(float(inv.quantity or 0) for inv in semi_rows)
                if total_sf < qty:
                    raise ValueError(
                        f'零件 {part.part_no} 半成品库存不足：'
                        f'库存 {total_sf}，本次发货 {qty}'
                    )
                remaining = qty
                for inv in semi_rows:
                    if remaining <= 0:
                        break
                    deduct = min(remaining, float(inv.quantity or 0))
                    inv.quantity = float(inv.quantity or 0) - deduct
                    if float(inv.quantity) <= 0:
                        inv.inventory_status = 'depleted'
                    remaining -= deduct

            # 采购直发：校验采购数量（模具号 + 物料编码/零件号）
            elif source_type == 'purchase_direct':
                purchase_avail = await MaterialSupplyService._sum_purchase_qty_by_mold_part(
                    db, part.mold_code, part.part_no,
                )
                if purchase_avail < qty:
                    raise ValueError(
                        f'零件 {part.part_no} 采购数量不足：'
                        f'已采购 {purchase_avail}，本次发货 {qty}'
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

        # 采购直发：为每个零件创建 PurchaseDirectDelivery 记录，关联采购订单
        if source_type == 'purchase_direct' and supplier:
            for cl in created_lines:
                part_obj = (await db.execute(
                    select(EntrustOrderPart).where(EntrustOrderPart.id == cl['order_part_id'])
                )).scalar_one_or_none()
                if not part_obj or not part_obj.part_no:
                    continue

                pod_row = await MaterialSupplyService._find_latest_purchase_order_detail_row(
                    db, part_obj.mold_code, part_obj.part_no,
                )

                if not pod_row:
                    raise ValueError(
                        f'零件 {part_obj.part_no} 未找到已确认的采购订单，无法采购直发'
                    )

                pod = pod_row[0]
                direct_delivery_no = f'ED-ENT-{shipment.id}-{cl["order_part_id"]}'
                direct = PurchaseDirectDelivery(
                    delivery_no=direct_delivery_no,
                    source_type='entrust_outsource',
                    purchase_order_id=pod.order_id,
                    purchase_order_no=pod_row.order_no,
                    purchase_order_detail_id=pod.id,
                    external_order_no=order.order_no,
                    material_supplier_id=pod_row.partner_id,
                    material_supplier_name=pod_row.partner_name,
                    outsource_processor_id=order.supplier_id,
                    outsource_processor_name=supplier.name,
                    receive_site_id=None,
                    receive_site_name='委外加工商',
                    receive_site_type='outsource',
                    external_receiver_name=supplier.contact_name or supplier.name,
                    external_receiver_address=ship_to_address or '',
                    material_id=pod.material_id,
                    material_no=pod.material_no or part_obj.part_no,
                    material_name=pod.material_name,
                    specification=pod.specification,
                    unit=pod.unit,
                    mold_no=part_obj.mold_code,
                    part_name=part_obj.part_name,
                    delivery_qty=cl['qty'],
                    status='shipping',
                    remark=f'委外采购直发 - {order.order_no}',
                    created_by=user_id,
                )
                db.add(direct)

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
        from module_entrust.service.todo_service import SupplierTodoService
        await SupplierTodoService.create_material_receipt_todo_for_shipment(
            db, order=order, shipment=shipment, created_by=user_id,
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
                'delivery_status': s.delivery_status or 'shipped',
                'logistics_company': s.logistics_company,
                'tracking_no': s.tracking_no,
                'shipped_at': s.shipped_at.isoformat() if s.shipped_at else None,
                'remark': s.remark,
                'created_at': s.created_at.isoformat() if s.created_at else None,
                'ship_to_name': s.ship_to_name,
                'ship_to_address': s.ship_to_address,
                'ship_to_contact': s.ship_to_contact,
                'ship_to_phone': s.ship_to_phone,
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

    # ------------------------------------------------------------------
    # 自动拆分发货：优先物料库，不足部分走采购直发
    # ------------------------------------------------------------------
    @classmethod
    async def create_auto_split_shipment(
        cls,
        db: AsyncSession,
        order_id: int,
        lines: list[dict],
        logistics_company: Optional[str] = None,
        tracking_no: Optional[str] = None,
        remark: Optional[str] = None,
        user_id: int = 0,
    ) -> dict:
        """
        自动拆分发货：
        - 零件委外 / 工序委外第一道：物料库优先，不足走采购直发
        - 工序委外非第一道：全部走半成品库

        Args:
            lines: [{order_part_id, qty}]  qty 为本次总发货量
        """
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order or order.status != ORDER_STATUS_OPEN:
            raise ValueError('工单不存在或已结束')
        if order.stage not in ('accepted', 'material_receiving', 'producing'):
            raise ValueError('当前阶段不允许录入原料发货')

        project = (await db.execute(
            select(EntrustProject).where(EntrustProject.id == order.project_id)
        )).scalar_one_or_none() if order.project_id else None
        outsource_type = order.outsource_type or (project.outsource_type if project else 'part')

        from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
        await OrderFulfillmentService.ensure_order_parts(db, order)

        supplier = (await db.execute(
            select(EntrustSupplier).where(EntrustSupplier.id == order.supplier_id)
        )).scalar_one_or_none()

        # 按零件逐行处理
        stock_lines = []    # 物料库发货
        direct_lines = []   # 采购直发发货
        semi_lines = []     # 半成品库发货
        split_details = []  # 拆分明细（返回前端）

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

            # 已发货量
            shipped_qty = (await db.execute(
                select(func.coalesce(func.sum(EntrustMaterialShipmentLine.qty), 0)).where(
                    EntrustMaterialShipmentLine.order_part_id == part_id
                )
            )).scalar() or 0
            remaining = part.order_qty - shipped_qty
            actual_qty = min(qty, remaining)
            if actual_qty <= 0:
                continue

            # 判断供料来源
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

            allowed = cls.get_allowed_sources(outsource_type, is_first)

            detail = {
                'order_part_id': part_id,
                'part_no': part.part_no,
                'part_name': part.part_name,
                'total_qty': actual_qty,
                'stock_qty': 0,
                'direct_qty': 0,
                'semi_qty': 0,
            }

            if 'semi_finished_stock' in allowed and 'material_stock' not in allowed:
                # 工序委外非首工序：全部走半成品库
                semi_rows = (await db.execute(
                    select(PartInventory).where(
                        PartInventory.inventory_type == 'semi_finished',
                        PartInventory.inventory_status == 'available',
                        func.upper(func.trim(PartInventory.mold_no)) == func.upper(func.trim(part.mold_code or '')),
                        func.upper(func.trim(PartInventory.part_no)) == func.upper(func.trim(part.part_no or '')),
                        PartInventory.quantity > 0,
                    ).order_by(PartInventory.id.asc())
                )).scalars().all()
                total_sf = sum(float(inv.quantity or 0) for inv in semi_rows)
                if total_sf < actual_qty:
                    raise ValueError(f'零件 {part.part_no} 半成品库存不足：库存 {total_sf}，需发 {actual_qty}')
                semi_lines.append({'order_part_id': part_id, 'qty': actual_qty, 'part': part})
                detail['semi_qty'] = actual_qty

            else:
                # 零件委外 / 工序委外首工序：物料库优先，不足走采购直发
                # 查物料库存
                inventory_qty = 0
                if part.mold_code and part.part_no:
                    material_rows = await MaterialDao.get_stock_by_mold_part_no(db, part.mold_code, part.part_no)
                    if material_rows:
                        inventory_qty = sum(float(r.get('stock_quantity') or 0) for r in material_rows)

                # 查采购可用量
                purchase_avail = 0
                if part.mold_code and part.part_no:
                    purchase_avail = await cls._sum_purchase_qty_by_mold_part(db, part.mold_code, part.part_no)

                stock_qty = min(actual_qty, inventory_qty)
                direct_qty = actual_qty - stock_qty

                if stock_qty > 0:
                    stock_lines.append({'order_part_id': part_id, 'qty': stock_qty, 'part': part})
                if direct_qty > 0:
                    direct_lines.append({'order_part_id': part_id, 'qty': direct_qty, 'part': part})

                detail['stock_qty'] = stock_qty
                detail['direct_qty'] = direct_qty
                detail['inventory_qty'] = inventory_qty
                detail['purchase_avail'] = purchase_avail

            split_details.append(detail)

        if not split_details:
            raise ValueError('没有有效的发货明细')

        results = []

        # 1) 物料库发货
        if stock_lines:
            r = await cls.create_supply_shipment(
                db, order_id,
                lines=[{'order_part_id': l['order_part_id'], 'qty': l['qty']} for l in stock_lines],
                source_type='material_stock',
                logistics_company=logistics_company,
                tracking_no=tracking_no,
                remark=remark,
                user_id=user_id,
            )
            results.append(r)

        # 2) 采购直发
        if direct_lines:
            r = await cls.create_supply_shipment(
                db, order_id,
                lines=[{'order_part_id': l['order_part_id'], 'qty': l['qty']} for l in direct_lines],
                source_type='purchase_direct',
                logistics_company=logistics_company,
                tracking_no=tracking_no,
                remark=remark,
                user_id=user_id,
            )
            results.append(r)

        # 3) 半成品库发货
        if semi_lines:
            r = await cls.create_supply_shipment(
                db, order_id,
                lines=[{'order_part_id': l['order_part_id'], 'qty': l['qty']} for l in semi_lines],
                source_type='semi_finished_stock',
                logistics_company=logistics_company,
                tracking_no=tracking_no,
                remark=remark,
                user_id=user_id,
            )
            results.append(r)

        return {
            'split_details': split_details,
            'shipments': results,
        }

    # ── 撤单库存恢复 ────────────────────────────────────────

    @staticmethod
    async def restore_inventory_for_order(db: AsyncSession, order_id: int) -> dict:
        """
        撤单时恢复已扣减的库存。
        仅恢复 material_stock / semi_finished_stock 来源的发货数量。
        采购直发的处理由 _cancel_purchase_direct_shipments 单独处理。
        返回恢复明细。
        """
        # 查找该工单所有非取消状态的原料发货单
        shipments = (await db.execute(
            select(EntrustMaterialShipment).where(
                EntrustMaterialShipment.order_id == order_id,
                EntrustMaterialShipment.delivery_status != 'cancelled',
            )
        )).scalars().all()

        if not shipments:
            return {'restored_lines': [], 'total_shipments': 0}

        shipment_ids = [s.id for s in shipments]
        restored_lines = []

        for ship in shipments:
            lines = (await db.execute(
                select(EntrustMaterialShipmentLine, EntrustOrderPart)
                .join(EntrustOrderPart, EntrustOrderPart.id == EntrustMaterialShipmentLine.order_part_id)
                .where(EntrustMaterialShipmentLine.shipment_id == ship.id)
            )).all()

            source_type = ship.source_type or 'material_stock'

            for line, part in lines:
                qty = int(line.qty or 0)
                if qty <= 0:
                    continue

                if source_type == 'material_stock' and part.mold_code and part.part_no:
                    # 恢复物料库存：找到对应物料记录加回
                    material_rows = await MaterialDao.get_stock_by_mold_part_no(db, part.mold_code, part.part_no)
                    if material_rows:
                        # 优先恢复到第一个有库存的记录
                        remaining = qty
                        for mr in material_rows:
                            if remaining <= 0:
                                break
                            mat_obj = (await db.execute(
                                select(Material).where(Material.id == mr['id'])
                            )).scalar_one_or_none()
                            if not mat_obj:
                                continue
                            restore_amt = remaining
                            mat_obj.stock_quantity = float(mat_obj.stock_quantity or 0) + restore_amt
                            remaining -= restore_amt
                            if remaining <= 0:
                                break
                        # 如果还有剩余未恢复的，找任意物料记录恢复
                        if remaining > 0 and material_rows:
                            mat_obj = (await db.execute(
                                select(Material).where(Material.id == material_rows[0]['id'])
                            )).scalar_one_or_none()
                            if mat_obj:
                                mat_obj.stock_quantity = float(mat_obj.stock_quantity or 0) + remaining
                    restored_lines.append({
                        'shipment_id': ship.id,
                        'order_part_id': part.id,
                        'part_no': part.part_no,
                        'qty': qty,
                        'source_type': source_type,
                        'action': 'material_stock_restored',
                    })

                elif source_type == 'semi_finished_stock' and part.mold_code and part.part_no:
                    # 恢复半成品库存
                    inv_rows = (await db.execute(
                        select(PartInventory).where(
                            PartInventory.inventory_type == 'semi_finished',
                            func.upper(func.trim(PartInventory.mold_no)) == func.upper(func.trim(part.mold_code)),
                            func.upper(func.trim(PartInventory.part_no)) == func.upper(func.trim(part.part_no)),
                        ).order_by(PartInventory.id.asc())
                    )).scalars().all()
                    if inv_rows:
                        # 优先恢复到第一个可用记录
                        inv_rows[0].quantity = float(inv_rows[0].quantity or 0) + qty
                        if inv_rows[0].inventory_status == 'depleted':
                            inv_rows[0].inventory_status = 'available'
                    else:
                        # 没找到已有记录，记录未恢复
                        restored_lines.append({
                            'shipment_id': ship.id,
                            'order_part_id': part.id,
                            'part_no': part.part_no,
                            'qty': qty,
                            'source_type': source_type,
                            'action': 'semi_finished_no_existing_row',
                        })
                        continue
                    restored_lines.append({
                        'shipment_id': ship.id,
                        'order_part_id': part.id,
                        'part_no': part.part_no,
                        'qty': qty,
                        'source_type': source_type,
                        'action': 'semi_finished_stock_restored',
                    })

            # 标记发货单为已取消
            ship.delivery_status = 'cancelled'

        return {
            'restored_lines': restored_lines,
            'total_shipments': len(shipments),
        }

    @staticmethod
    async def cancel_purchase_direct_for_order(db: AsyncSession, order_id: int, updated_by: int = 0) -> list[int]:
        """
        撤单时处理采购直发：
        - 始终取消 PurchaseDirectDelivery（供料处理不再显示采购数量）
        - 如果供应商已发货：保留供应商发货单但改发本厂（材料到本厂入库进物料库）
        - 如果供应商未发货：采购订单改回本厂收货
        返回受影响的采购订单 ID 列表。
        """
        # 通过委外工单号查找采购直发记录
        order = (await db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == order_id)
        )).scalar_one_or_none()
        if not order:
            return []

        # 查找关联的采购直发记录
        direct_rows = (await db.execute(
            select(PurchaseDirectDelivery).where(
                PurchaseDirectDelivery.external_order_no == order.order_no,
                PurchaseDirectDelivery.source_type == 'entrust_outsource',
                PurchaseDirectDelivery.status == 'shipping',
                func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
            )
        )).scalars().all()

        if not direct_rows:
            return []

        purchase_order_ids = list(set(d.purchase_order_id for d in direct_rows if d.purchase_order_id))
        direct_ids = [d.id for d in direct_rows]

        now = datetime.now()
        reason = f'委外撤单，采购直送取消 - {order.order_no}'

        # 始终取消 PurchaseDirectDelivery
        for dd in direct_rows:
            dd.status = 'cancelled'
            dd.updated_by = updated_by
            dd.updated_at = now
            dd.remark = (dd.remark or '') + f'；{reason}'

        from sqlalchemy import case as sa_case, update as sa_update
        from module_admin.entity.do.purchase_supplier_delivery_do import (
            PurchaseSupplierDelivery as PSD,
            PurchaseSupplierDeliveryDetail as PSDD,
        )

        # 检查供应商是否已经发货
        header_linked = set((await db.execute(
            select(PSD.id).where(
                PSD.source_direct_delivery_id.in_(direct_ids),
                PSD.status != 'cancelled',
                func.coalesce(PSD.is_deleted, 0) != 1,
            )
        )).scalars().all())
        detail_linked = set((await db.execute(
            select(PSDD.delivery_id).where(
                PSDD.source_direct_delivery_id.in_(direct_ids),
            )
        )).scalars().all())
        psd_ids = list(header_linked | detail_linked)

        if psd_ids:
            # ── 供应商已发货：发货单改发本厂，材料到本厂入库 ──
            await db.execute(
                sa_update(PSD).where(PSD.id.in_(psd_ids)).values(
                    receive_mode='company_warehouse',
                    receive_site_id=None,
                    receive_site_name=None,
                    receive_site_type=None,
                    receiver_partner_id=None,
                    receiver_partner_name=None,
                    receiver_address=None,
                    source_direct_delivery_id=None,
                    updated_at=now,
                    remark=sa_case(
                        (
                            func.coalesce(func.nullif(func.trim(PSD.remark), ''), '') != '',
                            func.concat(PSD.remark, '；', reason, '，改发本厂'),
                        ),
                        else_=f'{reason}，改发本厂',
                    ),
                )
            )
            # 同步更新发货明细表：清除直发关联，改为本厂收货
            await db.execute(
                sa_update(PSDD).where(PSDD.delivery_id.in_(psd_ids)).values(
                    receive_mode='company_warehouse',
                    source_direct_delivery_id=None,
                )
            )
            # 同步更新采购订单收货方式为本厂
            if purchase_order_ids:
                await db.execute(
                    sa_update(PurchaseOrder).where(PurchaseOrder.id.in_(purchase_order_ids)).values(
                        receive_mode='company_warehouse',
                        receive_party_type='company',
                        receive_party_id=None,
                        receive_party_name=None,
                        updated_by=updated_by,
                        updated_at=now,
                        remark=sa_case(
                            (
                                func.coalesce(func.nullif(func.trim(PurchaseOrder.remark), ''), '') != '',
                                func.concat(PurchaseOrder.remark, '；', reason, '，供应商已发货转本厂'),
                            ),
                            else_=f'{reason}，供应商已发货转本厂',
                        ),
                    )
                )
        else:
            # ── 供应商未发货：采购订单改回本厂收货 ──
            if purchase_order_ids:
                await db.execute(
                    sa_update(PurchaseOrder).where(PurchaseOrder.id.in_(purchase_order_ids)).values(
                        receive_mode='company_warehouse',
                        receive_party_type='company',
                        receive_party_id=None,
                        receive_party_name=None,
                        updated_by=updated_by,
                        updated_at=now,
                        remark=sa_case(
                            (
                                func.coalesce(func.nullif(func.trim(PurchaseOrder.remark), ''), '') != '',
                                func.concat(PurchaseOrder.remark, '；', reason),
                            ),
                            else_=reason,
                        ),
                    )
                )

        return purchase_order_ids
