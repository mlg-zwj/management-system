from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.vo.partner_vo import PartnerModel, PartnerPageQueryModel
from utils.page_util import PageUtil


class PartnerDao:
    """
    Partner database operations.
    """

    @classmethod
    async def get_partner_by_id(cls, db: AsyncSession, partner_id: int) -> Partner | None:
        partner_info = (await db.execute(select(Partner).where(Partner.id == partner_id))).scalars().first()
        return partner_info

    @classmethod
    async def list_partners_by_ids(cls, db: AsyncSession, partner_ids: list[int] | set[int]) -> list[Partner]:
        normalized_ids = [int(item) for item in partner_ids if item is not None]
        if not normalized_ids:
            return []
        rows = await db.execute(
            select(Partner).where(
                Partner.id.in_(normalized_ids),
                Partner.is_deleted == 0,
            )
        )
        return list(rows.scalars().all())

    @classmethod
    async def list_procure_suppliers_by_category(cls, db: AsyncSession, category_name: str | None) -> list[Partner]:
        rows = await db.execute(
            select(Partner)
            .where(
                Partner.partner_type == 2,
                Partner.status == 'active',
                Partner.is_deleted == 0,
                Partner.category_name.like(f'%{category_name}%') if category_name else True,
            )
            .order_by(Partner.priority.desc().nullslast(), Partner.partner_code.asc(), Partner.id.asc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def get_partner_list(
        cls, db: AsyncSession, query_object: PartnerPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        query = (
            select(Partner)
            .where(
                Partner.partner_code.like(f'%{query_object.partner_code}%') if query_object.partner_code else True,
                Partner.partner_name.like(f'%{query_object.partner_name}%') if query_object.partner_name else True,
                Partner.partner_type == query_object.partner_type if query_object.partner_type is not None else True,
                Partner.category_name.like(f'%{query_object.category_name}%')
                if getattr(query_object, 'category_name', None)
                else True,
                Partner.region_name.like(f'%{query_object.region_name}%')
                if getattr(query_object, 'region_name', None)
                else True,
                Partner.status == query_object.status if query_object.status else True,
                Partner.contact_name.like(f'%{query_object.contact_name}%') if query_object.contact_name else True,
                Partner.contact_phone.like(f'%{query_object.contact_phone}%') if query_object.contact_phone else True,
                Partner.is_deleted == 0,
            )
            .order_by(Partner.id.desc())
            .distinct()
        )
        partner_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return partner_list

    @classmethod
    async def add_partner_dao(cls, db: AsyncSession, partner: PartnerModel) -> Partner:
        db_partner = Partner(**partner.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_partner)
        await db.flush()
        return db_partner

    @classmethod
    async def edit_partner_dao(cls, db: AsyncSession, partner: dict) -> None:
        await db.execute(update(Partner).where(Partner.id == partner.get('id')).values(**partner))

    @classmethod
    async def delete_partner_dao(cls, db: AsyncSession, partner_ids: list[int]) -> None:
        await db.execute(update(Partner).where(Partner.id.in_(partner_ids)).values(is_deleted=1))
