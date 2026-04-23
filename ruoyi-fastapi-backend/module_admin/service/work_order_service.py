from datetime import datetime, timedelta
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP
from typing import Any
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.notice_dao import NoticeDao
from module_admin.dao.work_order_material_reservation_dao import WorkOrderMaterialReservationDao
from module_admin.entity.vo.notice_vo import NoticeModel
from module_admin.entity.vo.repair_order_vo import RepairOrderModel
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.bom_do import Bom as BomEntity
from module_admin.entity.do.mold_do import Mold as MoldEntity
from module_admin.entity.do.notice_do import SysNotice
from module_admin.entity.do.workflow_do import TodoTask
from module_admin.service.design_change_service import DesignChangeService
from module_admin.service.program_sheet_check_service import ProgramSheetCheckService
from module_admin.service.repair_order_service import RepairOrderService
from module_admin.service.work_order_db_bridge_service import WorkOrderDbBridgeService
from module_admin.service.work_order_candidate_helper import resolve_candidate_block, resolve_effective_bom_summary
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_report_do import WorkReport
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
)
from module_admin.entity.vo.work_order_material_reservation_vo import WorkOrderMaterialReservationModel


class WorkOrderService:
    """
    工单管理服务层
    """

    @classmethod
    async def get_work_order_list_services(
        cls, db: AsyncSession, query_object: WorkOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[WorkOrderModel]:
        work_order_list_result = await WorkOrderDao.get_work_order_list(db, query_object, is_page)
        return work_order_list_result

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

        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        today_started = await cls._count_work_orders(
            db,
            [WorkOrder.is_deleted == 0, WorkOrder.actual_start_time >= today_start, WorkOrder.actual_start_time < today_end],
        )
        today_completed = await cls._count_work_orders(
            db,
            [WorkOrder.is_deleted == 0, WorkOrder.actual_end_time >= today_start, WorkOrder.actual_end_time < today_end],
        )

        report_hours = await cls._sum_work_report_hours(db, today_start, today_end)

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
                'todayStartedWorkOrders': today_started,
                'todayCompletedWorkOrders': today_completed,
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
            rollback_material_map = cls._build_material_rollback_map_from_reservations(active_reservations)
            await cls._rollback_material_stock_by_map(db, rollback_material_map)
            await WorkOrderMaterialReservationDao.release_active_by_work_order_ids(
                db,
                [int(db_work_order.id)],
                released_by=work_order_dict.get('updated_by'),
                release_reason='工单取消',
            )
        await db.commit()

    @classmethod
    async def delete_work_order_services(
        cls, db: AsyncSession, delete_work_order: DeleteWorkOrderModel, operator_id: int | None = None
    ) -> None:
        work_order_id_list = delete_work_order.ids.split(',') if delete_work_order.ids else []
        if work_order_id_list:
            order_ids = [int(work_order_id) for work_order_id in work_order_id_list]
            work_orders = await WorkOrderDao.get_work_order_list_by_ids(db, order_ids)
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
            rollback_material_map = cls._build_material_rollback_map_from_reservations(active_reservations)
            await cls._rollback_material_stock_by_map(db, rollback_material_map)
            await WorkOrderMaterialReservationDao.release_active_by_work_order_ids(
                db,
                [int(item.id) for item in work_orders if item.id is not None],
                released_by=operator_id,
                release_reason='工单删除',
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
        normalized_delete_ids = [int(item) for item in deleting_order_ids if item is not None]

        for work_order in work_orders:
            order_id = getattr(work_order, 'id', None)
            order_no = str(getattr(work_order, 'order_no', None) or '').strip()
            if order_id is None or not order_no:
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
    async def get_work_order_detail_services(cls, db: AsyncSession, work_order_id: int) -> dict[str, Any] | None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        if not work_order:
            return None
        reservations = await WorkOrderMaterialReservationDao.get_by_work_order_ids(
            db, [work_order_id], include_released=True
        )
        work_order_dict = {
            column.name: getattr(work_order, column.name)
            for column in WorkOrder.__table__.columns
        }
        work_order_dict['materialReservations'] = [
            WorkOrderMaterialReservationModel.model_validate(item).model_dump(by_alias=True)
            for item in reservations
        ]
        return work_order_dict

    @classmethod
    async def get_work_order_material_reservations_services(
        cls, db: AsyncSession, work_order_id: int, include_released: bool = True
    ) -> list[dict[str, Any]]:
        reservations = await WorkOrderMaterialReservationDao.get_by_work_order_ids(
            db, [work_order_id], include_released=include_released
        )
        return [
            WorkOrderMaterialReservationModel.model_validate(item).model_dump(by_alias=True)
            for item in reservations
        ]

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
        part_bom_map, mold_bom_map = cls._build_bom_maps_from_rows(part_boms, common_mold_boms)
        material_stock_map = await cls._build_material_stock_map(
            db, cls._collect_material_ids(part_boms, common_mold_boms)
        )

        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(
            db, [item.get('partId') for item in candidate_rows if item.get('partId')]
        )
        open_part_ids = {item.part_id for item in open_orders if not cls._is_ignored_open_work_order(item)}
        process_operations_cache: dict[int, list] = {}
        result: list[WorkOrderCandidateModel] = []
        for item in candidate_rows:
            part_id = int(item.get('partId')) if item.get('partId') is not None else None
            mold_id = int(item.get('moldId')) if item.get('moldId') is not None else None
            remaining_quantity = max(int(item.get('remainingQuantity') or 0), 0)
            process_id = item.get('processId')
            try:
                normalized_process_id = int(process_id) if process_id not in (None, '') else None
            except (TypeError, ValueError):
                normalized_process_id = None
            process_operations = []
            if normalized_process_id is not None:
                if normalized_process_id in process_operations_cache:
                    process_operations = process_operations_cache[normalized_process_id]
                else:
                    process_operations = await ProcessDao.get_process_operations(db, normalized_process_id)
                    process_operations_cache[normalized_process_id] = process_operations
            nc_program_status, nc_program_status_label = cls._resolve_nc_program_status(item, process_operations)
            has_missing_nc_program = nc_program_status == 'missing_program'
            selected_boms = cls._select_boms_for_part(part_id, mold_id, part_bom_map, mold_bom_map)
            simulated_plan_quantity = cls._calculate_simulated_plan_quantity(
                remaining_quantity=remaining_quantity,
                selected_boms=selected_boms,
                material_stock_map=material_stock_map,
            )
            selectable, block_code, block_reason = resolve_candidate_block(
                bom_count=int(item.get('bomCount') or 0),
                shortage_item_count=int(item.get('shortageItemCount') or 0),
                simulated_plan_quantity=simulated_plan_quantity,
                process_id=process_id,
                operation_count=int(item.get('operationCount') or 0),
                has_missing_nc_program=has_missing_nc_program,
                remaining_quantity=remaining_quantity,
                part_id=part_id,
                open_part_ids=open_part_ids,
            )
            if selectable and remaining_quantity > 0 and simulated_plan_quantity <= 0:
                selectable = False
                block_code = 'material_shortage'
                block_reason = '当前库存不足，无法生成'
            simulated_block_reason = None
            if remaining_quantity > 0:
                if simulated_plan_quantity <= 0:
                    simulated_block_reason = '当前库存不足，无法生成'
                elif simulated_plan_quantity < remaining_quantity:
                    simulated_block_reason = (
                        f'部分齐套：可生成{simulated_plan_quantity}个，'
                        f'剩余{remaining_quantity - simulated_plan_quantity}个待齐套'
                    )
            if selectable and not block_reason and simulated_block_reason:
                block_reason = simulated_block_reason
            result.append(
                WorkOrderCandidateModel.model_validate(
                    {
                        **item,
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
        part_boms = await BomDao.get_boms_by_part_ids(db, [int(part.id) for part in part_list if part.id is not None])
        common_mold_boms = await BomDao.get_common_boms_by_mold_ids(db, mold_ids)
        part_bom_map, mold_bom_map = cls._build_bom_maps_from_rows(part_boms, common_mold_boms)
        material_stock_map = await cls._build_material_stock_map(
            db, cls._collect_material_ids(part_boms, common_mold_boms)
        )
        available_material_stock_map = {material_id: quantity for material_id, quantity in material_stock_map.items()}

        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(db, [part.id for part in part_list])
        open_part_ids = {item.part_id for item in open_orders if not cls._is_ignored_open_work_order(item)}
        if open_part_ids:
            duplicated_parts = [part.part_name or part.part_no or str(part.id) for part in part_list if part.id in open_part_ids]
            raise ServiceException(message=f'以下零件已存在未关闭工单：{",".join(duplicated_parts)}')

        work_order_models: list[WorkOrderModel] = []
        generated_details: list[dict[str, Any]] = []
        skipped_details: list[dict[str, Any]] = []
        material_consumed_map: dict[int, Decimal] = {}
        order_material_consumed_map: dict[str, dict[int, Decimal]] = {}
        consumed_common_mold_ids: set[int] = set()
        process_operations_cache: dict[int, list] = {}

        sorted_parts = cls._sort_parts_for_generation(part_list, mold_map)
        date_prefix = datetime.now().strftime('%Y%m%d')
        current_seq = await WorkOrderDao.count_today_work_orders(db, date_prefix)
        generated_part_count = 0

        for part in sorted_parts:
            part_id = int(part.id) if part.id is not None else None
            mold_id = int(part.mold_id) if part.mold_id is not None else None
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
            if not bom_summary or int(bom_summary.get('bom_count') or 0) <= 0:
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
            simulated_plan_quantity = cls._calculate_simulated_plan_quantity(
                remaining_quantity=remaining_quantity,
                selected_boms=selected_boms,
                material_stock_map=available_material_stock_map,
            )
            if simulated_plan_quantity <= 0:
                skipped_details.append(
                    {
                        'partId': part_id,
                        'partNo': part.part_no,
                        'partName': part.part_name,
                        'remainingQuantity': remaining_quantity,
                        'reason': '物料不足，当前无法生成',
                    }
                )
                continue

            total_plan_hours = sum(float(operation.hours or 0) for operation in process_operations)
            total_reserve_hours = sum(float(operation.reserve_hours or 0) for operation in process_operations)

            per_part_material_consumed: dict[int, Decimal] = {}
            if selected_boms:
                per_part_material_consumed = cls._calculate_material_consumption_by_plan(
                    selected_boms=selected_boms,
                    remaining_quantity=remaining_quantity,
                    plan_quantity=simulated_plan_quantity,
                )
                for material_id, consumed_quantity in per_part_material_consumed.items():
                    current_available = available_material_stock_map.get(material_id, Decimal('0'))
                    next_available = current_available - consumed_quantity
                    available_material_stock_map[material_id] = next_available if next_available > 0 else Decimal('0')
                    material_consumed_map[material_id] = material_consumed_map.get(material_id, Decimal('0')) + consumed_quantity
                if part_id is not None and part_id not in part_bom_map and mold_id is not None and selected_boms:
                    consumed_common_mold_ids.add(mold_id)

            generated_part_count += 1
            current_seq += 1
            order_no = f'WO{date_prefix}{str(current_seq).zfill(4)}'
            if per_part_material_consumed:
                order_material_consumed_map[order_no] = per_part_material_consumed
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
                    required_end_time=mold.planned_end_time,
                    progress=0,
                    source_type='part_process',
                    schedule_status=0,
                    bom_version=bom_summary.get('bom_version'),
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
            raise ServiceException(message='没有生成任何工单，请检查零件工艺和齐套情况')

        db_work_orders = await WorkOrderDao.batch_add_work_order_dao(db, work_order_models)
        material_map = await cls._deduct_material_stock_by_map(db, material_consumed_map)
        reservation_models = cls._build_work_order_material_reservations(
            db_work_orders=db_work_orders,
            order_material_consumed_map=order_material_consumed_map,
            material_map=material_map,
            operator_id=operator_id,
        )
        if reservation_models:
            await WorkOrderMaterialReservationDao.batch_add(db, reservation_models)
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

    @staticmethod
    def _resolve_nc_program_status(part: Any, process_operations: list | None) -> tuple[str, str]:
        if not process_operations:
            return 'unknown', '--'
        enriched_operations = ProgramSheetCheckService.enrich_operations(part, process_operations)
        should_check_program_sheet = any(
            int(getattr(item, 'requires_program_sheet', 0) or 0) == 1
            and (getattr(item, 'program_sheet_type', None) or '') == 'nc_program'
            and (getattr(item, 'program_check_mode', None) or 'by_requirement') == 'by_requirement'
            for item in enriched_operations
        )
        if not should_check_program_sheet:
            return 'not_required', '不涉及'
        if any((getattr(item, 'operation_status', None) or '') == 'missing_program' for item in enriched_operations):
            return 'missing_program', '缺失'
        return 'ready', '齐全'

    @classmethod
    async def _build_material_stock_map(cls, db: AsyncSession, material_ids: list[int]) -> dict[int, Decimal]:
        normalized_ids = cls._unique_int_list(material_ids)
        if not normalized_ids:
            return {}
        materials = await MaterialDao.get_by_ids(db, normalized_ids)
        return {
            int(item.id): Decimal(str(item.stock_quantity or 0))
            for item in materials
            if item.id is not None and int(getattr(item, 'is_deleted', 0) or 0) != 1
        }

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
        selected_boms: list,
        material_stock_map: dict[int, Decimal],
    ) -> int:
        if remaining_quantity <= 0:
            return 0
        if not selected_boms:
            return 0

        max_quantity = remaining_quantity
        remaining_decimal = Decimal(str(remaining_quantity))
        for bom in selected_boms:
            if getattr(bom, 'material_id', None) is None:
                continue
            required_quantity = Decimal(str(getattr(bom, 'quantity', 0) or 0))
            if required_quantity <= 0:
                continue
            available_quantity = material_stock_map.get(int(bom.material_id), Decimal('0'))
            generatable = (available_quantity * remaining_decimal / required_quantity).to_integral_value(
                rounding=ROUND_FLOOR
            )
            max_quantity = min(max_quantity, int(generatable))
            if max_quantity <= 0:
                return 0
        return max_quantity if max_quantity > 0 else 0

    @classmethod
    def _calculate_material_consumption_by_plan(
        cls,
        *,
        selected_boms: list,
        remaining_quantity: int,
        plan_quantity: int,
    ) -> dict[int, Decimal]:
        if remaining_quantity <= 0 or plan_quantity <= 0:
            return {}
        remaining_decimal = Decimal(str(remaining_quantity))
        plan_decimal = Decimal(str(plan_quantity))

        result: dict[int, Decimal] = {}
        for bom in selected_boms:
            if getattr(bom, 'material_id', None) is None:
                continue
            required_quantity = Decimal(str(getattr(bom, 'quantity', 0) or 0))
            if required_quantity <= 0:
                continue
            consumed_quantity = (required_quantity * plan_decimal / remaining_decimal).quantize(
                Decimal('0.001'),
                rounding=ROUND_HALF_UP,
            )
            if consumed_quantity <= 0:
                continue
            material_id = int(bom.material_id)
            result[material_id] = result.get(material_id, Decimal('0')) + consumed_quantity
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
        order_material_consumed_map: dict[str, dict[int, Decimal]],
        material_map: dict[int, Any],
        operator_id: int | None = None,
    ) -> list[WorkOrderMaterialReservationModel]:
        if not db_work_orders or not order_material_consumed_map:
            return []

        reservation_models: list[WorkOrderMaterialReservationModel] = []
        for work_order in db_work_orders:
            order_no = getattr(work_order, 'order_no', None)
            if not order_no:
                continue
            material_consumed_map = order_material_consumed_map.get(order_no)
            if not material_consumed_map:
                continue
            work_order_id = getattr(work_order, 'id', None)
            if work_order_id is None:
                continue
            for material_id, reserved_quantity in material_consumed_map.items():
                if reserved_quantity <= 0:
                    continue
                material = material_map.get(material_id)
                reservation_models.append(
                    WorkOrderMaterialReservationModel(
                        work_order_id=int(work_order_id),
                        order_no=order_no,
                        project_no=getattr(work_order, 'project_no', None),
                        mold_id=getattr(work_order, 'mold_id', None),
                        mold_no=getattr(work_order, 'mold_no', None),
                        part_id=getattr(work_order, 'part_id', None),
                        part_no=getattr(work_order, 'part_no', None),
                        material_id=material_id,
                        material_no=getattr(material, 'material_no', None) if material else None,
                        material_name=getattr(material, 'material_name', None) if material else None,
                        reserved_quantity=float(reserved_quantity),
                        released_quantity=0,
                        reservation_status=0,
                        created_by=operator_id,
                    )
                )
        return reservation_models

    @classmethod
    def _build_material_rollback_map_from_reservations(cls, reservations: list[Any]) -> dict[int, Decimal]:
        if not reservations:
            return {}
        rollback_map: dict[int, Decimal] = {}
        for reservation in reservations:
            material_id = getattr(reservation, 'material_id', None)
            if material_id is None:
                continue
            reserved_quantity = Decimal(str(getattr(reservation, 'reserved_quantity', 0) or 0))
            released_quantity = Decimal(str(getattr(reservation, 'released_quantity', 0) or 0))
            rollback_quantity = reserved_quantity - released_quantity
            if rollback_quantity <= 0:
                continue
            normalized_material_id = int(material_id)
            rollback_map[normalized_material_id] = (
                rollback_map.get(normalized_material_id, Decimal('0')) + rollback_quantity
            )
        return rollback_map

    @classmethod
    async def _rollback_material_stock_by_map(cls, db: AsyncSession, material_rollback_map: dict[int, Decimal]) -> None:
        if not material_rollback_map:
            return

        material_ids = list(material_rollback_map.keys())
        materials = await MaterialDao.get_by_ids_for_update(db, material_ids)
        material_map = {int(item.id): item for item in materials if item.id is not None}

        for material_id, rollback_quantity in material_rollback_map.items():
            material = material_map.get(material_id)
            if not material or int(getattr(material, 'is_deleted', 0) or 0) == 1:
                raise ServiceException(message=f'物料ID[{material_id}]不存在，无法回退工单删除/取消库存')
            current_stock = Decimal(str(material.stock_quantity or 0))
            await MaterialDao.edit(
                db,
                {
                    'id': material_id,
                    'stock_quantity': current_stock + rollback_quantity,
                },
            )

    @classmethod
    async def _deduct_material_stock_by_map(
        cls, db: AsyncSession, material_consumed_map: dict[int, Decimal]
    ) -> dict[int, Any]:
        if not material_consumed_map:
            return {}

        material_ids = list(material_consumed_map.keys())
        materials = await MaterialDao.get_by_ids_for_update(db, material_ids)
        material_map = {int(item.id): item for item in materials if item.id is not None}

        for material_id, deduction_quantity in material_consumed_map.items():
            material = material_map.get(material_id)
            if not material or int(getattr(material, 'is_deleted', 0) or 0) == 1:
                raise ServiceException(message=f'物料ID[{material_id}]不存在，无法下达工单并扣减库存')
            current_stock = Decimal(str(material.stock_quantity or 0))
            if current_stock < deduction_quantity:
                material_name = material.material_name or material.material_no or str(material_id)
                raise ServiceException(
                    message=f'物料[{material_name}]库存不足，当前库存{current_stock:g}，需扣减{deduction_quantity:g}'
                )

        for material_id, deduction_quantity in material_consumed_map.items():
            material = material_map[material_id]
            current_stock = Decimal(str(material.stock_quantity or 0))
            await MaterialDao.edit(
                db,
                {
                    'id': material_id,
                    'stock_quantity': current_stock - deduction_quantity,
                },
            )
        return material_map

    @classmethod
    async def create_repair_order_from_work_order_services(
        cls, db: AsyncSession, submit_model: WorkOrderAbnormalSubmitModel, operator: dict[str, int | str | None]
    ) -> dict:
        work_order = await WorkOrderDao.get_work_order_by_id(db, submit_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        mold = await MoldDao.get_mold_by_id(db, work_order.mold_id) if work_order.mold_id else None
        if not mold or not mold.project_id:
            raise ServiceException(message='工单未关联有效项目/模具，不能发起整修单')

        repair_order = RepairOrderModel(
            project_id=mold.project_id,
            mold_id=work_order.mold_id,
            part_id=work_order.part_id,
            process_id=str(work_order.process_id) if work_order.process_id is not None else None,
            operation_id=work_order.operation_id,
            source_type='work_order',
            source_id=work_order.id,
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
        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
                'status': 2,
                'abnormal_status': 1,
                'repair_order_id': db_order.id,
                'repair_order_no': db_order.repair_no,
                'updated_by': operator.get('user_id'),
            },
        )
        await cls._create_system_notice(
            db,
            title=f'工单异常通知-{work_order.order_no}',
            content=(
                f'工单 {work_order.order_no} 已发起整修单 {db_order.repair_no}。'
                f'异常类型：{submit_model.abnormal_type or "未填写"}；'
                f'异常描述：{submit_model.abnormal_desc}。'
            ),
            create_by=str(operator.get('user_name') or 'system'),
            remark=f'异常负责人通知，责任人ID：{submit_model.responsible_user_id or ""}',
        )
        await db.commit()
        return {'repairOrderId': db_order.id, 'repairOrderNo': db_order.repair_no}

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
            raise ServiceException(message='当前工单已无待补数量，不能提交重排申请')

        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
                'status': 2,
                'abnormal_status': 4,
                'reschedule_request_status': 1,
                'reschedule_request_reason': request_model.request_reason,
                'reschedule_request_time': datetime.now(),
                'updated_by': operator_id,
            },
        )
        await cls._create_system_notice(
            db,
            title=f'工单重排申请-{work_order.order_no}',
            content=f'工单 {work_order.order_no} 已提交重排申请，原因：{request_model.request_reason}',
            create_by=str(operator_id or 'system'),
            remark='通知排产组处理',
        )
        await db.commit()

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

        related_orders = await WorkOrderDao.get_work_order_list_by_part_id(db, int(work_order.part_id))
        processed_time = datetime.now()
        for related_order in related_orders:
            if int(related_order.status or 0) == 4:
                continue
            update_data = {
                'id': related_order.id,
                'reschedule_request_status': 2,
                'reschedule_processed_time': processed_time,
                'reschedule_processed_note': handle_model.processed_note,
                'updated_by': operator_id,
            }
            if int(related_order.status or 0) not in [3, 4]:
                update_data['status'] = 2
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
        is_paused_for_reschedule = (
            int(work_order.status or 0) == 2
            and int(work_order.reschedule_request_status or 0) in [1, 2]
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
            select(WorkOrder.id, WorkOrder.order_no, WorkOrder.updated_at, WorkOrder.status, WorkOrder.schedule_status)
            .where(WorkOrder.is_deleted == 0)
            .order_by(WorkOrder.updated_at.desc().nullslast(), WorkOrder.id.desc())
            .limit(6)
        )
        report_query = (
            select(WorkReport.id, WorkReport.order_no, WorkReport.created_at, WorkReport.report_type)
            .order_by(WorkReport.created_at.desc(), WorkReport.id.desc())
            .limit(6)
        )

        order_rows = (await db.execute(order_query)).all()
        report_rows = (await db.execute(report_query)).all()

        actions: list[dict[str, Any]] = []
        for row in order_rows:
            actions.append(
                {
                    'id': f'order-{row.id}',
                    'type': 'work_order',
                    'title': f'工单 {row.order_no} 状态更新',
                    'time': row.updated_at,
                    'meta': {
                        'status': row.status,
                        'scheduleStatus': row.schedule_status,
                    },
                }
            )
        report_type_map = {1: '开工', 2: '报工', 3: '完工', 4: '暂停', 5: '质检'}
        for row in report_rows:
            actions.append(
                {
                    'id': f'report-{row.id}',
                    'type': 'work_report',
                    'title': f'工单 {row.order_no} {report_type_map.get(row.report_type, "执行")}',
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
    async def _deduct_material_stock_for_generated_work_orders(
        cls, db: AsyncSession, part_list: list, operator_id: int | None = None
    ) -> None:
        part_ids = [int(part.id) for part in part_list if getattr(part, 'id', None) is not None]
        mold_ids = [int(part.mold_id) for part in part_list if getattr(part, 'mold_id', None) is not None]
        part_boms = await BomDao.get_boms_by_part_ids(db, part_ids)
        common_mold_boms = await BomDao.get_common_boms_by_mold_ids(db, mold_ids)
        material_deduction_map = cls._build_material_deduction_map(part_list, part_boms, common_mold_boms)
        if not material_deduction_map:
            return

        materials = await MaterialDao.get_by_ids(db, list(material_deduction_map.keys()))
        material_map = {int(item.id): item for item in materials if item.id is not None}

        for material_id, deduction_quantity in material_deduction_map.items():
            material = material_map.get(material_id)
            if not material or int(getattr(material, 'is_deleted', 0) or 0) == 1:
                raise ServiceException(message=f'物料ID[{material_id}]不存在，无法下达工单并扣减库存')
            current_stock = Decimal(str(material.stock_quantity or 0))
            if current_stock < deduction_quantity:
                material_name = material.material_name or material.material_no or str(material_id)
                raise ServiceException(
                    message=f'物料[{material_name}]库存不足，当前库存 {current_stock:g}，需扣减 {deduction_quantity:g}'
                )

        for material_id, deduction_quantity in material_deduction_map.items():
            material = material_map[material_id]
            current_stock = Decimal(str(material.stock_quantity or 0))
            await MaterialDao.edit(
                db,
                {
                    'id': material_id,
                    'stock_quantity': current_stock - deduction_quantity,
                },
            )

    @staticmethod
    def _build_material_deduction_map(part_list: list, part_boms: list, common_mold_boms: list) -> dict[int, Decimal]:
        part_bom_map: dict[int, list] = {}
        for bom in part_boms:
            if bom.part_id is None or bom.material_id is None:
                continue
            part_bom_map.setdefault(int(bom.part_id), []).append(bom)

        mold_bom_map: dict[int, list] = {}
        for bom in common_mold_boms:
            if bom.mold_id is None or bom.material_id is None:
                continue
            mold_bom_map.setdefault(int(bom.mold_id), []).append(bom)

        material_deduction_map: dict[int, Decimal] = {}
        consumed_common_mold_ids: set[int] = set()

        for part in part_list:
            part_id = getattr(part, 'id', None)
            mold_id = getattr(part, 'mold_id', None)
            selected_boms = part_bom_map.get(int(part_id), []) if part_id is not None else []
            if not selected_boms and mold_id is not None and int(mold_id) not in consumed_common_mold_ids:
                selected_boms = mold_bom_map.get(int(mold_id), [])
                if selected_boms:
                    consumed_common_mold_ids.add(int(mold_id))

            for bom in selected_boms:
                material_id = int(bom.material_id)
                deduction_quantity = Decimal(str(bom.quantity or 0))
                if deduction_quantity <= 0:
                    continue
                material_deduction_map[material_id] = material_deduction_map.get(material_id, Decimal('0')) + deduction_quantity

        return material_deduction_map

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
