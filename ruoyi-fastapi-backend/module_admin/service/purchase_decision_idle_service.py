from __future__ import annotations

import sys
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_detail_scrap_decision_dao import PurchaseRequestDetailScrapDecisionDao
from module_admin.dao.scrap_inventory_dao import ScrapInventoryDao
from module_admin.dao.scrap_inventory_flow_dao import ScrapInventoryFlowDao
from module_admin.entity.do.purchase_request_detail_scrap_decision_do import PurchaseRequestDetailScrapDecision
from module_admin.entity.do.scrap_inventory_flow_do import ScrapInventoryFlow


class PurchaseDecisionIdleService:
    """采购决策生成订单时的闲置料抵扣与库存结转。"""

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
    async def load_active_idle_decision_map(
        cls,
        db: AsyncSession,
        details: list[dict],
        *,
        decision_service=None,
    ) -> dict[int, PurchaseRequestDetailScrapDecision]:
        service = cls._decision_service(decision_service)
        decision_dao = cls._facade_module_attr(
            service,
            'PurchaseRequestDetailScrapDecisionDao',
            PurchaseRequestDetailScrapDecisionDao,
        )
        detail_ids = [
            int(service._get_detail_value(item, 'request_detail_id', 0) or 0)
            for item in details
            if service._get_detail_value(item, 'request_detail_id', None) is not None
        ]
        decisions = await decision_dao.get_active_by_detail_ids(db, detail_ids)
        return {
            int(item.request_detail_id): item
            for item in decisions
            if getattr(item, 'request_detail_id', None) is not None
            and getattr(item, 'decision', None) in {'use', 'partial'}
        }

    @classmethod
    def apply_idle_decisions_to_group_details(
        cls,
        details: list[dict],
        decision_map: dict[int, PurchaseRequestDetailScrapDecision],
        *,
        decision_service=None,
    ) -> tuple[list[dict], list[PurchaseRequestDetailScrapDecision]]:
        service = cls._decision_service(decision_service)
        adjusted_details: list[dict] = []
        applied_decisions: list[PurchaseRequestDetailScrapDecision] = []
        applied_decision_ids: set[int] = set()

        for item in details:
            request_detail_id = int(service._get_detail_value(item, 'request_detail_id', 0) or 0)
            original_quantity = service._to_number(service._get_detail_value(item, 'group_quantity', 0))
            decision = decision_map.get(request_detail_id)
            idle_quantity = service._to_number(getattr(decision, 'used_quantity', 0)) if decision else 0
            order_quantity = round(max(original_quantity - idle_quantity, 0), 3)

            if decision and getattr(decision, 'id', None) is not None and int(decision.id) not in applied_decision_ids:
                applied_decisions.append(decision)
                applied_decision_ids.add(int(decision.id))

            if order_quantity <= 0:
                continue

            adjusted_item = dict(item)
            adjusted_item['group_quantity'] = order_quantity
            adjusted_details.append(adjusted_item)

        return adjusted_details, applied_decisions

    @classmethod
    async def finalize_idle_decisions_for_order(
        cls,
        db: AsyncSession,
        decisions: list[PurchaseRequestDetailScrapDecision],
        operator_id: int | None,
        *,
        decision_service=None,
    ) -> None:
        service = cls._decision_service(decision_service)
        scrap_inventory_dao = cls._facade_module_attr(service, 'ScrapInventoryDao', ScrapInventoryDao)
        scrap_inventory_flow_dao = cls._facade_module_attr(service, 'ScrapInventoryFlowDao', ScrapInventoryFlowDao)
        decision_dao = cls._facade_module_attr(
            service,
            'PurchaseRequestDetailScrapDecisionDao',
            PurchaseRequestDetailScrapDecisionDao,
        )
        now = datetime.now()
        for decision in decisions:
            scrap_inventory_id = getattr(decision, 'scrap_inventory_id', None)
            used_quantity = service._to_decimal(getattr(decision, 'used_quantity', None))
            if scrap_inventory_id is None or used_quantity <= 0:
                continue

            scrap = await scrap_inventory_dao.get_by_id_for_update(db, int(scrap_inventory_id))
            if not scrap:
                raise ValueError('闲置库存不存在，不能生成采购订单')

            before_reserved = service._to_decimal(getattr(scrap, 'reserved_quantity', None))
            before_used = service._to_decimal(getattr(scrap, 'used_quantity', None))
            before_available = service._to_decimal(getattr(scrap, 'available_quantity', None))
            if before_reserved < used_quantity:
                raise ValueError('闲置库存占用数量不足，不能生成采购订单')

            after_reserved = max(Decimal('0'), before_reserved - used_quantity)
            after_used = before_used + used_quantity
            if before_available > 0:
                next_status = 'available'
            elif after_reserved > 0:
                next_status = 'reserved'
            else:
                next_status = 'depleted'

            await scrap_inventory_dao.edit(
                db,
                int(scrap.id),
                {
                    'reserved_quantity': after_reserved,
                    'used_quantity': after_used,
                    'status': next_status,
                    'updated_by': operator_id,
                    'updated_at': now,
                },
            )
            await scrap_inventory_flow_dao.add(
                db,
                ScrapInventoryFlow(
                    scrap_inventory_id=int(scrap.id),
                    flow_type='use',
                    quantity=used_quantity,
                    before_quantity=before_reserved,
                    after_quantity=after_reserved,
                    business_type='purchase_request_detail',
                    business_id=getattr(decision, 'request_detail_id', None),
                    remark='设计订单使用闲置料抵扣采购',
                    created_by=operator_id,
                    created_at=now,
                ),
            )
            await decision_dao.update_values(
                db,
                int(decision.id),
                {
                    'status': 'used',
                    'updated_by': operator_id,
                    'updated_at': now,
                },
            )
