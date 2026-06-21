import base64
import io
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP
from typing import Any
from openpyxl import Workbook
from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.notice_dao import NoticeDao
from module_admin.dao.repair_order_dao import RepairOrderDao
from module_admin.dao.work_order_material_reservation_dao import WorkOrderMaterialReservationDao
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.vo.notice_vo import NoticeModel
from module_admin.entity.vo.repair_order_vo import RepairOrderModel
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.procedure_work_report_dao import ProcedureWorkReportDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.bom_do import Bom as BomEntity
from module_admin.entity.do.material_do import Material
from module_admin.entity.do.material_requirement_do import MaterialRequirement
from module_admin.entity.do.mold_do import Mold as MoldEntity
from module_admin.entity.do.notice_do import SysNotice
from module_admin.entity.do.part_do import Part as PartEntity
from module_admin.entity.do.production_schedule_do import ProductionScheduleDetail
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.do.workflow_do import TodoTask
from module_admin.entity.do.user_do import SysUser
from module_admin.service.bom_service import BomService
from module_admin.service.design_change_service import DesignChangeService
from module_admin.service.material_requirement_service import MaterialRequirementService
from module_admin.service.part_service import PartService
from module_admin.service.program_sheet_check_service import ProgramSheetCheckService
from module_admin.service.production_preplan_order_service import ProductionPreplanOrderService
from module_admin.service.repair_order_service import RepairOrderService
from module_admin.service.work_order_db_bridge_service import WorkOrderDbBridgeService
from module_admin.service.work_order_candidate_helper import resolve_candidate_block
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.dao.project_dao import ProjectDao
from module_admin.entity.vo.work_order_vo import (
    GenerateWorkOrderModel,
    WorkOrderAbnormalSubmitModel,
    WorkOrderDesignImpactModel,
    WorkOrderReworkCreateModel,
    WorkOrderRescheduleRequestModel,
    WorkOrderRescheduleHandleModel,
    ScheduleFailureModel,
    ScheduleWritebackModel,
    WorkOrderCandidateModel,
    WorkOrderCandidateQueryModel,
    WorkOrderModel,
    WorkOrderPageQueryModel,
    DeleteWorkOrderModel,
    WorkOrderMaterialActionSubmitModel,
    WorkOrderArchiveModel,
)
from module_admin.entity.vo.bom_vo import BomPageQueryModel, BomReportQueryModel
from module_admin.entity.vo.work_order_material_reservation_vo import WorkOrderMaterialReservationModel
from module_admin.entity.vo.work_report_vo import WorkReportModel


