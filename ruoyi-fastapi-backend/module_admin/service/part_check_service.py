from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.part_check_dao import PartCheckRecordDao, PartCheckDetailDao
from module_admin.entity.do.part_check_do import PartCheckRecord, PartCheckDetail
from module_admin.entity.vo.part_check_vo import (
    PartCheckRecordModel,
    PartCheckRecordPageQueryModel,
    PartCheckDetailModel,
    PartCheckDetailPageQueryModel,
    DeletePartCheckRecordModel,
)


class PartCheckService:
    @classmethod
    async def get_record_list_services(cls, db: AsyncSession, query_object: PartCheckRecordPageQueryModel, is_page: bool = False) -> PageModel | list[PartCheckRecordModel]:
        return await PartCheckRecordDao.get_record_list(db, query_object, is_page)

    @classmethod
    async def get_detail_list_services(cls, db: AsyncSession, query_object: PartCheckDetailPageQueryModel, is_page: bool = False) -> PageModel | list[PartCheckDetailModel]:
        return await PartCheckDetailDao.get_detail_list(db, query_object, is_page)

    @classmethod
    async def get_record_detail_services(cls, db: AsyncSession, record_id: int) -> PartCheckRecord | None:
        return await PartCheckRecordDao.get_record_by_id(db, record_id)

    @classmethod
    async def check_part_complete_services(cls, db: AsyncSession, mold_id: int, checker_id: int, checker_name: str) -> PartCheckRecord:
        from module_admin.dao.part_dao import PartDao
        from module_admin.dao.mold_dao import MoldDao
        from module_admin.dao.work_order_dao import WorkOrderDao

        part_list = await PartDao.get_part_list_by_mold_id(db, mold_id)
        work_order_list = await WorkOrderDao.get_work_order_list_by_mold_id(db, mold_id)
        work_order_map = {}
        for work_order in work_order_list:
            part_id = getattr(work_order, 'part_id', None)
            if part_id is None:
                continue
            work_order_map.setdefault(int(part_id), []).append(work_order)

        def read_value(row, camel_key: str, snake_key: str | None = None, default=None):
            if isinstance(row, dict):
                if camel_key in row:
                    return row.get(camel_key, default)
                if snake_key and snake_key in row:
                    return row.get(snake_key, default)
                return default
            if hasattr(row, camel_key):
                return getattr(row, camel_key, default)
            if snake_key and hasattr(row, snake_key):
                return getattr(row, snake_key, default)
            return default

        def to_int(value, default=None):
            if value in [None, '']:
                return default
            try:
                return int(value)
            except (TypeError, ValueError):
                return default

        check_no = f'PC{datetime.now().strftime("%Y%m%d%H%M%S")}'
        mold = await MoldDao.get_mold_by_id(db, mold_id)

        record = PartCheckRecord(
            check_no=check_no,
            mold_id=mold_id,
            mold_no=mold.mold_no if mold else None,
            mold_name=mold.mold_name if mold else None,
            status=0,
            total_parts=len(part_list) if isinstance(part_list, list) else 0,
            complete_parts=0,
            incomplete_parts=0,
            checker_id=checker_id,
            checker_name=checker_name,
            check_time=datetime.now(),
            created_at=datetime.now(),
            created_by=checker_id
        )

        saved_record = await PartCheckRecordDao.add_record_dao(db, record)

        complete_count = 0
        incomplete_count = 0
        details = []

        for part in part_list if isinstance(part_list, list) else []:
            part_id = read_value(part, 'id')
            part_no = read_value(part, 'partNo', 'part_no')
            part_name = read_value(part, 'partName', 'part_name')
            process_id = to_int(read_value(part, 'processId', 'process_id'))
            process_name = read_value(part, 'processName', 'process_name')
            part_status = read_value(part, 'status')
            completed_quantity = int(read_value(part, 'completedQuantity', 'completed_quantity', 0) or 0)
            part_work_orders = work_order_map.get(int(part_id), []) if part_id is not None else []
            total_ops = len(part_work_orders)
            completed_ops = len([item for item in part_work_orders if int(getattr(item, 'status', 0) or 0) == 3])

            if total_ops <= 0:
                total_ops = int(read_value(part, 'quantity', None, 0) or 0)
                completed_ops = min(completed_quantity, total_ops) if total_ops > 0 else completed_quantity

            is_complete = 1 if part_status == 'completed' or (total_ops > 0 and completed_ops >= total_ops) else 0
            if is_complete == 1 and total_ops > 0:
                completed_ops = total_ops

            progress = int((completed_ops / total_ops) * 100) if total_ops > 0 else (100 if is_complete == 1 else 0)

            detail = PartCheckDetail(
                record_id=saved_record.id,
                check_no=check_no,
                part_id=part_id,
                part_no=part_no,
                part_name=part_name,
                process_id=process_id,
                process_name=process_name,
                total_operations=total_ops,
                completed_operations=completed_ops,
                progress=progress,
                is_complete=is_complete,
                created_at=datetime.now()
            )
            details.append(detail)

            if is_complete == 1:
                complete_count += 1
            else:
                incomplete_count += 1

        if details:
            await PartCheckDetailDao.add_details_dao(db, details)

        total_parts = len(details) if details else 1
        complete_rate = int((complete_count / total_parts) * 100) if total_parts > 0 else 0

        saved_record.complete_parts = complete_count
        saved_record.incomplete_parts = incomplete_count
        saved_record.complete_rate = complete_rate
        saved_record.status = 1
        saved_record.check_result = 1 if incomplete_count == 0 else 0
        saved_record.updated_at = datetime.now()

        is_complete = 1 if incomplete_count == 0 else 0
        await MoldDao.edit_mold_dao(db, {
            'id': mold_id,
            'part_complete': is_complete,
            'part_complete_date': datetime.now() if is_complete == 1 else None,
            'updated_at': datetime.now()
        })

        await db.commit()
        await db.refresh(saved_record)

        return saved_record

    @classmethod
    async def delete_record_services(cls, db: AsyncSession, delete_record: DeletePartCheckRecordModel) -> None:
        record_id_list = delete_record.ids.split(',') if delete_record.ids else []
        if record_id_list:
            for record_id in record_id_list:
                await PartCheckDetailDao.delete_detail_by_record_dao(db, int(record_id))
            await PartCheckRecordDao.delete_record_dao(db, [int(record_id) for record_id in record_id_list])
            await db.commit()
