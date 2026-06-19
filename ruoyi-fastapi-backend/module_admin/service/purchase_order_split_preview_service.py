from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.purchase_order_vo import (
    PurchaseOrderSplitDetailPreviewModel,
    PurchaseOrderSplitGroupPreviewModel,
    PurchaseOrderSplitPreviewResultModel,
    PurchaseOrderSplitRequestModel,
)


class PurchaseOrderSplitPreviewService:
    """Candidate collection and preview grouping before purchase order creation."""

    @staticmethod
    def _normalize_split_receive_mode(receive_mode: str | None) -> str:
        normalized = (receive_mode or 'company_warehouse').strip()
        if normalized not in ('company_warehouse', 'direct_to_outsource'):
            raise ValueError('采购订单收货方式不正确，仅支持 company_warehouse 或 direct_to_outsource')
        return normalized

    @staticmethod
    def _normalize_positive_ids(values: list[int] | None) -> list[int]:
        normalized: list[int] = []
        seen: set[int] = set()
        for value in values or []:
            try:
                num = int(value)
            except (TypeError, ValueError):
                continue
            if num <= 0 or num in seen:
                continue
            seen.add(num)
            normalized.append(num)
        return normalized

    @classmethod
    async def _collect_split_candidates(
        cls,
        db: AsyncSession,
        split_request: PurchaseOrderSplitRequestModel,
        *,
        order_service=None,
    ) -> list[dict[str, Any]]:
        service = order_service or cls
        request_ids = service._normalize_positive_ids(split_request.request_ids)
        request_detail_ids = service._normalize_positive_ids(split_request.request_detail_ids)
        receive_mode = service._normalize_split_receive_mode(split_request.receive_mode)
        if not request_ids and not request_detail_ids:
            raise ValueError('请至少传入 request_ids 或 request_detail_ids')

        request_map: dict[int, PurchaseRequest] = {}
        detail_map: dict[int, PurchaseRequestDetail] = {}

        for request_id in request_ids:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                raise ValueError(f'采购申请不存在: {request_id}')
            if int(purchase_request.status or 0) not in (1, 2):
                raise ValueError(f'采购申请 {purchase_request.request_no} 状态不允许下单，仅支持已审批或采购中')
            request_map[request_id] = purchase_request
            detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
            for detail in detail_list:
                if detail.id is None:
                    continue
                detail_map[int(detail.id)] = detail

        if request_detail_ids:
            details_by_id = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, request_detail_ids)
            found_ids = {int(detail.id) for detail in details_by_id if detail.id is not None}
            missing_ids = [detail_id for detail_id in request_detail_ids if detail_id not in found_ids]
            if missing_ids:
                raise ValueError(f'采购申请明细不存在: {",".join(str(item) for item in missing_ids)}')
            for detail in details_by_id:
                if detail.id is None:
                    continue
                detail_map[int(detail.id)] = detail

        if not detail_map:
            raise ValueError('所选采购申请没有可处理的明细')

        for detail in detail_map.values():
            if detail.request_id is None:
                raise ValueError(f'采购申请明细缺少 request_id: {detail.id}')
            request_id = int(detail.request_id)
            if request_id in request_map:
                continue
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                raise ValueError(f'采购申请不存在: {request_id}')
            if int(purchase_request.status or 0) not in (1, 2):
                raise ValueError(f'采购申请 {purchase_request.request_no} 状态不允许下单，仅支持已审批或采购中')
            request_map[request_id] = purchase_request

        all_detail_ids = list(detail_map.keys())
        ordered_rows = await db.execute(
            select(
                PurchaseOrderDetail.request_detail_id,
                func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
            )
            .where(PurchaseOrderDetail.request_detail_id.in_(all_detail_ids))
            .group_by(PurchaseOrderDetail.request_detail_id)
        )
        ordered_map = {int(row[0]): float(row[1] or 0) for row in ordered_rows.all() if row[0] is not None}

        candidates: list[dict[str, Any]] = []
        unconfirmed_supplier_ids: list[int] = []
        missing_mold_ids: list[int] = []
        for detail_id in sorted(all_detail_ids):
            detail = detail_map[detail_id]
            request_id = int(detail.request_id)
            purchase_request = request_map[request_id]
            request_qty = float(detail.quantity or 0)
            ordered_qty = float(ordered_map.get(detail_id, 0))
            remaining_qty = max(request_qty - ordered_qty, 0)
            if remaining_qty <= 1e-6:
                continue
            if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) != 1 or getattr(detail, 'supplier_id', None) is None:
                unconfirmed_supplier_ids.append(detail_id)
                continue
            if getattr(detail, 'mold_id', None) is None:
                missing_mold_ids.append(detail_id)
                continue

            unit_price = float(detail.unit_price) if detail.unit_price is not None else None
            candidates.append(
                {
                    'request_detail_id': detail_id,
                    'request_id': request_id,
                    'request_no': purchase_request.request_no,
                    'request_expected_date': purchase_request.expected_date,
                    'supplier_id': int(detail.supplier_id),
                    'supplier_name': detail.supplier_name,
                    'mold_id': int(detail.mold_id),
                    'mold_no': detail.mold_no,
                    'receive_mode': receive_mode,
                    'receive_party_type': split_request.receive_party_type,
                    'receive_party_id': split_request.receive_party_id,
                    'receive_party_name': split_request.receive_party_name,
                    'material_id': detail.material_id,
                    'material_no': detail.material_no,
                    'material_name': detail.material_name,
                    'specification': detail.specification,
                    'unit': detail.unit,
                    'part_id': detail.part_id,
                    'part_name': detail.part_name,
                    'quantity': request_qty,
                    'ordered_quantity': ordered_qty,
                    'remaining_quantity': round(remaining_qty, 3),
                    'unit_price': unit_price,
                    'total_price': round(remaining_qty * (unit_price or 0), 2),
                }
            )

        if unconfirmed_supplier_ids:
            raise ValueError(
                f'以下采购申请明细尚未确认最终供应商: {",".join(str(item) for item in sorted(unconfirmed_supplier_ids))}'
            )
        if missing_mold_ids:
            raise ValueError(
                f'以下采购申请明细未维护模具: {",".join(str(item) for item in sorted(missing_mold_ids))}'
            )
        if not candidates:
            raise ValueError('所选采购申请明细没有剩余可下单数量')

        return candidates

    @staticmethod
    def _build_split_groups(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        grouped: dict[tuple[int, int, str], dict[str, Any]] = {}
        for item in candidates:
            key = (
                int(item['supplier_id']),
                int(item['mold_id']),
                str(item.get('receive_mode') or 'company_warehouse'),
            )
            group = grouped.get(key)
            if not group:
                group = {
                    'supplier_id': int(item['supplier_id']),
                    'supplier_name': item.get('supplier_name'),
                    'mold_id': int(item['mold_id']),
                    'mold_no': item.get('mold_no'),
                    'receive_mode': item.get('receive_mode') or 'company_warehouse',
                    'receive_party_type': item.get('receive_party_type'),
                    'receive_party_id': item.get('receive_party_id'),
                    'receive_party_name': item.get('receive_party_name'),
                    'request_ids': set(),
                    'request_nos': set(),
                    'request_expected_dates': set(),
                    'detail_count': 0,
                    'total_quantity': 0.0,
                    'total_amount': 0.0,
                    'details': [],
                }
                grouped[key] = group

            request_id = item.get('request_id')
            request_no = item.get('request_no')
            request_expected_date = item.get('request_expected_date')
            if request_id is not None:
                group['request_ids'].add(int(request_id))
            if request_no:
                group['request_nos'].add(str(request_no))
            if request_expected_date is not None:
                group['request_expected_dates'].add(request_expected_date)

            group['detail_count'] += 1
            group['total_quantity'] += float(item.get('remaining_quantity') or 0)
            group['total_amount'] += float(item.get('total_price') or 0)
            group['details'].append(item)

        result: list[dict[str, Any]] = []
        for group in grouped.values():
            group['request_ids'] = sorted(group['request_ids'])
            group['request_nos'] = sorted(group['request_nos'])
            group['request_expected_dates'] = sorted(group['request_expected_dates'])
            group['total_quantity'] = round(group['total_quantity'], 3)
            group['total_amount'] = round(group['total_amount'], 2)
            group['details'] = sorted(
                group['details'],
                key=lambda item: (item.get('request_no') or '', int(item.get('request_detail_id') or 0)),
            )
            result.append(group)

        result.sort(
            key=lambda item: (
                item.get('supplier_name') or '',
                item.get('mold_no') or '',
                item.get('receive_mode') or '',
                int(item.get('supplier_id') or 0),
                int(item.get('mold_id') or 0),
            )
        )
        return result

    @staticmethod
    def _normalize_split_mode(split_mode: str | None) -> str:
        normalized = (split_mode or 'auto_split').strip()
        if normalized not in ('auto_split', 'no_split'):
            raise ValueError('采购订单生成方式不正确，仅支持 auto_split 或 no_split')
        return normalized

    @classmethod
    def _build_no_split_group(
        cls, candidates: list[dict[str, Any]], *, order_service=None
    ) -> list[dict[str, Any]]:
        supplier_ids = {int(item['supplier_id']) for item in candidates if item.get('supplier_id') is not None}
        mold_ids = {int(item['mold_id']) for item in candidates if item.get('mold_id') is not None}
        receive_modes = {str(item.get('receive_mode') or 'company_warehouse') for item in candidates}
        if len(supplier_ids) != 1:
            raise ValueError('不拆单模式要求所有采购明细属于同一个供应商，请改用自动拆单')
        if len(mold_ids) != 1:
            raise ValueError('不拆单模式要求所有采购明细属于同一个模具，请改用自动拆单')
        if len(receive_modes) != 1:
            raise ValueError('不拆单模式要求所有采购明细的收货方式一致，请改用自动拆单')
        service = order_service or cls
        return service._build_split_groups(candidates)

    @classmethod
    def _build_purchase_order_groups(
        cls,
        candidates: list[dict[str, Any]],
        split_request: PurchaseOrderSplitRequestModel,
        *,
        order_service=None,
    ) -> list[dict[str, Any]]:
        service = order_service or cls
        split_mode = service._normalize_split_mode(split_request.split_mode)
        if split_mode == 'no_split':
            return service._build_no_split_group(candidates)
        return service._build_split_groups(candidates)

    @classmethod
    async def preview_split_purchase_orders_services(
        cls,
        db: AsyncSession,
        split_request: PurchaseOrderSplitRequestModel,
        *,
        order_service=None,
    ) -> PurchaseOrderSplitPreviewResultModel:
        service = order_service or cls
        candidates = await service._collect_split_candidates(db, split_request)
        groups = service._build_purchase_order_groups(candidates, split_request)
        group_models: list[PurchaseOrderSplitGroupPreviewModel] = []
        for group in groups:
            detail_models = [PurchaseOrderSplitDetailPreviewModel(**item) for item in group['details']]
            group_models.append(
                PurchaseOrderSplitGroupPreviewModel(
                    supplier_id=group['supplier_id'],
                    supplier_name=group.get('supplier_name'),
                    mold_id=group['mold_id'],
                    mold_no=group.get('mold_no'),
                    receive_mode=group.get('receive_mode'),
                    receive_party_type=group.get('receive_party_type'),
                    receive_party_id=group.get('receive_party_id'),
                    receive_party_name=group.get('receive_party_name'),
                    request_ids=group['request_ids'],
                    request_nos=group['request_nos'],
                    detail_count=group['detail_count'],
                    total_quantity=group['total_quantity'],
                    total_amount=group['total_amount'],
                    details=detail_models,
                )
            )

        total_detail_count = sum(group.detail_count for group in group_models)
        total_quantity = round(sum(float(group.total_quantity or 0) for group in group_models), 3)
        total_amount = round(sum(float(group.total_amount or 0) for group in group_models), 2)
        return PurchaseOrderSplitPreviewResultModel(
            group_count=len(group_models),
            total_detail_count=total_detail_count,
            total_quantity=total_quantity,
            total_amount=total_amount,
            groups=group_models,
        )
