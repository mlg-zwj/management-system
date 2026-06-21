from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionConfirmModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderBatchCreateItemModel, PurchaseOrderBatchCreateResultModel
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService


class PurchaseDecisionGroupSnapshotService:
    """Shared helpers for purchase decision group snapshots, status, and order creation inputs."""

    DEFAULT_FACTORY_RECEIVE_SITE = {
        'receive_site_id': None,
        'receive_site_name': '本厂默认仓',
        'receive_site_type': 'factory',
        'receive_address_snapshot': None,
    }

    DEFAULT_OUTSOURCE_RECEIVE_SITE = {
        'receive_site_id': None,
        'receive_site_name': '委外默认点',
        'receive_site_type': 'outsource',
        'receive_address_snapshot': None,
    }

    @staticmethod
    def clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def to_number(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def to_decimal(cls, value) -> Decimal:
        try:
            return Decimal(str(value or 0)).quantize(Decimal('0.001'))
        except Exception:
            return Decimal('0')

    @staticmethod
    def get_detail_value(detail, field_name: str, default=None):
        if isinstance(detail, dict):
            return detail.get(field_name, default)
        return getattr(detail, field_name, default)

    @staticmethod
    def get_group_value(group, field_name: str, default=None):
        if isinstance(group, dict):
            return group.get(field_name, default)
        return getattr(group, field_name, default)

    @classmethod
    def derive_order_no_from_group_no(cls, group_no: str | None) -> str:
        value = str(group_no or '').strip()
        if not value.startswith('PG') or len(value) <= 2:
            raise ValueError('Invalid split group no; cannot derive purchase order no')
        return f'PO{value[2:]}'

    @classmethod
    def existing_order_batch_result(
        cls,
        group_snapshot: dict,
        order_id: int,
        order_no: str,
    ) -> PurchaseOrderBatchCreateResultModel:
        return PurchaseOrderBatchCreateResultModel(
            order_count=1,
            total_detail_count=int(group_snapshot.get('detail_count') or 0),
            total_quantity=cls.to_number(group_snapshot.get('total_quantity', 0)),
            total_amount=round(float(group_snapshot.get('final_confirmed_price') or group_snapshot.get('total_amount') or 0), 2),
            orders=[
                PurchaseOrderBatchCreateItemModel(
                    order_id=int(order_id),
                    order_no=str(order_no),
                    supplier_id=int(group_snapshot['supplier_id']),
                    supplier_name=group_snapshot.get('supplier_name'),
                    mold_id=group_snapshot.get('mold_id'),
                    mold_no=group_snapshot.get('mold_no'),
                    receive_mode=group_snapshot.get('receive_mode') or 'company_warehouse',
                    receive_party_type='company',
                    receive_party_id=None,
                    receive_party_name=None,
                    request_ids=[int(group_snapshot['request_id'])] if group_snapshot.get('request_id') is not None else [],
                    request_nos=[group_snapshot['request_no']] if group_snapshot.get('request_no') else [],
                    detail_count=int(group_snapshot.get('detail_count') or 0),
                    total_quantity=cls.to_number(group_snapshot.get('total_quantity', 0)),
                    total_amount=round(float(group_snapshot.get('final_confirmed_price') or group_snapshot.get('total_amount') or 0), 2),
                )
            ],
        )

    @classmethod
    async def resolve_group_delivery_date(cls, db: AsyncSession, group_snapshot: dict) -> object:
        delivery_date = group_snapshot.get('delivery_date')
        if delivery_date is not None:
            return delivery_date
        request_id = group_snapshot.get('request_id')
        if request_id is None:
            return delivery_date
        try:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(request_id))
        except Exception:
            return delivery_date
        return getattr(purchase_request, 'expected_date', None) if purchase_request else None

    @classmethod
    async def is_price_exception_resolved(
        cls,
        db: AsyncSession,
        *,
        group_snapshot: dict,
        payload: PurchaseDecisionConfirmModel,
        supplier_id: int,
        decision_service,
    ) -> bool:
        abnormal_reason = cls.clean_text(group_snapshot.get('abnormal_reason'))
        if abnormal_reason == 'steel_price_missing':
            return payload.final_confirmed_price is not None
        if abnormal_reason != 'hardware_price_missing':
            return False

        if payload.final_confirmed_price is not None:
            return True
        if not PurchaseWorkbenchService._is_hardware_biz_type(group_snapshot.get('biz_type')):
            return False

        details = decision_service._snapshot_group_details(
            await PurchaseRequestSplitGroupDao.list_group_details(db, int(group_snapshot['id']))
        )
        if not details:
            return False

        pricing_group = {**group_snapshot, 'supplier_id': supplier_id}
        pricing_payload = await decision_service._resolve_group_pricing(db, pricing_group, details)
        detail_rows = pricing_payload.get('detail_rows', [])
        return bool(detail_rows) and all(item.get('unit_price') is not None for item in detail_rows)

    @classmethod
    def snapshot_group(cls, group) -> dict:
        snapshot_fields = (
            'id',
            'group_no',
            'request_id',
            'request_no',
            'supplier_id',
            'supplier_name',
            'group_uid',
            'biz_type',
            'category_name',
            'mold_id',
            'mold_no',
            'receive_mode',
            'receive_site_id',
            'receive_site_name',
            'receive_site_type',
            'receive_address_snapshot',
            'detail_count',
            'total_quantity',
            'total_amount',
            'delivery_date',
            'pricing_mode',
            'suggested_price',
            'final_confirmed_price',
            'pricing_remark',
            'group_status',
            'current_stage_code',
            'abnormal_flag',
            'abnormal_reason',
            'abnormal_note',
            'frozen_flag',
            'order_id',
            'order_no',
        )
        snapshot = {field: cls.get_group_value(group, field, None) for field in snapshot_fields}
        if snapshot.get('receive_site_id') is None:
            receive_mode = cls.clean_text(snapshot.get('receive_mode'))
            fallback = cls.DEFAULT_OUTSOURCE_RECEIVE_SITE if receive_mode == 'direct_to_outsource' else cls.DEFAULT_FACTORY_RECEIVE_SITE
            for key, value in fallback.items():
                if snapshot.get(key) is None:
                    snapshot[key] = value
        return snapshot

    @classmethod
    async def get_group_for_order_creation(cls, db: AsyncSession, group_id: int):
        if isinstance(db, AsyncSession):
            return await PurchaseRequestSplitGroupDao.get_group_by_id_for_update(db, group_id)
        return await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)

    @classmethod
    def snapshot_group_details(cls, details: list) -> list[dict]:
        snapshot_fields = (
            'request_detail_id',
            'material_no',
            'material_name',
            'specification',
            'material_mark',
            'part_name',
            'group_quantity',
            'weight',
            'length',
            'quantity',
            'unit_price',
            'total_price',
            'steel_base_unit_price',
            'steel_long_fee_rule_id',
            'steel_long_fee_price',
        )
        snapshots: list[dict] = []
        for detail in details:
            snapshots.append({field: cls.get_detail_value(detail, field, None) for field in snapshot_fields})
        return snapshots

    @classmethod
    async def resolve_group_mold_snapshot(cls, db: AsyncSession, group_snapshot: dict) -> tuple[int | None, str | None]:
        raw_mold_id = group_snapshot.get('mold_id')
        mold_id = int(raw_mold_id) if raw_mold_id not in (None, '') else None
        mold_no = cls.clean_text(group_snapshot.get('mold_no'))
        if mold_id is not None:
            return mold_id, mold_no
        if not mold_no:
            return None, None

        mold = await MoldDao.get_mold_by_mold_no(db, mold_no)
        if not mold:
            return None, mold_no
        resolved_mold_id = int(mold.id) if getattr(mold, 'id', None) is not None else None
        resolved_mold_no = getattr(mold, 'mold_no', None) or mold_no
        return resolved_mold_id, resolved_mold_no

    @classmethod
    async def load_group_detail_source_map(cls, db: AsyncSession, details: list) -> dict[int, object]:
        detail_ids = [
            int(cls.get_detail_value(item, 'request_detail_id', 0) or 0)
            for item in details
            if cls.get_detail_value(item, 'request_detail_id', None) is not None
        ]
        if not detail_ids:
            return {}
        if not hasattr(db, 'execute'):
            return {}
        source_details = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, detail_ids)
        return {
            int(item.id): item
            for item in source_details
            if getattr(item, 'id', None) is not None
        }

    @classmethod
    def build_status_label(cls, group) -> str:
        status = (
            cls.clean_text(cls.get_group_value(group, 'group_status', None))
            or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
        )
        label = PurchaseStatusRegistry.label_split_group_status(status)
        return label if label != status else '待决策'

    @classmethod
    def normalize_group_status(cls, group) -> str:
        raw_status = cls.clean_text(cls.get_group_value(group, 'group_status', None))
        status = raw_status or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
        if status == PurchaseStatusRegistry.GROUP_STATUS_ORDERED:
            return status
        if raw_status:
            return status
        if cls.get_group_value(group, 'delivery_date', None):
            return PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
        if cls.get_group_value(group, 'supplier_id', None):
            return PurchaseStatusRegistry.GROUP_STATUS_PENDING_DELIVERY_CONFIRM
        return status

    @classmethod
    def default_pricing_mode(cls, biz_type: str | None) -> str:
        normalized = cls.clean_text(biz_type)
        if normalized in {'steel', 'steel_plate'}:
            return 'weight_based'
        if normalized in {'hardware', 'hardware_standard'}:
            return 'detail_sum'
        return 'system_price'
