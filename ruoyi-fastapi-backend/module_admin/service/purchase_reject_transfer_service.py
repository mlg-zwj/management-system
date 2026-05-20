from datetime import datetime
from types import SimpleNamespace

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from common.vo import PageModel

from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_reject_transfer_dao import PurchaseRejectTransferDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.vo.purchase_reject_transfer_vo import (
    PurchaseRejectTransferCandidateModel,
    PurchaseRejectTransferDetailModel,
    PurchaseRejectTransferConfirmModel,
    PurchaseRejectTransferTaskModel,
    PurchaseRejectTransferTaskPageQueryModel,
)
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.service.purchase_order_service import PurchaseOrderService


class PurchaseRejectTransferService:
    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _to_float(value) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    async def _rebuild_transfer_group_candidates(
        cls,
        db: AsyncSession,
        *,
        new_group_id: int,
        source_group,
        candidates: list,
        selected_supplier_id: int,
        operator_id: int | None,
    ) -> None:
        await PurchaseRequestSupplierCandidateDao.delete_group_candidates_by_split_group_id(db, new_group_id)
        request_id = int(getattr(source_group, 'request_id', 0) or 0)
        group_uid = getattr(source_group, 'group_uid', None)
        biz_type = getattr(source_group, 'biz_type', None)
        category_name = getattr(source_group, 'category_name', None)
        for item in candidates:
            partner_id = getattr(item, 'partner_id', None)
            if partner_id is None:
                continue
            partner_id = int(partner_id)
            await PurchaseRequestSupplierCandidateDao.add_group_candidate(
                db,
                {
                    'request_id': request_id,
                    'split_group_id': int(new_group_id),
                    'group_uid': group_uid,
                    'biz_type': biz_type,
                    'category_name': category_name,
                    'partner_id': partner_id,
                    'partner_name': getattr(item, 'partner_name', None),
                    'rank_no': getattr(item, 'rank_no', None),
                    'match_score': cls._to_float(getattr(item, 'match_score', 0)),
                    'price_score': cls._to_float(getattr(item, 'price_score', 0)),
                    'delivery_score': cls._to_float(getattr(item, 'delivery_score', 0)),
                    'quality_score': cls._to_float(getattr(item, 'quality_score', 0)),
                    'cooperation_score': cls._to_float(getattr(item, 'cooperation_score', 0)),
                    'total_score': cls._to_float(getattr(item, 'total_score', 0)),
                    'price': cls._to_float(getattr(item, 'price', 0)),
                    'status': 'selected' if partner_id == int(selected_supplier_id) else 'pending',
                    'source_type': getattr(item, 'source_type', None),
                    'match_rule_id': getattr(item, 'match_rule_id', None),
                    'match_reason': getattr(item, 'match_reason', None),
                    'site_priority_level': getattr(item, 'site_priority_level', None),
                    'site_priority_type': getattr(item, 'site_priority_type', None),
                    'ranking_reason': getattr(item, 'ranking_reason', None),
                    'metadata': getattr(item, 'metadata_json', None),
                    'created_by': operator_id,
                    'updated_by': operator_id,
                },
            )

    @staticmethod
    def _extract_task_id(task) -> int | None:
        if task is None:
            return None
        if isinstance(task, dict):
            value = task.get('id')
        else:
            value = getattr(task, 'id', None)
        if value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    async def _find_existing_transfer_group(
        cls,
        db: AsyncSession,
        *,
        source_group_id: int,
        source_order_id: int,
        supplier_id: int,
    ):
        groups = await PurchaseRequestSplitGroupDao.list_groups_by_source_group_id(db, source_group_id)
        for group in groups:
            if int(getattr(group, 'source_order_id', 0) or 0) != int(source_order_id):
                continue
            if int(getattr(group, 'supplier_id', 0) or 0) != int(supplier_id):
                continue
            return group
        return None

    @classmethod
    async def _find_existing_transfer_order(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        supplier_id: int,
        source_order_id: int,
        detail_snapshots: list[dict],
    ):
        expected_quantities = {
            int(item['request_detail_id']): cls._to_float(item['transfer_quantity'])
            for item in detail_snapshots
            if item.get('request_detail_id') is not None
        }
        if not expected_quantities:
            return None

        rows = await db.execute(
            select(PurchaseOrder.id, PurchaseOrder.order_no)
            .where(
                PurchaseOrder.request_id == int(request_id),
                PurchaseOrder.partner_id == int(supplier_id),
                PurchaseOrder.id != int(source_order_id),
                PurchaseOrder.is_deleted == 0,
            )
            .order_by(PurchaseOrder.id.desc())
        )
        for row in rows.mappings().all():
            order_id = int(row['id'])
            detail_rows = await db.execute(
                select(
                    PurchaseOrderDetail.request_detail_id,
                    PurchaseOrderDetail.quantity,
                ).where(PurchaseOrderDetail.order_id == order_id)
            )
            actual_quantities = {
                int(detail_row.request_detail_id): cls._to_float(detail_row.quantity)
                for detail_row in detail_rows.all()
                if detail_row.request_detail_id is not None
            }
            if actual_quantities.keys() != expected_quantities.keys():
                continue
            if any(
                abs(actual_quantities[request_detail_id] - expected_quantity) > 1e-6
                for request_detail_id, expected_quantity in expected_quantities.items()
            ):
                continue
            return SimpleNamespace(order_id=order_id, order_no=str(row['order_no']))
        return None

    @classmethod
    async def _sync_group_request_detail_supplier_confirmation(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_id: int,
        supplier_name: str | None,
        operator_id: int | None,
    ) -> None:
        now = datetime.now()
        group_details = await PurchaseRequestSplitGroupDao.list_group_details(db, group_id)
        for item in group_details:
            request_detail_id = getattr(item, 'request_detail_id', None)
            if request_detail_id is None:
                continue
            request_detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, int(request_detail_id))
            if request_detail is None:
                continue
            request_detail.supplier_id = int(supplier_id)
            request_detail.supplier_name = supplier_name
            request_detail.supplier_confirmed_flag = 1
            request_detail.updated_by = operator_id
            request_detail.updated_at = now
        await db.flush()

    @classmethod
    async def create_task_from_rejected_order(
        cls,
        db: AsyncSession,
        *,
        order_id: int,
        reject_reason: str | None,
        operator_id: int | None,
        operator_name: str | None,
    ):
        existing = await PurchaseRejectTransferDao.get_open_task_by_source_order(db, order_id)
        if existing:
            return existing

        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
        if not purchase_order:
            raise ValueError('采购订单不存在')

        source_group = await PurchaseRequestSplitGroupDao.get_group_by_order_id(db, order_id)
        order_details = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
        rejected_supplier_id = int(purchase_order.get('partner_id')) if purchase_order.get('partner_id') is not None else None
        candidates = []
        if source_group and rejected_supplier_id is not None:
            candidates = await PurchaseRejectTransferDao.list_next_candidates(db, int(source_group.id), rejected_supplier_id)
        recommended = candidates[0] if candidates else None
        status = 'pending_transfer' if recommended else 'manual_required'
        task = await PurchaseRejectTransferDao.add_task(
            db,
            {
                'source_group_id': int(source_group.id) if source_group else None,
                'source_group_no': getattr(source_group, 'group_no', None) if source_group else None,
                'source_order_id': int(order_id),
                'source_order_no': purchase_order.get('order_no'),
                'request_id': purchase_order.get('request_id'),
                'request_no': purchase_order.get('request_no'),
                'rejected_supplier_id': rejected_supplier_id,
                'rejected_supplier_name': purchase_order.get('partner_name'),
                'reject_reason': reject_reason,
                'status': status,
                'recommended_supplier_id': getattr(recommended, 'partner_id', None),
                'recommended_supplier_name': getattr(recommended, 'partner_name', None),
                'created_by': operator_id,
                'created_at': datetime.now(),
            },
        )
        for detail in order_details:
            await PurchaseRejectTransferDao.add_task_detail(
                db,
                {
                    'task_id': int(task.id),
                    'source_order_detail_id': int(detail.id),
                    'request_detail_id': getattr(detail, 'request_detail_id', None),
                    'material_no': getattr(detail, 'material_no', None),
                    'material_name': getattr(detail, 'material_name', None),
                    'specification': getattr(detail, 'specification', None),
                    'part_name': getattr(detail, 'part_name', None),
                    'transfer_quantity': float(getattr(detail, 'quantity', 0) or 0),
                    'unit_price': float(getattr(detail, 'unit_price', 0) or 0),
                    'total_price': float(getattr(detail, 'total_price', 0) or 0),
                },
            )
        return task

    @classmethod
    async def confirm_transfer_services(
        cls,
        db: AsyncSession,
        payload: PurchaseRejectTransferConfirmModel,
        *,
        operator_id: int | None,
        operator_name: str | None,
    ):
        task = await PurchaseRejectTransferDao.get_task_by_id(db, payload.task_id)
        if not task:
            raise ValueError('转单任务不存在')
        if task.status not in ('pending_transfer', 'manual_required'):
            raise ValueError('当前任务状态不允许转单')
        if int(payload.supplier_id) == int(task.rejected_supplier_id or 0):
            raise ValueError('不能选择被拒绝的供应商')
        if task.source_group_id is None:
            raise ValueError('来源拆单组不存在')

        source_group = await PurchaseRequestSplitGroupDao.get_group_by_id(db, int(task.source_group_id))
        if not source_group:
            raise ValueError('来源拆单组不存在')

        details = await PurchaseRejectTransferDao.list_task_details(db, int(task.id))
        candidates = await PurchaseRejectTransferDao.list_next_candidates(
            db,
            int(task.source_group_id),
            int(task.rejected_supplier_id or 0),
        )
        matched_candidate = next(
            (
                item
                for item in candidates
                if getattr(item, 'partner_id', None) is not None and int(item.partner_id) == int(payload.supplier_id)
            ),
            None,
        )
        if matched_candidate is None:
            raise ValueError('确认供应商必须来自原拆单组候选池')

        task_id = int(task.id)
        source_group_id = int(task.source_group_id)
        source_order_id = int(task.source_order_id)
        source_order_no = getattr(task, 'source_order_no', None)
        rejected_supplier_id = int(task.rejected_supplier_id) if task.rejected_supplier_id is not None else None
        rejected_supplier_name = getattr(task, 'rejected_supplier_name', None)
        reject_reason = getattr(task, 'reject_reason', None)
        supplier_id = int(payload.supplier_id)
        supplier_name = getattr(matched_candidate, 'partner_name', None)
        request_id = int(source_group.request_id)
        request_no = getattr(source_group, 'request_no', None)
        group_name = getattr(source_group, 'group_name', None)
        biz_type = getattr(source_group, 'biz_type', None)
        category_name = getattr(source_group, 'category_name', None)
        match_rule_ids = list(getattr(source_group, 'match_rule_ids', None) or [])
        mold_id = getattr(source_group, 'mold_id', None)
        mold_no = getattr(source_group, 'mold_no', None)
        receive_mode = getattr(source_group, 'receive_mode', None) or 'company_warehouse'
        pricing_mode = getattr(source_group, 'pricing_mode', None)
        detail_snapshots = [
            {
                'id': int(getattr(item, 'id', None)) if getattr(item, 'id', None) is not None else None,
                'request_detail_id': int(getattr(item, 'request_detail_id', None))
                if getattr(item, 'request_detail_id', None) is not None
                else None,
                'material_no': getattr(item, 'material_no', None),
                'material_name': getattr(item, 'material_name', None),
                'specification': getattr(item, 'specification', None),
                'part_name': getattr(item, 'part_name', None),
                'transfer_quantity': cls._to_float(getattr(item, 'transfer_quantity', 0)),
                'unit_price': cls._to_float(getattr(item, 'unit_price', 0)),
                'total_price': cls._to_float(getattr(item, 'total_price', 0)),
            }
            for item in details
        ]

        existing_group = await cls._find_existing_transfer_group(
            db,
            source_group_id=source_group_id,
            source_order_id=source_order_id,
            supplier_id=supplier_id,
        )
        existing_order = await cls._find_existing_transfer_order(
            db,
            request_id=request_id,
            supplier_id=supplier_id,
            source_order_id=source_order_id,
            detail_snapshots=detail_snapshots,
        )
        if existing_group and existing_order:
            new_group_id = int(existing_group.id)
            new_group_no = str(existing_group.group_no)
            created_order_details = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(
                db, int(existing_order.order_id)
            )
            created_order_detail_map = {
                int(item.request_detail_id): int(item.id)
                for item in created_order_details
                if getattr(item, 'request_detail_id', None) is not None and getattr(item, 'id', None) is not None
            }
            for item in detail_snapshots:
                if item['id'] is None or item['request_detail_id'] is None:
                    continue
                target_detail = await PurchaseRequestSplitGroupDao.get_group_detail_by_request_detail_id(
                    db, new_group_id, int(item['request_detail_id'])
                )
                await PurchaseRejectTransferDao.update_task_detail(
                    db,
                    item['id'],
                    {
                        'target_group_detail_id': int(target_detail.id) if target_detail is not None else None,
                        'target_order_detail_id': created_order_detail_map.get(int(item['request_detail_id'])),
                    },
                )
            await PurchaseRequestSplitGroupDao.mark_group_ordered(
                db,
                group_id=new_group_id,
                order_id=int(existing_order.order_id),
                order_no=existing_order.order_no,
                operator_id=operator_id,
            )
            await PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected(db, source_group_id, supplier_id)
            await PurchaseRejectTransferDao.update_task(
                db,
                task_id,
                {
                    'status': 'ordered',
                    'recommended_supplier_id': supplier_id,
                    'recommended_supplier_name': supplier_name,
                    'target_group_id': new_group_id,
                    'target_group_no': new_group_no,
                    'target_order_id': int(existing_order.order_id),
                    'target_order_no': existing_order.order_no,
                    'handled_by': operator_id,
                    'handled_by_name': operator_name,
                    'handled_at': datetime.now(),
                    'remark': payload.remark,
                },
            )
            await db.commit()
            return None

        group_payload = {
            'group_uid': None,
            'group_name': group_name,
            'biz_type': biz_type,
            'category_name': category_name,
            'match_rule_ids': match_rule_ids,
            'split_status': 'grouped',
            'supplier_id': supplier_id,
            'supplier_name': supplier_name,
            'mold_id': mold_id,
            'mold_no': mold_no,
            'receive_mode': receive_mode,
            'detail_count': len(detail_snapshots),
            'total_quantity': round(sum(item['transfer_quantity'] for item in detail_snapshots), 3),
            'total_amount': round(sum(item['total_price'] for item in detail_snapshots), 2),
            'request_nos': [request_no] if request_no else [],
            'details': [],
        }
        for item in detail_snapshots:
            group_payload['details'].append(
                {
                    'request_detail_id': int(item['request_detail_id']),
                    'remaining_quantity': item['transfer_quantity'],
                    'supplier_id': supplier_id,
                    'supplier_name': supplier_name,
                    'receive_mode': receive_mode,
                    'material_no': item['material_no'],
                    'material_name': item['material_name'],
                    'specification': item['specification'],
                    'part_name': item['part_name'],
                    'unit_price': item['unit_price'],
                    'total_price': item['total_price'],
                    'match_rule_id': None,
                }
            )

        created_group = await PurchaseRequestSplitGroupDao.create_group(
            db,
            request_id=request_id,
            group={
                **group_payload,
                'group_status': 'decision_confirmed',
                'delivery_date': payload.delivery_date,
                'pricing_mode': pricing_mode,
                'final_confirmed_price': group_payload['total_amount'],
                'pricing_remark': cls._clean_text(payload.remark),
                'source_group_id': source_group_id,
                'source_order_id': source_order_id,
                'source_order_no': source_order_no,
                'transfer_from_supplier_id': rejected_supplier_id,
                'transfer_from_supplier_name': rejected_supplier_name,
                'transfer_reason': reject_reason,
            },
            operator_id=operator_id,
        )
        if not created_group:
            raise ValueError('转单后未生成新的拆单组')

        new_group_id = int(created_group['id'])
        new_group_no = created_group['group_no']
        await db.flush()
        await cls._rebuild_transfer_group_candidates(
            db,
            new_group_id=new_group_id,
            source_group=source_group,
            candidates=candidates,
            selected_supplier_id=supplier_id,
            operator_id=operator_id,
        )
        await PurchaseRequestSplitGroupDao.update_group_detail_supplier_snapshot(
            db,
            group_id=new_group_id,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
        )
        await cls._sync_group_request_detail_supplier_confirmation(
            db,
            group_id=new_group_id,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            operator_id=operator_id,
        )
        for item in detail_snapshots:
            target_detail = await PurchaseRequestSplitGroupDao.get_group_detail_by_request_detail_id(
                db, new_group_id, int(item['request_detail_id'])
            )
            if target_detail is None or item['id'] is None:
                continue
            await PurchaseRejectTransferDao.update_task_detail(
                db,
                item['id'],
                {
                    'target_group_detail_id': int(target_detail.id),
                },
            )

        create_result = await PurchaseOrderService.create_purchase_orders_from_workbench_groups_services(
            db,
            [
                {
                    'supplier_id': supplier_id,
                    'supplier_name': supplier_name,
                    'mold_id': mold_id,
                    'mold_no': mold_no,
                    'receive_mode': receive_mode,
                    'receive_party_type': 'company',
                    'receive_party_id': None,
                    'receive_party_name': None,
                    'request_ids': [request_id],
                    'request_nos': [request_no] if request_no else [],
                    'request_expected_dates': [payload.delivery_date] if payload.delivery_date else [],
                    'detail_count': len(detail_snapshots),
                    'total_quantity': group_payload['total_quantity'],
                    'total_amount': group_payload['total_amount'],
                    'details': [
                        {
                            'request_detail_id': int(item['request_detail_id']),
                            'remaining_quantity': item['transfer_quantity'],
                            'unit_price': item['unit_price'],
                            'total_price': item['total_price'],
                        }
                        for item in detail_snapshots
                    ],
                }
            ],
            expected_date=payload.delivery_date,
            operator_id=operator_id,
            operator_name=operator_name,
            remark=cls._clean_text(payload.remark),
            exclude_order_ids=[source_order_id],
            commit=False,
        )
        first_order = create_result.orders[0] if getattr(create_result, 'orders', None) else None
        created_order_detail_map: dict[int, int] = {}
        if first_order and getattr(first_order, 'order_id', None) is not None:
            created_order_details = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(
                db, int(first_order.order_id)
            )
            created_order_detail_map = {
                int(item.request_detail_id): int(item.id)
                for item in created_order_details
                if getattr(item, 'request_detail_id', None) is not None and getattr(item, 'id', None) is not None
            }
            for item in detail_snapshots:
                if item['id'] is None or item['request_detail_id'] is None:
                    continue
                target_detail = await PurchaseRequestSplitGroupDao.get_group_detail_by_request_detail_id(
                    db, new_group_id, int(item['request_detail_id'])
                )
                await PurchaseRejectTransferDao.update_task_detail(
                    db,
                    item['id'],
                    {
                        'target_group_detail_id': int(target_detail.id) if target_detail is not None else None,
                        'target_order_detail_id': created_order_detail_map.get(int(item['request_detail_id'])),
                    },
                )
        await PurchaseRequestSplitGroupDao.mark_group_ordered(
            db,
            group_id=new_group_id,
            order_id=int(first_order.order_id) if first_order else None,
            order_no=getattr(first_order, 'order_no', None) if first_order else None,
            operator_id=operator_id,
        )
        await PurchaseRequestSupplierCandidateDao.mark_group_candidate_selected(db, source_group_id, supplier_id)
        await PurchaseRejectTransferDao.update_task(
            db,
            task_id,
            {
                'status': 'ordered',
                'recommended_supplier_id': supplier_id,
                'recommended_supplier_name': supplier_name,
                'target_group_id': new_group_id,
                'target_group_no': new_group_no,
                'target_order_id': int(first_order.order_id) if first_order else None,
                'target_order_no': getattr(first_order, 'order_no', None) if first_order else None,
                'handled_by': operator_id,
                'handled_by_name': operator_name,
                'handled_at': datetime.now(),
                'remark': payload.remark,
            },
        )
        await db.commit()
        return None

    @classmethod
    async def list_tasks_services(
        cls, db: AsyncSession, query_object: PurchaseRejectTransferTaskPageQueryModel, is_page: bool = False
    ):
        task_page_or_rows = await PurchaseRejectTransferDao.get_task_list(db, query_object, is_page=is_page)
        if is_page:
            rows = []
            for item in task_page_or_rows.rows:
                task_id = cls._extract_task_id(item)
                if task_id is None:
                    continue
                task_model = await cls.get_task_detail_services(db, task_id)
                if task_model is not None:
                    rows.append(task_model)
            return PageModel(
                rows=rows,
                pageNum=task_page_or_rows.page_num,
                pageSize=task_page_or_rows.page_size,
                total=task_page_or_rows.total,
                hasNext=task_page_or_rows.has_next,
            )
        rows = []
        for item in task_page_or_rows:
            task_id = cls._extract_task_id(item)
            if task_id is None:
                continue
            task_model = await cls.get_task_detail_services(db, task_id)
            if task_model is not None:
                rows.append(task_model)
        return rows

    @classmethod
    async def get_task_detail_services(cls, db: AsyncSession, task_id: int):
        task = await PurchaseRejectTransferDao.get_task_by_id(db, task_id)
        if not task:
            return None
        details = await PurchaseRejectTransferDao.list_task_details(db, task_id)
        candidates = []
        if getattr(task, 'source_group_id', None) is not None and getattr(task, 'rejected_supplier_id', None) is not None:
            raw_candidates = await PurchaseRejectTransferDao.list_next_candidates(
                db, int(task.source_group_id), int(task.rejected_supplier_id)
            )
            candidates = [
                PurchaseRejectTransferCandidateModel(
                    supplier_id=int(item.partner_id),
                    supplier_name=getattr(item, 'partner_name', None),
                    rank_no=getattr(item, 'rank_no', None),
                    price=cls._to_float(getattr(item, 'price', 0)),
                    match_reason=getattr(item, 'match_reason', None),
                )
                for item in raw_candidates
                if getattr(item, 'partner_id', None) is not None
            ]
        return PurchaseRejectTransferTaskModel(
            id=int(task.id),
            source_group_id=int(task.source_group_id) if getattr(task, 'source_group_id', None) is not None else None,
            source_order_id=int(task.source_order_id),
            source_order_no=getattr(task, 'source_order_no', None),
            request_id=int(task.request_id) if getattr(task, 'request_id', None) is not None else None,
            request_no=getattr(task, 'request_no', None),
            rejected_supplier_id=int(task.rejected_supplier_id) if getattr(task, 'rejected_supplier_id', None) is not None else None,
            rejected_supplier_name=getattr(task, 'rejected_supplier_name', None),
            reject_reason=getattr(task, 'reject_reason', None),
            status=getattr(task, 'status', 'pending_transfer'),
            recommended_supplier_id=int(task.recommended_supplier_id) if getattr(task, 'recommended_supplier_id', None) is not None else None,
            recommended_supplier_name=getattr(task, 'recommended_supplier_name', None),
            target_order_id=int(task.target_order_id) if getattr(task, 'target_order_id', None) is not None else None,
            target_order_no=getattr(task, 'target_order_no', None),
            created_at=getattr(task, 'created_at', None),
            details=[
                PurchaseRejectTransferDetailModel(
                    id=int(item.id) if getattr(item, 'id', None) is not None else None,
                    source_order_detail_id=int(item.source_order_detail_id),
                    request_detail_id=int(item.request_detail_id) if getattr(item, 'request_detail_id', None) is not None else None,
                    material_no=getattr(item, 'material_no', None),
                    material_name=getattr(item, 'material_name', None),
                    specification=getattr(item, 'specification', None),
                    part_name=getattr(item, 'part_name', None),
                    transfer_quantity=cls._to_float(getattr(item, 'transfer_quantity', 0)),
                )
                for item in details
            ],
            candidates=candidates,
        )
