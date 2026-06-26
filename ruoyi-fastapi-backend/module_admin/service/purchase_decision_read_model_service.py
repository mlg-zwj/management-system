from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionDetailItemModel,
    PurchaseDecisionDetailModel,
    PurchaseDecisionRowModel,
)
from module_admin.service.purchase_drawing_snapshot_service import PurchaseDrawingSnapshotService
from module_admin.service.purchase_decision_order_service import PurchaseDecisionOrderService
from utils.log_util import logger


class PurchaseDecisionReadModelService:
    """采购决策列表和详情读模型组装。"""

    @staticmethod
    def _decision_service(decision_service=None):
        if decision_service is not None:
            return decision_service
        from module_admin.service.purchase_decision_service import PurchaseDecisionService

        return PurchaseDecisionService

    @classmethod
    async def list_group_rows_services(
        cls,
        db: AsyncSession,
        mold_no: str | None = None,
        *,
        decision_service=None,
    ) -> list[PurchaseDecisionRowModel]:
        service = cls._decision_service(decision_service)
        try:
            from module_admin.service.purchase_supplier_ai_conversation_service import (
                PurchaseSupplierAiConversationService,
            )

            await PurchaseSupplierAiConversationService.sync_pending_decision_ai_orders_services(db)
        except Exception as exc:
            logger.warning('采购决策列表刷新时同步 AI 接单状态失败: {}', exc)
        rows = await PurchaseRequestSplitGroupDao.list_group_rows(db, mold_no=mold_no)
        result: list[PurchaseDecisionRowModel] = []
        for group in rows:
            group_snapshot = service._snapshot_group(group)
            normalized_status = service._normalize_group_status(group_snapshot)
            details = service._snapshot_group_details(
                await PurchaseRequestSplitGroupDao.list_group_details(db, int(group_snapshot['id']))
            )
            pricing_payload = await service._resolve_group_pricing(db, group_snapshot, details)
            pricing_payload = await PurchaseDecisionOrderService._resolve_supplier_quote_pricing_payload(
                db,
                group_snapshot=group_snapshot,
                order_details=details,
                pricing_payload=pricing_payload,
            )
            order_create_block_reason = PurchaseDecisionOrderService.build_order_create_block_reason(
                group_snapshot=group_snapshot,
                normalized_status=normalized_status,
                pricing_payload=pricing_payload if details else None,
            )
            result.append(
                PurchaseDecisionRowModel(
                    group_id=int(group_snapshot['id']),
                    group_no=str(group_snapshot['group_no']),
                    request_id=int(group_snapshot['request_id']),
                    request_no=group_snapshot.get('request_no'),
                    biz_type=group_snapshot.get('biz_type'),
                    mold_no=group_snapshot.get('mold_no'),
                    receive_mode=group_snapshot.get('receive_mode'),
                    receive_site_id=int(group_snapshot['receive_site_id']) if group_snapshot.get('receive_site_id') is not None else None,
                    receive_site_name=group_snapshot.get('receive_site_name'),
                    receive_site_type=group_snapshot.get('receive_site_type'),
                    supplier_name=group_snapshot.get('supplier_name'),
                    detail_count=int(group_snapshot.get('detail_count') or 0),
                    total_quantity=service._to_number(group_snapshot.get('total_quantity', 0)),
                    total_amount=pricing_payload.get('group_total_amount')
                    if pricing_payload.get('group_total_amount') is not None
                    else round(float(group_snapshot.get('total_amount') or 0), 2),
                    delivery_date=await service._resolve_group_delivery_date(db, group_snapshot),
                    pricing_mode=group_snapshot.get('pricing_mode'),
                    final_confirmed_price=float(group_snapshot.get('final_confirmed_price', 0))
                    if group_snapshot.get('final_confirmed_price') is not None
                    else None,
                    group_status=normalized_status,
                    decision_status_label=service._build_status_label(group_snapshot),
                    abnormal_flag=bool(group_snapshot.get('abnormal_flag', False)),
                    abnormal_reason=group_snapshot.get('abnormal_reason'),
                    frozen_flag=bool(group_snapshot.get('frozen_flag', False)),
                    order_id=int(group_snapshot['order_id']) if group_snapshot.get('order_id') is not None else None,
                    order_no=group_snapshot.get('order_no'),
                    can_create_order=order_create_block_reason is None,
                    order_create_block_reason=order_create_block_reason,
                )
            )
        return result

    @classmethod
    async def get_group_detail_services(
        cls,
        db: AsyncSession,
        group_id: int,
        preview_supplier_id: int | None = None,
        *,
        decision_service=None,
    ) -> PurchaseDecisionDetailModel:
        service = cls._decision_service(decision_service)
        group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, group_id)
        if not group:
            raise ValueError(f'采购决策分组不存在: {group_id}')
        group_snapshot = service._snapshot_group(group)
        normalized_status = service._normalize_group_status(group_snapshot)
        details = service._snapshot_group_details(await PurchaseRequestSplitGroupDao.list_group_details(db, group_id))
        if preview_supplier_id is None:
            pricing_payload = await service._resolve_group_pricing(db, group_snapshot, details)
        else:
            pricing_payload = await service._resolve_group_pricing(
                db,
                group_snapshot,
                details,
                preview_supplier_id=preview_supplier_id,
            )
        pricing_group_snapshot = (
            {**group_snapshot, 'supplier_id': int(preview_supplier_id)}
            if preview_supplier_id is not None
            else group_snapshot
        )
        pricing_payload = await PurchaseDecisionOrderService._resolve_supplier_quote_pricing_payload(
            db,
            group_snapshot=pricing_group_snapshot,
            order_details=details,
            pricing_payload=pricing_payload,
        )
        candidates = await service._get_or_rebuild_group_candidates(db, group_id, group_snapshot, details)
        quote_status_map = await service._build_candidate_quote_status_map(
            db,
            group=group_snapshot,
            details=details,
            candidates=candidates,
        )
        source_map = await service._load_group_detail_source_map(db, details)
        drawing_map = PurchaseDrawingSnapshotService.snapshot_map_by_request_detail_id(source_map)
        detail_rows = [
            {**item, **drawing_map.get(int(item.get('request_detail_id') or 0), {})}
            for item in pricing_payload.get('detail_rows', [])
        ]
        order_create_block_reason = PurchaseDecisionOrderService.build_order_create_block_reason(
            group_snapshot=group_snapshot,
            normalized_status=normalized_status,
            pricing_payload=pricing_payload if details else None,
        )
        return PurchaseDecisionDetailModel(
            group_id=int(group_snapshot['id']),
            group_no=str(group_snapshot['group_no']),
            request_id=int(group_snapshot['request_id']),
            request_no=group_snapshot.get('request_no'),
            biz_type=group_snapshot.get('biz_type'),
            supplier_id=int(preview_supplier_id)
            if preview_supplier_id is not None
            else int(group_snapshot['supplier_id']) if group_snapshot.get('supplier_id') is not None else None,
            supplier_name=group_snapshot.get('supplier_name'),
            mold_no=group_snapshot.get('mold_no'),
            receive_mode=group_snapshot.get('receive_mode'),
            receive_site_id=int(group_snapshot['receive_site_id']) if group_snapshot.get('receive_site_id') is not None else None,
            receive_site_name=group_snapshot.get('receive_site_name'),
            receive_site_type=group_snapshot.get('receive_site_type'),
            receive_address_snapshot=group_snapshot.get('receive_address_snapshot'),
            detail_count=int(group_snapshot.get('detail_count') or 0),
            total_quantity=service._to_number(group_snapshot.get('total_quantity', 0)),
            total_amount=pricing_payload.get('group_total_amount')
            if pricing_payload.get('group_total_amount') is not None
            else round(float(group_snapshot.get('total_amount') or 0), 2),
            delivery_date=await service._resolve_group_delivery_date(db, group_snapshot),
            pricing_mode=group_snapshot.get('pricing_mode'),
            suggested_price=float(group_snapshot.get('suggested_price', 0))
            if group_snapshot.get('suggested_price') is not None
            else pricing_payload.get('group_total_amount'),
            final_confirmed_price=float(group_snapshot.get('final_confirmed_price', 0))
            if group_snapshot.get('final_confirmed_price') is not None
            else None,
            pricing_remark=service._localize_pricing_remark(group_snapshot.get('pricing_remark')),
            group_status=normalized_status,
            decision_status_label=service._build_status_label(group_snapshot),
            current_stage_code=group_snapshot.get('current_stage_code'),
            abnormal_flag=bool(group_snapshot.get('abnormal_flag', False)),
            abnormal_reason=group_snapshot.get('abnormal_reason'),
            frozen_flag=bool(group_snapshot.get('frozen_flag', False)),
            can_create_order=order_create_block_reason is None,
            order_create_block_reason=order_create_block_reason,
            order_id=int(group_snapshot['order_id']) if group_snapshot.get('order_id') is not None else None,
            order_no=group_snapshot.get('order_no'),
            details=[PurchaseDecisionDetailItemModel.model_validate(item) for item in detail_rows],
            candidates=service._build_group_candidate_models(candidates, group_snapshot, quote_status_map),
        )
