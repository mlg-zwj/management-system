from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.user_dao import UserDao
from module_admin.dao.user_work_time_dao import UserWorkTimeDao
from module_admin.entity.do.user_work_time_do import UserWorkTime
from module_admin.entity.vo.user_vo import UserModel
from module_admin.entity.vo.user_work_time_vo import (
    DeleteUserWorkTimeModel,
    UserWorkTimeModel,
    UserWorkTimePageQueryModel,
)


class UserWorkTimeService:
    """
    人员工作时间模块服务层
    """

    @classmethod
    async def get_user_work_time_list_services(
        cls, db: AsyncSession, query_object: UserWorkTimePageQueryModel, is_page: bool = False
    ) -> list | PageModel:
        return await UserWorkTimeDao.get_user_work_time_list(db, query_object, is_page)

    @classmethod
    async def get_user_work_time_list_by_user_id_services(cls, db: AsyncSession, user_id: int) -> list[UserWorkTime]:
        return await UserWorkTimeDao.get_user_work_time_list_by_user_id(db, user_id)

    @classmethod
    async def get_user_work_time_detail_services(cls, db: AsyncSession, work_time_id: int) -> UserWorkTime | None:
        return await UserWorkTimeDao.get_user_work_time_by_id(db, work_time_id)

    @classmethod
    async def add_user_work_time_services(cls, db: AsyncSession, user_work_time: UserWorkTimeModel) -> None:
        await cls._ensure_user_exists(db, user_work_time.user_id)
        await UserWorkTimeDao.add_user_work_time_dao(db, user_work_time)
        await db.commit()

    @classmethod
    async def edit_user_work_time_services(cls, db: AsyncSession, user_work_time: UserWorkTimeModel) -> None:
        if user_work_time.id is None:
            raise ServiceException(message='人员工作时间ID不能为空')
        existed = await UserWorkTimeDao.get_user_work_time_by_id(db, int(user_work_time.id))
        if not existed:
            raise ServiceException(message='人员工作时间不存在')
        await cls._ensure_user_exists(db, user_work_time.user_id or int(existed.user_id))
        user_work_time_dict = user_work_time.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await UserWorkTimeDao.edit_user_work_time_dao(db, user_work_time_dict)
        await db.commit()

    @classmethod
    async def delete_user_work_time_services(cls, db: AsyncSession, delete_user_work_time: DeleteUserWorkTimeModel) -> None:
        work_time_id_list = delete_user_work_time.ids.split(',') if delete_user_work_time.ids else []
        if work_time_id_list:
            await UserWorkTimeDao.delete_user_work_time_dao(db, [int(work_time_id) for work_time_id in work_time_id_list])
            await db.commit()

    @classmethod
    async def _ensure_user_exists(cls, db: AsyncSession, user_id: int | None) -> None:
        if user_id is None:
            raise ServiceException(message='用户ID不能为空')
        user_info = await UserDao.get_user_basic_by_id(db, int(user_id))
        if not user_info:
            raise ServiceException(message='关联用户不存在')
