from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.partner_dao import PartnerDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.vo.partner_vo import DeletePartnerModel, PartnerModel, PartnerPageQueryModel


class PartnerService:
    """
    Partner services.
    """

    @classmethod
    async def get_partner_list_services(
        cls, db: AsyncSession, query_object: PartnerPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartnerModel]:
        partner_list_result = await PartnerDao.get_partner_list(db, query_object, is_page)
        return partner_list_result

    @classmethod
    async def add_partner_services(cls, db: AsyncSession, partner: PartnerModel) -> None:
        await PartnerDao.add_partner_dao(db, partner)
        await db.commit()

    @classmethod
    async def edit_partner_services(cls, db: AsyncSession, partner: PartnerModel) -> None:
        partner_dict = partner.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PartnerDao.edit_partner_dao(db, partner_dict)
        await db.commit()

    @classmethod
    async def delete_partner_services(cls, db: AsyncSession, delete_partner: DeletePartnerModel) -> None:
        partner_id_list = delete_partner.ids.split(',') if delete_partner.ids else []
        if partner_id_list:
            await PartnerDao.delete_partner_dao(db, [int(partner_id) for partner_id in partner_id_list])
            await db.commit()

    @classmethod
    async def get_partner_detail_services(cls, db: AsyncSession, partner_id: int) -> Partner | None:
        partner = await PartnerDao.get_partner_by_id(db, partner_id)
        return partner
