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
        from module_admin.entity.vo.part_vo import PartPageQueryModel

        part_query = PartPageQueryModel(mold_id=mold_id, page_num=1, page_size=1000)
        part_list = await PartDao.get_part_list(db, part_query, is_page=False)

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
            part_id = getattr(part, 'id', None)
            part_no = getattr(part, 'part_no', None)
            part_name = getattr(part, 'part_name', None)
            process_id = getattr(part, 'process_id', None)
            process_name = getattr(part, 'process_name', None)
            total_ops = int(getattr(part, 'quantity', 0) or 0)
            completed_ops = int(getattr(part, 'completed_quantity', 0) or 0)
            progress = int((completed_ops / total_ops) * 100) if total_ops > 0 else 0
            is_complete = 1 if progress >= 100 else 0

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
