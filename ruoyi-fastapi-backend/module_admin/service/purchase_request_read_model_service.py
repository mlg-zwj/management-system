from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.vo.purchase_request_vo import PurchaseRequestModel, PurchaseRequestPageQueryModel
from module_admin.service.design_order_service import DesignOrderService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_execution_snapshot_service import PurchaseRequestExecutionSnapshotService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseRequestReadModelService:
    """采购申请列表读模型和采购人员视角展示字段。"""

    PROCUREMENT_META_LABELS = {
        'mold': '\u6a21\u5177',
        'trial_material': '\u8bd5\u6a21\u6599',
        'fixed_asset': '\u56fa\u5b9a\u8d44\u4ea7',
        'office_supply': '\u529e\u516c\u7528\u54c1',
        'service': '\u670d\u52a1',
        'misc': '\u6742\u9879',
        'packaging_material': '\u5305\u88c5\u7269\u6599',
        'hardware_standard': '五金',
        'steel_plate': '钢料',
        'auxiliary': '辅料',
        'project_custom': '项目非标',
        'outsource_supply': '委外供料',
    }

    DECISION_STATUS_LABELS = {
        'pending': '待决策',
        'partial_confirmed': '部分确认',
        'confirmed': '已确认',
        'cancelled': '已取消',
    }

    @classmethod
    def label_procurement_meta(cls, value: str | None) -> str | None:
        if not value:
            return None
        normalized = str(value).strip().lower()
        if not normalized:
            return None
        return cls.PROCUREMENT_META_LABELS.get(normalized, value)

    @classmethod
    def join_summary_values(cls, values: list[str]) -> str | None:
        summary_values: list[str] = []
        for value in values:
            text = str(value or '').strip()
            if text and text not in summary_values:
                summary_values.append(text)
        if not summary_values:
            return None
        if len(summary_values) <= 3:
            return '、'.join(summary_values)
        return f"{'、'.join(summary_values[:3])}等{len(summary_values)}项"

    @classmethod
    def has_assigned_supplier(cls, detail) -> bool:
        supplier_id = getattr(detail, 'supplier_id', None)
        try:
            if supplier_id is not None and int(supplier_id) > 0:
                return True
        except (TypeError, ValueError):
            pass
        return bool(str(getattr(detail, 'supplier_name', '') or '').strip())

    @classmethod
    def build_request_summary(cls, request_row: dict, request_details: list) -> dict:
        detail_count = len(request_details)
        confirmed_detail_count = sum(
            1 for detail in request_details if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) == 1
        )
        assigned_detail_count = sum(1 for detail in request_details if cls.has_assigned_supplier(detail))

        material_category_values: list[str] = []
        procurement_strategy_values: list[str] = []
        final_supplier_values: list[str] = []
        for detail in request_details:
            material_category = PurchaseRequestDetailService._normalize_material_category(
                getattr(detail, 'material_category', None)
            )
            procurement_strategy = PurchaseRequestDetailService._normalize_procurement_strategy(
                getattr(detail, 'procurement_strategy', None)
            )
            category_label = cls.label_procurement_meta(material_category)
            strategy_label = cls.label_procurement_meta(procurement_strategy)
            if category_label:
                material_category_values.append(category_label)
            if strategy_label:
                procurement_strategy_values.append(strategy_label)
            if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) == 1:
                supplier_name = str(getattr(detail, 'supplier_name', '') or '').strip()
                if supplier_name:
                    final_supplier_values.append(supplier_name)

        request_status = int(request_row.get('status') or 0)
        if request_status == PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED:
            decision_status = 'cancelled'
        elif detail_count == 0 or confirmed_detail_count == 0:
            decision_status = 'pending'
        elif confirmed_detail_count < detail_count:
            decision_status = 'partial_confirmed'
        else:
            decision_status = 'confirmed'

        return {
            'materialCategorySummary': cls.join_summary_values(material_category_values) or '-',
            'procurementStrategySummary': cls.join_summary_values(procurement_strategy_values) or '-',
            'decisionStatus': decision_status,
            'decisionStatusLabel': cls.DECISION_STATUS_LABELS.get(decision_status, decision_status),
            'finalSupplierSummary': cls.join_summary_values(final_supplier_values) or '待确认',
            'detailCount': detail_count,
            'confirmedDetailCount': confirmed_detail_count,
            'assignedDetailCount': assigned_detail_count,
        }

    @staticmethod
    async def _load_execution_snapshot_map(snapshot_service, db: AsyncSession, request_ids: list[int]) -> dict:
        if hasattr(snapshot_service, '_load_request_execution_snapshot_map'):
            return await snapshot_service._load_request_execution_snapshot_map(db, request_ids)
        return await snapshot_service.load_request_execution_snapshot_map(db, request_ids)

    @classmethod
    def build_request_progress_fields(cls, row: dict, execution_snapshot: dict, summary: dict) -> dict:
        current_stage_code = row.get('current_stage_code')
        stage_snapshot = row.get('stage_snapshot')
        if current_stage_code and stage_snapshot:
            nodes = list(stage_snapshot.get('nodes', [])) if isinstance(stage_snapshot, dict) else []
            current_stage_label = next(
                (
                    str(node.get('label'))
                    for node in nodes
                    if str(node.get('code') or '').strip() == str(current_stage_code).strip()
                ),
                UnifiedProcurementFlowService.stage_label(current_stage_code) or str(current_stage_code),
            )
            return {
                'currentStageCode': current_stage_code,
                'currentStageLabel': current_stage_label,
                'currentStatusLabel': current_stage_label,
            }

        progress_payload = DesignOrderService._build_stage_progress_payload(
            request_status=row.get('status'),
            split_group_count=execution_snapshot.get('split_group_count'),
            supplier_decision_done=summary.get('decisionStatus') == 'confirmed',
            purchase_order_count=execution_snapshot.get('purchase_order_count'),
            accepted_order_count=execution_snapshot.get('accepted_order_count'),
            delivery_count=execution_snapshot.get('delivery_count'),
            arrival_count=execution_snapshot.get('arrival_count'),
            inbound_count=execution_snapshot.get('inbound_count'),
        )
        return {
            'currentStageCode': progress_payload.get('currentStageCode'),
            'currentStageLabel': progress_payload.get('currentStageLabel'),
            'currentStatusLabel': DesignOrderService._build_order_status_label(
                request_status=row.get('status'),
                purchase_order_count=execution_snapshot.get('purchase_order_count'),
                accepted_order_count=execution_snapshot.get('accepted_order_count'),
                delivery_count=execution_snapshot.get('delivery_count'),
                arrival_count=execution_snapshot.get('arrival_count'),
                inbound_count=execution_snapshot.get('inbound_count'),
            ),
        }

    @classmethod
    async def enrich_purchase_request_rows(
        cls,
        db: AsyncSession,
        rows: list[dict],
        *,
        snapshot_service=PurchaseRequestExecutionSnapshotService,
    ) -> list[dict]:
        request_ids = [int(item.get('id')) for item in rows if item.get('id') is not None]
        detail_map: dict[int, list] = {request_id: [] for request_id in request_ids}
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_ids(db, request_ids)
        for detail in detail_list:
            request_id = int(getattr(detail, 'request_id', 0) or 0)
            if request_id <= 0:
                continue
            detail_map.setdefault(request_id, []).append(detail)
        execution_snapshot_map = await cls._load_execution_snapshot_map(snapshot_service, db, request_ids)

        enriched_rows: list[dict] = []
        for row in rows:
            request_id = int(row.get('id') or 0)
            summary = cls.build_request_summary(row, detail_map.get(request_id, []))
            execution_snapshot = execution_snapshot_map.get(
                request_id,
                PurchaseRequestExecutionSnapshotService.empty_snapshot(),
            )
            progress_payload = cls.build_request_progress_fields(row, execution_snapshot, summary)
            enriched_rows.append(
                {
                    **row,
                    **summary,
                    'currentStageCode': progress_payload.get('currentStageCode'),
                    'currentStageLabel': progress_payload.get('currentStageLabel'),
                    'currentStatusLabel': progress_payload.get('currentStatusLabel'),
                }
            )
        return enriched_rows

    @classmethod
    async def get_purchase_request_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseRequestPageQueryModel,
        is_page: bool = False,
        *,
        snapshot_service=PurchaseRequestExecutionSnapshotService,
    ) -> PageModel | list[PurchaseRequestModel]:
        purchase_request_list_result = await PurchaseRequestDao.get_purchase_request_list(db, query_object, is_page)
        if isinstance(purchase_request_list_result, PageModel):
            purchase_request_list_result.rows = await cls.enrich_purchase_request_rows(
                db,
                list(purchase_request_list_result.rows or []),
                snapshot_service=snapshot_service,
            )
        elif isinstance(purchase_request_list_result, list):
            purchase_request_list_result = await cls.enrich_purchase_request_rows(
                db,
                purchase_request_list_result,
                snapshot_service=snapshot_service,
            )
        return purchase_request_list_result
