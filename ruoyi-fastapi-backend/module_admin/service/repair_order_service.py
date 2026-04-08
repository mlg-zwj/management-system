import re
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.dept_dao import DeptDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.repair_order_dao import RepairOrderDao
from module_admin.dao.repair_order_flow_dao import RepairOrderFlowDao
from module_admin.dao.user_dao import UserDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.repair_order_do import RepairOrder
from module_admin.entity.vo.repair_order_flow_vo import (
    RepairOrderAcceptanceModel,
    RepairOrderAcceptanceSubmitModel,
    RepairOrderActionLogModel,
    RepairOrderCloseModel,
    RepairOrderDecisionActionModel,
    RepairOrderFlowDetailModel,
    RepairOrderPlanModel,
    RepairOrderPlanSubmitModel,
    RepairOrderProgressModel,
    RepairOrderProgressSubmitModel,
    RepairOrderReviewModel,
)
from module_admin.entity.vo.repair_order_vo import DeleteRepairOrderModel, RepairOrderModel, RepairOrderPageQueryModel
from module_admin.service.message_center_service import MessageCenterService
from utils.common_util import CamelCaseUtil


class RepairOrderStatus:
    DRAFT = 1
    PENDING_APPROVAL = 2
    IN_PROGRESS = 3
    PENDING_ACCEPTANCE = 4
    COMPLETED = 5
    CLOSED = 6
    PENDING_PLAN = IN_PROGRESS
    PENDING_PLAN_REVIEW = IN_PROGRESS
    ACCEPTANCE_RETURNED = IN_PROGRESS
    PENDING_CLOSE = COMPLETED