class WorkOrderService:
    """工单管理服务层。"""

    MATERIAL_RESERVATION_SOURCE_LABELS = {
        'auto_direct_assign': '自动归属',
        'manual_allocation': '手工分配',
        'material_stock': '库存现货',
    }
    MATERIAL_RESERVATION_TARGET_LABELS = {
        'bom_requirement': '标准物料需求',
        'steel_requirement': '钢料需求',
    }

    MATERIAL_ACTION_LABELS = {
        'issue': '领料',
        'return': '退料',
        'supplement': '补料',
        'loss': '损耗',
    }
    ELECTRONIC_ORDER_TEMPLATE_VERSION = 'WO-EFORM-V1'
    _execution_schema_ready = False

    @classmethod
    async def _ensure_work_order_material_io_schema(cls, db: AsyncSession) -> None:
        statements = [
            "ALTER TABLE material_outbound ADD COLUMN IF NOT EXISTS work_order_id BIGINT",
            "ALTER TABLE material_outbound ADD COLUMN IF NOT EXISTS order_no VARCHAR(50)",
            "ALTER TABLE material_outbound ADD COLUMN IF NOT EXISTS source_business_type VARCHAR(50)",
            "ALTER TABLE material_outbound ADD COLUMN IF NOT EXISTS source_business_id BIGINT",
            "ALTER TABLE material_outbound ADD COLUMN IF NOT EXISTS action_type VARCHAR(30)",
            "ALTER TABLE material_outbound_detail ADD COLUMN IF NOT EXISTS work_order_id BIGINT",
            "ALTER TABLE material_outbound_detail ADD COLUMN IF NOT EXISTS reservation_id BIGINT",
            "ALTER TABLE material_outbound_detail ADD COLUMN IF NOT EXISTS inbound_allocation_id BIGINT",
            "ALTER TABLE material_outbound_detail ADD COLUMN IF NOT EXISTS source_business_type VARCHAR(50)",
            "ALTER TABLE material_outbound_detail ADD COLUMN IF NOT EXISTS source_business_id BIGINT",
            "ALTER TABLE material_inbound ADD COLUMN IF NOT EXISTS work_order_id BIGINT",
            "ALTER TABLE material_inbound ADD COLUMN IF NOT EXISTS source_business_type VARCHAR(50)",
            "ALTER TABLE material_inbound ADD COLUMN IF NOT EXISTS source_business_id BIGINT",
            "ALTER TABLE material_inbound ADD COLUMN IF NOT EXISTS action_type VARCHAR(30)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS work_order_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS reservation_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS inbound_allocation_id BIGINT",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS source_business_type VARCHAR(50)",
            "ALTER TABLE material_inbound_detail ADD COLUMN IF NOT EXISTS source_business_id BIGINT",
        ]
        for statement in statements:
            await db.execute(text(statement))

    @classmethod
    async def _ensure_execution_schema(cls, db: AsyncSession) -> None:
        from module_admin.service.material_mobile_service import MaterialMobileService

        await MaterialMobileService._ensure_outbound_tables(db)
        await cls._ensure_work_order_material_io_schema(db)
        if cls._execution_schema_ready:
            return
        statements = [
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archived_at TIMESTAMP",
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archived_by BIGINT",
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archived_by_name VARCHAR(64)",
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archive_reason TEXT",
            """
            CREATE TABLE IF NOT EXISTS work_order_material_action (
                id BIGSERIAL PRIMARY KEY,
                work_order_id BIGINT NOT NULL,
                order_no VARCHAR(50),
                reservation_id BIGINT,
                inbound_allocation_id BIGINT,
                material_id BIGINT,
                material_no VARCHAR(50),
                material_name VARCHAR(200),
                batch_no VARCHAR(50),
                action_type VARCHAR(30) NOT NULL,
                quantity NUMERIC(10, 3) NOT NULL DEFAULT 0,
                remark TEXT,
                outbound_id BIGINT,
                outbound_no VARCHAR(50),
                outbound_detail_id BIGINT,
                inbound_id BIGINT,
                inbound_no VARCHAR(50),
                inbound_detail_id BIGINT,
                warehouse VARCHAR(100),
                created_at TIMESTAMP DEFAULT now(),
                created_by BIGINT,
                created_by_name VARCHAR(64)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_work_order_material_action_order ON work_order_material_action (work_order_id, created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_work_order_material_action_reservation ON work_order_material_action (reservation_id)",
        ]
        for statement in statements:
            await db.execute(text(statement))
        cls._execution_schema_ready = True

    @classmethod
    async def _ensure_work_order_archive_columns(cls, db: AsyncSession) -> None:
        statements = [
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archived_at TIMESTAMP",
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archived_by BIGINT",
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archived_by_name VARCHAR(64)",
            "ALTER TABLE work_order ADD COLUMN IF NOT EXISTS archive_reason TEXT",
        ]
        for statement in statements:
            await db.execute(text(statement))

    @classmethod
    async def _ensure_work_order_material_action_table(cls, db: AsyncSession) -> None:
        statements = [
            """
            CREATE TABLE IF NOT EXISTS work_order_material_action (
                id BIGSERIAL PRIMARY KEY,
                work_order_id BIGINT NOT NULL,
                order_no VARCHAR(50),
                reservation_id BIGINT,
                inbound_allocation_id BIGINT,
                material_id BIGINT,
                material_no VARCHAR(50),
                material_name VARCHAR(200),
                batch_no VARCHAR(50),
                action_type VARCHAR(30) NOT NULL,
                quantity NUMERIC(10, 3) NOT NULL DEFAULT 0,
                remark TEXT,
                outbound_id BIGINT,
                outbound_no VARCHAR(50),
                outbound_detail_id BIGINT,
                inbound_id BIGINT,
                inbound_no VARCHAR(50),
                inbound_detail_id BIGINT,
                warehouse VARCHAR(100),
                created_at TIMESTAMP DEFAULT now(),
                created_by BIGINT,
                created_by_name VARCHAR(64)
            )
            """,
            "ALTER TABLE work_order_material_action ADD COLUMN IF NOT EXISTS outbound_id BIGINT",
            "ALTER TABLE work_order_material_action ADD COLUMN IF NOT EXISTS outbound_no VARCHAR(50)",
            "ALTER TABLE work_order_material_action ADD COLUMN IF NOT EXISTS outbound_detail_id BIGINT",
            "ALTER TABLE work_order_material_action ADD COLUMN IF NOT EXISTS inbound_id BIGINT",
            "ALTER TABLE work_order_material_action ADD COLUMN IF NOT EXISTS inbound_no VARCHAR(50)",
            "ALTER TABLE work_order_material_action ADD COLUMN IF NOT EXISTS inbound_detail_id BIGINT",
            "ALTER TABLE work_order_material_action ADD COLUMN IF NOT EXISTS warehouse VARCHAR(100)",
            "CREATE INDEX IF NOT EXISTS idx_work_order_material_action_order ON work_order_material_action (work_order_id, created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_work_order_material_action_reservation ON work_order_material_action (reservation_id)",
        ]
        for statement in statements:
            await db.execute(text(statement))

    @staticmethod
    def _normalize_reschedule_reason(value: str | None) -> str | None:
        normalized = str(value or '').strip()
        return normalized or None

    @classmethod
    async def get_work_order_list_services(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[WorkOrderModel]:
        work_order_list_result = await WorkOrderDao.get_work_order_list(db, query_object, is_page)
        return await cls._repair_work_order_collection_part_names(db, work_order_list_result)

    @classmethod
    async def get_pending_schedule_work_order_list_services(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[WorkOrderModel]:
        return await WorkOrderDao.get_pending_schedule_work_orders(db, query_object, is_page)

    @classmethod
    async def get_work_order_board_overview_services(cls, db: AsyncSession, period_type: str | None = None) -> dict[str, Any]:
        start_time, end_time = cls._resolve_board_period(period_type)

        base_conditions = [WorkOrder.is_deleted == 0]
        if start_time:
            base_conditions.append(WorkOrder.created_at >= start_time)
        if end_time:
            base_conditions.append(WorkOrder.created_at <= end_time)

        total_count = await cls._count_work_orders(db, base_conditions)
        pending_schedule_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.schedule_status == 0])
        scheduled_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.schedule_status == 1])
        in_progress_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.status == 1])
        completed_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.status == 3])
        abnormal_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.abnormal_status == 1])
        rework_count = await cls._count_work_orders(db, base_conditions + [WorkOrder.is_rework_order == 1])
        reschedule_pending_count = await cls._count_work_orders(
            db, base_conditions + [WorkOrder.reschedule_request_status == 1]
        )
        design_impact_count = await cls._count_work_orders(
            db, base_conditions + [WorkOrder.design_change_impact_flag == 1]
        )

        completion_rate = round((completed_count / total_count) * 100, 2) if total_count else 0

        execution_start = start_time or datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        execution_end = end_time or datetime.now()
        period_started = await cls._count_work_orders(
            db,
            [
                WorkOrder.is_deleted == 0,
                WorkOrder.actual_start_time >= execution_start,
                WorkOrder.actual_start_time < execution_end,
            ],
        )
        period_completed = await cls._count_work_orders(
            db,
            [
                WorkOrder.is_deleted == 0,
                WorkOrder.actual_end_time >= execution_start,
                WorkOrder.actual_end_time < execution_end,
            ],
        )

        report_hours = await cls._sum_work_report_hours(db, execution_start, execution_end)

        return {
            'periodType': period_type or 'month',
            'summary': {
                'totalWorkOrders': total_count,
                'pendingScheduleWorkOrders': pending_schedule_count,
                'scheduledWorkOrders': scheduled_count,
                'inProgressWorkOrders': in_progress_count,
                'completedWorkOrders': completed_count,
                'completionRate': completion_rate,
            },
            'execution': {
                'todayStartedWorkOrders': period_started,
                'todayCompletedWorkOrders': period_completed,
                'reportHours': float(report_hours),
            },
            'abnormal': {
                'abnormalWorkOrders': abnormal_count,
                'reworkWorkOrders': rework_count,
                'pendingRescheduleRequests': reschedule_pending_count,
                'designImpactWorkOrders': design_impact_count,
            },
            'todoItems': await cls._get_board_todo_items(db),
            'latestActions': await cls._get_board_latest_actions(db),
            'notices': await cls._get_board_latest_notices(db),
        }

    @classmethod
    async def get_work_order_board_bom_overview_services(cls, db: AsyncSession) -> dict[str, Any]:
        candidate_list = await cls.get_work_order_candidate_list_services(db, WorkOrderCandidateQueryModel())
        active_mold_conditions = [MoldEntity.is_deleted == 0, MoldEntity.status.in_(['designing', 'machining', 'assembling'])]
        active_mold_count = await db.scalar(select(func.count(MoldEntity.id)).where(*active_mold_conditions)) or 0
        material_complete_molds = (
            await db.scalar(select(func.count(MoldEntity.id)).where(*active_mold_conditions, MoldEntity.material_complete == 1))
            or 0
        )
        shortage_molds = (
            await db.scalar(
                select(func.count(func.distinct(BomEntity.mold_id)))
                .select_from(BomEntity)
                .join(MoldEntity, MoldEntity.id == BomEntity.mold_id)
                .where(
                    BomEntity.is_deleted == 0,
                    func.coalesce(BomEntity.shortage_quantity, 0) > 0,
                    MoldEntity.is_deleted == 0,
                    MoldEntity.status.in_(['designing', 'machining', 'assembling']),
                )
            )
            or 0
        )

        shortage_part_ids: set[int] = set()
        blocked_parts = 0
        selectable_parts = 0
        block_reason_summary: dict[str, int] = {}
        for item in candidate_list:
            part_id = getattr(item, 'part_id', None)
            if int(getattr(item, 'shortage_item_count', 0) or 0) > 0 and part_id is not None:
                shortage_part_ids.add(int(part_id))
            if getattr(item, 'selectable', False):
                selectable_parts += 1
                continue
            blocked_parts += 1
            reason = getattr(item, 'block_reason', None) or '未知原因'
            block_reason_summary[reason] = block_reason_summary.get(reason, 0) + 1

        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        today_inbound_affected_work_orders = (
            await db.scalar(
                select(func.count(WorkOrder.id))
                .select_from(WorkOrder)
                .join(MoldEntity, MoldEntity.id == WorkOrder.mold_id)
                .where(
                    WorkOrder.is_deleted == 0,
                    WorkOrder.schedule_status == 0,
                    MoldEntity.material_complete_date >= today_start,
                    MoldEntity.material_complete_date < today_end,
                )
            )
            or 0
        )
        complete_rate = round((material_complete_molds / active_mold_count) * 100, 2) if active_mold_count else 0
        message = (
            f'已接入真实 BOM 与零件工单口径：当前可生成零件 {selectable_parts} 个，受阻零件 {blocked_parts} 个。'
            if candidate_list
            else '已接入真实 BOM 数据，当前暂无可生成工单的零件记录。'
        )
        return {
            'connected': True,
            'materialCompleteMolds': material_complete_molds,
            'shortageMolds': shortage_molds,
            'shortageParts': len(shortage_part_ids),
            'blockedWorkOrders': blocked_parts,
            'blockedParts': blocked_parts,
            'selectableParts': selectable_parts,
            'completeRate': complete_rate,
            'todayInboundAffectedWorkOrders': today_inbound_affected_work_orders,
            'blockReasonSummary': [
                {'reason': reason, 'count': count}
                for reason, count in sorted(block_reason_summary.items(), key=lambda item: (-item[1], item[0]))
            ],
            'message': message,
        }

    @classmethod
    async def add_work_order_services(cls, db: AsyncSession, work_order: WorkOrderModel) -> None:
        await cls._validate_work_order_quantities(
            db,
            part_id=work_order.part_id,
            plan_quantity=work_order.plan_quantity,
            completed_quantity=work_order.completed_quantity,
        )
        await WorkOrderDao.add_work_order_dao(db, work_order)
        await db.commit()

    @classmethod
    async def edit_work_order_services(cls, db: AsyncSession, work_order: WorkOrderModel) -> None:
        db_work_order = await WorkOrderDao.get_work_order_by_id(db, int(work_order.id or 0))
        if not db_work_order or db_work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        work_order_dict = work_order.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        if any(field in work_order_dict for field in ['part_id', 'plan_quantity', 'completed_quantity']):
            await cls._validate_work_order_quantities(
                db,
                part_id=work_order_dict.get('part_id', db_work_order.part_id),
                plan_quantity=work_order_dict.get('plan_quantity', db_work_order.plan_quantity),
                completed_quantity=work_order_dict.get('completed_quantity', db_work_order.completed_quantity),
            )
        should_release_reservation = False
        incoming_status = work_order_dict.get('status')
        if incoming_status is not None:
            try:
                normalized_status = int(incoming_status)
            except (TypeError, ValueError):
                normalized_status = None
            current_status = int(getattr(db_work_order, 'status', 0) or 0)
            should_release_reservation = normalized_status == 4 and current_status != 4
        await WorkOrderDao.edit_work_order_dao(db, work_order_dict)
        if should_release_reservation and db_work_order.id is not None:
            active_reservations = await WorkOrderMaterialReservationDao.get_by_work_order_ids(
                db,
                [int(db_work_order.id)],
                include_released=False,
            )
            await WorkOrderMaterialReservationDao.release_active_by_work_order_ids(
                db,
                [int(db_work_order.id)],
                released_by=work_order_dict.get('updated_by'),
                release_reason='工单取消',
            )
            affected_bom_ids = {
                int(getattr(item, 'bom_id'))
                for item in active_reservations
                if getattr(item, 'bom_id', None) is not None
            }
            if affected_bom_ids:
                await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                    db,
                    affected_bom_ids,
                    updated_by=work_order_dict.get('updated_by'),
                )
        await db.commit()

    @classmethod
    async def delete_work_order_services(
        cls, db: AsyncSession, delete_work_order: DeleteWorkOrderModel, operator_id: int | None = None
    ) -> None:
        await cls._ensure_execution_schema(db)
        work_order_id_list = delete_work_order.ids.split(',') if delete_work_order.ids else []
        if work_order_id_list:
            order_ids = [int(work_order_id) for work_order_id in work_order_id_list]
            work_orders = await WorkOrderDao.get_work_order_list_by_ids(db, order_ids)
            invalid_status_orders = [
                str(item.order_no or item.id)
                for item in work_orders
                if int(getattr(item, 'status', 0) or 0) != 0
            ]
            if invalid_status_orders:
                raise ServiceException(message=f'只有待开工工单允许删除：{", ".join(invalid_status_orders)}')

            issued_material_orders = await cls._find_work_orders_with_issued_materials(db, work_orders)
            if issued_material_orders:
                raise ServiceException(message=f'以下工单已领料或已消耗，不能删除：{", ".join(issued_material_orders)}')

            in_progress_orders = [
                str(item.order_no or item.id)
                for item in work_orders
                if int(getattr(item, 'status', 0) or 0) == 1
            ]
            if in_progress_orders:
                raise ServiceException(message=f'工单已开工，不能删除：{", ".join(in_progress_orders)}')

            remote_delete_targets = await cls._build_remote_delete_targets(db, work_orders, order_ids)
            remote_delete_result = await WorkOrderDbBridgeService.delete_work_orders(remote_delete_targets)
            if remote_delete_result.get('enabled') is True and remote_delete_result.get('success') is False:
                failed_orders = remote_delete_result.get('failedOrders') or []
                failed_message = '; '.join(
                    f"{item.get('orderNo') or item.get('orderId')}: {item.get('error')}"
                    for item in failed_orders
                    if item.get('error')
                )
                message = remote_delete_result.get('message') or '远端桥接数据删除失败'
                if failed_message:
                    message = f'{message}，{failed_message}'
                raise ServiceException(message=message)

            active_reservations = await WorkOrderMaterialReservationDao.get_by_work_order_ids(
                db,
                [int(item.id) for item in work_orders if item.id is not None],
                include_released=False,
            )
            await WorkOrderMaterialReservationDao.release_active_by_work_order_ids(
                db,
                [int(item.id) for item in work_orders if item.id is not None],
                released_by=operator_id,
                release_reason='工单删除',
            )
            affected_bom_ids = {
                int(getattr(item, 'bom_id'))
                for item in active_reservations
                if getattr(item, 'bom_id', None) is not None
            }
            if affected_bom_ids:
                await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                    db,
                    affected_bom_ids,
                    updated_by=operator_id,
                )
            await WorkOrderDao.delete_work_order_dao(db, order_ids)
            if work_orders:
                from module_admin.service.work_report_service import WorkReportService

                for work_order in work_orders:
                    await WorkReportService._refresh_part_and_mold_status(db, work_order.part_id, work_order.mold_id)
                    await WorkReportService._refresh_parent_work_order_by_rework(db, work_order)
            await db.commit()

    @classmethod
    async def _build_remote_delete_targets(
        cls,
        db: AsyncSession,
        work_orders: list[WorkOrder],
        deleting_order_ids: list[int],
    ) -> list[dict[str, Any]]:
        delete_targets: list[dict[str, Any]] = []
        item_delete_cache: dict[str, bool] = {}
        shared_group_cache: dict[tuple[int, str], dict[str, Any]] = {}
        seen_order_nos: set[str] = set()
        normalized_delete_ids = [int(item) for item in deleting_order_ids if item is not None]

        for work_order in work_orders:
            order_id = getattr(work_order, 'id', None)
            order_no = str(getattr(work_order, 'order_no', None) or '').strip()
            if order_id is None or not order_no:
                continue

            shared_group_target = await cls._resolve_shared_group_remote_delete_target(
                db,
                work_order,
                normalized_delete_ids,
                shared_group_cache,
            )
            if shared_group_target is not None:
                if shared_group_target.get('skipDelete') is True:
                    continue
                shared_order_no = str(shared_group_target.get('orderNo') or '').strip()
                if shared_order_no and shared_order_no not in seen_order_nos:
                    seen_order_nos.add(shared_order_no)
                    delete_targets.append(shared_group_target)
                continue

            bridge_item_name = cls._build_bridge_item_name(work_order)
            delete_item_master = False
            if bridge_item_name:
                if bridge_item_name in item_delete_cache:
                    delete_item_master = item_delete_cache[bridge_item_name]
                else:
                    delete_item_master = not await WorkOrderDao.exists_other_active_for_bridge_item(
                        db,
                        exclude_ids=normalized_delete_ids,
                        mold_no=getattr(work_order, 'mold_no', None),
                        part_no=getattr(work_order, 'part_no', None),
                        part_id=getattr(work_order, 'part_id', None),
                    )
                    item_delete_cache[bridge_item_name] = delete_item_master

            if order_no in seen_order_nos:
                continue
            seen_order_nos.add(order_no)
            delete_targets.append(
                {
                    'orderId': int(order_id),
                    'orderNo': order_no,
                    'localOrderId': int(order_id),
                    'itemName': bridge_item_name,
                    'deleteItemMaster': delete_item_master,
                }
            )
        return delete_targets

    @staticmethod
    def _build_bridge_item_name(work_order: WorkOrder) -> str | None:
        mold_no = str(getattr(work_order, 'mold_no', None) or '').strip()
        part_no = str(getattr(work_order, 'part_no', None) or '').strip()
        part_id = getattr(work_order, 'part_id', None)
        order_no = str(getattr(work_order, 'order_no', None) or '').strip()

        if mold_no and part_no:
            return f'{mold_no}-{part_no}'
        if part_no:
            return part_no
        if part_id is not None:
            return str(part_id)
        return order_no or None

    @classmethod
    async def _resolve_shared_group_remote_delete_target(
        cls,
        db: AsyncSession,
        work_order: WorkOrder,
        deleting_order_ids: list[int],
        shared_group_cache: dict[tuple[int, str], dict[str, Any]],
    ) -> dict[str, Any] | None:
        mold_id = getattr(work_order, 'mold_id', None)
        part_id = getattr(work_order, 'part_id', None)
        if mold_id is None or part_id is None:
            return None

        requirement_result = await db.execute(
            select(MaterialRequirement)
            .where(
                MaterialRequirement.mold_id == int(mold_id),
                MaterialRequirement.part_id == int(part_id),
                MaterialRequirement.scope_type == 'shared_group',
                MaterialRequirement.is_deleted == 0,
            )
            .order_by(MaterialRequirement.id.asc())
            .limit(1)
        )
        requirement = requirement_result.scalars().first()
        if requirement is None:
            return None

        group_code = str(getattr(requirement, 'shared_group_code', None) or '').strip()
        board_part_code = str(getattr(requirement, 'board_part_code', None) or '').strip()
        group_key = (int(mold_id), group_code or board_part_code or str(int(part_id)))
        if group_key in shared_group_cache:
            return shared_group_cache[group_key] or None

        related_part_result = await db.execute(
            select(MaterialRequirement.part_id)
            .where(
                MaterialRequirement.mold_id == int(mold_id),
                MaterialRequirement.scope_type == 'shared_group',
                MaterialRequirement.is_deleted == 0,
                MaterialRequirement.part_id.is_not(None),
                MaterialRequirement.shared_group_code == getattr(requirement, 'shared_group_code', None),
            )
            .distinct()
        )
        related_part_ids = [
            int(item)
            for item in related_part_result.scalars().all()
            if item is not None
        ]
        if not related_part_ids:
            related_part_ids = [int(part_id)]

        anchor_work_order = await cls._get_shared_group_anchor_work_order(
            db,
            mold_id=int(mold_id),
            board_part_code=board_part_code,
            fallback_work_order=work_order,
        )
        anchor_order_id = getattr(anchor_work_order, 'id', None)
        anchor_order_no = str(getattr(anchor_work_order, 'order_no', None) or '').strip()
        if anchor_order_id is None or not anchor_order_no:
            shared_group_cache[group_key] = {}
            return None

        bridge_item_name = cls._build_bridge_item_name(anchor_work_order)
        delete_item_master = False
        if bridge_item_name:
            delete_item_master = not await WorkOrderDao.exists_other_active_for_bridge_item(
                db,
                exclude_ids=deleting_order_ids,
                mold_no=getattr(anchor_work_order, 'mold_no', None),
                part_no=getattr(anchor_work_order, 'part_no', None),
                part_id=getattr(anchor_work_order, 'part_id', None),
            )

        target = {
            'orderId': int(anchor_order_id),
            'orderNo': anchor_order_no,
            'localOrderId': int(anchor_order_id),
            'itemName': bridge_item_name,
            'deleteItemMaster': delete_item_master,
        }
        shared_group_cache[group_key] = target
        return target

    @classmethod
    async def _get_shared_group_anchor_work_order(
        cls,
        db: AsyncSession,
        *,
        mold_id: int,
        board_part_code: str | None,
        fallback_work_order: WorkOrder,
    ) -> WorkOrder:
        normalized_board_part_code = str(board_part_code or '').strip()
        if normalized_board_part_code:
            board_part_result = await db.execute(
                select(PartEntity.id)
                .where(
                    PartEntity.mold_id == mold_id,
                    PartEntity.is_deleted == 0,
                    func.upper(PartEntity.part_no) == normalized_board_part_code.upper(),
                )
                .limit(1)
            )
            board_part_id = board_part_result.scalar_one_or_none()
            if board_part_id is not None:
                anchor_result = await db.execute(
                    select(WorkOrder)
                    .where(
                        WorkOrder.mold_id == mold_id,
                        WorkOrder.part_id == int(board_part_id),
                        WorkOrder.is_deleted == 0,
                    )
                    .order_by(WorkOrder.id.desc())
                    .limit(1)
                )
                anchor_work_order = anchor_result.scalars().first()
                if anchor_work_order is not None:
                    return anchor_work_order
        return fallback_work_order

    @classmethod
    async def get_work_order_detail_services(cls, db: AsyncSession, work_order_id: int) -> dict[str, Any] | None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        if not work_order:
            return None
        mold = await MoldDao.get_mold_by_id(db, int(work_order.mold_id)) if getattr(work_order, 'mold_id', None) else None
        part = await PartDao.get_part_by_id(db, int(work_order.part_id)) if getattr(work_order, 'part_id', None) else None
        reservations = await WorkOrderMaterialReservationDao.get_by_work_order_ids(
            db, [work_order_id], include_released=True
        )
        work_order_dict = {
            column.name: getattr(work_order, column.name)
            for column in WorkOrder.__table__.columns
        }
        if mold is not None:
            work_order_dict['project_no'] = work_order_dict.get('project_no') or getattr(mold, 'project_no', None)
            work_order_dict['mold_no'] = work_order_dict.get('mold_no') or getattr(mold, 'mold_no', None)
            work_order_dict['mold_name'] = work_order_dict.get('mold_name') or getattr(mold, 'mold_name', None)
            work_order_dict['mold_type'] = getattr(mold, 'mold_type', None)
        if part is not None:
            work_order_dict['part_no'] = work_order_dict.get('part_no') or getattr(part, 'part_no', None)
            work_order_dict['part_name'] = work_order_dict.get('part_name') or getattr(part, 'part_name', None)
            work_order_dict['part_quantity'] = getattr(part, 'quantity', None)
            work_order_dict['process_name'] = work_order_dict.get('process_name') or getattr(part, 'process_name', None)
        work_order_dict['materialReservations'] = await cls._serialize_work_order_material_reservations(db, reservations)
        repaired_rows = await cls._repair_work_order_rows_part_names(db, [work_order_dict])
        return repaired_rows[0] if repaired_rows else work_order_dict

    @classmethod
    async def get_work_order_material_reservations_services(
        cls, db: AsyncSession, work_order_id: int, include_released: bool = True
    ) -> list[dict[str, Any]]:
        reservations = await WorkOrderMaterialReservationDao.get_by_work_order_ids(
            db, [work_order_id], include_released=include_released
        )
        return await cls._serialize_work_order_material_reservations(db, reservations)

    @classmethod
    async def get_work_order_execution_detail_services(
        cls, db: AsyncSession, work_order_id: int
    ) -> dict[str, Any] | None:
        await cls._ensure_execution_schema(db)
        await cls._ensure_work_order_material_action_table(db)
        work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        if not work_order:
            return None

        work_order_detail = await cls.get_work_order_detail_services(db, work_order_id)
        if not work_order_detail:
            return None

        report_rows = (
            await db.execute(
                select(WorkReport)
                .where(WorkReport.order_id == work_order_id)
                .order_by(WorkReport.id.desc())
            )
        ).scalars().all()
        work_reports = [
            WorkReportModel.model_validate(item).model_dump(by_alias=True)
            for item in report_rows
        ]

        reservations = list(work_order_detail.get('materialReservations') or [])
        reservation_summary = cls._build_material_reservation_summary(reservations)
        allocation_summary = await cls._get_work_order_allocation_status_summary(db, reservations)
        archive_snapshot = await cls._get_work_order_archive_snapshot(db, work_order_id)
        material_actions = await cls._list_work_order_material_actions(db, work_order_id)
        material_action_summary = cls._build_work_order_material_action_summary(reservations, material_actions)
        allocation_summary = cls._merge_material_action_issue_status(
            allocation_summary,
            material_action_summary,
            material_actions,
        )
        delete_policy = cls._evaluate_work_order_delete_policy(work_order, allocation_summary, archive_snapshot)
        work_order_detail['archivedAt'] = archive_snapshot.get('archivedAt')
        work_order_detail['archivedBy'] = archive_snapshot.get('archivedBy')
        work_order_detail['archivedByName'] = archive_snapshot.get('archivedByName')
        work_order_detail['archiveReason'] = archive_snapshot.get('archiveReason')

        return {
            'workOrder': work_order_detail,
            'currentNode': cls._resolve_work_order_execution_current_node(
                work_order=work_order,
                reservation_summary=reservation_summary,
                allocation_summary=allocation_summary,
                archive_snapshot=archive_snapshot,
            ),
            'nodeSummary': cls._build_work_order_execution_nodes(
                work_order=work_order,
                reservation_summary=reservation_summary,
                allocation_summary=allocation_summary,
                work_reports=work_reports,
                archive_snapshot=archive_snapshot,
                material_action_summary=material_action_summary,
            ),
            'materialReservationSummary': reservation_summary,
            'materialAllocationSummary': allocation_summary,
            'materialActions': material_actions,
            'materialActionSummary': material_action_summary,
            'workReports': work_reports,
            'actionState': cls._build_work_order_execution_action_state(
                work_order=work_order,
                allocation_summary=allocation_summary,
                delete_policy=delete_policy,
                archive_snapshot=archive_snapshot,
            ),
            'deletePolicy': delete_policy,
        }

    @classmethod
    async def get_work_order_electronic_order_services(
        cls,
        db: AsyncSession,
        work_order_id: int,
        *,
        operator_name: str | None = None,
        base_url: str | None = None,
    ) -> dict[str, Any] | None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        if not work_order:
            return None

        work_order_detail = await cls.get_work_order_detail_services(db, work_order_id)
        if not work_order_detail:
            return None

        process_operations = []
        process_id = cls._parse_int(work_order_detail.get('process_id'))
        if process_id is not None:
            process_operations = await ProcessDao.get_process_operations(db, process_id)
            part_context = (
                await PartDao.get_part_by_id(db, int(work_order.part_id))
                if getattr(work_order, 'part_id', None) is not None
                else work_order_detail
            )
            process_operations = ProgramSheetCheckService.enrich_operations(part_context or work_order_detail, process_operations)

        reservations = list(work_order_detail.get('materialReservations') or [])
        material_actions = await cls._list_work_order_material_actions(db, work_order_id)
        material_action_summary = cls._build_work_order_material_action_summary(reservations, material_actions)
        operation_rows = cls._build_electronic_order_operation_rows(process_operations)
        material_rows = await cls._build_electronic_order_material_rows(
            db,
            work_order_id,
            work_order_detail,
            material_actions=material_actions,
            action_summary=material_action_summary,
        )
        schedule_info = await cls._build_electronic_order_schedule_info(db, work_order, work_order_detail)
        site_record = await cls._build_electronic_order_site_record(db, work_order_id, work_order_detail)
        archive_snapshot = await cls._get_work_order_archive_snapshot(db, work_order_id)
        qr_code_url = cls._build_work_order_qr_code_url(work_order_id, base_url=base_url)

        work_order_header = cls._build_electronic_order_work_order_header(work_order_detail)
        work_order_header['planHours'] = cls._sum_electronic_order_operation_hours(operation_rows)
        production_record_rows = await cls._build_scan_schedule_record_rows(db, work_order_header)
        schedule_record_rows = await cls._build_electronic_order_schedule_summary_rows_from_operationplan(
            db,
            work_order_header,
        )
        schedule_record_rows = cls._append_electronic_order_quality_summary_row(
            schedule_record_rows,
            work_order_header,
            production_record_rows,
        )
        exception_record_rows = await cls._build_electronic_order_exception_record_rows(
            db,
            work_order,
            work_order_header,
        )
        return {
            'workOrder': work_order_header,
            'operationRows': operation_rows,
            'materialRows': material_rows,
            'materialActions': material_actions,
            'materialActionSummary': material_action_summary,
            'scheduleRecordRows': schedule_record_rows,
            'productionRecordRows': production_record_rows,
            'exceptionRecordRows': exception_record_rows,
            'scheduleInfo': schedule_info,
            'siteRecord': site_record,
            'archiveSnapshot': archive_snapshot,
            'qrCode': {
                'url': qr_code_url,
                'displayText': str(work_order_detail.get('order_no') or work_order_detail.get('orderNo') or work_order_id),
                'hint': '扫码查看工单详情',
            },
            'templateInfo': {
                'templateVersion': cls.ELECTRONIC_ORDER_TEMPLATE_VERSION,
                'generatedAt': datetime.now(),
                'generatedBy': operator_name,
            },
        }

    @classmethod
    async def export_work_order_electronic_order_services(
        cls,
        db: AsyncSession,
        work_order_id: int,
        *,
        operator_name: str | None = None,
        base_url: str | None = None,
        export_data: dict[str, Any] | None = None,
    ) -> tuple[bytes, str]:
        data = export_data if isinstance(export_data, dict) and export_data.get('workOrder') else None
        if data is None:
            data = await cls.get_work_order_electronic_order_services(
                db,
                work_order_id,
                operator_name=operator_name,
                base_url=base_url,
            )
        if not data:
            raise ServiceException(message='工单不存在，无法导出电子工单')
        data.setdefault('templateInfo', {})
        data['templateInfo']['generatedAt'] = datetime.now()
        data['templateInfo']['generatedBy'] = operator_name or data['templateInfo'].get('generatedBy')
        data['templateInfo']['templateVersion'] = data['templateInfo'].get(
            'templateVersion'
        ) or cls.ELECTRONIC_ORDER_TEMPLATE_VERSION
        template_type = str(data.get('templateType') or data.get('template_type') or 'production_traveler').strip()
        is_system_archive = template_type not in {'production_traveler', 'traveler', 'flow', 'production_flow'}
        if is_system_archive and (not data.get('productionRecordRows') or not data.get('exceptionRecordRows')):
            db_work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
            if db_work_order:
                work_order_header = data.get('workOrder') or {}
                if not work_order_header:
                    work_order_header = cls._build_electronic_order_work_order_header(
                        await cls.get_work_order_detail_services(db, work_order_id) or {}
                    )
                if not data.get('productionRecordRows'):
                    data['productionRecordRows'] = await cls._build_scan_schedule_record_rows(db, work_order_header)
                if not data.get('exceptionRecordRows'):
                    data['exceptionRecordRows'] = await cls._build_electronic_order_exception_record_rows(
                        db,
                        db_work_order,
                        work_order_header,
                    )
        if template_type in {'production_traveler', 'traveler', 'flow', 'production_flow'}:
            return cls._export_production_traveler_excel(data)
        return cls._export_electronic_order_excel(data)

    @classmethod
    async def get_work_order_scan_detail_services(
        cls,
        db: AsyncSession,
        work_order_id: int,
        *,
        base_url: str | None = None,
    ) -> dict[str, Any] | None:
        electronic_order = await cls.get_work_order_electronic_order_services(
            db,
            work_order_id,
            operator_name=None,
            base_url=base_url,
        )
        if not electronic_order:
            return None

        work_order = electronic_order.get('workOrder') or {}
        part_id = cls._parse_int(work_order.get('partId'))
        nc_attachments: list[dict[str, Any]] = []
        if part_id is not None:
            nc_attachments = await PartService.get_part_nc_program_attachments_services(db, part_id)

        operation_rows = list(electronic_order.get('operationRows') or [])
        material_rows = list(electronic_order.get('materialRows') or [])
        material_actions = list(electronic_order.get('materialActions') or [])
        material_action_summary = electronic_order.get('materialActionSummary') or {}
        schedule_rows = await cls._build_scan_schedule_record_rows(db, work_order)
        work_order_entity = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        exception_record_rows = await cls._build_electronic_order_exception_record_rows(
            db,
            work_order_entity,
            work_order,
        ) if work_order_entity else []

        return {
            'workOrder': work_order,
            'operationRows': operation_rows,
            'materialRows': material_rows,
            'materialActions': material_actions,
            'materialActionSummary': material_action_summary,
            'scheduleInfo': electronic_order.get('scheduleInfo') or {},
            'siteRecord': electronic_order.get('siteRecord') or {},
            'scheduleRecordRows': schedule_rows,
            'exceptionRecordRows': exception_record_rows,
            'ncAttachments': nc_attachments,
            'qrCode': electronic_order.get('qrCode') or {},
            'actionEntry': {
                'reportEnabled': False,
                'reportHint': '报工入口后续接入登录或工号确认后开放',
                'pcExecutionPath': f"/production/workOrder-execution/index/{work_order_id}",
            },
            'refreshedAt': datetime.now(),
        }

    @classmethod
    async def _build_scan_schedule_record_rows(
        cls,
        db: AsyncSession,
        work_order: dict[str, Any],
    ) -> list[dict[str, Any]]:
        rows = [
            *await cls._build_work_order_report_record_rows(db, work_order),
            *await cls._build_scan_schedule_record_rows_from_operationplan(db, work_order),
        ]
        rows.sort(key=lambda item: (str(item.get('reportTime') or ''), str(item.get('sourceType') or ''), int(item.get('sourceId') or 0)))
        for index, item in enumerate(rows, start=1):
            item['index'] = index
        return rows

    @classmethod
    async def _build_work_order_report_record_rows(
        cls,
        db: AsyncSession,
        work_order: dict[str, Any],
    ) -> list[dict[str, Any]]:
        work_order_id = cls._parse_int(work_order.get('id') or work_order.get('orderId') or work_order.get('order_id'))
        order_no = str(work_order.get('orderNo') or work_order.get('order_no') or '').strip()
        if work_order_id is None and not order_no:
            return []

        statement = select(WorkReport)
        if work_order_id is not None:
            statement = statement.where(WorkReport.order_id == work_order_id)
        else:
            statement = statement.where(WorkReport.order_no == order_no)
        statement = statement.order_by(WorkReport.created_at.asc(), WorkReport.id.asc())
        reports = (await db.execute(statement)).scalars().all()

        result: list[dict[str, Any]] = []
        for item in reports:
            report_type = int(getattr(item, 'report_type', 0) or 0)
            report_quantity = getattr(item, 'report_quantity', None)
            qualified_quantity = getattr(item, 'qualified_quantity', None)
            result.append(
                {
                    'index': len(result) + 1,
                    'sourceType': 'work_order',
                    'sourceId': getattr(item, 'id', None),
                    'reportTime': getattr(item, 'created_at', None) or getattr(item, 'start_time', None) or getattr(item, 'end_time', None) or '',
                    'reportType': report_type,
                    'reportTypeLabel': cls._work_order_report_type_label(report_type),
                    'operationName': '工单',
                    'faceDetail': '',
                    'operatorName': getattr(item, 'worker_name', None) or '',
                    'equipmentName': getattr(item, 'equipment_name', None) or '',
                    'actualHours': getattr(item, 'work_hours', None) if getattr(item, 'work_hours', None) is not None else '',
                    'actualQuantity': report_quantity if report_type in {2, 3, 5} and report_quantity is not None else '',
                    'qualifiedQuantity': qualified_quantity if report_type == 5 and qualified_quantity is not None else '',
                    'unqualifiedQuantity': getattr(item, 'unqualified_quantity', None) if report_type == 5 and getattr(item, 'unqualified_quantity', None) is not None else '',
                    'scheduleRemark': getattr(item, 'remark', None) or '',
                }
            )
        return result

    @classmethod
    async def _build_scan_schedule_record_rows_from_operationplan(
        cls,
        db: AsyncSession,
        work_order: dict[str, Any],
    ) -> list[dict[str, Any]]:
        rows = await ProcedureWorkReportDao.get_schedule_record_rows_by_work_order_no(
            db,
            str(work_order.get('orderNo') or work_order.get('order_no') or ''),
        )
        result: list[dict[str, Any]] = []
        for index, item in enumerate(rows, start=1):
            actual_quantity = item.get('actual_quantity')
            result.append(
                {
                    'index': index,
                    'sourceType': 'procedure',
                    'sourceId': item.get('id'),
                    'reportTime': item.get('report_time') or '',
                    'reportType': item.get('report_type') or '',
                    'reportTypeLabel': cls._procedure_report_type_label(item.get('report_type')),
                    'operationName': item.get('operation_name'),
                    'faceDetail': item.get('face_detail') or '',
                    'operatorName': item.get('operator_name') or '',
                    'equipmentName': item.get('equipment_name') or '',
                    'actualHours': item.get('actual_hours') if item.get('actual_hours') is not None else '',
                    'actualQuantity': actual_quantity if actual_quantity is not None else '',
                    'qualifiedQuantity': item.get('qualified_quantity') if item.get('qualified_quantity') is not None else '',
                    'reworkQuantity': item.get('rework_quantity') if item.get('rework_quantity') is not None else '',
                    'scrapQuantity': item.get('scrap_quantity') if item.get('scrap_quantity') is not None else '',
                    'qualityDispositionText': item.get('quality_disposition_text') or '',
                    'scheduleRemark': item.get('schedule_remark') or '',
                }
            )
        return result

    @classmethod
    async def _build_electronic_order_exception_record_rows(
        cls,
        db: AsyncSession,
        work_order_entity: Any,
        work_order: dict[str, Any],
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []

        reschedule_status = cls._parse_int(
            getattr(work_order_entity, 'reschedule_request_status', None)
            or work_order.get('rescheduleRequestStatus')
        )
        reschedule_reason = (
            getattr(work_order_entity, 'reschedule_request_reason', None)
            or work_order.get('rescheduleRequestReason')
        )
        reschedule_request_time = (
            getattr(work_order_entity, 'reschedule_request_time', None)
            or work_order.get('rescheduleRequestTime')
        )
        reschedule_processed_time = (
            getattr(work_order_entity, 'reschedule_processed_time', None)
            or work_order.get('rescheduleProcessedTime')
        )
        reschedule_processed_note = (
            getattr(work_order_entity, 'reschedule_processed_note', None)
            or work_order.get('rescheduleProcessedNote')
        )
        if reschedule_status is not None or reschedule_reason or reschedule_request_time or reschedule_processed_time:
            rows.append(
                {
                    'sourceType': 'reschedule',
                    'sourceId': getattr(work_order_entity, 'id', None) or work_order.get('id'),
                    'eventTime': reschedule_request_time or reschedule_processed_time,
                    'eventType': 'reschedule',
                    'eventTypeLabel': '重排申请',
                    'businessNo': work_order.get('orderNo') or getattr(work_order_entity, 'order_no', None),
                    'statusLabel': cls._reschedule_request_status_label(reschedule_status),
                    'description': reschedule_reason or '',
                    'handledAt': reschedule_processed_time,
                    'handledNote': reschedule_processed_note or '',
                    'remark': '',
                }
            )

        repair_order_id = cls._parse_int(
            getattr(work_order_entity, 'repair_order_id', None)
            or work_order.get('repairOrderId')
        )
        repair_order_no = str(
            getattr(work_order_entity, 'repair_order_no', None)
            or work_order.get('repairOrderNo')
            or ''
        ).strip()
        repair_order = None
        if repair_order_id is not None:
            repair_order = await RepairOrderDao.get_repair_order_by_id(db, repair_order_id)
        if repair_order is None and repair_order_no:
            repair_order = await RepairOrderDao.get_repair_order_by_no(db, repair_order_no)

        if repair_order is not None:
            rows.append(
                {
                    'sourceType': 'repair_order',
                    'sourceId': getattr(repair_order, 'id', None),
                    'eventTime': (
                        getattr(repair_order, 'submit_time', None)
                        or getattr(repair_order, 'created_at', None)
                    ),
                    'eventType': 'repair_order',
                    'eventTypeLabel': '整修单',
                    'businessNo': getattr(repair_order, 'repair_no', None),
                    'statusLabel': cls._repair_order_status_label(getattr(repair_order, 'status', None)),
                    'description': getattr(repair_order, 'abnormal_desc', None) or '',
                    'handledAt': (
                        getattr(repair_order, 'actual_finish_time', None)
                        or getattr(repair_order, 'closed_at', None)
                        or getattr(repair_order, 'archived_at', None)
                    ),
                    'handledNote': getattr(repair_order, 'close_reason', None) or '',
                    'remark': getattr(repair_order, 'remark', None) or '',
                }
            )
        elif repair_order_id is not None or repair_order_no:
            rows.append(
                {
                    'sourceType': 'repair_order',
                    'sourceId': repair_order_id,
                    'eventTime': getattr(work_order_entity, 'updated_at', None),
                    'eventType': 'repair_order',
                    'eventTypeLabel': '整修单',
                    'businessNo': repair_order_no,
                    'statusLabel': '已关联',
                    'description': '',
                    'handledAt': '',
                    'handledNote': '',
                    'remark': '',
                }
            )

        rows.sort(
            key=lambda item: (
                str(item.get('eventTime') or item.get('handledAt') or ''),
                str(item.get('sourceType') or ''),
                int(item.get('sourceId') or 0),
            )
        )
        for index, item in enumerate(rows, start=1):
            item['index'] = index
        return rows

    @staticmethod
    def _reschedule_request_status_label(value: Any) -> str:
        status_map = {1: '待处理', 2: '已处理'}
        try:
            return status_map.get(int(value), '已记录')
        except (TypeError, ValueError):
            return '已记录'

    @staticmethod
    def _repair_order_status_label(value: Any) -> str:
        status_map = {1: '草稿', 2: '待审批', 3: '处理中', 4: '待验收', 5: '已完成', 6: '已关闭'}
        try:
            return status_map.get(int(value), '已记录')
        except (TypeError, ValueError):
            return '已记录'

    @classmethod
    async def _build_electronic_order_schedule_summary_rows_from_operationplan(
        cls,
        db: AsyncSession,
        work_order: dict[str, Any],
    ) -> list[dict[str, Any]]:
        rows = await ProcedureWorkReportDao.get_schedule_summary_rows_by_work_order_no(
            db,
            str(work_order.get('orderNo') or work_order.get('order_no') or ''),
        )
        result: list[dict[str, Any]] = []
        for index, item in enumerate(rows, start=1):
            operation_name = item.get('operation_name') or ''
            face_detail = item.get('face_detail') or ''
            operation_status = cls._electronic_order_operation_record_status(item)
            result.append(
                {
                    'index': index,
                    'operationName': operation_name,
                    'faceDetail': face_detail,
                    'operationDisplayName': f'{operation_name}-{face_detail}' if face_detail else operation_name,
                    'operatorName': item.get('operator_name') or '',
                    'equipmentName': item.get('equipment_name') or '',
                    'actualStartTime': item.get('actual_start_time') or '',
                    'actualEndTime': item.get('actual_end_time') or '',
                    'plannedQuantity': item.get('planned_quantity'),
                    'actualQuantity': item.get('actual_quantity') if item.get('actual_quantity') is not None else '',
                    'qualifiedQuantity': item.get('qualified_quantity') if item.get('qualified_quantity') is not None else '',
                    'reworkQuantity': item.get('rework_quantity') if item.get('rework_quantity') is not None else '',
                    'scrapQuantity': item.get('scrap_quantity') if item.get('scrap_quantity') is not None else '',
                    'qualityDispositionText': item.get('quality_disposition_text') or '',
                    'latestReportType': item.get('latest_report_type') or '',
                    'operationplanStatus': item.get('operationplan_status') or '',
                    'status': operation_status,
                    'statusLabel': cls._electronic_order_operation_record_status_label(operation_status),
                    'scheduleRemark': item.get('schedule_remark') or '',
                }
            )
        return result

    @classmethod
    def _append_electronic_order_quality_summary_row(
        cls,
        rows: list[dict[str, Any]],
        work_order: dict[str, Any],
        production_record_rows: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        summary = cls._electronic_order_quality_summary(work_order, production_record_rows, rows)
        if not summary.get('inspected'):
            return rows

        quality_row = {
            'index': len(rows) + 1,
            'operationNo': 'QC',
            'operationName': '质检',
            'faceDetail': '',
            'operationDisplayName': '质检',
            'operatorName': summary.get('operatorName') or '',
            'inspectorName': summary.get('operatorName') or '',
            'equipmentName': '',
            'actualStartTime': summary.get('reportTime') or '',
            'actualEndTime': summary.get('reportTime') or '',
            'plannedQuantity': work_order.get('planQuantity'),
            'actualQuantity': summary.get('actualQuantity') or '',
            'qualifiedQuantity': summary.get('qualifiedQuantity') or '',
            'unqualifiedQuantity': summary.get('unqualifiedQuantity') or '',
            'reworkQuantity': summary.get('reworkQuantity') or '',
            'scrapQuantity': summary.get('scrapQuantity') or '',
            'qualityDispositionText': summary.get('qualityDispositionText') or '',
            'latestReportType': 'quality',
            'operationplanStatus': 'completed',
            'status': 'completed',
            'statusLabel': '已完成',
            'scheduleRemark': summary.get('scheduleRemark') or '',
        }

        for index, row in enumerate(rows):
            if cls._is_electronic_order_quality_operation_row(row):
                merged_row = {**row}
                for key, value in quality_row.items():
                    if merged_row.get(key) in (None, '') and value not in (None, ''):
                        merged_row[key] = value
                merged_row['status'] = 'completed'
                merged_row['statusLabel'] = '已完成'
                merged_row['latestReportType'] = merged_row.get('latestReportType') or 'quality'
                return [*rows[:index], merged_row, *rows[index + 1:]]

        return [*rows, quality_row]

    @classmethod
    def _is_electronic_order_quality_operation_row(cls, row: dict[str, Any]) -> bool:
        operation_no = str(row.get('operationNo') or row.get('operation_no') or '').strip().upper()
        operation_name = str(row.get('operationName') or row.get('operation_name') or '').strip()
        return operation_no == 'QC' or operation_name in {'质检', '检验', '检查'}

    @classmethod
    def _is_electronic_order_quality_record(cls, row: dict[str, Any]) -> bool:
        source_type = str(row.get('sourceType') or row.get('source_type') or '').strip().lower()
        report_type = str(row.get('reportType') or row.get('report_type') or row.get('latestReportType') or row.get('latest_report_type') or '').strip().lower()
        report_label = str(row.get('reportTypeLabel') or row.get('report_type_label') or '').strip()
        return (
            cls._is_electronic_order_quality_operation_row(row)
            or (source_type == 'work_order' and report_type == '5')
            or (source_type == 'work_order' and '质检' in report_label)
        )

    @classmethod
    def _electronic_order_quality_summary(
        cls,
        work_order: dict[str, Any],
        production_record_rows: list[dict[str, Any]],
        schedule_record_rows: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        production_quality_rows = [row for row in production_record_rows or [] if cls._is_electronic_order_quality_record(row)]
        schedule_quality_rows = [row for row in schedule_record_rows or [] if cls._is_electronic_order_quality_record(row)]
        quantity_rows = production_quality_rows or schedule_quality_rows

        def sum_quantity(field_name: str) -> float:
            total = 0.0
            for row in quantity_rows:
                total += cls._number_or_zero(row.get(field_name) or row.get(cls._camel_to_snake(field_name)))
            return total

        qualified_quantity = sum_quantity('qualifiedQuantity') or cls._number_or_zero(work_order.get('qualifiedQuantity'))
        unqualified_quantity = sum_quantity('unqualifiedQuantity') or cls._number_or_zero(work_order.get('unqualifiedQuantity'))
        rework_quantity = sum_quantity('reworkQuantity')
        scrap_quantity = sum_quantity('scrapQuantity')
        actual_quantity = (
            sum_quantity('actualQuantity')
            or qualified_quantity + unqualified_quantity + rework_quantity + scrap_quantity
            or cls._number_or_zero(work_order.get('completedQuantity'))
        )
        latest_row = quantity_rows[-1] if quantity_rows else {}
        inspected = bool(quantity_rows) or any(
            value > 0 for value in [qualified_quantity, unqualified_quantity, rework_quantity, scrap_quantity]
        ) or int(cls._number_or_zero(work_order.get('status'))) == 3

        return {
            'inspected': inspected,
            'actualQuantity': actual_quantity,
            'qualifiedQuantity': qualified_quantity,
            'unqualifiedQuantity': unqualified_quantity,
            'reworkQuantity': rework_quantity,
            'scrapQuantity': scrap_quantity,
            'operatorName': latest_row.get('operatorName') or latest_row.get('operator_name'),
            'reportTime': latest_row.get('reportTime') or latest_row.get('report_time'),
            'qualityDispositionText': latest_row.get('qualityDispositionText') or latest_row.get('quality_disposition_text'),
            'scheduleRemark': latest_row.get('scheduleRemark') or latest_row.get('schedule_remark'),
        }

    @classmethod
    def _electronic_order_has_process_exception(
        cls,
        work_order: dict[str, Any],
        exception_record_rows: list[dict[str, Any]],
    ) -> bool:
        return bool(
            exception_record_rows
            or cls._number_or_zero(work_order.get('abnormalStatus') or work_order.get('abnormal_status')) > 0
            or cls._number_or_zero(work_order.get('rescheduleRequestStatus') or work_order.get('reschedule_request_status')) > 0
            or work_order.get('repairOrderNo')
            or work_order.get('repair_order_no')
        )

    @staticmethod
    def _camel_to_snake(value: str) -> str:
        result = []
        for char in str(value or ''):
            if char.isupper() and result:
                result.append('_')
            result.append(char.lower())
        return ''.join(result)

    @classmethod
    def _electronic_order_operation_record_status(cls, item: dict[str, Any]) -> str:
        latest_report_type = str(item.get('latest_report_type') or '').strip().lower()
        if latest_report_type == 'quality':
            return 'completed'
        if latest_report_type == 'complete':
            return 'pending_quality'
        if latest_report_type in {'start', 'progress'}:
            return 'running'
        if latest_report_type == 'pause':
            return 'paused'
        if latest_report_type == 'sendback':
            return 'sendback'
        if latest_report_type == 'cancel':
            return 'canceled'
        if latest_report_type in {'outsource', 'outsourced'}:
            return 'outsourced'

        status = str(item.get('operationplan_status') or '').strip().lower()
        if status == 'completed':
            has_quality_result = any(
                cls._number_or_zero(item.get(field)) > 0
                for field in ('qualified_quantity', 'rework_quantity', 'scrap_quantity')
            )
            if has_quality_result:
                return 'completed'
            return 'pending_quality'
        if status == 'closed':
            return 'completed'
        if item.get('actual_start_time') not in (None, '') and item.get('actual_end_time') in (None, ''):
            return 'running'
        if status in {'confirmed', 'approved'}:
            return 'scheduled'
        return 'not_started'

    @staticmethod
    def _electronic_order_operation_record_status_label(status: str) -> str:
        return {
            'not_started': '未开始',
            'scheduled': '未开始',
            'running': '进行中',
            'paused': '暂停',
            'pending_quality': '待质检',
            'completed': '已完成',
            'sendback': '已派回',
            'canceled': '已取消',
            'outsourced': '已委外',
        }.get(status, '未开始')

    @staticmethod
    def _procedure_report_type_label(value: Any) -> str:
        normalized_value = str(value or '').strip().lower()
        if normalized_value == 'quality':
            return '工序质检'
        type_map = {
            'start': '工序开始',
            'progress': '工序进度',
            'complete': '工序完成',
            'pause': '工序暂停',
            'sendback': '工序派回',
            'cancel': '工序取消',
            'outsource': '工序委外',
        }
        return type_map.get(normalized_value, str(value or '').strip())

    @staticmethod
    def _work_order_report_type_label(value: Any) -> str:
        type_map = {
            1: '工单开工',
            2: '工单报工',
            3: '工单完工',
            4: '工单关闭',
            5: '工单质检',
        }
        try:
            return type_map.get(int(value), str(value or '').strip())
        except (TypeError, ValueError):
            return str(value or '').strip()

    @classmethod
    def _build_electronic_order_work_order_header(cls, work_order: dict[str, Any]) -> dict[str, Any]:
        process_name = work_order.get('process_name') or work_order.get('processName')
        display_process_name = cls._resolve_electronic_order_process_name(
            process_name,
            mold_no=work_order.get('mold_no') or work_order.get('moldNo'),
            part_no=work_order.get('part_no') or work_order.get('partNo'),
            part_name=work_order.get('part_name') or work_order.get('partName'),
        )
        return {
            'id': work_order.get('id'),
            'orderNo': work_order.get('order_no') or work_order.get('orderNo'),
            'projectNo': work_order.get('project_no') or work_order.get('projectNo'),
            'moldId': work_order.get('mold_id') or work_order.get('moldId'),
            'partId': work_order.get('part_id') or work_order.get('partId'),
            'moldNo': work_order.get('mold_no') or work_order.get('moldNo'),
            'moldName': work_order.get('mold_name') or work_order.get('moldName'),
            'partNo': work_order.get('part_no') or work_order.get('partNo'),
            'partName': work_order.get('part_name') or work_order.get('partName'),
            'processId': work_order.get('process_id') or work_order.get('processId'),
            'processName': display_process_name,
            'operationNo': work_order.get('operation_no') or work_order.get('operationNo'),
            'operationName': work_order.get('operation_name') or work_order.get('operationName'),
            'planQuantity': cls._number_or_zero(work_order.get('plan_quantity') or work_order.get('planQuantity')),
            'completedQuantity': cls._number_or_zero(work_order.get('completed_quantity') or work_order.get('completedQuantity')),
            'qualifiedQuantity': cls._number_or_zero(work_order.get('qualified_quantity') or work_order.get('qualifiedQuantity')),
            'unqualifiedQuantity': cls._number_or_zero(
                work_order.get('unqualified_quantity') or work_order.get('unqualifiedQuantity')
            ),
            'planHours': cls._number_or_zero(work_order.get('plan_hours') or work_order.get('planHours')),
            'reserveHours': cls._number_or_zero(work_order.get('reserve_hours') or work_order.get('reserveHours')),
            'actualHours': cls._number_or_zero(work_order.get('actual_hours') or work_order.get('actualHours')),
            'requiredEndTime': work_order.get('required_end_time') or work_order.get('requiredEndTime'),
            'planStartTime': work_order.get('plan_start_time') or work_order.get('planStartTime'),
            'planEndTime': work_order.get('plan_end_time') or work_order.get('planEndTime'),
            'scheduleNo': work_order.get('schedule_no') or work_order.get('scheduleNo'),
            'status': work_order.get('status'),
            'priority': work_order.get('priority'),
            'scheduleStatus': work_order.get('schedule_status') or work_order.get('scheduleStatus'),
            'abnormalStatus': work_order.get('abnormal_status') or work_order.get('abnormalStatus'),
            'repairOrderId': work_order.get('repair_order_id') or work_order.get('repairOrderId'),
            'repairOrderNo': work_order.get('repair_order_no') or work_order.get('repairOrderNo'),
            'rescheduleRequestStatus': work_order.get('reschedule_request_status') or work_order.get('rescheduleRequestStatus'),
            'rescheduleRequestReason': work_order.get('reschedule_request_reason') or work_order.get('rescheduleRequestReason'),
            'rescheduleRequestTime': work_order.get('reschedule_request_time') or work_order.get('rescheduleRequestTime'),
            'rescheduleProcessedTime': work_order.get('reschedule_processed_time') or work_order.get('rescheduleProcessedTime'),
            'rescheduleProcessedNote': work_order.get('reschedule_processed_note') or work_order.get('rescheduleProcessedNote'),
            'statusLabel': cls._work_order_status_label(work_order.get('status')),
            'scheduleStatusLabel': cls._schedule_status_label(work_order.get('schedule_status') or work_order.get('scheduleStatus')),
        }

    @classmethod
    def _resolve_electronic_order_process_name(
        cls,
        process_name: Any,
        *,
        mold_no: Any = None,
        part_no: Any = None,
        part_name: Any = None,
    ) -> str | None:
        text = str(process_name or '').strip()
        if text and '->' not in text and '→' not in text:
            return text
        label = ' / '.join(str(item).strip() for item in [mold_no, part_no, part_name] if str(item or '').strip())
        return f'{label} 工艺路线' if label else (text or None)

    @classmethod
    def _build_electronic_order_operation_rows(cls, process_operations: list[Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for index, operation in enumerate(process_operations or [], start=1):
            faces = list(getattr(operation, 'faces', None) or [])
            requires_program_sheet = int(getattr(operation, 'requires_program_sheet', 0) or 0) == 1
            program_status = cls._electronic_order_program_status(operation, None, requires_program_sheet)
            program_names = cls._join_program_names(getattr(operation, 'matched_program_names_by_code', None), None)
            if faces:
                for face_index, face in enumerate(faces, start=1):
                    face_requires_program = int(getattr(face, 'requires_program_sheet', 0) or 0) == 1
                    face_code = str(getattr(face, 'face_code', '') or '').strip()
                    rows.append(
                        {
                            'index': f'{index}.{face_index}',
                            'operationNo': getattr(operation, 'operation_no', None),
                            'operationName': getattr(operation, 'operation_name', None),
                            'faceCode': face_code,
                            'faceName': getattr(face, 'face_name', None),
                            'workContent': getattr(operation, 'description', None) or getattr(face, 'remark', None),
                            'planHours': cls._number_or_zero(getattr(face, 'plan_hours', None)),
                            'reserveHours': cls._number_or_zero(getattr(face, 'reserve_hours', None)),
                            'requiresProgramSheet': '是' if face_requires_program else ('是' if requires_program_sheet else '否'),
                            'programSheetName': cls._join_program_names(
                                getattr(operation, 'matched_program_names_by_code', None), face_code
                            ) or program_names,
                            'programStatus': cls._electronic_order_program_status(
                                operation, face_code, face_requires_program or requires_program_sheet
                            ),
                            'fileName': getattr(operation, 'program_sheet_file_name', None),
                            'remark': getattr(face, 'remark', None),
                        }
                    )
                continue

            rows.append(
                {
                    'index': str(index),
                    'operationNo': getattr(operation, 'operation_no', None),
                    'operationName': getattr(operation, 'operation_name', None),
                    'faceCode': None,
                    'faceName': None,
                    'workContent': getattr(operation, 'description', None),
                    'planHours': cls._number_or_zero(getattr(operation, 'hours', None)),
                    'reserveHours': cls._number_or_zero(getattr(operation, 'reserve_hours', None)),
                    'requiresProgramSheet': '是' if requires_program_sheet else '否',
                    'programSheetName': program_names,
                    'programStatus': program_status,
                    'fileName': getattr(operation, 'program_sheet_file_name', None),
                    'remark': getattr(operation, 'program_sheet_check_message', None),
                }
            )
        return rows

    @classmethod
    def _sum_electronic_order_operation_hours(cls, operation_rows: list[dict[str, Any]]) -> float:
        total = sum(
            cls._number_or_zero(item.get('planHours')) + cls._number_or_zero(item.get('reserveHours'))
            for item in operation_rows or []
        )
        return round(total, 3)

    @staticmethod
    def _join_distinct_text(values: list[Any]) -> str:
        result: list[str] = []
        for value in values:
            for item in str(value or '').split('、'):
                text_value = item.strip()
                if text_value and text_value not in result:
                    result.append(text_value)
        return '、'.join(result)

    @staticmethod
    def _sum_optional_numbers(values: list[Any]) -> float | str:
        has_number = False
        total = 0.0
        for value in values:
            if value in (None, ''):
                continue
            try:
                total += float(value)
                has_number = True
            except (TypeError, ValueError):
                continue
        if not has_number:
            return ''
        return round(total, 3)

    @staticmethod
    def _max_optional_numbers(values: list[Any]) -> float | str:
        numeric_values: list[float] = []
        for value in values:
            if value in (None, ''):
                continue
            try:
                numeric_values.append(float(value))
            except (TypeError, ValueError):
                continue
        if not numeric_values:
            return ''
        result = max(numeric_values)
        return int(result) if result.is_integer() else round(result, 3)

    @staticmethod
    def _min_optional_datetimes(values: list[Any]) -> Any:
        normalized_values = [value for value in values if value not in (None, '')]
        if not normalized_values:
            return ''
        return min(normalized_values, key=lambda value: str(value))

    @staticmethod
    def _max_optional_datetimes(values: list[Any]) -> Any:
        normalized_values = [value for value in values if value not in (None, '')]
        if not normalized_values:
            return ''
        return max(normalized_values, key=lambda value: str(value))

    @classmethod
    def _aggregate_electronic_order_schedule_record_rows(cls, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        row_map: dict[str, dict[str, Any]] = {}
        for item in rows or []:
            operation_key = str(item.get('operationName') or item.get('operationNo') or item.get('index') or '').strip()
            if not operation_key:
                continue
            if operation_key not in row_map:
                row_map[operation_key] = {
                    **item,
                    'index': len(row_map) + 1,
                    'operatorName': cls._join_distinct_text([item.get('operatorName')]),
                    'equipmentName': cls._join_distinct_text([item.get('equipmentName')]),
                    'actualHours': cls._sum_optional_numbers([item.get('actualHours')]),
                    'actualStartTime': cls._min_optional_datetimes([item.get('actualStartTime')]),
                    'actualEndTime': cls._max_optional_datetimes([item.get('actualEndTime')]),
                    'plannedQuantity': cls._max_optional_numbers([item.get('plannedQuantity')]),
                    'actualQuantity': cls._max_optional_numbers([item.get('actualQuantity')]),
                    'qualifiedQuantity': cls._max_optional_numbers([item.get('qualifiedQuantity')]),
                    'reworkQuantity': cls._max_optional_numbers([item.get('reworkQuantity')]),
                    'scrapQuantity': cls._max_optional_numbers([item.get('scrapQuantity')]),
                    'scheduleRemark': cls._join_distinct_text([item.get('scheduleRemark')]),
                }
                continue

            target = row_map[operation_key]
            target['operatorName'] = cls._join_distinct_text([target.get('operatorName'), item.get('operatorName')])
            target['equipmentName'] = cls._join_distinct_text([target.get('equipmentName'), item.get('equipmentName')])
            target['actualHours'] = cls._sum_optional_numbers([target.get('actualHours'), item.get('actualHours')])
            target['actualStartTime'] = cls._min_optional_datetimes([target.get('actualStartTime'), item.get('actualStartTime')])
            target['actualEndTime'] = cls._max_optional_datetimes([target.get('actualEndTime'), item.get('actualEndTime')])
            target['plannedQuantity'] = cls._max_optional_numbers([target.get('plannedQuantity'), item.get('plannedQuantity')])
            target['actualQuantity'] = cls._max_optional_numbers([target.get('actualQuantity'), item.get('actualQuantity')])
            target['qualifiedQuantity'] = cls._max_optional_numbers([target.get('qualifiedQuantity'), item.get('qualifiedQuantity')])
            target['reworkQuantity'] = cls._max_optional_numbers([target.get('reworkQuantity'), item.get('reworkQuantity')])
            target['scrapQuantity'] = cls._max_optional_numbers([target.get('scrapQuantity'), item.get('scrapQuantity')])
            target['scheduleRemark'] = cls._join_distinct_text([target.get('scheduleRemark'), item.get('scheduleRemark')])
        return list(row_map.values())

    @classmethod
    def _build_electronic_order_schedule_record_rows(
        cls,
        operation_rows: list[dict[str, Any]],
        work_order: dict[str, Any],
        schedule_info: dict[str, Any],
        site_record: dict[str, Any],
    ) -> list[dict[str, Any]]:
        row_map: dict[str, dict[str, Any]] = {}
        for item in operation_rows or []:
            operation_key = str(item.get('operationName') or item.get('operationNo') or item.get('index') or '').strip()
            if not operation_key:
                continue
            if operation_key not in row_map:
                row_map[operation_key] = {
                    'index': len(row_map) + 1,
                    'operationName': item.get('operationName'),
                    'operatorName': schedule_info.get('workerName') or site_record.get('operatorName') or '',
                    'equipmentName': schedule_info.get('equipmentName') or '',
                    'actualHours': '',
                    'actualStartTime': '',
                    'plannedQuantity': work_order.get('planQuantity'),
                    'actualQuantity': '',
                    'actualEndTime': '',
                    'qualifiedQuantity': '',
                    'reworkQuantity': '',
                    'scrapQuantity': '',
                    'scheduleRemark': '',
                }
        return list(row_map.values())

    @classmethod
    async def _build_electronic_order_material_rows(
        cls,
        db: AsyncSession,
        work_order_id: int,
        work_order_detail: dict[str, Any],
        material_actions: list[dict[str, Any]] | None = None,
        action_summary: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        reservations = list(work_order_detail.get('materialReservations') or [])
        material_actions = material_actions if material_actions is not None else await cls._list_work_order_material_actions(db, work_order_id)
        action_summary = action_summary or cls._build_work_order_material_action_summary(reservations, material_actions)
        balance_map = {
            int(item.get('reservationId')): item
            for item in action_summary.get('reservationBalances', [])
            if item.get('reservationId') is not None
        }
        rows: list[dict[str, Any]] = []
        for index, reservation in enumerate(reservations, start=1):
            reservation_id = reservation.get('id')
            balance = balance_map.get(int(reservation_id), {}) if reservation_id is not None else {}
            reservation_actions = [
                action
                for action in material_actions
                if reservation_id is not None and str(action.get('reservationId')) == str(reservation_id)
            ]
            reserved_quantity = cls._number_or_zero(reservation.get('reservedQuantity'))
            released_quantity = cls._number_or_zero(reservation.get('releasedQuantity'))
            active_reserved_quantity = max(reserved_quantity - released_quantity, 0)
            issue_quantity = cls._number_or_zero(balance.get('issueQuantity')) + cls._number_or_zero(
                balance.get('supplementQuantity')
            )
            rows.append(
                {
                    'index': index,
                    'reservationId': reservation_id,
                    'materialNo': reservation.get('materialNo'),
                    'materialName': reservation.get('materialName') or reservation.get('targetDisplayName'),
                    'specification': reservation.get('targetDisplayName'),
                    'requiredQuantity': reserved_quantity,
                    'reservedQuantity': round(active_reserved_quantity, 3),
                    'issuedQuantity': round(issue_quantity, 3),
                    'issueCapacity': round(cls._number_or_zero(balance.get('issueCapacity')), 3),
                    'issuedBalance': round(cls._number_or_zero(balance.get('issuedBalance')), 3),
                    'returnQuantity': round(cls._number_or_zero(balance.get('returnQuantity')), 3),
                    'supplementQuantity': round(cls._number_or_zero(balance.get('supplementQuantity')), 3),
                    'lossQuantity': round(cls._number_or_zero(balance.get('lossQuantity')), 3),
                    'batchNo': reservation.get('batchNo'),
                    'warehouse': cls._resolve_material_action_warehouse(material_actions, reservation_id),
                    'issuedAt': cls._resolve_latest_material_action_time(reservation_actions, {'issue', 'supplement'}),
                    'returnedAt': cls._resolve_latest_material_action_time(reservation_actions, {'return'}),
                    'lastActionAt': cls._resolve_latest_material_action_time(reservation_actions),
                    'status': cls._material_usage_status(reservation, balance),
                    'remark': reservation.get('releaseReason') or reservation.get('allocationSourceLabel'),
                }
            )
        return rows

    @classmethod
    async def _build_electronic_order_schedule_info(
        cls, db: AsyncSession, work_order: WorkOrder, work_order_detail: dict[str, Any]
    ) -> dict[str, Any]:
        detail = None
        schedule_id = cls._parse_int(getattr(work_order, 'schedule_id', None))
        operation_id = cls._parse_int(getattr(work_order, 'operation_id', None))
        if schedule_id is not None:
            conditions = [
                ProductionScheduleDetail.schedule_id == schedule_id,
                ProductionScheduleDetail.is_deleted == 0,
            ]
            part_id = cls._parse_int(getattr(work_order, 'part_id', None))
            if part_id is not None:
                conditions.append(ProductionScheduleDetail.part_id == part_id)
            if operation_id is not None:
                conditions.append(ProductionScheduleDetail.operation_id == operation_id)
            result = await db.execute(
                select(ProductionScheduleDetail).where(*conditions).order_by(ProductionScheduleDetail.id.desc()).limit(1)
            )
            detail = result.scalars().first()

        return {
            'scheduleNo': work_order_detail.get('schedule_no') or work_order_detail.get('scheduleNo') or '待排产',
            'equipmentName': getattr(detail, 'equipment_name', None) if detail else None,
            'workerName': getattr(detail, 'worker_name', None) if detail else None,
            'plannedStartTime': getattr(detail, 'planned_start_time', None) if detail else getattr(work_order, 'plan_start_time', None),
            'plannedEndTime': getattr(detail, 'planned_end_time', None) if detail else getattr(work_order, 'plan_end_time', None),
            'status': getattr(detail, 'status', None) if detail else ('scheduled' if schedule_id is not None else 'pending'),
            'remark': getattr(detail, 'remark', None) if detail else getattr(work_order, 'remark', None),
        }

    @classmethod
    async def _build_electronic_order_site_record(
        cls, db: AsyncSession, work_order_id: int, work_order_detail: dict[str, Any]
    ) -> dict[str, Any]:
        report_rows = (
            await db.execute(select(WorkReport).where(WorkReport.order_id == work_order_id).order_by(WorkReport.id.desc()))
        ).scalars().all()
        quality_reports = [item for item in report_rows if int(getattr(item, 'report_type', 0) or 0) == 5]
        latest_quality = quality_reports[0] if quality_reports else None
        return {
            'actualStartTime': work_order_detail.get('actual_start_time') or work_order_detail.get('actualStartTime'),
            'actualEndTime': work_order_detail.get('actual_end_time') or work_order_detail.get('actualEndTime'),
            'completedQuantity': cls._number_or_zero(
                work_order_detail.get('completed_quantity') or work_order_detail.get('completedQuantity')
            ),
            'qualifiedQuantity': cls._number_or_zero(
                work_order_detail.get('qualified_quantity') or work_order_detail.get('qualifiedQuantity')
            ),
            'unqualifiedQuantity': cls._number_or_zero(
                work_order_detail.get('unqualified_quantity') or work_order_detail.get('unqualifiedQuantity')
            ),
            'qualityResult': '已质检' if latest_quality else '待质检/未质检',
            'operatorSignature': '',
            'inspectorSignature': '',
            'productionConfirm': '',
            'remark': '',
        }

    @staticmethod
    def _build_work_order_qr_code_url(work_order_id: int, *, base_url: str | None = None) -> str:
        path = f'/scan/work-order/{work_order_id}'
        normalized_base = str(base_url or '').strip().rstrip('/')
        return f'{normalized_base}{path}' if normalized_base else path

    @staticmethod
    def _build_qr_code_image(value: str) -> io.BytesIO | None:
        text = str(value or '').strip()
        if not text:
            return None
        try:
            import qrcode
        except ImportError:
            return None

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=2,
        )
        qr.add_data(text)
        qr.make(fit=True)
        image = qr.make_image(fill_color='black', back_color='white')
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        return buffer

    @staticmethod
    def _number_or_zero(value: Any) -> float:
        try:
            if value is None or value == '':
                return 0
            return float(value)
        except (TypeError, ValueError):
            return 0

    @classmethod
    def _format_excel_value(cls, value: Any) -> str:
        if value is None:
            return ''
        if isinstance(value, datetime):
            if value.tzinfo is not None:
                value = value.astimezone(timezone(timedelta(hours=8))).replace(tzinfo=None)
            return value.strftime('%Y-%m-%d %H:%M:%S')
        if isinstance(value, date):
            return value.strftime('%Y-%m-%d')
        if isinstance(value, str):
            text_value = value.strip()
            parsed_value = cls._parse_excel_datetime_string(text_value)
            if parsed_value is not None:
                return parsed_value.strftime('%Y-%m-%d %H:%M:%S')
            return text_value
        if isinstance(value, float):
            return str(int(value)) if value.is_integer() else str(round(value, 3))
        return str(value)

    @staticmethod
    def _parse_excel_datetime_string(value: str) -> datetime | None:
        if not value or ('T' not in value and ':' not in value):
            return None
        normalized_value = value.replace('Z', '+00:00')
        try:
            parsed_value = datetime.fromisoformat(normalized_value)
        except ValueError:
            try:
                parsed_value = datetime.fromisoformat(normalized_value.replace(' ', 'T', 1))
            except ValueError:
                return None
        if parsed_value.tzinfo is not None:
            parsed_value = parsed_value.astimezone(timezone(timedelta(hours=8))).replace(tzinfo=None)
        return parsed_value

    @staticmethod
    def _work_order_status_label(value: Any) -> str:
        status_map = {0: '待开工', 1: '进行中', 2: '暂停', 3: '已完成', 4: '已关闭', 5: '待质检'}
        try:
            return status_map.get(int(value), '未设置')
        except (TypeError, ValueError):
            return '未设置'

    @staticmethod
    def _schedule_status_label(value: Any) -> str:
        status_map = {0: '待排产', 1: '已排产', 2: '排产失败'}
        try:
            return status_map.get(int(value), '待排产')
        except (TypeError, ValueError):
            return '待排产'

    @staticmethod
    def _join_program_names(program_map: Any, face_code: str | None) -> str:
        if not isinstance(program_map, dict):
            return ''
        if face_code:
            values = program_map.get(face_code) or program_map.get(str(face_code).upper()) or []
            return '、'.join([str(item) for item in values if str(item or '').strip()])
        names: list[str] = []
        for values in program_map.values():
            if isinstance(values, list):
                names.extend([str(item) for item in values if str(item or '').strip()])
        return '、'.join(dict.fromkeys(names))

    @staticmethod
    def _electronic_order_program_status(operation: Any, face_code: str | None, requires_program_sheet: bool) -> str:
        if not requires_program_sheet:
            return '不涉及'
        status = str(getattr(operation, 'operation_status', '') or '').strip()
        missing_map = getattr(operation, 'missing_program_names_by_code', None)
        if face_code and isinstance(missing_map, dict) and missing_map.get(face_code):
            return '缺失'
        if status == 'missing_program':
            return '缺失'
        return '已齐套'

    @staticmethod
    def _resolve_material_action_warehouse(material_actions: list[dict[str, Any]], reservation_id: Any) -> str | None:
        if reservation_id is None:
            return None
        reservation_key = str(reservation_id)
        for action in material_actions:
            if str(action.get('reservationId')) == reservation_key and action.get('warehouse'):
                return action.get('warehouse')
        return None

    @staticmethod
    def _resolve_latest_material_action_time(
        material_actions: list[dict[str, Any]],
        action_types: set[str] | None = None,
    ) -> Any:
        action_type_set = {str(item) for item in action_types} if action_types else None
        action_times = [
            action.get('createdAt')
            for action in material_actions
            if action.get('createdAt') and (action_type_set is None or str(action.get('actionType') or '') in action_type_set)
        ]
        return max(action_times) if action_times else None

    @classmethod
    def _material_usage_status(cls, reservation: dict[str, Any], balance: dict[str, Any]) -> str:
        if int(reservation.get('reservationStatus') or 0) != 0:
            return '已释放'
        reserved_quantity = cls._number_or_zero(reservation.get('reservedQuantity')) - cls._number_or_zero(
            reservation.get('releasedQuantity')
        )
        issued_quantity = cls._number_or_zero(balance.get('issueQuantity')) + cls._number_or_zero(
            balance.get('supplementQuantity')
        )
        if reserved_quantity <= 0:
            return '未预占'
        if issued_quantity <= 0:
            return '已预占'
        if issued_quantity < reserved_quantity:
            return '部分领料'
        return '已领料'

    @classmethod
    def _export_production_traveler_excel(cls, data: dict[str, Any]) -> tuple[bytes, str]:
        wb = Workbook()
        ws = wb.active
        ws.title = '生产流转单'

        thin = Side(style='thin', color='A9B7C8')
        medium = Side(style='medium', color='4B5563')
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        medium_border = Border(left=medium, right=medium, top=medium, bottom=medium)
        blue_fill = PatternFill('solid', fgColor='DDEBF7')
        header_fill = PatternFill('solid', fgColor='2F75B5')
        section_fill = PatternFill('solid', fgColor='C6EFCE')
        status_done_fill = PatternFill('solid', fgColor='C6EFCE')
        status_pending_fill = PatternFill('solid', fgColor='FFF2CC')
        normal_font = Font(name='Microsoft YaHei', size=10)
        bold_font = Font(name='Microsoft YaHei', size=10, bold=True)
        title_font = Font(name='Microsoft YaHei', size=18, bold=True)
        white_bold_font = Font(name='Microsoft YaHei', size=10, bold=True, color='FFFFFF')

        total_cols = 20
        for col, width in enumerate(
            [6.38, 10, 10, 10, 16.88, 10, 10, 10, 10, 10, 13.88, 10, 9.5, 10, 10, 11.38, 15.0, 14.25, 12.8, 15.0],
            start=1,
        ):
            ws.column_dimensions[get_column_letter(col)].width = width
        for row_index, height in {
            1: 28, 2: 25, 3: 25, 4: 25, 5: 25, 6: 25,
            7: 20, 8: 22, 11: 20, 12: 24, 23: 20, 24: 25,
            25: 25, 26: 20, 27: 25, 28: 25, 29: 22,
        }.items():
            ws.row_dimensions[row_index].height = height
        for row_index in range(9, 23):
            ws.row_dimensions[row_index].height = 28

        ws.sheet_view.showGridLines = False
        ws.freeze_panes = None
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = 'landscape'
        ws.page_setup.paperSize = ws.PAPERSIZE_A3
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 1
        ws.page_margins.left = 0.15
        ws.page_margins.right = 0.15
        ws.page_margins.top = 0.2
        ws.page_margins.bottom = 0.2
        ws.page_margins.header = 0.05
        ws.page_margins.footer = 0.05

        def apply_border(start_row: int, start_col: int, end_row: int, end_col: int, cell_border: Border = border) -> None:
            for row in range(start_row, end_row + 1):
                for col in range(start_col, end_col + 1):
                    ws.cell(row=row, column=col).border = cell_border

        def merge(
            start_row: int,
            start_col: int,
            end_row: int,
            end_col: int,
            value: Any = '',
            *,
            fill: PatternFill | None = None,
            font: Font | None = None,
            align: str = 'center',
            cell_border: Border = border,
        ):
            ws.merge_cells(start_row=start_row, start_column=start_col, end_row=end_row, end_column=end_col)
            cell = ws.cell(row=start_row, column=start_col, value=value)
            cell.font = font or normal_font
            cell.alignment = Alignment(horizontal=align, vertical='center', wrap_text=True)
            if fill is not None:
                cell.fill = fill
            apply_border(start_row, start_col, end_row, end_col, cell_border)
            return cell

        def text_value(value: Any) -> str:
            return cls._format_excel_value(value)

        def first_text(*values: Any) -> str:
            for value in values:
                text = str(cls._format_excel_value(value) or '').strip()
                if text:
                    return text
            return ''

        def join_distinct_text(*values: Any) -> str:
            result: list[str] = []
            for value in values:
                text = str(cls._format_excel_value(value) or '').strip()
                if not text:
                    continue
                text = ' '.join(text.split())
                if text and text not in result:
                    result.append(text)
            return '；'.join(result)

        def compact_number_text(value: Any) -> str:
            if value in (None, ''):
                return ''
            try:
                number = Decimal(str(value))
            except Exception:
                return text_value(value)
            if number == number.to_integral_value():
                return str(int(number))
            return format(number.normalize(), 'f').rstrip('0').rstrip('.')

        def first_not_blank(*values: Any) -> Any:
            for value in values:
                if value not in (None, ''):
                    return value
            return ''

        work_order = data.get('workOrder') or {}
        template_info = data.get('templateInfo') or {}
        schedule_info = data.get('scheduleInfo') or {}
        qr_code = data.get('qrCode') or {}
        operation_rows = list(data.get('operationRows') or [])
        material_rows = list(data.get('materialRows') or [])
        production_record_rows = list(data.get('productionRecordRows') or [])
        exception_record_rows = list(data.get('exceptionRecordRows') or [])
        schedule_record_rows = list(data.get('scheduleRecordRows') or [])
        schedule_record_rows = cls._append_electronic_order_quality_summary_row(
            schedule_record_rows,
            work_order,
            production_record_rows,
        )
        quality_summary = cls._electronic_order_quality_summary(work_order, production_record_rows, schedule_record_rows)

        def unique_record_keys(values: list[Any]) -> list[str]:
            keys: list[str] = []
            for value in values:
                text = str(value or '').strip()
                if text and text not in keys:
                    keys.append(text)
            return keys

        def face_record_keys(row: dict[str, Any]) -> list[str]:
            return unique_record_keys([row.get('faceDetail'), row.get('faceName'), row.get('faceCode')])

        def operation_record_keys(row: dict[str, Any]) -> list[str]:
            face_keys = face_record_keys(row)
            base_keys = unique_record_keys([row.get('operationName'), row.get('operationNo')])
            strict_keys: list[Any] = [row.get('operationDisplayName')]
            strict_keys.extend(f'{base_key}-{face_key}' for base_key in base_keys for face_key in face_keys)
            fallback_keys = (
                []
                if face_keys or cls._is_electronic_order_quality_operation_row(row)
                else [row.get('operationNo'), row.get('operationName'), row.get('index')]
            )
            return unique_record_keys([*strict_keys, *fallback_keys])

        schedule_record_map: dict[str, dict[str, Any]] = {}
        for record in schedule_record_rows:
            for key in operation_record_keys(record):
                if key not in schedule_record_map:
                    schedule_record_map[key] = record

        def operation_record(operation: dict[str, Any]) -> dict[str, Any]:
            for key in operation_record_keys(operation):
                if key in schedule_record_map:
                    return schedule_record_map[key]
            return {}

        def operation_status(record: dict[str, Any]) -> str:
            status_label = str(record.get('statusLabel') or '').strip()
            if status_label:
                return status_label
            if any(record.get(key) not in (None, '') for key in ['actualQuantity', 'qualifiedQuantity', 'actualEndTime']):
                return '已完成'
            return '未开始'

        def is_quality_disposition_remark(value: Any) -> bool:
            text = str(cls._format_excel_value(value) or '').strip()
            if not text:
                return False
            return any(keyword in text for keyword in ('质检失败', '质量异常', '异常ID=', '返修测试', '报废测试', '报废补做'))

        def operation_remark_text(operation: dict[str, Any], record: dict[str, Any]) -> str:
            if cls._is_electronic_order_quality_operation_row(operation):
                return ''
            remark = record.get('scheduleRemark')
            return '' if is_quality_disposition_remark(remark) else remark

        def quality_remark_text() -> str:
            def row_remark(row: dict[str, Any]) -> str:
                return first_text(
                    row.get('scheduleRemark'),
                    row.get('schedule_remark'),
                    row.get('qualityRemark'),
                    row.get('quality_remark'),
                    row.get('qualityReason'),
                    row.get('quality_reason'),
                    row.get('remark'),
                    row.get('qualityDispositionText'),
                    row.get('quality_disposition_text'),
                )

            quality_rows = [
                row for row in [*production_record_rows, *schedule_record_rows] if cls._is_electronic_order_quality_record(row)
            ]
            for row in quality_rows:
                remark = row_remark(row)
                if remark:
                    return remark
            return ''

        primary_material = material_rows[0] if material_rows else {}
        material_name = first_text(primary_material.get('materialName'))
        material_spec = first_text(primary_material.get('specification'))
        title_suffix = first_text(work_order.get('orderNo'), work_order.get('partNo'), work_order.get('moldNo'))
        process_requirement = join_distinct_text(
            work_order.get('qualityRequirement'),
            work_order.get('technicalRequirement'),
            work_order.get('remark'),
            *[operation.get('workContent') for operation in operation_rows],
        )

        def export_qr_image_source() -> io.BytesIO | None:
            return cls._build_qr_code_image(qr_code.get('url'))

        merge(1, 1, 1, 4, 'RUILIJIE Metal', font=title_font)
        merge(1, 5, 1, 18, f'生产流转单-{title_suffix}' if title_suffix else '生产流转单', font=title_font)
        merge(1, 19, 6, 20, '', cell_border=medium_border)
        qr_image_source = export_qr_image_source()
        if qr_image_source is not None:
            qr_image = OpenpyxlImage(qr_image_source)
            qr_image.width = 197
            qr_image.height = 197
            qr_image.anchor = OneCellAnchor(
                _from=AnchorMarker(col=18, row=0, colOff=120000, rowOff=40000),
                ext=XDRPositiveSize2D(cx=1872000, cy=1872000),
            )
            ws.add_image(qr_image)
        else:
            ws.cell(row=1, column=19, value='二维码')
            ws.cell(row=1, column=19).font = bold_font
            ws.cell(row=1, column=19).alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

        # Header fields follow the manually confirmed production traveler template.
        merge(2, 1, 2, 2, '工单号', fill=blue_fill, font=bold_font)
        merge(2, 3, 2, 4, text_value(work_order.get('orderNo')))
        merge(2, 5, 2, 6, '项目号', fill=blue_fill, font=bold_font)
        merge(2, 7, 2, 8, text_value(work_order.get('projectNo')))
        merge(2, 9, 2, 10, '模具号', fill=blue_fill, font=bold_font)
        merge(2, 11, 2, 12, text_value(work_order.get('moldNo')))
        merge(2, 13, 2, 14, '零件号', fill=blue_fill, font=bold_font)
        merge(2, 15, 2, 16, text_value(work_order.get('partNo')))
        merge(2, 17, 2, 17, '零件名称', fill=blue_fill, font=bold_font)
        merge(2, 18, 2, 18, text_value(work_order.get('partName')))

        merge(3, 1, 3, 2, '图纸版本', fill=blue_fill, font=bold_font)
        merge(3, 3, 3, 4, text_value(work_order.get('drawingVersion')))
        merge(3, 5, 3, 6, '材料', fill=blue_fill, font=bold_font)
        merge(3, 7, 3, 8, material_name)
        merge(3, 9, 3, 10, '数量', fill=blue_fill, font=bold_font)
        merge(3, 11, 3, 12, text_value(work_order.get('planQuantity')))
        merge(3, 13, 3, 14, '毛坯规格', fill=blue_fill, font=bold_font)
        merge(3, 15, 3, 16, material_spec)
        merge(3, 17, 3, 17, '派工人', fill=blue_fill, font=bold_font)
        merge(3, 18, 3, 18, first_text(schedule_info.get('workerName'), work_order.get('workerName'), template_info.get('generatedBy')))

        merge(4, 1, 4, 2, '派工日期', fill=blue_fill, font=bold_font)
        merge(4, 3, 4, 4, text_value(template_info.get('generatedAt')))
        merge(4, 5, 4, 6, '要求完成', fill=blue_fill, font=bold_font)
        merge(4, 7, 4, 8, text_value(work_order.get('requiredEndTime')))
        merge(4, 9, 4, 10, '整修单号', fill=blue_fill, font=bold_font)
        merge(4, 11, 4, 12, text_value(work_order.get('repairOrderNo') or '无'))
        merge(4, 13, 4, 14, '优先级', fill=blue_fill, font=bold_font)
        merge(4, 15, 4, 16, text_value(work_order.get('priority')))
        merge(4, 17, 4, 18, '')

        merge(5, 1, 5, 2, '附件', fill=blue_fill, font=bold_font)
        merge(5, 3, 5, 18, '')

        merge(6, 1, 6, 2, '加工/质量要求', fill=blue_fill, font=bold_font)
        merge(
            6,
            3,
            6,
            18,
            process_requirement,
        )

        merge(7, 1, 7, 20, '一、物料确认', fill=section_fill, font=bold_font)
        material_headers = ['序号', '物料编号', '物料名称', '规格/用途', '材质', '需求', '实领', '批次号', '仓库/库位', '领料人', '确认人', '领料日期', '备注']
        material_spans = [(1, 1), (2, 3), (4, 4), (5, 7), (8, 8), (9, 9), (10, 10), (11, 12), (13, 14), (15, 15), (16, 16), (17, 17), (18, 20)]
        for (start_col, end_col), header in zip(material_spans, material_headers):
            merge(8, start_col, 8, end_col, header, fill=header_fill, font=white_bold_font)
        display_material_rows = (material_rows[:1] if material_rows else []) + [{}]
        for row_index, material in enumerate(display_material_rows, start=9):
            ws.row_dimensions[row_index].height = 28
            values = (
                [
                    material.get('index') or row_index - 8,
                    material.get('materialNo'),
                    material.get('materialName'),
                    material.get('specification'),
                    material.get('materialName'),
                    material.get('requiredQuantity'),
                    material.get('issuedQuantity'),
                    material.get('batchNo'),
                    material.get('warehouse'),
                    material.get('issuerName'),
                    material.get('confirmerName'),
                    material.get('issuedAt'),
                    first_text(material.get('status'), material.get('remark')),
                ]
                if material
                else [''] * len(material_spans)
            )
            for (start_col, end_col), value in zip(material_spans, values):
                merge(row_index, start_col, row_index, end_col, text_value(value))

        process_section_row = 9 + len(display_material_rows)
        process_header_row = process_section_row + 1
        first_process_row = process_header_row + 1
        ws.row_dimensions[process_section_row].height = 20
        ws.row_dimensions[process_header_row].height = 24
        merge(process_section_row, 1, process_section_row, 20, '二、工序流转与报工记录', fill=section_fill, font=bold_font)
        process_headers = [
            ('序号', 1, 1), ('工序编号', 2, 2), ('工序', 3, 3), ('面/部位', 4, 4),
            ('工艺要求', 5, 5), ('计划h', 6, 6), ('实际设备', 7, 7), ('操作人', 8, 8),
            ('开始时间', 9, 10), ('结束时间', 11, 12), ('计划数', 13, 13), ('完成数', 14, 14),
            ('合格数', 15, 15), ('报废/返修', 16, 16), ('检验人', 17, 17), ('状态', 18, 18),
            ('异常/备注', 19, 19), ('签名', 20, 20),
        ]
        process_spans = [(start, end) for _, start, end in process_headers]
        for header, start_col, end_col in process_headers:
            merge(process_header_row, start_col, process_header_row, end_col, header, fill=header_fill, font=white_bold_font)
        display_operation_rows = operation_rows[:10]
        for row_index, operation in enumerate(display_operation_rows, start=first_process_row):
            ws.row_dimensions[row_index].height = 28
            record = operation_record(operation)
            status_text = operation_status(record)
            values = [
                operation.get('index') or row_index - first_process_row + 1,
                operation.get('operationNo'),
                operation.get('operationName'),
                operation.get('faceName') or operation.get('faceCode'),
                '',
                operation.get('planHours'),
                first_text(record.get('equipmentName'), operation.get('equipmentName')),
                record.get('operatorName'),
                record.get('actualStartTime') or record.get('reportTime'),
                record.get('actualEndTime'),
                compact_number_text(record.get('plannedQuantity') or work_order.get('planQuantity')),
                compact_number_text(record.get('actualQuantity')),
                compact_number_text(record.get('qualifiedQuantity')),
                cls._join_distinct_text([
                    f"报废 {compact_number_text(record.get('scrapQuantity'))}"
                    if (record.get('scrapQuantity') not in (None, '') and float(record.get('scrapQuantity') or 0) > 0)
                    else '',
                    f"返修 {compact_number_text(record.get('reworkQuantity'))}"
                    if (record.get('reworkQuantity') not in (None, '') and float(record.get('reworkQuantity') or 0) > 0)
                    else '',
                ]),
                record.get('inspectorName'),
                status_text,
                operation_remark_text(operation, record),
                '',
            ]
            for (start_col, end_col), value in zip(process_spans, values):
                cell = merge(row_index, start_col, row_index, end_col, text_value(value))
                if start_col == 18:
                    cell.fill = status_done_fill if status_text == '已完成' else status_pending_fill

        quality_section_row = first_process_row + len(display_operation_rows)
        quality_first_row = quality_section_row + 1
        quality_second_row = quality_section_row + 2
        handover_section_row = quality_section_row + 3
        handover_first_row = handover_section_row + 1
        handover_second_row = handover_section_row + 2
        note_row = handover_section_row + 3
        quality_content_font = Font(name='Microsoft YaHei', size=12)
        checkbox = '☐'
        checked_box = '☑'

        def quality_box(checked: bool) -> str:
            return checked_box if checked else checkbox

        final_quality_pass = bool(
            quality_summary.get('inspected')
            and cls._number_or_zero(quality_summary.get('qualifiedQuantity')) > 0
            and cls._number_or_zero(quality_summary.get('unqualifiedQuantity')) == 0
            and cls._number_or_zero(quality_summary.get('reworkQuantity')) == 0
            and cls._number_or_zero(quality_summary.get('scrapQuantity')) == 0
        )
        final_quality_unqualified = bool(
            quality_summary.get('inspected') and cls._number_or_zero(quality_summary.get('unqualifiedQuantity')) > 0
        )
        final_quality_rework = cls._number_or_zero(quality_summary.get('reworkQuantity')) > 0
        final_quality_scrap = cls._number_or_zero(quality_summary.get('scrapQuantity')) > 0
        process_no_exception = not cls._electronic_order_has_process_exception(work_order, exception_record_rows)

        for row_index, height in {
            quality_section_row: 20,
            quality_first_row: 25,
            quality_second_row: 25,
            handover_section_row: 20,
            handover_first_row: 25,
            handover_second_row: 25,
            note_row: 22,
        }.items():
            ws.row_dimensions[row_index].height = height

        merge(quality_section_row, 1, quality_section_row, 20, '三、质量确认 / 异常处理', fill=section_fill, font=bold_font)
        merge(quality_first_row, 1, quality_first_row, 2, '首件确认', fill=blue_fill, font=bold_font)
        merge(quality_first_row, 3, quality_first_row, 6, f'{checkbox} 合格    {checkbox} 返修    {checkbox} 报废', font=quality_content_font, align='left')
        merge(quality_first_row, 7, quality_first_row, 8, '过程异常', fill=blue_fill, font=bold_font)
        merge(
            quality_first_row,
            9,
            quality_first_row,
            15,
            f'{quality_box(process_no_exception)} 无异常    {checkbox} 设备异常    {checkbox} 图纸/程序异常    {checkbox} 材料异常    {checkbox} 尺寸异常',
            font=quality_content_font,
            align='left',
        )
        merge(quality_first_row, 16, quality_first_row, 17, '说明', fill=blue_fill, font=bold_font)
        merge(quality_first_row, 18, quality_first_row, 20, quality_remark_text(), font=quality_content_font, align='left')
        merge(quality_second_row, 1, quality_second_row, 2, '最终检验', fill=blue_fill, font=bold_font)
        merge(
            quality_second_row,
            3,
            quality_second_row,
            6,
            f'{quality_box(final_quality_pass)} 合格    {quality_box(final_quality_unqualified)} 不合格    {quality_box(final_quality_rework)} 返工返修    {quality_box(final_quality_scrap)} 报废',
            font=quality_content_font,
            align='left',
        )
        merge(quality_second_row, 7, quality_second_row, 8, '处理意见', fill=blue_fill, font=bold_font)
        merge(quality_second_row, 9, quality_second_row, 15, '', font=quality_content_font, align='left')
        merge(quality_second_row, 16, quality_second_row, 17, '检验员/日期', fill=blue_fill, font=bold_font)
        merge(quality_second_row, 18, quality_second_row, 20, '检验员：               日期：', font=quality_content_font, align='left')

        merge(handover_section_row, 1, handover_section_row, 20, '四、交接与归档', fill=section_fill, font=bold_font)
        handover_cells = [
            (handover_first_row, 1, 2, '交接人'), (handover_first_row, 5, 6, '接收人'),
            (handover_first_row, 9, 10, '交接时间'), (handover_first_row, 13, 14, '存放区域'),
            (handover_first_row, 18, 19, '完工入库/区域'), (handover_second_row, 1, 2, '归档人'),
            (handover_second_row, 5, 6, '归档日期'),
        ]
        for start_col, end_col in [(3, 4), (7, 8), (11, 12), (15, 17), (20, 20)]:
            merge(handover_first_row, start_col, handover_first_row, end_col, '')
        merge(handover_second_row, 3, handover_second_row, 4, '')
        merge(handover_second_row, 7, handover_second_row, 20, '')
        for row_index, start_col, end_col, label in handover_cells:
            merge(row_index, start_col, row_index, end_col, label, fill=blue_fill, font=bold_font)
        merge(
            note_row,
            1,
            note_row,
            20,
            '说明：本单随工件流转。扫码报工为准；纸面填写用于现场确认和异常补充，完工后随电子工单系统档案归档。',
            align='left',
        )

        ws.print_area = f'A1:T{note_row}'
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        order_no = str(work_order.get('orderNo') or data.get('qrCode', {}).get('displayText') or 'work-order')
        part_no = str(work_order.get('partNo') or 'part')
        filename = f'生产流转单_{order_no}_{part_no}_{datetime.now().strftime("%Y%m%d%H%M")}.xlsx'
        return buffer.getvalue(), filename

    @classmethod
    def _export_electronic_order_excel(cls, data: dict[str, Any]) -> tuple[bytes, str]:
        wb = Workbook()
        ws = wb.active
        ws.title = '系统档案'
        thin = Side(style='thin', color='AAB4C0')
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        title_font = Font(name='Microsoft YaHei', size=18, bold=True)
        header_font = Font(name='Microsoft YaHei', size=11, bold=True)
        normal_font = Font(name='Microsoft YaHei', size=10)
        section_fill = PatternFill('solid', fgColor='E8F1F8')
        table_fill = PatternFill('solid', fgColor='F6F8FA')

        excel_total_cols = 12
        for col, width in enumerate([7, 12, 12, 18, 20, 20, 12, 12, 12, 12, 14, 14], start=1):
            ws.column_dimensions[get_column_letter(col)].width = width
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = 'landscape'
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.page_margins.left = 0.3
        ws.page_margins.right = 0.3
        ws.page_margins.top = 0.4
        ws.page_margins.bottom = 0.4

        def style_range(start_row: int, end_row: int, start_col: int = 1, end_col: int = excel_total_cols) -> None:
            for row in ws.iter_rows(min_row=start_row, max_row=end_row, min_col=start_col, max_col=end_col):
                for cell in row:
                    cell.border = border
                    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                    cell.font = normal_font

        def section(row: int, title: str, end_col: int = excel_total_cols) -> int:
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=end_col)
            cell = ws.cell(row=row, column=1, value=title)
            cell.fill = section_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            style_range(row, row, 1, end_col)
            ws.row_dimensions[row].height = 18
            return row + 1

        work_order = data.get('workOrder') or {}
        qr_code = data.get('qrCode') or {}
        template_info = data.get('templateInfo') or {}
        archive_snapshot = data.get('archiveSnapshot') or {}
        ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=10)
        ws.cell(row=1, column=1, value='电子工单系统档案')
        style_range(1, 2, 1, 10)
        ws.cell(row=1, column=1).font = title_font
        ws.cell(row=1, column=1).alignment = Alignment(horizontal='center', vertical='center')
        ws.merge_cells(start_row=1, start_column=11, end_row=8, end_column=12)
        qr_image_source = cls._build_qr_code_image(qr_code.get('url'))
        qr_placeholder_path = next((Path(__file__).resolve().parents[3] / 'doc').glob('23*/123.png'), None)
        if qr_image_source is None and qr_placeholder_path and qr_placeholder_path.exists():
            qr_image_source = str(qr_placeholder_path)
        if qr_image_source is not None:
            qr_image = OpenpyxlImage(qr_image_source)
            qr_image.width = 225
            qr_image.height = 225
            qr_image.anchor = OneCellAnchor(
                _from=AnchorMarker(col=10, row=0, colOff=10000, rowOff=0),
                ext=XDRPositiveSize2D(cx=2143125, cy=2143125),
            )
            ws.add_image(qr_image)
        else:
            ws.cell(row=1, column=11, value='工单二维码\n（占位）')
            ws.cell(row=1, column=11).alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            ws.cell(row=1, column=11).font = normal_font
        style_range(1, 8, 11, 12)
        ws.row_dimensions[1].height = 21
        ws.row_dimensions[2].height = 21
        for title_row in range(3, 9):
            ws.row_dimensions[title_row].height = 19

        row = 3
        row = section(row, '一、工单信息', 10)
        info_rows = [
            (
                '工单号',
                work_order.get('orderNo'),
                '项目号',
                work_order.get('projectNo'),
                '派工日期',
                template_info.get('generatedAt') or datetime.now(),
            ),
            ('模具号', work_order.get('moldNo'), '模具名称', work_order.get('moldName'), '排产单号', work_order.get('scheduleNo')),
            ('零件号', work_order.get('partNo'), '零件名称', work_order.get('partName'), '计划数量', work_order.get('planQuantity')),
            ('工艺路线', work_order.get('processName'), '计划工时(小时)', work_order.get('planHours'), '预留工时(小时)', work_order.get('reserveHours')),
            ('执行状态', work_order.get('statusLabel'), '排产状态', work_order.get('scheduleStatusLabel'), '要求完成', work_order.get('requiredEndTime')),
        ]
        for item in info_rows:
            ws.cell(row=row, column=1, value=item[0])
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=4)
            ws.cell(row=row, column=2, value=cls._format_excel_value(item[1]))
            ws.cell(row=row, column=5, value=item[2])
            ws.cell(row=row, column=6, value=cls._format_excel_value(item[3]))
            ws.cell(row=row, column=7, value=item[4])
            ws.merge_cells(start_row=row, start_column=8, end_row=row, end_column=10)
            ws.cell(row=row, column=8, value=cls._format_excel_value(item[5]))
            ws.row_dimensions[row].height = 22
            row += 1
        style_range(row - len(info_rows), row - 1, 1, 10)

        op_headers = ['序号', '工序编号', '工序名称', '面名称', '计划工时(小时)', '预留工时(小时)', '是否委外', '机代码状态', '备注']
        row = section(row, '二、工序区', excel_total_cols)
        for col, header in enumerate(op_headers[:8], start=1):
            ws.cell(row=row, column=col, value=header)
        ws.merge_cells(start_row=row, start_column=9, end_row=row, end_column=12)
        ws.cell(row=row, column=9, value=op_headers[8])
        for cell in ws[row][:excel_total_cols]:
            cell.fill = table_fill
            cell.font = header_font
        ws.row_dimensions[row].height = 20
        row += 1
        for item in data.get('operationRows') or []:
            values = [
                item.get('index'),
                item.get('operationNo'),
                item.get('operationName'),
                item.get('faceName'),
                cls._format_excel_value(item.get('planHours')),
                cls._format_excel_value(item.get('reserveHours')),
                item.get('isOutsourced') or item.get('outsourceFlag') or '否',
                item.get('programStatus'),
            ]
            for col, value in enumerate(values, start=1):
                ws.cell(row=row, column=col, value=value)
            ws.merge_cells(start_row=row, start_column=9, end_row=row, end_column=12)
            ws.cell(row=row, column=9, value='')
            ws.row_dimensions[row].height = 22
            row += 1
        if not data.get('operationRows'):
            ws.cell(row=row, column=1, value='')
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=12)
            ws.cell(row=row, column=2, value='暂无工序数据')
            row += 1
        style_range(row - max(len(data.get('operationRows') or []), 1) - 1, row - 1, 1, excel_total_cols)

        material_headers = ['序号', '物料编号', '物料名称', '规格/用途', '需求数量', '已预占数量', '已领数量', '批次号', '库位/仓库', '状态/备注']
        row = section(row, '三、用料区', excel_total_cols)
        for col, header in enumerate(material_headers[:9], start=1):
            ws.cell(row=row, column=col, value=header)
        ws.merge_cells(start_row=row, start_column=10, end_row=row, end_column=12)
        ws.cell(row=row, column=10, value=material_headers[9])
        for cell in ws[row][:excel_total_cols]:
            cell.fill = table_fill
            cell.font = header_font
        ws.row_dimensions[row].height = 20
        row += 1
        for item in data.get('materialRows') or []:
            values = [
                item.get('index'),
                item.get('materialNo'),
                item.get('materialName'),
                item.get('specification'),
                cls._format_excel_value(item.get('requiredQuantity')),
                cls._format_excel_value(item.get('reservedQuantity')),
                cls._format_excel_value(item.get('issuedQuantity')),
                item.get('batchNo'),
                item.get('warehouse'),
            ]
            for col, value in enumerate(values, start=1):
                ws.cell(row=row, column=col, value=value)
            ws.merge_cells(start_row=row, start_column=10, end_row=row, end_column=12)
            ws.cell(row=row, column=10, value=f"{item.get('status') or ''} {item.get('remark') or ''}".strip())
            ws.row_dimensions[row].height = 22
            row += 1
        if not data.get('materialRows'):
            ws.cell(row=row, column=1, value='')
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=12)
            ws.cell(row=row, column=2, value='暂无用料/预占数据')
            row += 1
        material_data_count = max(len(data.get('materialRows') or []), 1)
        ws.cell(row=row, column=1, value=material_data_count + 1)
        ws.merge_cells(start_row=row, start_column=10, end_row=row, end_column=12)
        ws.row_dimensions[row].height = 22
        row += 1
        style_range(row - material_data_count - 2, row - 1, 1, excel_total_cols)

        schedule_record_headers = ['报工时间', '报工类型', '工序名称', '面别', '使用设备', '操作者', '实际工时', '完成数量', '合格数量', '备注']
        row = section(row, '四、工单与工序报工记录', excel_total_cols)
        for col, header in enumerate(schedule_record_headers, start=1):
            ws.cell(row=row, column=col, value=header)
        for cell in ws[row][:excel_total_cols]:
            cell.fill = table_fill
            cell.font = header_font
        ws.row_dimensions[row].height = 20
        row += 1
        schedule_record_rows = data.get('productionRecordRows') or []
        for item in schedule_record_rows:
            operation_display_name = item.get('operationDisplayName') or '-'.join(
                str(value).strip()
                for value in [item.get('operationName'), item.get('faceDetail')]
                if str(value or '').strip()
            )
            ws.append([
                cls._format_excel_value(item.get('reportTime') or item.get('actualStartTime') or item.get('actualEndTime')),
                item.get('reportTypeLabel'),
                operation_display_name,
                item.get('faceDetail'),
                item.get('equipmentName'),
                item.get('operatorName'),
                cls._format_excel_value(item.get('actualHours')),
                cls._format_excel_value(item.get('actualQuantity')),
                cls._format_excel_value(item.get('qualifiedQuantity')),
                item.get('scheduleRemark'),
                '',
                '',
            ])
            ws.row_dimensions[row].height = 22
            row += 1
        if not schedule_record_rows:
            ws.append(['暂无生产记录', '', '', '', '', '', '', '', '', '', '', ''])
            row += 1
        style_range(row - max(len(schedule_record_rows), 1) - 1, row - 1, 1, excel_total_cols)

        exception_record_headers = ['发生时间', '类型', '单号/对象', '状态', '说明', '处理时间', '处理意见', '备注']
        row = section(row, '五、异常/重排/整修记录', excel_total_cols)
        for col, header in enumerate(exception_record_headers[:7], start=1):
            ws.cell(row=row, column=col, value=header)
        ws.merge_cells(start_row=row, start_column=8, end_row=row, end_column=12)
        ws.cell(row=row, column=8, value=exception_record_headers[7])
        for cell in ws[row][:excel_total_cols]:
            cell.fill = table_fill
            cell.font = header_font
        ws.row_dimensions[row].height = 20
        row += 1
        exception_record_rows = data.get('exceptionRecordRows') or []
        for item in exception_record_rows:
            values = [
                cls._format_excel_value(item.get('eventTime')),
                item.get('eventTypeLabel'),
                item.get('businessNo'),
                item.get('statusLabel'),
                item.get('description'),
                cls._format_excel_value(item.get('handledAt')),
                item.get('handledNote'),
            ]
            for col, value in enumerate(values, start=1):
                ws.cell(row=row, column=col, value=value)
            ws.merge_cells(start_row=row, start_column=8, end_row=row, end_column=12)
            ws.cell(row=row, column=8, value=item.get('remark'))
            ws.row_dimensions[row].height = 22
            row += 1
        if not exception_record_rows:
            ws.cell(row=row, column=1, value='暂无异常/重排/整修记录')
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=12)
            row += 1
        style_range(row - max(len(exception_record_rows), 1) - 1, row - 1, 1, excel_total_cols)

        row = section(row, '模板信息', excel_total_cols)
        ws.cell(row=row, column=1, value='模板版本')
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
        ws.cell(row=row, column=2, value=template_info.get('templateVersion'))
        ws.cell(row=row, column=4, value='生成时间')
        ws.merge_cells(start_row=row, start_column=5, end_row=row, end_column=7)
        ws.cell(row=row, column=5, value=cls._format_excel_value(template_info.get('generatedAt')))
        ws.cell(row=row, column=8, value='生成用户')
        ws.merge_cells(start_row=row, start_column=9, end_row=row, end_column=12)
        ws.cell(row=row, column=9, value=template_info.get('generatedBy'))
        ws.row_dimensions[row].height = 22
        style_range(row, row, 1, excel_total_cols)

        row += 1
        row = section(row, '归档信息', excel_total_cols)
        ws.cell(row=row, column=1, value='归档状态')
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
        ws.cell(row=row, column=2, value='已归档' if archive_snapshot.get('archivedAt') else '未归档')
        ws.cell(row=row, column=4, value='归档人')
        ws.merge_cells(start_row=row, start_column=5, end_row=row, end_column=6)
        ws.cell(row=row, column=5, value=archive_snapshot.get('archivedByName'))
        ws.cell(row=row, column=7, value='归档时间')
        ws.merge_cells(start_row=row, start_column=8, end_row=row, end_column=9)
        ws.cell(row=row, column=8, value=cls._format_excel_value(archive_snapshot.get('archivedAt')))
        ws.cell(row=row, column=10, value='归档说明')
        ws.merge_cells(start_row=row, start_column=11, end_row=row, end_column=12)
        ws.cell(row=row, column=11, value=archive_snapshot.get('archiveReason'))
        ws.row_dimensions[row].height = 22
        style_range(row, row, 1, excel_total_cols)

        ws.freeze_panes = None
        ws.print_title_rows = '1:2'
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        order_no = str(work_order.get('orderNo') or data.get('qrCode', {}).get('displayText') or 'work-order')
        part_no = str(work_order.get('partNo') or 'part')
        filename = f'电子工单系统档案_{order_no}_{part_no}_{datetime.now().strftime("%Y%m%d%H%M")}.xlsx'
        return buffer.getvalue(), filename

    @classmethod
    async def submit_work_order_material_action_services(
        cls,
        db: AsyncSession,
        submit_model: WorkOrderMaterialActionSubmitModel,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> dict[str, Any]:
        await cls._ensure_execution_schema(db)
        await cls._ensure_work_order_material_action_table(db)
        work_order = await WorkOrderDao.get_work_order_by_id(db, submit_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        archive_snapshot = await cls._get_work_order_archive_snapshot(db, submit_model.order_id)
        if archive_snapshot.get('archivedAt'):
            raise ServiceException(message='已归档工单不允许继续执行物料动作')

        if not submit_model.items:
            raise ServiceException(message='请至少选择一条物料记录')

        reservations = await cls.get_work_order_material_reservations_services(
            db,
            submit_model.order_id,
            include_released=True,
        )
        reservation_map = {
            int(item.get('id')): item
            for item in reservations
            if item.get('id') is not None
        }
        material_actions = await cls._list_work_order_material_actions(db, submit_model.order_id)
        action_summary = cls._build_work_order_material_action_summary(reservations, material_actions)
        balance_map = {
            int(item.get('reservationId')): item
            for item in action_summary.get('reservationBalances', [])
            if item.get('reservationId') is not None
        }

        action_type = str(submit_model.action_type or '').strip()
        if action_type not in cls.MATERIAL_ACTION_LABELS:
            raise ServiceException(message='不支持的物料动作类型')

        prepared_items: list[dict[str, Any]] = []
        for item in submit_model.items:
            reservation = reservation_map.get(int(item.reservation_id))
            if not reservation:
                raise ServiceException(message=f'预占记录不存在：{item.reservation_id}')
            quantity = Decimal(str(item.quantity or 0))
            if quantity <= Decimal('0'):
                raise ServiceException(message='物料动作数量必须大于 0')

            balance = balance_map.get(int(item.reservation_id), {})
            issue_capacity = Decimal(str(balance.get('issueCapacity') or 0))
            issued_balance = Decimal(str(balance.get('issuedBalance') or 0))
            if action_type in {'issue', 'supplement'} and quantity > issue_capacity:
                raise ServiceException(message=f'{cls.MATERIAL_ACTION_LABELS.get(action_type)}数量不能大于可操作数量：{issue_capacity:g}')
            if action_type in {'return', 'loss'} and quantity > issued_balance:
                raise ServiceException(message=f'{cls.MATERIAL_ACTION_LABELS.get(action_type)}数量不能大于已领未结数量：{issued_balance:g}')

            batch_row = await cls._lock_batch_row_by_reservation(db, reservation)
            prepared_items.append(
                {
                    'reservation': reservation,
                    'submitItem': item,
                    'quantity': quantity,
                    'batchRow': batch_row,
                    'remark': str(item.remark or submit_model.remark or '').strip() or None,
                }
            )

        inserted_count = 0
        touched_allocation_ids: set[int] = set()
        affected_material_ids: set[int] = set()
        now = datetime.now()

        if action_type in {'issue', 'supplement'}:
            outbound_links = await cls._create_material_outbound_documents_for_work_order_action(
                db=db,
                work_order=work_order,
                action_type=action_type,
                prepared_items=prepared_items,
                operator_id=operator_id,
                operator_name=operator_name,
                action_time=now,
                affected_material_ids=affected_material_ids,
            )
        else:
            outbound_links = {}

        if action_type == 'return':
            inbound_links = await cls._create_material_inbound_documents_for_work_order_return(
                db=db,
                work_order=work_order,
                prepared_items=prepared_items,
                operator_id=operator_id,
                operator_name=operator_name,
                action_time=now,
                affected_material_ids=affected_material_ids,
            )
        else:
            inbound_links = {}

        for prepared in prepared_items:
            reservation = prepared['reservation']
            batch_row = prepared['batchRow']
            reservation_id = int(prepared['submitItem'].reservation_id)
            link = outbound_links.get(reservation_id) or inbound_links.get(reservation_id) or {}
            await db.execute(
                text(
                    """
                    INSERT INTO work_order_material_action
                        (
                            work_order_id,
                            order_no,
                            reservation_id,
                            inbound_allocation_id,
                            material_id,
                            material_no,
                            material_name,
                            batch_no,
                            action_type,
                            quantity,
                            remark,
                            outbound_id,
                            outbound_no,
                            outbound_detail_id,
                            inbound_id,
                            inbound_no,
                            inbound_detail_id,
                            warehouse,
                            created_at,
                            created_by,
                            created_by_name
                        )
                    VALUES
                        (
                            :work_order_id,
                            :order_no,
                            :reservation_id,
                            :inbound_allocation_id,
                            :material_id,
                            :material_no,
                            :material_name,
                            :batch_no,
                            :action_type,
                            :quantity,
                            :remark,
                            :outbound_id,
                            :outbound_no,
                            :outbound_detail_id,
                            :inbound_id,
                            :inbound_no,
                            :inbound_detail_id,
                            :warehouse,
                            :created_at,
                            :created_by,
                            :created_by_name
                        )
                    """
                ),
                {
                    'work_order_id': submit_model.order_id,
                    'order_no': getattr(work_order, 'order_no', None),
                    'reservation_id': reservation_id,
                    'inbound_allocation_id': reservation.get('inboundAllocationId'),
                    'material_id': reservation.get('materialId'),
                    'material_no': reservation.get('materialNo'),
                    'material_name': reservation.get('materialName'),
                    'batch_no': batch_row.get('batch_no'),
                    'action_type': action_type,
                    'quantity': prepared['quantity'],
                    'remark': prepared['remark'],
                    'outbound_id': link.get('outboundId'),
                    'outbound_no': link.get('outboundNo'),
                    'outbound_detail_id': link.get('outboundDetailId'),
                    'inbound_id': link.get('inboundId'),
                    'inbound_no': link.get('inboundNo'),
                    'inbound_detail_id': link.get('inboundDetailId'),
                    'warehouse': batch_row.get('warehouse'),
                    'created_at': now,
                    'created_by': operator_id,
                    'created_by_name': operator_name,
                },
            )
            if reservation.get('inboundAllocationId') is not None:
                touched_allocation_ids.add(int(reservation.get('inboundAllocationId')))
            if reservation.get('materialId') is not None:
                affected_material_ids.add(int(reservation.get('materialId')))
            inserted_count += 1

        await cls._sync_inbound_allocation_status_from_actions(db, submit_model.order_id, touched_allocation_ids)
        if affected_material_ids:
            from module_admin.service.material_inbound_service import MaterialInboundService

            await MaterialInboundService._refresh_material_stock(db, affected_material_ids)
            await BomService.sync_bom_and_mold_material_complete_by_material_ids(
                db,
                affected_material_ids,
                updated_by=operator_id,
            )
        await db.commit()
        return {
            'actionType': action_type,
            'actionLabel': cls.MATERIAL_ACTION_LABELS.get(action_type, action_type),
            'count': inserted_count,
        }

    @classmethod
    async def archive_work_order_services(
        cls,
        db: AsyncSession,
        archive_model: WorkOrderArchiveModel,
        operator_id: int | None = None,
        operator_name: str | None = None,
    ) -> dict[str, Any]:
        await cls._ensure_execution_schema(db)
        await cls._ensure_work_order_archive_columns(db)
        work_order = await WorkOrderDao.get_work_order_by_id(db, archive_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')
        if int(getattr(work_order, 'status', 0) or 0) != 3:
            raise ServiceException(message='只有已完成工单允许归档')

        archive_snapshot = await cls._get_work_order_archive_snapshot(db, archive_model.order_id)
        if archive_snapshot.get('archivedAt'):
            raise ServiceException(message='该工单已归档')

        now = datetime.now()
        await db.execute(
            text(
                """
                UPDATE work_order
                SET archived_at = :archived_at,
                    archived_by = :archived_by,
                    archived_by_name = :archived_by_name,
                    archive_reason = :archive_reason,
                    updated_at = :updated_at,
                    updated_by = :updated_by
                WHERE id = :work_order_id
                """
            ),
            {
                'work_order_id': archive_model.order_id,
                'archived_at': now,
                'archived_by': operator_id,
                'archived_by_name': operator_name,
                'archive_reason': cls._normalize_reschedule_reason(archive_model.archive_reason),
                'updated_at': now,
                'updated_by': operator_id,
            },
        )
        await db.commit()
        return {
            'workOrderId': archive_model.order_id,
            'archivedAt': now,
            'archivedBy': operator_id,
            'archivedByName': operator_name,
        }

    @classmethod
    async def get_workspace_focus_details_services(cls, db: AsyncSession, mold_ids: list[int]) -> dict[str, list[dict[str, Any]]]:
        normalized_mold_ids = sorted({int(mold_id) for mold_id in mold_ids if int(mold_id) > 0})
        if not normalized_mold_ids:
            return {
                'bomRows': [],
                'requirementRows': [],
                'purchaseRows': [],
            }

        bom_rows: list[dict[str, Any]] = []
        requirement_rows: list[dict[str, Any]] = []
        purchase_rows: list[dict[str, Any]] = []
        for mold_id in normalized_mold_ids:
            bom_query = BomPageQueryModel(mold_id=mold_id, page_num=1, page_size=1000)
            bom_result = await BomDao.get_bom_list(db, bom_query, False)
            bom_rows.extend(bom_result if isinstance(bom_result, list) else bom_result.rows or [])

            requirement_rows.extend(
                [
                    item.model_dump(by_alias=True)
                    for item in await MaterialRequirementService.get_requirement_list_by_mold_id_services(db, mold_id)
                ]
            )

            purchase_query = BomReportQueryModel(mold_id=mold_id)
            purchase_rows.extend(await BomService.get_bom_purchase_progress_report_services(db, purchase_query))

        return {
            'bomRows': bom_rows,
            'requirementRows': requirement_rows,
            'purchaseRows': purchase_rows,
        }

    @classmethod
    async def _serialize_work_order_material_reservations(
        cls, db: AsyncSession, reservations: list[WorkOrderMaterialReservation]
    ) -> list[dict[str, Any]]:
        rows = [
            WorkOrderMaterialReservationModel.model_validate(item).model_dump(by_alias=True)
            for item in reservations
        ]
        if not rows:
            return rows

        allocation_ids = sorted(
            {
                int(row.get('inboundAllocationId'))
                for row in rows
                if row.get('inboundAllocationId') is not None
            }
        )
        requirement_ids = sorted(
            {
                int(row.get('targetRequirementId') or row.get('materialRequirementId'))
                for row in rows
                if (
                    row.get('targetRequirementType') == 'steel_requirement'
                    and (row.get('targetRequirementId') is not None or row.get('materialRequirementId') is not None)
                )
            }
        )

        allocation_map: dict[int, dict[str, Any]] = {}
        if allocation_ids:
            allocation_rows = (
                await db.execute(
                    select(
                        InboundAllocation.id.label('id'),
                        InboundAllocation.part_name.label('part_name'),
                    ).where(InboundAllocation.id.in_(allocation_ids))
                )
            ).mappings().all()
            allocation_map = {
                int(row.get('id')): dict(row)
                for row in allocation_rows
                if row.get('id') is not None
            }

        requirement_map: dict[int, dict[str, Any]] = {}
        if requirement_ids:
            requirement_rows = (
                await db.execute(
                    select(
                        MaterialRequirement.id.label('id'),
                        MaterialRequirement.board_part_code.label('board_part_code'),
                        MaterialRequirement.board_part_name.label('board_part_name'),
                        MaterialRequirement.material_name.label('material_name'),
                    ).where(
                        MaterialRequirement.id.in_(requirement_ids),
                        MaterialRequirement.is_deleted == 0,
                    )
                )
            ).mappings().all()
            requirement_map = {
                int(row.get('id')): dict(row)
                for row in requirement_rows
                if row.get('id') is not None
            }

        for row in rows:
            source_type = str(row.get('allocationSourceType') or '')
            target_type = str(row.get('targetRequirementType') or '')
            allocation = allocation_map.get(int(row.get('inboundAllocationId'))) if row.get('inboundAllocationId') is not None else None
            requirement_id = row.get('targetRequirementId') or row.get('materialRequirementId')
            requirement = requirement_map.get(int(requirement_id)) if requirement_id is not None else None
            row['allocationSourceLabel'] = cls.MATERIAL_RESERVATION_SOURCE_LABELS.get(source_type, source_type or '-')
            row['targetRequirementTypeLabel'] = cls.MATERIAL_RESERVATION_TARGET_LABELS.get(target_type, target_type or '-')
            row['targetDisplayName'] = cls._build_material_reservation_target_display_name(
                row=row,
                target_type=target_type,
                allocation=allocation,
                requirement=requirement,
            )
        return rows

    @staticmethod
    def _build_material_reservation_target_display_name(
        *,
        row: dict[str, Any],
        target_type: str,
        allocation: dict[str, Any] | None,
        requirement: dict[str, Any] | None,
    ) -> str:
        if target_type == 'steel_requirement':
            board_part_name = requirement.get('board_part_name') if requirement else None
            board_part_code = requirement.get('board_part_code') if requirement else None
            if board_part_name and board_part_code:
                return f'{board_part_name} ({board_part_code})'
            if board_part_name:
                return str(board_part_name)
            if board_part_code:
                return str(board_part_code)
            if requirement and requirement.get('material_name'):
                return str(requirement.get('material_name'))
        if allocation and allocation.get('part_name'):
            return str(allocation.get('part_name'))
        if row.get('partNo'):
            return str(row.get('partNo'))
        if row.get('materialName'):
            return str(row.get('materialName'))
        if requirement and requirement.get('material_name'):
            return str(requirement.get('material_name'))
        return '-'

    @classmethod
    def _build_material_reservation_summary(cls, reservations: list[dict[str, Any]]) -> dict[str, Any]:
        total_count = len(reservations)
        active_rows = [item for item in reservations if int(item.get('reservationStatus') or 0) == 0]
        released_rows = [item for item in reservations if int(item.get('reservationStatus') or 0) != 0]
        active_quantity = sum(float(item.get('reservedQuantity') or 0) for item in active_rows)
        released_quantity = sum(float(item.get('releasedQuantity') or 0) for item in released_rows)
        latest_time_candidates = [
            item.get('updatedAt') or item.get('releasedAt') or item.get('createdAt')
            for item in reservations
            if item.get('updatedAt') or item.get('releasedAt') or item.get('createdAt')
        ]
        latest_time = max(latest_time_candidates) if latest_time_candidates else None
        if active_rows:
            status_label = '已预占'
            status_type = 'warning'
        elif released_rows:
            status_label = '已释放'
            status_type = 'info'
        else:
            status_label = '未预占'
            status_type = 'info'
        return {
            'totalCount': total_count,
            'activeCount': len(active_rows),
            'releasedCount': len(released_rows),
            'activeQuantity': round(active_quantity, 3),
            'releasedQuantity': round(released_quantity, 3),
            'latestTime': latest_time,
            'statusLabel': status_label,
            'statusType': status_type,
        }

    @classmethod
    async def _get_work_order_archive_snapshot(cls, db: AsyncSession, work_order_id: int) -> dict[str, Any]:
        await cls._ensure_execution_schema(db)
        await cls._ensure_work_order_archive_columns(db)
        row = (
            await db.execute(
                text(
                    """
                    SELECT archived_at, archived_by, archived_by_name, archive_reason
                    FROM work_order
                    WHERE id = :work_order_id
                    """
                ),
                {'work_order_id': work_order_id},
            )
        ).mappings().first()
        data = dict(row) if row else {}
        return {
            'archivedAt': data.get('archived_at'),
            'archivedBy': data.get('archived_by'),
            'archivedByName': data.get('archived_by_name'),
            'archiveReason': data.get('archive_reason'),
        }

    @classmethod
    async def _list_work_order_material_actions(
        cls, db: AsyncSession, work_order_id: int
    ) -> list[dict[str, Any]]:
        await cls._ensure_execution_schema(db)
        await cls._ensure_work_order_material_action_table(db)
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        work_order_id,
                        order_no,
                        reservation_id,
                        inbound_allocation_id,
                        material_id,
                        material_no,
                        material_name,
                        batch_no,
                        action_type,
                        quantity,
                        remark,
                        outbound_id,
                        outbound_no,
                        outbound_detail_id,
                        inbound_id,
                        inbound_no,
                        inbound_detail_id,
                        warehouse,
                        created_at,
                        created_by,
                        created_by_name
                    FROM work_order_material_action
                    WHERE work_order_id = :work_order_id
                    ORDER BY created_at DESC, id DESC
                    """
                ),
                {'work_order_id': work_order_id},
            )
        ).mappings().all()
        archive_snapshot = archive_snapshot or {}
        material_action_summary = material_action_summary or {'totals': {}, 'reservationBalances': []}
        is_archived = bool(archive_snapshot.get('archivedAt'))
        archive_label = '已归档' if is_archived else archive_label
        archive_type = 'success' if is_archived else archive_type

        return [
            {
                'id': int(row.get('id')),
                'workOrderId': int(row.get('work_order_id')),
                'orderNo': row.get('order_no'),
                'reservationId': row.get('reservation_id'),
                'inboundAllocationId': row.get('inbound_allocation_id'),
                'materialId': row.get('material_id'),
                'materialNo': row.get('material_no'),
                'materialName': row.get('material_name'),
                'batchNo': row.get('batch_no'),
                'actionType': row.get('action_type'),
                'actionLabel': cls.MATERIAL_ACTION_LABELS.get(str(row.get('action_type') or ''), row.get('action_type')),
                'quantity': float(row.get('quantity') or 0),
                'remark': row.get('remark'),
                'outboundId': row.get('outbound_id'),
                'outboundNo': row.get('outbound_no'),
                'outboundDetailId': row.get('outbound_detail_id'),
                'inboundId': row.get('inbound_id'),
                'inboundNo': row.get('inbound_no'),
                'inboundDetailId': row.get('inbound_detail_id'),
                'warehouse': row.get('warehouse'),
                'createdAt': row.get('created_at'),
                'createdBy': row.get('created_by'),
                'createdByName': row.get('created_by_name'),
            }
            for row in rows
        ]

    @classmethod
    def _build_work_order_material_action_summary(
        cls, reservations: list[dict[str, Any]], material_actions: list[dict[str, Any]]
    ) -> dict[str, Any]:
        totals = {'issue': 0.0, 'return': 0.0, 'supplement': 0.0, 'loss': 0.0}
        reservation_balances: list[dict[str, Any]] = []
        action_group: dict[int, list[dict[str, Any]]] = {}
        for action in material_actions:
            action_type = str(action.get('actionType') or '')
            quantity = float(action.get('quantity') or 0)
            if action_type in totals:
                totals[action_type] += quantity
            reservation_id = action.get('reservationId')
            if reservation_id is None:
                continue
            action_group.setdefault(int(reservation_id), []).append(action)

        for reservation in reservations:
            reservation_id = reservation.get('id')
            if reservation_id is None:
                continue
            rows = action_group.get(int(reservation_id), [])
            reserved_quantity = float(reservation.get('reservedQuantity') or 0)
            released_quantity = float(reservation.get('releasedQuantity') or 0)
            active_reserved_quantity = max(reserved_quantity - released_quantity, 0)
            issue_quantity = sum(float(item.get('quantity') or 0) for item in rows if item.get('actionType') == 'issue')
            return_quantity = sum(float(item.get('quantity') or 0) for item in rows if item.get('actionType') == 'return')
            supplement_quantity = sum(float(item.get('quantity') or 0) for item in rows if item.get('actionType') == 'supplement')
            loss_quantity = sum(float(item.get('quantity') or 0) for item in rows if item.get('actionType') == 'loss')
            issued_total = issue_quantity + supplement_quantity
            issued_balance = max(issued_total - return_quantity - loss_quantity, 0)
            issue_capacity = max(active_reserved_quantity - issued_total + return_quantity, 0)
            reservation_balances.append(
                {
                    'reservationId': int(reservation_id),
                    'reservedQuantity': round(active_reserved_quantity, 3),
                    'issueQuantity': round(issue_quantity, 3),
                    'returnQuantity': round(return_quantity, 3),
                    'supplementQuantity': round(supplement_quantity, 3),
                    'lossQuantity': round(loss_quantity, 3),
                    'issuedBalance': round(issued_balance, 3),
                    'issueCapacity': round(issue_capacity, 3),
                }
            )

        return {
            'totals': {key: round(value, 3) for key, value in totals.items()},
            'reservationBalances': reservation_balances,
        }

    @classmethod
    def _merge_material_action_issue_status(
        cls,
        allocation_summary: dict[str, Any],
        material_action_summary: dict[str, Any],
        material_actions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        merged_summary = dict(allocation_summary or {})
        reservation_balances = list((material_action_summary or {}).get('reservationBalances') or [])
        issued_balance_count = sum(1 for item in reservation_balances if float(item.get('issuedBalance') or 0) > 0)
        consumed_balance_count = sum(1 for item in reservation_balances if float(item.get('lossQuantity') or 0) > 0)
        issued_count = max(int(merged_summary.get('issuedCount') or 0), issued_balance_count)
        consumed_count = max(int(merged_summary.get('consumedCount') or 0), consumed_balance_count)
        action_latest_time_candidates = [
            item.get('createdAt')
            for item in (material_actions or [])
            if item.get('createdAt') and str(item.get('actionType') or '') in {'issue', 'supplement', 'loss'}
        ]
        if action_latest_time_candidates:
            action_latest_time = max(action_latest_time_candidates)
            current_latest_time = merged_summary.get('latestTime')
            merged_summary['latestTime'] = max(
                [item for item in [current_latest_time, action_latest_time] if item is not None]
            )

        allocation_count = int(merged_summary.get('allocationCount') or 0)
        if allocation_count == 0 and reservation_balances:
            allocation_count = len(reservation_balances)
            merged_summary['allocationCount'] = allocation_count
        allocated_count = int(merged_summary.get('allocatedCount') or 0)
        if issued_count > int(merged_summary.get('issuedCount') or 0):
            allocated_count = max(allocated_count - (issued_count - int(merged_summary.get('issuedCount') or 0)), 0)

        merged_summary['allocatedCount'] = allocated_count
        merged_summary['issuedCount'] = issued_count
        merged_summary['consumedCount'] = consumed_count
        merged_summary['hasIssuedOrConsumed'] = (issued_count + consumed_count) > 0
        return merged_summary

    @classmethod
    async def _get_work_order_allocation_status_summary(
        cls, db: AsyncSession, reservations: list[dict[str, Any]]
    ) -> dict[str, Any]:
        active_allocation_ids = sorted(
            {
                int(item.get('inboundAllocationId'))
                for item in reservations
                if int(item.get('reservationStatus') or 0) == 0 and item.get('inboundAllocationId') is not None
            }
        )
        if not active_allocation_ids:
            return {
                'allocationCount': 0,
                'allocatedCount': 0,
                'issuedCount': 0,
                'consumedCount': 0,
                'hasIssuedOrConsumed': False,
                'latestTime': None,
            }

        rows = (
            await db.execute(
                select(
                    InboundAllocation.id.label('id'),
                    InboundAllocation.status.label('status'),
                    InboundAllocation.updated_at.label('updated_at'),
                    InboundAllocation.created_at.label('created_at'),
                ).where(InboundAllocation.id.in_(active_allocation_ids))
            )
        ).mappings().all()

        allocated_count = 0
        issued_count = 0
        consumed_count = 0
        latest_time_candidates: list[datetime] = []
        for row in rows:
            status = int(row.get('status') or 0)
            if status == 2:
                consumed_count += 1
            elif status == 1:
                issued_count += 1
            else:
                allocated_count += 1
            if row.get('updated_at') or row.get('created_at'):
                latest_time_candidates.append(row.get('updated_at') or row.get('created_at'))

        latest_time = max(latest_time_candidates) if latest_time_candidates else None
        return {
            'allocationCount': len(rows),
            'allocatedCount': allocated_count,
            'issuedCount': issued_count,
            'consumedCount': consumed_count,
            'hasIssuedOrConsumed': (issued_count + consumed_count) > 0,
            'latestTime': latest_time,
        }

    @classmethod
    async def _sync_inbound_allocation_status_from_actions(
        cls, db: AsyncSession, work_order_id: int, touched_allocation_ids: set[int] | None = None
    ) -> None:
        reservations = await cls.get_work_order_material_reservations_services(
            db,
            work_order_id,
            include_released=True,
        )
        material_actions = await cls._list_work_order_material_actions(db, work_order_id)
        action_summary = cls._build_work_order_material_action_summary(reservations, material_actions)
        balance_map = {
            int(item.get('reservationId')): item
            for item in action_summary.get('reservationBalances', [])
            if item.get('reservationId') is not None
        }
        update_ids = touched_allocation_ids or set()
        for reservation in reservations:
            allocation_id = reservation.get('inboundAllocationId')
            reservation_id = reservation.get('id')
            if allocation_id is None or reservation_id is None:
                continue
            allocation_id = int(allocation_id)
            if touched_allocation_ids and allocation_id not in touched_allocation_ids:
                continue
            update_ids.add(allocation_id)
            balance = balance_map.get(int(reservation_id), {})
            loss_quantity = float(balance.get('lossQuantity') or 0)
            issued_balance = float(balance.get('issuedBalance') or 0)
            next_status = 0
            if loss_quantity > 0:
                next_status = 2
            elif issued_balance > 0:
                next_status = 1
            await db.execute(
                text(
                    """
                    UPDATE inbound_allocation
                    SET status = :status,
                        updated_at = now()
                    WHERE id = :allocation_id
                    """
                ),
                {
                    'allocation_id': allocation_id,
                    'status': next_status,
                },
            )

    @classmethod
    async def _lock_batch_row_by_reservation(cls, db: AsyncSession, reservation: dict[str, Any]) -> dict[str, Any]:
        material_id = reservation.get('materialId')
        if material_id is None:
            raise ServiceException(message='预占记录缺少批次或物料信息，无法执行正式库存联动')

        async def _query_batch_by_no(target_batch_no: str) -> dict[str, Any] | None:
            row = (
                await db.execute(
                    text(
                        """
                        SELECT
                            id,
                            batch_no,
                            material_id,
                            material_no,
                            material_name,
                            specification,
                            unit,
                            remaining_quantity,
                            unit_price,
                            warehouse,
                            status,
                            inbound_id,
                            inbound_no,
                            inbound_detail_id
                        FROM material_batch
                        WHERE batch_no = :batch_no
                          AND material_id = :material_id
                        LIMIT 1
                        FOR UPDATE
                        """
                    ),
                    {
                        'batch_no': target_batch_no,
                        'material_id': int(material_id),
                    },
                )
            ).mappings().first()
            return dict(row) if row else None

        batch_no = str(reservation.get('batchNo') or '').strip()
        if batch_no:
            row = await _query_batch_by_no(batch_no)
            if row:
                return row
            raise ServiceException(message=f'未找到预占对应批次：{batch_no}')

        reservation_id = reservation.get('id')
        if reservation_id is not None:
            latest_action_batch = (
                await db.execute(
                    text(
                        """
                        SELECT batch_no
                        FROM work_order_material_action
                        WHERE reservation_id = :reservation_id
                          AND COALESCE(batch_no, '') != ''
                        ORDER BY created_at DESC, id DESC
                        LIMIT 1
                        """
                    ),
                    {'reservation_id': int(reservation_id)},
                )
            ).mappings().first()
            latest_batch_no = str((latest_action_batch or {}).get('batch_no') or '').strip()
            if latest_batch_no:
                row = await _query_batch_by_no(latest_batch_no)
                if row:
                    return row

        if str(reservation.get('allocationSourceType') or '').strip() != 'material_stock':
            raise ServiceException(message='预占记录缺少批次或物料信息，无法执行正式库存联动')

        row = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        batch_no,
                        material_id,
                        material_no,
                        material_name,
                        specification,
                        unit,
                        remaining_quantity,
                        unit_price,
                        warehouse,
                        status,
                        inbound_id,
                        inbound_no,
                        inbound_detail_id
                    FROM material_batch
                    WHERE material_id = :material_id
                      AND COALESCE(remaining_quantity, 0) > 0
                      AND COALESCE(status, 'available') != 'depleted'
                    ORDER BY updated_at DESC NULLS LAST, id DESC
                    LIMIT 1
                    FOR UPDATE
                    """
                ),
                {'material_id': int(material_id)},
            )
        ).mappings().first()
        if not row:
            raise ServiceException(message='预占记录缺少可用批次，无法执行正式库存联动')
        return dict(row)

    @classmethod
    async def _create_material_outbound_documents_for_work_order_action(
        cls,
        *,
        db: AsyncSession,
        work_order: WorkOrder,
        action_type: str,
        prepared_items: list[dict[str, Any]],
        operator_id: int | None,
        operator_name: str | None,
        action_time: datetime,
        affected_material_ids: set[int],
    ) -> dict[int, dict[str, Any]]:
        from module_admin.service.material_mobile_service import MaterialMobileService

        await MaterialMobileService._ensure_outbound_tables(db)
        grouped_items: dict[str, list[dict[str, Any]]] = {}
        for item in prepared_items:
            warehouse = str(item['batchRow'].get('warehouse') or '').strip() or '默认仓'
            grouped_items.setdefault(warehouse, []).append(item)

        links: dict[int, dict[str, Any]] = {}
        for warehouse, items in grouped_items.items():
            outbound_no = await MaterialMobileService._generate_outbound_no(db)
            total_quantity = sum(float(item['quantity']) for item in items)
            total_amount = round(
                sum(float(item['quantity']) * float(item['batchRow'].get('unit_price') or 0) for item in items),
                2,
            )
            header_row = (
                await db.execute(
                    text(
                        """
                        INSERT INTO material_outbound
                            (
                                outbound_no,
                                warehouse,
                                total_quantity,
                                total_amount,
                                status,
                                purpose,
                                remark,
                                created_by,
                                created_by_name,
                                outbound_date,
                                created_at,
                                work_order_id,
                                order_no,
                                source_business_type,
                                source_business_id,
                                action_type
                            )
                        VALUES
                            (
                                :outbound_no,
                                :warehouse,
                                :total_quantity,
                                :total_amount,
                                1,
                                :purpose,
                                :remark,
                                :created_by,
                                :created_by_name,
                                :outbound_date,
                                :created_at,
                                :work_order_id,
                                :order_no,
                                'work_order',
                                :source_business_id,
                                :action_type
                            )
                        RETURNING id
                        """
                    ),
                    {
                        'outbound_no': outbound_no,
                        'warehouse': warehouse,
                        'total_quantity': round(total_quantity, 3),
                        'total_amount': total_amount,
                        'purpose': f'工单{cls.MATERIAL_ACTION_LABELS.get(action_type)}',
                        'remark': f'工单 {getattr(work_order, "order_no", "") or ""} {cls.MATERIAL_ACTION_LABELS.get(action_type)}',
                        'created_by': operator_id,
                        'created_by_name': operator_name,
                        'outbound_date': action_time,
                        'created_at': action_time,
                        'work_order_id': int(work_order.id),
                        'order_no': getattr(work_order, 'order_no', None),
                        'source_business_id': int(work_order.id),
                        'action_type': action_type,
                    },
                )
            ).mappings().first()
            outbound_id = int(header_row.get('id'))

            for item in items:
                batch_row = item['batchRow']
                quantity = float(item['quantity'])
                available_quantity = float(batch_row.get('remaining_quantity') or 0)
                if quantity > available_quantity:
                    raise ServiceException(message=f'批次[{batch_row.get("batch_no")}]库存不足，无法完成正式出库')
                detail_row = (
                    await db.execute(
                        text(
                            """
                            INSERT INTO material_outbound_detail
                                (
                                    outbound_id,
                                    outbound_no,
                                    batch_id,
                                    batch_no,
                                    material_id,
                                    material_no,
                                    material_name,
                                    specification,
                                    unit,
                                    warehouse,
                                    available_quantity,
                                    outbound_quantity,
                                    unit_price,
                                    total_price,
                                    remark,
                                    created_at,
                                    work_order_id,
                                    reservation_id,
                                    inbound_allocation_id,
                                    source_business_type,
                                    source_business_id
                                )
                            VALUES
                                (
                                    :outbound_id,
                                    :outbound_no,
                                    :batch_id,
                                    :batch_no,
                                    :material_id,
                                    :material_no,
                                    :material_name,
                                    :specification,
                                    :unit,
                                    :warehouse,
                                    :available_quantity,
                                    :outbound_quantity,
                                    :unit_price,
                                    :total_price,
                                    :remark,
                                    :created_at,
                                    :work_order_id,
                                    :reservation_id,
                                    :inbound_allocation_id,
                                    'work_order',
                                    :source_business_id
                                )
                            RETURNING id
                            """
                        ),
                        {
                            'outbound_id': outbound_id,
                            'outbound_no': outbound_no,
                            'batch_id': batch_row.get('id'),
                            'batch_no': batch_row.get('batch_no'),
                            'material_id': batch_row.get('material_id'),
                            'material_no': batch_row.get('material_no'),
                            'material_name': batch_row.get('material_name'),
                            'specification': batch_row.get('specification'),
                            'unit': batch_row.get('unit'),
                            'warehouse': warehouse,
                            'available_quantity': round(available_quantity, 3),
                            'outbound_quantity': round(quantity, 3),
                            'unit_price': float(batch_row.get('unit_price') or 0),
                            'total_price': round(quantity * float(batch_row.get('unit_price') or 0), 2),
                            'remark': item['remark'],
                            'created_at': action_time,
                            'work_order_id': int(work_order.id),
                            'reservation_id': int(item['submitItem'].reservation_id),
                            'inbound_allocation_id': item['reservation'].get('inboundAllocationId'),
                            'source_business_id': int(work_order.id),
                        },
                    )
                ).mappings().first()
                await db.execute(
                    text(
                        """
                        UPDATE material_batch
                        SET remaining_quantity = :remaining_quantity,
                            status = :status,
                            updated_at = now()
                        WHERE id = :batch_id
                        """
                    ),
                    {
                        'batch_id': batch_row.get('id'),
                        'remaining_quantity': max(round(available_quantity - quantity, 3), 0),
                        'status': 'depleted' if available_quantity - quantity <= 0 else 'available',
                    },
                )
                if batch_row.get('material_id') is not None:
                    affected_material_ids.add(int(batch_row.get('material_id')))
                links[int(item['submitItem'].reservation_id)] = {
                    'outboundId': outbound_id,
                    'outboundNo': outbound_no,
                    'outboundDetailId': int(detail_row.get('id')),
                }
        return links

    @classmethod
    async def _create_material_inbound_documents_for_work_order_return(
        cls,
        *,
        db: AsyncSession,
        work_order: WorkOrder,
        prepared_items: list[dict[str, Any]],
        operator_id: int | None,
        operator_name: str | None,
        action_time: datetime,
        affected_material_ids: set[int],
    ) -> dict[int, dict[str, Any]]:
        from module_admin.service.material_inbound_service import MaterialInboundService

        grouped_items: dict[str, list[dict[str, Any]]] = {}
        for item in prepared_items:
            warehouse = str(item['batchRow'].get('warehouse') or '').strip() or '默认仓'
            grouped_items.setdefault(warehouse, []).append(item)

        links: dict[int, dict[str, Any]] = {}
        for warehouse, items in grouped_items.items():
            inbound_no = await MaterialInboundService.generate_inbound_no(db)
            total_quantity = sum(float(item['quantity']) for item in items)
            total_amount = round(
                sum(float(item['quantity']) * float(item['batchRow'].get('unit_price') or 0) for item in items),
                2,
            )
            header_row = (
                await db.execute(
                    text(
                        """
                        INSERT INTO material_inbound
                            (
                                inbound_no,
                                inbound_type,
                                total_quantity,
                                total_amount,
                                status,
                                inbound_date,
                                warehouse,
                                inspect_result,
                                remark,
                                created_at,
                                created_by,
                                updated_by,
                                work_order_id,
                                source_business_type,
                                source_business_id
                            )
                        VALUES
                            (
                                :inbound_no,
                                2,
                                :total_quantity,
                                :total_amount,
                                1,
                                :inbound_date,
                                :warehouse,
                                1,
                                :remark,
                                :created_at,
                                :created_by,
                                :updated_by,
                                :work_order_id,
                                'work_order',
                                :source_business_id
                            )
                        RETURNING id
                        """
                    ),
                    {
                        'inbound_no': inbound_no,
                        'total_quantity': round(total_quantity, 3),
                        'total_amount': total_amount,
                        'inbound_date': action_time,
                        'warehouse': warehouse,
                        'remark': f'工单 {getattr(work_order, "order_no", "") or ""} 退料',
                        'created_at': action_time,
                        'created_by': operator_id,
                        'updated_by': operator_id,
                        'work_order_id': int(work_order.id),
                        'source_business_id': int(work_order.id),
                    },
                )
            ).mappings().first()
            inbound_id = int(header_row.get('id'))

            for index, item in enumerate(items):
                batch_row = item['batchRow']
                quantity = float(item['quantity'])
                detail_batch_no = str(batch_row.get('batch_no') or '')
                detail_row = (
                    await db.execute(
                        text(
                            """
                            INSERT INTO material_inbound_detail
                                (
                                    inbound_id,
                                    inbound_no,
                                    material_id,
                                    material_no,
                                    material_name,
                                    specification,
                                    unit,
                                    inbound_quantity,
                                    qualified_quantity,
                                    unit_price,
                                    total_price,
                                    batch_no,
                                    inspect_result,
                                    remark,
                                    created_at,
                                    work_order_id,
                                    reservation_id,
                                    inbound_allocation_id,
                                    source_business_type,
                                    source_business_id
                                )
                            VALUES
                                (
                                    :inbound_id,
                                    :inbound_no,
                                    :material_id,
                                    :material_no,
                                    :material_name,
                                    :specification,
                                    :unit,
                                    :inbound_quantity,
                                    :qualified_quantity,
                                    :unit_price,
                                    :total_price,
                                    :batch_no,
                                    1,
                                    :remark,
                                    :created_at,
                                    :work_order_id,
                                    :reservation_id,
                                    :inbound_allocation_id,
                                    'work_order',
                                    :source_business_id
                                )
                            RETURNING id
                            """
                        ),
                        {
                            'inbound_id': inbound_id,
                            'inbound_no': inbound_no,
                            'material_id': batch_row.get('material_id'),
                            'material_no': batch_row.get('material_no'),
                            'material_name': batch_row.get('material_name'),
                            'specification': batch_row.get('specification'),
                            'unit': batch_row.get('unit'),
                            'inbound_quantity': round(quantity, 3),
                            'qualified_quantity': round(quantity, 3),
                            'unit_price': float(batch_row.get('unit_price') or 0),
                            'total_price': round(quantity * float(batch_row.get('unit_price') or 0), 2),
                            'batch_no': detail_batch_no,
                            'remark': item['remark'],
                            'created_at': action_time,
                            'work_order_id': int(work_order.id),
                            'reservation_id': int(item['submitItem'].reservation_id),
                            'inbound_allocation_id': item['reservation'].get('inboundAllocationId'),
                            'source_business_id': int(work_order.id),
                        },
                    )
                ).mappings().first()
                available_quantity = float(batch_row.get('remaining_quantity') or 0)
                await db.execute(
                    text(
                        """
                        UPDATE material_batch
                        SET remaining_quantity = :remaining_quantity,
                            status = 'available',
                            updated_at = now()
                        WHERE id = :batch_id
                        """
                    ),
                    {
                        'batch_id': batch_row.get('id'),
                        'remaining_quantity': round(available_quantity + quantity, 3),
                    },
                )
                if batch_row.get('material_id') is not None:
                    affected_material_ids.add(int(batch_row.get('material_id')))
                links[int(item['submitItem'].reservation_id)] = {
                    'inboundId': inbound_id,
                    'inboundNo': inbound_no,
                    'inboundDetailId': int(detail_row.get('id')),
                }
        return links

    @classmethod
    def _build_work_order_execution_nodes(
        cls,
        *,
        work_order: WorkOrder,
        reservation_summary: dict[str, Any],
        allocation_summary: dict[str, Any],
        work_reports: list[dict[str, Any]],
        archive_snapshot: dict[str, Any] | None = None,
        material_action_summary: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        def latest_report_time(report_type: int) -> datetime | None:
            candidates = [
                item.get('createdAt') or item.get('endTime') or item.get('startTime')
                for item in work_reports
                if int(item.get('reportType') or 0) == report_type
            ]
            return max(candidates) if candidates else None

        def count_report(report_type: int) -> int:
            return len([item for item in work_reports if int(item.get('reportType') or 0) == report_type])

        abnormal_status = int(getattr(work_order, 'abnormal_status', 0) or 0)
        reschedule_status = int(getattr(work_order, 'reschedule_request_status', 0) or 0)
        if reschedule_status == 1:
            abnormal_label = '待处理重排'
            abnormal_type = 'warning'
            abnormal_summary = '已提交重排申请，等待排产处理'
        elif reschedule_status == 2:
            abnormal_label = '已重排'
            abnormal_type = 'info'
            abnormal_summary = '该工单已进入重排流程'
        elif abnormal_status == 1 and getattr(work_order, 'repair_order_id', None):
            abnormal_label = '整修处理中'
            abnormal_type = 'danger'
            abnormal_summary = f'关联整修单 {getattr(work_order, "repair_order_no", "") or "-"}'
        elif abnormal_status == 1:
            abnormal_label = '异常处理中'
            abnormal_type = 'danger'
            abnormal_summary = '当前工单存在未闭环异常'
        else:
            abnormal_label = '正常'
            abnormal_type = 'success'
            abnormal_summary = '当前未发现异常或重排阻塞'

        archive_ready = int(getattr(work_order, 'status', 0) or 0) == 3
        archive_label = '可归档' if archive_ready else '未归档'
        archive_type = 'success' if archive_ready else 'info'

        return [
            {
                'code': 'info',
                'title': '工单信息',
                'statusLabel': cls._format_execution_status(int(getattr(work_order, 'status', 0) or 0)),
                'statusType': 'primary',
                'historyCount': 1,
                'eventTime': getattr(work_order, 'updated_at', None) or getattr(work_order, 'created_at', None),
                'summary': '展示工单基础信息、计划信息和执行主状态',
            },
            {
                'code': 'reservation',
                'title': '物料预占',
                'statusLabel': reservation_summary.get('statusLabel'),
                'statusType': reservation_summary.get('statusType'),
                'historyCount': int(reservation_summary.get('totalCount') or 0),
                'eventTime': reservation_summary.get('latestTime'),
                'summary': f'活动 {reservation_summary.get("activeCount", 0)} 条，已释放 {reservation_summary.get("releasedCount", 0)} 条',
            },
            {
                'code': 'issue',
                'title': '领料/出库',
                'statusLabel': cls._format_issue_status_label(allocation_summary),
                'statusType': cls._format_issue_status_type(allocation_summary),
                'historyCount': int(allocation_summary.get('allocationCount') or 0),
                'eventTime': allocation_summary.get('latestTime'),
                'summary': (
                    f'已分配 {allocation_summary.get("allocatedCount", 0)}，'
                    f'已领料 {allocation_summary.get("issuedCount", 0)}，'
                    f'已消耗 {allocation_summary.get("consumedCount", 0)}'
                ),
            },
            {
                'code': 'materialAction',
                'title': '退补料/损耗',
                'statusLabel': '已记录' if any(float(material_action_summary.get('totals', {}).get(key) or 0) > 0 for key in ['return', 'supplement', 'loss']) else '未记录',
                'statusType': 'success' if any(float(material_action_summary.get('totals', {}).get(key) or 0) > 0 for key in ['return', 'supplement', 'loss']) else 'info',
                'historyCount': len(material_action_summary.get('reservationBalances', []) or []),
                'eventTime': None,
                'summary': (
                    f'退料 {float(material_action_summary.get("totals", {}).get("return") or 0):g}，'
                    f'补料 {float(material_action_summary.get("totals", {}).get("supplement") or 0):g}，'
                    f'损耗 {float(material_action_summary.get("totals", {}).get("loss") or 0):g}'
                ),
            },
            {
                'code': 'start',
                'title': '开工',
                'statusLabel': '已开工' if getattr(work_order, 'actual_start_time', None) else '未开工',
                'statusType': 'success' if getattr(work_order, 'actual_start_time', None) else 'info',
                'historyCount': count_report(1),
                'eventTime': latest_report_time(1) or getattr(work_order, 'actual_start_time', None),
                'summary': '开工后工单进入进行中',
            },
            {
                'code': 'finish',
                'title': '完工',
                'statusLabel': '待完工' if int(getattr(work_order, 'status', 0) or 0) in [0, 1] else '已完工登记',
                'statusType': 'success' if count_report(3) > 0 else 'info',
                'historyCount': count_report(3),
                'eventTime': latest_report_time(3) or getattr(work_order, 'actual_end_time', None),
                'summary': f'累计完工 {float(getattr(work_order, "completed_quantity", 0) or 0):g}',
            },
            {
                'code': 'quality',
                'title': '质检',
                'statusLabel': cls._format_quality_status_label(work_order),
                'statusType': cls._format_quality_status_type(work_order),
                'historyCount': count_report(5),
                'eventTime': latest_report_time(5),
                'summary': (
                    f'合格 {float(getattr(work_order, "qualified_quantity", 0) or 0):g}，'
                    f'不合格 {float(getattr(work_order, "unqualified_quantity", 0) or 0):g}'
                ),
            },
            {
                'code': 'abnormal',
                'title': '异常/重排',
                'statusLabel': abnormal_label,
                'statusType': abnormal_type,
                'historyCount': 1 if (abnormal_status or reschedule_status) else 0,
                'eventTime': (
                    getattr(work_order, 'reschedule_processed_time', None)
                    or getattr(work_order, 'reschedule_request_time', None)
                    or getattr(work_order, 'updated_at', None)
                ),
                'summary': abnormal_summary,
            },
            {
                'code': 'archive',
                'title': '归档',
                'statusLabel': archive_label,
                'statusType': archive_type,
                'historyCount': 0,
                'eventTime': None,
                'summary': '归档已在执行详情页接入，可在完成后进入终态处理',
            },
        ]

    @classmethod
    def _resolve_work_order_execution_current_node(
        cls,
        *,
        work_order: WorkOrder,
        reservation_summary: dict[str, Any],
        allocation_summary: dict[str, Any],
        archive_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        archive_snapshot = archive_snapshot or {}
        archive_snapshot = archive_snapshot or {}
        if archive_snapshot.get('archivedAt'):
            return {'allowed': False, 'reason': '已归档工单不允许删除'}
        status = int(getattr(work_order, 'status', 0) or 0)
        abnormal_status = int(getattr(work_order, 'abnormal_status', 0) or 0)
        reschedule_status = int(getattr(work_order, 'reschedule_request_status', 0) or 0)

        if archive_snapshot.get('archivedAt'):
            return {'code': 'archive', 'label': '已归档', 'description': '当前工单已归档冻结，不再允许继续执行普通业务动作。'}

        if reschedule_status == 1:
            return {'code': 'abnormal', 'label': '待处理重排', 'description': '当前工单已提交重排申请，等待排产处理。'}
        if abnormal_status == 1:
            return {'code': 'abnormal', 'label': '异常处理中', 'description': '当前工单存在异常或整修处理，请优先完成异常闭环。'}
        if status == 5:
            return {'code': 'quality', 'label': '待质检', 'description': '本次完工已登记，下一步需要录入质检结果。'}
        if status == 3:
            return {'code': 'archive', 'label': '已完成待归档', 'description': '当前工单业务上已完成，可进入归档流程。'}
        if status == 1:
            return {'code': 'finish', 'label': '进行中', 'description': '当前工单正在执行，可继续登记完工、异常或重排。'}
        if allocation_summary.get('hasIssuedOrConsumed'):
            return {'code': 'start', 'label': '待开工', 'description': '当前已存在领料/消耗迹象，可进入开工处理。'}
        if int(reservation_summary.get('activeCount') or 0) > 0:
            return {'code': 'issue', 'label': '待领料', 'description': '当前已有物料预占，但尚未形成领料记录。'}
        return {'code': 'reservation', 'label': '待预占', 'description': '当前工单尚未形成明确的物料执行闭环。'}

    @classmethod
    def _build_work_order_execution_action_state(
        cls,
        *,
        work_order: WorkOrder,
        allocation_summary: dict[str, Any],
        delete_policy: dict[str, Any],
        archive_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        archive_snapshot = archive_snapshot or {}
        status = int(getattr(work_order, 'status', 0) or 0)
        reschedule_status = int(getattr(work_order, 'reschedule_request_status', 0) or 0)
        is_archived = bool(archive_snapshot.get('archivedAt'))
        can_start = status == 0 and bool(allocation_summary.get('hasIssuedOrConsumed')) and not is_archived
        start_block_reason = None
        if is_archived:
            start_block_reason = '已归档工单不允许继续执行'
        if status != 0 and not is_archived:
            start_block_reason = '只有待开工工单允许开工'
        elif not allocation_summary.get('hasIssuedOrConsumed'):
            start_block_reason = '当前未形成领料记录，暂不建议直接开工'

        return {
            'canStart': can_start,
            'startBlockReason': start_block_reason,
            'canFinish': status == 1 and not is_archived,
            'finishBlockReason': None if status == 1 else '只有进行中的工单允许完工',
            'canQuality': status == 5 and not is_archived,
            'qualityBlockReason': None if status == 5 else '只有待质检工单允许录入质检',
            'canReschedule': status not in [3, 4] and reschedule_status == 0 and not is_archived,
            'rescheduleBlockReason': '当前工单已提交重排申请' if reschedule_status > 0 else (
                None if status not in [3, 4] else '已完成或已关闭工单不支持再次提交重排'
            ),
            'canCreateRepair': status != 2 and not is_archived,
            'repairBlockReason': None if status != 2 else '暂停状态工单暂不允许重复发起整修',
            'canArchive': status == 3 and not is_archived,
            'archiveBlockReason': None if status == 3 else '只有已完成工单才会进入可归档状态',
            'canMaterialAction': status not in [4] and not is_archived,
            'materialActionBlockReason': None if status not in [4] and not is_archived else ('已归档工单不允许继续执行' if is_archived else '已关闭工单不支持继续记录物料动作'),
            'canDelete': bool(delete_policy.get('allowed')),
            'deleteBlockReason': delete_policy.get('reason'),
        }

    @classmethod
    async def _find_work_orders_with_issued_materials(
        cls, db: AsyncSession, work_orders: list[WorkOrder]
    ) -> list[str]:
        work_order_ids = [int(item.id) for item in work_orders if getattr(item, 'id', None) is not None]
        if not work_order_ids:
            return []

        reservations = await WorkOrderMaterialReservationDao.get_by_work_order_ids(
            db,
            work_order_ids,
            include_released=False,
        )
        allocation_ids = sorted(
            {
                int(getattr(item, 'inbound_allocation_id'))
                for item in reservations
                if getattr(item, 'inbound_allocation_id', None) is not None
            }
        )
        if not allocation_ids:
            return []

        allocation_rows = (
            await db.execute(
                select(InboundAllocation.id, InboundAllocation.status).where(InboundAllocation.id.in_(allocation_ids))
            )
        ).all()
        allocation_status_map = {int(row.id): int(row.status or 0) for row in allocation_rows}
        blocked_order_nos: list[str] = []
        for work_order in work_orders:
            work_order_id = getattr(work_order, 'id', None)
            if work_order_id is None:
                continue
            related_reservations = [
                item for item in reservations if int(getattr(item, 'work_order_id', 0) or 0) == int(work_order_id)
            ]
            has_issued_or_consumed = any(
                allocation_status_map.get(int(getattr(item, 'inbound_allocation_id')), 0) in [1, 2]
                for item in related_reservations
                if getattr(item, 'inbound_allocation_id', None) is not None
            )
            if has_issued_or_consumed:
                blocked_order_nos.append(str(getattr(work_order, 'order_no', None) or work_order_id))
        return blocked_order_nos

    @classmethod
    def _evaluate_work_order_delete_policy(
        cls, work_order: WorkOrder, allocation_summary: dict[str, Any], archive_snapshot: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        status = int(getattr(work_order, 'status', 0) or 0)
        if status != 0:
            return {'allowed': False, 'reason': '只有待开工工单允许删除'}
        if allocation_summary.get('hasIssuedOrConsumed'):
            return {'allowed': False, 'reason': '当前工单已领料或已消耗，不能直接删除'}
        return {'allowed': True, 'reason': None}

    @classmethod
    def _format_execution_status(cls, status: int) -> str:
        return {
            0: '待开工',
            1: '进行中',
            2: '暂停',
            3: '已完成',
            4: '已关闭',
            5: '待质检',
        }.get(status, '未设置')

    @classmethod
    def _format_issue_status_label(cls, allocation_summary: dict[str, Any]) -> str:
        if int(allocation_summary.get('consumedCount') or 0) > 0:
            return '已消耗'
        if int(allocation_summary.get('issuedCount') or 0) > 0:
            return '已领料'
        if int(allocation_summary.get('allocationCount') or 0) > 0:
            return '待领料'
        return '未领料'

    @classmethod
    def _format_issue_status_type(cls, allocation_summary: dict[str, Any]) -> str:
        if int(allocation_summary.get('consumedCount') or 0) > 0:
            return 'success'
        if int(allocation_summary.get('issuedCount') or 0) > 0:
            return 'warning'
        if int(allocation_summary.get('allocationCount') or 0) > 0:
            return 'info'
        return 'info'

    @classmethod
    def _format_quality_status_label(cls, work_order: WorkOrder) -> str:
        status = int(getattr(work_order, 'status', 0) or 0)
        if status == 5:
            return '待质检'
        if float(getattr(work_order, 'qualified_quantity', 0) or 0) > 0 or float(getattr(work_order, 'unqualified_quantity', 0) or 0) > 0:
            return '已质检'
        return '未质检'

    @classmethod
    def _format_quality_status_type(cls, work_order: WorkOrder) -> str:
        status = int(getattr(work_order, 'status', 0) or 0)
        if status == 5:
            return 'warning'
        if float(getattr(work_order, 'qualified_quantity', 0) or 0) > 0 or float(getattr(work_order, 'unqualified_quantity', 0) or 0) > 0:
            return 'success'
        return 'info'

    @classmethod
    async def _list_work_order_material_actions(
        cls, db: AsyncSession, work_order_id: int
    ) -> list[dict[str, Any]]:
        await cls._ensure_execution_schema(db)
        await cls._ensure_work_order_material_action_table(db)
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        work_order_id,
                        order_no,
                        reservation_id,
                        inbound_allocation_id,
                        material_id,
                        material_no,
                        material_name,
                        batch_no,
                        action_type,
                        quantity,
                        remark,
                        outbound_id,
                        outbound_no,
                        outbound_detail_id,
                        inbound_id,
                        inbound_no,
                        inbound_detail_id,
                        warehouse,
                        created_at,
                        created_by,
                        created_by_name
                    FROM work_order_material_action
                    WHERE work_order_id = :work_order_id
                    ORDER BY created_at DESC, id DESC
                    """
                ),
                {'work_order_id': work_order_id},
            )
        ).mappings().all()

        return [
            {
                'id': int(row.get('id')),
                'workOrderId': int(row.get('work_order_id')),
                'orderNo': row.get('order_no'),
                'reservationId': row.get('reservation_id'),
                'inboundAllocationId': row.get('inbound_allocation_id'),
                'materialId': row.get('material_id'),
                'materialNo': row.get('material_no'),
                'materialName': row.get('material_name'),
                'batchNo': row.get('batch_no'),
                'actionType': row.get('action_type'),
                'actionLabel': cls.MATERIAL_ACTION_LABELS.get(str(row.get('action_type') or ''), row.get('action_type')),
                'quantity': float(row.get('quantity') or 0),
                'remark': row.get('remark'),
                'outboundId': row.get('outbound_id'),
                'outboundNo': row.get('outbound_no'),
                'outboundDetailId': row.get('outbound_detail_id'),
                'inboundId': row.get('inbound_id'),
                'inboundNo': row.get('inbound_no'),
                'inboundDetailId': row.get('inbound_detail_id'),
                'warehouse': row.get('warehouse'),
                'createdAt': row.get('created_at'),
                'createdBy': row.get('created_by'),
                'createdByName': row.get('created_by_name'),
            }
            for row in rows
        ]

    @classmethod
    def _build_work_order_execution_nodes(
        cls,
        *,
        work_order: WorkOrder,
        reservation_summary: dict[str, Any],
        allocation_summary: dict[str, Any],
        work_reports: list[dict[str, Any]],
        archive_snapshot: dict[str, Any] | None = None,
        material_action_summary: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        archive_snapshot = archive_snapshot or {}
        material_action_summary = material_action_summary or {'totals': {}, 'reservationBalances': []}

        def latest_report_time(report_type: int) -> datetime | None:
            candidates = [
                item.get('createdAt') or item.get('endTime') or item.get('startTime')
                for item in work_reports
                if int(item.get('reportType') or 0) == report_type
            ]
            return max(candidates) if candidates else None

        def count_report(report_type: int) -> int:
            return len([item for item in work_reports if int(item.get('reportType') or 0) == report_type])

        abnormal_status = int(getattr(work_order, 'abnormal_status', 0) or 0)
        reschedule_status = int(getattr(work_order, 'reschedule_request_status', 0) or 0)
        if reschedule_status == 1:
            abnormal_label, abnormal_type, abnormal_summary = '待处理重排', 'warning', '已提交重排申请，等待排产处理'
        elif reschedule_status == 2:
            abnormal_label, abnormal_type, abnormal_summary = '已重排', 'info', '该工单已进入重排流程'
        elif abnormal_status == 1 and getattr(work_order, 'repair_order_id', None):
            abnormal_label, abnormal_type, abnormal_summary = '整修处理中', 'danger', f'关联整修单 {getattr(work_order, "repair_order_no", "") or "-"}'
        elif abnormal_status == 1:
            abnormal_label, abnormal_type, abnormal_summary = '异常处理中', 'danger', '当前工单存在未闭环异常'
        else:
            abnormal_label, abnormal_type, abnormal_summary = '正常', 'success', '当前未发现异常或重排阻塞'

        is_archived = bool(archive_snapshot.get('archivedAt'))
        archive_ready = int(getattr(work_order, 'status', 0) or 0) == 3
        archive_label = '已归档' if is_archived else ('可归档' if archive_ready else '未归档')
        archive_type = 'success' if is_archived or archive_ready else 'info'
        action_totals = material_action_summary.get('totals', {})
        has_material_action = any(float(action_totals.get(key) or 0) > 0 for key in ['return', 'supplement', 'loss'])

        return [
            {
                'code': 'info',
                'title': '工单信息',
                'statusLabel': cls._format_execution_status(int(getattr(work_order, 'status', 0) or 0)),
                'statusType': 'primary',
                'historyCount': 1,
                'eventTime': getattr(work_order, 'updated_at', None) or getattr(work_order, 'created_at', None),
                'summary': '展示工单基础信息、计划信息和执行主状态',
            },
            {
                'code': 'reservation',
                'title': '物料预占',
                'statusLabel': reservation_summary.get('statusLabel'),
                'statusType': reservation_summary.get('statusType'),
                'historyCount': int(reservation_summary.get('totalCount') or 0),
                'eventTime': reservation_summary.get('latestTime'),
                'summary': f'活动 {reservation_summary.get("activeCount", 0)} 条，已释放 {reservation_summary.get("releasedCount", 0)} 条',
            },
            {
                'code': 'issue',
                'title': '领料/出库',
                'statusLabel': cls._format_issue_status_label(allocation_summary),
                'statusType': cls._format_issue_status_type(allocation_summary),
                'historyCount': int(allocation_summary.get('allocationCount') or 0),
                'eventTime': allocation_summary.get('latestTime'),
                'summary': (
                    f'已分配 {allocation_summary.get("allocatedCount", 0)}，'
                    f'已领料 {allocation_summary.get("issuedCount", 0)}，'
                    f'已消耗 {allocation_summary.get("consumedCount", 0)}'
                ),
            },
            {
                'code': 'materialAction',
                'title': '退补料/损耗',
                'statusLabel': '已记录' if has_material_action else '未记录',
                'statusType': 'success' if has_material_action else 'info',
                'historyCount': len(material_action_summary.get('reservationBalances', []) or []),
                'eventTime': None,
                'summary': (
                    f'退料 {float(action_totals.get("return") or 0):g}，'
                    f'补料 {float(action_totals.get("supplement") or 0):g}，'
                    f'损耗 {float(action_totals.get("loss") or 0):g}'
                ),
            },
            {
                'code': 'start',
                'title': '开工',
                'statusLabel': '已开工' if getattr(work_order, 'actual_start_time', None) else '未开工',
                'statusType': 'success' if getattr(work_order, 'actual_start_time', None) else 'info',
                'historyCount': count_report(1),
                'eventTime': latest_report_time(1) or getattr(work_order, 'actual_start_time', None),
                'summary': '开工后工单进入进行中',
            },
            {
                'code': 'finish',
                'title': '完工',
                'statusLabel': '待完工' if int(getattr(work_order, 'status', 0) or 0) in [0, 1] else '已完工登记',
                'statusType': 'success' if count_report(3) > 0 else 'info',
                'historyCount': count_report(3),
                'eventTime': latest_report_time(3) or getattr(work_order, 'actual_end_time', None),
                'summary': f'累计完工 {float(getattr(work_order, "completed_quantity", 0) or 0):g}',
            },
            {
                'code': 'quality',
                'title': '质检',
                'statusLabel': cls._format_quality_status_label(work_order),
                'statusType': cls._format_quality_status_type(work_order),
                'historyCount': count_report(5),
                'eventTime': latest_report_time(5),
                'summary': (
                    f'合格 {float(getattr(work_order, "qualified_quantity", 0) or 0):g}，'
                    f'不合格 {float(getattr(work_order, "unqualified_quantity", 0) or 0):g}'
                ),
            },
            {
                'code': 'abnormal',
                'title': '异常/重排',
                'statusLabel': abnormal_label,
                'statusType': abnormal_type,
                'historyCount': 1 if (abnormal_status or reschedule_status) else 0,
                'eventTime': getattr(work_order, 'reschedule_processed_time', None) or getattr(work_order, 'reschedule_request_time', None) or getattr(work_order, 'updated_at', None),
                'summary': abnormal_summary,
            },
            {
                'code': 'archive',
                'title': '归档',
                'statusLabel': archive_label,
                'statusType': archive_type,
                'historyCount': 1 if is_archived else 0,
                'eventTime': archive_snapshot.get('archivedAt'),
                'summary': archive_snapshot.get('archiveReason') or ('已归档' if is_archived else '当前尚未归档'),
            },
        ]

    @classmethod
    def _resolve_work_order_execution_current_node(
        cls,
        *,
        work_order: WorkOrder,
        reservation_summary: dict[str, Any],
        allocation_summary: dict[str, Any],
        archive_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        archive_snapshot = archive_snapshot or {}
        status = int(getattr(work_order, 'status', 0) or 0)
        abnormal_status = int(getattr(work_order, 'abnormal_status', 0) or 0)
        reschedule_status = int(getattr(work_order, 'reschedule_request_status', 0) or 0)

        if archive_snapshot.get('archivedAt'):
            return {'code': 'archive', 'label': '已归档', 'description': '当前工单已归档冻结，不再允许继续执行普通业务动作。'}
        if reschedule_status == 1:
            return {'code': 'abnormal', 'label': '待处理重排', 'description': '当前工单已提交重排申请，等待排产处理。'}
        if abnormal_status == 1:
            return {'code': 'abnormal', 'label': '异常处理中', 'description': '当前工单存在异常或整修处理，请优先完成异常闭环。'}
        if status == 5:
            return {'code': 'quality', 'label': '待质检', 'description': '本次完工已登记，下一步需要录入质检结果。'}
        if status == 3:
            return {'code': 'archive', 'label': '已完成待归档', 'description': '当前工单业务上已完成，可以进入归档。'}
        if status == 1:
            return {'code': 'finish', 'label': '进行中', 'description': '当前工单正在执行，可继续登记完工、异常或重排。'}
        if allocation_summary.get('hasIssuedOrConsumed'):
            return {'code': 'start', 'label': '待开工', 'description': '当前已存在领料或消耗迹象，可进入开工处理。'}
        if int(reservation_summary.get('activeCount') or 0) > 0:
            return {'code': 'issue', 'label': '待领料', 'description': '当前已有物料预占，但尚未形成领料记录。'}
        return {'code': 'reservation', 'label': '待预占', 'description': '当前工单尚未形成明确的物料执行闭环。'}

    @classmethod
    def _build_work_order_execution_action_state(
        cls,
        *,
        work_order: WorkOrder,
        allocation_summary: dict[str, Any],
        delete_policy: dict[str, Any],
        archive_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        archive_snapshot = archive_snapshot or {}
        status = int(getattr(work_order, 'status', 0) or 0)
        reschedule_status = int(getattr(work_order, 'reschedule_request_status', 0) or 0)
        is_archived = bool(archive_snapshot.get('archivedAt'))
        can_start = status == 0 and bool(allocation_summary.get('hasIssuedOrConsumed')) and not is_archived
        if is_archived:
            start_block_reason = '已归档工单不允许继续执行'
        elif status != 0:
            start_block_reason = '只有待开工工单允许开工'
        elif not allocation_summary.get('hasIssuedOrConsumed'):
            start_block_reason = '当前未形成领料记录，建议先完成领料/补料后再开工'
        else:
            start_block_reason = None

        return {
            'canStart': can_start,
            'startBlockReason': start_block_reason,
            'canFinish': status == 1 and not is_archived,
            'finishBlockReason': None if status == 1 and not is_archived else ('已归档工单不允许继续执行' if is_archived else '只有进行中的工单允许完工'),
            'canQuality': status == 5 and not is_archived,
            'qualityBlockReason': None if status == 5 and not is_archived else ('已归档工单不允许继续执行' if is_archived else '只有待质检工单允许录入质检'),
            'canReschedule': status not in [3, 4] and reschedule_status == 0 and not is_archived,
            'rescheduleBlockReason': '当前工单已提交重排申请' if reschedule_status > 0 else ('已归档工单不允许继续执行' if is_archived else (None if status not in [3, 4] else '已完成或已关闭工单不支持再次提交重排')),
            'canCreateRepair': status != 2 and not is_archived,
            'repairBlockReason': None if status != 2 and not is_archived else ('已归档工单不允许继续执行' if is_archived else '暂停状态工单暂不允许重复发起整修'),
            'canArchive': status == 3 and not is_archived,
            'archiveBlockReason': '当前工单已归档' if is_archived else (None if status == 3 else '只有已完成工单才允许归档'),
            'canMaterialAction': status not in [4] and not is_archived,
            'materialActionBlockReason': None if status not in [4] and not is_archived else ('已归档工单不允许继续执行' if is_archived else '已关闭工单不支持继续记录物料动作'),
            'canDelete': bool(delete_policy.get('allowed')),
            'deleteBlockReason': delete_policy.get('reason'),
        }

    @classmethod
    def _evaluate_work_order_delete_policy(
        cls, work_order: WorkOrder, allocation_summary: dict[str, Any], archive_snapshot: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        archive_snapshot = archive_snapshot or {}
        if archive_snapshot.get('archivedAt'):
            return {'allowed': False, 'reason': '已归档工单不允许删除'}
        status = int(getattr(work_order, 'status', 0) or 0)
        if status != 0:
            return {'allowed': False, 'reason': '只有待开工工单允许删除'}
        if allocation_summary.get('hasIssuedOrConsumed'):
            return {'allowed': False, 'reason': '当前工单已领料或已消耗，不能直接删除'}
        return {'allowed': True, 'reason': None}

    @classmethod
    async def get_work_order_candidate_list_services(
        cls, db: AsyncSession, query_object: WorkOrderCandidateQueryModel
    ) -> list[WorkOrderCandidateModel]:
        await PartDao.ensure_schema(db)
        candidate_rows = await WorkOrderDao.get_work_order_candidates(db, query_object)
        if not candidate_rows:
            return []

        part_ids = [int(item.get('partId')) for item in candidate_rows if item.get('partId') is not None]
        mold_ids = [int(item.get('moldId')) for item in candidate_rows if item.get('moldId') is not None]
        part_boms = await BomDao.get_boms_by_part_ids(db, part_ids)
        common_mold_boms = await BomDao.get_common_boms_by_mold_ids(db, mold_ids)
        part_requirements = await cls._list_material_requirements_for_work_order_context(db, part_ids, mold_ids)
        part_bom_map, mold_bom_map = cls._build_bom_maps_from_rows(part_boms, common_mold_boms)
        part_requirement_map = cls._build_requirement_map_from_rows(part_requirements)
        part_mold_map = cls._build_part_mold_map_from_requirement_rows(part_requirements)
        part_shared_group_display_map = cls._build_part_shared_group_display_map(part_requirements)
        for item in candidate_rows:
            if item.get('partId') is None:
                continue
            normalized_part_id = int(item.get('partId'))
            normalized_mold_id = int(item.get('moldId')) if item.get('moldId') is not None else None
            part_mold_map[normalized_part_id] = normalized_mold_id
        candidate_rows = await cls._append_shared_group_display_candidate_rows(
            db=db,
            candidate_rows=candidate_rows,
            part_requirements=part_requirements,
            part_mold_map=part_mold_map,
        )
        part_ids = [int(item.get('partId')) for item in candidate_rows if item.get('partId') is not None]
        mold_ids = [int(item.get('moldId')) for item in candidate_rows if item.get('moldId') is not None]
        part_shared_work_order_group_key_map = cls._build_part_shared_work_order_group_key_map(
            part_requirement_map=part_requirement_map,
            part_mold_map=part_mold_map,
        )
        bom_source_pool_map = await cls._build_bom_source_pool_map(db, part_boms + common_mold_boms)
        requirement_source_pool_map = await cls._build_requirement_source_pool_map(db, part_requirements)

        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(db, list(part_mold_map.keys()))
        open_part_ids, blocked_shared_work_order_group_keys = cls._resolve_open_work_order_block_sets(
            open_orders=open_orders,
            part_shared_work_order_group_key_map=part_shared_work_order_group_key_map,
        )
        result: list[WorkOrderCandidateModel] = []
        for item in candidate_rows:
            part_id = int(item.get('partId')) if item.get('partId') is not None else None
            mold_id = int(item.get('moldId')) if item.get('moldId') is not None else None
            remaining_quantity = max(int(item.get('remainingQuantity') or 0), 0)
            process_id = item.get('processId')
            nc_program_status, nc_program_status_label = cls._resolve_nc_program_status(item, None)
            has_missing_nc_program = nc_program_status == 'missing_program'
            selected_boms = cls._select_boms_for_part(part_id, mold_id, part_bom_map, mold_bom_map)
            selected_requirements = cls._select_requirements_for_part(part_id, part_requirement_map)
            selected_demands = cls._build_material_demands(
                selected_boms=selected_boms,
                selected_requirements=selected_requirements,
            )
            demand_count, shortage_item_count, total_shortage_quantity = cls._summarize_material_demand_status(
                selected_demands=selected_demands,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            simulated_plan_quantity = cls._calculate_simulated_plan_quantity(
                remaining_quantity=remaining_quantity,
                selected_demands=selected_demands,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            selectable, block_code, block_reason = resolve_candidate_block(
                bom_count=demand_count,
                shortage_item_count=shortage_item_count,
                simulated_plan_quantity=simulated_plan_quantity,
                process_id=process_id,
                operation_count=int(item.get('operationCount') or 0),
                has_missing_nc_program=has_missing_nc_program,
                remaining_quantity=remaining_quantity,
                part_id=part_id,
                open_part_ids=open_part_ids,
                shared_work_order_group_key=part_shared_work_order_group_key_map.get(part_id),
                blocked_shared_work_order_group_keys=blocked_shared_work_order_group_keys,
            )
            if selectable and remaining_quantity > 0 and simulated_plan_quantity <= 0:
                selectable = False
                block_code = 'material_shortage'
                block_reason = '物料库存不足'
                block_reason = '当前指定料不足，无法生成'
            if selectable is False and block_code == 'material_shortage':
                block_reason = '物料库存不足'
            simulated_block_reason = None
            if remaining_quantity > 0:
                if simulated_plan_quantity <= 0:
                    simulated_block_reason = '当前指定料不足，无法生成'
                elif simulated_plan_quantity < remaining_quantity:
                    simulated_block_reason = (
                        f'部分齐套：可生成{simulated_plan_quantity}个，'
                        f'剩余{remaining_quantity - simulated_plan_quantity}个待指定料齐套'
                    )
            if remaining_quantity > 0:
                if simulated_plan_quantity <= 0:
                    simulated_block_reason = '物料库存不足'
                elif simulated_plan_quantity < remaining_quantity:
                    simulated_block_reason = f'库存仅支持生成 {simulated_plan_quantity} 件，还差 {remaining_quantity - simulated_plan_quantity} 件'
            if selectable and not block_reason and simulated_block_reason:
                block_reason = simulated_block_reason
            result.append(
                WorkOrderCandidateModel.model_validate(
                    {
                        **item,
                        **part_shared_group_display_map.get(part_id, {}),
                        'bomVersion': cls._build_demand_source_summary(selected_demands),
                        'bomCount': demand_count,
                        'shortageItemCount': shortage_item_count,
                        'totalShortageQuantity': float(total_shortage_quantity),
                        'bomScope': 'material_demand',
                        'bomScopeLabel': '物料需求',
                        'ncProgramStatus': nc_program_status,
                        'ncProgramStatusLabel': nc_program_status_label,
                        'selectable': selectable,
                        'blockCode': block_code,
                        'blockReason': block_reason,
                        'simulatedPlanQuantity': simulated_plan_quantity,
                        'simulatedSelectable': simulated_plan_quantity > 0,
                        'simulatedBlockReason': simulated_block_reason,
                    }
                )
            )
        return result

    @classmethod
    async def _repair_work_order_collection_part_names(
        cls,
        db: AsyncSession,
        data: PageModel | list[WorkOrderModel] | list[dict[str, Any]],
    ) -> PageModel | list[WorkOrderModel] | list[dict[str, Any]]:
        if isinstance(data, PageModel):
            data.rows = await cls._repair_work_order_rows_part_names(db, data.rows)
            return data
        return await cls._repair_work_order_rows_part_names(db, data)

    @classmethod
    async def _repair_work_order_rows_part_names(
        cls,
        db: AsyncSession,
        rows: list[Any],
    ) -> list[Any]:
        if not rows:
            return rows

        fallback_part_name_map = await cls._load_work_order_part_name_fallback_map(db, rows)
        repaired_rows: list[Any] = []
        for row in rows:
            part_id = cls._parse_int(cls._read_attr(row, 'part_id', 'partId'))
            resolved_name = cls._resolve_effective_part_name(
                cls._read_attr(row, 'part_name', 'partName'),
                fallback_part_name_map.get(part_id),
                cls._read_attr(row, 'part_no', 'partNo'),
            )
            if isinstance(row, dict):
                repaired_row = dict(row)
                if resolved_name is not None:
                    repaired_row['part_name'] = resolved_name
                    repaired_row['partName'] = resolved_name
                repaired_rows.append(repaired_row)
                continue
            if isinstance(row, WorkOrderModel):
                repaired_rows.append(row.model_copy(update={'part_name': resolved_name}))
                continue
            if resolved_name is not None:
                setattr(row, 'part_name', resolved_name)
            repaired_rows.append(row)
        return repaired_rows

    @classmethod
    async def _load_work_order_part_name_fallback_map(
        cls,
        db: AsyncSession,
        rows: list[Any],
    ) -> dict[int, str]:
        part_ids: list[int] = []
        for row in rows:
            part_id = cls._parse_int(cls._read_attr(row, 'part_id', 'partId'))
            if part_id is None:
                continue
            if part_id not in part_ids:
                part_ids.append(part_id)
        if not part_ids:
            return {}

        parts = await PartDao.get_part_list_by_ids(db, part_ids)
        fallback_map: dict[int, str] = {}
        for part in parts:
            part_id = cls._parse_int(getattr(part, 'id', None))
            resolved_name = cls._resolve_effective_part_name(
                getattr(part, 'part_name', None),
                getattr(part, 'part_no', None),
            )
            if part_id is not None and resolved_name:
                fallback_map[part_id] = resolved_name
        return fallback_map

    @staticmethod
    def _normalize_part_name(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        normalized = text.replace('？', '?')
        if normalized.lower() in {'null', 'none', 'n/a', 'na'}:
            return None
        if all(char == '?' for char in normalized):
            return None
        return text

    @classmethod
    def _resolve_effective_part_name(cls, *candidates: Any) -> str | None:
        for candidate in candidates:
            normalized = cls._normalize_part_name(candidate)
            if normalized:
                return normalized
        return None

    @staticmethod
    def _read_attr(source: Any, *names: str) -> Any:
        if source is None:
            return None
        for name in names:
            if isinstance(source, dict) and name in source:
                return source.get(name)
            if hasattr(source, name):
                return getattr(source, name)
        return None

    @staticmethod
    def _normalize_plan_start_time(value: Any) -> datetime | None:
        if value in (None, ''):
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, date):
            return datetime(value.year, value.month, value.day)
        return None

    @classmethod
    def _resolve_generated_plan_start_time(
        cls,
        *,
        part_id: int | None,
        mold_id: int | None,
        part_transit_summary_map: dict[int, dict[str, Any]],
        mold_common_transit_summary_map: dict[int, dict[str, Any]],
    ) -> datetime | None:
        if part_id is not None:
            part_summary = part_transit_summary_map.get(int(part_id))
            if part_summary is not None:
                return cls._normalize_plan_start_time(part_summary.get('latest_expected_date'))
        if mold_id is not None:
            mold_summary = mold_common_transit_summary_map.get(int(mold_id))
            if mold_summary is not None:
                return cls._normalize_plan_start_time(mold_summary.get('latest_expected_date'))
        return None

    @staticmethod
    def _parse_int(value: Any) -> int | None:
        if value in (None, ''):
            return None
        try:
            return int(Decimal(str(value)))
        except (InvalidOperation, ValueError, TypeError):
            return None

    @staticmethod
    def _resolve_required_end_time_for_generation(mold: Any, project_map: dict[int, Any]) -> datetime | None:
        planned_end_time = getattr(mold, 'planned_end_time', None)
        if planned_end_time is not None:
            return planned_end_time

        project_id = getattr(mold, 'project_id', None)
        if project_id is None:
            return None

        try:
            normalized_project_id = int(project_id)
        except (TypeError, ValueError):
            return None

        project = project_map.get(normalized_project_id)
        if project is None:
            return None
        return getattr(project, 'end_date', None)

    @classmethod
    async def generate_work_order_services(
        cls, db: AsyncSession, generate_model: GenerateWorkOrderModel, operator_id: int | None = None
    ) -> dict:
        part_ids = await cls._resolve_generate_part_ids(db, generate_model)
        if not part_ids:
            raise ServiceException(message='请选择需要生成工单的零件')

        part_list = await PartDao.get_part_list_by_ids(db, part_ids)
        if not part_list:
            raise ServiceException(message='未找到可生成工单的零件')
        part_bom_summary_map = await WorkOrderDao.get_part_bom_summary_by_part_ids(
            db, [int(part.id) for part in part_list if part.id is not None]
        )
        mold_bom_summary_map = await WorkOrderDao.get_mold_bom_summary_by_mold_ids(
            db, [int(part.mold_id) for part in part_list if part.mold_id is not None]
        )
        mold_ids = [int(part.mold_id) for part in part_list if part.mold_id is not None]
        mold_map = {
            int(mold.id): mold
            for mold in await MoldDao.get_mold_list_by_ids(db, mold_ids)
            if mold.id is not None
        }
        project_ids = [
            int(mold.project_id)
            for mold in mold_map.values()
            if getattr(mold, 'project_id', None) is not None
        ]
        project_map = {
            int(project.id): project
            for project in await ProjectDao.get_project_list_by_ids(db, project_ids)
            if project.id is not None
        }
        part_boms = await BomDao.get_boms_by_part_ids(db, [int(part.id) for part in part_list if part.id is not None])
        common_mold_boms = await BomDao.get_common_boms_by_mold_ids(db, mold_ids)
        part_requirements = await cls._list_material_requirements_for_work_order_context(
            db,
            [int(part.id) for part in part_list if part.id is not None],
            mold_ids,
        )
        part_bom_map, mold_bom_map = cls._build_bom_maps_from_rows(part_boms, common_mold_boms)
        part_requirement_map = cls._build_requirement_map_from_rows(part_requirements)
        part_mold_map = cls._build_part_mold_map_from_requirement_rows(part_requirements)
        for part in part_list:
            if part.id is None:
                continue
            part_mold_map[int(part.id)] = int(part.mold_id) if part.mold_id is not None else None
        part_shared_work_order_group_key_map = cls._build_part_shared_work_order_group_key_map(
            part_requirement_map=part_requirement_map,
            part_mold_map=part_mold_map,
        )
        available_bom_source_pool_map = await cls._build_bom_source_pool_map(db, part_boms + common_mold_boms)
        available_requirement_source_pool_map = await cls._build_requirement_source_pool_map(db, part_requirements)
        part_transit_summary_map = await WorkOrderDao.get_part_transit_summary_by_part_ids(
            db, [int(part.id) for part in part_list if part.id is not None]
        )
        mold_common_transit_summary_map = await WorkOrderDao.get_mold_common_transit_summary_by_mold_ids(db, mold_ids)

        part_mold_map = cls._build_part_mold_map_from_requirement_rows(part_requirements)
        for part in part_list:
            if part.id is None:
                continue
            part_mold_map[int(part.id)] = int(part.mold_id) if part.mold_id is not None else None
        part_shared_work_order_group_key_map = cls._build_part_shared_work_order_group_key_map(
            part_requirement_map=part_requirement_map,
            part_mold_map=part_mold_map,
        )
        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(db, list(part_mold_map.keys()))
        open_part_ids, blocked_shared_work_order_group_keys = cls._resolve_open_work_order_block_sets(
            open_orders=open_orders,
            part_shared_work_order_group_key_map=part_shared_work_order_group_key_map,
        )
        blocked_part_names = [
            cls._resolve_effective_part_name(part.part_name, part.part_no, part.id)
            for part in part_list
            if part.id is not None
            and (
                int(part.id) in open_part_ids
                or part_shared_work_order_group_key_map.get(int(part.id)) in blocked_shared_work_order_group_keys
            )
        ]
        if blocked_part_names:
            duplicated_parts = [part_name for part_name in dict.fromkeys(blocked_part_names) if part_name]
            raise ServiceException(message=f'以下零件已存在未关闭工单：{",".join(duplicated_parts)}')

        work_order_models: list[WorkOrderModel] = []
        generated_details: list[dict[str, Any]] = []
        skipped_details: list[dict[str, Any]] = []
        order_material_reservation_map: dict[str, list[dict[str, Any]]] = {}
        consumed_common_mold_ids: set[int] = set()
        process_operations_cache: dict[int, list] = {}

        sorted_parts = cls._sort_parts_for_generation(part_list, mold_map)
        date_prefix = datetime.now().strftime('%Y%m%d')
        current_seq = await WorkOrderDao.count_today_work_orders(db, date_prefix)
        generated_part_count = 0

        for part in sorted_parts:
            part_id = int(part.id) if part.id is not None else None
            mold_id = int(part.mold_id) if part.mold_id is not None else None
            effective_part_name = cls._resolve_effective_part_name(part.part_name, part.part_no, part_id)
            if not part.process_id:
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'reason': '未绑定工艺',
                    }
                )
                continue
            try:
                process_id = int(part.process_id)
            except (TypeError, ValueError):
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'reason': '工艺配置无效',
                    }
                )
                continue

            bom_summary = resolve_effective_bom_summary(
                part_id,
                mold_id,
                part_bom_summary_map,
                mold_bom_summary_map,
            )
            if not bom_summary:
                bom_summary = {'bom_version': None, 'bom_count': 0}
            if False and (not bom_summary or int(bom_summary.get('bom_count') or 0) <= 0):
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'reason': '未配置有效BOM',
                    }
                )
                continue

            mold = mold_map.get(mold_id) if mold_id is not None else None
            if not mold:
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'reason': '未关联有效模具',
                    }
                )
                continue
            process_operations = process_operations_cache.get(process_id)
            if process_operations is None:
                process_operations = await ProcessDao.get_process_operations(db, process_id)
                process_operations_cache[process_id] = process_operations
            if not process_operations:
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'reason': '工艺未配置工序',
                    }
                )
                continue

            remaining_quantity = max(int(part.quantity or 0) - int(part.completed_quantity or 0), 0)
            if remaining_quantity <= 0:
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'reason': '零件已完成',
                    }
                )
                continue
            nc_program_status, _ = cls._resolve_nc_program_status(part, process_operations)
            if nc_program_status == 'missing_program':
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'remainingQuantity': remaining_quantity,
                        'reason': '缺NC程序',
                    }
                )
                continue

            selected_boms = cls._select_boms_for_part(
                part_id,
                mold_id,
                part_bom_map,
                mold_bom_map,
                consumed_common_mold_ids=consumed_common_mold_ids,
            )
            selected_requirements = cls._select_requirements_for_part(part_id, part_requirement_map)
            selected_demands = cls._build_material_demands(
                selected_boms=selected_boms,
                selected_requirements=selected_requirements,
            )
            demand_source_summary = cls._build_demand_source_summary(selected_demands)
            shared_work_order_group_key = cls._resolve_shared_work_order_group_key(
                mold_id=mold_id,
                selected_requirements=selected_requirements,
            )
            shared_group_already_reserved = (
                bool(shared_work_order_group_key)
                and shared_work_order_group_key in shared_group_order_no_map
            )
            simulated_plan_quantity = cls._calculate_simulated_plan_quantity(
                remaining_quantity=remaining_quantity,
                selected_demands=selected_demands,
                bom_source_pool_map=available_bom_source_pool_map,
                requirement_source_pool_map=available_requirement_source_pool_map,
            )
            if simulated_plan_quantity <= 0:
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'remainingQuantity': remaining_quantity,
                        'reason': '指定料不足，当前无法生成',
                    }
                )
                continue

            total_process_hours = sum(float(operation.hours or 0) for operation in process_operations)
            total_reserve_hours = sum(float(operation.reserve_hours or 0) for operation in process_operations)
            total_plan_hours = total_process_hours + total_reserve_hours

            per_part_material_consumed: dict[int, Decimal] = {}
            per_part_reservation_entries: list[dict[str, Any]] = []
            if selected_demands:
                per_part_reservation_entries = cls._build_reservation_entries_by_plan(
                    selected_demands=selected_demands,
                    remaining_quantity=remaining_quantity,
                    plan_quantity=simulated_plan_quantity,
                    bom_source_pool_map=available_bom_source_pool_map,
                    requirement_source_pool_map=available_requirement_source_pool_map,
                )
                for reservation_entry in per_part_reservation_entries:
                    material_id = reservation_entry.get('material_id')
                    if material_id is None:
                        continue
                    consumed_quantity = Decimal(str(reservation_entry.get('reserved_quantity') or 0))
                    if consumed_quantity <= 0:
                        continue
                    normalized_material_id = int(material_id)
                    per_part_material_consumed[normalized_material_id] = (
                        per_part_material_consumed.get(normalized_material_id, Decimal('0')) + consumed_quantity
                    )
                if part_id is not None and part_id not in part_bom_map and mold_id is not None and selected_boms:
                    consumed_common_mold_ids.add(mold_id)

            generated_part_count += 1
            current_seq += 1
            order_no = f'WO{date_prefix}{str(current_seq).zfill(4)}'
            required_end_time = cls._resolve_required_end_time_for_generation(mold, project_map)
            if per_part_reservation_entries:
                order_material_reservation_map[order_no] = per_part_reservation_entries
            work_order_models.append(
                WorkOrderModel(
                    order_no=order_no,
                    project_no=mold.project_no,
                    mold_id=mold.id,
                    mold_no=mold.mold_no,
                    mold_name=mold.mold_name,
                    part_id=part.id,
                    part_no=part.part_no,
                    part_name=part.part_name,
                    process_id=process_id,
                    process_name=part.process_name,
                    plan_quantity=simulated_plan_quantity,
                    completed_quantity=0,
                    qualified_quantity=0,
                    unqualified_quantity=0,
                    status=0,
                    priority=mold.priority or 3,
                    plan_hours=total_plan_hours,
                    reserve_hours=total_reserve_hours,
                    required_end_time=required_end_time,
                    progress=0,
                    source_type='part_process',
                    schedule_status=0,
                    bom_version=demand_source_summary,
                    created_by=operator_id,
                    created_at=datetime.now(),
                )
            )
            generated_details.append(
                {
                    'partId': part_id,
                    'partNo': part.part_no,
                    'partName': part.part_name,
                    'remainingQuantity': remaining_quantity,
                    'planQuantity': simulated_plan_quantity,
                    'partial': simulated_plan_quantity < remaining_quantity,
                    'pendingQuantity': max(remaining_quantity - simulated_plan_quantity, 0),
                    'orderNo': order_no,
                    'consumedMaterials': [
                        {
                            'materialId': material_id,
                            'reservedQuantity': float(consumed_quantity),
                        }
                        for material_id, consumed_quantity in per_part_material_consumed.items()
                    ],
                }
            )

        if not work_order_models:
            reason_text = '、'.join(
                sorted({item.get('reason') for item in skipped_details if item.get('reason')})
            )
            if reason_text:
                raise ServiceException(message=f'没有生成任何工单：{reason_text}')
            raise ServiceException(message='没有生成任何工单，请检查零件工艺和指定料齐套情况')

        db_work_orders = await WorkOrderDao.batch_add_work_order_dao(db, work_order_models)
        reservation_models = cls._build_work_order_material_reservations(
            db_work_orders=db_work_orders,
            order_material_reservation_map=order_material_reservation_map,
            operator_id=operator_id,
        )
        if reservation_models:
            await WorkOrderMaterialReservationDao.batch_add(db, reservation_models)
            affected_bom_ids = {
                int(item.bom_id)
                for item in reservation_models
                if getattr(item, 'bom_id', None) is not None
            }
            if affected_bom_ids:
                await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                    db,
                    affected_bom_ids,
                    updated_by=operator_id,
                )
        generated_order_ids = [int(item.id) for item in db_work_orders if getattr(item, 'id', None) is not None]
        await db.commit()
        remote_sync_result = await WorkOrderDbBridgeService.sync_work_orders(generated_order_ids)
        partial_generated_part_count = sum(1 for item in generated_details if item.get('partial'))
        return {
            'generatedPartCount': generated_part_count,
            'generatedWorkOrderCount': len(work_order_models),
            'partialGeneratedPartCount': partial_generated_part_count,
            'skippedPartCount': len(skipped_details),
            'generatedDetails': generated_details,
            'skippedDetails': skipped_details,
            'remoteSync': remote_sync_result,
        }

    @classmethod
    async def _resolve_generate_part_ids(
        cls, db: AsyncSession, generate_model: GenerateWorkOrderModel
    ) -> list[int]:
        explicit_part_ids = cls._unique_int_list(generate_model.part_ids)
        if explicit_part_ids:
            return explicit_part_ids

        if not generate_model.targets:
            return []

        candidate_query = generate_model.candidate_query or WorkOrderCandidateQueryModel()
        candidate_list = await cls.get_work_order_candidate_list_services(db, candidate_query)
        selectable_candidates = [
            item for item in candidate_list if getattr(item, 'selectable', False) and getattr(item, 'part_id', None) is not None
        ]
        if not selectable_candidates:
            return []

        project_part_map: dict[str, list[int]] = {}
        mold_part_map: dict[int, list[int]] = {}
        selectable_part_ids: set[int] = set()
        for item in selectable_candidates:
            normalized_part_id = int(item.part_id)
            selectable_part_ids.add(normalized_part_id)

            project_no = (getattr(item, 'project_no', None) or '').strip()
            if project_no:
                project_part_map.setdefault(project_no, []).append(normalized_part_id)

            mold_id = getattr(item, 'mold_id', None)
            if mold_id is not None:
                mold_part_map.setdefault(int(mold_id), []).append(normalized_part_id)

        resolved_part_ids: list[int] = []
        seen_part_ids: set[int] = set()
        for target in generate_model.targets:
            target_type = getattr(target, 'target_type', None)
            if target_type == 'part':
                part_id = getattr(target, 'part_id', None)
                if part_id is None:
                    continue
                normalized_part_id = int(part_id)
                if normalized_part_id not in selectable_part_ids or normalized_part_id in seen_part_ids:
                    continue
                seen_part_ids.add(normalized_part_id)
                resolved_part_ids.append(normalized_part_id)
                continue

            if target_type == 'mold':
                mold_id = getattr(target, 'mold_id', None)
                if mold_id is None:
                    continue
                for part_id in mold_part_map.get(int(mold_id), []):
                    if part_id in seen_part_ids:
                        continue
                    seen_part_ids.add(part_id)
                    resolved_part_ids.append(part_id)
                continue

            if target_type == 'project':
                project_no = (getattr(target, 'project_no', None) or '').strip()
                if not project_no:
                    continue
                for part_id in project_part_map.get(project_no, []):
                    if part_id in seen_part_ids:
                        continue
                    seen_part_ids.add(part_id)
                    resolved_part_ids.append(part_id)

        return resolved_part_ids

    @staticmethod
    def _unique_int_list(values: list[int] | None) -> list[int]:
        if not values:
            return []

        result: list[int] = []
        seen: set[int] = set()
        for value in values:
            try:
                normalized_value = int(value)
            except (TypeError, ValueError):
                continue
            if normalized_value in seen:
                continue
            seen.add(normalized_value)
            result.append(normalized_value)
        return result

    @staticmethod
    def _collect_material_ids(*bom_groups: list) -> list[int]:
        material_ids: list[int] = []
        for bom_group in bom_groups:
            for bom in bom_group:
                if getattr(bom, 'material_id', None) is None:
                    continue
                material_ids.append(int(bom.material_id))
        return material_ids

    @staticmethod
    def _build_bom_maps_from_rows(part_boms: list, common_mold_boms: list) -> tuple[dict[int, list], dict[int, list]]:
        part_bom_map: dict[int, list] = {}
        for bom in part_boms:
            if getattr(bom, 'part_id', None) is None or getattr(bom, 'material_id', None) is None:
                continue
            part_bom_map.setdefault(int(bom.part_id), []).append(bom)

        mold_bom_map: dict[int, list] = {}
        for bom in common_mold_boms:
            if getattr(bom, 'mold_id', None) is None or getattr(bom, 'material_id', None) is None:
                continue
            mold_bom_map.setdefault(int(bom.mold_id), []).append(bom)
        return part_bom_map, mold_bom_map

    @classmethod
    async def _build_bom_source_pool_map(cls, db: AsyncSession, bom_rows: list) -> dict[int, list[dict[str, Any]]]:
        bom_ids = sorted({int(bom.id) for bom in bom_rows if getattr(bom, 'id', None) is not None})
        if not bom_ids:
            return {}

        reservation_subquery = (
            select(
                WorkOrderMaterialReservation.inbound_allocation_id.label('inbound_allocation_id'),
                func.coalesce(
                    func.sum(
                        func.greatest(
                            0,
                            func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
                            - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
                        )
                    ),
                    0,
                ).label('reserved_quantity'),
            )
            .where(
                WorkOrderMaterialReservation.inbound_allocation_id.is_not(None),
                WorkOrderMaterialReservation.is_deleted == 0,
                WorkOrderMaterialReservation.reservation_status == 0,
                WorkOrder.is_deleted == 0,
                func.coalesce(WorkOrder.status, -1) != 4,
            )
            .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
            .group_by(WorkOrderMaterialReservation.inbound_allocation_id)
            .subquery()
        )

        source_rows = (
            await db.execute(
                select(
                    InboundAllocation.id.label('inbound_allocation_id'),
                    InboundAllocation.bom_id.label('bom_id'),
                    InboundAllocation.inbound_detail_id.label('inbound_detail_id'),
                    InboundAllocation.source_type.label('allocation_source_type'),
                    InboundAllocation.ownership_mode_snapshot.label('ownership_mode_snapshot'),
                    InboundAllocation.target_requirement_type.label('target_requirement_type'),
                    InboundAllocation.target_requirement_id.label('target_requirement_id'),
                    InboundAllocation.material_requirement_id.label('material_requirement_id'),
                    InboundAllocation.batch_no.label('batch_no'),
                    InboundAllocation.material_id.label('material_id'),
                    InboundAllocation.material_no.label('material_no'),
                    InboundAllocation.material_name.label('material_name'),
                    InboundAllocation.allocated_quantity.label('allocated_quantity'),
                    InboundAllocation.mold_id.label('mold_id'),
                    InboundAllocation.mold_no.label('mold_no'),
                    InboundAllocation.part_id.label('part_id'),
                    InboundAllocation.part_name.label('part_name'),
                    func.coalesce(reservation_subquery.c.reserved_quantity, 0).label('reserved_quantity'),
                )
                .select_from(InboundAllocation)
                .outerjoin(
                    reservation_subquery,
                    reservation_subquery.c.inbound_allocation_id == InboundAllocation.id,
                )
                .where(
                    InboundAllocation.bom_id.in_(bom_ids),
                    func.coalesce(InboundAllocation.status, 0) == 0,
                )
                .order_by(InboundAllocation.created_at.asc().nullslast(), InboundAllocation.id.asc())
            )
        ).mappings().all()

        result: dict[int, list[dict[str, Any]]] = {bom_id: [] for bom_id in bom_ids}
        for row in source_rows:
            bom_id = row.get('bom_id')
            allocation_id = row.get('inbound_allocation_id')
            if bom_id is None or allocation_id is None:
                continue
            available_quantity = max(
                Decimal('0'),
                Decimal(str(row.get('allocated_quantity') or 0)) - Decimal(str(row.get('reserved_quantity') or 0)),
            )
            if available_quantity <= 0:
                continue
            result.setdefault(int(bom_id), []).append(
                {
                    'inbound_allocation_id': int(allocation_id),
                    'bom_id': int(bom_id),
                    'inbound_detail_id': row.get('inbound_detail_id'),
                    'allocation_source_type': row.get('allocation_source_type'),
                    'ownership_mode_snapshot': row.get('ownership_mode_snapshot'),
                    'target_requirement_type': row.get('target_requirement_type'),
                    'target_requirement_id': row.get('target_requirement_id'),
                    'material_requirement_id': row.get('material_requirement_id'),
                    'batch_no': row.get('batch_no'),
                    'material_id': int(row.get('material_id')) if row.get('material_id') is not None else None,
                    'material_no': row.get('material_no'),
                    'material_name': row.get('material_name'),
                    'mold_id': row.get('mold_id'),
                    'mold_no': row.get('mold_no'),
                    'part_id': row.get('part_id'),
                    'part_name': row.get('part_name'),
                    'available_quantity': available_quantity,
                }
            )
        return result

    @classmethod
    async def _list_material_requirements_by_part_ids(
        cls, db: AsyncSession, part_ids: list[int]
    ) -> list[MaterialRequirement]:
        normalized_part_ids = cls._unique_int_list(part_ids)
        if not normalized_part_ids:
            return []
        result = await db.execute(
            select(MaterialRequirement)
            .where(
                MaterialRequirement.part_id.in_(normalized_part_ids),
                MaterialRequirement.is_deleted == 0,
            )
            .order_by(MaterialRequirement.part_id.asc(), MaterialRequirement.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def _list_material_requirements_for_work_order_context(
        cls, db: AsyncSession, part_ids: list[int], mold_ids: list[int]
    ) -> list[MaterialRequirement]:
        normalized_part_ids = cls._unique_int_list(part_ids)
        normalized_mold_ids = cls._unique_int_list(mold_ids)
        if not normalized_part_ids and not normalized_mold_ids:
            return []

        conditions = []
        if normalized_part_ids:
            conditions.append(MaterialRequirement.part_id.in_(normalized_part_ids))
        if normalized_mold_ids:
            conditions.append(
                and_(
                    MaterialRequirement.mold_id.in_(normalized_mold_ids),
                    MaterialRequirement.scope_type == 'shared_group',
                )
            )

        query_condition = conditions[0] if len(conditions) == 1 else or_(*conditions)
        result = await db.execute(
            select(MaterialRequirement)
            .where(
                query_condition,
                MaterialRequirement.is_deleted == 0,
            )
            .order_by(
                MaterialRequirement.mold_id.asc(),
                MaterialRequirement.part_id.asc().nullslast(),
                MaterialRequirement.id.asc(),
            )
        )
        return list(result.scalars().all())

    @staticmethod
    def _build_requirement_map_from_rows(requirement_rows: list[MaterialRequirement]) -> dict[int, list[MaterialRequirement]]:
        result: dict[int, list[MaterialRequirement]] = {}
        shared_group_rows: dict[str, list[MaterialRequirement]] = {}

        for row in requirement_rows:
            part_id = getattr(row, 'part_id', None)
            material_id = getattr(row, 'material_id', None)
            if part_id is None or material_id is None:
                continue
            scope_type = str(getattr(row, 'scope_type', None) or '').strip()
            if scope_type == 'shared_group':
                group_code = str(getattr(row, 'shared_group_code', None) or '').strip() or str(
                    getattr(row, 'board_part_code', None) or ''
                ).strip()
                mold_id = getattr(row, 'mold_id', None)
                if mold_id is None or not group_code:
                    result.setdefault(int(part_id), []).append(row)
                    continue
                shared_group_rows.setdefault(f'{int(mold_id)}|{group_code}', []).append(row)
                continue
            result.setdefault(int(part_id), []).append(row)

        for rows in shared_group_rows.values():
            effective_rows = [
                row for row in rows if Decimal(str(getattr(row, 'quantity', 0) or 0)) > 0
            ] or rows
            deduped_effective_rows: list[MaterialRequirement] = []
            seen_requirement_ids: set[int] = set()
            for row in effective_rows:
                requirement_id = getattr(row, 'id', None)
                if requirement_id is not None and int(requirement_id) in seen_requirement_ids:
                    continue
                if requirement_id is not None:
                    seen_requirement_ids.add(int(requirement_id))
                deduped_effective_rows.append(row)

            part_ids_in_group = {
                int(getattr(row, 'part_id'))
                for row in rows
                if getattr(row, 'part_id', None) is not None
            }
            for part_id in part_ids_in_group:
                bucket = result.setdefault(int(part_id), [])
                existing_ids = {
                    int(getattr(item, 'id'))
                    for item in bucket
                    if getattr(item, 'id', None) is not None
                }
                for requirement in deduped_effective_rows:
                    requirement_id = getattr(requirement, 'id', None)
                    if requirement_id is not None and int(requirement_id) in existing_ids:
                        continue
                    bucket.append(requirement)
                    if requirement_id is not None:
                        existing_ids.add(int(requirement_id))
        return result

    @classmethod
    async def _append_shared_group_display_candidate_rows(
        cls,
        *,
        db: AsyncSession,
        candidate_rows: list[dict[str, Any]],
        part_requirements: list[MaterialRequirement],
        part_mold_map: dict[int, int | None],
    ) -> list[dict[str, Any]]:
        if not candidate_rows or not part_requirements:
            return candidate_rows

        existing_part_ids = {
            int(item.get('partId'))
            for item in candidate_rows
            if item.get('partId') is not None
        }
        candidate_mold_ids = {
            int(item.get('moldId'))
            for item in candidate_rows
            if item.get('moldId') is not None
        }
        if not existing_part_ids or not candidate_mold_ids:
            return candidate_rows

        shared_rows_by_group: dict[str, list[MaterialRequirement]] = {}
        touched_group_keys: set[str] = set()
        for row in part_requirements:
            if str(getattr(row, 'scope_type', None) or '').strip() != 'shared_group':
                continue
            mold_id = getattr(row, 'mold_id', None)
            if mold_id is None or int(mold_id) not in candidate_mold_ids:
                continue
            group_code = (
                str(getattr(row, 'shared_group_code', None) or '').strip()
                or str(getattr(row, 'board_part_code', None) or '').strip()
            )
            if not group_code:
                continue
            group_key = f'{int(mold_id)}|{group_code}'
            shared_rows_by_group.setdefault(group_key, []).append(row)
            part_id = getattr(row, 'part_id', None)
            if part_id is not None and int(part_id) in existing_part_ids:
                touched_group_keys.add(group_key)

        missing_part_ids = {
            int(getattr(row, 'part_id'))
            for group_key in touched_group_keys
            for row in shared_rows_by_group.get(group_key, [])
            if getattr(row, 'part_id', None) is not None and int(getattr(row, 'part_id')) not in existing_part_ids
        }
        if not missing_part_ids:
            return candidate_rows

        parts = await PartDao.get_part_list_by_ids(db, list(missing_part_ids))
        if not parts:
            return candidate_rows

        mold_ids = {
            int(getattr(part, 'mold_id'))
            for part in parts
            if getattr(part, 'mold_id', None) is not None
        }
        mold_map = {
            int(mold.id): mold
            for mold in await MoldDao.get_mold_list_by_ids(db, list(mold_ids))
            if getattr(mold, 'id', None) is not None
        }

        appended_rows: list[dict[str, Any]] = []
        for part in parts:
            part_id = getattr(part, 'id', None)
            mold_id = getattr(part, 'mold_id', None)
            if part_id is None or mold_id is None:
                continue
            mold = mold_map.get(int(mold_id))
            appended_rows.append({
                'projectNo': getattr(mold, 'project_no', None) if mold else None,
                'partId': int(part_id),
                'partNo': getattr(part, 'part_no', None),
                'partName': getattr(part, 'part_name', None),
                'partQuantity': getattr(part, 'quantity', None),
                'completedQuantity': 0,
                'remainingQuantity': 0,
                'workOrderCount': 0,
                'processId': getattr(part, 'process_id', None),
                'processName': getattr(part, 'process_name', None),
                'moldId': int(mold_id),
                'moldNo': getattr(mold, 'mold_no', None) if mold else None,
                'moldName': getattr(mold, 'mold_name', None) if mold else None,
                'moldPriority': getattr(mold, 'priority', None) if mold else None,
                'materialComplete': getattr(mold, 'material_complete', None) if mold else None,
                'materialCompleteDate': getattr(mold, 'material_complete_date', None) if mold else None,
                'plannedEndTime': getattr(mold, 'planned_end_time', None) if mold else None,
                'operationCount': 0,
                'bomVersion': '',
                'bomCount': 0,
                'shortageItemCount': 0,
                'totalShortageQuantity': 0,
                'bomScope': 'material_demand',
                'bomScopeLabel': '物料需求',
                'inTransitQuantity': 0,
                'latestExpectedDate': None,
                'ncProgramStatus': getattr(part, 'nc_program_status', None),
                'ncProgramStatusLabel': getattr(part, 'nc_program_status_label', None),
                'ncProgramVerifiedAt': getattr(part, 'nc_program_verified_at', None),
                'ncProgramCheckMessage': getattr(part, 'nc_program_check_message', None),
                'selectable': False,
                'blockCode': 'shared_group_display_only',
                'blockReason': '',
                'simulatedPlanQuantity': 0,
                'simulatedSelectable': False,
                'simulatedBlockReason': '',
            })
            existing_part_ids.add(int(part_id))
            part_mold_map[int(part_id)] = int(mold_id)

        return [*candidate_rows, *appended_rows]

    @staticmethod
    def _build_part_mold_map_from_requirement_rows(
        requirement_rows: list[MaterialRequirement],
    ) -> dict[int, int | None]:
        result: dict[int, int | None] = {}
        for row in requirement_rows:
            part_id = getattr(row, 'part_id', None)
            if part_id is None:
                continue
            mold_id = getattr(row, 'mold_id', None)
            result[int(part_id)] = int(mold_id) if mold_id is not None else None
        return result

    @classmethod
    def _build_part_shared_work_order_group_key_map(
        cls,
        *,
        part_requirement_map: dict[int, list[MaterialRequirement]],
        part_mold_map: dict[int, int | None],
    ) -> dict[int, str]:
        result: dict[int, str] = {}
        for part_id, mold_id in part_mold_map.items():
            shared_work_order_group_key = cls._resolve_shared_work_order_group_key(
                mold_id=mold_id,
                selected_requirements=cls._select_requirements_for_part(part_id, part_requirement_map),
            )
            if shared_work_order_group_key:
                result[int(part_id)] = shared_work_order_group_key
        return result

    @staticmethod
    def _build_part_shared_group_display_map(
        requirement_rows: list[MaterialRequirement],
    ) -> dict[int, dict[str, Any]]:
        group_rows: dict[str, list[MaterialRequirement]] = {}
        for row in requirement_rows:
            if str(getattr(row, 'scope_type', None) or '').strip() != 'shared_group':
                continue
            mold_id = getattr(row, 'mold_id', None)
            if mold_id is None:
                continue
            group_code = (
                str(getattr(row, 'shared_group_code', None) or '').strip()
                or str(getattr(row, 'board_part_code', None) or '').strip()
            )
            if not group_code:
                continue
            group_rows.setdefault(f'{int(mold_id)}|{group_code}', []).append(row)

        result: dict[int, dict[str, Any]] = {}
        for group_key, rows in group_rows.items():
            master_row = next(
                (
                    row
                    for row in rows
                    if Decimal(str(getattr(row, 'quantity', 0) or 0)) > 0
                ),
                rows[0] if rows else None,
            )
            if master_row is None:
                continue
            master_part_id = getattr(master_row, 'part_id', None)
            for row in rows:
                part_id = getattr(row, 'part_id', None)
                if part_id is None:
                    continue
                result[int(part_id)] = {
                    'shared_group_key': group_key,
                    'shared_group_code': (
                        str(getattr(row, 'shared_group_code', None) or '').strip()
                        or str(getattr(master_row, 'shared_group_code', None) or '').strip()
                        or str(getattr(master_row, 'board_part_code', None) or '').strip()
                    ),
                    'shared_group_role': 'master' if master_part_id is not None and int(part_id) == int(master_part_id) else 'follower',
                    'shared_board_part_id': int(master_part_id) if master_part_id is not None else None,
                    'shared_board_part_code': getattr(master_row, 'board_part_code', None),
                    'shared_board_part_name': getattr(master_row, 'board_part_name', None),
                }
        return result

    @classmethod
    def _resolve_open_work_order_block_sets(
        cls,
        *,
        open_orders: list[WorkOrder],
        part_shared_work_order_group_key_map: dict[int, str],
        ignored_shared_group_keys: set[str] | None = None,
    ) -> tuple[set[int], set[str]]:
        open_part_ids: set[int] = set()
        blocked_shared_work_order_group_keys: set[str] = set()
        ignored_shared_group_keys = {str(item) for item in (ignored_shared_group_keys or set()) if str(item).strip()}
        ignored_order_nos: set[str] = set()
        for work_order in open_orders:
            normalized_order_no = str(getattr(work_order, 'order_no', '') or '').strip()
            if normalized_order_no and cls._is_ignored_open_work_order(work_order):
                ignored_order_nos.add(normalized_order_no)
        for work_order in open_orders:
            normalized_order_no = str(getattr(work_order, 'order_no', '') or '').strip()
            if normalized_order_no and normalized_order_no in ignored_order_nos:
                continue
            if cls._is_ignored_open_work_order(work_order):
                continue
            part_id = getattr(work_order, 'part_id', None)
            if part_id is None:
                continue
            normalized_part_id = int(part_id)
            shared_work_order_group_key = part_shared_work_order_group_key_map.get(normalized_part_id)
            if shared_work_order_group_key and shared_work_order_group_key in ignored_shared_group_keys:
                continue
            open_part_ids.add(normalized_part_id)
            if shared_work_order_group_key:
                blocked_shared_work_order_group_keys.add(shared_work_order_group_key)
        return open_part_ids, blocked_shared_work_order_group_keys

    @classmethod
    async def _build_requirement_source_pool_map(
        cls, db: AsyncSession, requirement_rows: list[MaterialRequirement]
    ) -> dict[int, list[dict[str, Any]]]:
        requirement_ids = sorted(
            {int(row.id) for row in requirement_rows if getattr(row, 'id', None) is not None}
        )
        if not requirement_ids:
            return {}

        reservation_subquery = (
            select(
                WorkOrderMaterialReservation.inbound_allocation_id.label('inbound_allocation_id'),
                func.coalesce(
                    func.sum(
                        func.greatest(
                            0,
                            func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
                            - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
                        )
                    ),
                    0,
                ).label('reserved_quantity'),
            )
            .where(
                WorkOrderMaterialReservation.inbound_allocation_id.is_not(None),
                WorkOrderMaterialReservation.is_deleted == 0,
                WorkOrderMaterialReservation.reservation_status == 0,
                WorkOrder.is_deleted == 0,
                func.coalesce(WorkOrder.status, -1) != 4,
            )
            .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
            .group_by(WorkOrderMaterialReservation.inbound_allocation_id)
            .subquery()
        )

        source_rows = (
            await db.execute(
                select(
                    InboundAllocation.id.label('inbound_allocation_id'),
                    InboundAllocation.bom_id.label('bom_id'),
                    InboundAllocation.inbound_detail_id.label('inbound_detail_id'),
                    InboundAllocation.source_type.label('allocation_source_type'),
                    InboundAllocation.ownership_mode_snapshot.label('ownership_mode_snapshot'),
                    InboundAllocation.target_requirement_type.label('target_requirement_type'),
                    InboundAllocation.target_requirement_id.label('target_requirement_id'),
                    InboundAllocation.material_requirement_id.label('material_requirement_id'),
                    InboundAllocation.batch_no.label('batch_no'),
                    InboundAllocation.material_id.label('material_id'),
                    InboundAllocation.material_no.label('material_no'),
                    InboundAllocation.material_name.label('material_name'),
                    InboundAllocation.allocated_quantity.label('allocated_quantity'),
                    InboundAllocation.mold_id.label('mold_id'),
                    InboundAllocation.mold_no.label('mold_no'),
                    InboundAllocation.part_id.label('part_id'),
                    InboundAllocation.part_name.label('part_name'),
                    func.coalesce(reservation_subquery.c.reserved_quantity, 0).label('reserved_quantity'),
                )
                .select_from(InboundAllocation)
                .outerjoin(
                    reservation_subquery,
                    reservation_subquery.c.inbound_allocation_id == InboundAllocation.id,
                )
                .where(
                    InboundAllocation.material_requirement_id.in_(requirement_ids),
                    func.coalesce(InboundAllocation.status, 0) == 0,
                )
                .order_by(InboundAllocation.created_at.asc().nullslast(), InboundAllocation.id.asc())
            )
        ).mappings().all()

        result: dict[int, list[dict[str, Any]]] = {requirement_id: [] for requirement_id in requirement_ids}
        for row in source_rows:
            requirement_id = row.get('material_requirement_id')
            allocation_id = row.get('inbound_allocation_id')
            if requirement_id is None or allocation_id is None:
                continue
            available_quantity = max(
                Decimal('0'),
                Decimal(str(row.get('allocated_quantity') or 0)) - Decimal(str(row.get('reserved_quantity') or 0)),
            )
            if available_quantity <= 0:
                continue
            result.setdefault(int(requirement_id), []).append(
                {
                    'inbound_allocation_id': int(allocation_id),
                    'bom_id': int(row.get('bom_id')) if row.get('bom_id') is not None else None,
                    'inbound_detail_id': row.get('inbound_detail_id'),
                    'allocation_source_type': row.get('allocation_source_type'),
                    'ownership_mode_snapshot': row.get('ownership_mode_snapshot'),
                    'target_requirement_type': row.get('target_requirement_type'),
                    'target_requirement_id': row.get('target_requirement_id'),
                    'material_requirement_id': int(requirement_id),
                    'batch_no': row.get('batch_no'),
                    'material_id': int(row.get('material_id')) if row.get('material_id') is not None else None,
                    'material_no': row.get('material_no'),
                    'material_name': row.get('material_name'),
                    'mold_id': row.get('mold_id'),
                    'mold_no': row.get('mold_no'),
                    'part_id': row.get('part_id'),
                    'part_name': row.get('part_name'),
                    'available_quantity': available_quantity,
                }
            )

        requirement_map = {
            int(row.id): row
            for row in requirement_rows
            if getattr(row, 'id', None) is not None
        }
        fallback_requirements = [
            requirement
            for requirement in requirement_map.values()
            if getattr(requirement, 'material_id', None) is not None
        ]
        if not fallback_requirements:
            return result

        fallback_requirement_ids = [int(row.id) for row in fallback_requirements if getattr(row, 'id', None) is not None]
        fallback_material_ids = sorted(
            {int(row.material_id) for row in fallback_requirements if getattr(row, 'material_id', None) is not None}
        )
        fallback_reservation_subquery = (
            select(
                WorkOrderMaterialReservation.material_requirement_id.label('material_requirement_id'),
                func.coalesce(
                    func.sum(
                        func.greatest(
                            0,
                            func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
                            - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
                        )
                    ),
                    0,
                ).label('reserved_quantity'),
            )
            .where(
                WorkOrderMaterialReservation.material_requirement_id.in_(fallback_requirement_ids),
                WorkOrderMaterialReservation.inbound_allocation_id.is_(None),
                WorkOrderMaterialReservation.is_deleted == 0,
                WorkOrderMaterialReservation.reservation_status == 0,
                WorkOrder.is_deleted == 0,
                func.coalesce(WorkOrder.status, -1) != 4,
            )
            .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
            .group_by(WorkOrderMaterialReservation.material_requirement_id)
            .subquery()
        )
        material_rows = (
            await db.execute(
                select(
                    Material.id.label('material_id'),
                    Material.material_no.label('material_no'),
                    Material.material_name.label('material_name'),
                    Material.stock_quantity.label('stock_quantity'),
                    Material.ownership_mode.label('ownership_mode'),
                )
                .where(Material.id.in_(fallback_material_ids), Material.is_deleted == 0)
            )
        ).mappings().all()
        material_map = {
            int(row.get('material_id')): row
            for row in material_rows
            if row.get('material_id') is not None
        }
        fallback_reserved_rows = (
            await db.execute(
                select(
                    fallback_reservation_subquery.c.material_requirement_id,
                    fallback_reservation_subquery.c.reserved_quantity,
                )
            )
        ).mappings().all()
        fallback_reserved_map = {
            int(row.get('material_requirement_id')): Decimal(str(row.get('reserved_quantity') or 0))
            for row in fallback_reserved_rows
            if row.get('material_requirement_id') is not None
        }
        allocation_total_map: dict[int, Decimal] = {}
        for row in source_rows:
            requirement_id = row.get('material_requirement_id')
            if requirement_id is None:
                continue
            allocation_total_map[int(requirement_id)] = allocation_total_map.get(int(requirement_id), Decimal('0')) + Decimal(
                str(row.get('allocated_quantity') or 0)
            )

        for requirement in fallback_requirements:
            requirement_id = int(requirement.id)
            material_id = int(requirement.material_id)
            material_row = material_map.get(material_id)
            if not material_row:
                continue
            stock_quantity = Decimal(str(material_row.get('stock_quantity') or 0))
            reserved_quantity = fallback_reserved_map.get(requirement_id, Decimal('0'))
            allocation_total_quantity = allocation_total_map.get(requirement_id, Decimal('0'))
            # material.stock_quantity is the warehouse final balance.
            # Inbound allocation/manual adjustment will already be reflected here,
            # so subtracting allocated_quantity again would double-count the same stock.
            available_quantity = max(Decimal('0'), stock_quantity - reserved_quantity)
            if available_quantity <= 0:
                continue
            result.setdefault(requirement_id, []).append(
                {
                    'inbound_allocation_id': None,
                    'bom_id': None,
                    'inbound_detail_id': None,
                    'allocation_source_type': 'material_stock',
                    'ownership_mode_snapshot': material_row.get('ownership_mode'),
                    'target_requirement_type': 'steel_requirement',
                    'target_requirement_id': requirement_id,
                    'material_requirement_id': requirement_id,
                    'batch_no': None,
                    'material_id': material_id,
                    'material_no': material_row.get('material_no'),
                    'material_name': material_row.get('material_name'),
                    'mold_id': getattr(requirement, 'mold_id', None),
                    'mold_no': None,
                    'part_id': getattr(requirement, 'part_id', None),
                    'part_name': getattr(requirement, 'board_part_name', None),
                    'available_quantity': available_quantity,
                    'allocation_total_quantity': allocation_total_quantity,
                }
            )
        return result

    @staticmethod
    def _select_requirements_for_part(
        part_id: int | None, part_requirement_map: dict[int, list[MaterialRequirement]]
    ) -> list[MaterialRequirement]:
        if part_id is None:
            return []
        return part_requirement_map.get(part_id, [])

    @staticmethod
    def _build_work_order_reservation_map_key(
        *, order_no: str | None, part_id: int | None
    ) -> tuple[str, int] | str | None:
        normalized_order_no = str(order_no or '').strip()
        if not normalized_order_no:
            return None
        if part_id is None:
            return normalized_order_no
        return normalized_order_no, int(part_id)

    @staticmethod
    def _resolve_shared_work_order_group_key(
        *, mold_id: int | None, selected_requirements: list[MaterialRequirement]
    ) -> str | None:
        if mold_id is None or not selected_requirements:
            return None
        group_identifiers: list[str] = []
        seen_identifiers: set[str] = set()
        for requirement in selected_requirements:
            if str(getattr(requirement, 'scope_type', None) or '').strip() != 'shared_group':
                continue
            identifier = (
                str(getattr(requirement, 'shared_group_code', None) or '').strip()
                or str(getattr(requirement, 'board_part_code', None) or '').strip()
            )
            requirement_id = getattr(requirement, 'id', None)
            if not identifier and requirement_id is not None:
                identifier = f'requirement-{int(requirement_id)}'
            if not identifier or identifier in seen_identifiers:
                continue
            seen_identifiers.add(identifier)
            group_identifiers.append(identifier)
        if not group_identifiers:
            return None
        return f'{int(mold_id)}|{"|".join(sorted(group_identifiers))}'

    @staticmethod
    def _build_material_demands(*, selected_boms: list, selected_requirements: list[MaterialRequirement]) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for bom in selected_boms:
            source_id = getattr(bom, 'id', None)
            material_id = getattr(bom, 'material_id', None)
            if source_id is None or material_id is None:
                continue
            result.append(
                {
                    'source_type': 'bom',
                    'source_id': int(source_id),
                    'source_no': getattr(bom, 'bom_no', None),
                    'material_id': int(material_id),
                    'material_name': getattr(bom, 'material_name', None),
                    'required_quantity': Decimal(str(getattr(bom, 'quantity', 0) or 0)),
                }
            )
        for requirement in selected_requirements:
            source_id = getattr(requirement, 'id', None)
            material_id = getattr(requirement, 'material_id', None)
            if source_id is None or material_id is None:
                continue
            result.append(
                {
                    'source_type': 'material_requirement',
                    'source_id': int(source_id),
                    'source_no': getattr(requirement, 'material_no', None) or getattr(requirement, 'board_part_code', None),
                    'scope_type': getattr(requirement, 'scope_type', None),
                    'material_id': int(material_id),
                    'material_name': getattr(requirement, 'material_name', None),
                    'required_quantity': Decimal(str(getattr(requirement, 'quantity', 0) or 0)),
                }
            )
        return result

    @classmethod
    def _summarize_material_demand_status(
        cls,
        *,
        selected_demands: list[dict[str, Any]],
        bom_source_pool_map: dict[int, list[dict[str, Any]]],
        requirement_source_pool_map: dict[int, list[dict[str, Any]]],
    ) -> tuple[int, int, Decimal]:
        demand_count = len(selected_demands)
        shortage_item_count = 0
        total_shortage_quantity = Decimal('0')
        for demand in selected_demands:
            required_quantity = Decimal(str(demand.get('required_quantity') or 0))
            if required_quantity <= 0:
                continue
            available_quantity = cls._get_available_quantity_for_demand(
                demand=demand,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            shortage_quantity = max(Decimal('0'), required_quantity - available_quantity)
            if shortage_quantity > 0:
                shortage_item_count += 1
                total_shortage_quantity += shortage_quantity
        return demand_count, shortage_item_count, total_shortage_quantity

    @staticmethod
    def _build_demand_source_summary(selected_demands: list[dict[str, Any]]) -> str:
        demand_types: list[str] = []
        has_standard_demand = any(str(item.get('source_type') or '') == 'bom' for item in selected_demands)
        if has_standard_demand:
            demand_types.append('标准需求')

        requirement_scope_types = {
            str(item.get('scope_type') or '').strip()
            for item in selected_demands
            if str(item.get('source_type') or '') == 'material_requirement'
        }
        if 'shared_group' in requirement_scope_types:
            demand_types.append('共料板')
        if requirement_scope_types - {'', 'shared_group'}:
            demand_types.append('独占料')

        if not demand_types:
            return '无需求'
        return ', '.join(demand_types)

    @staticmethod
    def _resolve_demand_source_pool(
        *,
        demand: dict[str, Any],
        bom_source_pool_map: dict[int, list[dict[str, Any]]],
        requirement_source_pool_map: dict[int, list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        source_type = str(demand.get('source_type') or '')
        source_id = demand.get('source_id')
        if source_id is None:
            return []
        if source_type == 'material_requirement':
            return requirement_source_pool_map.get(int(source_id), [])
        return bom_source_pool_map.get(int(source_id), [])

    @classmethod
    def _get_available_quantity_for_demand(
        cls,
        *,
        demand: dict[str, Any],
        bom_source_pool_map: dict[int, list[dict[str, Any]]],
        requirement_source_pool_map: dict[int, list[dict[str, Any]]],
    ) -> Decimal:
        return sum(
            (
                Decimal(str(item.get('available_quantity') or 0))
                for item in cls._resolve_demand_source_pool(
                    demand=demand,
                    bom_source_pool_map=bom_source_pool_map,
                    requirement_source_pool_map=requirement_source_pool_map,
                )
            ),
            Decimal('0'),
        )

    @classmethod
    def _resolve_nc_program_status(cls, part: Any, process_operations: list | None) -> tuple[str, str]:
        snapshot_status = str(
            cls._read_attr(part, 'nc_program_status', 'ncProgramStatus') or ''
        ).strip()
        snapshot_label = str(
            cls._read_attr(part, 'nc_program_status_label', 'ncProgramStatusLabel') or ''
        ).strip()
        if snapshot_status:
            return snapshot_status, snapshot_label or {
                'unknown': '待校验',
                'ready': '齐全',
                'missing_program': '缺失',
                'not_required': '不涉及',
                'verifying': '校验中',
                'verify_failed': '校验失败',
            }.get(snapshot_status, '--')

        current_status = str(cls._read_attr(part, 'status') or '').strip()
        if current_status == 'missing_program':
            return 'missing_program', '缺失'
        if not process_operations:
            return 'unknown', '待校验'
        should_check_program_sheet = any(
            int(getattr(item, 'requires_program_sheet', 0) or 0) == 1
            and (getattr(item, 'program_sheet_type', None) or '') == 'nc_program'
            and (getattr(item, 'program_check_mode', None) or 'by_requirement') == 'by_requirement'
            for item in process_operations
        )
        if not should_check_program_sheet:
            return 'not_required', '不涉及'
        return 'unknown', '待校验'

    @classmethod
    def _resolve_part_remaining_quantity(cls, part: Any, work_order_count: int = 0) -> int:
        part_quantity = int(cls._read_attr(part, 'quantity', 'partQuantity') or 0)
        completed_quantity = int(cls._read_attr(part, 'completed_quantity', 'completedQuantity') or 0)
        if work_order_count <= 0:
            return max(part_quantity, 0)
        return max(part_quantity - completed_quantity, 0)

    @staticmethod
    def _select_boms_for_part(
        part_id: int | None,
        mold_id: int | None,
        part_bom_map: dict[int, list],
        mold_bom_map: dict[int, list],
        consumed_common_mold_ids: set[int] | None = None,
    ) -> list:
        selected_boms = part_bom_map.get(part_id, []) if part_id is not None else []
        if selected_boms:
            return selected_boms
        if mold_id is None:
            return []
        if consumed_common_mold_ids is not None and mold_id in consumed_common_mold_ids:
            return []
        return mold_bom_map.get(mold_id, [])

    @classmethod
    def _calculate_simulated_plan_quantity(
        cls,
        *,
        remaining_quantity: int,
        selected_demands: list[dict[str, Any]],
        bom_source_pool_map: dict[int, list[dict[str, Any]]],
        requirement_source_pool_map: dict[int, list[dict[str, Any]]],
    ) -> int:
        if remaining_quantity <= 0:
            return 0
        if not selected_demands:
            return remaining_quantity

        max_quantity = remaining_quantity
        remaining_decimal = Decimal(str(remaining_quantity))
        has_effective_demand = False
        for demand in selected_demands:
            required_quantity = Decimal(str(demand.get('required_quantity') or 0))
            if required_quantity <= 0:
                continue
            has_effective_demand = True
            available_quantity = cls._get_available_quantity_for_demand(
                demand=demand,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            generatable = (available_quantity * remaining_decimal / required_quantity).to_integral_value(
                rounding=ROUND_FLOOR
            )
            max_quantity = min(max_quantity, int(generatable))
            if max_quantity <= 0:
                return 0
        if not has_effective_demand:
            return remaining_quantity
        return max_quantity if max_quantity > 0 else 0

    @classmethod
    def _build_reservation_entries_by_plan(
        cls,
        *,
        selected_demands: list[dict[str, Any]],
        remaining_quantity: int,
        plan_quantity: int,
        bom_source_pool_map: dict[int, list[dict[str, Any]]],
        requirement_source_pool_map: dict[int, list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        if remaining_quantity <= 0 or plan_quantity <= 0:
            return []
        remaining_decimal = Decimal(str(remaining_quantity))
        plan_decimal = Decimal(str(plan_quantity))

        result: list[dict[str, Any]] = []
        for demand in selected_demands:
            required_quantity = Decimal(str(demand.get('required_quantity') or 0))
            if required_quantity <= 0:
                continue
            is_shared_group_demand = str(demand.get('scope_type') or '').strip() == 'shared_group'
            consume_quantity = (required_quantity * plan_decimal / remaining_decimal).quantize(
                Decimal('0.001'),
                rounding=ROUND_HALF_UP,
            )
            if consume_quantity <= 0:
                continue
            bom_id = int(demand.get('source_id') or 0)
            source_rows = cls._resolve_demand_source_pool(
                demand=demand,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            if not source_rows:
                raise ServiceException(message=f'{cls._format_demand_source_label(demand)}未找到可预占的入库分配')
                raise ServiceException(message=f'BOM[{getattr(bom, "bom_no", bom_id)}]未找到可预占的指定料来源')

            remaining_consume_quantity = consume_quantity
            for source_row in source_rows:
                source_available_quantity = Decimal(str(source_row.get('available_quantity') or 0))
                if source_available_quantity <= 0:
                    continue
                reserved_quantity = min(source_available_quantity, remaining_consume_quantity)
                if reserved_quantity <= 0:
                    continue
                if not is_shared_group_demand:
                    source_row['available_quantity'] = source_available_quantity - reserved_quantity
                result.append(
                    {
                        **source_row,
                        'reserved_quantity': reserved_quantity,
                        'bom_id': source_row.get('bom_id'),
                    }
                )
                remaining_consume_quantity -= reserved_quantity
                if remaining_consume_quantity <= Decimal('0.000'):
                    break

            if remaining_consume_quantity > Decimal('0.000'):
                raise ServiceException(message=f'{cls._format_demand_source_label(demand)}库存不足，仍缺 {remaining_consume_quantity:g}')
                raise ServiceException(
                    message=f'BOM[{getattr(bom, "bom_no", bom_id)}]指定料不足，仍缺{remaining_consume_quantity:g}'
                )
        return result

    @staticmethod
    def _sort_parts_for_generation(part_list: list, mold_map: dict[int, Any]) -> list:
        def sort_key(part):
            mold_id = int(part.mold_id) if getattr(part, 'mold_id', None) is not None else None
            mold = mold_map.get(mold_id) if mold_id is not None else None
            priority = int(getattr(mold, 'priority', 0) or 0)
            planned_end_time = getattr(mold, 'planned_end_time', None)
            part_no = getattr(part, 'part_no', None) or ''
            part_id = int(getattr(part, 'id', 0) or 0)
            return (-priority, planned_end_time or datetime.max, part_no, part_id)

        return sorted(part_list, key=sort_key)

    @classmethod
    def _build_work_order_material_reservations(
        cls,
        *,
        db_work_orders: list[WorkOrder],
        order_material_reservation_map: dict[tuple[str, int] | str, list[dict[str, Any]]],
        operator_id: int | None = None,
    ) -> list[WorkOrderMaterialReservationModel]:
        if not db_work_orders or not order_material_reservation_map:
            return []

        reservation_models: list[WorkOrderMaterialReservationModel] = []
        for work_order in db_work_orders:
            order_no = getattr(work_order, 'order_no', None)
            if not order_no:
                continue
            part_id = getattr(work_order, 'part_id', None)
            reservation_map_key = cls._build_work_order_reservation_map_key(order_no=order_no, part_id=part_id)
            reservation_entries = order_material_reservation_map.get(reservation_map_key)
            if not reservation_entries:
                reservation_entries = order_material_reservation_map.get(str(order_no))
            if not reservation_entries:
                continue
            work_order_id = getattr(work_order, 'id', None)
            if work_order_id is None:
                continue
            for reservation_entry in reservation_entries:
                material_id = reservation_entry.get('material_id')
                reserved_quantity = Decimal(str(reservation_entry.get('reserved_quantity') or 0))
                if reserved_quantity <= 0:
                    continue
                reservation_models.append(
                    WorkOrderMaterialReservationModel(
                        work_order_id=int(work_order_id),
                        order_no=order_no,
                        project_no=getattr(work_order, 'project_no', None),
                        mold_id=getattr(work_order, 'mold_id', None),
                        mold_no=getattr(work_order, 'mold_no', None),
                        part_id=getattr(work_order, 'part_id', None),
                        part_no=getattr(work_order, 'part_no', None),
                        inbound_allocation_id=reservation_entry.get('inbound_allocation_id'),
                        allocation_source_type=reservation_entry.get('allocation_source_type'),
                        ownership_mode_snapshot=reservation_entry.get('ownership_mode_snapshot'),
                        target_requirement_type=reservation_entry.get('target_requirement_type'),
                        target_requirement_id=reservation_entry.get('target_requirement_id'),
                        material_requirement_id=reservation_entry.get('material_requirement_id'),
                        bom_id=reservation_entry.get('bom_id'),
                        batch_no=reservation_entry.get('batch_no'),
                        material_id=int(material_id),
                        material_no=reservation_entry.get('material_no'),
                        material_name=reservation_entry.get('material_name'),
                        reserved_quantity=float(reserved_quantity),
                        released_quantity=0,
                        reservation_status=0,
                        created_by=operator_id,
                    )
                )
        return reservation_models

    @staticmethod
    def _build_demand_source_summary(selected_demands: list[dict[str, Any]]) -> str:
        demand_types: list[str] = []
        has_standard_demand = any(str(item.get('source_type') or '') == 'bom' for item in selected_demands)
        if has_standard_demand:
            demand_types.append('标准需求')

        requirement_scope_types = {
            str(item.get('scope_type') or '').strip()
            for item in selected_demands
            if str(item.get('source_type') or '') == 'material_requirement'
        }
        if 'shared_group' in requirement_scope_types:
            demand_types.append('共料板')
        if requirement_scope_types - {'', 'shared_group'}:
            demand_types.append('独占料')

        if not demand_types:
            return '无需求'
        return ', '.join(demand_types)

    @staticmethod
    def _format_demand_source_label(demand: dict[str, Any]) -> str:
        source_type = str(demand.get('source_type') or '')
        source_no = demand.get('source_no') or demand.get('source_id') or '-'
        if source_type == 'material_requirement':
            return f'钢料需求[{source_no}]'
        return f'标准物料[{source_no}]'

    @classmethod
    def _calculate_simulated_plan_quantity(
        cls,
        *,
        remaining_quantity: int,
        selected_demands: list[dict[str, Any]],
        bom_source_pool_map: dict[int, list[dict[str, Any]]],
        requirement_source_pool_map: dict[int, list[dict[str, Any]]],
    ) -> int:
        if remaining_quantity <= 0:
            return 0
        if not selected_demands:
            return remaining_quantity

        max_quantity = remaining_quantity
        remaining_decimal = Decimal(str(remaining_quantity))
        has_effective_demand = False
        for demand in selected_demands:
            required_quantity = Decimal(str(demand.get('required_quantity') or 0))
            if required_quantity <= 0:
                continue
            has_effective_demand = True
            available_quantity = cls._get_available_quantity_for_demand(
                demand=demand,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            generatable = (available_quantity * remaining_decimal / required_quantity).to_integral_value(
                rounding=ROUND_FLOOR
            )
            max_quantity = min(max_quantity, int(generatable))
            if max_quantity <= 0:
                return 0
        if not has_effective_demand:
            return remaining_quantity
        return max_quantity if max_quantity > 0 else 0

    @classmethod
    def _build_reservation_entries_by_plan(
        cls,
        *,
        selected_demands: list[dict[str, Any]],
        remaining_quantity: int,
        plan_quantity: int,
        bom_source_pool_map: dict[int, list[dict[str, Any]]],
        requirement_source_pool_map: dict[int, list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        if remaining_quantity <= 0 or plan_quantity <= 0:
            return []
        remaining_decimal = Decimal(str(remaining_quantity))
        plan_decimal = Decimal(str(plan_quantity))

        result: list[dict[str, Any]] = []
        for demand in selected_demands:
            required_quantity = Decimal(str(demand.get('required_quantity') or 0))
            if required_quantity <= 0:
                continue
            is_shared_group_demand = str(demand.get('scope_type') or '').strip() == 'shared_group'
            consume_quantity = (required_quantity * plan_decimal / remaining_decimal).quantize(
                Decimal('0.001'),
                rounding=ROUND_HALF_UP,
            )
            if consume_quantity <= 0:
                continue
            source_rows = cls._resolve_demand_source_pool(
                demand=demand,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            if not source_rows:
                raise ServiceException(message=f'{cls._format_demand_source_label(demand)}未找到可预占的入库分配')

            remaining_consume_quantity = consume_quantity
            for source_row in source_rows:
                source_available_quantity = Decimal(str(source_row.get('available_quantity') or 0))
                if source_available_quantity <= 0:
                    continue
                reserved_quantity = min(source_available_quantity, remaining_consume_quantity)
                if reserved_quantity <= 0:
                    continue
                if not is_shared_group_demand:
                    source_row['available_quantity'] = source_available_quantity - reserved_quantity
                result.append(
                    {
                        **source_row,
                        'reserved_quantity': reserved_quantity,
                        'bom_id': source_row.get('bom_id'),
                    }
                )
                remaining_consume_quantity -= reserved_quantity
                if remaining_consume_quantity <= Decimal('0.000'):
                    break

            if remaining_consume_quantity > Decimal('0.000'):
                raise ServiceException(message=f'{cls._format_demand_source_label(demand)}库存不足，仍缺 {remaining_consume_quantity:g}')
        return result

    @classmethod
    async def get_work_order_candidate_list_services(
        cls, db: AsyncSession, query_object: WorkOrderCandidateQueryModel
    ) -> list[WorkOrderCandidateModel]:
        candidate_rows = await WorkOrderDao.get_work_order_candidates(db, query_object)
        if not candidate_rows:
            return []

        part_ids = [int(item.get('partId')) for item in candidate_rows if item.get('partId') is not None]
        mold_ids = [int(item.get('moldId')) for item in candidate_rows if item.get('moldId') is not None]
        part_boms = await BomDao.get_boms_by_part_ids(db, part_ids)
        common_mold_boms = await BomDao.get_common_boms_by_mold_ids(db, mold_ids)
        part_requirements = await cls._list_material_requirements_for_work_order_context(db, part_ids, mold_ids)
        part_bom_map, mold_bom_map = cls._build_bom_maps_from_rows(part_boms, common_mold_boms)
        part_requirement_map = cls._build_requirement_map_from_rows(part_requirements)
        part_mold_map = cls._build_part_mold_map_from_requirement_rows(part_requirements)
        part_shared_group_display_map = cls._build_part_shared_group_display_map(part_requirements)
        for item in candidate_rows:
            if item.get('partId') is None:
                continue
            normalized_part_id = int(item.get('partId'))
            normalized_mold_id = int(item.get('moldId')) if item.get('moldId') is not None else None
            part_mold_map[normalized_part_id] = normalized_mold_id
        candidate_rows = await cls._append_shared_group_display_candidate_rows(
            db=db,
            candidate_rows=candidate_rows,
            part_requirements=part_requirements,
            part_mold_map=part_mold_map,
        )
        part_ids = [int(item.get('partId')) for item in candidate_rows if item.get('partId') is not None]
        mold_ids = [int(item.get('moldId')) for item in candidate_rows if item.get('moldId') is not None]
        part_shared_work_order_group_key_map = cls._build_part_shared_work_order_group_key_map(
            part_requirement_map=part_requirement_map,
            part_mold_map=part_mold_map,
        )
        bom_source_pool_map = await cls._build_bom_source_pool_map(db, part_boms + common_mold_boms)
        requirement_source_pool_map = await cls._build_requirement_source_pool_map(db, part_requirements)

        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(db, list(part_mold_map.keys()))
        open_part_ids, blocked_shared_work_order_group_keys = cls._resolve_open_work_order_block_sets(
            open_orders=open_orders,
            part_shared_work_order_group_key_map=part_shared_work_order_group_key_map,
        )
        result: list[WorkOrderCandidateModel] = []
        for item in candidate_rows:
            part_id = int(item.get('partId')) if item.get('partId') is not None else None
            mold_id = int(item.get('moldId')) if item.get('moldId') is not None else None
            remaining_quantity = max(int(item.get('remainingQuantity') or 0), 0)
            process_id = item.get('processId')
            nc_program_status, nc_program_status_label = cls._resolve_nc_program_status(item, None)
            selected_demands = cls._build_material_demands(
                selected_boms=cls._select_boms_for_part(part_id, mold_id, part_bom_map, mold_bom_map),
                selected_requirements=cls._select_requirements_for_part(part_id, part_requirement_map),
            )
            demand_count, shortage_item_count, total_shortage_quantity = cls._summarize_material_demand_status(
                selected_demands=selected_demands,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            simulated_plan_quantity = cls._calculate_simulated_plan_quantity(
                remaining_quantity=remaining_quantity,
                selected_demands=selected_demands,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            selectable, block_code, block_reason = resolve_candidate_block(
                bom_count=demand_count,
                shortage_item_count=shortage_item_count,
                simulated_plan_quantity=simulated_plan_quantity,
                process_id=process_id,
                operation_count=int(item.get('operationCount') or 0),
                has_missing_nc_program=nc_program_status == 'missing_program',
                remaining_quantity=remaining_quantity,
                part_id=part_id,
                open_part_ids=open_part_ids,
                shared_work_order_group_key=part_shared_work_order_group_key_map.get(part_id),
                blocked_shared_work_order_group_keys=blocked_shared_work_order_group_keys,
            )
            simulated_block_reason = None
            if remaining_quantity > 0:
                if simulated_plan_quantity <= 0:
                    simulated_block_reason = '物料库存不足'
                elif simulated_plan_quantity < remaining_quantity:
                    simulated_block_reason = f'库存仅支持生成 {simulated_plan_quantity} 件，还差 {remaining_quantity - simulated_plan_quantity} 件'
            if block_code == 'material_shortage':
                block_reason = '物料库存不足'
            elif selectable and simulated_block_reason:
                block_reason = simulated_block_reason

            result.append(
                WorkOrderCandidateModel.model_validate(
                    {
                        **item,
                        **part_shared_group_display_map.get(part_id, {}),
                        'bomVersion': cls._build_demand_source_summary(selected_demands),
                        'bomCount': demand_count,
                        'shortageItemCount': shortage_item_count,
                        'totalShortageQuantity': float(total_shortage_quantity),
                        'bomScope': 'material_demand',
                        'bomScopeLabel': '物料需求',
                        'ncProgramStatus': nc_program_status,
                        'ncProgramStatusLabel': nc_program_status_label,
                        'selectable': selectable,
                        'blockCode': block_code,
                        'blockReason': block_reason,
                        'simulatedPlanQuantity': simulated_plan_quantity,
                        'simulatedSelectable': simulated_plan_quantity > 0,
                        'simulatedBlockReason': simulated_block_reason,
                    }
                )
            )
        return result

    @classmethod
    async def generate_work_order_services(
        cls, db: AsyncSession, generate_model: GenerateWorkOrderModel, operator_id: int | None = None
    ) -> dict:
        part_ids = await cls._resolve_generate_part_ids(db, generate_model)
        if not part_ids:
            raise ServiceException(message='未找到可生成工单的零件')

        part_list = await PartDao.get_part_list_by_ids(db, part_ids)
        if not part_list:
            raise ServiceException(message='未找到可生成工单的零件')

        mold_ids = [int(part.mold_id) for part in part_list if part.mold_id is not None]
        mold_map = {
            int(mold.id): mold
            for mold in await MoldDao.get_mold_list_by_ids(db, mold_ids)
            if mold.id is not None
        }
        project_ids = [
            int(mold.project_id)
            for mold in mold_map.values()
            if getattr(mold, 'project_id', None) is not None
        ]
        project_map = {
            int(project.id): project
            for project in await ProjectDao.get_project_list_by_ids(db, project_ids)
            if project.id is not None
        }
        part_boms = await BomDao.get_boms_by_part_ids(db, [int(part.id) for part in part_list if part.id is not None])
        common_mold_boms = await BomDao.get_common_boms_by_mold_ids(db, mold_ids)
        part_requirements = await cls._list_material_requirements_for_work_order_context(
            db,
            [int(part.id) for part in part_list if part.id is not None],
            mold_ids,
        )
        part_bom_map, mold_bom_map = cls._build_bom_maps_from_rows(part_boms, common_mold_boms)
        part_requirement_map = cls._build_requirement_map_from_rows(part_requirements)
        available_bom_source_pool_map = await cls._build_bom_source_pool_map(db, part_boms + common_mold_boms)
        available_requirement_source_pool_map = await cls._build_requirement_source_pool_map(db, part_requirements)
        part_transit_summary_map = await WorkOrderDao.get_part_transit_summary_by_part_ids(
            db, [int(part.id) for part in part_list if part.id is not None]
        )
        mold_common_transit_summary_map = await WorkOrderDao.get_mold_common_transit_summary_by_mold_ids(db, mold_ids)

        part_mold_map = locals().get('part_mold_map') or cls._build_part_mold_map_from_requirement_rows(part_requirements)
        for part in part_list:
            if part.id is None:
                continue
            part_mold_map[int(part.id)] = int(part.mold_id) if part.mold_id is not None else None
        part_shared_work_order_group_key_map = locals().get('part_shared_work_order_group_key_map') or cls._build_part_shared_work_order_group_key_map(
            part_requirement_map=part_requirement_map,
            part_mold_map=part_mold_map,
        )
        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(db, list(part_mold_map.keys()))
        ignored_open_order_ids = {
            int(order_id)
            for order_id in (generate_model.ignore_open_order_ids or [])
            if order_id is not None
        }
        if ignored_open_order_ids:
            open_orders = [
                item for item in open_orders
                if getattr(item, 'id', None) is None or int(getattr(item, 'id')) not in ignored_open_order_ids
            ]
        ignored_shared_group_keys = {
            str(group_key)
            for group_key in (generate_model.ignore_shared_group_keys or [])
            if str(group_key).strip()
        }
        open_part_ids, blocked_shared_work_order_group_keys = cls._resolve_open_work_order_block_sets(
            open_orders=open_orders,
            part_shared_work_order_group_key_map=part_shared_work_order_group_key_map,
            ignored_shared_group_keys=ignored_shared_group_keys,
        )
        blocked_part_names = [
            cls._resolve_effective_part_name(part.part_name, part.part_no, part.id)
            for part in part_list
            if part.id is not None
            and (
                int(part.id) in open_part_ids
                or part_shared_work_order_group_key_map.get(int(part.id)) in blocked_shared_work_order_group_keys
            )
        ]
        if blocked_part_names:
            duplicated_parts = [part_name for part_name in dict.fromkeys(blocked_part_names) if part_name]
            raise ServiceException(message=f'以下零件已有未完工工单：{",".join(duplicated_parts)}')

        work_order_models: list[WorkOrderModel] = []
        generated_details: list[dict[str, Any]] = []
        skipped_details: list[dict[str, Any]] = []
        order_material_reservation_map: dict[tuple[str, int] | str, list[dict[str, Any]]] = {}
        consumed_common_mold_ids: set[int] = set()
        process_operations_cache: dict[int, list] = {}
        shared_group_order_no_map: dict[str, str] = {}

        sorted_parts = cls._sort_parts_for_generation(part_list, mold_map)
        date_prefix = datetime.now().strftime('%Y%m%d')
        current_seq = await WorkOrderDao.count_today_work_orders(db, date_prefix)
        generated_part_count = 0

        for part in sorted_parts:
            part_id = int(part.id) if part.id is not None else None
            mold_id = int(part.mold_id) if part.mold_id is not None else None
            effective_part_name = cls._resolve_effective_part_name(part.part_name, part.part_no, part_id)
            if not part.process_id:
                skipped_details.append({'partId': part_id, 'partNo': part.part_no, 'partName': effective_part_name, 'reason': '未配置工艺'})
                continue
            try:
                process_id = int(part.process_id)
            except (TypeError, ValueError):
                skipped_details.append({'partId': part_id, 'partNo': part.part_no, 'partName': effective_part_name, 'reason': '工艺配置无效'})
                continue

            mold = mold_map.get(mold_id) if mold_id is not None else None
            if not mold:
                skipped_details.append({'partId': part_id, 'partNo': part.part_no, 'partName': effective_part_name, 'reason': '未找到模具信息'})
                continue

            process_operations = process_operations_cache.get(process_id)
            if process_operations is None:
                process_operations = await ProcessDao.get_process_operations(db, process_id)
                process_operations_cache[process_id] = process_operations
            if not process_operations:
                skipped_details.append({'partId': part_id, 'partNo': part.part_no, 'partName': effective_part_name, 'reason': '工艺未配置工序'})
                continue

            part_work_orders = await WorkOrderDao.get_work_order_list_by_part_id(db, part_id) if part_id is not None else []
            remaining_quantity = cls._resolve_part_remaining_quantity(part, len(part_work_orders))
            if remaining_quantity <= 0:
                skipped_details.append({'partId': part_id, 'partNo': part.part_no, 'partName': effective_part_name, 'reason': '零件已全部完工'})
                continue

            nc_program_status, _ = cls._resolve_nc_program_status(part, process_operations)
            if nc_program_status == 'missing_program':
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': effective_part_name,
                        'remainingQuantity': remaining_quantity,
                        'reason': '缺少NC程序',
                    }
                )
                continue

            selected_boms = cls._select_boms_for_part(
                part_id,
                mold_id,
                part_bom_map,
                mold_bom_map,
                consumed_common_mold_ids=consumed_common_mold_ids,
            )
            selected_requirements = cls._select_requirements_for_part(part_id, part_requirement_map)
            selected_demands = cls._build_material_demands(
                selected_boms=selected_boms,
                selected_requirements=selected_requirements,
            )
            demand_source_summary = cls._build_demand_source_summary(selected_demands)
            shared_work_order_group_key = cls._resolve_shared_work_order_group_key(
                mold_id=mold_id,
                selected_requirements=selected_requirements,
            )
            shared_group_already_reserved = (
                bool(shared_work_order_group_key)
                and shared_work_order_group_key in shared_group_order_no_map
            )
            simulated_plan_quantity = cls._calculate_simulated_plan_quantity(
                remaining_quantity=remaining_quantity,
                selected_demands=selected_demands,
                bom_source_pool_map=available_bom_source_pool_map,
                requirement_source_pool_map=available_requirement_source_pool_map,
            )
            if simulated_plan_quantity <= 0:
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': effective_part_name,
                        'remainingQuantity': remaining_quantity,
                        'reason': '物料库存不足',
                    }
                )
                continue

            total_process_hours = sum(float(operation.hours or 0) for operation in process_operations)
            total_reserve_hours = sum(float(operation.reserve_hours or 0) for operation in process_operations)
            total_plan_hours = total_process_hours + total_reserve_hours

            per_part_material_consumed: dict[int, Decimal] = {}
            per_part_reservation_entries = cls._build_reservation_entries_by_plan(
                selected_demands=selected_demands,
                remaining_quantity=remaining_quantity,
                plan_quantity=simulated_plan_quantity,
                bom_source_pool_map=available_bom_source_pool_map,
                requirement_source_pool_map=available_requirement_source_pool_map,
            )
            for reservation_entry in per_part_reservation_entries:
                material_id = reservation_entry.get('material_id')
                if material_id is None:
                    continue
                consumed_quantity = Decimal(str(reservation_entry.get('reserved_quantity') or 0))
                if consumed_quantity <= 0:
                    continue
                normalized_material_id = int(material_id)
                per_part_material_consumed[normalized_material_id] = (
                    per_part_material_consumed.get(normalized_material_id, Decimal('0')) + consumed_quantity
                )
            if part_id is not None and part_id not in part_bom_map and mold_id is not None and selected_boms:
                consumed_common_mold_ids.add(mold_id)

            generated_part_count += 1
            if shared_work_order_group_key:
                order_no = shared_group_order_no_map.get(shared_work_order_group_key)
                if not order_no:
                    current_seq += 1
                    order_no = f'WO{date_prefix}{str(current_seq).zfill(4)}'
                    shared_group_order_no_map[shared_work_order_group_key] = order_no
            else:
                current_seq += 1
                order_no = f'WO{date_prefix}{str(current_seq).zfill(4)}'
            if per_part_reservation_entries and not shared_group_already_reserved:
                reservation_map_key = cls._build_work_order_reservation_map_key(order_no=order_no, part_id=part_id)
                if reservation_map_key is not None:
                    order_material_reservation_map[reservation_map_key] = per_part_reservation_entries
            plan_start_time = cls._resolve_generated_plan_start_time(
                part_id=part_id,
                mold_id=mold_id,
                part_transit_summary_map=part_transit_summary_map,
                mold_common_transit_summary_map=mold_common_transit_summary_map,
            )
            required_end_time = cls._resolve_required_end_time_for_generation(mold, project_map)
            work_order_models.append(
                WorkOrderModel(
                    order_no=order_no,
                    project_no=mold.project_no,
                    mold_id=mold.id,
                    mold_no=mold.mold_no,
                    mold_name=mold.mold_name,
                    part_id=part.id,
                    part_no=part.part_no,
                    part_name=effective_part_name,
                    process_id=process_id,
                    process_name=part.process_name,
                    plan_quantity=simulated_plan_quantity,
                    completed_quantity=0,
                    qualified_quantity=0,
                    unqualified_quantity=0,
                    status=0,
                    priority=mold.priority or 3,
                    plan_start_time=plan_start_time,
                    plan_hours=total_plan_hours,
                    reserve_hours=total_reserve_hours,
                    required_end_time=required_end_time,
                    progress=0,
                    source_type='part_process',
                    schedule_status=0,
                    bom_version=demand_source_summary,
                    created_by=operator_id,
                    created_at=datetime.now(),
                )
            )
            generated_details.append(
                {
                    'partId': part_id,
                    'partNo': part.part_no,
                    'partName': effective_part_name,
                    'remainingQuantity': remaining_quantity,
                    'planQuantity': simulated_plan_quantity,
                    'partial': simulated_plan_quantity < remaining_quantity,
                    'pendingQuantity': max(remaining_quantity - simulated_plan_quantity, 0),
                    'orderNo': order_no,
                    'consumedMaterials': [
                        {'materialId': material_id, 'reservedQuantity': float(consumed_quantity)}
                        for material_id, consumed_quantity in per_part_material_consumed.items()
                    ],
                }
            )

        if not work_order_models:
            reason_text = '、'.join(sorted({item.get('reason') for item in skipped_details if item.get('reason')}))
            if reason_text:
                raise ServiceException(message=f'当前没有可生成的工单，原因：{reason_text}')
            raise ServiceException(message='当前没有可生成的工单')

        db_work_orders = await WorkOrderDao.batch_add_work_order_dao(db, work_order_models)
        reservation_models = cls._build_work_order_material_reservations(
            db_work_orders=db_work_orders,
            order_material_reservation_map=order_material_reservation_map,
            operator_id=operator_id,
        )
        if reservation_models:
            await WorkOrderMaterialReservationDao.batch_add(db, reservation_models)
            affected_bom_ids = {
                int(item.bom_id)
                for item in reservation_models
                if getattr(item, 'bom_id', None) is not None
            }
            if affected_bom_ids:
                await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                    db,
                    affected_bom_ids,
                    updated_by=operator_id,
                )

        generated_order_ids = [int(item.id) for item in db_work_orders if getattr(item, 'id', None) is not None]
        preplan_convert_result = await ProductionPreplanOrderService.mark_converted_by_work_orders(
            db,
            db_work_orders,
            operator_id,
        )
        await db.commit()
        ProductionPreplanOrderService.schedule_remote_preplan_delete_many(
            preplan_convert_result.get('remoteDeleteTargets') or []
        )
        remote_sync_result = await WorkOrderDbBridgeService.sync_work_orders(generated_order_ids)
        partial_generated_part_count = sum(1 for item in generated_details if item.get('partial'))
        return {
            'generatedPartCount': generated_part_count,
            'generatedWorkOrderCount': len(work_order_models),
            'convertedPreplanOrderCount': preplan_convert_result.get('convertedCount', 0),
            'convertedPreplanOrderDetails': preplan_convert_result.get('convertedDetails', []),
            'partialGeneratedPartCount': partial_generated_part_count,
            'skippedPartCount': len(skipped_details),
            'generatedDetails': generated_details,
            'skippedDetails': skipped_details,
            'remoteSync': remote_sync_result,
        }

    @classmethod
    async def create_repair_order_from_work_order_services(
        cls, db: AsyncSession, submit_model: WorkOrderAbnormalSubmitModel, operator: dict[str, int | str | None]
    ) -> dict:
        work_order = await WorkOrderDao.get_work_order_by_id(db, submit_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        work_order_id = int(work_order.id)
        work_order_no = work_order.order_no
        work_order_mold_id = work_order.mold_id
        work_order_part_id = work_order.part_id
        work_order_process_id = work_order.process_id
        work_order_operation_id = work_order.operation_id

        mold = await MoldDao.get_mold_by_id(db, work_order_mold_id) if work_order_mold_id else None
        project_id = getattr(mold, 'project_id', None) if mold else None
        if not mold or not project_id:
            raise ServiceException(message='工单未关联有效项目/模具，不能发起整修单')

        repair_order = RepairOrderModel(
            project_id=project_id,
            mold_id=work_order_mold_id,
            part_id=work_order_part_id,
            process_id=str(work_order_process_id) if work_order_process_id is not None else None,
            operation_id=work_order_operation_id,
            source_type='work_order',
            source_id=work_order_id,
            abnormal_stage=submit_model.abnormal_stage,
            abnormal_type=submit_model.abnormal_type,
            abnormal_desc=submit_model.abnormal_desc,
            priority=submit_model.priority,
            repair_level=submit_model.repair_level,
            responsible_dept_id=submit_model.responsible_dept_id,
            responsible_user_id=submit_model.responsible_user_id,
            remark=submit_model.remark,
        )

        db_order = await RepairOrderService.add_repair_order_services(db, repair_order, operator)
        repair_order_id = int(db_order.id)
        repair_order_no = db_order.repair_no
        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order_id,
                'status': 2,
                'abnormal_status': 1,
                'repair_order_id': repair_order_id,
                'repair_order_no': repair_order_no,
                'updated_by': operator.get('user_id'),
            },
        )
        await cls._create_system_notice(
            db,
            title=f'工单异常通知-{work_order_no}',
            content=(
                f'工单 {work_order_no} 已发起整修单 {repair_order_no}。'
                f'异常类型：{submit_model.abnormal_type or "未填写"}；'
                f'异常描述：{submit_model.abnormal_desc}。'
            ),
            create_by=str(operator.get('user_name') or 'system'),
            remark=f'异常负责人通知，责任人ID：{submit_model.responsible_user_id or ""}',
        )
        await db.commit()
        return {'repairOrderId': repair_order_id, 'repairOrderNo': repair_order_no}

    @classmethod
    async def analyze_design_change_impact_by_work_order_services(
        cls, db: AsyncSession, work_order_id: int
    ) -> dict:
        work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        impact_result = await DesignChangeService.analyze_impact_services(
            db,
            mold_id=work_order.mold_id,
            part_id=work_order.part_id,
            process_id=work_order.process_id,
        )
        return impact_result

    @classmethod
    async def mark_design_change_impact_services(
        cls, db: AsyncSession, impact_model: WorkOrderDesignImpactModel, operator_id: int | None = None
    ) -> None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, impact_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
                'design_change_impact_flag': 1,
                'design_change_impact_note': impact_model.impact_note,
                'abnormal_status': 3,
                'updated_by': operator_id,
            },
        )
        await db.commit()

    @classmethod
    async def create_rework_work_order_services(
        cls, db: AsyncSession, rework_model: WorkOrderReworkCreateModel, operator_id: int | None = None
    ) -> dict:
        source_order = await WorkOrderDao.get_work_order_by_id(db, rework_model.order_id)
        if not source_order or source_order.is_deleted == 1:
            raise ServiceException(message='原工单不存在')

        date_prefix = datetime.now().strftime('%Y%m%d')
        current_seq = await WorkOrderDao.count_today_work_orders(db, date_prefix)
        order_no = f'WO{date_prefix}{str(current_seq + 1).zfill(4)}'
        plan_quantity = rework_model.plan_quantity or source_order.plan_quantity or 1
        await cls._validate_work_order_quantities(
            db,
            part_id=source_order.part_id,
            plan_quantity=plan_quantity,
            completed_quantity=0,
        )

        rework_order = WorkOrderModel(
            order_no=order_no,
            project_no=source_order.project_no,
            mold_id=source_order.mold_id,
            mold_no=source_order.mold_no,
            mold_name=source_order.mold_name,
            part_id=source_order.part_id,
            part_no=source_order.part_no,
            part_name=source_order.part_name,
            process_id=source_order.process_id,
            process_name=source_order.process_name,
            operation_id=source_order.operation_id,
            operation_no=source_order.operation_no,
            operation_name=source_order.operation_name,
            operation_sequence=source_order.operation_sequence,
            plan_quantity=plan_quantity,
            completed_quantity=0,
            qualified_quantity=0,
            unqualified_quantity=0,
            status=0,
            priority=source_order.priority,
            plan_hours=source_order.plan_hours,
            reserve_hours=source_order.reserve_hours,
            required_end_time=source_order.required_end_time,
            progress=0,
            source_type='rework',
            schedule_status=0,
            is_rework_order=1,
            parent_order_id=source_order.id,
            parent_order_no=source_order.order_no,
            remark=rework_model.remark or rework_model.rework_reason,
            created_by=operator_id,
            created_at=datetime.now(),
        )
        db_rework_order = await WorkOrderDao.add_work_order_dao(db, rework_order)
        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': source_order.id,
                'abnormal_status': 2,
                'status': 2,
                'rework_order_count': int(source_order.rework_order_count or 0) + 1,
                'updated_by': operator_id,
            },
        )
        await db.commit()
        return {'reworkOrderId': db_rework_order.id, 'reworkOrderNo': db_rework_order.order_no}

    @classmethod
    async def _validate_work_order_quantities(
        cls,
        db: AsyncSession,
        part_id: int | None,
        plan_quantity: float | int | Decimal | None,
        completed_quantity: float | int | Decimal | None,
    ) -> None:
        normalized_plan_quantity = Decimal(str(plan_quantity or 0))
        normalized_completed_quantity = Decimal(str(completed_quantity or 0))
        if normalized_plan_quantity < 0:
            raise ServiceException(message='计划数量不能小于0')
        if normalized_completed_quantity < 0:
            raise ServiceException(message='完成数量不能小于0')
        if normalized_completed_quantity > normalized_plan_quantity:
            raise ServiceException(message='完成数量不能大于计划数量')

        if not part_id:
            return

        part_info = await PartDao.get_part_by_id(db, int(part_id))
        if not part_info or part_info.is_deleted == 1 or part_info.quantity is None:
            return

        part_quantity = Decimal(str(part_info.quantity or 0))
        if normalized_plan_quantity > part_quantity:
            raise ServiceException(message=f'计划数量不能大于零件数量（{part_info.quantity}）')

    @classmethod
    async def submit_reschedule_request_services(
        cls, db: AsyncSession, request_model: WorkOrderRescheduleRequestModel, operator_id: int | None = None
    ) -> None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, request_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')
        pending_reschedule_quantity = cls._get_pending_reschedule_quantity(work_order)
        if pending_reschedule_quantity <= 0:
            raise ServiceException(message='当前工单已无待补数量，不能发起重排')

        request_time = datetime.now()
        request_reason = cls._normalize_reschedule_reason(request_model.request_reason)
        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
                'status': 4,
                'abnormal_status': 4,
                'reschedule_request_status': 1,
                'reschedule_request_reason': request_reason,
                'reschedule_request_time': request_time,
                'updated_by': operator_id,
            },
        )
        await cls._create_system_notice(
            db,
            title=f'工单重排申请-{work_order.order_no}',
            content=f'工单 {work_order.order_no} 已提交重排申请，原因：{request_reason or "未填写"}',
            create_by=str(operator_id or 'system'),
            remark='工单重排申请',
        )
        await db.commit()

    @classmethod
    async def auto_reschedule_work_order_services(
        cls,
        db: AsyncSession,
        order_id: int,
        request_reason: str | None = None,
        operator_id: int | None = None,
        target_part_no: str | None = None,
    ) -> dict:
        work_order = await WorkOrderDao.get_work_order_by_id(db, order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')
        if int(getattr(work_order, 'status', 0) or 0) in [3, 4]:
            raise ServiceException(message='已关闭或已重排工单不能自动重排')
        if int(getattr(work_order, 'reschedule_request_status', 0) or 0) in [1, 2]:
            raise ServiceException(message='工单已提交或已处理重排，不能自动重排')

        source_order_id = work_order.id
        source_order_no = work_order.order_no
        remaining_quantity = cls._get_pending_reschedule_quantity(work_order)
        if remaining_quantity <= 0:
            raise ServiceException(message='当前工单已无待补数量，不能自动重排')

        related_orders = await WorkOrderDao.get_work_order_list_by_order_no(db, str(work_order.order_no or ''))
        normalized_target_part_no = str(target_part_no or '').strip().upper()
        if normalized_target_part_no:
            matched_orders = [
                item for item in related_orders
                if str(getattr(item, 'part_no', None) or '').strip().upper() == normalized_target_part_no
                or (
                    str(getattr(item, 'mold_no', None) or '').strip().upper()
                    and str(getattr(item, 'part_no', None) or '').strip().upper()
                    and f"{str(getattr(item, 'mold_no', None) or '').strip().upper()}-{str(getattr(item, 'part_no', None) or '').strip().upper()}" == normalized_target_part_no
                )
            ]
            if not matched_orders:
                raise ServiceException(message=f'目标零件 {target_part_no} 不属于当前工单组')
            related_orders = matched_orders
            work_order = matched_orders[0]
            source_order_id = work_order.id
            source_order_no = work_order.order_no

        active_related_orders = [item for item in related_orders if int(item.status or 0) not in [3, 4]]
        target_orders = active_related_orders or [work_order]
        target_order_ids = [int(item.id) for item in target_orders if getattr(item, 'id', None) is not None]
        target_part_ids = list(
            dict.fromkeys(
                int(item.part_id)
                for item in target_orders
                if getattr(item, 'part_id', None) not in (None, '')
            )
        )
        if not target_part_ids:
            raise ServiceException(message='工单未关联有效零件，不能自动重排')

        processed_time = datetime.now()
        normalized_reason = cls._normalize_reschedule_reason(request_reason)
        for related_order in target_orders:
            await WorkOrderDao.edit_work_order_dao(
                db,
                {
                    'id': related_order.id,
                    'status': 4,
                    'abnormal_status': 4,
                    'reschedule_request_status': 2,
                    'reschedule_request_reason': normalized_reason,
                    'reschedule_request_time': processed_time,
                    'reschedule_processed_time': processed_time,
                    'reschedule_processed_note': '异常自动重排关闭原工单',
                    'updated_by': operator_id,
                },
            )

        await cls._create_system_notice(
            db,
            title=f'工单自动重排-{source_order_no}',
            content=f'工单 {source_order_no} 已完成自动重排，原因：{normalized_reason or "未填写"}',
            create_by=str(operator_id or 'system'),
            remark='工单自动重排',
        )
        result = await cls.generate_work_order_services(
            db,
            GenerateWorkOrderModel(
                part_ids=target_part_ids,
                ignore_open_order_ids=target_order_ids,
            ),
            operator_id=operator_id,
        )
        await cls._link_reschedule_generated_work_orders(
            db,
            source_order_id=int(source_order_id),
            source_order_no=str(source_order_no or ''),
            result=result,
            operator_id=operator_id,
        )
        result['sourceOrderId'] = source_order_id
        result['sourceOrderNo'] = source_order_no
        return result

    @classmethod
    async def handle_reschedule_request_services(
        cls, db: AsyncSession, handle_model: WorkOrderRescheduleHandleModel, operator_id: int | None = None
    ) -> dict:
        work_order = await WorkOrderDao.get_work_order_by_id(db, handle_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')
        source_order_id = work_order.id
        source_order_no = work_order.order_no
        remaining_quantity = cls._get_pending_reschedule_quantity(work_order)
        if remaining_quantity <= 0:
            raise ServiceException(message='当前工单已无待补数量，不能重排')

        related_orders = await WorkOrderDao.get_work_order_list_by_order_no(db, str(work_order.order_no or ''))
        processed_time = datetime.now()
        for related_order in related_orders:
            update_data = {
                'id': related_order.id,
                'reschedule_request_status': 2,
                'reschedule_processed_time': processed_time,
                'reschedule_processed_note': handle_model.processed_note,
                'updated_by': operator_id,
            }
            if int(related_order.status or 0) not in [3, 4]:
                update_data['status'] = 4
            await WorkOrderDao.edit_work_order_dao(db, update_data)
        from module_admin.service.work_report_service import WorkReportService

        await WorkReportService._refresh_part_and_mold_status(db, work_order.part_id, work_order.mold_id)
        await db.commit()
        return {
            'sourceOrderId': source_order_id,
            'sourceOrderNo': source_order_no,
            'remainingQuantity': float(remaining_quantity),
        }

    @classmethod
    def _is_ignored_open_work_order(cls, work_order: WorkOrder) -> bool:
        has_remaining_quantity = cls._get_pending_reschedule_quantity(work_order) > 0
        has_reschedule_flag = (
            int(getattr(work_order, 'reschedule_request_status', 0) or 0) in [1, 2]
            or int(getattr(work_order, 'abnormal_status', 0) or 0) == 4
        )
        is_paused_for_reschedule = (
            has_reschedule_flag
            and has_remaining_quantity
        )
        is_paused_for_repair = (
            int(work_order.status or 0) == 2
            and int(work_order.abnormal_status or 0) == 1
            and getattr(work_order, 'repair_order_id', None) is not None
            and has_remaining_quantity
        )
        is_closed_for_schedule_failure = (
            int(work_order.status or 0) == 2
            and int(work_order.schedule_status or 0) == 2
            and has_remaining_quantity
        )
        is_closed_for_rework = (
            int(work_order.status or 0) == 2
            and int(work_order.abnormal_status or 0) == 2
            and int(work_order.rework_order_count or 0) > 0
            and has_remaining_quantity
        )
        return (
            is_paused_for_reschedule
            or is_paused_for_repair
            or is_closed_for_schedule_failure
            or is_closed_for_rework
        )

    @staticmethod
    def _get_pending_reschedule_quantity(work_order: WorkOrder) -> Decimal:
        plan_quantity = Decimal(str(getattr(work_order, 'plan_quantity', 0) or 0))
        qualified_quantity = Decimal(str(getattr(work_order, 'qualified_quantity', 0) or 0))
        pending_quantity = plan_quantity - qualified_quantity
        return pending_quantity if pending_quantity > 0 else Decimal('0')

    @classmethod
    async def _link_reschedule_generated_work_orders(
        cls,
        db: AsyncSession,
        *,
        source_order_id: int,
        source_order_no: str,
        result: dict[str, Any],
        operator_id: int | None = None,
    ) -> None:
        generated_details = result.get('generatedDetails') or []
        generated_order_nos: list[str] = []
        seen_order_nos: set[str] = set()
        for item in generated_details:
            order_no = str(item.get('orderNo') or '').strip()
            if not order_no or order_no in seen_order_nos:
                continue
            seen_order_nos.add(order_no)
            generated_order_nos.append(order_no)

        if not generated_order_nos:
            return

        for order_no in generated_order_nos:
            generated_work_orders = await WorkOrderDao.get_work_order_list_by_order_no(db, order_no)
            for generated_work_order in generated_work_orders:
                await WorkOrderDao.edit_work_order_dao(
                    db,
                    {
                        'id': generated_work_order.id,
                        'parent_order_id': source_order_id,
                        'parent_order_no': source_order_no,
                        'updated_by': operator_id,
                    },
                )

    @classmethod
    async def _count_work_orders(cls, db: AsyncSession, conditions: list) -> int:
        query = select(func.count('*')).select_from(WorkOrder).where(*conditions)
        result = await db.execute(query)
        return result.scalar() or 0

    @classmethod
    async def _sum_work_report_hours(cls, db: AsyncSession, start_time: datetime, end_time: datetime) -> float:
        query = (
            select(func.coalesce(func.sum(WorkReport.work_hours), 0))
            .select_from(WorkReport)
            .where(WorkReport.created_at >= start_time, WorkReport.created_at < end_time)
        )
        result = await db.execute(query)
        return result.scalar() or 0

    @classmethod
    async def _get_board_todo_items(cls, db: AsyncSession) -> list[dict[str, Any]]:
        work_order_query = (
            select(WorkOrder)
            .where(
                WorkOrder.is_deleted == 0,
                or_(
                    WorkOrder.schedule_status == 0,
                    WorkOrder.abnormal_status.in_([1, 2, 3, 4]),
                    WorkOrder.reschedule_request_status == 1,
                ),
            )
            .order_by(WorkOrder.priority.desc(), WorkOrder.updated_at.desc().nullslast(), WorkOrder.id.desc())
            .limit(8)
        )
        rows = (await db.execute(work_order_query)).scalars().all()
        todo_items = []
        for item in rows:
            todo_items.append(
                {
                    'id': item.id,
                    'businessId': item.id,
                    'orderNo': item.order_no,
                    'moldNo': item.mold_no,
                    'partName': item.part_name,
                    'scheduleStatus': item.schedule_status,
                    'status': item.status,
                    'abnormalStatus': item.abnormal_status,
                    'rescheduleRequestStatus': item.reschedule_request_status,
                    'todoType': 'work_order',
                }
            )
        repair_todo_query = (
            select(TodoTask)
            .where(TodoTask.is_deleted == 0, TodoTask.status == 'pending', TodoTask.business_type == 'repair_order')
            .order_by(TodoTask.created_at.desc())
            .limit(4)
        )
        repair_rows = (await db.execute(repair_todo_query)).scalars().all()
        for item in repair_rows:
            todo_items.append(
                {
                    'id': f'repair-{item.id}',
                    'businessId': item.business_id,
                    'orderNo': item.business_no,
                    'moldNo': '整修待办',
                    'partName': item.title,
                    'scheduleStatus': None,
                    'status': None,
                    'abnormalStatus': 1,
                    'rescheduleRequestStatus': None,
                    'todoType': 'repair_order',
                }
            )
        return todo_items

    @classmethod
    async def _get_board_latest_actions(cls, db: AsyncSession) -> list[dict[str, Any]]:
        order_query = (
            select(
                WorkOrder.id,
                WorkOrder.order_no,
                WorkOrder.updated_at,
                WorkOrder.status,
                WorkOrder.schedule_status,
                WorkOrder.part_name,
                WorkOrder.mold_no,
                SysUser.nick_name.label('operator_name'),
                SysUser.user_name.label('operator_account'),
            )
            .where(WorkOrder.is_deleted == 0)
            .outerjoin(SysUser, WorkOrder.updated_by == SysUser.user_id)
            .order_by(WorkOrder.updated_at.desc().nullslast(), WorkOrder.id.desc())
            .limit(6)
        )
        report_query = (
            select(
                WorkReport.id,
                WorkReport.order_no,
                WorkReport.created_at,
                WorkReport.report_type,
                WorkReport.worker_name,
                WorkReport.work_hours,
                WorkReport.report_quantity,
                WorkReport.part_name,
                WorkReport.mold_no,
                SysUser.nick_name.label('operator_name'),
                SysUser.user_name.label('operator_account'),
            )
            .outerjoin(SysUser, WorkReport.created_by == SysUser.user_id)
            .order_by(WorkReport.created_at.desc(), WorkReport.id.desc())
            .limit(6)
        )

        order_rows = (await db.execute(order_query)).all()
        report_rows = (await db.execute(report_query)).all()

        def operator_name(row: Any, preferred: str | None = None) -> str:
            return preferred or row.operator_name or row.operator_account or '系统'

        def object_name(row: Any) -> str:
            return row.part_name or row.mold_no or '--'

        def metric_text(work_hours: Any = None, report_quantity: Any = None) -> str:
            if work_hours is not None:
                value = Decimal(str(work_hours))
                if value > 0:
                    return f'{value.normalize():f}h'
            if report_quantity is not None:
                value = Decimal(str(report_quantity))
                if value > 0:
                    return f'{value.normalize():f}件'
            return '--'

        actions: list[dict[str, Any]] = []
        for row in order_rows:
            action_label = cls._format_execution_status(int(row.status or 0))
            actions.append(
                {
                    'id': f'order-{row.id}',
                    'type': 'work_order',
                    'title': f'工单 {row.order_no} {action_label}',
                    'action': action_label,
                    'operatorName': operator_name(row),
                    'orderNo': row.order_no,
                    'objectName': object_name(row),
                    'metric': '--',
                    'time': row.updated_at,
                    'meta': {
                        'status': row.status,
                        'scheduleStatus': row.schedule_status,
                    },
                }
            )
        report_type_map = {1: '开工', 2: '报工', 3: '完工', 4: '关闭', 5: '质检'}
        for row in report_rows:
            action_label = report_type_map.get(row.report_type, '执行')
            actions.append(
                {
                    'id': f'report-{row.id}',
                    'type': 'work_report',
                    'title': f'工单 {row.order_no} {action_label}',
                    'action': action_label,
                    'operatorName': operator_name(row, row.worker_name),
                    'orderNo': row.order_no,
                    'objectName': object_name(row),
                    'metric': metric_text(row.work_hours, row.report_quantity),
                    'time': row.created_at,
                    'meta': {
                        'reportType': row.report_type,
                    },
                }
            )
        actions.sort(key=lambda item: item.get('time') or datetime.min, reverse=True)
        return actions[:8]

    @classmethod
    async def _get_board_latest_notices(cls, db: AsyncSession) -> list[dict[str, Any]]:
        query = (
            select(SysNotice)
            .where(SysNotice.status == '0', SysNotice.notice_type == '1')
            .order_by(SysNotice.create_time.desc().nullslast(), SysNotice.notice_id.desc())
            .limit(5)
        )
        rows = (await db.execute(query)).scalars().all()
        notices = []
        for item in rows:
            content = ''
            if item.notice_content:
                try:
                    content = item.notice_content.decode('utf-8', errors='ignore')
                except Exception:
                    content = ''
            notices.append(
                {
                    'id': item.notice_id,
                    'title': item.notice_title,
                    'content': content[:120],
                    'createTime': item.create_time,
                    'remark': item.remark,
                }
            )
        return notices

    @classmethod
    def _resolve_board_period(cls, period_type: str | None) -> tuple[datetime | None, datetime | None]:
        now = datetime.now()
        period = (period_type or 'month').lower()
        if period == 'today':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
            return start, end
        if period == 'yesterday':
            end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            start = end - timedelta(days=1)
            return start, end
        if period == 'week':
            start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
            end = now
            return start, end
        if period == '7days':
            return now - timedelta(days=7), now
        if period == '30days':
            return now - timedelta(days=30), now
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now

    @classmethod
    async def _create_system_notice(
        cls, db: AsyncSession, *, title: str, content: str, create_by: str, remark: str | None = None
    ) -> None:
        notice = NoticeModel(
            notice_title=title[:50],
            notice_type='1',
            notice_content=content.encode('utf-8'),
            status='0',
            create_by=create_by,
            create_time=datetime.now(),
            update_by=create_by,
            update_time=datetime.now(),
            remark=remark,
        )
        await NoticeDao.add_notice_dao(db, notice)

    @classmethod
    async def writeback_schedule_services(
        cls, db: AsyncSession, writeback_model: ScheduleWritebackModel, operator_id: int | None = None
    ) -> dict:
        if not writeback_model.items:
            raise ServiceException(message='请提供需要回写的排产结果')

        order_ids = [item.order_id for item in writeback_model.items]
        work_orders = await WorkOrderDao.get_work_order_list_by_ids(db, order_ids)
        existed_ids = {item.id for item in work_orders}
        missing_ids = [order_id for order_id in order_ids if order_id not in existed_ids]
        if missing_ids:
            raise ServiceException(message=f'以下工单不存在或已删除：{",".join(map(str, missing_ids))}')
        await WorkOrderDao.batch_writeback_schedule_dao(db, writeback_model.items, operator_id)
        await db.commit()
        return {'writebackCount': len(order_ids)}

    @classmethod
    async def writeback_schedule_failure_services(
        cls, db: AsyncSession, failure_model: ScheduleFailureModel, operator_id: int | None = None
    ) -> dict:
        if not failure_model.items:
            raise ServiceException(message='请提供排产失败回写数据')

        order_ids = [item.order_id for item in failure_model.items]
        work_orders = await WorkOrderDao.get_work_order_list_by_ids(db, order_ids)
        existed_ids = {item.id for item in work_orders}
        missing_ids = [order_id for order_id in order_ids if order_id not in existed_ids]
        if missing_ids:
            raise ServiceException(message=f'以下工单不存在或已删除：{",".join(map(str, missing_ids))}')

        await WorkOrderDao.batch_writeback_schedule_failure_dao(db, failure_model.items, operator_id)
        await db.commit()
        return {'failureCount': len(failure_model.items)}
