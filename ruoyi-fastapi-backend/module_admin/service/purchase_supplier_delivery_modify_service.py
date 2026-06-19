import json
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_supplier_delivery_dao import (
    PurchaseSupplierDeliveryChangeLogDao,
    PurchaseSupplierDeliveryDao,
    PurchaseSupplierDeliveryDetailDao,
    PurchaseSupplierDeliveryExceptionDao,
    PurchaseSupplierDeliveryModifyRequestDao,
)
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
    PurchaseSupplierDeliveryModifyRequest,
)
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryExceptionModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryModifyActionModel,
    PurchaseSupplierDeliveryModifyRequestModel,
    PurchaseSupplierDeliveryModifySubmitModel,
    PurchaseSupplierDeliveryUpdateModel,
)
from module_admin.service.purchase_supplier_delivery_quantity_service import PurchaseSupplierDeliveryQuantityService
from module_admin.service.purchase_supplier_delivery_tracking_service import PurchaseSupplierDeliveryTrackingService


class PurchaseSupplierDeliveryModifyService:
    """发货单修改申请、供应商确认和直接编辑审计。"""

    CANCELLED = 'cancelled'
    DIRECT_TO_OUTSOURCE = 'direct_to_outsource'
    MODIFY_NONE = 'none'
    MODIFY_PENDING = 'pending'
    MODIFY_CONFIRMED = 'confirmed'
    MODIFY_REJECTED = 'rejected'
    EXCEPTION_DELIVERY_MODIFY = 'delivery_modify'

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    async def generate_modify_request_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'DMR{today}'
        max_no = await db.scalar(
            select(func.max(PurchaseSupplierDeliveryModifyRequest.request_no)).where(
                PurchaseSupplierDeliveryModifyRequest.request_no.like(f'{prefix}%')
            )
        )
        sequence = 1
        if max_no and len(max_no) >= len(prefix) + 4:
            try:
                sequence = int(max_no[-4:]) + 1
            except ValueError:
                sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def assert_delivery_editable(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
        allow_pending_modify: bool = False,
    ) -> PurchaseSupplierDelivery:
        await PurchaseSupplierDeliveryTrackingService.sync_delivery_tracking(db, {delivery_id})
        delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        if not delivery:
            raise ValueError('渚涘簲鍟嗗彂璐у崟涓嶅瓨鍦?')
        if partner_id is not None and int(delivery.partner_id or 0) != int(partner_id):
            raise ValueError('鏃犳潈缂栬緫璇ュ彂璐у崟')
        if cls._clean_text(getattr(delivery, 'status', None)) == cls.CANCELLED:
            raise ValueError('宸插彇娑堢殑鍙戣揣鍗曚笉鑳界紪杈?')
        if not allow_pending_modify and cls._clean_text(getattr(delivery, 'modify_confirm_status', None)) == cls.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能直接修改')
        if float(delivery.received_qty or 0) > 0 or float(delivery.return_qty or 0) > 0:
            raise ValueError('鍙戣揣鍗曞凡鍏ュ簱锛屼笉鑳界紪杈?')
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        if not detail_list:
            raise ValueError('鍙戣揣鍗曟槑缁嗕笉瀛樺湪')
        for detail in detail_list:
            if float(detail.received_qty or 0) > 0 or float(detail.return_qty or 0) > 0:
                raise ValueError('鍙戣揣鍗曟槑缁嗗凡鍏ュ簱锛屼笉鑳界紪杈?')
            if detail.purchase_order_detail_id is None:
                raise ValueError('鍙戣揣鏄庣粏缂哄皯閲囪喘璁㈠崟缁戝畾')
        return delivery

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
    def model_from_modify_request(cls, request_row: PurchaseSupplierDeliveryModifyRequest) -> PurchaseSupplierDeliveryModifyRequestModel:
        model = PurchaseSupplierDeliveryModifyRequestModel.model_validate(request_row, from_attributes=True)
        model.before_data = cls.loads_modify_payload(model.before_payload)
        model.after_data = cls.loads_modify_payload(model.after_payload)
        return model

    @classmethod
    async def assert_delivery_modifiable(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
    ) -> PurchaseSupplierDelivery:
        delivery = await cls.assert_delivery_editable(db, delivery_id, partner_id, allow_pending_modify=True)
        if cls._clean_text(getattr(delivery, 'modify_confirm_status', None)) == cls.MODIFY_PENDING:
            raise ValueError('发货单存在待供应商确认的修改申请，不能重复修改')
        pending = await PurchaseSupplierDeliveryModifyRequestDao.get_pending_by_delivery_id(db, delivery_id)
        if pending:
            raise ValueError('发货单存在待供应商确认的修改申请，不能重复修改')
        return delivery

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
            direct_occupied_qty = await cls._get_direct_occupied_qty(db, delivery, order_detail_id)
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
    async def _get_direct_occupied_qty(cls, db: AsyncSession, delivery: PurchaseSupplierDelivery, order_detail_id: int) -> float:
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

    @classmethod
    async def create_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        payload: PurchaseSupplierDeliveryModifySubmitModel,
        user_id: int | None,
        user_name: str | None,
    ) -> PurchaseSupplierDeliveryModifyRequestModel:
        delivery = await cls.assert_delivery_modifiable(db, delivery_id)
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        if not detail_list:
            raise ValueError('发货单缺少明细，不能修改')
        reason = cls._clean_text(payload.change_reason)
        if not reason:
            raise ValueError('修改发货单必须填写修改原因')
        before_snapshot, after_snapshot = await cls.validate_delivery_modify_payload(db, delivery, detail_list, payload)
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.add(
            db,
            {
                'request_no': await cls.generate_modify_request_no(db),
                'delivery_id': delivery_id,
                'delivery_no': delivery.delivery_no,
                'partner_id': delivery.partner_id,
                'partner_name': delivery.partner_name,
                'before_payload': json.dumps(before_snapshot, ensure_ascii=False),
                'after_payload': json.dumps(after_snapshot, ensure_ascii=False),
                'change_reason': reason,
                'status': cls.MODIFY_PENDING,
                'requested_by': user_id,
                'requested_by_name': user_name,
                'requested_at': datetime.now(),
                'created_at': datetime.now(),
                'is_deleted': 0,
            },
        )
        first_detail = detail_list[0]
        exception_row = await PurchaseSupplierDeliveryExceptionDao.add(
            db,
            PurchaseSupplierDeliveryExceptionModel(
                delivery_id=delivery_id,
                delivery_detail_id=int(first_detail.id),
                purchase_order_id=getattr(first_detail, 'purchase_order_id', None),
                purchase_order_no=getattr(first_detail, 'purchase_order_no', None),
                purchase_order_detail_id=getattr(first_detail, 'purchase_order_detail_id', None),
                partner_id=getattr(delivery, 'partner_id', None),
                partner_name=getattr(delivery, 'partner_name', None),
                material_id=getattr(first_detail, 'material_id', None),
                material_no=getattr(first_detail, 'material_no', None),
                material_name=getattr(first_detail, 'material_name', None) or '发货单修改',
                exception_qty=0,
                exception_type=cls.EXCEPTION_DELIVERY_MODIFY,
                remark=cls.build_modify_exception_remark(delivery, before_snapshot, after_snapshot, reason),
                process_status='created',
                created_by=user_id,
                created_at=datetime.now(),
            ),
        )
        await PurchaseSupplierDeliveryModifyRequestDao.edit(
            db,
            {
                'id': int(request_row.id),
                'exception_id': int(exception_row.id),
                'updated_at': datetime.now(),
            },
        )
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'modify_confirm_status': cls.MODIFY_PENDING,
                'pending_modify_request_id': int(request_row.id),
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        await db.commit()
        updated_request = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, int(request_row.id))
        return cls.model_from_modify_request(updated_request or request_row)

    @classmethod
    async def get_supplier_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        partner_id: int,
    ) -> PurchaseSupplierDeliveryModifyRequestModel:
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, request_id)
        if not request_row:
            raise ValueError('发货单修改申请不存在')
        if int(getattr(request_row, 'partner_id', 0) or 0) != int(partner_id):
            raise ValueError('无权访问该发货单修改申请')
        return cls.model_from_modify_request(request_row)

    @classmethod
    async def confirm_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        partner_id: int,
        payload: PurchaseSupplierDeliveryModifyActionModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, request_id)
        if not request_row:
            raise ValueError('发货单修改申请不存在')
        if int(getattr(request_row, 'partner_id', 0) or 0) != int(partner_id):
            raise ValueError('无权确认该发货单修改申请')
        if getattr(request_row, 'status', None) != cls.MODIFY_PENDING:
            raise ValueError('该发货单修改申请已处理')
        delivery_id = int(request_row.delivery_id)
        await cls.assert_delivery_editable(db, delivery_id, partner_id, allow_pending_modify=True)
        after_snapshot = cls.loads_modify_payload(request_row.after_payload)
        before_snapshot = cls.loads_modify_payload(request_row.before_payload)
        after_delivery = after_snapshot.get('delivery', {})
        after_details = after_snapshot.get('details', [])
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'logistics_no': after_delivery.get('logistics_no'),
                'delivery_time': cls.parse_snapshot_datetime(after_delivery.get('delivery_time')),
                'expected_arrival_time': cls.parse_snapshot_datetime(after_delivery.get('expected_arrival_time')),
                'receive_site_id': after_delivery.get('receive_site_id'),
                'receive_site_name': after_delivery.get('receive_site_name'),
                'receive_site_type': after_delivery.get('receive_site_type'),
                'receiver_partner_id': after_delivery.get('receiver_partner_id'),
                'receiver_partner_name': after_delivery.get('receiver_partner_name'),
                'receiver_address': after_delivery.get('receiver_address'),
                'remark': after_delivery.get('remark'),
                'delivery_qty': float(after_delivery.get('delivery_qty') or 0),
                'modify_confirm_status': cls.MODIFY_NONE,
                'pending_modify_request_id': None,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        for item in after_details:
            await PurchaseSupplierDeliveryDetailDao.edit(
                db,
                {
                    'id': int(item.get('id')),
                    'delivery_qty': float(item.get('delivery_qty') or 0),
                    'remark': item.get('remark'),
                    'updated_at': datetime.now(),
                },
            )
        await PurchaseSupplierDeliveryTrackingService.sync_delivery_tracking(db, {delivery_id})
        await PurchaseSupplierDeliveryChangeLogDao.add(
            db,
            {
                'delivery_id': delivery_id,
                'delivery_no': request_row.delivery_no,
                'change_type': cls.resolve_delivery_change_type(before_snapshot, after_snapshot),
                'before_payload': json.dumps(before_snapshot, ensure_ascii=False),
                'after_payload': json.dumps(after_snapshot, ensure_ascii=False),
                'change_reason': request_row.change_reason,
                'changed_by': user_id,
                'changed_by_name': user_name,
                'changed_at': datetime.now(),
            },
        )
        await PurchaseSupplierDeliveryModifyRequestDao.edit(
            db,
            {
                'id': request_id,
                'status': cls.MODIFY_CONFIRMED,
                'supplier_remark': cls._clean_text(payload.supplier_remark) or None,
                'confirmed_by': user_id,
                'confirmed_by_name': user_name,
                'confirmed_at': datetime.now(),
                'updated_at': datetime.now(),
            },
        )
        if getattr(request_row, 'exception_id', None):
            await PurchaseSupplierDeliveryExceptionDao.edit(
                db,
                {
                    'id': int(request_row.exception_id),
                    'process_status': 'closed',
                    'process_remark': '供应商已确认发货单修改',
                    'updated_by': user_id,
                    'updated_at': datetime.now(),
                },
            )
        await db.commit()

    @classmethod
    async def reject_delivery_modify_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        partner_id: int,
        payload: PurchaseSupplierDeliveryModifyActionModel,
        user_id: int | None,
        user_name: str | None,
    ) -> None:
        request_row = await PurchaseSupplierDeliveryModifyRequestDao.get_by_id(db, request_id)
        if not request_row:
            raise ValueError('发货单修改申请不存在')
        if int(getattr(request_row, 'partner_id', 0) or 0) != int(partner_id):
            raise ValueError('无权驳回该发货单修改申请')
        if getattr(request_row, 'status', None) != cls.MODIFY_PENDING:
            raise ValueError('该发货单修改申请已处理')
        await PurchaseSupplierDeliveryModifyRequestDao.edit(
            db,
            {
                'id': request_id,
                'status': cls.MODIFY_REJECTED,
                'supplier_remark': cls._clean_text(payload.supplier_remark) or None,
                'confirmed_by': user_id,
                'confirmed_by_name': user_name,
                'confirmed_at': datetime.now(),
                'updated_at': datetime.now(),
            },
        )
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': int(request_row.delivery_id),
                'modify_confirm_status': cls.MODIFY_NONE,
                'pending_modify_request_id': None,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        if getattr(request_row, 'exception_id', None):
            await PurchaseSupplierDeliveryExceptionDao.edit(
                db,
                {
                    'id': int(request_row.exception_id),
                    'process_status': 'closed',
                    'process_remark': '供应商已驳回发货单修改',
                    'updated_by': user_id,
                    'updated_at': datetime.now(),
                },
            )
        await db.commit()

    @classmethod
    async def update_delivery_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        payload: PurchaseSupplierDeliveryUpdateModel,
        partner_id: int | None,
        user_id: int | None,
        user_name: str | None,
    ) -> PurchaseSupplierDelivery:
        delivery = await cls.assert_delivery_editable(db, delivery_id, partner_id)
        detail_list = await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id)
        if len(payload.detail_list or []) != len(detail_list):
            raise ValueError('鍙戣揣鍗曟槑缁嗕笉鍏佽鏂板鎴栧垹闄?')
        detail_map = {int(detail.id): detail for detail in detail_list if detail.id is not None}
        updated_details: list[PurchaseSupplierDeliveryDetail] = []
        order_detail_ids = set()
        for item in payload.detail_list:
            detail = detail_map.get(int(item.id))
            if detail is None:
                raise ValueError('鍙戣揣鍗曟槑缁嗕笉灞炰簬褰撳墠鍙戣揣鍗?')
            if float(item.delivery_qty or 0) <= 0:
                raise ValueError('鍙戣揣鏁伴噺蹇呴』澶т簬0')
            order_detail_ids.add(int(detail.purchase_order_detail_id or 0))
            updated_details.append(detail)

        if any(detail.purchase_order_detail_id is None for detail in updated_details):
            raise ValueError('鍙戣揣鏄庣粏缂哄皯閲囪喘璁㈠崟缁戝畾')

        order_detail_map = {}
        if order_detail_ids:
            order_detail_rows = (
                await db.execute(
                    select(
                        PurchaseOrderDetail.id,
                        PurchaseOrderDetail.quantity,
                    ).where(PurchaseOrderDetail.id.in_(sorted(order_detail_ids)))
                )
            ).mappings().all()
            order_detail_map = {
                int(row.get('id')): float(row.get('quantity') or 0)
                for row in order_detail_rows
                if row.get('id') is not None
            }

        for item in payload.detail_list:
            detail = detail_map[int(item.id)]
            order_detail_id = int(detail.purchase_order_detail_id or 0)
            order_quantity = float(order_detail_map.get(order_detail_id, 0))
            delivered_qty = await PurchaseSupplierDeliveryQuantityService.get_delivered_quantity(
                db,
                order_detail_id,
                exclude_delivery_id=delivery_id,
            )
            direct_occupied_qty = await cls._get_direct_occupied_qty(db, delivery, order_detail_id)
            available_qty = max(order_quantity - delivered_qty - direct_occupied_qty, 0)
            if float(item.delivery_qty or 0) > available_qty:
                material_name = detail.material_name or detail.material_no or detail.id
                raise ValueError(f'鐗╂枡[{material_name}]淇敼鍚庣殑鍙戣揣鏁伴噺涓嶈兘瓒呰繃鍓╀綑鍙彂鏁伴噺 {available_qty:g}')

        before_snapshot = cls.serialize_delivery_snapshot(delivery, detail_list)
        await PurchaseSupplierDeliveryDao.edit(
            db,
            {
                'id': delivery_id,
                'logistics_no': payload.logistics_no if payload.logistics_no is not None else delivery.logistics_no,
                'delivery_time': payload.delivery_time if payload.delivery_time is not None else delivery.delivery_time,
                'expected_arrival_time': (
                    payload.expected_arrival_time if payload.expected_arrival_time is not None else delivery.expected_arrival_time
                ),
                'receive_site_id': payload.receive_site_id if payload.receive_site_id is not None else delivery.receive_site_id,
                'receive_site_name': payload.receive_site_name if payload.receive_site_name is not None else delivery.receive_site_name,
                'receive_site_type': payload.receive_site_type if payload.receive_site_type is not None else delivery.receive_site_type,
                'receiver_partner_id': payload.receiver_partner_id if payload.receiver_partner_id is not None else delivery.receiver_partner_id,
                'receiver_partner_name': payload.receiver_partner_name if payload.receiver_partner_name is not None else delivery.receiver_partner_name,
                'receiver_address': payload.receiver_address if payload.receiver_address is not None else delivery.receiver_address,
                'remark': payload.remark if payload.remark is not None else delivery.remark,
                'updated_at': datetime.now(),
                'updated_by': user_id,
            },
        )
        for item in payload.detail_list:
            detail = detail_map[int(item.id)]
            update_dict = {
                'id': int(detail.id),
                'delivery_qty': float(item.delivery_qty or 0),
                'remark': item.remark if item.remark is not None else detail.remark,
                'updated_at': datetime.now(),
            }
            await PurchaseSupplierDeliveryDetailDao.edit(db, update_dict)
        await PurchaseSupplierDeliveryTrackingService.sync_delivery_tracking(db, {delivery_id})
        updated_delivery = await PurchaseSupplierDeliveryDao.get_by_id(db, delivery_id)
        after_snapshot = cls.serialize_delivery_snapshot(
            updated_delivery or delivery,
            await PurchaseSupplierDeliveryDetailDao.get_list_by_delivery_id(db, delivery_id),
        )
        change_type = cls.resolve_delivery_change_type(before_snapshot, after_snapshot)
        await PurchaseSupplierDeliveryChangeLogDao.add(
            db,
            {
                'delivery_id': delivery_id,
                'delivery_no': delivery.delivery_no,
                'change_type': change_type,
                'before_payload': json.dumps(before_snapshot, ensure_ascii=False),
                'after_payload': json.dumps(after_snapshot, ensure_ascii=False),
                'change_reason': cls._clean_text(payload.change_reason) or None,
                'changed_by': user_id,
                'changed_by_name': user_name,
                'changed_at': datetime.now(),
            },
        )
        await db.commit()
        return updated_delivery or delivery
