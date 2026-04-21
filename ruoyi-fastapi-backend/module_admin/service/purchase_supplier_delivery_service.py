from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
)
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel
from module_admin.entity.vo.material_inbound_vo import MaterialInboundModel, MaterialInboundPageQueryModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    DeletePurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryPageQueryModel,
    SupplierOrderConfirmModel,
    SupplierOrderProgressModel,
)


class PurchaseSupplierDeliveryService:
    """Supplier-side order acceptance, progress, shipment, and inbound visibility."""

    SHIPPING = 'shipping'
    PARTIAL_RECEIVED = 'partial_received'
    RECEIVED = 'received'
    CANCELLED = 'cancelled'

    @staticmethod
    def require_supplier_partner_id(partner_id: int | None) -> int:
        if partner_id is None:
            raise ValueError('当前账号未绑定物料供应商，不能使用供应商端功能')
        return int(partner_id)

    @classmethod
    async def generate_delivery_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PSD{today}'
        max_no = await db.scalar(
            select(func.max(PurchaseSupplierDelivery.delivery_no)).where(PurchaseSupplierDelivery.delivery_no.like(f'{prefix}%'))
        )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{prefix}{sequence:04d}'

    @staticmethod
    async def _get_order_for_partner(db: AsyncSession, order_id: int, partner_id: int) -> dict:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
        if not purchase_order:
            raise ValueError('采购订单不存在')
        if int(purchase_order.get('partner_id') or 0) != int(partner_id):
            raise ValueError('无权访问该采购订单')
        return purchase_order

    @staticmethod
    def _merge_display_values(values: list[str | None]) -> str | None:
        merged_values: list[str] = []
        seen_values: set[str] = set()
        for value in values:
            normalized_value = str(value or '').strip()
            if not normalized_value or normalized_value in seen_values:
                continue
            seen_values.add(normalized_value)
            merged_values.append(normalized_value)
        return ', '.join(merged_values) if merged_values else None

    @classmethod
    async def _get_part_no_map(cls, db: AsyncSession, part_ids: set[int]) -> dict[int, str | None]:
        normalized_part_ids = sorted({int(part_id) for part_id in part_ids if part_id is not None})
        if not normalized_part_ids:
            return {}
        part_list = await PartDao.get_part_list_by_ids(db, normalized_part_ids)
        return {
            int(part.id): part.part_no
            for part in part_list
            if getattr(part, 'id', None) is not None
        }

    @classmethod
    async def _get_order_display_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}
        order_rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.order_id.label('owner_id'),
                    PurchaseOrderDetail.mold_no.label('mold_no'),
                    PurchaseOrderDetail.part_id.label('part_id'),
                )
                .where(PurchaseOrderDetail.order_id.in_(normalized_order_ids))
                .order_by(PurchaseOrderDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls._get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in order_rows
                if row.get('part_id') is not None
            },
        )
        display_by_order_id: dict[int, dict[str, list[str | None]]] = {}
        for row in order_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            order_display = display_by_order_id.setdefault(int(owner_id), {'mold_values': [], 'part_values': []})
            order_display['mold_values'].append(row.get('mold_no'))
            order_display['part_values'].append(part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None)
        return {
            order_id: {
                'mold_no': cls._merge_display_values(display.get('mold_values', [])),
                'part_no': cls._merge_display_values(display.get('part_values', [])),
            }
            for order_id, display in display_by_order_id.items()
        }

    @classmethod
    async def _get_delivery_display_map(cls, db: AsyncSession, delivery_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_delivery_ids = sorted({int(delivery_id) for delivery_id in delivery_ids if delivery_id is not None})
        if not normalized_delivery_ids:
            return {}
        delivery_rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.delivery_id.label('owner_id'),
                    PurchaseSupplierDeliveryDetail.mold_no.label('detail_mold_no'),
                    PurchaseSupplierDeliveryDetail.part_no.label('detail_part_no'),
                    PurchaseOrderDetail.mold_no.label('order_mold_no'),
                    PurchaseOrderDetail.part_id.label('part_id'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .outerjoin(
                    PurchaseOrderDetail,
                    PurchaseOrderDetail.id == PurchaseSupplierDeliveryDetail.purchase_order_detail_id,
                )
                .where(PurchaseSupplierDeliveryDetail.delivery_id.in_(normalized_delivery_ids))
                .order_by(PurchaseSupplierDeliveryDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls._get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in delivery_rows
                if row.get('part_id') is not None
            },
        )
        display_by_delivery_id: dict[int, dict[str, list[str | None]]] = {}
        for row in delivery_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            delivery_display = display_by_delivery_id.setdefault(int(owner_id), {'mold_values': [], 'part_values': []})
            delivery_display['mold_values'].append(row.get('detail_mold_no') or row.get('order_mold_no'))
            delivery_display['part_values'].append(
                row.get('detail_part_no')
                or (part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None)
            )
        return {
            delivery_id: {
                'mold_no': cls._merge_display_values(display.get('mold_values', [])),
                'part_no': cls._merge_display_values(display.get('part_values', [])),
            }
            for delivery_id, display in display_by_delivery_id.items()
        }

    @classmethod
    async def _get_inbound_display_map(cls, db: AsyncSession, inbound_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_inbound_ids = sorted({int(inbound_id) for inbound_id in inbound_ids if inbound_id is not None})
        if not normalized_inbound_ids:
            return {}
        inbound_rows = (
            await db.execute(
                select(
                    MaterialInboundDetail.inbound_id.label('owner_id'),
                    MaterialInboundDetail.mold_no.label('mold_no'),
                    MaterialInboundDetail.part_id.label('part_id'),
                )
                .where(MaterialInboundDetail.inbound_id.in_(normalized_inbound_ids))
                .order_by(MaterialInboundDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls._get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in inbound_rows
                if row.get('part_id') is not None
            },
        )
        display_by_inbound_id: dict[int, dict[str, list[str | None]]] = {}
        for row in inbound_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            inbound_display = display_by_inbound_id.setdefault(int(owner_id), {'mold_values': [], 'part_values': []})
            inbound_display['mold_values'].append(row.get('mold_no'))
            inbound_display['part_values'].append(part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None)
        return {
            inbound_id: {
                'mold_no': cls._merge_display_values(display.get('mold_values', [])),
                'part_no': cls._merge_display_values(display.get('part_values', [])),
            }
            for inbound_id, display in display_by_inbound_id.items()
        }

    @classmethod
    async def _enrich_delivery_detail_list(
        cls, db: AsyncSession, detail_list: list[PurchaseSupplierDeliveryDetail]
    ) -> list[PurchaseSupplierDeliveryDetailModel]:
        if not detail_list:
            return []
        order_detail_ids = sorted(
            {
                int(detail.purchase_order_detail_id)
                for detail in detail_list
                if detail.purchase_order_detail_id is not None
            }
        )
        order_detail_map: dict[int, PurchaseOrderDetail] = {}
        part_ids: set[int] = set()
        if order_detail_ids:
            order_detail_rows = (
                await db.execute(select(PurchaseOrderDetail).where(PurchaseOrderDetail.id.in_(order_detail_ids)))
            ).scalars().all()
            order_detail_map = {
                int(order_detail.id): order_detail
                for order_detail in order_detail_rows
                if getattr(order_detail, 'id', None) is not None
            }
            part_ids = {
                int(order_detail.part_id)
                for order_detail in order_detail_rows
                if getattr(order_detail, 'part_id', None) is not None
            }
        part_no_map = await cls._get_part_no_map(db, part_ids)
        enriched_detail_list: list[PurchaseSupplierDeliveryDetailModel] = []
        for detail in detail_list:
            detail_model = PurchaseSupplierDeliveryDetailModel.model_validate(detail, from_attributes=True)
            order_detail = (
                order_detail_map.get(int(detail.purchase_order_detail_id))
                if detail.purchase_order_detail_id is not None
                else None
            )
            if not detail_model.mold_no and order_detail is not None:
                detail_model.mold_no = order_detail.mold_no
            if not detail_model.part_no and order_detail is not None and order_detail.part_id is not None:
                detail_model.part_no = part_no_map.get(int(order_detail.part_id))
            enriched_detail_list.append(detail_model)
        return enriched_detail_list

    @classmethod
    async def get_supplier_order_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, partner_id: int, is_page: bool = False
    ) -> PageModel:
        query_object.partner_id = partner_id
        result = await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        order_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        order_display_map = await cls._get_order_display_map(db, order_ids)
        for row in rows:
            order_id = row.get('id')
            if order_id is None:
                continue
            display = order_display_map.get(int(order_id), {})
            if not row.get('moldNo') and display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
        return result

    @classmethod
    async def get_supplier_order_detail_services(cls, db: AsyncSession, order_id: int, partner_id: int) -> dict:
        purchase_order = await cls._get_order_for_partner(db, order_id, partner_id)
        from module_admin.service.purchase_order_service import PurchaseOrderService

        purchase_order['detail_list'] = await PurchaseOrderService.get_purchase_order_detail_list_services(db, order_id)
        order_display_map = await cls._get_order_display_map(db, [order_id])
        display = order_display_map.get(int(order_id), {})
        if display.get('part_no'):
            purchase_order['part_no'] = display.get('part_no')
        return purchase_order

    @classmethod
    async def accept_supplier_order_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        purchase_order = await cls._get_order_for_partner(db, order_id, partner_id)
        if int(purchase_order.get('status') or 0) == 4:
            raise ValueError('采购订单已取消，供应商不能接单')
        update_dict = {
            'id': order_id,
            'supplier_confirm_status': 1,
            'supplier_confirm_time': datetime.now(),
            'supplier_confirm_user_id': user_id,
            'supplier_confirm_user_name': user_name,
            'supplier_confirm_remark': confirm_info.remark,
            'updated_at': datetime.now(),
            'updated_by': user_id,
        }
        if int(purchase_order.get('status') or 0) == 0:
            update_dict['status'] = 1
        await PurchaseOrderDao.edit_purchase_order_dao(
            db,
            update_dict,
        )
        await db.commit()

    @classmethod
    async def reject_supplier_order_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        confirm_info: SupplierOrderConfirmModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        await cls._get_order_for_partner(db, order_id, partner_id)
        await PurchaseOrderDao.edit_purchase_order_dao(
            db,
            {
                'id': order_id,
                'supplier_confirm_status': 2,
                'supplier_confirm_time': datetime.now(),
                'supplier_confirm_user_id': user_id,
                'supplier_confirm_user_name': user_name,
                'supplier_confirm_remark': confirm_info.remark,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await db.commit()

    @classmethod
    async def update_supplier_progress_services(
        cls,
        db: AsyncSession,
        order_detail_id: int,
        partner_id: int,
        progress_info: SupplierOrderProgressModel,
        user_id: int | None,
    ) -> None:
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, order_detail_id)
        if not order_detail or order_detail.order_id is None:
            raise ValueError('采购订单明细不存在')
        purchase_order = await cls._get_order_for_partner(db, int(order_detail.order_id), partner_id)

        latest_expected_date = progress_info.latest_expected_date
        order_expected_date = purchase_order.get('expected_date')
        delay_flag = 0
        if latest_expected_date and order_expected_date and latest_expected_date > order_expected_date:
            delay_flag = 1

        update_dict = {
            'id': order_detail_id,
            'updated_at': datetime.now(),
            'supplier_progress_percent': progress_info.supplier_progress_percent,
            'supplier_est_finish_time': progress_info.supplier_est_finish_time,
            'latest_expected_date': latest_expected_date,
            'delay_flag': delay_flag,
            'delay_reason': progress_info.delay_reason if delay_flag else None,
            'remark': progress_info.remark if progress_info.remark is not None else order_detail.remark,
        }
        await PurchaseOrderDetailDao.edit_purchase_order_detail_dao(
            db,
            {key: value for key, value in update_dict.items() if value is not None},
        )
        await db.commit()

    @classmethod
    async def _get_delivered_quantity(cls, db: AsyncSession, order_detail_id: int, exclude_delivery_id: int | None = None) -> float:
        return float(
            await db.scalar(
                select(func.coalesce(func.sum(PurchaseSupplierDeliveryDetail.delivery_qty), 0))
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseSupplierDeliveryDetail.purchase_order_detail_id == order_detail_id,
                    PurchaseSupplierDelivery.status != cls.CANCELLED,
                    PurchaseSupplierDelivery.id != exclude_delivery_id if exclude_delivery_id is not None else True,
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )

    @classmethod
    async def _fill_delivery_detail_snapshot(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        detail: PurchaseSupplierDeliveryDetailModel,
        purchase_order: dict,
    ) -> PurchaseOrderDetail:
        if detail.purchase_order_detail_id is None:
            raise ValueError('发货明细必须选择采购订单明细')
        order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, int(detail.purchase_order_detail_id))
        if not order_detail:
            raise ValueError('采购订单明细不存在')
        if int(order_detail.order_id or 0) != int(delivery.purchase_order_id or 0):
            raise ValueError('发货明细不属于当前采购订单')

        delivery_qty = float(detail.delivery_qty or 0)
        if delivery_qty <= 0:
            raise ValueError('发货数量必须大于0')
        delivered_qty = await cls._get_delivered_quantity(db, int(order_detail.id))
        order_qty = float(order_detail.quantity or 0)
        available_qty = max(order_qty - delivered_qty, 0)
        if delivery_qty > available_qty:
            material_name = order_detail.material_name or order_detail.material_no or order_detail.id
            raise ValueError(f'物料[{material_name}]本次发货数量不能超过剩余可发数量 {available_qty:g}')

        detail.purchase_order_id = int(delivery.purchase_order_id)
        detail.purchase_order_no = purchase_order.get('order_no')
        detail.material_id = order_detail.material_id
        detail.material_no = order_detail.material_no
        detail.material_name = order_detail.material_name
        detail.specification = order_detail.specification
        detail.unit = order_detail.unit
        detail.mold_no = order_detail.mold_no
        if order_detail.part_id is not None:
            part_no_map = await cls._get_part_no_map(db, {int(order_detail.part_id)})
            detail.part_no = part_no_map.get(int(order_detail.part_id))
        detail.received_qty = 0
        return order_detail

    @classmethod
    async def add_delivery_services(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDeliveryModel,
        partner_id: int,
        user_id: int | None,
    ) -> PurchaseSupplierDelivery:
        if delivery.purchase_order_id is None:
            raise ValueError('发货单必须选择采购订单')
        detail_list = delivery.detail_list or []
        if not detail_list:
            raise ValueError('发货单至少需要一条明细')

        purchase_order = await cls._get_order_for_partner(db, int(delivery.purchase_order_id), partner_id)
        if int(purchase_order.get('status') or 0) == 4:
            raise ValueError('采购订单已取消，不能发货')
        if int(purchase_order.get('supplier_confirm_status') or 0) != 1:
            raise ValueError('供应商未确认接单，不能发货')

        delivery.purchase_order_no = purchase_order.get('order_no')
        delivery.partner_id = partner_id
        delivery.partner_name = purchase_order.get('partner_name')
        delivery.delivery_no = delivery.delivery_no or await cls.generate_delivery_no(db)
        delivery.delivery_time = delivery.delivery_time or datetime.now()
        delivery.status = cls.SHIPPING
        delivery.received_qty = 0
        delivery.is_deleted = 0
        delivery.created_by = user_id

        total_qty = 0.0
        for detail in detail_list:
            await cls._fill_delivery_detail_snapshot(db, delivery, detail, purchase_order)
            total_qty += float(detail.delivery_qty or 0)
        delivery.delivery_qty = round(total_qty, 3)

        db_delivery = await PurchaseSupplierDeliveryDao.add(db, delivery)
        delivery.id = int(db_delivery.id)
        for detail in detail_list:
            detail.delivery_id = int(db_delivery.id)
            detail.delivery_no = db_delivery.delivery_no
            await PurchaseSupplierDeliveryDetailDao.add(db, detail)
        await db.commit()
        return db_delivery

    @classmethod
    async def get_delivery_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[PurchaseSupplierDeliveryModel]:
        result = await PurchaseSupplierDeliveryDao.get_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        delivery_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        delivery_display_map = await cls._get_delivery_display_map(db, delivery_ids)
        for row in rows:
            delivery_id = row.get('id')
            if delivery_id is None:
                continue
            display = delivery_display_map.get(int(delivery_id), {})
            if display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
        return result

    @classmethod
    async def get_delivery_detail_services(cls, db: AsyncSession, delivery_id: int) -> PurchaseSupplierDelivery | None:
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if delivery:
            detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
            delivery.detail_list = await cls._enrich_delivery_detail_list(db, detail_list)
            delivery_display_map = await cls._get_delivery_display_map(db, [delivery_id])
            display = delivery_display_map.get(int(delivery_id), {})
            delivery.mold_no = display.get('mold_no')
            delivery.part_no = display.get('part_no')
        return delivery

    @classmethod
    async def get_supplier_delivery_detail_services(
        cls, db: AsyncSession, delivery_id: int, partner_id: int
    ) -> PurchaseSupplierDelivery | None:
        delivery = await cls.get_delivery_detail_services(db, delivery_id)
        if delivery and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权访问该发货单')
        return delivery

    @classmethod
    async def cancel_delivery_services(cls, db: AsyncSession, delivery_id: int, partner_id: int | None, user_id: int | None) -> None:
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('供应商发货单不存在')
        if partner_id is not None and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('无权取消该发货单')
        if float(delivery.received_qty or 0) > 0:
            raise ValueError('已有入库数量的发货单不能取消')
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'status': cls.CANCELLED,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await db.commit()

    @classmethod
    async def delete_delivery_services(cls, db: AsyncSession, delete_delivery: DeletePurchaseSupplierDeliveryModel) -> None:
        delivery_ids = [int(item) for item in delete_delivery.ids.split(',') if item]
        for delivery_id in delivery_ids:
            delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
            if delivery and float(delivery.received_qty or 0) > 0:
                raise ValueError('已有入库数量的发货单不能删除')
        for delivery_id in delivery_ids:
            await PurchaseSupplierDeliveryDetailDao.delete_by_delivery_id(db, delivery_id)
        await PurchaseSupplierDeliveryDao.delete(db, delivery_ids)
        await db.commit()

    @classmethod
    async def create_inbound_from_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('供应商发货单不存在')
        if delivery.status == cls.CANCELLED:
            raise ValueError('已取消发货单不能入库')
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        inbound_detail_list: list[MaterialInboundDetailModel] = []
        for detail in detail_list:
            remaining_qty = round(float(detail.delivery_qty or 0) - float(detail.received_qty or 0), 3)
            if remaining_qty <= 0:
                continue
            inbound_detail_list.append(
                MaterialInboundDetailModel(
                    order_id=detail.purchase_order_id,
                    order_no=detail.purchase_order_no,
                    order_detail_id=detail.purchase_order_detail_id,
                    supplier_delivery_id=int(delivery.id),
                    supplier_delivery_detail_id=int(detail.id),
                    material_id=detail.material_id,
                    material_no=detail.material_no,
                    material_name=detail.material_name,
                    specification=detail.specification,
                    unit=detail.unit,
                    order_quantity=detail.delivery_qty,
                    inbound_quantity=remaining_qty,
                    qualified_quantity=remaining_qty,
                    unqualified_quantity=0,
                )
            )
        if not inbound_detail_list:
            raise ValueError('该发货单没有剩余可入库数量')

        inbound = MaterialInboundModel(
            order_id=delivery.purchase_order_id,
            order_no=delivery.purchase_order_no,
            partner_id=delivery.partner_id,
            partner_name=delivery.partner_name,
            inbound_type=1,
            status=0,
            inspect_result=1,
            inbound_date=datetime.now(),
            remark=f'由供应商发货单 {delivery.delivery_no} 生成',
            created_by=user_id,
            created_at=datetime.now(),
            detail_list=inbound_detail_list,
        )
        from module_admin.service.material_inbound_service import MaterialInboundService

        await MaterialInboundService.add_material_inbound_services(db, inbound, user_name)

    @classmethod
    async def sync_delivery_tracking(cls, db: AsyncSession, delivery_ids: set[int]) -> None:
        for delivery_id in {int(item) for item in delivery_ids if item is not None}:
            delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
            if not delivery:
                continue
            detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
            if not detail_list:
                continue

            detail_ids = [int(item.id) for item in detail_list if item.id is not None]
            order_detail_ids = {
                int(item.purchase_order_detail_id)
                for item in detail_list
                if item.purchase_order_detail_id is not None
            }

            linked_received_map: dict[int, float] = {}
            if detail_ids:
                linked_rows = (
                    await db.execute(
                        select(
                            MaterialInboundDetail.supplier_delivery_detail_id.label('detail_id'),
                            func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0).label('received_qty'),
                        )
                        .select_from(MaterialInboundDetail)
                        .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                        .where(
                            MaterialInboundDetail.supplier_delivery_detail_id.in_(detail_ids),
                            func.coalesce(MaterialInbound.status, 0) == 1,
                            func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                        )
                        .group_by(MaterialInboundDetail.supplier_delivery_detail_id)
                    )
                ).mappings().all()
                linked_received_map = {
                    int(item.get('detail_id')): float(item.get('received_qty') or 0)
                    for item in linked_rows
                    if item.get('detail_id') is not None
                }

            order_received_map: dict[int, float] = {}
            if order_detail_ids:
                order_rows = (
                    await db.execute(
                        select(
                            MaterialInboundDetail.order_detail_id.label('order_detail_id'),
                            func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0).label('received_qty'),
                        )
                        .select_from(MaterialInboundDetail)
                        .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                        .where(
                            MaterialInboundDetail.order_detail_id.in_(order_detail_ids),
                            func.coalesce(MaterialInbound.status, 0) == 1,
                            func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                        )
                        .group_by(MaterialInboundDetail.order_detail_id)
                    )
                ).mappings().all()
                order_received_map = {
                    int(item.get('order_detail_id')): float(item.get('received_qty') or 0)
                    for item in order_rows
                    if item.get('order_detail_id') is not None
                }

            details_by_order_detail: dict[int, list[PurchaseSupplierDeliveryDetail]] = {}
            for detail in detail_list:
                if detail.purchase_order_detail_id is None:
                    continue
                details_by_order_detail.setdefault(int(detail.purchase_order_detail_id), []).append(detail)

            fallback_remaining_by_order_detail: dict[int, float] = {}
            for order_detail_id, order_received_qty in order_received_map.items():
                related_details = details_by_order_detail.get(order_detail_id, [])
                linked_total = 0.0
                for related in related_details:
                    related_id = int(related.id) if related.id is not None else None
                    linked_total += linked_received_map.get(related_id, 0.0) if related_id is not None else 0.0
                fallback_remaining_by_order_detail[order_detail_id] = max(order_received_qty - linked_total, 0.0)

            total_received_qty = 0.0
            for detail in detail_list:
                detail_id = int(detail.id) if detail.id is not None else None
                received_qty = linked_received_map.get(detail_id, 0.0) if detail_id is not None else 0.0

                # Fallback: if inbound details are not linked by supplier_delivery_detail_id,
                # allocate confirmed inbound quantity by purchase_order_detail_id to avoid stale "在途".
                if (
                    received_qty <= 0
                    and detail.purchase_order_detail_id is not None
                    and int(detail.purchase_order_detail_id) in fallback_remaining_by_order_detail
                ):
                    order_detail_id = int(detail.purchase_order_detail_id)
                    fallback_left = fallback_remaining_by_order_detail.get(order_detail_id, 0.0)
                    if fallback_left > 0:
                        received_qty = min(float(detail.delivery_qty or 0), fallback_left)
                        fallback_remaining_by_order_detail[order_detail_id] = max(fallback_left - received_qty, 0.0)

                total_received_qty += received_qty
                await PurchaseSupplierDeliveryDetailDao.edit(
                    db,
                    {
                        'id': int(detail.id),
                        'received_qty': round(received_qty, 3),
                        'updated_at': datetime.now(),
                    },
                )

            delivery_qty = float(delivery.delivery_qty or 0)
            total_received_qty = round(total_received_qty, 3)
            if total_received_qty <= 0:
                status = cls.SHIPPING
            elif total_received_qty < delivery_qty:
                status = cls.PARTIAL_RECEIVED
            else:
                status = cls.RECEIVED
            if delivery.status == cls.CANCELLED:
                status = cls.CANCELLED
            await PurchaseSupplierDeliveryDao.edit(
                db,
                {
                    'id': delivery_id,
                    'received_qty': total_received_qty,
                    'status': status,
                    'updated_at': datetime.now(),
                },
            )

    @classmethod
    async def get_supplier_inbound_list_services(
        cls, db: AsyncSession, query_object: MaterialInboundPageQueryModel, partner_id: int, is_page: bool = False
    ) -> PageModel:
        query_object.partner_id = partner_id
        result = await MaterialInboundDao.get_material_inbound_list(db, query_object, is_page)
        rows = result.rows if is_page else result
        inbound_ids = [int(row.get('id')) for row in rows if row.get('id') is not None]
        inbound_display_map = await cls._get_inbound_display_map(db, inbound_ids)
        for row in rows:
            inbound_id = row.get('id')
            if inbound_id is None:
                continue
            display = inbound_display_map.get(int(inbound_id), {})
            if display.get('mold_no'):
                row['moldNo'] = display.get('mold_no')
            if display.get('part_no'):
                row['partNo'] = display.get('part_no')
        return result
