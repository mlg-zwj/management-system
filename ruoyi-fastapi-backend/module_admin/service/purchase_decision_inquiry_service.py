from __future__ import annotations

import sys
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.procure_price_dao import ProcurePriceDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import PurchaseSupplierAiDispatch, PurchaseSupplierAiMessage
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionGroupInquirySendModel,
    PurchaseDecisionGroupInquirySendResultModel,
    PurchaseDecisionGroupInquirySupplierResultModel,
    PurchaseDecisionSupplierInquirySendModel,
    PurchaseDecisionSupplierInquirySendResultModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService
from module_entrust.entity.do.entrust_do import EntrustInvitation, EntrustOutsourceRequest


class PurchaseDecisionInquiryService:
    """五金采购决策向供应商发送询价。"""

    @staticmethod
    def _decision_service(decision_service=None):
        if decision_service is not None:
            return decision_service
        from module_admin.service.purchase_decision_service import PurchaseDecisionService

        return PurchaseDecisionService

    @staticmethod
    def _facade_module_attr(decision_service, name: str, fallback):
        if decision_service is None:
            return fallback
        module_name = getattr(decision_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def send_supplier_inquiry_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionSupplierInquirySendModel,
        operator_id: int,
        decision_service=None,
    ) -> PurchaseDecisionSupplierInquirySendResultModel:
        service = cls._decision_service(decision_service)
        split_group_dao = cls._facade_module_attr(service, 'PurchaseRequestSplitGroupDao', PurchaseRequestSplitGroupDao)
        procure_price_dao = cls._facade_module_attr(service, 'ProcurePriceDao', ProcurePriceDao)
        workbench_service = cls._facade_module_attr(service, 'PurchaseWorkbenchService', PurchaseWorkbenchService)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)
        entrust_request_model = cls._facade_module_attr(service, 'EntrustOutsourceRequest', EntrustOutsourceRequest)
        entrust_invitation_model = cls._facade_module_attr(service, 'EntrustInvitation', EntrustInvitation)

        group = await split_group_dao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = service._snapshot_group(group)
        if not workbench_service._is_hardware_biz_type(group_snapshot.get('biz_type')):
            raise ValueError('只有五金拆单组支持供应商询价')

        supplier_id = int(payload.supplier_id)
        supplier = await procure_price_dao.get_supplier_by_id(db, supplier_id)
        if not supplier:
            raise ValueError('询价供应商不存在')
        candidates = await service._get_or_rebuild_group_candidates(db, group_id, group_snapshot)
        candidate_ids = {
            int(getattr(candidate, 'partner_id'))
            for candidate in candidates
            if getattr(candidate, 'partner_id', None) is not None
        }
        if candidate_ids and supplier_id not in candidate_ids:
            raise ValueError('询价供应商不属于当前拆单组候选供应商')

        detail_rows = service._snapshot_group_details(await split_group_dao.list_group_details(db, group_id))
        if not detail_rows:
            raise ValueError('当前拆单组没有可询价明细')

        group_no = str(group_snapshot.get('group_no') or group_id)
        title = f'采购询价信息 - {group_no}'
        delivery_date = await service._resolve_group_delivery_date(db, group_snapshot)
        delivery_date_value = cls.date_value(delivery_date)
        today = datetime.now().date()
        scope_json = cls.build_supplier_inquiry_scope(
            group_snapshot,
            detail_rows,
            decision_service=service,
        )

        existing_request = (
            await db.execute(
                select(entrust_request_model).where(
                    entrust_request_model.order_no == group_no,
                    entrust_request_model.title == title,
                )
            )
        ).scalars().first()
        if existing_request:
            inquiry = existing_request
            inquiry.scope_json = scope_json
            inquiry.deadline = delivery_date_value or inquiry.deadline
            inquiry.delivery_date = delivery_date_value or inquiry.delivery_date
            inquiry.status = 'sent'
            inquiry.updated_at = datetime.now()
        else:
            inquiry = entrust_request_model(
                project_id=int(group_snapshot.get('request_id') or 0),
                title=title,
                scope_json=scope_json,
                deadline=delivery_date_value,
                status='sent',
                created_by=operator_id,
                customer_name='采购',
                order_no=group_no,
                inquiry_date=today,
                delivery_date=delivery_date_value,
                material_preparation='our_side',
            )
            db.add(inquiry)
            await db.flush()

        existing_invitation = (
            await db.execute(
                select(entrust_invitation_model).where(
                    entrust_invitation_model.request_id == int(inquiry.id),
                    entrust_invitation_model.supplier_id == supplier_id,
                )
            )
        ).scalars().first()
        reused = existing_invitation is not None
        if existing_invitation:
            invitation = existing_invitation
            if invitation.status == 'declined':
                invitation.status = 'sent'
                invitation.decline_remark = None
                invitation.sent_at = datetime.now()
        else:
            invitation = entrust_invitation_model(
                request_id=int(inquiry.id),
                supplier_id=supplier_id,
                status='sent',
                sent_at=datetime.now(),
            )
            db.add(invitation)
            await db.flush()

        await split_group_dao.update_group(
            db,
            group_id,
            {
                'group_status': status_registry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
                'pricing_mode': 'detail_sum',
                'pricing_remark': f'已向供应商 {getattr(supplier, "partner_name", None) or supplier_id} 发送询价',
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )
        await db.commit()
        return PurchaseDecisionSupplierInquirySendResultModel(
            group_id=int(group_id),
            group_no=group_no,
            supplier_id=supplier_id,
            inquiry_id=int(inquiry.id),
            invitation_id=int(invitation.id),
            status=str(invitation.status or 'sent'),
            reused=reused,
        )

    @classmethod
    async def send_group_inquiry_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionGroupInquirySendModel,
        operator_id: int,
        decision_service=None,
    ) -> PurchaseDecisionGroupInquirySendResultModel:
        service = cls._decision_service(decision_service)
        split_group_dao = cls._facade_module_attr(service, 'PurchaseRequestSplitGroupDao', PurchaseRequestSplitGroupDao)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)

        group = await split_group_dao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = service._snapshot_group(group)
        group_no = str(group_snapshot.get('group_no') or group_id)
        details = service._snapshot_group_details(await split_group_dao.list_group_details(db, group_id))
        if not details:
            raise ValueError('当前拆单组没有可询价明细')

        candidates = await service._get_or_rebuild_group_candidates(db, group_id, group_snapshot, details)
        candidate_models = service._build_group_candidate_models(candidates, group_snapshot)
        supplier_candidates = [
            item
            for item in candidate_models
            if item.partner_id is not None
        ]
        if not supplier_candidates:
            raise ValueError('当前拆单组没有可询价候选供应商')

        now = datetime.now()
        deadline = payload.quote_deadline or await service._resolve_group_delivery_date(db, group_snapshot)
        results: list[PurchaseDecisionGroupInquirySupplierResultModel] = []
        scope_json = cls.build_supplier_inquiry_scope(group_snapshot, details, decision_service=service)
        for index, candidate in enumerate(supplier_candidates, start=1):
            supplier_id = int(candidate.partner_id)
            existing = (
                await db.execute(
                    select(PurchaseSupplierAiDispatch).where(
                        PurchaseSupplierAiDispatch.source_type == 'split_group',
                        PurchaseSupplierAiDispatch.source_id == int(group_id),
                        PurchaseSupplierAiDispatch.supplier_id == supplier_id,
                        PurchaseSupplierAiDispatch.stage == 'quote',
                        func.coalesce(PurchaseSupplierAiDispatch.is_deleted, 0) != 1,
                    ).order_by(PurchaseSupplierAiDispatch.id.desc())
                )
            ).scalars().first()
            reused = existing is not None
            if existing:
                dispatch = existing
                if dispatch.status in {'closed', 'cancelled'}:
                    dispatch.status = 'quote_pending'
                dispatch.external_order_id = str(group_id)
                dispatch.deadline_at = deadline
                dispatch.priority_index = int(candidate.rank_no or index)
                dispatch.payload = cls.build_group_dispatch_payload(
                    group_snapshot,
                    details,
                    candidate=candidate,
                    scope_json=scope_json,
                    deadline=deadline,
                )
                dispatch.updated_by = operator_id
                dispatch.updated_at = now
            else:
                dispatch = PurchaseSupplierAiDispatch(
                    source_type='split_group',
                    source_id=int(group_id),
                    source_no=group_no,
                    supplier_id=supplier_id,
                    supplier_name=candidate.partner_name,
                    stage='quote',
                    status='quote_pending',
                    priority_index=int(candidate.rank_no or index),
                    payload=cls.build_group_dispatch_payload(
                        group_snapshot,
                        details,
                        candidate=candidate,
                        scope_json=scope_json,
                        deadline=deadline,
                    ),
                    published_at=now,
                    deadline_at=deadline,
                    external_order_id=str(group_id),
                    created_by=operator_id,
                    updated_by=operator_id,
                    created_at=now,
                    updated_at=now,
                    is_deleted=0,
                )
                db.add(dispatch)
                await db.flush()
            db.add(
                PurchaseSupplierAiMessage(
                    dispatch_id=int(dispatch.id),
                    event_type='dispatch_quote',
                    role='system',
                    content='采购分组询价已发布',
                    payload={'groupId': int(group_id), 'groupNo': group_no, 'supplierId': supplier_id},
                    sender_user_id=operator_id,
                    sequence_no=1,
                    occurred_at=now,
                    created_at=now,
                )
            )
            results.append(
                PurchaseDecisionGroupInquirySupplierResultModel(
                    supplier_id=supplier_id,
                    supplier_name=candidate.partner_name,
                    dispatch_id=int(dispatch.id),
                    status=str(dispatch.status or 'quote_pending'),
                    reused=reused,
                )
            )

        await split_group_dao.update_group(
            db,
            group_id,
            {
                'group_status': status_registry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
                'pricing_mode': group_snapshot.get('pricing_mode') or service._default_pricing_mode(group_snapshot.get('biz_type')),
                'pricing_remark': '已按 ERP 候选供应商发布询价，等待供应商报价',
                'updated_by': operator_id,
                'updated_at': now,
            },
        )
        await db.commit()
        return PurchaseDecisionGroupInquirySendResultModel(
            group_id=int(group_id),
            group_no=group_no,
            supplier_count=len(supplier_candidates),
            dispatch_count=len(results),
            suppliers=results,
        )

    @staticmethod
    def date_value(value):
        if value is None:
            return None
        if hasattr(value, 'date'):
            return value.date()
        return value

    @classmethod
    def build_supplier_inquiry_scope(
        cls,
        group_snapshot: dict,
        details: list[dict],
        *,
        decision_service=None,
    ) -> list[dict]:
        service = cls._decision_service(decision_service)
        scope = []
        for index, item in enumerate(details):
            request_detail_id = item.get('request_detail_id')
            part_name = (
                service._clean_text(item.get('material_name'))
                or service._clean_text(item.get('part_name'))
                or service._clean_text(item.get('material_no'))
                or f'物料{index + 1}'
            )
            scope.append(
                {
                    'request_detail_id': request_detail_id,
                    'mold_code': group_snapshot.get('mold_no') or '',
                    'part_no': item.get('material_no') or str(request_detail_id or index + 1),
                    'part_name': part_name,
                    'material': item.get('material_mark') or '',
                    'qty': service._to_number(item.get('group_quantity') or item.get('quantity') or 1),
                    'spec': item.get('specification') or '',
                    'processes': [],
                    'unit_price': item.get('unit_price') or 0,
                    'total_amount': item.get('total_price') or 0,
                    'purchase_group_id': group_snapshot.get('id'),
                    'purchase_group_no': group_snapshot.get('group_no'),
                }
            )
        return cls._json_safe_payload(scope)

    @classmethod
    def build_group_dispatch_payload(
        cls,
        group_snapshot: dict,
        details: list[dict],
        *,
        candidate,
        scope_json: list[dict],
        deadline,
    ) -> dict:
        payload = {
            'sourceType': 'split_group',
            'externalOrderId': str(group_snapshot.get('id') or ''),
            'groupId': int(group_snapshot.get('id') or 0),
            'groupNo': group_snapshot.get('group_no'),
            'requestId': group_snapshot.get('request_id'),
            'requestNo': group_snapshot.get('request_no'),
            'bizType': group_snapshot.get('biz_type'),
            'moldNo': group_snapshot.get('mold_no'),
            'receiveSiteId': group_snapshot.get('receive_site_id'),
            'receiveSiteName': group_snapshot.get('receive_site_name'),
            'requiredDeliveryDate': deadline.isoformat() if hasattr(deadline, 'isoformat') else deadline,
            'supplierId': candidate.partner_id,
            'supplierName': candidate.partner_name,
            'quoteScope': scope_json,
            'details': [
                {
                    'requestDetailId': item.get('request_detail_id'),
                    'materialNo': item.get('material_no'),
                    'materialName': item.get('material_name'),
                    'specification': item.get('specification'),
                    'materialMark': item.get('material_mark'),
                    'quantity': item.get('group_quantity'),
                    'groupQuantity': item.get('group_quantity'),
                    'weight': item.get('weight'),
                }
                for item in details
            ],
        }
        return cls._json_safe_payload(payload)

    @classmethod
    def _json_safe_payload(cls, value):
        if isinstance(value, dict):
            return {key: cls._json_safe_payload(item) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [cls._json_safe_payload(item) for item in value]
        return cls._json_safe_value(value)

    @staticmethod
    def _json_safe_value(value):
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value
