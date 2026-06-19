import sys

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.vo.purchase_decision_vo import (
    PurchaseDecisionSplitSubmitResultModel,
    PurchaseDecisionSubmitGroupModel,
)
from module_admin.entity.vo.purchase_workbench_vo import PurchaseWorkbenchGroupAssignmentModel
from module_admin.service.purchase_group_supplier_candidate_service import PurchaseGroupSupplierCandidateService
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseSplitWorkbenchSubmitService:
    """待拆单确认提交、收货点校验和供应商候选落库。"""

    @staticmethod
    def _workbench_service(workbench_service=None):
        if workbench_service is not None:
            return workbench_service
        from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService

        return PurchaseWorkbenchService

    @staticmethod
    def _facade_module_attr(workbench_service, name: str, fallback):
        if workbench_service is None:
            return fallback
        module_name = getattr(workbench_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    async def _persist_group_supplier_candidates(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        groups: list[dict],
        persisted_groups: list,
        operator_id: int | None,
        workbench_service=None,
    ) -> dict[int, list[dict]]:
        supplier_candidate_dao = cls._facade_module_attr(
            workbench_service,
            'PurchaseRequestSupplierCandidateDao',
            PurchaseRequestSupplierCandidateDao,
        )
        group_supplier_candidate_service = cls._facade_module_attr(
            workbench_service,
            'PurchaseGroupSupplierCandidateService',
            PurchaseGroupSupplierCandidateService,
        )
        candidate_payloads_by_group_id: dict[int, list[dict]] = {}
        if not groups or not persisted_groups:
            return candidate_payloads_by_group_id
        if not hasattr(db, 'execute'):
            return candidate_payloads_by_group_id
        for group, persisted_group in zip(groups, persisted_groups):
            group_id = int(persisted_group['id']) if isinstance(persisted_group, dict) else int(persisted_group.id)
            request_id = (
                group.get('request_id')
                or (group.get('request_ids') or [None])[0]
                or (persisted_group.get('request_id') if isinstance(persisted_group, dict) else getattr(persisted_group, 'request_id', None))
            )
            group_for_builder = {**group, 'id': group_id, 'request_id': request_id}
            await supplier_candidate_dao.delete_group_candidates_by_split_group_id(db, group_id)
            payloads = await group_supplier_candidate_service.build_payloads(
                db,
                group=group_for_builder,
                details=group.get('details', []),
                operator_id=operator_id,
            )
            candidate_payloads_by_group_id[group_id] = payloads
            for payload in payloads:
                await supplier_candidate_dao.add_group_candidate(db, payload)
        return candidate_payloads_by_group_id

    @classmethod
    def _find_group_by_key(cls, groups: list[dict], target_group_key: str, *, workbench_service=None) -> dict | None:
        service = cls._workbench_service(workbench_service)
        for group in groups:
            group_key = group.get('group_key') or service._build_group_key(
                supplier_id=None,
                mold_id=service._optional_int(group.get('mold_id')),
                receive_mode=str(group.get('receive_mode') or 'company_warehouse'),
                biz_type=group.get('biz_type'),
                category_name=group.get('category_name'),
                mold_no=group.get('mold_no'),
            )
            if group_key == target_group_key:
                return group
        return None

    @classmethod
    def _apply_group_assignments(
        cls,
        groups: list[dict],
        assignments: list[PurchaseWorkbenchGroupAssignmentModel] | list[dict],
        *,
        workbench_service=None,
    ) -> list[dict]:
        service = cls._workbench_service(workbench_service)
        if not assignments:
            return [
                {
                    **group,
                    'delivery_date': (
                        sorted(item for item in (group.get('request_expected_dates') or []) if item is not None)[0]
                        if any(item is not None for item in (group.get('request_expected_dates') or []))
                        else group.get('delivery_date')
                    ),
                }
                for group in groups
            ]
        normalized_groups = [
            {
                **group,
                'details': [dict(item) for item in group.get('details', [])],
            }
            for group in groups
        ]
        detail_lookup: dict[int, tuple[dict, dict]] = {}
        for group in normalized_groups:
            for detail in group.get('details', []):
                request_detail_id = detail.get('request_detail_id')
                if request_detail_id is not None:
                    detail_lookup[int(request_detail_id)] = (group, detail)

        for raw_assignment in assignments:
            assignment = (
                raw_assignment
                if isinstance(raw_assignment, PurchaseWorkbenchGroupAssignmentModel)
                else PurchaseWorkbenchGroupAssignmentModel(**raw_assignment)
            )
            request_detail_id = int(assignment.requestDetailId)
            current_group_detail = detail_lookup.get(request_detail_id)
            if not current_group_detail:
                raise ValueError(f'待拆明细不存在: {request_detail_id}')
            target_group = service._find_group_by_key(normalized_groups, assignment.targetGroupKey)
            if not target_group:
                raise ValueError(f'目标分组不存在: {assignment.targetGroupKey}')
            source_group, detail = current_group_detail
            if (
                service._is_hardware_biz_type(detail.get('biz_type'))
                and source_group.get('price_status') != target_group.get('price_status')
            ):
                raise ValueError('五金有价格和无价格明细不能合并到同一拆单组')
            if source_group is target_group:
                if assignment.receiveSiteId is not None:
                    target_group['receive_site_id'] = int(assignment.receiveSiteId)
                    target_group['receive_site_name'] = assignment.receiveSiteName
                    target_group['receive_site_type'] = assignment.receiveSiteType
                    target_group['receive_address_snapshot'] = assignment.receiveAddressSnapshot
                continue
            source_group['details'] = [item for item in source_group.get('details', []) if int(item.get('request_detail_id') or 0) != request_detail_id]
            target_group.setdefault('details', []).append(detail)
            detail['supplier_id'] = target_group['supplier_id']
            detail['supplier_name'] = target_group.get('supplier_name')
            detail['mold_id'] = target_group['mold_id']
            detail['mold_no'] = target_group.get('mold_no')
            detail['receive_mode'] = target_group.get('receive_mode') or 'company_warehouse'
            if assignment.receiveSiteId is not None:
                target_group['receive_site_id'] = int(assignment.receiveSiteId)
                target_group['receive_site_name'] = assignment.receiveSiteName
                target_group['receive_site_type'] = assignment.receiveSiteType
                target_group['receive_address_snapshot'] = assignment.receiveAddressSnapshot
            detail_lookup[request_detail_id] = (target_group, detail)

        recalculated_groups: list[dict] = []
        for group in normalized_groups:
            details = sorted(
                group.get('details', []),
                key=lambda item: (item.get('request_no') or '', int(item.get('request_detail_id') or 0)),
            )
            if not details:
                continue
            request_ids = sorted({int(item['request_id']) for item in details if item.get('request_id') is not None})
            request_nos = sorted({str(item['request_no']) for item in details if item.get('request_no')})
            request_expected_dates = sorted(
                {item['request_expected_date'] for item in details if item.get('request_expected_date') is not None}
            )
            total_amount = round(sum(float(item.get('total_price') or 0) for item in details), 2)
            recalculated_group = {
                **group,
                'details': details,
                'request_ids': request_ids,
                'request_nos': request_nos,
                'request_expected_dates': request_expected_dates,
                'delivery_date': request_expected_dates[0] if request_expected_dates else group.get('delivery_date'),
                'detail_count': len(details),
                'total_quantity': round(sum(float(item.get('remaining_quantity') or 0) for item in details), 3),
                'total_amount': total_amount,
            }
            if recalculated_group.get('price_status') == 'priced' and service._is_hardware_biz_type(recalculated_group.get('biz_type')):
                recalculated_group['suggested_price'] = total_amount
                recalculated_group['final_confirmed_price'] = None
                recalculated_group['pricing_mode'] = 'hardware_price'
                recalculated_group['pricing_remark'] = 'Hardware price matched during split; pending manual supplier decision'
                recalculated_group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
                recalculated_group['split_status'] = 'pending_supplier_decision'
                recalculated_group['abnormal_flag'] = False
                recalculated_group['abnormal_reason'] = None
                recalculated_group['abnormal_note'] = None
            elif recalculated_group.get('price_status') == 'unpriced' and service._is_hardware_biz_type(recalculated_group.get('biz_type')):
                recalculated_group['total_amount'] = 0.0
                recalculated_group['group_status'] = PurchaseStatusRegistry.GROUP_STATUS_PENDING_PRICING_CONFIRM
            else:
                recalculated_group['total_amount'] = 0.0
            recalculated_groups.append(recalculated_group)
        return recalculated_groups

    @classmethod
    def _validate_split_groups_have_receive_sites(cls, groups: list[dict], *, workbench_service=None) -> None:
        service = cls._workbench_service(workbench_service)
        if not groups:
            raise ValueError('请先为所有拆单分组选择收货点')
        missing_groups = [
            group
            for group in groups
            if group.get('details') and service._optional_int(group.get('receive_site_id')) is None
        ]
        if missing_groups:
            raise ValueError('请先为所有拆单分组选择收货点')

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
        workbench_service=None,
    ) -> PurchaseDecisionSplitSubmitResultModel:
        service = cls._workbench_service(workbench_service)
        split_group_dao = cls._facade_module_attr(workbench_service, 'PurchaseRequestSplitGroupDao', PurchaseRequestSplitGroupDao)
        detail_rows = await service._load_request_detail_rows(db, include_all_statuses=True)
        scoped_rows = [row for row in detail_rows if int(row.get('request_id') or 0) == int(request_id)]
        if scoped_rows and not any(service._is_request_split_allowed(row) for row in scoped_rows):
            raise ValueError('采购申请审批通过后才能进入拆单分组')
        scoped_rows = service._filter_split_allowed_rows(scoped_rows)
        ordered_quantity_map = await service._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in scoped_rows if row.get('detail_id') is not None],
        )
        request_rows = service._decorate_request_rows(scoped_rows, ordered_quantity_map)
        ready_rows = [
            row
            for row in request_rows
            if service._is_split_candidate(row)
        ]
        ready_rows = await service._filter_ungrouped_rows(db, ready_rows)
        ready_rows = await service._decorate_rule_match_snapshots(db, ready_rows)
        ready_rows = await service._enrich_hardware_rows_with_split_pricing(db, ready_rows)
        if not ready_rows:
            raise ValueError('当前申请没有可拆单明细')
        candidates = service._build_split_candidates_from_workbench_rows(ready_rows)
        groups = service._build_workbench_split_groups(candidates)
        final_groups = service._apply_group_assignments(groups, assignments or [])
        service._validate_split_groups_have_receive_sites(final_groups)
        persisted_groups = []
        for group in final_groups:
            persisted_groups.append(
                await split_group_dao.create_group(
                    db,
                    request_id=request_id,
                    group=group,
                    operator_id=operator_id,
                )
            )
        candidate_payloads_by_group_id = await service._persist_group_supplier_candidates(
            db,
            request_id=request_id,
            groups=final_groups,
            persisted_groups=persisted_groups,
            operator_id=operator_id,
        )
        if not isinstance(candidate_payloads_by_group_id, dict):
            candidate_payloads_by_group_id = {}
        await db.commit()
        auto_route_results = []
        if auto_route:
            # Agent 会在后续流程中路由/派单；ERP 页面默认仍保持一键拆单自动路由。
            auto_route_results = await service._auto_route_confirmed_split_groups(
                db,
                groups=final_groups,
                persisted_groups=persisted_groups,
                candidate_payloads_by_group_id=candidate_payloads_by_group_id or {},
                operator_id=operator_id,
                operator_name=operator_name,
            )
        return PurchaseDecisionSplitSubmitResultModel(
            request_id=int(request_id),
            group_count=len(persisted_groups),
            groups=[
                PurchaseDecisionSubmitGroupModel(
                    group_id=int(item['id']) if isinstance(item, dict) else int(item.id),
                    group_no=str(item['group_no']) if isinstance(item, dict) else str(item.group_no),
                )
                for item in persisted_groups
            ],
            auto_route_results=auto_route_results,
        )
