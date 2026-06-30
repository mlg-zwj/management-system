from __future__ import annotations

import sys
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.procure_price_dao import ProcurePriceDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.procure_price_do import ProcureHardwarePrice, ProcurePriceApproval
from module_admin.entity.vo.procure_price_vo import ProcureHardwarePriceModel, ProcurePriceApprovalModel
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionHardwareQuoteSubmitModel,
    PurchaseDecisionHardwareQuoteSubmitResultModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService


class PurchaseDecisionHardwareQuoteService:
    """Submit hardware supplier quote prices for manager approval."""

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
    async def submit_hardware_quote_for_approval_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionHardwareQuoteSubmitModel,
        operator_id: int,
        decision_service=None,
    ) -> PurchaseDecisionHardwareQuoteSubmitResultModel:
        service = cls._decision_service(decision_service)
        split_group_dao = cls._facade_module_attr(service, 'PurchaseRequestSplitGroupDao', PurchaseRequestSplitGroupDao)
        procure_price_dao = cls._facade_module_attr(service, 'ProcurePriceDao', ProcurePriceDao)
        workbench_service = cls._facade_module_attr(service, 'PurchaseWorkbenchService', PurchaseWorkbenchService)
        status_registry = cls._facade_module_attr(service, 'PurchaseStatusRegistry', PurchaseStatusRegistry)
        hardware_price_model = cls._facade_module_attr(service, 'ProcureHardwarePriceModel', ProcureHardwarePriceModel)
        price_approval_model = cls._facade_module_attr(service, 'ProcurePriceApprovalModel', ProcurePriceApprovalModel)
        result_model = cls._facade_module_attr(
            service,
            'PurchaseDecisionHardwareQuoteSubmitResultModel',
            PurchaseDecisionHardwareQuoteSubmitResultModel,
        )

        group = await split_group_dao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = service._snapshot_group(group)
        if not workbench_service._is_hardware_biz_type(group_snapshot.get('biz_type')):
            raise ValueError('只有五金拆单组支持提交报价审批')
        normalized_status = service._clean_text(group_snapshot.get('group_status'))
        if (
            normalized_status == status_registry.GROUP_STATUS_ORDERED
            or group_snapshot.get('order_id') is not None
            or group_snapshot.get('order_no')
        ):
            raise ValueError('当前五金组已生成采购订单，不能重复提交报价审批')
        if not payload.lines:
            raise ValueError('请至少填写一条报价明细')

        supplier = await procure_price_dao.get_supplier_by_id(db, int(payload.supplier_id))
        if not supplier:
            raise ValueError('报价供应商不存在')
        supplier_name = getattr(supplier, 'partner_name', None)
        supplier_code = getattr(supplier, 'partner_code', None)
        detail_rows = await split_group_dao.list_group_details(db, group_id)
        detail_map = {int(getattr(item, 'request_detail_id')): item for item in detail_rows}
        request_detail_ids: list[int] = []
        for line in payload.lines:
            if float(line.unit_price or 0) <= 0:
                raise ValueError('报价单价必须大于 0')
            detail_id = int(line.request_detail_id)
            if detail_id not in detail_map:
                raise ValueError(f'报价明细不属于当前拆单组: {detail_id}')
            request_detail_ids.append(detail_id)

        now = datetime.now()
        existing_approval_ids = await cls._pending_quote_approval_ids(
            db,
            group_id=int(group_id),
            supplier_id=int(payload.supplier_id),
            request_detail_ids=request_detail_ids,
        )
        if existing_approval_ids and len(existing_approval_ids) >= len(set(request_detail_ids)):
            await cls._mark_group_pending_pricing(
                split_group_dao,
                db,
                group_id=int(group_id),
                status_registry=status_registry,
                operator_id=operator_id,
                now=now,
                approval_ids=existing_approval_ids,
            )
            from module_admin.service.procure_price_service import ProcurePriceService

            await ProcurePriceService.ensure_price_approval_todo_tasks(db, approval_ids=existing_approval_ids)
            await db.commit()
            return result_model(
                group_id=int(group_id),
                approval_count=len(existing_approval_ids),
                approval_ids=existing_approval_ids,
            )

        approval_ids: list[int] = []
        for line in payload.lines:
            detail = detail_map[int(line.request_detail_id)]
            material_name = service._clean_text(getattr(detail, 'material_name', None)) or f'明细{line.request_detail_id}'
            hardware_price = await procure_price_dao.add_hardware_price(
                db,
                hardware_price_model(
                    material_no=service._clean_text(getattr(detail, 'material_no', None)),
                    material_name=material_name,
                    specification=service._clean_text(getattr(detail, 'specification', None)),
                    unit_price=Decimal(str(line.unit_price)),
                    supplier_id=int(payload.supplier_id),
                    supplier_code=supplier_code,
                    supplier_name=supplier_name,
                    effective_status='active',
                    approval_status='pending',
                    source_type='split_group_quote',
                    source_ref=f'split_group:{int(group_id)}:detail:{int(line.request_detail_id)}',
                    remark=payload.remark,
                    created_by=operator_id,
                    created_at=now,
                    updated_by=operator_id,
                    updated_at=now,
                ),
            )
            approval = await procure_price_dao.add_price_approval(
                db,
                price_approval_model(
                    price_type='hardware',
                    price_id=int(hardware_price.id),
                    action_type='create',
                    material_no=hardware_price.material_no,
                    material_name=hardware_price.material_name,
                    supplier_id=int(payload.supplier_id),
                    supplier_name=supplier_name,
                    before_price=None,
                    after_price=Decimal(str(line.unit_price)),
                    status='pending',
                    apply_reason=payload.remark or f'五金拆单组 {group_snapshot.get("group_no")} 询价报价',
                    applied_by=operator_id,
                    applied_at=now,
                ),
            )
            approval_ids.append(int(approval.id))

        await cls._mark_group_pending_pricing(
            split_group_dao,
            db,
            group_id=int(group_id),
            status_registry=status_registry,
            operator_id=operator_id,
            now=now,
            approval_ids=approval_ids,
        )
        from module_admin.service.procure_price_service import ProcurePriceService

        await ProcurePriceService.ensure_price_approval_todo_tasks(db, approval_ids=approval_ids)
        await db.commit()
        return result_model(
            group_id=int(group_id),
            approval_count=len(approval_ids),
            approval_ids=approval_ids,
        )

    @staticmethod
    async def _pending_quote_approval_ids(
        db: AsyncSession,
        *,
        group_id: int,
        supplier_id: int,
        request_detail_ids: list[int],
    ) -> list[int]:
        if not request_detail_ids:
            return []
        source_refs = [
            f'split_group:{int(group_id)}:detail:{int(request_detail_id)}'
            for request_detail_id in request_detail_ids
        ]
        rows = (
            (
                await db.execute(
                    select(ProcurePriceApproval.id)
                    .join(ProcureHardwarePrice, ProcureHardwarePrice.id == ProcurePriceApproval.price_id)
                    .where(
                        ProcurePriceApproval.price_type == 'hardware',
                        ProcurePriceApproval.status == 'pending',
                        ProcurePriceApproval.is_deleted == 0,
                        ProcureHardwarePrice.is_deleted == 0,
                        ProcureHardwarePrice.approval_status == 'pending',
                        ProcureHardwarePrice.source_type == 'split_group_quote',
                        ProcureHardwarePrice.source_ref.in_(source_refs),
                        ProcureHardwarePrice.supplier_id == int(supplier_id),
                    )
                    .order_by(ProcurePriceApproval.id.asc())
                )
            )
            .scalars()
            .all()
        )
        return [int(item) for item in rows]

    @staticmethod
    async def _mark_group_pending_pricing(
        split_group_dao,
        db: AsyncSession,
        *,
        group_id: int,
        status_registry,
        operator_id: int,
        now: datetime,
        approval_ids: list[int],
    ) -> None:
        await split_group_dao.update_group(
            db,
            group_id,
            {
                'group_status': status_registry.GROUP_STATUS_PENDING_PRICING_CONFIRM,
                'pricing_mode': 'hardware_quote',
                'pricing_remark': f'五金报价审批待处理：审批单 {",".join(str(item) for item in approval_ids)}',
                'updated_by': operator_id,
                'updated_at': now,
            },
        )
