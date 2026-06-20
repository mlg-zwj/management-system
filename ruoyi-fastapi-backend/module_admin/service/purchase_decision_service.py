from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.procure_price_dao import ProcurePriceDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_detail_scrap_decision_dao import PurchaseRequestDetailScrapDecisionDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.dao.scrap_inventory_dao import ScrapInventoryDao
from module_admin.dao.scrap_inventory_flow_dao import ScrapInventoryFlowDao
from module_admin.entity.do.purchase_request_detail_scrap_decision_do import PurchaseRequestDetailScrapDecision
from module_admin.entity.do.scrap_inventory_flow_do import ScrapInventoryFlow
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.dao.supplier_split_category_config_dao import SupplierSplitCategoryConfigDao
from module_admin.dao.supplier_receive_site_priority_dao import SupplierReceiveSitePriorityDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionConfirmModel,
    PurchaseDecisionConfirmResultModel,
    PurchaseDecisionDetailItemModel,
    PurchaseDecisionDetailModel,
    PurchaseDecisionGroupCandidateModel,
    PurchaseDecisionHardwareQuoteSubmitModel,
    PurchaseDecisionHardwareQuoteSubmitResultModel,
    PurchaseDecisionRoutePreviewModel,
    PurchaseDecisionRowModel,
    PurchaseDecisionSupplierInquirySendModel,
    PurchaseDecisionSupplierInquirySendResultModel,
)
from module_admin.entity.vo.procure_price_vo import ProcureHardwarePriceModel, ProcurePriceApprovalModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderBatchCreateItemModel, PurchaseOrderBatchCreateResultModel
from module_admin.service.purchase_order_service import PurchaseOrderService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
from module_admin.service.purchase_decision_candidate_service import PurchaseDecisionCandidateService
from module_admin.service.purchase_decision_confirm_service import PurchaseDecisionConfirmService
from module_admin.service.purchase_decision_group_snapshot_service import PurchaseDecisionGroupSnapshotService
from module_admin.service.purchase_decision_hardware_quote_service import PurchaseDecisionHardwareQuoteService
from module_admin.service.purchase_decision_idle_service import PurchaseDecisionIdleService
from module_admin.service.purchase_decision_inquiry_service import PurchaseDecisionInquiryService
from module_admin.service.purchase_decision_order_service import PurchaseDecisionOrderService
from module_admin.service.purchase_decision_read_model_service import PurchaseDecisionReadModelService
from module_admin.service.purchase_decision_route_preview_service import PurchaseDecisionRoutePreviewService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService
from utils.log_util import logger
from module_entrust.entity.do.entrust_do import EntrustInvitation, EntrustOutsourceRequest


