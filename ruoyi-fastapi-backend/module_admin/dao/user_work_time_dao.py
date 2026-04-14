from datetime import datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.user_work_time_do import UserWorkTime
from module_admin.entity.vo.user_work_time_vo import UserWorkTimeModel, UserWorkTimePageQueryModel
from utils.page_util import PageUtil


class UserWorkTimeDao:
    """
    人员工作时间模块数据库操作层
    """

    @classmethod
    async def get_user_work_time_by_id(cls, db: AsyncSession, work_time_id: int) -> UserWorkTime | None:
        work_time = (
            await db.execute(
                select(UserWorkTime).where(UserWorkTime.id == work_time_id, UserWorkTime.is_deleted == 0)
            )
        ).scalars().first()
        return work_time

    @classmethod
    async def get_user_work_time_list(
        cls, db: AsyncSession, query_object: UserWorkTimePageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(UserWorkTime)
            .where(
                UserWorkTime.user_id == query_object.user_id if query_object.user_id is not None else True,
                UserWorkTime.work_date >= query_object.begin_date if query_object.begin_date else True,
                UserWorkTime.work_date <= query_object.end_date if query_object.end_date else True,
                UserWorkTime.status == query_object.status if query_object.status else True,
                UserWorkTime.is_deleted == 0,
            )
            .order_by(UserWorkTime.work_date.asc(), UserWorkTime.start_time.asc(), UserWorkTime.id.asc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def get_user_work_time_list_by_user_id(cls, db: AsyncSession, user_id: int) -> list[UserWorkTime]:
        result = await db.execute(
            select(UserWorkTime)
            .where(UserWorkTime.user_id == user_id, UserWorkTime.is_deleted == 0)
            .order_by(UserWorkTime.work_date.asc(), UserWorkTime.start_time.asc(), UserWorkTime.id.asc())
        )
        return list(result.scalars().all())

    @classmethod
    async def add_user_work_time_dao(cls, db: AsyncSession, user_work_time: UserWorkTimeModel) -> UserWorkTime:
        db_user_work_time = UserWorkTime(
            **user_work_time.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_user_work_time)
        await db.flush()
        return db_user_work_time

    @classmethod
    async def edit_user_work_time_dao(cls, db: AsyncSession, user_work_time: dict[str, Any]) -> None:
        user_work_time['updated_at'] = datetime.now()
        await db.execute(
            update(UserWorkTime).where(UserWorkTime.id == user_work_time.get('id')).values(**user_work_time)
        )

    @classmethod
    async def delete_user_work_time_dao(cls, db: AsyncSession, work_time_ids: list[int]) -> None:
        await db.execute(
            update(UserWorkTime).where(UserWorkTime.id.in_(work_time_ids)).values(is_deleted=1, updated_at=datetime.now())
        )
