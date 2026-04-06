import json
from datetime import date, datetime
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.contract_dao import ContractDao
from module_admin.dao.design_change_dao import DesignChangeDao
from module_admin.dao.design_change_item_dao import DesignChangeItemDao
from module_admin.entity.do.bom_do import Bom
from module_admin.entity.do.design_change_do import DesignChange
from module_admin.entity.do.design_change_item_do import DesignChangeItem
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.production_schedule_do import ProductionScheduleDetail
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.repair_order_do import RepairOrder
from module_admin.entity.do.trial_mold_do import Delivery, TrialMold
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.contract_vo import ContractChangeModel
from module_admin.entity.vo.design_change_vo import (
    DeleteDesignChangeModel,
    DesignChangeConfirmModel,
    DesignChangeModel,
    DesignChangePageQueryModel,
    DesignChangeReviewModel,
)
from module_admin.service.message_center_service import MessageCenterService


class DesignChangeService:
    """
    设计变更管理模块服务层
    """

    @classmethod
    async def get_design_change_list_services(
        cls, db: AsyncSession, query_object: DesignChangePageQueryModel, is_page: bool = False
    ) -> PageModel | list[DesignChangeModel]:
        """
        获取设计变更申请列表信息
        """
        design_change_list_result = await DesignChangeDao.get_design_change_list(db, query_object, is_page)
        return design_change_list_result

    @classmethod
    async def add_design_change_services(cls, db: AsyncSession, design_change: DesignChangeModel) -> None:
        """
        新增设计变更申请信息
        """
        if not (design_change.change_no or '').strip():
            design_change.change_no = await cls.generate_change_no(db)
        await cls._ensure_change_no_unique(db, design_change.change_no)
        try:
            await DesignChangeDao.add_design_change_dao(db, design_change)
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            cls._raise_if_change_no_conflict(exc, design_change.change_no)
            raise

    @classmethod
    async def generate_change_no(cls, db: AsyncSession) -> str:
        date_str = datetime.now().strftime('%Y%m%d')
        seq = await DesignChangeDao.get_max_change_no(db, date_str)
        return f'EC{date_str}{str(seq + 1).zfill(4)}'

    @classmethod
    async def edit_design_change_services(cls, db: AsyncSession, design_change: DesignChangeModel) -> None:
        """
        编辑设计变更申请信息
        """
        await cls._ensure_change_no_unique(db, design_change.change_no, exclude_id=design_change.id)
        design_change_dict = design_change.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        try:
            await DesignChangeDao.edit_design_change_dao(db, design_change_dict)
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            cls._raise_if_change_no_conflict(exc, design_change.change_no)
            raise

    @classmethod
    async def delete_design_change_services(cls, db: AsyncSession, delete_design_change: DeleteDesignChangeModel) -> None:
        """
        删除设计变更申请信息
        """
        design_change_id_list = delete_design_change.ids.split(',') if delete_design_change.ids else []
        if design_change_id_list:
            await DesignChangeDao.delete_design_change_dao(
                db, [int(design_change_id) for design_change_id in design_change_id_list]
            )
            await db.commit()

    @classmethod
    async def get_design_change_detail_services(cls, db: AsyncSession, design_change_id: int) -> DesignChange | None:
        """
        获取设计变更申请详细信息
        """
        design_change = await DesignChangeDao.get_design_change_by_id(db, design_change_id)
        return design_change

    @classmethod
    async def _ensure_change_no_unique(
        cls, db: AsyncSession, change_no: str | None, exclude_id: int | None = None
    ) -> None:
        normalized_change_no = (change_no or '').strip()
        if not normalized_change_no:
            return
        existed = await DesignChangeDao.get_design_change_by_change_no(db, normalized_change_no)
        if existed and int(existed.id) != int(exclude_id or 0):
            raise ServiceException(message=f'设变单号[{normalized_change_no}]已存在，请更换后再保存')

    @classmethod
    def _raise_if_change_no_conflict(cls, exc: IntegrityError, change_no: str | None) -> None:
        error_text = str(getattr(exc, 'orig', exc))
        if 'design_change_change_no_key' in error_text:
            normalized_change_no = (change_no or '').strip()
            raise ServiceException(message=f'设变单号[{normalized_change_no}]已存在，请更换后再保存') from exc

    @classmethod
    async def submit_design_change_services(cls, db: AsyncSession, design_change_id: int, operator_name: str) -> None:
        """
        提交设计变更申请（状态从草稿变为待评审）
        """
        design_change = await DesignChangeDao.get_design_change_by_id(db, design_change_id)
        if not design_change:
            return
        await DesignChangeDao.update_design_change_status(db, design_change_id, 2)
        change_no = getattr(design_change, 'change_no', None) or f'ID{design_change_id}'
        trace_operator = operator_name or getattr(design_change, 'applicant_name', None) or '系统'
        await MessageCenterService.create_business_trace(
            db,
            title=f'设变提交评审-{change_no}',
            content=f'{trace_operator} 提交了设变申请 {change_no} 进行评审，当前状态为待评审。',
            module_name='设变申请',
            business_type='design_change',
            business_id=int(design_change_id),
            business_no=change_no,
            operator_name=trace_operator,
            operation_type='submit_review',
            operation_type_label='提交评审',
            operation_status='pending',
            operation_status_label='待评审',
            message_type='approval',
        )
        await db.commit()

    @classmethod
    async def review_design_change_services(
        cls, db: AsyncSession, review: DesignChangeReviewModel, reviewer_id: int, reviewer_name: str
    ) -> None:
        """
        评审设计变更申请
        """
        design_change = await DesignChangeDao.get_design_change_by_id(db, review.id)
        if not design_change:
            return
        change_no = getattr(design_change, 'change_no', None) or f'ID{review.id}'
        trace_operator = reviewer_name or str(reviewer_id)
        if review.review_result == 1:
            await DesignChangeDao.update_design_change_status(
                db,
                review.id,
                3,
                reviewer_id=reviewer_id,
                review_date=date.today(),
                review_comment=review.review_comment,
            )
            await MessageCenterService.create_business_trace(
                db,
                title=f'设变评审通过-{change_no}',
                content=f'{trace_operator} 评审通过了设变申请 {change_no}，当前状态为待确认。',
                module_name='设变申请',
                business_type='design_change',
                business_id=int(review.id),
                business_no=change_no,
                operator_name=trace_operator,
                operation_type='review_pass',
                operation_type_label='评审通过',
                operation_status='pending',
                operation_status_label='待确认',
                message_type='approval',
            )
        else:
            await DesignChangeDao.update_design_change_status(
                db,
                review.id,
                6,
                reviewer_id=reviewer_id,
                review_date=date.today(),
                review_comment=review.review_comment,
            )
            await MessageCenterService.create_business_trace(
                db,
                title=f'设变评审驳回-{change_no}',
                content=f'{trace_operator} 驳回了设变申请 {change_no}。',
                module_name='设变申请',
                business_type='design_change',
                business_id=int(review.id),
                business_no=change_no,
                operator_name=trace_operator,
                operation_type='review_reject',
                operation_type_label='评审驳回',
                operation_status='rejected',
                operation_status_label='已取消',
                message_type='approval',
            )
        await db.commit()

    @classmethod
    async def confirm_design_change_services(
        cls, db: AsyncSession, confirm: DesignChangeConfirmModel, confirmer_id: int, confirmer_name: str
    ) -> None:
        """
        确认设计变更申请
        """
        design_change = await DesignChangeDao.get_design_change_by_id(db, confirm.id)
        if not design_change:
            return
        change_no = getattr(design_change, 'change_no', None) or f'ID{confirm.id}'
        trace_operator = confirmer_name or str(confirmer_id)
        if confirm.confirm_result == 1:
            extra_fields = {
                'confirmer_id': confirmer_id,
                'confirm_date': date.today(),
            }
            if design_change.contract_id and not getattr(design_change, 'generated_contract_change_id', None):
                contract_change = await ContractDao.add_contract_change_dao(
                    db,
                    ContractChangeModel(
                        contract_id=design_change.contract_id,
                        change_type=2,
                        change_reason=f'{design_change.change_name or "设计变更"}：{design_change.reason or ""}'.strip('：'),
                        change_amount=design_change.estimated_cost,
                        change_date=datetime.now(),
                        created_by=confirmer_id,
                        created_by_name=confirmer_name,
                        created_at=datetime.now(),
                    ),
                )
                extra_fields['generated_contract_change_id'] = contract_change.id

            impact_result = await cls.analyze_impact_services(db, change_id=int(confirm.id))
            extra_fields['impact_analysis'] = cls._build_impact_snapshot_text(impact_result)
            await DesignChangeDao.update_design_change_status(db, confirm.id, 4, **extra_fields)
            await cls._mark_impacted_work_orders(
                db,
                change_id=int(confirm.id),
                change_no=design_change.change_no,
                work_order_ids=[int(item['id']) for item in impact_result.get('affected_work_orders', []) if item.get('id')],
            )
            await cls._mark_impacted_related_objects(
                db,
                change_id=int(confirm.id),
                change_no=design_change.change_no,
                impact_result=impact_result,
            )
            await MessageCenterService.create_business_trace(
                db,
                title=f'设变确认执行-{change_no}',
                content=f'{trace_operator} 确认执行了设变申请 {change_no}，当前状态为执行中。',
                module_name='设变申请',
                business_type='design_change',
                business_id=int(confirm.id),
                business_no=change_no,
                operator_name=trace_operator,
                operation_type='confirm_pass',
                operation_type_label='确认执行',
                operation_status='approved',
                operation_status_label='执行中',
                message_type='approval',
            )
        else:
            await DesignChangeDao.update_design_change_status(
                db, confirm.id, 6, confirmer_id=confirmer_id, confirm_date=date.today()
            )
            await MessageCenterService.create_business_trace(
                db,
                title=f'设变确认拒绝-{change_no}',
                content=f'{trace_operator} 拒绝执行设变申请 {change_no}。',
                module_name='设变申请',
                business_type='design_change',
                business_id=int(confirm.id),
                business_no=change_no,
                operator_name=trace_operator,
                operation_type='confirm_reject',
                operation_type_label='拒绝执行',
                operation_status='rejected',
                operation_status_label='已取消',
                message_type='approval',
            )
        await db.commit()

    @classmethod
    async def analyze_impact_services(
        cls,
        db: AsyncSession,
        change_id: int | None = None,
        mold_id: int | None = None,
        part_id: int | None = None,
        process_id: int | None = None,
        contract_id: int | None = None,
    ) -> dict[str, Any]:
        """
        分析设计变更影响范围
        """
        scope = await cls._build_change_scope(
            db,
            change_id=change_id,
            mold_id=mold_id,
            part_id=part_id,
            process_id=process_id,
            contract_id=contract_id,
        )

        result: dict[str, Any] = {
            'change_context': scope['change_context'],
            'difference_records': scope['difference_records'],
            'affected_parts': [],
            'affected_work_orders': [],
            'affected_processes': [],
            'affected_boms': [],
            'affected_purchase_requests': [],
            'affected_purchase_orders': [],
            'affected_schedule_details': [],
            'affected_repair_orders': [],
            'affected_trial_molds': [],
            'affected_deliveries': [],
            'suggested_actions': {},
            'summary': {
                'total_parts': 0,
                'total_work_orders': 0,
                'total_processes': 0,
                'total_boms': 0,
                'total_purchase_requests': 0,
                'total_purchase_orders': 0,
                'total_schedule_details': 0,
                'total_repair_orders': 0,
                'total_trial_molds': 0,
                'total_deliveries': 0,
                'warning_message': '',
            },
        }

        mold_ids = scope['mold_ids']
        part_ids = scope['part_ids']
        process_ids = scope['process_ids']
        contract_ids = scope['contract_ids']

        if mold_ids or part_ids:
            part_query_conditions = [Part.is_deleted == 0]
            if part_ids and mold_ids:
                part_query_conditions.append(or_(Part.id.in_(part_ids), Part.mold_id.in_(mold_ids)))
            elif part_ids:
                part_query_conditions.append(Part.id.in_(part_ids))
            else:
                part_query_conditions.append(Part.mold_id.in_(mold_ids))
            parts = (await db.execute(select(Part).where(*part_query_conditions))).scalars().all()
            result['affected_parts'] = [
                {
                    'id': int(p.id),
                    'part_no': p.part_no,
                    'part_name': p.part_name,
                    'status': p.status,
                    'relation': cls._resolve_part_relation(
                        int(p.id), int(p.mold_id) if p.mold_id is not None else None, part_ids, mold_ids
                    ),
                    'process_id': int(p.process_id) if getattr(p, 'process_id', None) not in (None, '') else None,
                    'process_name': p.process_name,
                }
                for p in parts
            ]
            process_ids.update(
                int(p.process_id) for p in parts if getattr(p, 'process_id', None) not in (None, '')
            )

        if process_ids:
            result['affected_processes'] = [
                {'process_id': process_id_item, 'relation': '直接关联工艺'}
                for process_id_item in sorted(process_ids)
            ]

        if mold_ids or part_ids:
            bom_conditions = [Bom.is_deleted == 0]
            if part_ids and mold_ids:
                bom_conditions.append(or_(Bom.part_id.in_(part_ids), Bom.mold_id.in_(mold_ids)))
            elif part_ids:
                bom_conditions.append(Bom.part_id.in_(part_ids))
            else:
                bom_conditions.append(Bom.mold_id.in_(mold_ids))
            bom_rows = (await db.execute(select(Bom).where(*bom_conditions))).scalars().all()
            result['affected_boms'] = [
                {
                    'id': int(item.id),
                    'bom_no': item.bom_no,
                    'mold_id': item.mold_id,
                    'part_id': item.part_id,
                    'material_name': item.material_name,
                    'specification': item.specification,
                    'shortage_quantity': float(item.shortage_quantity or 0),
                    'handling_rule': 'freeze' if float(item.allocated_quantity or 0) > 0 else 'recalculate',
                }
                for item in bom_rows
            ]

            pr_query = (
                select(PurchaseRequestDetail, PurchaseRequest)
                .join(PurchaseRequest, PurchaseRequest.id == PurchaseRequestDetail.request_id)
                .where(
                    PurchaseRequest.is_deleted == 0,
                    or_(
                        PurchaseRequestDetail.mold_id.in_(mold_ids) if mold_ids else False,
                        PurchaseRequestDetail.part_id.in_(part_ids) if part_ids else False,
                    ),
                )
            )
            pr_rows = (await db.execute(pr_query)).all()
            result['affected_purchase_requests'] = [
                {
                    'id': int(request.id),
                    'detail_id': int(detail.id),
                    'request_no': request.request_no,
                    'status': request.status,
                    'part_id': detail.part_id,
                    'part_name': detail.part_name,
                    'material_name': detail.material_name,
                    'quantity': float(detail.quantity or 0),
                    'ordered_quantity': float(detail.ordered_quantity or 0),
                    'impact_status': 'pending_review' if int(request.status or 0) in {0, 1, 2} else 'historical',
                }
                for detail, request in pr_rows
            ]

            po_query = (
                select(PurchaseOrderDetail, PurchaseOrder)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderDetail.order_id)
                .where(
                    PurchaseOrder.is_deleted == 0,
                    or_(
                        PurchaseOrderDetail.mold_id.in_(mold_ids) if mold_ids else False,
                        PurchaseOrderDetail.part_id.in_(part_ids) if part_ids else False,
                    ),
                )
            )
            po_rows = (await db.execute(po_query)).all()
            result['affected_purchase_orders'] = [
                {
                    'id': int(order.id),
                    'detail_id': int(detail.id),
                    'order_no': order.order_no,
                    'status': order.status,
                    'part_id': detail.part_id,
                    'part_name': detail.part_name,
                    'material_name': detail.material_name,
                    'quantity': float(detail.quantity or 0),
                    'inbound_quantity': float(detail.inbound_quantity or 0),
                    'impact_status': 'pending_review' if int(order.status or 0) in {0, 1, 2} else 'historical',
                }
                for detail, order in po_rows
            ]

            work_order_conditions = [WorkOrder.is_deleted == 0]
            if part_ids and mold_ids:
                work_order_conditions.append(or_(WorkOrder.part_id.in_(part_ids), WorkOrder.mold_id.in_(mold_ids)))
            elif part_ids:
                work_order_conditions.append(WorkOrder.part_id.in_(part_ids))
            else:
                work_order_conditions.append(WorkOrder.mold_id.in_(mold_ids))
            work_orders = (await db.execute(select(WorkOrder).where(*work_order_conditions))).scalars().all()
            result['affected_work_orders'] = [
                {
                    'id': int(w.id),
                    'order_no': w.order_no,
                    'part_id': w.part_id,
                    'part_name': w.part_name,
                    'operation_name': w.operation_name,
                    'status': w.status,
                    'progress': w.progress,
                    'schedule_status': w.schedule_status,
                    'abnormal_status': w.abnormal_status,
                    'impact_status': cls._resolve_work_order_impact_status(w),
                }
                for w in work_orders
            ]

            schedule_detail_conditions = [ProductionScheduleDetail.is_deleted == 0]
            if part_ids and mold_ids:
                schedule_detail_conditions.append(
                    or_(ProductionScheduleDetail.part_id.in_(part_ids), ProductionScheduleDetail.mold_id.in_(mold_ids))
                )
            elif part_ids:
                schedule_detail_conditions.append(ProductionScheduleDetail.part_id.in_(part_ids))
            else:
                schedule_detail_conditions.append(ProductionScheduleDetail.mold_id.in_(mold_ids))
            schedule_details = (
                await db.execute(select(ProductionScheduleDetail).where(*schedule_detail_conditions))
            ).scalars().all()
            result['affected_schedule_details'] = [
                {
                    'id': int(detail.id),
                    'schedule_id': detail.schedule_id,
                    'mold_no': detail.mold_no,
                    'part_name': detail.part_name,
                    'operation_name': detail.operation_name,
                    'status': detail.status,
                    'impact_status': 'freeze' if detail.status in {'running', 'completed'} else 'pending_review',
                }
                for detail in schedule_details
            ]

            repair_conditions = [RepairOrder.is_deleted == 0]
            if part_ids and mold_ids:
                repair_conditions.append(or_(RepairOrder.part_id.in_(part_ids), RepairOrder.mold_id.in_(mold_ids)))
            elif part_ids:
                repair_conditions.append(RepairOrder.part_id.in_(part_ids))
            else:
                repair_conditions.append(RepairOrder.mold_id.in_(mold_ids))
            repair_orders = (await db.execute(select(RepairOrder).where(*repair_conditions))).scalars().all()
            result['affected_repair_orders'] = [
                {
                    'id': int(order.id),
                    'repair_no': order.repair_no,
                    'status': order.status,
                    'current_node': order.current_node,
                    'abnormal_stage': order.abnormal_stage,
                    'impact_status': 'pending_review' if int(order.status or 0) not in {7, 8} else 'historical',
                }
                for order in repair_orders
            ]

            if mold_ids:
                trial_molds = (
                    await db.execute(select(TrialMold).where(TrialMold.is_deleted == 0, TrialMold.mold_id.in_(mold_ids)))
                ).scalars().all()
                result['affected_trial_molds'] = [
                    {
                        'id': int(item.id),
                        'trial_no': item.trial_no,
                        'trial_type': item.trial_type,
                        'status': item.status,
                        'trial_date': item.trial_date,
                        'impact_status': 'pending_review' if item.status in {'pending', 'running'} else 'historical',
                    }
                    for item in trial_molds
                ]

        if mold_ids or contract_ids:
            delivery_conditions = [Delivery.is_deleted == 0]
            if mold_ids and contract_ids:
                delivery_conditions.append(or_(Delivery.mold_id.in_(mold_ids), Delivery.contract_id.in_(contract_ids)))
            elif mold_ids:
                delivery_conditions.append(Delivery.mold_id.in_(mold_ids))
            else:
                delivery_conditions.append(Delivery.contract_id.in_(contract_ids))
            deliveries = (await db.execute(select(Delivery).where(*delivery_conditions))).scalars().all()
            result['affected_deliveries'] = [
                {
                    'id': int(item.id),
                    'delivery_no': item.delivery_no,
                    'status': item.status,
                    'delivery_date': item.delivery_date,
                    'acceptance_result': item.acceptance_result,
                    'impact_status': 'pending_review' if item.status in {'pending', 'delivered'} else 'historical',
                }
                for item in deliveries
            ]

        result['summary'].update(
            {
                'total_parts': len(result['affected_parts']),
                'total_work_orders': len(result['affected_work_orders']),
                'total_processes': len(result['affected_processes']),
                'total_boms': len(result['affected_boms']),
                'total_purchase_requests': len(result['affected_purchase_requests']),
                'total_purchase_orders': len(result['affected_purchase_orders']),
                'total_schedule_details': len(result['affected_schedule_details']),
                'total_repair_orders': len(result['affected_repair_orders']),
                'total_trial_molds': len(result['affected_trial_molds']),
                'total_deliveries': len(result['affected_deliveries']),
            }
        )

        active_work_order_count = len(
            [item for item in result['affected_work_orders'] if item.get('impact_status') != 'historical']
        )
        if active_work_order_count > 0:
            result['summary']['warning_message'] = f'警告：发现 {active_work_order_count} 个未关闭工单将受到设计变更影响。'

        result['suggested_actions'] = cls._build_suggested_actions(result)
        return result

    @classmethod
    async def _build_change_scope(
        cls,
        db: AsyncSession,
        *,
        change_id: int | None,
        mold_id: int | None,
        part_id: int | None,
        process_id: int | None,
        contract_id: int | None,
    ) -> dict[str, Any]:
        mold_ids: set[int] = set()
        part_ids: set[int] = set()
        process_ids: set[int] = set()
        contract_ids: set[int] = set()
        difference_records: list[dict[str, Any]] = []
        change_context: dict[str, Any] = {}

        if change_id is not None:
            design_change = await DesignChangeDao.get_design_change_by_id(db, change_id)
            if design_change:
                change_context = {
                    'id': int(design_change.id),
                    'change_no': design_change.change_no,
                    'change_name': design_change.change_name,
                    'status': design_change.status,
                }
                if design_change.mold_id is not None:
                    mold_ids.add(int(design_change.mold_id))
                if getattr(design_change, 'part_id', None) is not None:
                    part_ids.add(int(design_change.part_id))
                if getattr(design_change, 'process_id', None) is not None:
                    process_ids.add(int(design_change.process_id))
                if design_change.contract_id is not None:
                    contract_ids.add(int(design_change.contract_id))

            items = await DesignChangeItemDao.get_design_change_items_by_change_id(db, change_id)
            for item in items:
                if item.part_id is not None:
                    part_ids.add(int(item.part_id))
                if item.process_id is not None:
                    process_ids.add(int(item.process_id))
                difference_records.append(cls._serialize_difference_record(item))

        if mold_id is not None:
            mold_ids.add(int(mold_id))
        if part_id is not None:
            part_ids.add(int(part_id))
        if process_id is not None:
            process_ids.add(int(process_id))
        if contract_id is not None:
            contract_ids.add(int(contract_id))

        if part_ids:
            part_rows = (
                await db.execute(select(Part).where(Part.id.in_(part_ids), Part.is_deleted == 0))
            ).scalars().all()
            for part in part_rows:
                if part.mold_id is not None:
                    mold_ids.add(int(part.mold_id))
                if getattr(part, 'process_id', None) not in (None, ''):
                    process_ids.add(int(part.process_id))

        return {
            'mold_ids': mold_ids,
            'part_ids': part_ids,
            'process_ids': process_ids,
            'contract_ids': contract_ids,
            'difference_records': difference_records,
            'change_context': change_context,
        }

    @classmethod
    def _serialize_difference_record(cls, item: DesignChangeItem) -> dict[str, Any]:
        return {
            'id': int(item.id),
            'item_no': item.item_no,
            'item_type': item.item_type,
            'part_id': item.part_id,
            'part_no': item.part_no,
            'part_name': item.part_name,
            'process_id': item.process_id,
            'process_name': item.process_name,
            'operation_id': item.operation_id,
            'operation_no': item.operation_no,
            'operation_name': item.operation_name,
            'before_content': item.before_content,
            'after_content': item.after_content,
            'change_reason': item.change_reason,
            'status': item.status,
            'executor_name': item.executor_name,
            'start_time': item.start_time,
            'finish_time': item.finish_time,
        }

    @classmethod
    def _resolve_part_relation(
        cls, part_id: int, mold_id: int | None, target_part_ids: set[int], target_mold_ids: set[int]
    ) -> str:
        if part_id in target_part_ids:
            return '直接变更零件'
        if mold_id is not None and mold_id in target_mold_ids:
            return '同模具关联零件'
        return '关联零件'

    @classmethod
    def _resolve_work_order_impact_status(cls, work_order: WorkOrder) -> str:
        if int(work_order.status or 0) == 1:
            return 'freeze'
        if int(work_order.schedule_status or 0) == 1:
            return 'pending_reschedule_review'
        if int(work_order.status or 0) in {0, 2}:
            return 'pending_review'
        return 'historical'

    @classmethod
    def _build_suggested_actions(cls, impact_result: dict[str, Any]) -> dict[str, Any]:
        active_work_orders = [
            item for item in impact_result.get('affected_work_orders', []) if item.get('impact_status') != 'historical'
        ]
        active_schedule_details = [
            item for item in impact_result.get('affected_schedule_details', []) if item.get('impact_status') != 'historical'
        ]
        open_purchase_links = [
            *[
                item
                for item in impact_result.get('affected_purchase_requests', [])
                if item.get('impact_status') == 'pending_review'
            ],
            *[
                item
                for item in impact_result.get('affected_purchase_orders', [])
                if item.get('impact_status') == 'pending_review'
            ],
        ]
        return {
            'bom_handling_rule': {
                'action': 'freeze' if active_work_orders else 'recalculate',
                'message': '存在未关闭工单时建议先冻结BOM，避免生产口径被中途改写。'
                if active_work_orders
                else '当前无未关闭工单，建议执行BOM重算并刷新齐套判断。',
            },
            'purchase_handling_rule': {
                'action': 'mark_review_required' if open_purchase_links else 'no_open_purchase_impact',
                'message': '存在未关闭采购申请/订单，建议标记为待复核。'
                if open_purchase_links
                else '当前未发现需要继续处理的采购单据。',
            },
            'work_order_handling_rule': {
                'action': 'mark_impacted',
                'message': f'建议将 {len(active_work_orders)} 个工单标记为设计变更影响。'
                if active_work_orders
                else '当前无未关闭工单需要额外处理。',
            },
            'schedule_handling_rule': {
                'action': 'review_schedule' if active_schedule_details else 'no_schedule_impact',
                'message': '存在排产明细，建议排产组复核排产与设备占用。'
                if active_schedule_details
                else '当前未发现待复核的排产明细。',
            },
        }

    @classmethod
    def _build_impact_snapshot_text(cls, impact_result: dict[str, Any]) -> str:
        payload = {
            'summary': impact_result.get('summary', {}),
            'suggestedActions': impact_result.get('suggested_actions', {}),
            'differenceRecords': impact_result.get('difference_records', []),
        }
        return json.dumps(payload, ensure_ascii=False)

    @classmethod
    async def _mark_impacted_work_orders(
        cls, db: AsyncSession, *, change_id: int, change_no: str | None, work_order_ids: list[int]
    ) -> None:
        if not work_order_ids:
            return
        impact_note = f'受设计变更[{change_no or change_id}]影响，需复核BOM/排产/执行状态。'
        await db.execute(
            update(WorkOrder)
            .where(WorkOrder.id.in_(work_order_ids), WorkOrder.is_deleted == 0)
            .values(
                design_change_impact_flag=1,
                design_change_impact_note=impact_note,
                abnormal_status=3,
            )
        )

    @classmethod
    async def _mark_impacted_related_objects(
        cls, db: AsyncSession, *, change_id: int, change_no: str | None, impact_result: dict[str, Any]
    ) -> None:
        impact_note = f'受设计变更[{change_no or change_id}]影响，需业务复核。'

        schedule_detail_ids = [
            int(item['id']) for item in impact_result.get('affected_schedule_details', []) if item.get('id')
        ]
        if schedule_detail_ids:
            await db.execute(
                update(ProductionScheduleDetail)
                .where(ProductionScheduleDetail.id.in_(schedule_detail_ids), ProductionScheduleDetail.is_deleted == 0)
                .values(design_change_impact_flag=1, design_change_impact_note=impact_note)
            )

        purchase_request_detail_ids = [
            int(item['detail_id'])
            for item in impact_result.get('affected_purchase_requests', [])
            if item.get('detail_id')
        ]
        if purchase_request_detail_ids:
            await db.execute(
                update(PurchaseRequestDetail)
                .where(PurchaseRequestDetail.id.in_(purchase_request_detail_ids))
                .values(design_change_impact_flag=1, design_change_impact_note=impact_note)
            )

        purchase_order_detail_ids = [
            int(item['detail_id'])
            for item in impact_result.get('affected_purchase_orders', [])
            if item.get('detail_id')
        ]
        if purchase_order_detail_ids:
            await db.execute(
                update(PurchaseOrderDetail)
                .where(PurchaseOrderDetail.id.in_(purchase_order_detail_ids))
                .values(design_change_impact_flag=1, design_change_impact_note=impact_note)
            )

        repair_order_ids = [
            int(item['id']) for item in impact_result.get('affected_repair_orders', []) if item.get('id')
        ]
        if repair_order_ids:
            await db.execute(
                update(RepairOrder)
                .where(RepairOrder.id.in_(repair_order_ids), RepairOrder.is_deleted == 0)
                .values(design_change_impact_flag=1, design_change_impact_note=impact_note)
            )

        trial_mold_ids = [
            int(item['id']) for item in impact_result.get('affected_trial_molds', []) if item.get('id')
        ]
        if trial_mold_ids:
            await db.execute(
                update(TrialMold)
                .where(TrialMold.id.in_(trial_mold_ids), TrialMold.is_deleted == 0)
                .values(design_change_impact_flag=1, design_change_impact_note=impact_note)
            )

        delivery_ids = [
            int(item['id']) for item in impact_result.get('affected_deliveries', []) if item.get('id')
        ]
        if delivery_ids:
            await db.execute(
                update(Delivery)
                .where(Delivery.id.in_(delivery_ids), Delivery.is_deleted == 0)
                .values(design_change_impact_flag=1, design_change_impact_note=impact_note)
            )
