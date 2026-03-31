from typing import Any
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.production_schedule_dao import (
    ProductionScheduleDao,
    ProductionScheduleDetailDao,
    MoldForScheduleDao,
)
from module_admin.entity.do.production_schedule_do import ProductionSchedule, ProductionScheduleDetail
from module_admin.entity.vo.production_schedule_vo import (
    ProductionScheduleModel,
    ProductionSchedulePageQueryModel,
    DeleteProductionScheduleModel,
    ProductionScheduleDetailModel,
    ProductionScheduleDetailPageQueryModel,
    MoldForScheduleModel,
)


class ProductionScheduleService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: ProductionSchedulePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await ProductionScheduleDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, schedule_id: int) -> ProductionSchedule | None:
        result = await ProductionScheduleDao.get_by_id(db, schedule_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: ProductionScheduleModel) -> ProductionSchedule:
        date_str = datetime.now().strftime('%Y%m%d')
        seq = await ProductionScheduleDao.get_max_schedule_no(db, date_str)
        schedule_no = f'SC{date_str}{str(seq + 1).zfill(4)}'
        model.schedule_no = schedule_no
        model.schedule_time = datetime.now()
        result = await ProductionScheduleDao.add(db, model)
        await db.commit()
        return result

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: ProductionScheduleModel) -> None:
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'schedule_no'})
        await ProductionScheduleDao.edit(db, data)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, delete_model: DeleteProductionScheduleModel) -> None:
        id_list = delete_model.ids.split(',') if delete_model.ids else []
        if id_list:
            await ProductionScheduleDao.delete(db, [int(i) for i in id_list])
            await db.commit()

    @classmethod
    async def confirm_services(cls, db: AsyncSession, schedule_id: int) -> None:
        await ProductionScheduleDao.edit(db, {'id': schedule_id, 'status': 'confirmed'})
        await db.commit()

    @classmethod
    async def cancel_services(cls, db: AsyncSession, schedule_id: int) -> None:
        await ProductionScheduleDao.edit(db, {'id': schedule_id, 'status': 'cancelled'})
        await ProductionScheduleDetailDao.delete_by_schedule_id(db, schedule_id)
        await db.commit()


class ProductionScheduleDetailService:
    @classmethod
    async def get_list_services(
        cls, db: AsyncSession, query_object: ProductionScheduleDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        result = await ProductionScheduleDetailDao.get_list(db, query_object, is_page)
        return result

    @classmethod
    async def get_list_by_schedule_id_services(cls, db: AsyncSession, schedule_id: int) -> list[ProductionScheduleDetail]:
        result = await ProductionScheduleDetailDao.get_list_by_schedule_id(db, schedule_id)
        return result

    @classmethod
    async def get_detail_services(cls, db: AsyncSession, detail_id: int) -> ProductionScheduleDetail | None:
        result = await ProductionScheduleDetailDao.get_by_id(db, detail_id)
        return result

    @classmethod
    async def add_services(cls, db: AsyncSession, model: ProductionScheduleDetailModel) -> ProductionScheduleDetail:
        result = await ProductionScheduleDetailDao.add(db, model)
        await db.commit()
        return result

    @classmethod
    async def batch_add_services(cls, db: AsyncSession, models: list[ProductionScheduleDetailModel]) -> None:
        await ProductionScheduleDetailDao.batch_add(db, models)
        await db.commit()

    @classmethod
    async def edit_services(cls, db: AsyncSession, model: ProductionScheduleDetailModel) -> None:
        data = model.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await ProductionScheduleDetailDao.edit(db, data)
        await db.commit()

    @classmethod
    async def delete_services(cls, db: AsyncSession, ids: str) -> None:
        id_list = ids.split(',') if ids else []
        if id_list:
            await ProductionScheduleDetailDao.delete(db, [int(i) for i in id_list])
            await db.commit()

    @classmethod
    async def start_production_services(cls, db: AsyncSession, detail_id: int) -> None:
        await ProductionScheduleDetailDao.edit(db, {
            'id': detail_id,
            'status': 'started',
            'actual_start_time': datetime.now()
        })
        await db.commit()

    @classmethod
    async def complete_production_services(cls, db: AsyncSession, detail_id: int) -> None:
        await ProductionScheduleDetailDao.edit(db, {
            'id': detail_id,
            'status': 'completed',
            'actual_end_time': datetime.now()
        })
        await db.commit()


class MoldForScheduleService:
    @classmethod
    async def get_material_complete_molds_services(cls, db: AsyncSession) -> list[MoldForScheduleModel]:
        molds = await MoldForScheduleDao.get_material_complete_molds(db)
        return [MoldForScheduleModel.model_validate(m) for m in molds]
