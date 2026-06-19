from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.procure_price_do import (
    ProcureHardwarePrice,
    ProcureSteelLongFeeRule,
    ProcureSteelPrice,
    ProcureSteelPriceSupplier,
)
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryException,
)
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionAutoRouteResultModel,
    PurchaseDecisionSplitSubmitResultModel,
)
from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchGroupAssignmentModel,
    PurchaseWorkbenchHistoryItemModel,
    PurchaseWorkbenchNodeHistoryModel,
    PurchaseWorkbenchOverviewNodeModel,
    PurchaseWorkbenchOverviewRowModel,
    PurchaseWorkbenchSplitDetailItemModel,
    PurchaseWorkbenchSplitDetailModel,
    PurchaseWorkbenchSplitGroupModel,
    PurchaseWorkbenchSplitRowModel,
    PurchaseWorkbenchSummaryModel,
    PurchaseWorkbenchTodoItemModel,
)
from module_admin.service.purchase_order_service import PurchaseOrderService
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
from module_admin.service.purchase_split_auto_route_service import PurchaseSplitAutoRouteService
from module_admin.service.purchase_split_grouping_service import PurchaseSplitGroupingService
from module_admin.service.purchase_split_workbench_submit_service import PurchaseSplitWorkbenchSubmitService
from module_admin.service.purchase_split_workbench_service import PurchaseSplitWorkbenchService
from module_admin.service.purchase_split_pricing_service import PurchaseSplitPricingService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService
from module_admin.service.purchase_workbench_overview_service import PurchaseWorkbenchOverviewService
from module_admin.service.purchase_workbench_summary_service import PurchaseWorkbenchSummaryService


