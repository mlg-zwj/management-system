from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.delivery_change_do import DeliveryChange
from module_admin.entity.do.design_change_do import DesignChange
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryException,
)
from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchMetricModel,
    PurchaseWorkbenchSummaryModel,
    PurchaseWorkbenchTodoItemModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseWorkbenchSummaryService:
    """工作台汇总和跨流程待办聚合。"""

    OPEN_DESIGN_CHANGE_STATUSES = (1, 2, 3, 4)
    OPEN_DELIVERY_CHANGE_STATUSES = ('draft', 'pending', 'approved', 'processing')
    SUPPLEMENT_REQUEST_TYPES = (2,)
    SUPPLEMENT_REQUEST_STATUSES = (0, 1, 2)

    @staticmethod
    def _to_number(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _workbench_service(workbench_service=None):
        if workbench_service is not None:
            return workbench_service
        from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService

        return PurchaseWorkbenchService

    @classmethod
    async def _load_arrival_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('delivery_id'),
                    PurchaseSupplierDelivery.delivery_no.label('delivery_no'),
                    PurchaseSupplierDelivery.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDelivery.partner_name.label('partner_name'),
                    PurchaseSupplierDelivery.delivery_qty.label('delivery_qty'),
                    PurchaseSupplierDelivery.received_qty.label('received_qty'),
                    PurchaseSupplierDelivery.return_qty.label('return_qty'),
                    PurchaseSupplierDelivery.expected_arrival_time.label('expected_arrival_time'),
                    PurchaseSupplierDelivery.status.label('status'),
                )
                .where(
                    PurchaseSupplierDelivery.is_deleted == 0,
                    PurchaseSupplierDelivery.status.in_(
                        (
                            PurchaseStatusRegistry.DELIVERY_STATUS_SHIPPING,
                            PurchaseStatusRegistry.DELIVERY_STATUS_PARTIAL_RECEIVED,
                        )
                    ),
                )
                .order_by(
                    PurchaseSupplierDelivery.expected_arrival_time.asc().nullslast(),
                    PurchaseSupplierDelivery.id.desc(),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_arrival_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        pending_qty = round(
            max(
                cls._to_number(row.get('delivery_qty'))
                - cls._to_number(row.get('received_qty'))
                - cls._to_number(row.get('return_qty')),
                0,
            ),
            3,
        )
        subtitle_pieces: list[str] = []
        purchase_order_no = cls._clean_text(row.get('purchase_order_no'))
        partner_name = cls._clean_text(row.get('partner_name'))
        if purchase_order_no:
            subtitle_pieces.append(f'采购单:{purchase_order_no}')
        if partner_name:
            subtitle_pieces.append(f'供应商:{partner_name}')
        return PurchaseWorkbenchTodoItemModel(
            id=f"delivery-{row.get('delivery_id')}",
            title=cls._clean_text(row.get('delivery_no')) or f"发货单#{row.get('delivery_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge=f'待处理 {pending_qty:g}',
            path='/purchase/arrival-confirm',
            query={
                'focus': 'arrival',
                'deliveryNo': cls._clean_text(row.get('delivery_no')) or '',
            },
            action_label='去跟进',
        )

    @classmethod
    async def _load_exception_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryException.id.label('exception_id'),
                    PurchaseSupplierDeliveryException.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDeliveryException.partner_name.label('partner_name'),
                    PurchaseSupplierDeliveryException.material_name.label('material_name'),
                    PurchaseSupplierDeliveryException.exception_qty.label('exception_qty'),
                    PurchaseSupplierDeliveryException.exception_type.label('exception_type'),
                    PurchaseSupplierDeliveryException.process_status.label('process_status'),
                )
                .where(PurchaseSupplierDeliveryException.process_status != 'closed')
                .order_by(PurchaseSupplierDeliveryException.created_at.desc(), PurchaseSupplierDeliveryException.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_design_change_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    DesignChange.id.label('change_id'),
                    DesignChange.change_no.label('change_no'),
                    DesignChange.change_name.label('change_name'),
                    DesignChange.status.label('status'),
                    DesignChange.mold_id.label('mold_id'),
                    DesignChange.mold_no.label('mold_no'),
                    DesignChange.created_at.label('created_at'),
                )
                .where(
                    DesignChange.is_deleted == 0,
                    DesignChange.status.in_(cls.OPEN_DESIGN_CHANGE_STATUSES),
                )
                .order_by(DesignChange.created_at.desc().nullslast(), DesignChange.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_delivery_change_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    DeliveryChange.id.label('change_id'),
                    DeliveryChange.change_no.label('change_no'),
                    DeliveryChange.change_type.label('change_type'),
                    DeliveryChange.status.label('status'),
                    DeliveryChange.target_type.label('target_type'),
                    DeliveryChange.target_no.label('target_no'),
                    DeliveryChange.target_name.label('target_name'),
                    DeliveryChange.created_at.label('created_at'),
                )
                .where(
                    DeliveryChange.is_deleted == 0,
                    DeliveryChange.status.in_(cls.OPEN_DELIVERY_CHANGE_STATUSES),
                )
                .order_by(DeliveryChange.created_at.desc().nullslast(), DeliveryChange.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_supplement_request_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseRequest.id.label('request_id'),
                    PurchaseRequest.request_no.label('request_no'),
                    PurchaseRequest.request_type.label('request_type'),
                    PurchaseRequest.source_type.label('source_type'),
                    PurchaseRequest.change_reason_type.label('change_reason_type'),
                    PurchaseRequest.change_reason_text.label('change_reason_text'),
                    PurchaseRequest.abnormal_flag.label('abnormal_flag'),
                    PurchaseRequest.abnormal_reason.label('abnormal_reason'),
                    PurchaseRequest.created_at.label('created_at'),
                    func.max(PurchaseRequestDetail.mold_id).label('mold_id'),
                    func.max(PurchaseRequestDetail.mold_no).label('mold_no'),
                )
                .select_from(PurchaseRequest)
                .join(PurchaseRequestDetail, PurchaseRequestDetail.request_id == PurchaseRequest.id, isouter=True)
                .where(
                    PurchaseRequest.is_deleted == 0,
                    PurchaseRequest.request_type.in_(cls.SUPPLEMENT_REQUEST_TYPES),
                    PurchaseRequest.status.in_(cls.SUPPLEMENT_REQUEST_STATUSES),
                )
                .group_by(
                    PurchaseRequest.id,
                    PurchaseRequest.request_no,
                    PurchaseRequest.request_type,
                    PurchaseRequest.source_type,
                    PurchaseRequest.change_reason_type,
                    PurchaseRequest.change_reason_text,
                    PurchaseRequest.abnormal_flag,
                    PurchaseRequest.abnormal_reason,
                    PurchaseRequest.created_at,
                )
                .order_by(PurchaseRequest.created_at.desc().nullslast(), PurchaseRequest.id.desc())
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _build_exception_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        subtitle_pieces: list[str] = []
        purchase_order_no = cls._clean_text(row.get('purchase_order_no'))
        partner_name = cls._clean_text(row.get('partner_name'))
        if purchase_order_no:
            subtitle_pieces.append(f'采购单:{purchase_order_no}')
        if partner_name:
            subtitle_pieces.append(f'供应商:{partner_name}')
        exception_qty = cls._to_number(row.get('exception_qty'))
        return PurchaseWorkbenchTodoItemModel(
            id=f"exception-{row.get('exception_id')}",
            title=cls._clean_text(row.get('material_name')) or f"异常#{row.get('exception_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge=f'异常 {exception_qty:g}',
            path='/purchase/supplierDeliveryException',
            query={
                'focus': 'exception',
                'purchaseOrderNo': cls._clean_text(row.get('purchase_order_no')) or '',
            },
            action_label='去处理',
        )

    @staticmethod
    def _design_change_status_label(status: int | None) -> str:
        mapping = {
            1: '草稿',
            2: '待评审',
            3: '待确认',
            4: '执行中',
            5: '已完成',
            6: '已取消',
        }
        try:
            normalized = int(status or 0)
        except (TypeError, ValueError):
            normalized = 0
        return mapping.get(normalized, str(status or '-'))

    @staticmethod
    def _delivery_change_status_label(status: str | None) -> str:
        mapping = {
            'draft': '草稿',
            'pending': '待审批',
            'approved': '已通过',
            'rejected': '已拒绝',
            'processing': '处理中',
            'closed': '已关闭',
            'cancelled': '已取消',
        }
        normalized = str(status or '').strip()
        return mapping.get(normalized, normalized or '-')

    @classmethod
    def _build_design_change_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        mold_no = cls._clean_text(row.get('mold_no'))
        subtitle = f'模具:{mold_no}' if mold_no else None
        return PurchaseWorkbenchTodoItemModel(
            id=f"design-change-{row.get('change_id')}",
            title=cls._clean_text(row.get('change_name')) or cls._clean_text(row.get('change_no')) or f"设变#{row.get('change_id')}",
            subtitle=subtitle,
            badge=cls._design_change_status_label(row.get('status')),
            path='/designChange/apply',
            query={
                'focus': 'design-change',
                'changeNo': cls._clean_text(row.get('change_no')) or '',
            },
            action_label='去复核',
        )

    @classmethod
    def _build_delivery_change_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        target_text = cls._clean_text(row.get('target_no')) or cls._clean_text(row.get('target_name'))
        return PurchaseWorkbenchTodoItemModel(
            id=f"delivery-change-{row.get('change_id')}",
            title=cls._clean_text(row.get('change_no')) or f"交期变更#{row.get('change_id')}",
            subtitle=target_text,
            badge=cls._delivery_change_status_label(row.get('status')),
            path='/system/deliveryChange',
            query={
                'focus': 'delivery-change',
                'changeNo': cls._clean_text(row.get('change_no')) or '',
            },
            action_label='去处理',
        )

    @classmethod
    def _build_supplement_request_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        subtitle_pieces: list[str] = []
        mold_no = cls._clean_text(row.get('mold_no'))
        reason = cls._clean_text(row.get('change_reason_text')) or cls._clean_text(row.get('abnormal_reason'))
        if mold_no:
            subtitle_pieces.append(f'模具:{mold_no}')
        if reason:
            subtitle_pieces.append(reason)
        return PurchaseWorkbenchTodoItemModel(
            id=f"supplement-request-{row.get('request_id')}",
            title=cls._clean_text(row.get('request_no')) or f"补采申请#{row.get('request_id')}",
            subtitle=' | '.join(subtitle_pieces) if subtitle_pieces else None,
            badge='旁路补采',
            path='/purchase/request',
            query={
                'focus': 'supplement',
                'requestId': str(row.get('request_id') or ''),
                'autoOpen': '1',
            },
            action_label='去跟进',
        )

    @classmethod
    async def get_summary_services(
        cls,
        db: AsyncSession,
        *,
        workbench_service=None,
    ) -> PurchaseWorkbenchSummaryModel:
        service = cls._workbench_service(workbench_service)
        detail_rows = await service._load_request_detail_rows(db)
        ordered_quantity_map = await service._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = service._decorate_request_rows(detail_rows, ordered_quantity_map)
        request_rows = await service._enrich_rows_with_split_pricing(db, request_rows)

        pending_decision_rows = [
            row
            for row in request_rows
            if not service._has_split_supplier(row) and row.get('remaining_quantity', 0) > 0
        ]
        ready_split_rows = [
            row
            for row in request_rows
            if service._is_split_candidate(row)
        ]
        pending_pricing_rows = [
            row
            for row in ready_split_rows
            if not service._clean_text(row.get('final_price_source'))
        ]

        arrival_rows = await service._load_arrival_rows(db)
        exception_rows = await service._load_exception_rows(db)
        design_change_rows = await service._load_design_change_rows(db)
        delivery_change_rows = await service._load_delivery_change_rows(db)
        supplement_request_rows = await service._load_supplement_request_rows(db)
        enhancement_items = [
            *[service._build_design_change_item(row) for row in design_change_rows],
            *[service._build_delivery_change_item(row) for row in delivery_change_rows],
            *[service._build_supplement_request_item(row) for row in supplement_request_rows],
            *[service._build_exception_item(row) for row in exception_rows],
        ]

        metrics = [
            PurchaseWorkbenchMetricModel(
                code='pending_split',
                title='待拆单',
                count=len(ready_split_rows),
                description='已确认最终供应商、仍有剩余可下单数量的采购明细',
                path='/purchase/request',
                query={'focus': 'split'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_decision',
                title='待供应商决策',
                count=len(pending_decision_rows),
                description='已审批采购申请中尚未确认最终供应商的采购明细',
                path='/purchase/request',
                query={'focus': 'decision'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_pricing',
                title='待定价确认',
                count=len(pending_pricing_rows),
                description='已确认供应商但尚未补充定价来源的采购明细',
                path='/purchase/request',
                query={'focus': 'pricing'},
            ),
            PurchaseWorkbenchMetricModel(
                code='pending_arrival',
                title='待到货确认',
                count=len(arrival_rows),
                description='供应商已发货、待到货确认或部分到货确认的发货单',
                path='/purchase/arrival-confirm',
                query={'focus': 'arrival'},
            ),
            PurchaseWorkbenchMetricModel(
                code='open_exception',
                title='待跟进异常记录',
                count=len(exception_rows),
                description='尚未关闭的发货异常或退回记录',
                path='/purchase/supplierDeliveryException',
                query={'focus': 'exception'},
            ),
            PurchaseWorkbenchMetricModel(
                code='open_enhancement',
                title='流程增强待办',
                count=len(enhancement_items),
                description='异常旁路、设计变更、追加采购、交期变更等事项，挂回既有采购主链处理',
                path='/purchase/workbench',
                query={'focus': 'enhancement'},
            ),
        ]

        return PurchaseWorkbenchSummaryModel(
            generatedAt=datetime.now(),
            metrics=metrics,
            decisionItems=[
                service._build_request_item(row, badge=f"待决策 {row.get('remaining_quantity', 0):g}", focus='decision')
                for row in pending_decision_rows[:8]
            ],
            splitItems=[
                service._build_request_item(row, badge=f"待拆单 {row.get('remaining_quantity', 0):g}", focus='split', action_label='去拆单')
                for row in ready_split_rows[:8]
            ],
            pricingItems=[
                service._build_request_item(row, badge='待定价', focus='pricing', action_label='去确认')
                for row in pending_pricing_rows[:8]
            ],
            arrivalItems=[service._build_arrival_item(row) for row in arrival_rows[:8]],
            exceptionItems=[service._build_exception_item(row) for row in exception_rows[:8]],
            enhancementItems=enhancement_items[:8],
        )