class RepairOrderService:
    """
    Repair order service.
    """

    WORK_ORDER_SOURCE_PATTERN = re.compile(r'工单([A-Za-z0-9-]+)')

    AUTO_ROUTE_KEYWORDS = {
        1: ['设计'],
        2: ['采购'],
        3: ['加工'],
        4: ['组装'],
        5: ['试模'],
        6: ['工艺', '制程'],
    }

    @classmethod
    async def get_repair_order_list_services(
        cls, db: AsyncSession, query_object: RepairOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[RepairOrderModel]:
        repair_order_list_result = await RepairOrderDao.get_repair_order_list(db, query_object, is_page)
        return await cls._enrich_repair_order_result(db, repair_order_list_result, is_page)

    @classmethod
    async def add_repair_order_services(
        cls, db: AsyncSession, repair_order: RepairOrderModel, operator: dict[str, int | str | None]
    ) -> RepairOrder:
        await cls._prepare_new_repair_order(db, repair_order)
        await cls._validate_repair_order(db, repair_order)
        db_order = await RepairOrderDao.add_repair_order_dao(db, repair_order)
        await cls._pause_linked_work_order(db, db_order, operator)
        await cls._append_action_log(
            db,
            repair_order_id=int(db_order.id),
            action_code='create',
            action_name='创建整修单',
            from_status=None,
            to_status=repair_order.status,
            action_content=cls._append_attachment_content(repair_order.abnormal_desc, repair_order.evidence_files),
            operator=operator,
            attachments=repair_order.evidence_files,
        )
        await db.commit()
        await db.refresh(db_order)
        return db_order

    @classmethod
    async def edit_repair_order_services(
        cls, db: AsyncSession, repair_order: RepairOrderModel, operator: dict[str, int | str | None]
    ) -> None:
        current_order = await cls._get_required_repair_order(db, int(repair_order.id or 0))
        cls._ensure_base_editable(current_order, operator)
        repair_order.repair_no = current_order.repair_no
        repair_order.status = current_order.status
        repair_order.current_node = current_order.current_node
        repair_order.flow_type = current_order.flow_type
        repair_order.is_schedule_locked = current_order.is_schedule_locked
        repair_order.schedule_handle_type = current_order.schedule_handle_type
        repair_order.submit_time = current_order.submit_time
        repair_order.accept_time = current_order.accept_time
        repair_order.actual_finish_time = current_order.actual_finish_time
        repair_order.close_reason = current_order.close_reason
        repair_order.closed_at = current_order.closed_at
        repair_order.archived_at = current_order.archived_at
        await cls._bind_work_order_source(db, repair_order)
        cls._sync_source_fields(repair_order)
        await cls._auto_assign_responsibility(db, repair_order)
        await cls._validate_repair_order(db, repair_order)
        await RepairOrderDao.edit_repair_order_dao(db, repair_order.model_dump(exclude_none=True))
        await cls._pause_linked_work_order(db, repair_order, operator)
        await cls._append_action_log(
            db,
            repair_order_id=int(current_order.id),
            action_code='edit_base',
            action_name='编辑基础信息',
            from_status=current_order.status,
            to_status=current_order.status,
            action_content=cls._append_attachment_content('更新整修单基础信息', repair_order.evidence_files),
            operator=operator,
            attachments=repair_order.evidence_files,
        )
        await db.commit()

    @classmethod
    async def delete_repair_order_services(
        cls, db: AsyncSession, delete_repair_order: DeleteRepairOrderModel, operator: dict[str, int | str | None]
    ) -> None:
        repair_order_id_list = delete_repair_order.ids.split(',') if delete_repair_order.ids else []
        if repair_order_id_list:
            repair_orders = []
            for repair_order_id in repair_order_id_list:
                repair_orders.append(await cls._get_required_repair_order(db, int(repair_order_id)))
            is_admin = bool(operator.get('is_admin'))
            non_draft_orders = [item.repair_no or str(item.id) for item in repair_orders if not is_admin and item.status != RepairOrderStatus.DRAFT]
            if non_draft_orders:
                raise ServiceException(message=f'仅草稿状态整修单允许删除: {", ".join(non_draft_orders)}')
            for repair_order in repair_orders:
                await cls._recover_linked_work_order(db, repair_order)
            await RepairOrderDao.delete_repair_order_dao(
                db, [int(repair_order_id) for repair_order_id in repair_order_id_list]
            )
            await db.commit()

    @classmethod
    async def get_repair_order_detail_services(cls, db: AsyncSession, repair_order_id: int) -> dict | None:
        repair_order = await RepairOrderDao.get_repair_order_by_id(db, repair_order_id)
        if not repair_order:
            return None
        return await cls._serialize_repair_order(db, repair_order)

    @classmethod
    async def get_repair_order_flow_detail_services(cls, db: AsyncSession, repair_order_id: int) -> RepairOrderFlowDetailModel:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        repair_order_dict = await cls._serialize_repair_order(db, repair_order)
        plans = [
            RepairOrderPlanModel.model_validate(item)
            for item in CamelCaseUtil.transform_result(await RepairOrderFlowDao.get_plan_list(db, repair_order_id))
        ]
        reviews = [
            RepairOrderReviewModel.model_validate(item)
            for item in CamelCaseUtil.transform_result(await RepairOrderFlowDao.get_review_list(db, repair_order_id))
        ]
        progress_list = [
            RepairOrderProgressModel.model_validate(item)
            for item in CamelCaseUtil.transform_result(await RepairOrderFlowDao.get_progress_list(db, repair_order_id))
        ]
        acceptances = [
            RepairOrderAcceptanceModel.model_validate(item)
            for item in CamelCaseUtil.transform_result(await RepairOrderFlowDao.get_acceptance_list(db, repair_order_id))
        ]
        actions = [
            RepairOrderActionLogModel.model_validate(item)
            for item in CamelCaseUtil.transform_result(await RepairOrderFlowDao.get_action_log_list(db, repair_order_id))
        ]
        return RepairOrderFlowDetailModel(
            repairOrder=RepairOrderModel.model_validate(repair_order_dict),
            plans=plans,
            reviews=reviews,
            progressList=progress_list,
            acceptances=acceptances,
            actions=actions,
            availableActions=cls._build_available_actions(repair_order.status),
        )

    @classmethod
    async def submit_repair_order_services(
        cls, db: AsyncSession, repair_order_id: int, comment: str | None, attachments: list | None, operator: dict[str, int | str | None]
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(repair_order, {RepairOrderStatus.DRAFT}, '当前状态不允许提交审批')
        await cls._update_repair_order_status(
            db,
            repair_order,
            to_status=RepairOrderStatus.PENDING_APPROVAL,
            current_node='approve',
            submit_time=repair_order.submit_time or datetime.now(),
        )
        # 处理附件
        action_content = comment or '提交整修单审批'
        if attachments and len(attachments) > 0:
            action_content += f'，附件：{"、".join([att["name"] for att in attachments if "name" in att])}'
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='submit',
            action_name='提交审批',
            from_status=RepairOrderStatus.DRAFT,
            to_status=RepairOrderStatus.PENDING_APPROVAL,
            action_content=action_content,
            operator=operator,
            attachments=attachments,
        )
        await db.commit()

    @classmethod
    async def approve_repair_order_services(
        cls,
        db: AsyncSession,
        repair_order_id: int,
        payload: RepairOrderDecisionActionModel,
        operator: dict[str, int | str | None],
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(repair_order, {RepairOrderStatus.PENDING_APPROVAL}, '当前状态不允许审批')
        to_status = RepairOrderStatus.IN_PROGRESS if payload.passed else RepairOrderStatus.DRAFT
        current_node = cls._derive_process_node_by_order(repair_order) if payload.passed else 'draft'
        await cls._update_repair_order_status(db, repair_order, to_status=to_status, current_node=current_node)
        await RepairOrderFlowDao.add_review(
            db,
            {
                'repair_order_id': repair_order_id,
                'review_type': 1,
                'review_node': 'approve',
                'reviewer_id': operator.get('user_id'),
                'reviewer_name': operator.get('user_name'),
                'review_result': 1 if payload.passed else 3,
                'review_comment': payload.comment,
                'reviewed_at': datetime.now(),
            },
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='approve',
            action_name='审批整修单',
            from_status=RepairOrderStatus.PENDING_APPROVAL,
            to_status=to_status,
            action_content=payload.comment or ('审批通过' if payload.passed else '审批驳回'),
            operator=operator,
        )
        if payload.passed:
            await cls._notify_repair_order_status_change(
                db,
                repair_order,
                title=f'整修单待处理通知-{repair_order.repair_no}',
                content=f'整修单 {repair_order.repair_no} 审批已通过，请责任人开始处理。',
                create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
                create_todo=True,
            )
        else:
            await cls._notify_repair_order_status_change(
                db,
                repair_order,
                title=f'整修单审批退回通知-{repair_order.repair_no}',
                content=f'整修单 {repair_order.repair_no} 审批已退回，请申请人复核并重新提交。',
                create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
                create_todo=False,
            )
        await db.commit()

    @classmethod
    async def submit_repair_order_plan_services(
        cls,
        db: AsyncSession,
        repair_order_id: int,
        payload: RepairOrderPlanSubmitModel,
        operator: dict[str, int | str | None],
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(
            repair_order,
            {RepairOrderStatus.IN_PROGRESS},
            '当前状态不允许提交方案',
        )
        await RepairOrderFlowDao.clear_current_plan_flag(db, repair_order_id)
        next_version = await RepairOrderFlowDao.get_next_plan_version(db, repair_order_id)
        await RepairOrderFlowDao.add_plan(
            db,
            {
                'repair_order_id': repair_order_id,
                'plan_version': next_version,
                'plan_title': payload.plan_title,
                'plan_content': payload.plan_content,
                'estimated_hours': payload.estimated_hours,
                'estimated_finish_time': payload.estimated_finish_time,
                'need_reschedule': payload.need_reschedule or 0,
                'schedule_impact_level': payload.schedule_impact_level or 1,
                'review_status': 1,
                'is_current': 1,
                'submit_by': operator.get('user_id'),
                'submit_by_name': operator.get('user_name'),
                'submit_time': datetime.now(),
            },
        )
        await cls._update_repair_order_status(
            db,
            repair_order,
            to_status=RepairOrderStatus.IN_PROGRESS,
            current_node=cls._derive_process_node_by_order(repair_order),
            plan_deadline=payload.estimated_finish_time or repair_order.plan_deadline,
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='submit_plan',
            action_name='提交整改方案',
            from_status=RepairOrderStatus.IN_PROGRESS,
            to_status=RepairOrderStatus.IN_PROGRESS,
            action_content=payload.plan_title,
            operator=operator,
        )
        await db.commit()

    @classmethod
    async def review_repair_order_plan_services(
        cls,
        db: AsyncSession,
        repair_order_id: int,
        payload: RepairOrderDecisionActionModel,
        operator: dict[str, int | str | None],
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(repair_order, {RepairOrderStatus.PENDING_PLAN_REVIEW}, '当前状态不允许评审方案')
        current_plan = await RepairOrderFlowDao.get_current_plan(db, repair_order_id)
        if not current_plan:
            raise ServiceException(message='当前整修单不存在待评审方案')
        await RepairOrderFlowDao.update_plan(
            db,
            int(current_plan.id),
            {
                'review_status': 2 if payload.passed else 3,
                'review_time': datetime.now(),
                'review_comment': payload.comment,
            },
        )
        to_status = RepairOrderStatus.IN_PROGRESS
        await cls._update_repair_order_status(
            db,
            repair_order,
            to_status=to_status,
            current_node=cls._derive_process_node_by_order(repair_order),
            is_schedule_locked=1 if payload.passed else repair_order.is_schedule_locked,
            schedule_handle_type=3 if payload.passed and current_plan.need_reschedule else repair_order.schedule_handle_type,
        )
        await RepairOrderFlowDao.add_review(
            db,
            {
                'repair_order_id': repair_order_id,
                'review_type': 2,
                'review_node': 'plan_review',
                'reviewer_id': operator.get('user_id'),
                'reviewer_name': operator.get('user_name'),
                'review_result': 1 if payload.passed else 2,
                'review_comment': payload.comment,
                'reviewed_at': datetime.now(),
            },
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='review_plan',
            action_name='方案评审',
            from_status=RepairOrderStatus.IN_PROGRESS,
            to_status=to_status,
            action_content=payload.comment or ('方案评审通过' if payload.passed else '方案退回'),
            operator=operator,
        )
        if not payload.passed:
            await cls._notify_repair_order_status_change(
                db,
                repair_order,
                title=f'整修方案退回通知-{repair_order.repair_no}',
                content=f'整修单 {repair_order.repair_no} 的整改方案已被退回，请责任人补充方案后重新提交。',
                create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
                create_todo=True,
            )
        await db.commit()

    @classmethod
    async def add_repair_order_progress_services(
        cls,
        db: AsyncSession,
        repair_order_id: int,
        payload: RepairOrderProgressSubmitModel,
        operator: dict[str, int | str | None],
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(
            repair_order,
            {RepairOrderStatus.IN_PROGRESS, RepairOrderStatus.ACCEPTANCE_RETURNED},
            '当前状态不允许上报进度',
        )

        attachment_str = None
        if payload.attachments:
            if isinstance(payload.attachments, str):
                attachment_str = payload.attachments
            elif isinstance(payload.attachments, list):
                urls = []
                for item in payload.attachments:
                    if isinstance(item, dict) and item.get('url'):
                        urls.append(item['url'])
                    elif isinstance(item, str):
                        urls.append(item)
                if urls:
                    attachment_str = ','.join(urls)

        await RepairOrderFlowDao.add_progress(
            db,
            {
                'repair_order_id': repair_order_id,
                'progress_stage': payload.progress_stage or cls._derive_process_node_by_order(repair_order),
                'progress_percent': payload.progress_percent or 50,
                'action_desc': payload.action_desc,
                'used_material': payload.used_material,
                'used_tool': payload.used_tool,
                'reported_hours': payload.reported_hours,
                'report_user_id': operator.get('user_id'),
                'report_user_name': operator.get('user_name'),
                'report_time': datetime.now(),
                'attachments': attachment_str,
            },
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='progress',
            action_name='上报进度',
            from_status=repair_order.status,
            to_status=repair_order.status,
            action_content=payload.action_desc,
            operator=operator,
            attachments=payload.attachments,
        )
        await db.commit()

    @classmethod
    async def submit_repair_order_acceptance_services(
        cls, db: AsyncSession, repair_order_id: int, comment: str | None, operator: dict[str, int | str | None]
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(
            repair_order,
            {RepairOrderStatus.IN_PROGRESS, RepairOrderStatus.ACCEPTANCE_RETURNED},
            '当前状态不允许提交验收',
        )
        await cls._update_repair_order_status(
            db,
            repair_order,
            to_status=RepairOrderStatus.PENDING_ACCEPTANCE,
            current_node='acceptance',
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='submit_acceptance',
            action_name='提交验收',
            from_status=repair_order.status,
            to_status=RepairOrderStatus.PENDING_ACCEPTANCE,
            action_content=comment or '提交整改结果验收',
            operator=operator,
        )
        await cls._notify_repair_order_status_change(
            db,
            repair_order,
            title=f'整修单待验收通知-{repair_order.repair_no}',
            content=f'整修单 {repair_order.repair_no} 已提交验收，请相关人员尽快处理。',
            create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
            create_todo=False,
        )
        await db.commit()

    @classmethod
    async def review_repair_order_acceptance_services(
        cls,
        db: AsyncSession,
        repair_order_id: int,
        payload: RepairOrderAcceptanceSubmitModel,
        operator: dict[str, int | str | None],
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(repair_order, {RepairOrderStatus.PENDING_ACCEPTANCE}, '当前状态不允许执行验收')
        await RepairOrderFlowDao.add_acceptance(
            db,
            {
                'repair_order_id': repair_order_id,
                'acceptance_type': payload.acceptance_type or 1,
                'acceptance_result': 1 if payload.passed else 2,
                'acceptance_comment': payload.comment,
                'accepter_id': operator.get('user_id'),
                'accepter_name': operator.get('user_name'),
                'accepted_at': datetime.now(),
            },
        )
        to_status = RepairOrderStatus.COMPLETED if payload.passed else RepairOrderStatus.IN_PROGRESS
        await cls._update_repair_order_status(
            db,
            repair_order,
            to_status=to_status,
            current_node='archive' if payload.passed else cls._derive_process_node_by_order(repair_order),
            accept_time=datetime.now() if payload.passed else repair_order.accept_time,
            actual_finish_time=datetime.now() if payload.passed else repair_order.actual_finish_time,
            archived_at=datetime.now() if payload.passed else repair_order.archived_at,
            is_schedule_locked=0 if payload.passed else repair_order.is_schedule_locked,
            schedule_handle_type=(repair_order.schedule_handle_type or 1) if payload.passed else repair_order.schedule_handle_type,
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='acceptance',
            action_name='执行验收',
            from_status=RepairOrderStatus.PENDING_ACCEPTANCE,
            to_status=to_status,
            action_content=payload.comment or ('验收通过' if payload.passed else '验收退回'),
            operator=operator,
        )
        if payload.passed:
            await cls._notify_repair_order_status_change(
                db,
                repair_order,
                title=f'整修单验收通过通知-{repair_order.repair_no}',
                content=f'整修单 {repair_order.repair_no} 已验收通过，可进入后续归档/关闭处理。',
                create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
                create_todo=False,
                finish_todo=True,
            )
            await cls._recover_linked_work_order(db, repair_order)
        else:
            await cls._notify_repair_order_status_change(
                db,
                repair_order,
                title=f'整修单验收退回通知-{repair_order.repair_no}',
                content=f'整修单 {repair_order.repair_no} 验收退回，请责任人继续整改。',
                create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
                create_todo=True,
            )
        await db.commit()

    @classmethod
    async def complete_repair_order_services(
        cls, db: AsyncSession, repair_order_id: int, comment: str | None, operator: dict[str, int | str | None]
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(repair_order, {RepairOrderStatus.PENDING_CLOSE}, '当前状态不允许闭环完成')
        await cls._update_repair_order_status(
            db,
            repair_order,
            to_status=RepairOrderStatus.COMPLETED,
            current_node='archive',
            actual_finish_time=datetime.now(),
            is_schedule_locked=0,
            archived_at=datetime.now(),
            schedule_handle_type=repair_order.schedule_handle_type or 1,
        )
        await RepairOrderFlowDao.add_review(
            db,
            {
                'repair_order_id': repair_order_id,
                'review_type': 3,
                'review_node': 'close_confirm',
                'reviewer_id': operator.get('user_id'),
                'reviewer_name': operator.get('user_name'),
                'review_result': 1,
                'review_comment': comment,
                'reviewed_at': datetime.now(),
            },
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='complete',
            action_name='闭环完成',
            from_status=RepairOrderStatus.PENDING_CLOSE,
            to_status=RepairOrderStatus.COMPLETED,
            action_content=comment or '整修单闭环完成',
            operator=operator,
        )
        await cls._recover_linked_work_order(db, repair_order)
        await cls._notify_repair_order_status_change(
            db,
            repair_order,
            title=f'整修单完成通知-{repair_order.repair_no}',
            content=f'整修单 {repair_order.repair_no} 已完成闭环。',
            create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
            create_todo=False,
            finish_todo=True,
        )
        await db.commit()

    @classmethod
    async def close_repair_order_services(
        cls, db: AsyncSession, repair_order_id: int, payload: RepairOrderCloseModel, operator: dict[str, int | str | None]
    ) -> None:
        repair_order = await cls._get_required_repair_order(db, repair_order_id)
        cls._ensure_status(
            repair_order,
            {
                RepairOrderStatus.DRAFT,
                RepairOrderStatus.PENDING_APPROVAL,
                RepairOrderStatus.PENDING_PLAN_REVIEW,
                RepairOrderStatus.IN_PROGRESS,
                RepairOrderStatus.PENDING_ACCEPTANCE,
            },
            '当前状态不允许关闭',
        )
        await cls._update_repair_order_status(
            db,
            repair_order,
            to_status=RepairOrderStatus.CLOSED,
            current_node='closed',
            close_reason=payload.reason,
            closed_at=datetime.now(),
            is_schedule_locked=0,
        )
        await cls._append_action_log(
            db,
            repair_order_id=repair_order_id,
            action_code='close',
            action_name='关闭整修单',
            from_status=repair_order.status,
            to_status=RepairOrderStatus.CLOSED,
            action_content=payload.reason,
            operator=operator,
        )
        await cls._notify_repair_order_status_change(
            db,
            repair_order,
            title=f'整修单关闭通知-{repair_order.repair_no}',
            content=f'整修单 {repair_order.repair_no} 已关闭，原因：{payload.reason}',
            create_by=str(operator.get('user_name') or operator.get('user_id') or 'system'),
            create_todo=False,
            finish_todo=True,
        )
        await db.commit()

    @classmethod
    async def _notify_repair_order_status_change(
        cls,
        db: AsyncSession,
        repair_order: RepairOrder,
        *,
        title: str,
        content: str,
        create_by: str,
        create_todo: bool = False,
        finish_todo: bool = False,
    ) -> None:
        await MessageCenterService.create_notice(
            db,
            title=title,
            content=content,
            create_by=create_by,
            remark=f'对象：整修单 {repair_order.repair_no}',
        )
        assignee_id = int(getattr(repair_order, 'responsible_user_id', 0) or 0)
        if create_todo and assignee_id:
            assignee_name = await cls._resolve_responsible_user_name(db, assignee_id)
            await MessageCenterService.upsert_todo_task(
                db,
                business_type='repair_order',
                business_id=int(repair_order.id),
                business_no=repair_order.repair_no,
                title=title,
                assignee_id=assignee_id,
                assignee_name=assignee_name,
                node_name='repair_handle',
                due_time=getattr(repair_order, 'plan_deadline', None),
            )
        if finish_todo:
            await MessageCenterService.finish_todo_tasks(
                db,
                business_type='repair_order',
                business_id=int(repair_order.id),
            )

    @classmethod
    async def _resolve_responsible_user_name(cls, db: AsyncSession, user_id: int) -> str:
        user = await UserDao.get_user_basic_by_id(db, user_id)
        if not user:
            return str(user_id)
        return user.nick_name or user.user_name or str(user_id)

    @classmethod
    async def _prepare_new_repair_order(cls, db: AsyncSession, repair_order: RepairOrderModel) -> None:
        if repair_order.part_id:
            repair_order.target_level = 3
        elif repair_order.mold_id:
            repair_order.target_level = 2
        elif repair_order.project_id and not repair_order.target_level:
            repair_order.target_level = 1
        await cls._bind_work_order_source(db, repair_order)
        cls._sync_source_fields(repair_order)
        if not repair_order.repair_no:
            repair_order.repair_no = cls._generate_repair_no()
        repair_order.status = RepairOrderStatus.DRAFT
        repair_order.current_node = 'draft'
        repair_order.flow_type = cls._derive_flow_type(repair_order)
        repair_order.overdue_level = 0
        repair_order.is_schedule_locked = 0
        repair_order.schedule_handle_type = None
        repair_order.created_at = repair_order.created_at or datetime.now()
        await cls._auto_assign_responsibility(db, repair_order)

    @classmethod
    async def _auto_assign_responsibility(cls, db: AsyncSession, repair_order: RepairOrderModel) -> None:
        if repair_order.responsible_dept_id:
            return
        dept = await DeptDao.get_first_active_dept_by_keywords(
            db,
            cls.AUTO_ROUTE_KEYWORDS.get(int(repair_order.abnormal_stage or 0), []),
        )
        if not dept:
            dept = await DeptDao.get_first_active_dept(db)
        if dept:
            repair_order.responsible_dept_id = int(dept.dept_id)

    @classmethod
    async def _serialize_repair_order(cls, db: AsyncSession, repair_order: RepairOrder) -> dict:
        repair_order_dict = CamelCaseUtil.transform_result(repair_order)
        result = await cls._enrich_repair_order_result(db, [repair_order_dict], is_page=False)
        return result[0] if result else repair_order_dict

    @classmethod
    async def _enrich_repair_order_result(
        cls, db: AsyncSession, repair_order_result: PageModel | list[dict], is_page: bool
    ) -> PageModel | list[dict]:
        rows = repair_order_result.rows if is_page else repair_order_result
        if not rows:
            return repair_order_result

        project_ids = [int(row.get('projectId')) for row in rows if row.get('projectId') not in (None, '')]
        mold_ids = [int(row.get('moldId')) for row in rows if row.get('moldId') not in (None, '')]
        part_ids = [int(row.get('partId')) for row in rows if row.get('partId') not in (None, '')]
        responsible_dept_ids = {
            int(row.get('responsibleDeptId'))
            for row in rows
            if row.get('responsibleDeptId') not in (None, '')
        }
        assist_dept_ids = set()
        for row in rows:
            assist_dept_ids.update(cls._parse_assist_dept_ids(row.get('assistDeptIds')))
        all_dept_ids = list(responsible_dept_ids | assist_dept_ids)
        user_ids = [int(row.get('responsibleUserId')) for row in rows if row.get('responsibleUserId') not in (None, '')]

        project_list = await ProjectDao.get_project_list_by_ids(db, project_ids)
        mold_list = await MoldDao.get_mold_list_by_ids(db, mold_ids)
        part_list = await PartDao.get_part_list_by_ids(db, part_ids)
        dept_list = await DeptDao.get_dept_list_by_ids(db, all_dept_ids)
        user_list = await UserDao.get_user_basic_list_by_ids(db, user_ids)
        project_map = {int(project.id): project for project in project_list}
        mold_map = {int(mold.id): mold for mold in mold_list}
        part_map = {int(part.id): part for part in part_list}
        dept_map = {int(dept.dept_id): dept for dept in dept_list}
        user_map = {int(user.user_id): user for user in user_list}

        enriched_rows = []
        for row in rows:
            current_row = dict(row)
            project_id = current_row.get('projectId')
            mold_id = current_row.get('moldId')
            part_id = current_row.get('partId')
            responsible_dept_id = current_row.get('responsibleDeptId')
            responsible_user_id = current_row.get('responsibleUserId')
            assist_dept_id_list = cls._parse_assist_dept_ids(current_row.get('assistDeptIds'))

            project = project_map.get(int(project_id)) if project_id not in (None, '') else None
            mold = mold_map.get(int(mold_id)) if mold_id not in (None, '') else None
            part = part_map.get(int(part_id)) if part_id not in (None, '') else None
            responsible_dept = dept_map.get(int(responsible_dept_id)) if responsible_dept_id not in (None, '') else None
            responsible_user = user_map.get(int(responsible_user_id)) if responsible_user_id not in (None, '') else None

            current_row['projectDisplay'] = (
                ' / '.join([value for value in [getattr(project, 'project_no', None), getattr(project, 'project_name', None)] if value])
                if project
                else None
            )
            current_row['moldDisplay'] = (
                ' / '.join([value for value in [getattr(mold, 'mold_no', None), getattr(mold, 'mold_name', None)] if value])
                if mold
                else None
            )
            current_row['partDisplay'] = (
                ' / '.join([value for value in [getattr(part, 'part_no', None), getattr(part, 'part_name', None)] if value])
                if part
                else None
            )
            current_row['responsibleDeptName'] = getattr(responsible_dept, 'dept_name', None)
            current_row['responsibleUserName'] = (
                getattr(responsible_user, 'nick_name', None) or getattr(responsible_user, 'user_name', None)
            )
            current_row['assistDeptNames'] = '、'.join(
                dept_map[dept_id].dept_name for dept_id in assist_dept_id_list if dept_id in dept_map
            ) or None
            enriched_rows.append(current_row)

        if is_page:
            return PageModel[RepairOrderModel](
                **{
                    **repair_order_result.model_dump(by_alias=True),
                    'rows': enriched_rows,
                }
            )

        return CamelCaseUtil.transform_result(enriched_rows)

    @classmethod
    def _parse_assist_dept_ids(cls, assist_dept_ids: str | list[int] | tuple[int, ...] | None) -> list[int]:
        if assist_dept_ids is None:
            return []

        source = assist_dept_ids if isinstance(assist_dept_ids, (list, tuple, set)) else str(assist_dept_ids).split(',')
        parsed_ids: list[int] = []
        for item in source:
            text = str(item).strip()
            if not text:
                continue
            try:
                dept_id = int(text)
            except ValueError as exc:
                raise ServiceException(message=f'协同部门ID格式不正确: {text}') from exc
            if dept_id not in parsed_ids:
                parsed_ids.append(dept_id)
        return parsed_ids

    @classmethod
    async def _validate_responsibility(cls, db: AsyncSession, repair_order: RepairOrderModel) -> None:
        if not repair_order.responsible_dept_id:
            raise ServiceException(message='主责部门不能为空')

        dept = await DeptDao.get_dept_detail_by_id(db, repair_order.responsible_dept_id)
        if not dept or dept.status != '0':
            raise ServiceException(message='主责部门不存在或已停用')

        leader_name = (dept.leader or '').strip() if dept.leader else ''
        if not repair_order.responsible_user_id and leader_name:
            matched_user = await UserDao.get_user_by_dept_and_display_name(
                db, int(repair_order.responsible_dept_id), leader_name
            )
            if not matched_user:
                matched_user = await UserDao.get_user_by_display_name(db, leader_name)
            if matched_user:
                repair_order.responsible_user_id = int(matched_user.user_id)

        if repair_order.responsible_user_id:
            responsible_user = await UserDao.get_user_basic_by_id(db, repair_order.responsible_user_id)
            if not responsible_user:
                raise ServiceException(message='主责人不存在或已停用')
            is_leader_matched = leader_name and (
                responsible_user.nick_name == leader_name or responsible_user.user_name == leader_name
            )
            if responsible_user.dept_id != repair_order.responsible_dept_id and not is_leader_matched:
                raise ServiceException(message='主责人不属于主责部门')

        assist_dept_id_list = cls._parse_assist_dept_ids(repair_order.assist_dept_ids)
        for dept_id in assist_dept_id_list:
            assist_dept = await DeptDao.get_dept_detail_by_id(db, dept_id)
            if not assist_dept or assist_dept.status != '0':
                raise ServiceException(message=f'协同部门ID {dept_id} 不存在或已停用')
        repair_order.assist_dept_ids = ','.join(map(str, assist_dept_id_list)) or None

    @classmethod
    async def _validate_repair_order(cls, db: AsyncSession, repair_order: RepairOrderModel) -> None:
        if not repair_order.repair_no:
            raise ServiceException(message='整修单编号不能为空')
        if repair_order.target_level not in {1, 2, 3}:
            raise ServiceException(message='修整对象层级不正确')
        if not repair_order.project_id:
            raise ServiceException(message='项目ID不能为空')
        if repair_order.abnormal_stage not in {1, 2, 3, 4, 5, 6}:
            raise ServiceException(message='异常环节不正确')
        if not repair_order.abnormal_desc:
            raise ServiceException(message='异常描述不能为空')

        existed_repair_order = await RepairOrderDao.get_repair_order_by_no(db, repair_order.repair_no)
        if existed_repair_order and existed_repair_order.id != repair_order.id:
            raise ServiceException(message=f'整修单编号{repair_order.repair_no}已存在')

        project = await ProjectDao.get_project_by_id(db, repair_order.project_id)
        if not project:
            raise ServiceException(message='关联项目不存在')

        await cls._validate_responsibility(db, repair_order)

        if repair_order.target_level == 1:
            repair_order.mold_id = None
            repair_order.part_id = None
            return

        if repair_order.target_level == 2:
            if not repair_order.mold_id:
                raise ServiceException(message='模具级整修单必须填写模具ID')
            repair_order.part_id = None
            mold = await MoldDao.get_mold_by_id(db, repair_order.mold_id)
            if not mold:
                raise ServiceException(message='关联模具不存在')
            if mold.project_id != repair_order.project_id:
                raise ServiceException(message='模具不属于当前项目')
            return

        if not repair_order.mold_id or not repair_order.part_id:
            raise ServiceException(message='零件级整修单必须填写模具ID和零件ID')

        mold = await MoldDao.get_mold_by_id(db, repair_order.mold_id)
        if not mold:
            raise ServiceException(message='关联模具不存在')
        if mold.project_id != repair_order.project_id:
            raise ServiceException(message='模具不属于当前项目')

        part = await PartDao.get_part_by_id(db, repair_order.part_id)
        if not part:
            raise ServiceException(message='关联零件不存在')
        if part.mold_id != repair_order.mold_id:
            raise ServiceException(message='零件不属于当前模具')

    @classmethod
    def _sync_source_fields(cls, repair_order: RepairOrderModel | RepairOrder) -> None:
        if getattr(repair_order, 'source_type', None) == 'work_order' and getattr(repair_order, 'source_id', None):
            repair_order.source_id = int(repair_order.source_id)
            return
        target_level = int(getattr(repair_order, 'target_level', 0) or 0)
        if target_level == 3 and getattr(repair_order, 'part_id', None):
            repair_order.source_type = 'part'
            repair_order.source_id = int(repair_order.part_id)
            return
        if target_level == 2 and getattr(repair_order, 'mold_id', None):
            repair_order.source_type = 'mold'
            repair_order.source_id = int(repair_order.mold_id)
            return
        if getattr(repair_order, 'project_id', None):
            repair_order.source_type = 'project'
            repair_order.source_id = int(repair_order.project_id)
            return
        repair_order.source_type = None
        repair_order.source_id = None

    @classmethod
    async def _get_required_repair_order(cls, db: AsyncSession, repair_order_id: int) -> RepairOrder:
        repair_order = await RepairOrderDao.get_repair_order_by_id(db, repair_order_id)
        if not repair_order:
            raise ServiceException(message='整修单不存在')
        return repair_order

    @classmethod
    def _ensure_base_editable(cls, repair_order: RepairOrder, operator: dict[str, int | str | None] | None = None) -> None:
        if operator and operator.get('is_admin'):
            return
        if int(repair_order.status or 0) != RepairOrderStatus.DRAFT:
            raise ServiceException(message='当前状态不允许编辑基础信息')

    @classmethod
    def _ensure_status(cls, repair_order: RepairOrder, expected_statuses: set[int], message: str) -> None:
        if int(repair_order.status or 0) not in expected_statuses:
            raise ServiceException(message=message)

    @classmethod
    async def _update_repair_order_status(
        cls,
        db: AsyncSession,
        repair_order: RepairOrder,
        *,
        to_status: int,
        current_node: str,
        submit_time: datetime | None = None,
        plan_deadline: datetime | None = None,
        actual_finish_time: datetime | None = None,
        accept_time: datetime | None = None,
        is_schedule_locked: int | None = None,
        schedule_handle_type: int | None = None,
        close_reason: str | None = None,
        closed_at: datetime | None = None,
        archived_at: datetime | None = None,
    ) -> None:
        update_data = {
            'id': int(repair_order.id),
            'status': to_status,
            'current_node': current_node,
            'updated_at': datetime.now(),
        }
        if submit_time is not None:
            update_data['submit_time'] = submit_time
        if plan_deadline is not None:
            update_data['plan_deadline'] = plan_deadline
        if actual_finish_time is not None:
            update_data['actual_finish_time'] = actual_finish_time
        if accept_time is not None:
            update_data['accept_time'] = accept_time
        if is_schedule_locked is not None:
            update_data['is_schedule_locked'] = is_schedule_locked
        if schedule_handle_type is not None:
            update_data['schedule_handle_type'] = schedule_handle_type
        if close_reason is not None:
            update_data['close_reason'] = close_reason
        if closed_at is not None:
            update_data['closed_at'] = closed_at
        if archived_at is not None:
            update_data['archived_at'] = archived_at
        await RepairOrderDao.edit_repair_order_dao(db, update_data)

    @classmethod
    async def _append_action_log(
        cls,
        db: AsyncSession,
        *,
        repair_order_id: int,
        action_code: str,
        action_name: str,
        from_status: int | None,
        to_status: int | None,
        action_content: str | None,
        operator: dict[str, int | str | None],
        attachments: str | list | None = None,
    ) -> None:
        attachment_str = None
        if attachments:
            if isinstance(attachments, list):
                urls = []
                for att in attachments:
                    if isinstance(att, dict):
                        url = att.get('url') or att.get('fileUrl') or att.get('file_url')
                        if url:
                            urls.append(url)
                    elif isinstance(att, str):
                        urls.append(att)
                if urls:
                    attachment_str = ','.join(urls)
            elif isinstance(attachments, str):
                attachment_str = attachments
        
        await RepairOrderFlowDao.add_action_log(
            db,
            {
                'repair_order_id': repair_order_id,
                'action_code': action_code,
                'action_name': action_name,
                'from_status': from_status,
                'to_status': to_status,
                'action_content': action_content,
                'attachments': attachment_str,
                'operator_id': operator.get('user_id'),
                'operator_name': operator.get('user_name'),
                'operator_dept_id': operator.get('dept_id'),
                'created_at': datetime.now(),
            },
        )
        # 这里可以添加通知逻辑，当整修单状态变更时，发送通知给相关部门的负责人
        # 例如：发送邮件、短信或系统内通知
        # 后续可以实现具体的通知机制

    @classmethod
    def _append_attachment_content(cls, action_content: str | None, attachments: str | list | None) -> str | None:
        base_content = action_content or ''
        attachment_names = cls._extract_attachment_names(attachments)
        if not attachment_names:
            return action_content
        separator = '\uff0c' if base_content else ''
        attachment_label = '\u9644\u4ef6\uff1a'
        attachment_separator = '\u3001'
        return f'{base_content}{separator}{attachment_label}{attachment_separator.join(attachment_names)}'

    @classmethod
    def _extract_attachment_names(cls, attachments: str | list | None) -> list[str]:
        if not attachments:
            return []
        if isinstance(attachments, str):
            items = [item.strip() for item in attachments.split(',') if item and item.strip()]
        elif isinstance(attachments, list):
            items = []
            for item in attachments:
                if isinstance(item, dict):
                    raw_value = item.get('name') or item.get('url') or item.get('file_name') or item.get('fileName')
                else:
                    raw_value = str(item).strip() if item else ''
                if raw_value:
                    items.append(str(raw_value).strip())
        else:
            return []
        names: list[str] = []
        for item in items:
            normalized = item.replace('\\', '/').rstrip('/')
            name = normalized.split('/')[-1] if normalized else ''
            if name and name not in names:
                names.append(name)
        return names

    @classmethod
    def _generate_repair_no(cls) -> str:
        return f'RP{datetime.now().strftime("%Y%m%d%H%M%S%f")[:-3]}'

    @classmethod
    def _derive_flow_type(cls, repair_order: RepairOrderModel | RepairOrder) -> str:
        abnormal_stage = int(getattr(repair_order, 'abnormal_stage', 0) or 0)
        repair_level = int(getattr(repair_order, 'repair_level', 1) or 1)
        mapping = {
            1: 'design',
            2: 'purchase',
            3: 'machining_simple' if repair_level == 1 else 'machining_complex',
            4: 'assembly',
            5: 'trial',
            6: 'process_improvement',
        }
        return mapping.get(abnormal_stage, 'generic')

    @classmethod
    def _derive_process_node_by_order(cls, repair_order: RepairOrderModel | RepairOrder) -> str:
        flow_type = getattr(repair_order, 'flow_type', None) or cls._derive_flow_type(repair_order)
        mapping = {
            'design': 'process_design',
            'purchase': 'process_purchase',
            'machining_simple': 'process_machining_simple',
            'machining_complex': 'process_machining_complex',
            'assembly': 'process_assembly',
            'trial': 'process_trial',
            'process_improvement': 'process_process_improvement',
        }
        return mapping.get(flow_type, 'dispatch')

    @classmethod
    def _build_available_actions(cls, status: int | None) -> list[str]:
        action_map = {
            RepairOrderStatus.DRAFT: ['submit', 'close'],
            RepairOrderStatus.PENDING_APPROVAL: ['approve', 'close'],
            RepairOrderStatus.IN_PROGRESS: ['progress', 'submit_acceptance', 'close'],
            RepairOrderStatus.PENDING_ACCEPTANCE: ['acceptance', 'close'],
            RepairOrderStatus.COMPLETED: [],
            RepairOrderStatus.CLOSED: [],
        }
        return action_map.get(int(status or 0), [])

    @classmethod
    async def _bind_work_order_source(cls, db: AsyncSession, repair_order: RepairOrderModel) -> None:
        if getattr(repair_order, 'source_type', None) == 'work_order' and getattr(repair_order, 'source_id', None):
            repair_order.source_id = int(repair_order.source_id)
            return
        source_text = f'{getattr(repair_order, "abnormal_desc", "") or ""} {getattr(repair_order, "remark", "") or ""}'
        matched = cls.WORK_ORDER_SOURCE_PATTERN.search(source_text)
        if not matched:
            return
        work_order = await WorkOrderDao.get_work_order_by_order_no(db, matched.group(1))
        if not work_order or work_order.is_deleted == 1:
            return
        repair_order.source_type = 'work_order'
        repair_order.source_id = int(work_order.id)

    @classmethod
    async def _pause_linked_work_order(
        cls, db: AsyncSession, repair_order: RepairOrderModel | RepairOrder, operator: dict[str, int | str | None]
    ) -> None:
        if getattr(repair_order, 'source_type', None) != 'work_order' or not getattr(repair_order, 'source_id', None):
            return
        work_order = await WorkOrderDao.get_work_order_by_id(db, int(repair_order.source_id))
        if not work_order or work_order.is_deleted == 1:
            return

        update_data = {
            'id': int(work_order.id),
            'status': 2,
            'abnormal_status': 1,
            'repair_order_id': int(repair_order.id),
            'repair_order_no': getattr(repair_order, 'repair_no', None),
            'updated_at': datetime.now(),
        }
        if operator.get('user_id') is not None:
            update_data['updated_by'] = operator.get('user_id')
        await WorkOrderDao.edit_work_order_dao(db, update_data)

    @classmethod
    async def _recover_linked_work_order(cls, db: AsyncSession, repair_order: RepairOrder) -> None:
        if getattr(repair_order, 'source_type', None) != 'work_order' or not getattr(repair_order, 'source_id', None):
            return
        work_order = await WorkOrderDao.get_work_order_by_id(db, int(repair_order.source_id))
        if not work_order or work_order.is_deleted == 1:
            return
        if getattr(work_order, 'repair_order_id', None) not in (None, int(repair_order.id)):
            return

        update_data = {
            'id': int(work_order.id),
            'abnormal_status': 0,
            'repair_order_id': None,
            'repair_order_no': None,
            'updated_at': datetime.now(),
        }
        if int(work_order.status or 0) == 2:
            update_data['status'] = 0
        await WorkOrderDao.edit_work_order_dao(db, update_data)