class PurchaseDecisionService:
    DEFAULT_FACTORY_RECEIVE_SITE = PurchaseDecisionGroupSnapshotService.DEFAULT_FACTORY_RECEIVE_SITE
    DEFAULT_OUTSOURCE_RECEIVE_SITE = PurchaseDecisionGroupSnapshotService.DEFAULT_OUTSOURCE_RECEIVE_SITE

    @staticmethod
    def _clean_text(value) -> str | None:
        return PurchaseDecisionGroupSnapshotService.clean_text(value)

    @staticmethod
    def _to_number(value) -> float:
        return PurchaseDecisionGroupSnapshotService.to_number(value)

    @classmethod
    def _to_decimal(cls, value) -> Decimal:
        return PurchaseDecisionGroupSnapshotService.to_decimal(value)

    @staticmethod
    def _get_detail_value(detail, field_name: str, default=None):
        return PurchaseDecisionGroupSnapshotService.get_detail_value(detail, field_name, default)

    @classmethod
    def derive_order_no_from_group_no(cls, group_no: str | None) -> str:
        return PurchaseDecisionGroupSnapshotService.derive_order_no_from_group_no(group_no)

    @classmethod
    def _existing_order_batch_result(cls, group_snapshot: dict, order_id: int, order_no: str) -> PurchaseOrderBatchCreateResultModel:
        return PurchaseDecisionGroupSnapshotService.existing_order_batch_result(group_snapshot, order_id, order_no)

    @staticmethod
    def _get_group_value(group, field_name: str, default=None):
        return PurchaseDecisionGroupSnapshotService.get_group_value(group, field_name, default)

    @staticmethod
    def _sort_supplier_category_configs(rows: list) -> list:
        return PurchaseDecisionCandidateService.sort_supplier_category_configs(rows)

    @staticmethod
    def _candidate_priority_value(value, default: int = 999999) -> int:
        return PurchaseDecisionCandidateService.candidate_priority_value(value, default)

    @classmethod
    def _apply_price_priority_numbers(cls, payloads: list[dict]) -> None:
        PurchaseDecisionCandidateService.apply_price_priority_numbers(payloads)

    @classmethod
    def _apply_candidate_total_scores(cls, payloads: list[dict]) -> None:
        PurchaseDecisionCandidateService.apply_candidate_total_scores(payloads)

    @classmethod
    async def _apply_supplier_category_config_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
        return await PurchaseDecisionCandidateService.apply_supplier_category_config_priority(db, group, payloads)

    @classmethod
    async def _sync_group_request_detail_supplier_confirmation(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_id: int,
        supplier_name: str | None,
        operator_id: int,
    ) -> None:
        now = datetime.now()
        group_details = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        for item in group_details:
            request_detail_id = cls._get_detail_value(item, 'request_detail_id')
            if request_detail_id is None:
                continue
            await PurchaseRequestDetailDao.edit_purchase_request_detail_dao(
                db,
                {
                    'id': int(request_detail_id),
                    'supplier_id': int(supplier_id),
                    'supplier_name': supplier_name,
                    'supplier_confirmed_flag': 1,
                    'updated_by': operator_id,
                    'updated_at': now,
                },
            )

    @classmethod
    async def _resolve_group_delivery_date(cls, db: AsyncSession, group_snapshot: dict) -> object:
        return await PurchaseDecisionGroupSnapshotService.resolve_group_delivery_date(db, group_snapshot)

    @classmethod
    async def _is_price_exception_resolved(
        cls,
        db: AsyncSession,
        *,
        group_snapshot: dict,
        payload: PurchaseDecisionConfirmModel,
        supplier_id: int,
    ) -> bool:
        return await PurchaseDecisionGroupSnapshotService.is_price_exception_resolved(
            db,
            group_snapshot=group_snapshot,
            payload=payload,
            supplier_id=supplier_id,
            decision_service=cls,
        )

    @classmethod
    def _snapshot_group(cls, group) -> dict:
        return PurchaseDecisionGroupSnapshotService.snapshot_group(group)

    @classmethod
    async def _get_group_for_order_creation(cls, db: AsyncSession, group_id: int):
        return await PurchaseDecisionGroupSnapshotService.get_group_for_order_creation(db, group_id)

    @classmethod
    def _snapshot_group_details(cls, details: list) -> list[dict]:
        return PurchaseDecisionGroupSnapshotService.snapshot_group_details(details)

    @classmethod
    async def _resolve_group_mold_snapshot(cls, db: AsyncSession, group_snapshot: dict) -> tuple[int | None, str | None]:
        return await PurchaseDecisionGroupSnapshotService.resolve_group_mold_snapshot(db, group_snapshot)

    @classmethod
    async def _load_group_detail_source_map(cls, db: AsyncSession, details: list) -> dict[int, object]:
        return await PurchaseDecisionGroupSnapshotService.load_group_detail_source_map(db, details)

    @classmethod
    async def _resolve_group_pricing(cls, db: AsyncSession, group, details: list, preview_supplier_id: int | None = None) -> dict:
        return await PurchaseDecisionCandidateService.resolve_group_pricing(
            db,
            group,
            details,
            preview_supplier_id=preview_supplier_id,
            decision_service=cls,
        )

    @classmethod
    async def _calculate_supplier_group_reference_price(
        cls,
        db: AsyncSession,
        *,
        group,
        details: list[dict],
        source_detail_map: dict[int, object],
        supplier_id: int,
    ) -> float | None:
        return await PurchaseDecisionCandidateService.calculate_supplier_group_reference_price(
            db,
            group=group,
            details=details,
            source_detail_map=source_detail_map,
            supplier_id=supplier_id,
        )

    @classmethod
    async def _apply_supplier_price_priority(
        cls,
        db: AsyncSession,
        group,
        details: list[dict],
        payloads: list[dict],
    ) -> list[dict]:
        return await PurchaseDecisionCandidateService.apply_supplier_price_priority(db, group, details, payloads)

    @staticmethod
    def _normalize_region_tuple(obj) -> tuple[str | None, str | None, str | None]:
        return PurchaseDecisionCandidateService.normalize_region_tuple(obj)

    @classmethod
    def _calculate_geo_rank_score(cls, receive_site, partner) -> tuple[int, str]:
        return PurchaseDecisionCandidateService.calculate_geo_rank_score(receive_site, partner)

    @classmethod
    async def _apply_receive_site_priority(cls, db: AsyncSession, group, payloads: list[dict]) -> list[dict]:
        return await PurchaseDecisionCandidateService.apply_receive_site_priority(
            db,
            group,
            payloads,
            decision_service=cls,
        )

    @staticmethod
    def _optional_int(value) -> int | None:
        return PurchaseDecisionCandidateService.optional_int(value)

    @classmethod
    async def _build_hardware_price_candidate_payloads(
        cls,
        db: AsyncSession,
        group,
        details: list[dict],
    ) -> list[dict]:
        return await PurchaseDecisionCandidateService.build_hardware_price_candidate_payloads(db, group, details)

    @classmethod
    async def _get_or_rebuild_group_candidates(cls, db: AsyncSession, group_id: int, group, details: list | None = None) -> list:
        return await PurchaseDecisionCandidateService.get_or_rebuild_group_candidates(
            db,
            group_id,
            group,
            details,
            decision_service=cls,
        )

    @classmethod
    def _candidate_row_to_payload(cls, candidate) -> dict:
        return PurchaseDecisionCandidateService.candidate_row_to_payload(candidate)

    @classmethod
    async def _normalize_candidate_payload_partner_refs(cls, db: AsyncSession, payloads: list[dict]) -> list[dict]:
        return await PurchaseDecisionCandidateService.normalize_candidate_payload_partner_refs(db, payloads)

    @staticmethod
    def _candidate_payload_to_object(payload: dict):
        return PurchaseDecisionCandidateService.candidate_payload_to_object(payload)

    @classmethod
    def _sanitize_group_candidate_payload(cls, payload: dict) -> dict:
        return PurchaseDecisionCandidateService.sanitize_group_candidate_payload(payload)

    @classmethod
    def _label_material_category(cls, value: str | None) -> str | None:
        return PurchaseDecisionCandidateService.label_material_category(value)

    @classmethod
    def _normalize_match_rule_reason_text(cls, reason: str | None, material_category: str | None) -> str | None:
        return PurchaseDecisionCandidateService.normalize_match_rule_reason_text(reason, material_category)

    @classmethod
    def _build_group_candidate_models(cls, candidates: list, group) -> list[PurchaseDecisionGroupCandidateModel]:
        return PurchaseDecisionCandidateService.build_group_candidate_models(candidates, group)

    @classmethod
    def _build_status_label(cls, group) -> str:
        return PurchaseDecisionGroupSnapshotService.build_status_label(group)

    @classmethod
    def _normalize_group_status(cls, group) -> str:
        return PurchaseDecisionGroupSnapshotService.normalize_group_status(group)

    @classmethod
    def _default_pricing_mode(cls, biz_type: str | None) -> str:
        return PurchaseDecisionGroupSnapshotService.default_pricing_mode(biz_type)

    @classmethod
    def _route_candidate_supplier_id(cls, item) -> int | None:
        return PurchaseDecisionCandidateService.route_candidate_supplier_id(item)

    @classmethod
    def _route_supplier_name(cls, item) -> str | None:
        return PurchaseDecisionCandidateService.route_supplier_name(item)

    @classmethod
    async def preview_group_route_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_ids: list[int] | None = None,
        delivery_date=None,
        pricing_mode: str | None = None,
    ) -> PurchaseDecisionRoutePreviewModel:
        return await PurchaseDecisionRoutePreviewService.preview_group_route_services(
            db,
            group_id=group_id,
            supplier_ids=supplier_ids,
            delivery_date=delivery_date,
            pricing_mode=pricing_mode,
            decision_service=cls,
        )

    @classmethod
    async def _resolve_confirmed_supplier(cls, db: AsyncSession, group_id: int, group, payload: PurchaseDecisionConfirmModel) -> tuple[int, str | None]:
        return await PurchaseDecisionConfirmService.resolve_confirmed_supplier(
            db,
            group_id,
            group,
            payload,
            decision_service=cls,
        )

    @classmethod
    async def list_group_rows_services(cls, db: AsyncSession, mold_no: str | None = None) -> list[PurchaseDecisionRowModel]:
        return await PurchaseDecisionReadModelService.list_group_rows_services(
            db,
            mold_no=mold_no,
            decision_service=cls,
        )

    @classmethod
    async def get_group_detail_services(cls, db: AsyncSession, group_id: int, preview_supplier_id: int | None = None) -> PurchaseDecisionDetailModel:
        return await PurchaseDecisionReadModelService.get_group_detail_services(
            db,
            group_id,
            preview_supplier_id=preview_supplier_id,
            decision_service=cls,
        )

    @classmethod
    async def confirm_group_decision_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionConfirmModel,
        operator_id: int,
        operator_name: str | None = None,
    ) -> PurchaseDecisionConfirmResultModel:
        return await PurchaseDecisionConfirmService.confirm_group_decision_services(
            db,
            group_id=group_id,
            payload=payload,
            operator_id=operator_id,
            operator_name=operator_name,
            decision_service=cls,
        )

    @classmethod
    async def submit_hardware_quote_for_approval_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionHardwareQuoteSubmitModel,
        operator_id: int,
    ) -> PurchaseDecisionHardwareQuoteSubmitResultModel:
        return await PurchaseDecisionHardwareQuoteService.submit_hardware_quote_for_approval_services(
            db,
            group_id=group_id,
            payload=payload,
            operator_id=operator_id,
            decision_service=cls,
        )

    @classmethod
    async def send_supplier_inquiry_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        payload: PurchaseDecisionSupplierInquirySendModel,
        operator_id: int,
    ) -> PurchaseDecisionSupplierInquirySendResultModel:
        return await PurchaseDecisionInquiryService.send_supplier_inquiry_services(
            db,
            group_id=group_id,
            payload=payload,
            operator_id=operator_id,
            decision_service=cls,
        )

    @staticmethod
    def _date_value(value):
        return PurchaseDecisionInquiryService.date_value(value)

    @classmethod
    def _build_supplier_inquiry_scope(cls, group_snapshot: dict, details: list[dict]) -> list[dict]:
        return PurchaseDecisionInquiryService.build_supplier_inquiry_scope(
            group_snapshot,
            details,
            decision_service=cls,
        )
    @classmethod
    async def _load_active_idle_decision_map(
        cls,
        db: AsyncSession,
        details: list[dict],
    ) -> dict[int, PurchaseRequestDetailScrapDecision]:
        return await PurchaseDecisionIdleService.load_active_idle_decision_map(
            db,
            details,
            decision_service=cls,
        )

    @classmethod
    def _apply_idle_decisions_to_group_details(
        cls,
        details: list[dict],
        decision_map: dict[int, PurchaseRequestDetailScrapDecision],
    ) -> tuple[list[dict], list[PurchaseRequestDetailScrapDecision]]:
        return PurchaseDecisionIdleService.apply_idle_decisions_to_group_details(
            details,
            decision_map,
            decision_service=cls,
        )

    @classmethod
    async def _finalize_idle_decisions_for_order(
        cls,
        db: AsyncSession,
        decisions: list[PurchaseRequestDetailScrapDecision],
        operator_id: int | None,
    ) -> None:
        await PurchaseDecisionIdleService.finalize_idle_decisions_for_order(
            db,
            decisions,
            operator_id,
            decision_service=cls,
        )

    @classmethod
    async def create_purchase_order_from_group_services(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        operator_id: int,
        operator_name: str | None = None,
    ) -> PurchaseOrderBatchCreateResultModel:
        return await PurchaseDecisionOrderService.create_purchase_order_from_group_services(
            db,
            group_id=group_id,
            operator_id=operator_id,
            operator_name=operator_name,
            decision_service=cls,
        )
