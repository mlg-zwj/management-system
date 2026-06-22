import json
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
    PurchaseSupplierDeliveryModifyRequest,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryModifyRequestModel,
    PurchaseSupplierDeliveryModifySubmitModel,
)
from module_admin.service.purchase_supplier_delivery_quantity_service import PurchaseSupplierDeliveryQuantityService


class PurchaseSupplierDeliveryModifySnapshotService:
    """发货单修改的快照、预览和 payload 校验。"""

    CANCELLED = 'cancelled'
    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'
    MODIFY_NONE = 'none'

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def serialize_delivery_snapshot(
        cls,
        delivery: PurchaseSupplierDelivery,
        detail_list: list[PurchaseSupplierDeliveryDetail],
    ) -> dict:
        return {
            'delivery': {
                'id': int(getattr(delivery, 'id', 0) or 0),
                'delivery_no': getattr(delivery, 'delivery_no', None),
                'logistics_no': getattr(delivery, 'logistics_no', None),
                'delivery_time': getattr(delivery, 'delivery_time', None).isoformat() if getattr(delivery, 'delivery_time', None) else None,
                'expected_arrival_time': getattr(delivery, 'expected_arrival_time', None).isoformat() if getattr(delivery, 'expected_arrival_time', None) else None,
                'receive_site_id': getattr(delivery, 'receive_site_id', None),
                'receive_site_name': getattr(delivery, 'receive_site_name', None),
                'receive_site_type': getattr(delivery, 'receive_site_type', None),
                'receiver_partner_id': getattr(delivery, 'receiver_partner_id', None),
                'receiver_partner_name': getattr(delivery, 'receiver_partner_name', None),
                'receiver_address': getattr(delivery, 'receiver_address', None),
                'remark': getattr(delivery, 'remark', None),
                'delivery_qty': float(delivery.delivery_qty or 0),
                'status': getattr(delivery, 'status', None),
                'arrival_status': getattr(delivery, 'arrival_status', None),
            },
            'details': [
                {
                    'id': int(detail.id or 0),
                    'delivery_qty': float(detail.delivery_qty or 0),
                    'remark': getattr(detail, 'remark', None),
                }
                for detail in detail_list
            ],
        }

    @classmethod
    def resolve_delivery_change_type(cls, before_snapshot: dict, after_snapshot: dict) -> str:
        before_delivery = before_snapshot.get('delivery', {})
        after_delivery = after_snapshot.get('delivery', {})
        before_details = before_snapshot.get('details', [])
        after_details = after_snapshot.get('details', [])
        header_changed = any(before_delivery.get(key) != after_delivery.get(key) for key in (
            'logistics_no',
            'delivery_time',
            'expected_arrival_time',
            'receive_site_id',
            'receive_site_name',
            'receive_site_type',
            'receiver_partner_id',
            'receiver_partner_name',
            'receiver_address',
            'remark',
        ))
        detail_changed = any(
            before_item.get('delivery_qty') != after_item.get('delivery_qty') or before_item.get('remark') != after_item.get('remark')
            for before_item, after_item in zip(before_details, after_details)
        )
        if header_changed and detail_changed:
            return 'edit_full'
        if detail_changed:
            return 'edit_detail'
        return 'edit_header'

    @classmethod
    def loads_modify_payload(cls, payload: str | None) -> dict:
        if not payload:
            return {}
        try:
            data = json.loads(payload)
        except (TypeError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    @classmethod
    def parse_snapshot_datetime(cls, value):
        if value is None or isinstance(value, datetime):
            return value
        text_value = cls._clean_text(value)
        if not text_value:
            return None
        try:
            return datetime.fromisoformat(text_value)
        except ValueError:
            return None

    @classmethod
    def model_from_modify_request(
        cls,
        request_row: PurchaseSupplierDeliveryModifyRequest,
    ) -> PurchaseSupplierDeliveryModifyRequestModel:
        model = PurchaseSupplierDeliveryModifyRequestModel.model_validate(request_row, from_attributes=True)
        model.before_data = cls.loads_modify_payload(model.before_payload)
        model.after_data = cls.loads_modify_payload(model.after_payload)
        return model

    @classmethod
    async def get_delivery_modify_preview_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        *,
        delivery_service,
    ) -> PurchaseSupplierDeliveryModel | None:
        delivery = await delivery_service.get_delivery_detail_services(db, delivery_id)
        if not delivery:
            return None
        model = PurchaseSupplierDeliveryModel.model_validate(delivery, from_attributes=True)
        model.modify_confirm_status = getattr(delivery, 'modify_confirm_status', None) or cls.MODIFY_NONE
        model.pending_modify_request_id = getattr(delivery, 'pending_modify_request_id', None)
        return model

    @classmethod
    def build_after_snapshot(
        cls,
        delivery: PurchaseSupplierDelivery,
        detail_list: list[PurchaseSupplierDeliveryDetail],
        payload: PurchaseSupplierDeliveryModifySubmitModel,
    ) -> dict:
        before_snapshot = cls.serialize_delivery_snapshot(delivery, detail_list)
        after_snapshot = json.loads(json.dumps(before_snapshot, ensure_ascii=False))
        after_delivery = after_snapshot.get('delivery', {})
        for field, attr in (
            ('logistics_no', 'logistics_no'),
            ('delivery_time', 'delivery_time'),
            ('expected_arrival_time', 'expected_arrival_time'),
            ('receive_site_id', 'receive_site_id'),
            ('receive_site_name', 'receive_site_name'),
            ('receive_site_type', 'receive_site_type'),
            ('receiver_partner_id', 'receiver_partner_id'),
            ('receiver_partner_name', 'receiver_partner_name'),
            ('receiver_address', 'receiver_address'),
            ('remark', 'remark'),
        ):
            value = getattr(payload, attr, None)
            if value is None:
                continue
            if isinstance(value, datetime):
                after_delivery[field] = value.isoformat()
            else:
                after_delivery[field] = value

        detail_payload_map = {int(item.id): item for item in payload.detail_list}
        for item in after_snapshot.get('details', []):
            detail_payload = detail_payload_map.get(int(item.get('id') or 0))
            if not detail_payload:
                continue
            item['delivery_qty'] = float(detail_payload.delivery_qty or 0)
            if detail_payload.remark is not None:
                item['remark'] = detail_payload.remark
        after_delivery['delivery_qty'] = round(
            sum(float(item.get('delivery_qty') or 0) for item in after_snapshot.get('details', [])),
            3,
        )
        return after_snapshot

    @classmethod
    async def validate_delivery_modify_payload(
        cls,
        db: AsyncSession,
        delivery: PurchaseSupplierDelivery,
        detail_list: list[PurchaseSupplierDeliveryDetail],
        payload: PurchaseSupplierDeliveryModifySubmitModel,
    ) -> tuple[dict, dict]:
        if len(payload.detail_list or []) != len(detail_list):
            raise ValueError('修改发货单必须提交完整明细')
        detail_map = {int(detail.id): detail for detail in detail_list if detail.id is not None}
        order_detail_ids = set()
        for item in payload.detail_list:
            detail = detail_map.get(int(item.id))
            if detail is None:
                raise ValueError('发货明细不属于当前发货单')
            if float(item.delivery_qty or 0) < 0:
                raise ValueError('修改后发货数量不能小于 0')
            if detail.purchase_order_detail_id is None:
                raise ValueError('发货明细缺少采购订单明细，不能修改')
            order_detail_ids.add(int(detail.purchase_order_detail_id))

        order_detail_map = {}
        if order_detail_ids:
            rows = (
                await db.execute(
                    select(PurchaseOrderDetail.id, PurchaseOrderDetail.quantity).where(
                        PurchaseOrderDetail.id.in_(sorted(order_detail_ids))
                    )
                )
            ).mappings().all()
            order_detail_map = {int(row.get('id')): float(row.get('quantity') or 0) for row in rows}

        for item in payload.detail_list:
            detail = detail_map[int(item.id)]
            order_detail_id = int(detail.purchase_order_detail_id or 0)
            order_quantity = float(order_detail_map.get(order_detail_id, 0))
            delivered_qty = await PurchaseSupplierDeliveryQuantityService.get_delivered_quantity(
                db,
                order_detail_id,
                exclude_delivery_id=int(delivery.id),
            )
            direct_occupied_qty = await cls.get_direct_occupied_qty(db, delivery, order_detail_id)
            available_qty = max(order_quantity - delivered_qty - direct_occupied_qty, 0)
            if float(item.delivery_qty or 0) > available_qty:
                material_name = detail.material_name or detail.material_no or detail.id
                raise ValueError(f'物料[{material_name}]修改后发货数量不能超过剩余可发数量 {available_qty:g}')

        before_snapshot = cls.serialize_delivery_snapshot(delivery, detail_list)
        after_snapshot = cls.build_after_snapshot(delivery, detail_list, payload)
        if before_snapshot == after_snapshot:
            raise ValueError('未修改任何发货单内容')
        return before_snapshot, after_snapshot

    @classmethod
    async def get_direct_occupied_qty(cls, db: AsyncSession, delivery: PurchaseSupplierDelivery, order_detail_id: int) -> float:
        if cls._clean_text(getattr(delivery, 'receive_mode', None)) == cls.DIRECT_TO_OUTSOURCE:
            return 0.0
        return float(
            await db.scalar(
                select(func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0))
                .select_from(PurchaseDirectDelivery)
                .where(
                    PurchaseDirectDelivery.purchase_order_detail_id == order_detail_id,
                    PurchaseDirectDelivery.status != cls.CANCELLED,
                    func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                )
            )
            or 0
        )

    @classmethod
    def build_modify_exception_remark(
        cls,
        delivery: PurchaseSupplierDelivery,
        before_snapshot: dict,
        after_snapshot: dict,
        reason: str,
    ) -> str:
        changed_lines = []
        before_map = {int(item.get('id') or 0): item for item in before_snapshot.get('details', [])}
        for item in after_snapshot.get('details', []):
            detail_id = int(item.get('id') or 0)
            before_item = before_map.get(detail_id, {})
            before_qty = float(before_item.get('delivery_qty') or 0)
            after_qty = float(item.get('delivery_qty') or 0)
            if before_qty != after_qty:
                changed_lines.append(f'明细{detail_id}: {before_qty:g}→{after_qty:g}')
        summary = '；'.join(changed_lines) if changed_lines else '主信息变更'
        return f'仓库发起发货单修改，原因：{reason}；变更：{summary}'
