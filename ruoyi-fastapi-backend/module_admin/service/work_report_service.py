from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.part_inventory_dao import PartInventoryDao
from module_admin.dao.production_exception_dao import ProductionExceptionDao
from module_admin.dao.warehouse_dao import WarehouseDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.dao.work_report_dao import WorkReportDao
from module_admin.entity.vo.part_inventory_vo import PartInventoryModel
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.entity.vo.work_report_vo import DeleteWorkReportModel, WorkReportModel, WorkReportPageQueryModel
from module_admin.service.part_inventory_service import PartInventoryService


class WorkReportService:
    """
    工单报工服务层
    """

    @classmethod
    async def get_work_report_list_services(
        cls, db: AsyncSession, query_object: WorkReportPageQueryModel, is_page: bool = False
    ) -> PageModel | list[WorkReportModel]:
        work_report_list_result = await WorkReportDao.get_work_report_list(db, query_object, is_page)
        if isinstance(work_report_list_result, PageModel):
            await cls._fill_snapshot_fields_for_reports(db, work_report_list_result.rows)
        else:
            await cls._fill_snapshot_fields_for_reports(db, work_report_list_result)
        return work_report_list_result

    @classmethod
    async def add_work_report_services(cls, db: AsyncSession, work_report: WorkReportModel) -> None:
        if not work_report.order_id:
            raise ServiceException(message='工单ID不能为空')

        work_order = await WorkOrderDao.get_work_order_by_id(db, work_report.order_id)
        if not work_order or work_order.is_deleted == 1:
            raise ServiceException(message='工单不存在')

        now = datetime.now()
        work_report.order_no = work_order.order_no
        work_report.mold_no = work_order.mold_no
        work_report.part_no = work_order.part_no
        work_report.part_name = work_order.part_name

        report_type = int(work_report.report_type or 1)
        report_quantity = Decimal(str(work_report.report_quantity or 0))
        qualified_quantity = Decimal(str(work_report.qualified_quantity or 0))
        unqualified_quantity = Decimal(str(work_report.unqualified_quantity or 0))
        work_hours = Decimal(str(work_report.work_hours or 0))
        if report_quantity < 0:
            raise ServiceException(message='报工数量不能小于0')
        if qualified_quantity < 0:
            raise ServiceException(message='合格数量不能小于0')
        if unqualified_quantity < 0:
            raise ServiceException(message='不合格数量不能小于0')
        if work_hours < 0:
            raise ServiceException(message='工时不能小于0')

        update_data: dict = {'id': work_order.id}

        current_completed = Decimal(str(work_order.completed_quantity or 0))
        current_qualified = Decimal(str(work_order.qualified_quantity or 0))
        current_unqualified = Decimal(str(work_order.unqualified_quantity or 0))
        current_actual_hours = Decimal(str(work_order.actual_hours or 0))
        plan_quantity = Decimal(str(work_order.plan_quantity or 0))
        remaining_finish_quantity = plan_quantity - current_completed
        pending_quality_quantity = current_completed - current_qualified - current_unqualified

        if report_type == 1:
            if int(work_order.status or 0) not in [0]:
                raise ServiceException(message='当前工单状态不允许开工')
            work_report.start_time = now
            update_data.update(
                {
                    'status': 1,
                    'actual_start_time': work_order.actual_start_time or now,
                }
            )
        elif report_type == 2:
            if int(work_order.status or 0) not in [1]:
                raise ServiceException(message='当前工单状态不允许历史报工')
            # 兼容历史“报工”记录，沿用旧逻辑处理，避免旧数据语义失真
            if plan_quantity <= 0:
                raise ServiceException(message='计划数量必须大于0才可以报工')
            if remaining_finish_quantity <= 0:
                raise ServiceException(message='当前工单已无剩余可报数量')
            if report_quantity == 0:
                report_quantity = remaining_finish_quantity
            quality_total = qualified_quantity + unqualified_quantity
            if quality_total == 0:
                qualified_quantity = report_quantity
                quality_total = report_quantity
            if report_quantity > remaining_finish_quantity:
                raise ServiceException(message='报工数量不能大于剩余可报数量')
            if quality_total != report_quantity:
                raise ServiceException(message='合格数量与不合格数量之和必须等于本次报工数量')
            new_completed_quantity = current_completed + report_quantity
            if new_completed_quantity > plan_quantity:
                raise ServiceException(message='完成数量不能大于计划数量')
            update_data.update({
                'status': 1,
                'actual_start_time': work_order.actual_start_time or now,
                'completed_quantity': new_completed_quantity,
                'qualified_quantity': current_qualified + qualified_quantity,
                'unqualified_quantity': current_unqualified + unqualified_quantity,
                'actual_hours': current_actual_hours + work_hours,
            })
            if plan_quantity > 0:
                progress = int(min(99, (new_completed_quantity / plan_quantity) * 100))
            else:
                progress = 0
            update_data['progress'] = progress
            work_report.start_time = work_order.actual_start_time or now
            work_report.end_time = now
        elif report_type == 3:
            if int(work_order.status or 0) not in [1]:
                raise ServiceException(message='只有进行中的工单可以完工')
            if plan_quantity <= 0:
                raise ServiceException(message='计划数量必须大于0才可以完工')
            if remaining_finish_quantity <= 0:
                raise ServiceException(message='当前工单已无剩余可完工数量')
            if report_quantity < 0:
                raise ServiceException(message='完工数量不能小于0')
            if report_quantity > remaining_finish_quantity:
                raise ServiceException(message='完工数量不能大于剩余待完工数量')
            # 新口径中，完工只负责登记加工完成数量，不再录入质检结果
            work_report.qualified_quantity = 0
            work_report.unqualified_quantity = 0
            new_completed_quantity = current_completed + report_quantity
            if new_completed_quantity > plan_quantity:
                raise ServiceException(message='完成数量不能大于计划数量')
            next_status = 5 if report_quantity > 0 else 3
            next_progress = (
                int(min(99, (new_completed_quantity / plan_quantity) * 100)) if plan_quantity > 0 else 0
            )
            update_data.update({
                'status': next_status,
                'actual_start_time': work_order.actual_start_time or now,
                'actual_end_time': now,
                'completed_quantity': new_completed_quantity,
                'actual_hours': current_actual_hours + work_hours,
                'progress': next_progress,
            })
            work_report.start_time = work_order.actual_start_time or now
            work_report.end_time = now
        elif report_type == 4:
            if int(work_order.status or 0) not in [1]:
                raise ServiceException(message='只有进行中的工单可以关闭')
            update_data.update({'status': 4})
            work_report.end_time = now
        elif report_type == 5:
            if int(work_order.status or 0) not in [5]:
                raise ServiceException(message='只有待质检的工单可以质检')
            if pending_quality_quantity <= 0:
                raise ServiceException(message='当前工单已无待质检数量')
            if report_quantity == 0:
                report_quantity = pending_quality_quantity
            if report_quantity <= 0:
                raise ServiceException(message='质检数量必须大于0')
            if report_quantity != pending_quality_quantity:
                raise ServiceException(message='质检数量必须等于当前待质检数量')
            quality_total = qualified_quantity + unqualified_quantity
            if quality_total <= 0:
                raise ServiceException(message='请录入合格数量或不合格数量')
            if quality_total != report_quantity:
                raise ServiceException(message='合格数量与不合格数量之和必须等于本次质检数量')
            update_data.update({
                'status': 3,
                'qualified_quantity': current_qualified + qualified_quantity,
                'unqualified_quantity': current_unqualified + unqualified_quantity,
                'progress': 100,
            })
            work_report.start_time = now
            work_report.end_time = now
        else:
            raise ServiceException(message='不支持的报工类型')

        db_work_report = await WorkReportDao.add_work_report_dao(db, work_report)
        await WorkOrderDao.edit_work_order_dao(db, update_data)
        if report_type == 5 and qualified_quantity > 0:
            await cls._create_finished_part_inventory(
                db,
                work_order=work_order,
                work_report=work_report,
                work_report_id=int(db_work_report.id),
                qualified_quantity=qualified_quantity,
            )
        if report_type == 1:
            await cls._auto_close_reschedule_exceptions_after_start(
                db,
                work_order=work_order,
                started_work_order_no=str(work_order.order_no or ''),
                handler_name=str(work_report.worker_name or '') or None,
            )
        await cls._refresh_part_and_mold_status(db, work_order.part_id, work_order.mold_id)
        await cls._refresh_parent_work_order_by_rework(db, work_order)
        await db.commit()

    @classmethod
    async def _create_finished_part_inventory(
        cls,
        db: AsyncSession,
        *,
        work_order,
        work_report: WorkReportModel,
        work_report_id: int,
        qualified_quantity: Decimal,
    ) -> None:
        warehouse_id = work_report.finished_inventory_warehouse_id
        if warehouse_id is None:
            raise ServiceException(message='质检合格后成品入库仓库不能为空')

        warehouse = await WarehouseDao.get_by_id(db, int(warehouse_id))
        if not warehouse or int(warehouse.is_deleted or 0) == 1 or int(warehouse.status or 0) != 1:
            raise ServiceException(message='成品入库仓库不存在或未启用')
        if str(getattr(warehouse, 'warehouse_kind', 'physical') or 'physical') != 'physical':
            raise ServiceException(message='成品入库只能选择实体仓库')
        if str(getattr(warehouse, 'business_scope', 'general') or 'general') not in ['part', 'general']:
            raise ServiceException(message='成品入库仓库业务用途必须允许零件库存')

        inventory_quantity = Decimal(str(work_report.finished_inventory_quantity or qualified_quantity))
        if inventory_quantity <= 0:
            raise ServiceException(message='成品入库数量必须大于0')
        if inventory_quantity > qualified_quantity:
            raise ServiceException(message='成品入库数量不能大于本次合格数量')

        inventory = PartInventoryModel(
            inventory_type='finished',
            warehouse_id=int(warehouse_id),
            project_no=getattr(work_order, 'project_no', None),
            mold_id=getattr(work_order, 'mold_id', None),
            mold_no=getattr(work_order, 'mold_no', None),
            mold_name=getattr(work_order, 'mold_name', None),
            part_id=getattr(work_order, 'part_id', None),
            part_no=getattr(work_order, 'part_no', None),
            part_name=getattr(work_order, 'part_name', None),
            quantity=float(inventory_quantity),
            unit='件',
            completed_operation_text='最终QC合格',
            completed_operation_json={
                'source': 'work_report_quality',
                'workOrderId': int(getattr(work_order, 'id', 0) or 0),
                'workOrderNo': getattr(work_order, 'order_no', None),
                'workReportId': work_report_id,
                'qualifiedQuantity': float(qualified_quantity),
                'inventoryQuantity': float(inventory_quantity),
            },
            delivery_no=None,
            source_type='production',
            source_no=getattr(work_order, 'order_no', None),
            status='qualified',
            inventory_status='available',
            quality_status='qualified',
            remark='工单最终质检合格入库',
            created_by=work_report.created_by,
            created_at=datetime.now(),
        )
        inventory.inventory_no = await PartInventoryService.generate_inventory_no(db)
        PartInventoryService._normalize_part_inventory(inventory, is_create=True)
        await PartInventoryDao.add_part_inventory_dao(db, inventory)

    @classmethod
    async def delete_work_report_services(cls, db: AsyncSession, delete_work_report: DeleteWorkReportModel) -> None:
        work_report_id_list = delete_work_report.ids.split(',') if delete_work_report.ids else []
        if work_report_id_list:
            report_ids = [int(work_report_id) for work_report_id in work_report_id_list]
            reports = await WorkReportDao.get_work_report_list_by_ids(db, report_ids)
            affected_orders = await WorkOrderDao.get_work_order_list_by_ids(
                db,
                sorted({int(report.order_id) for report in reports if report.order_id is not None}),
            )
            await PartInventoryDao.delete_finished_inventory_by_work_report_ids(db, report_ids)
            await WorkReportDao.delete_work_report_dao(db, report_ids)
            for work_order in affected_orders:
                await cls._rebuild_work_order_from_reports(db, work_order.id)
                await cls._refresh_part_and_mold_status(db, work_order.part_id, work_order.mold_id)
                await cls._refresh_parent_work_order_by_rework(db, work_order)
            await db.commit()

    @classmethod
    async def get_work_report_detail_services(cls, db: AsyncSession, work_report_id: int) -> WorkReport | None:
        work_report = await WorkReportDao.get_work_report_by_id(db, work_report_id)
        if work_report:
            await cls._fill_snapshot_fields_for_reports(db, [work_report])
        return work_report

    @classmethod
    async def _fill_snapshot_fields_for_reports(cls, db: AsyncSession, reports: list) -> None:
        if not reports:
            return

        order_ids: list[int] = []
        for report in reports:
            order_id = cls._get_report_order_id(report)
            if order_id is None or not cls._report_snapshot_missing(report):
                continue
            order_ids.append(int(order_id))
        order_ids = sorted(set(order_ids))
        if not order_ids:
            return

        work_orders = await WorkOrderDao.get_work_order_list_by_ids(db, order_ids)
        work_order_map = {int(item.id): item for item in work_orders if getattr(item, 'id', None) is not None}

        for report in reports:
            order_id = cls._get_report_order_id(report)
            if order_id is None:
                continue
            work_order = work_order_map.get(int(order_id))
            if not work_order:
                continue
            cls._set_report_field(report, 'mold_no', getattr(work_order, 'mold_no', None))
            cls._set_report_field(report, 'part_no', getattr(work_order, 'part_no', None))
            cls._set_report_field(report, 'part_name', getattr(work_order, 'part_name', None))

    @classmethod
    def _get_report_order_id(cls, report) -> int | None:
        if isinstance(report, dict):
            return report.get('orderId') or report.get('order_id')
        return getattr(report, 'order_id', None)

    @classmethod
    def _report_snapshot_missing(cls, report) -> bool:
        values = (
            cls._get_report_field(report, 'mold_no'),
            cls._get_report_field(report, 'part_no'),
            cls._get_report_field(report, 'part_name'),
        )
        return any(not str(value or '').strip() for value in values)

    @classmethod
    def _get_report_field(cls, report, field_name: str):
        if isinstance(report, dict):
            field_map = {'mold_no': 'moldNo', 'part_no': 'partNo', 'part_name': 'partName'}
            return report.get(field_map[field_name]) or report.get(field_name)
        return getattr(report, field_name, None)

    @classmethod
    def _set_report_field(cls, report, field_name: str, value) -> None:
        if value in [None, '']:
            return
        if isinstance(report, dict):
            field_map = {'mold_no': 'moldNo', 'part_no': 'partNo', 'part_name': 'partName'}
            camel_key = field_map[field_name]
            if not str(report.get(camel_key) or '').strip():
                report[camel_key] = value
            if not str(report.get(field_name) or '').strip():
                report[field_name] = value
            return
        if not str(getattr(report, field_name, '') or '').strip():
            setattr(report, field_name, value)

    @classmethod
    async def _refresh_part_and_mold_status(cls, db: AsyncSession, part_id: int | None, mold_id: int | None) -> None:
        if part_id:
            await cls._refresh_part_status(db, part_id)
        if mold_id:
            await cls._refresh_mold_status(db, mold_id)

    @classmethod
    async def _refresh_part_status(cls, db: AsyncSession, part_id: int) -> None:
        part = await PartDao.get_part_by_id(db, part_id)
        if not part:
            return

        work_orders = await WorkOrderDao.get_work_order_list_by_part_id(db, part_id)
        if not work_orders:
            await PartDao.edit_part_dao(
                db,
                {
                    'id': part.id,
                    'status': 'pending',
                    'completed_quantity': 0,
                },
            )
            return

        total_qualified_quantity = sum(int(item.qualified_quantity or 0) for item in work_orders)
        normalized_completed_quantity = min(int(part.quantity or 0), total_qualified_quantity) if part.quantity else total_qualified_quantity
        has_work_orders = len(work_orders) > 0

        part_status = 'pending'
        completed_quantity = normalized_completed_quantity
        if part.quantity and normalized_completed_quantity >= int(part.quantity or 0):
            part_status = 'completed'
            completed_quantity = part.quantity or 1
        elif has_work_orders:
            part_status = 'machining'

        await PartDao.edit_part_dao(
            db,
            {
                'id': part.id,
                'status': part_status,
                'completed_quantity': completed_quantity,
            },
        )

    @classmethod
    async def _refresh_mold_status(cls, db: AsyncSession, mold_id: int) -> None:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            return

        parts = await PartDao.get_part_list_by_mold_id(db, mold_id)
        if not parts:
            await MoldDao.edit_mold_dao(
                db,
                {
                    'id': mold.id,
                    'part_complete': 0,
                    'part_complete_date': None,
                    'status': 'designing',
                },
            )
            return

        total_parts = len(parts)
        completed_parts = len([item for item in parts if item.status == 'completed'])
        machining_parts = len([item for item in parts if item.status in ['machining', 'completed']])

        update_data = {'id': mold.id}
        if completed_parts == total_parts and total_parts > 0:
            update_data.update(
                {
                    'part_complete': 1,
                    'part_complete_date': datetime.now(),
                    'status': 'assembling',
                }
            )
        elif machining_parts > 0:
            update_data.update(
                {
                    'part_complete': 0,
                    'part_complete_date': None,
                    'status': 'machining',
                }
            )
        else:
            update_data.update({
                'part_complete': 0,
                'part_complete_date': None,
                'status': 'designing',
            })

        await MoldDao.edit_mold_dao(db, update_data)

    @classmethod
    async def _rebuild_work_order_from_reports(cls, db: AsyncSession, order_id: int) -> None:
        work_order = await WorkOrderDao.get_work_order_by_id(db, order_id)
        if not work_order or work_order.is_deleted == 1:
            return

        reports = await WorkReportDao.get_work_report_list_by_order_id(db, order_id)
        if not reports:
            await WorkOrderDao.edit_work_order_dao(
                db,
                {
                    'id': work_order.id,
                    'status': 0,
                    'completed_quantity': 0,
                    'qualified_quantity': 0,
                    'unqualified_quantity': 0,
                    'actual_hours': 0,
                    'progress': 0,
                    'actual_start_time': None,
                    'actual_end_time': None,
                },
            )
            return

        completed_quantity = sum(
            Decimal(str(item.report_quantity or 0)) for item in reports if int(item.report_type or 0) in [2, 3]
        )
        qualified_quantity = sum(
            Decimal(str(item.qualified_quantity or 0)) for item in reports if int(item.report_type or 0) in [2, 3, 5]
        )
        unqualified_quantity = sum(
            Decimal(str(item.unqualified_quantity or 0)) for item in reports if int(item.report_type or 0) in [2, 3, 5]
        )
        actual_hours = sum(
            Decimal(str(item.work_hours or 0)) for item in reports if int(item.report_type or 0) in [2, 3]
        )
        start_times = [item.start_time for item in reports if item.start_time]
        finish_end_times = [item.end_time for item in reports if int(item.report_type or 0) in [2, 3] and item.end_time]
        latest_report = reports[-1]
        plan_quantity = Decimal(str(work_order.plan_quantity or 0))
        latest_report_type = int(latest_report.report_type or 0)

        if latest_report_type == 5:
            status = 3
            progress = 100
            actual_end_time = finish_end_times[-1] if finish_end_times else None
        elif latest_report_type == 3:
            latest_report_quantity = Decimal(str(latest_report.report_quantity or 0))
            if latest_report_quantity <= 0:
                status = 3
            else:
                status = 5
            progress = int(min(99, (completed_quantity / plan_quantity) * 100)) if plan_quantity > 0 else 0
            actual_end_time = latest_report.end_time
        elif latest_report_type == 4:
            status = 2
            progress = int(min(99, (completed_quantity / plan_quantity) * 100)) if plan_quantity > 0 else 0
            actual_end_time = None
        elif latest_report_type in [1, 2]:
            status = 1
            progress = int(min(99, (completed_quantity / plan_quantity) * 100)) if plan_quantity > 0 else 0
            actual_end_time = None
        else:
            status = 0
            progress = 0
            actual_end_time = None

        await WorkOrderDao.edit_work_order_dao(
            db,
            {
                'id': work_order.id,
                'status': status,
                'completed_quantity': completed_quantity,
                'qualified_quantity': qualified_quantity,
                'unqualified_quantity': unqualified_quantity,
                'actual_hours': actual_hours,
                'progress': progress,
                'actual_start_time': start_times[0] if start_times else None,
                'actual_end_time': actual_end_time,
            },
        )

    @classmethod
    async def _refresh_parent_work_order_by_rework(cls, db: AsyncSession, work_order) -> None:
        if int(work_order.is_rework_order or 0) != 1 or not work_order.parent_order_id:
            return

        parent_order = await WorkOrderDao.get_work_order_by_id(db, int(work_order.parent_order_id))
        if not parent_order or parent_order.is_deleted == 1:
            return

        sibling_orders = await WorkOrderDao.get_work_order_list_by_part_id(db, int(work_order.part_id))
        rework_orders = [
            item
            for item in sibling_orders
            if int(item.is_rework_order or 0) == 1 and int(item.parent_order_id or 0) == int(parent_order.id)
        ]
        if not rework_orders:
            return

        all_rework_completed = all(int(item.status or 0) == 3 for item in rework_orders)
        rework_completed_quantity = sum(Decimal(str(item.completed_quantity or 0)) for item in rework_orders)
        rework_qualified_quantity = sum(Decimal(str(item.qualified_quantity or 0)) for item in rework_orders)
        rework_unqualified_quantity = sum(Decimal(str(item.unqualified_quantity or 0)) for item in rework_orders)

        update_data = {
            'id': int(parent_order.id),
            'rework_order_count': len(rework_orders),
            'rework_completed_quantity': rework_completed_quantity,
            'rework_qualified_quantity': rework_qualified_quantity,
            'rework_unqualified_quantity': rework_unqualified_quantity,
            'updated_at': datetime.now(),
        }
        if all_rework_completed:
            update_data['abnormal_status'] = 0
            if int(parent_order.status or 0) == 2:
                update_data['status'] = 0
        await WorkOrderDao.edit_work_order_dao(db, update_data)

    @classmethod
    async def _auto_close_reschedule_exceptions_after_start(
        cls,
        db: AsyncSession,
        *,
        work_order,
        started_work_order_no: str,
        handler_name: str | None = None,
    ) -> None:
        parent_order_no = str(getattr(work_order, 'parent_order_no', '') or '').strip()
        if not parent_order_no:
            return

        exceptions = await ProductionExceptionDao.get_processing_exceptions_by_work_id_and_handle_type(
            db,
            work_id=parent_order_no,
            handle_type='work_order_reschedule',
        )
        if not exceptions:
            return

        normalized_handler_name = str(handler_name or '').strip() or '系统自动处理'
        resolution_suffix = f'；新工单 {started_work_order_no} 已报开工，异常自动关闭'
        for exception_row in exceptions:
            existing_resolution = str(getattr(exception_row, 'resolution', '') or '').strip()
            next_resolution = existing_resolution or '新工单已报开工，异常自动关闭'
            if resolution_suffix not in next_resolution:
                next_resolution = f'{next_resolution}{resolution_suffix}'
            await ProductionExceptionDao.edit_production_exception_dao(
                db,
                int(exception_row.id),
                {
                    'status': 'closed',
                    'handler': normalized_handler_name,
                    'resolution': next_resolution,
                    'closed_at': datetime.now(),
                },
            )
