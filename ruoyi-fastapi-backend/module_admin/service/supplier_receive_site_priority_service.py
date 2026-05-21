from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.supplier_receive_site_priority_dao import SupplierReceiveSitePriorityDao
from module_admin.entity.do.supplier_receive_site_priority_do import SupplierReceiveSitePriority
from module_admin.entity.vo.receive_site_vo import (
    SupplierReceiveSitePriorityModel,
    SupplierReceiveSitePriorityPageQueryModel,
)


class SupplierReceiveSitePriorityService:
    @classmethod
    async def get_priority_list_services(
        cls, db: AsyncSession, query_object: SupplierReceiveSitePriorityPageQueryModel, is_page: bool = False
    ) -> PageModel | list[SupplierReceiveSitePriorityModel]:
        return await SupplierReceiveSitePriorityDao.get_priority_list(db, query_object, is_page)

    @classmethod
    async def add_priority_services(cls, db: AsyncSession, priority: SupplierReceiveSitePriorityModel) -> None:
        if priority.supplier_id is None or priority.receive_site_id is None:
            raise ServiceException(message='supplier id and receive site id are required')
        existing = await SupplierReceiveSitePriorityDao.get_by_supplier_and_site(
            db, priority.supplier_id, priority.receive_site_id
        )
        if existing:
            raise ServiceException(message='supplier receive site priority already exists')
        await SupplierReceiveSitePriorityDao.add_priority(db, priority)
        await db.commit()

    @classmethod
    async def edit_priority_services(cls, db: AsyncSession, priority: SupplierReceiveSitePriorityModel) -> None:
        priority_dict = priority.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        if priority.supplier_id is None or priority.receive_site_id is None:
            raise ServiceException(message='supplier id and receive site id are required')
        existing = await SupplierReceiveSitePriorityDao.get_by_supplier_and_site(
            db, priority.supplier_id, priority.receive_site_id
        )
        if existing and getattr(existing, 'id', None) != priority.id:
            raise ServiceException(message='supplier receive site priority already exists')
        await SupplierReceiveSitePriorityDao.edit_priority(db, priority_dict)
        await db.commit()

    @classmethod
    async def get_priority_detail_services(
        cls, db: AsyncSession, priority_id: int
    ) -> SupplierReceiveSitePriority | None:
        return await SupplierReceiveSitePriorityDao.get_by_id(db, priority_id)
