from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.vo.mold_vo import DeleteMoldModel, MoldAmountModel, MoldModel, MoldPageQueryModel


class MoldService:
    @classmethod
    async def get_mold_list_services(
        cls, db: AsyncSession, query_object: MoldPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MoldModel]:
        return await MoldDao.get_mold_list(db, query_object, is_page)

    @classmethod
    async def add_mold_services(cls, db: AsyncSession, mold: MoldModel) -> None:
        if mold.status is None:
            mold.status = 'designing'
        await cls.sync_relation_fields(db, mold)
        await MoldDao.add_mold_dao(db, mold)
        await db.commit()

    @classmethod
    async def edit_mold_services(cls, db: AsyncSession, mold: MoldModel) -> None:
        old_mold = await MoldDao.get_mold_by_id(db, mold.id)
        
        if old_mold:
            if mold.project_id is not None and mold.project_id != old_mold.project_id:
                await cls.sync_relation_fields(db, mold)
            elif mold.project_id is None:
                mold.project_no = None
            else:
                mold.project_id = old_mold.project_id
                mold.project_no = old_mold.project_no
        else:
            await cls.sync_relation_fields(db, mold)
        
        mold_dict = mold.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MoldDao.edit_mold_dao(db, mold_dict)
        await db.commit()

    @classmethod
    async def delete_mold_services(cls, db: AsyncSession, delete_mold: DeleteMoldModel) -> None:
        mold_id_list = delete_mold.ids.split(',') if delete_mold.ids else []
        if mold_id_list:
            mold_ids = [int(mold_id) for mold_id in mold_id_list]
            await PartDao.delete_parts_by_mold_ids_hard(db, mold_ids)
            await MoldDao.delete_mold_amounts_by_relation_ids(db, mold_ids=mold_ids)
            await MoldDao.delete_mold_dao(db, mold_ids)
            await db.commit()

    @classmethod
    async def get_mold_detail_services(cls, db: AsyncSession, mold_id: int) -> Mold | None:
        return await MoldDao.get_mold_by_id(db, mold_id)

    @classmethod
    async def get_mold_amount_services(cls, db: AsyncSession, mold_id: int) -> MoldAmountModel | None:
        amount = await MoldDao.get_mold_amount(db, mold_id)
        return MoldAmountModel.model_validate(amount) if amount else None

    @classmethod
    async def get_mold_amount_list_by_mold_id_services(cls, db: AsyncSession, mold_id: int) -> list[MoldAmountModel]:
        amount_list = await MoldDao.get_mold_amount_list_by_mold_id(db, mold_id)
        return [MoldAmountModel.model_validate(item) for item in amount_list]

    @classmethod
    async def get_mold_amount_list_services(cls, db: AsyncSession, project_id: int) -> list[MoldAmountModel]:
        amount_list = await MoldDao.get_mold_amount_list(db, project_id)
        return [MoldAmountModel.model_validate(item) for item in amount_list]

    @classmethod
    async def add_mold_amount_services(cls, db: AsyncSession, amount: MoldAmountModel) -> None:
        await MoldDao.add_mold_amount_dao(db, amount)
        await db.commit()

    @classmethod
    async def edit_mold_amount_services(cls, db: AsyncSession, amount: MoldAmountModel) -> None:
        amount_dict = amount.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MoldDao.edit_mold_amount_dao(db, amount_dict)
        await db.commit()

    @classmethod
    async def delete_mold_amount_services(cls, db: AsyncSession, amount_id: int) -> None:
        await MoldDao.delete_mold_amount_dao(db, amount_id)
        await db.commit()

    @classmethod
    async def sync_relation_fields(cls, db: AsyncSession, mold: MoldModel) -> None:
        if mold.project_id is None:
            mold.project_no = None
            return

        project = await ProjectDao.get_project_by_id(db, mold.project_id)
        if not project:
            raise ServiceException('关联项目不存在')

        mold.project_no = project.project_no