class PurchaseWorkbenchService:
    """Purchase workbench summary service."""

    ACTIVE_REQUEST_STATUSES = (1, 2)
    OPEN_DESIGN_CHANGE_STATUSES = (1, 2, 3, 4)
    OPEN_DELIVERY_CHANGE_STATUSES = ('draft', 'pending', 'approved', 'processing')
    SUPPLEMENT_REQUEST_TYPES = (2,)
    SUPPLEMENT_REQUEST_STATUSES = (0, 1, 2)
    OVERVIEW_NODE_TITLES = PurchaseWorkbenchOverviewService.OVERVIEW_NODE_TITLES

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

    @classmethod
    def _resolve_steel_length(cls, *, length, specification: str | None) -> float | None:
        return PurchaseSplitPricingService._resolve_steel_length(length=length, specification=specification)

    @classmethod
    def _has_split_supplier(cls, row: dict) -> bool:
        return PurchaseSplitWorkbenchService._has_split_supplier(row)

    @classmethod
    def _is_split_candidate(cls, row: dict) -> bool:
        return PurchaseSplitWorkbenchService._is_split_candidate(row, workbench_service=cls)

    @classmethod
    def _is_request_split_allowed(cls, row: dict) -> bool:
        return PurchaseSplitWorkbenchService._is_request_split_allowed(row, workbench_service=cls)

    @classmethod
    def _filter_split_allowed_rows(cls, rows: list[dict]) -> list[dict]:
        return PurchaseSplitWorkbenchService._filter_split_allowed_rows(rows, workbench_service=cls)

    @classmethod
    async def _load_request_detail_rows(cls, db: AsyncSession, *, include_all_statuses: bool = False) -> list[dict]:
        return await PurchaseSplitWorkbenchService._load_request_detail_rows(
            db,
            include_all_statuses=include_all_statuses,
            workbench_service=cls,
        )

    @classmethod
    async def _load_order_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseOrder.id.label('order_id'),
                    PurchaseOrder.order_no.label('order_no'),
                    PurchaseOrder.status.label('status'),
                    PurchaseOrder.supplier_confirm_status.label('supplier_confirm_status'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                    PurchaseOrder.project_no.label('project_no'),
                    PurchaseOrder.contract_no.label('contract_no'),
                    PurchaseOrder.created_at.label('created_at'),
                    PurchaseOrder.expected_date.label('expected_date'),
                )
                .where(
                    PurchaseOrder.is_deleted == 0,
                    PurchaseOrder.mold_id.is_not(None),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_delivery_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('delivery_id'),
                    PurchaseSupplierDelivery.delivery_no.label('delivery_no'),
                    PurchaseSupplierDelivery.status.label('status'),
                    PurchaseSupplierDelivery.purchase_order_id.label('purchase_order_id'),
                    PurchaseSupplierDelivery.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDelivery.created_at.label('created_at'),
                    PurchaseSupplierDelivery.delivery_time.label('delivery_time'),
                    PurchaseSupplierDelivery.expected_arrival_time.label('expected_arrival_time'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                )
                .select_from(PurchaseSupplierDelivery)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDelivery.purchase_order_id)
                .where(
                    PurchaseSupplierDelivery.is_deleted == 0,
                    PurchaseOrder.is_deleted == 0,
                    PurchaseOrder.mold_id.is_not(None),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_inbound_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    MaterialInbound.id.label('inbound_id'),
                    MaterialInbound.inbound_no.label('inbound_no'),
                    MaterialInbound.status.label('status'),
                    MaterialInbound.created_at.label('created_at'),
                    MaterialInbound.inbound_date.label('inbound_date'),
                    MaterialInbound.order_no.label('order_no'),
                    MaterialInboundDetail.mold_id.label('mold_id'),
                    MaterialInboundDetail.mold_no.label('mold_no'),
                )
                .select_from(MaterialInboundDetail)
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .where(MaterialInboundDetail.mold_id.is_not(None))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_exception_overview_rows(cls, db: AsyncSession) -> list[dict]:
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryException.id.label('exception_id'),
                    PurchaseSupplierDeliveryException.purchase_order_no.label('purchase_order_no'),
                    PurchaseSupplierDeliveryException.process_status.label('process_status'),
                    PurchaseSupplierDeliveryException.created_at.label('created_at'),
                    PurchaseSupplierDeliveryException.material_name.label('material_name'),
                    PurchaseOrder.mold_id.label('mold_id'),
                    PurchaseOrder.mold_no.label('mold_no'),
                )
                .select_from(PurchaseSupplierDeliveryException)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseSupplierDeliveryException.purchase_order_id)
                .where(PurchaseOrder.mold_id.is_not(None))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_mold_overview_rows(cls, db: AsyncSession, mold_ids: list[int]) -> list[dict]:
        normalized_ids = [int(item) for item in mold_ids if item is not None]
        if not normalized_ids:
            return []
        rows = (
            await db.execute(
                select(
                    Mold.id.label('mold_id'),
                    Mold.mold_no.label('mold_no'),
                    Mold.project_no.label('project_no'),
                )
                .where(
                    Mold.is_deleted == 0,
                    Mold.id.in_(normalized_ids),
                )
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def _load_ordered_quantity_map(cls, db: AsyncSession, request_detail_ids: list[int]) -> dict[int, float]:
        return await PurchaseSplitWorkbenchService._load_ordered_quantity_map(db, request_detail_ids)

    @classmethod
    def _decorate_request_rows(cls, detail_rows: list[dict], ordered_quantity_map: dict[int, float]) -> list[dict]:
        return PurchaseSplitWorkbenchService._decorate_request_rows(detail_rows, ordered_quantity_map)

    @classmethod
    async def _filter_ungrouped_rows(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        return await PurchaseSplitWorkbenchService._filter_ungrouped_rows(db, rows, workbench_service=cls)

    @staticmethod
    def _optional_int(value) -> int | None:
        return PurchaseSplitWorkbenchService._optional_int(value)

    @classmethod
    def _derive_biz_type(cls, row: dict) -> str:
        return PurchaseSplitWorkbenchService._derive_biz_type(row)

    @classmethod
    def _derive_category_name(cls, row: dict) -> str:
        return PurchaseSplitWorkbenchService._derive_category_name(row)

    @classmethod
    def _is_steel_biz_type(cls, biz_type: str | None) -> bool:
        return PurchaseSplitPricingService._is_steel_biz_type(biz_type)

    @classmethod
    def _is_hardware_biz_type(cls, biz_type: str | None) -> bool:
        return PurchaseSplitWorkbenchService._is_hardware_biz_type(biz_type)

    @classmethod
    def _has_effective_hardware_price(cls, row: dict) -> bool:
        return PurchaseSplitWorkbenchService._has_effective_hardware_price(row, workbench_service=cls)

    @classmethod
    def _resolve_hardware_price_status(cls, row: dict, *, biz_type: str | None) -> str | None:
        return PurchaseSplitWorkbenchService._resolve_hardware_price_status(row, biz_type=biz_type, workbench_service=cls)

    @staticmethod
    def _price_status_label(price_status: str | None) -> str | None:
        return PurchaseSplitWorkbenchService._price_status_label(price_status)

    @staticmethod
    def _process_type_label(process_type: str | None) -> str | None:
        return PurchaseSplitWorkbenchService._process_type_label(process_type)

    @staticmethod
    def _action_label(action_type: str | None) -> str | None:
        return PurchaseSplitWorkbenchService._action_label(action_type)

    @classmethod
    def _resolve_split_status_label(cls, group: dict) -> str:
        return PurchaseSplitWorkbenchService._resolve_split_status_label(group)

    @classmethod
    def _calculate_remaining_weight(cls, row: dict) -> float:
        return PurchaseSplitPricingService._calculate_remaining_weight(row)

    @classmethod
    def _calculate_split_total_price(
        cls,
        row: dict,
        *,
        unit_price: float | None,
        biz_type: str | None,
        long_fee_price: float | None = None,
    ) -> float:
        return PurchaseSplitPricingService._calculate_split_total_price(
            row,
            unit_price=unit_price,
            biz_type=biz_type,
            long_fee_price=long_fee_price,
        )

    @classmethod
    def _resolve_split_exception(cls, row: dict, *, biz_type: str | None, has_supplier_candidates: bool, unit_price: float | None) -> tuple[str, bool, str | None, str | None]:
        if not has_supplier_candidates:
            return (
                'pending_supplier_decision',
                True,
                'supplier_candidate_missing',
                'No supplier candidates available',
            )
        if cls._is_steel_biz_type(biz_type) and unit_price is None:
            return (
                'pending_pricing_confirm',
                True,
                'steel_price_missing',
                'No approved steel weight price matched',
            )
        return 'grouped', False, None, None

    @classmethod
    async def _load_active_steel_price_rows(
        cls,
        db: AsyncSession,
        *,
        material_mark: str | None,
    ) -> list[ProcureSteelPrice]:
        return await PurchaseSplitPricingService._load_active_steel_price_rows(db, material_mark=material_mark)

    @classmethod
    async def _load_active_hardware_price_rows(
        cls,
        db: AsyncSession,
        *,
        material_no: str | None,
        material_name: str | None,
    ) -> list[ProcureHardwarePrice]:
        return await PurchaseSplitPricingService._load_active_hardware_price_rows(
            db,
            material_no=material_no,
            material_name=material_name,
        )

    @classmethod
    def _hardware_price_matches(cls, price_row: ProcureHardwarePrice, row: dict) -> bool:
        return PurchaseSplitPricingService._hardware_price_matches(price_row, row)

    @classmethod
    def _pick_lowest_hardware_price_row(
        cls,
        price_rows: list[ProcureHardwarePrice],
        *,
        row: dict,
        supplier_id: int | None = None,
    ):
        return PurchaseSplitPricingService._pick_lowest_hardware_price_row(
            price_rows,
            row=row,
            supplier_id=supplier_id,
        )

    @classmethod
    async def _attach_steel_price_supplier_ids(cls, db: AsyncSession, rows: list[ProcureSteelPrice]) -> list[ProcureSteelPrice]:
        return await PurchaseSplitPricingService._attach_steel_price_supplier_ids(db, rows)

    @classmethod
    def _steel_price_supplier_ids(cls, row) -> set[int]:
        return PurchaseSplitPricingService._steel_price_supplier_ids(row)

    @classmethod
    def _steel_price_applies_to_supplier(cls, row, supplier_id: int | None) -> bool:
        return PurchaseSplitPricingService._steel_price_applies_to_supplier(row, supplier_id)

    @classmethod
    async def _load_active_steel_long_fee_rules(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int | None,
        material_mark: str | None,
    ) -> list[ProcureSteelLongFeeRule]:
        return await PurchaseSplitPricingService._load_active_steel_long_fee_rules(
            db,
            supplier_id=supplier_id,
            material_mark=material_mark,
        )

    @classmethod
    def _pick_lowest_steel_price_row(
        cls,
        price_rows: list[ProcureSteelPrice],
        *,
        specification: str | None,
        supplier_id: int | None = None,
        require_supplier_match: bool = False,
    ):
        return PurchaseSplitPricingService._pick_lowest_steel_price_row(
            price_rows,
            specification=specification,
            supplier_id=supplier_id,
            require_supplier_match=require_supplier_match,
        )

    @classmethod
    def _pick_matching_steel_long_fee_rule(
        cls,
        fee_rules: list[ProcureSteelLongFeeRule],
        *,
        length: float | None,
    ):
        return PurchaseSplitPricingService._pick_matching_steel_long_fee_rule(fee_rules, length=length)

    @classmethod
    async def _enrich_rows_with_split_pricing(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        return await PurchaseSplitPricingService._enrich_rows_with_split_pricing(
            db,
            rows,
            workbench_service=cls,
        )

    @classmethod
    async def _enrich_hardware_rows_with_split_pricing(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        return await PurchaseSplitPricingService._enrich_hardware_rows_with_split_pricing(
            db,
            rows,
            workbench_service=cls,
        )

    @classmethod
    def _split_rule_keywords(cls, value: str | None) -> list[str]:
        return PurchaseSplitWorkbenchService._split_rule_keywords(value)

    @classmethod
    def _is_fallback_keyword_rule(cls, rule) -> bool:
        return PurchaseSplitWorkbenchService._is_fallback_keyword_rule(rule)

    @classmethod
    def _match_rule_keywords(cls, row: dict, rule) -> list[str]:
        return PurchaseSplitWorkbenchService._match_rule_keywords(row, rule)

    @classmethod
    def _select_row_match_rules(cls, row: dict, rules: list) -> tuple[object | None, list[str], list]:
        return PurchaseSplitWorkbenchService._select_row_match_rules(row, rules)

    @classmethod
    def _build_rule_candidate_supplier_snapshot(cls, rules: list) -> tuple[list[dict], str | None]:
        return PurchaseSplitWorkbenchService._build_rule_candidate_supplier_snapshot(rules, workbench_service=cls)

    @classmethod
    async def _decorate_rule_match_snapshots(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        return await PurchaseSplitWorkbenchService._decorate_rule_match_snapshots(
            db,
            rows,
            workbench_service=cls,
        )

    @classmethod
    def _build_group_key(
        cls,
        *,
        supplier_id: int | None,
        mold_id: int | None,
        receive_mode: str,
        biz_type: str | None = None,
        category_name: str | None = None,
        mold_no: str | None = None,
        price_status: str | None = None,
    ) -> str:
        return PurchaseSplitGroupingService._build_group_key(
            supplier_id=supplier_id,
            mold_id=mold_id,
            receive_mode=receive_mode,
            biz_type=biz_type,
            category_name=category_name,
            mold_no=mold_no,
            price_status=price_status,
            workbench_service=cls,
        )

    @classmethod
    def _build_split_candidates_from_workbench_rows(cls, ready_rows: list[dict]) -> list[dict]:
        return PurchaseSplitGroupingService._build_split_candidates_from_workbench_rows(
            ready_rows,
            workbench_service=cls,
        )

    @classmethod
    def _build_workbench_split_groups(cls, candidates: list[dict]) -> list[dict]:
        return PurchaseSplitGroupingService._build_workbench_split_groups(
            candidates,
            workbench_service=cls,
        )

    @classmethod
    async def _persist_group_supplier_candidates(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        groups: list[dict],
        persisted_groups: list,
        operator_id: int | None,
    ) -> dict[int, list[dict]]:
        return await PurchaseSplitWorkbenchSubmitService._persist_group_supplier_candidates(
            db,
            request_id=request_id,
            groups=groups,
            persisted_groups=persisted_groups,
            operator_id=operator_id,
            workbench_service=cls,
        )

    @classmethod
    def _build_auto_route_user(cls, operator_id: int | None, operator_name: str | None):
        return PurchaseSplitAutoRouteService._build_auto_route_user(operator_id, operator_name)

    @classmethod
    def _persisted_group_id(cls, persisted_group) -> int:
        return PurchaseSplitAutoRouteService._persisted_group_id(persisted_group)

    @classmethod
    def _persisted_group_no(cls, persisted_group) -> str | None:
        return PurchaseSplitAutoRouteService._persisted_group_no(persisted_group)

    @classmethod
    def _auto_route_supplier_ids(cls, group: dict, candidate_payloads: list[dict]) -> list[int]:
        return PurchaseSplitAutoRouteService._auto_route_supplier_ids(group, candidate_payloads)

    @classmethod
    def _auto_route_strategy(cls, group: dict) -> str:
        return PurchaseSplitAutoRouteService._auto_route_strategy(group)

    @classmethod
    async def _auto_route_confirmed_split_groups(
        cls,
        db: AsyncSession,
        *,
        groups: list[dict],
        persisted_groups: list,
        candidate_payloads_by_group_id: dict[int, list[dict]],
        operator_id: int | None,
        operator_name: str | None,
    ) -> list[PurchaseDecisionAutoRouteResultModel]:
        return await PurchaseSplitAutoRouteService._auto_route_confirmed_split_groups(
            db,
            groups=groups,
            persisted_groups=persisted_groups,
            candidate_payloads_by_group_id=candidate_payloads_by_group_id,
            operator_id=operator_id,
            operator_name=operator_name,
        )

    @classmethod
    def _build_workbench_group_model(cls, group: dict) -> PurchaseWorkbenchSplitGroupModel:
        return PurchaseSplitWorkbenchService._build_workbench_group_model(group, workbench_service=cls)

    @classmethod
    def _build_workbench_pending_detail(cls, row: dict) -> PurchaseWorkbenchSplitDetailItemModel:
        return PurchaseSplitWorkbenchService._build_workbench_pending_detail(row, workbench_service=cls)

    @classmethod
    def _build_split_workbench_row(cls, request_id: int, rows: list[dict]) -> PurchaseWorkbenchSplitRowModel:
        return PurchaseSplitWorkbenchService._build_split_workbench_row(request_id, rows, workbench_service=cls)

    @classmethod
    def _build_overview_node(cls, code: str, status_label: str, status_type: str, history_count: int) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_overview_node(code, status_label, status_type, history_count)

    @staticmethod
    def _request_status_label(status: int | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewService._request_status_label(status)

    @staticmethod
    def _order_status_label(status: int | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewService._order_status_label(status)

    @staticmethod
    def _delivery_status_label(status: str | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewService._delivery_status_label(status)

    @staticmethod
    def _inbound_status_label(status: int | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewService._inbound_status_label(status)

    @classmethod
    def _build_request_node(cls, rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_request_node(rows)

    @classmethod
    def _build_split_node(cls, request_rows: list[dict], order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_split_node(request_rows, order_rows, workbench_service=cls)

    @classmethod
    def _build_decision_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_decision_node(request_rows)

    @classmethod
    def _build_pricing_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_pricing_node(request_rows)

    @classmethod
    def _build_order_node(cls, order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_order_node(order_rows)

    @classmethod
    def _build_delivery_node(cls, delivery_rows: list[dict], order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_delivery_node(delivery_rows, order_rows)

    @classmethod
    def _build_arrival_node(cls, delivery_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_arrival_node(delivery_rows)

    @classmethod
    def _build_inbound_node(cls, inbound_rows: list[dict], delivery_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_inbound_node(inbound_rows, delivery_rows)

    @classmethod
    def _build_exception_node(cls, exception_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewService._build_exception_node(exception_rows)

    @classmethod
    def _build_overview_history_item(
        cls,
        *,
        item_id: str,
        record_no: str,
        status_label: str,
        event_time,
        summary: str | None,
        path: str,
        query: dict[str, str] | None = None,
    ) -> PurchaseWorkbenchHistoryItemModel:
        return PurchaseWorkbenchOverviewService._build_overview_history_item(
            item_id=item_id,
            record_no=record_no,
            status_label=status_label,
            event_time=event_time,
            summary=summary,
            path=path,
            query=query,
        )

    @classmethod
    def _find_group_by_key(cls, groups: list[dict], target_group_key: str) -> dict | None:
        return PurchaseSplitWorkbenchSubmitService._find_group_by_key(
            groups,
            target_group_key,
            workbench_service=cls,
        )

    @classmethod
    def _apply_group_assignments(
        cls, groups: list[dict], assignments: list[PurchaseWorkbenchGroupAssignmentModel] | list[dict]
    ) -> list[dict]:
        return PurchaseSplitWorkbenchSubmitService._apply_group_assignments(
            groups,
            assignments,
            workbench_service=cls,
        )

    @classmethod
    def _validate_split_groups_have_receive_sites(cls, groups: list[dict]) -> None:
        return PurchaseSplitWorkbenchSubmitService._validate_split_groups_have_receive_sites(
            groups,
            workbench_service=cls,
        )

    @classmethod
    def _build_detail_title(cls, row: dict) -> str:
        material_name = cls._clean_text(row.get('material_name'))
        material_no = cls._clean_text(row.get('material_no'))
        if material_name and material_no:
            return f'{material_name} / {material_no}'
        return material_name or material_no or f"明细#{row.get('detail_id')}"

    @classmethod
    def _build_detail_subtitle(cls, row: dict) -> str | None:
        pieces: list[str] = []
        request_no = cls._clean_text(row.get('request_no'))
        mold_no = cls._clean_text(row.get('mold_no'))
        supplier_name = cls._clean_text(row.get('supplier_name'))
        if request_no:
            pieces.append(f'申请:{request_no}')
        if mold_no:
            pieces.append(f'模具:{mold_no}')
        if supplier_name:
            pieces.append(f'供应商:{supplier_name}')
        return ' | '.join(pieces) if pieces else None

    @classmethod
    def _build_request_item(
        cls,
        row: dict,
        *,
        badge: str | None,
        focus: str,
        action_label: str = '去处理',
    ) -> PurchaseWorkbenchTodoItemModel:
        query = {
            'focus': focus,
            'requestId': str(row.get('request_id') or ''),
            'requestDetailId': str(row.get('detail_id') or ''),
        }
        if focus == 'decision':
            query['autoOpenDecision'] = '1'
        return PurchaseWorkbenchTodoItemModel(
            id=f"request-detail-{row.get('detail_id')}",
            title=cls._build_detail_title(row),
            subtitle=cls._build_detail_subtitle(row),
            badge=badge,
            path='/purchase/request',
            query=query,
            action_label=action_label,
        )

    @classmethod
    async def get_split_workbench_detail_services(cls, db: AsyncSession, request_id: int) -> PurchaseWorkbenchSplitDetailModel:
        return await PurchaseSplitWorkbenchService.get_split_workbench_detail_services(
            db,
            request_id,
            workbench_service=cls,
        )

    @classmethod
    async def list_split_workbench_rows_services(cls, db: AsyncSession) -> list[PurchaseWorkbenchSplitRowModel]:
        return await PurchaseSplitWorkbenchService.list_split_workbench_rows_services(
            db,
            workbench_service=cls,
        )

    @classmethod
    async def list_mold_overview_rows_services(cls, db: AsyncSession) -> list[PurchaseWorkbenchOverviewRowModel]:
        return await PurchaseWorkbenchOverviewService.list_mold_overview_rows_services(db, workbench_service=cls)

    @classmethod
    async def get_mold_node_history_services(
        cls, db: AsyncSession, *, mold_id: int, node_code: str
    ) -> PurchaseWorkbenchNodeHistoryModel:
        return await PurchaseWorkbenchOverviewService.get_mold_node_history_services(
            db,
            mold_id=mold_id,
            node_code=node_code,
            workbench_service=cls,
        )

    @classmethod
    async def confirm_split_workbench_services(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        assignments: list[PurchaseWorkbenchGroupAssignmentModel] | list[dict] | None = None,
        operator_id: int | None = None,
        operator_name: str | None = None,
        auto_route: bool = True,
    ) -> PurchaseDecisionSplitSubmitResultModel:
        return await PurchaseSplitWorkbenchSubmitService.confirm_split_workbench_services(
            db,
            request_id=request_id,
            assignments=assignments,
            operator_id=operator_id,
            operator_name=operator_name,
            auto_route=auto_route,
            workbench_service=cls,
        )

    @classmethod
    async def _load_arrival_rows(cls, db: AsyncSession) -> list[dict]:
        return await PurchaseWorkbenchSummaryService._load_arrival_rows(db)

    @classmethod
    def _build_arrival_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        return PurchaseWorkbenchSummaryService._build_arrival_item(row)

    @classmethod
    async def _load_exception_rows(cls, db: AsyncSession) -> list[dict]:
        return await PurchaseWorkbenchSummaryService._load_exception_rows(db)

    @classmethod
    async def _load_design_change_rows(cls, db: AsyncSession) -> list[dict]:
        return await PurchaseWorkbenchSummaryService._load_design_change_rows(db)

    @classmethod
    async def _load_delivery_change_rows(cls, db: AsyncSession) -> list[dict]:
        return await PurchaseWorkbenchSummaryService._load_delivery_change_rows(db)

    @classmethod
    async def _load_supplement_request_rows(cls, db: AsyncSession) -> list[dict]:
        return await PurchaseWorkbenchSummaryService._load_supplement_request_rows(db)

    @classmethod
    def _build_exception_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        return PurchaseWorkbenchSummaryService._build_exception_item(row)

    @staticmethod
    def _design_change_status_label(status: int | None) -> str:
        return PurchaseWorkbenchSummaryService._design_change_status_label(status)

    @staticmethod
    def _delivery_change_status_label(status: str | None) -> str:
        return PurchaseWorkbenchSummaryService._delivery_change_status_label(status)

    @classmethod
    def _build_design_change_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        return PurchaseWorkbenchSummaryService._build_design_change_item(row)

    @classmethod
    def _build_delivery_change_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        return PurchaseWorkbenchSummaryService._build_delivery_change_item(row)

    @classmethod
    def _build_supplement_request_item(cls, row: dict) -> PurchaseWorkbenchTodoItemModel:
        return PurchaseWorkbenchSummaryService._build_supplement_request_item(row)

    @classmethod
    async def get_summary_services(cls, db: AsyncSession) -> PurchaseWorkbenchSummaryModel:
        return await PurchaseWorkbenchSummaryService.get_summary_services(db, workbench_service=cls)
