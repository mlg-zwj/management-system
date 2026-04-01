from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.notice_dao import NoticeDao
from module_admin.entity.vo.notice_vo import NoticeModel
from module_admin.entity.vo.repair_order_vo import RepairOrderModel
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.service.design_change_service import DesignChangeService
from module_admin.service.repair_order_service import RepairOrderService
from module_admin.entity.do.work_order_do import WorkOrder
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
    async def add_work_order_services(cls, db: AsyncSession, work_order: WorkOrderModel) -> None:
        await WorkOrderDao.add_work_order_dao(db, work_order)
        await db.commit()

    @classmethod
    async def edit_work_order_services(cls, db: AsyncSession, work_order: WorkOrderModel) -> None:
        work_order_dict = work_order.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await WorkOrderDao.edit_work_order_dao(db, work_order_dict)
        await db.commit()

    @classmethod
    async def delete_work_order_services(cls, db: AsyncSession, delete_work_order: DeleteWorkOrderModel) -> None:
        work_order_id_list = delete_work_order.ids.split(',') if delete_work_order.ids else []
        if work_order_id_list:
            await WorkOrderDao.delete_work_order_dao(db, [int(work_order_id) for work_order_id in work_order_id_list])
            await db.commit()

    @classmethod
    async def get_work_order_detail_services(cls, db: AsyncSession, work_order_id: int) -> WorkOrder | None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, work_order_id)
        return work_order

    @classmethod
    async def get_work_order_candidate_list_services(
        cls, db: AsyncSession, query_object: WorkOrderCandidateQueryModel
    ) -> list[WorkOrderCandidateModel]:
        candidate_rows = await WorkOrderDao.get_work_order_candidates(db, query_object)
        if not candidate_rows:
            return []

        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(
            db, [item.get('partId') for item in candidate_rows if item.get('partId')]
        )
        open_part_ids = {item.part_id for item in open_orders}
        result: list[WorkOrderCandidateModel] = []
        for item in candidate_rows:
            selectable, block_code, block_reason = cls._resolve_candidate_block(item, open_part_ids)
            result.append(
                WorkOrderCandidateModel.model_validate(
                    {
                        **item,
                        'selectable': selectable,
                        'blockCode': block_code,
                        'blockReason': block_reason,
                    }
                )
            )
        return result

    @staticmethod
    def _resolve_candidate_block(
        item: dict[str, Any], open_part_ids: set[int | None]
    ) -> tuple[bool, str | None, str | None]:
        bom_count = int(item.get('bomCount') or 0)
        shortage_item_count = int(item.get('shortageItemCount') or 0)
        process_id = item.get('processId')
        operation_count = int(item.get('operationCount') or 0)
        part_id = item.get('partId')

        if bom_count <= 0:
            return False, 'missing_bom', '未配置BOM'
        if shortage_item_count > 0:
            return False, 'material_shortage', 'BOM存在缺料'
        if process_id in (None, ''):
            return False, 'missing_process', '未配置工艺'
        if operation_count <= 0:
            return False, 'missing_operation', '工艺未配置工序'
        if part_id in open_part_ids:
            return False, 'open_work_order', '已有未关闭工单'
        return True, None, None

    @staticmethod
    def _resolve_effective_bom_summary(
        part_id: int | None,
        mold_id: int | None,
        part_bom_summary_map: dict[int, dict],
        mold_bom_summary_map: dict[int, dict],
    ) -> dict | None:
        if part_id is not None:
            part_summary = part_bom_summary_map.get(int(part_id))
            if part_summary:
                return {**part_summary, 'bom_scope': 'part', 'bom_scope_label': '零件BOM'}
        if mold_id is not None:
            mold_summary = mold_bom_summary_map.get(int(mold_id))
            if mold_summary:
                return {**mold_summary, 'bom_scope': 'mold', 'bom_scope_label': '模具公共BOM'}
        return None

    @classmethod
    async def generate_work_order_services(
        cls, db: AsyncSession, generate_model: GenerateWorkOrderModel, operator_id: int | None = None
    ) -> dict:
        if not generate_model.part_ids:
            raise ServiceException(message='请选择需要生成工单的零件')

        part_list = await PartDao.get_part_list_by_ids(db, generate_model.part_ids)
        if not part_list:
            raise ServiceException(message='未找到可生成工单的零件')
        part_bom_summary_map = await WorkOrderDao.get_part_bom_summary_by_part_ids(
            db, [int(part.id) for part in part_list if part.id is not None]
        )
        mold_bom_summary_map = await WorkOrderDao.get_mold_bom_summary_by_mold_ids(
            db, [int(part.mold_id) for part in part_list if part.mold_id is not None]
        )

        open_orders = await WorkOrderDao.get_open_work_orders_by_part_ids(db, [part.id for part in part_list])
        open_part_ids = {item.part_id for item in open_orders}
        if open_part_ids:
            duplicated_parts = [part.part_name or part.part_no or str(part.id) for part in part_list if part.id in open_part_ids]
            raise ServiceException(message=f'以下零件已存在未关闭工单：{",".join(duplicated_parts)}')

        work_order_models: list[WorkOrderModel] = []
        date_prefix = datetime.now().strftime('%Y%m%d')
        current_seq = await WorkOrderDao.count_today_work_orders(db, date_prefix)
        generated_part_count = 0

        for part in part_list:
            if not part.process_id:
                raise ServiceException(message=f'零件[{part.part_name or part.part_no}]未绑定工艺，不能生成工单')
            try:
                process_id = int(part.process_id)
            except (TypeError, ValueError) as exc:
                raise ServiceException(message=f'零件[{part.part_name or part.part_no}]的工艺ID无效') from exc

            bom_summary = cls._resolve_effective_bom_summary(
                int(part.id) if part.id is not None else None,
                int(part.mold_id) if part.mold_id is not None else None,
                part_bom_summary_map,
                mold_bom_summary_map,
            )
            if not bom_summary or int(bom_summary.get('bom_count') or 0) <= 0:
                raise ServiceException(message=f'零件[{part.part_name or part.part_no}]未配置有效 BOM，不能生成工单')
            if int(bom_summary.get('shortage_item_count') or 0) > 0:
                raise ServiceException(message=f'零件[{part.part_name or part.part_no}]仍存在缺料，不能生成工单')

            mold = await MoldDao.get_mold_by_id(db, part.mold_id) if part.mold_id else None
            if not mold:
                raise ServiceException(message=f'零件[{part.part_name or part.part_no}]未关联有效模具')
            process_operations = await ProcessDao.get_process_operations(db, process_id)
            if not process_operations:
                raise ServiceException(message=f'零件[{part.part_name or part.part_no}]的工艺没有配置工序')

            generated_part_count += 1
            for operation in process_operations:
                current_seq += 1
                order_no = f'WO{date_prefix}{str(current_seq).zfill(4)}'
                work_order_models.append(
                    WorkOrderModel(
                        order_no=order_no,
                        mold_id=mold.id,
                        mold_no=mold.mold_no,
                        mold_name=mold.mold_name,
                        part_id=part.id,
                        part_no=part.part_no,
                        part_name=part.part_name,
                        process_id=process_id,
                        process_name=part.process_name,
                        operation_id=operation.operation_id,
                        operation_no=operation.operation_no,
                        operation_name=operation.operation_name,
                        operation_sequence=operation.sequence,
                        plan_quantity=part.quantity or mold.quantity or 1,
                        completed_quantity=0,
                        qualified_quantity=0,
                        unqualified_quantity=0,
                        status=0,
                        priority=mold.priority or 3,
                        plan_hours=float(operation.hours) if operation.hours is not None else 0,
                        required_end_time=mold.planned_end_time,
                        progress=0,
                        source_type='part_process',
                        schedule_status=0,
                        bom_version=bom_summary.get('bom_version'),
                        created_by=operator_id,
                        created_at=datetime.now(),
                    )
                )

        if not work_order_models:
            raise ServiceException(message='没有生成任何工单，请检查零件工艺配置')

        await WorkOrderDao.batch_add_work_order_dao(db, work_order_models)
        await db.commit()
        return {
            'generatedPartCount': generated_part_count,
            'generatedWorkOrderCount': len(work_order_models),
        }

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

        rework_order = WorkOrderModel(
            order_no=order_no,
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
                'status': 2 if source_order.status != 3 else source_order.status,
                'rework_order_count': int(source_order.rework_order_count or 0) + 1,
                'updated_by': operator_id,
            },
        )
        await db.commit()
        return {'reworkOrderId': db_rework_order.id, 'reworkOrderNo': db_rework_order.order_no}

    @classmethod
    async def submit_reschedule_request_services(
        cls, db: AsyncSession, request_model: WorkOrderRescheduleRequestModel, operator_id: int | None = None
    ) -> None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, request_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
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
    ) -> None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, handle_model.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        update_data = {
            'id': work_order.id,
            'reschedule_request_status': 2,
            'reschedule_processed_time': datetime.now(),
            'reschedule_processed_note': handle_model.processed_note,
            'schedule_status': 1 if handle_model.schedule_no or handle_model.schedule_batch_no else work_order.schedule_status,
            'schedule_id': handle_model.schedule_id,
            'schedule_no': handle_model.schedule_no,
            'schedule_batch_no': handle_model.schedule_batch_no,
            'schedule_version': handle_model.schedule_version,
            'equipment_id': handle_model.equipment_id,
            'equipment_no': handle_model.equipment_no,
            'equipment_name': handle_model.equipment_name,
            'worker_id': handle_model.worker_id,
            'worker_name': handle_model.worker_name,
            'plan_start_time': handle_model.plan_start_time,
            'plan_end_time': handle_model.plan_end_time,
            'conflict_flag': 0,
            'conflict_reason': None,
            'schedule_feedback_time': datetime.now() if handle_model.schedule_no or handle_model.schedule_batch_no else work_order.schedule_feedback_time,
            'updated_by': operator_id,
        }
        await WorkOrderDao.edit_work_order_dao(db, update_data)
        await db.commit()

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
