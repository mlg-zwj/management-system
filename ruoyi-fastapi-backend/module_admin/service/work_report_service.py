from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.dao.work_report_dao import WorkReportDao
from module_admin.entity.do.work_report_do import WorkReport
from module_admin.entity.vo.work_report_vo import (
    MobileWorkReportSaveModel,
    WorkReportModel,
    WorkReportPageQueryModel,
    DeleteWorkReportModel,
)


class WorkReportService:
    """
    工单报工服务层
    """

    @classmethod
    async def get_work_report_list_services(
        cls, db: AsyncSession, query_object: WorkReportPageQueryModel, is_page: bool = False
    ) -> PageModel | list[WorkReportModel]:
        work_report_list_result = await WorkReportDao.get_work_report_list(db, query_object, is_page)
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
        if work_report.equipment_id is None:
            work_report.equipment_id = work_order.equipment_id
        if not work_report.equipment_name:
            work_report.equipment_name = work_order.equipment_name

        report_type = work_report.report_type or 2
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
        remaining_quantity = plan_quantity - current_completed
        if report_type in [2, 3]:
            if plan_quantity <= 0:
                raise ServiceException(message='计划数量必须大于0才可以报工')
            if remaining_quantity <= 0:
                raise ServiceException(message='当前工单已无剩余可报数量')
            if report_quantity == 0:
                report_quantity = remaining_quantity
            quality_total = qualified_quantity + unqualified_quantity
            if quality_total == 0:
                qualified_quantity = report_quantity
                quality_total = report_quantity
            if report_quantity > remaining_quantity:
                raise ServiceException(message='报工数量不能大于剩余可报数量')
            if quality_total != report_quantity:
                raise ServiceException(message='合格数量与不合格数量之和必须等于本次报工数量')
            if report_type == 3 and report_quantity != remaining_quantity:
                raise ServiceException(message='完工时，报工数量必须等于剩余可报数量')

        if report_type == 1:
            work_report.start_time = now
            update_data.update({
                'status': 1,
                'actual_start_time': work_order.actual_start_time or now,
            })
        elif report_type == 2:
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
            new_completed_quantity = current_completed + report_quantity
            if new_completed_quantity > plan_quantity:
                raise ServiceException(message='完成数量不能大于计划数量')
            update_data.update({
                'status': 3,
                'actual_start_time': work_order.actual_start_time or now,
                'actual_end_time': now,
                'completed_quantity': new_completed_quantity,
                'qualified_quantity': current_qualified + qualified_quantity,
                'unqualified_quantity': current_unqualified + unqualified_quantity,
                'actual_hours': current_actual_hours + work_hours,
                'progress': 100,
            })
            work_report.start_time = work_order.actual_start_time or now
            work_report.end_time = now
        elif report_type == 4:
            update_data.update({'status': 2})
            work_report.end_time = now
        else:
            raise ServiceException(message='不支持的报工类型')

        await WorkReportDao.add_work_report_dao(db, work_report)
        await WorkOrderDao.edit_work_order_dao(db, update_data)
        await cls._refresh_part_and_mold_status(db, work_order.part_id, work_order.mold_id)
        await cls._refresh_parent_work_order_by_rework(db, work_order)
        await db.commit()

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
            await WorkReportDao.delete_work_report_dao(db, report_ids)
            for work_order in affected_orders:
                await cls._rebuild_work_order_from_reports(db, work_order.id)
                await cls._refresh_part_and_mold_status(db, work_order.part_id, work_order.mold_id)
                await cls._refresh_parent_work_order_by_rework(db, work_order)
            await db.commit()

    @classmethod
    async def get_work_report_detail_services(cls, db: AsyncSession, work_report_id: int) -> WorkReport | None:
        work_report = await WorkReportDao.get_work_report_by_id(db, work_report_id)
        return work_report

    @classmethod
    async def get_mobile_work_report_list_services(cls, db: AsyncSession, limit: int = 50) -> list[dict[str, Any]]:
        normalized_limit = max(1, min(int(limit or 50), 200))
        return await WorkReportDao.get_mobile_work_report_list(db, normalized_limit)

    @classmethod
    async def get_mobile_work_report_order_options_services(
        cls, db: AsyncSession, query_text: str | None = None, limit: int = 12
    ) -> list[dict[str, Any]]:
        normalized_limit = max(1, min(int(limit or 12), 100))
        return await WorkReportDao.get_mobile_work_report_order_options(db, query_text, normalized_limit)

    @classmethod
    async def save_mobile_work_report_services(
        cls, db: AsyncSession, payload: MobileWorkReportSaveModel, operator_name: str
    ) -> dict[str, Any]:
        order_ref = (payload.order_ref or '').strip()
        if not order_ref:
            raise ServiceException(message='工单不能为空')

        report_type = (payload.report_type or 'complete').strip().lower()
        if report_type not in ['start', 'progress', 'complete']:
            raise ServiceException(message='不支持的报工类型')

        save_payload = {
            'report_type': report_type,
            'order_ref': order_ref,
            'resource': (payload.resource or '').strip(),
            'operator': (payload.operator or operator_name or '').strip(),
            'actual_hours': payload.actual_hours,
            'setup_hours': payload.setup_hours,
            'progress': payload.progress if payload.progress is not None else (100 if report_type == 'complete' else 0),
            'quality_result': (payload.quality_result or '').strip(),
            'part_margin_actual': payload.part_margin_actual,
            'material_hardness_actual': payload.material_hardness_actual,
            'estimated_completion': (payload.estimated_completion or '').strip() or None,
            'remark': (payload.remark or '').strip(),
        }
        result = await WorkReportDao.add_mobile_work_report_dao(db, save_payload)
        await db.commit()
        return result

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

        total_completed_quantity = sum(int(item.completed_quantity or 0) for item in work_orders)
        normalized_completed_quantity = min(int(part.quantity or 0), total_completed_quantity) if part.quantity else total_completed_quantity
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
            update_data.update({
                'part_complete': 1,
                'part_complete_date': datetime.now(),
                'status': 'assembling',
            })
        elif machining_parts > 0:
            update_data.update({
                'part_complete': 0,
                'part_complete_date': None,
                'status': 'machining',
            })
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
            Decimal(str(item.qualified_quantity or 0)) for item in reports if int(item.report_type or 0) in [2, 3]
        )
        unqualified_quantity = sum(
            Decimal(str(item.unqualified_quantity or 0)) for item in reports if int(item.report_type or 0) in [2, 3]
        )
        actual_hours = sum(
            Decimal(str(item.work_hours or 0)) for item in reports if int(item.report_type or 0) in [2, 3]
        )
        start_times = [item.start_time for item in reports if item.start_time]
        latest_report = reports[-1]
        plan_quantity = Decimal(str(work_order.plan_quantity or 0))
        latest_report_type = int(latest_report.report_type or 0)

        if latest_report_type == 3:
            status = 3
            progress = 100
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
            item for item in sibling_orders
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
