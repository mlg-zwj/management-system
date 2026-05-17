from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.entity.do.receive_site_do import ReceiveSite
from module_admin.entity.vo.receive_site_vo import ReceiveSiteModel, ReceiveSitePageQueryModel


class ReceiveSiteService:
    @classmethod
    async def get_receive_site_list_services(
        cls, db: AsyncSession, query_object: ReceiveSitePageQueryModel, is_page: bool = False
    ) -> PageModel | list[ReceiveSiteModel]:
        return await ReceiveSiteDao.get_receive_site_list(db, query_object, is_page)

    @classmethod
    async def add_receive_site_services(cls, db: AsyncSession, site: ReceiveSiteModel) -> None:
        if site.site_code:
            existing = await ReceiveSiteDao.get_by_site_code(db, site.site_code)
            if existing:
                raise ServiceException(message='receive site code already exists')
        await ReceiveSiteDao.add_receive_site(db, site)
        await db.commit()

    @classmethod
    async def edit_receive_site_services(cls, db: AsyncSession, site: ReceiveSiteModel) -> None:
        site_dict = site.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        if site.site_code:
            existing = await ReceiveSiteDao.get_by_site_code(db, site.site_code)
            if existing and getattr(existing, 'id', None) != site.id:
                raise ServiceException(message='receive site code already exists')
        await ReceiveSiteDao.edit_receive_site(db, site_dict)
        await db.commit()

    @classmethod
    async def get_receive_site_detail_services(cls, db: AsyncSession, site_id: int) -> ReceiveSite | None:
        return await ReceiveSiteDao.get_by_id(db, site_id)
