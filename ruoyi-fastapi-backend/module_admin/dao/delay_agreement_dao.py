from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.delay_agreement_do import DelayAgreement
from module_admin.entity.vo.delay_agreement_vo import DelayAgreementModel, DelayAgreementQueryModel
from utils.page_util import PageUtil


class DelayAgreementDao:
    @classmethod
    async def get_delay_agreement_by_id(cls, db: AsyncSession, agreement_id: int) -> DelayAgreement | None:
        result = await db.execute(
            select(DelayAgreement).where(DelayAgreement.id == agreement_id, DelayAgreement.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_delay_agreement_by_delivery_change_id(
        cls, db: AsyncSession, delivery_change_id: int
    ) -> DelayAgreement | None:
        result = await db.execute(
            select(DelayAgreement).where(
                DelayAgreement.delivery_change_id == delivery_change_id,
                DelayAgreement.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def get_delay_agreement_list(cls, db: AsyncSession, query_object: DelayAgreementQueryModel, is_page: bool = False):
        query = (
            select(DelayAgreement)
            .where(
                DelayAgreement.package_id == query_object.package_id if query_object.package_id is not None else True,
                DelayAgreement.project_id == query_object.project_id if query_object.project_id is not None else True,
                DelayAgreement.status == query_object.status if query_object.status is not None else True,
                DelayAgreement.is_deleted == 0,
            )
            .order_by(DelayAgreement.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_delay_agreement_dao(cls, db: AsyncSession, agreement: DelayAgreementModel) -> DelayAgreement:
        db_obj = DelayAgreement(**agreement.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_delay_agreement_dao(cls, db: AsyncSession, agreement: dict) -> None:
        await db.execute(update(DelayAgreement).where(DelayAgreement.id == agreement.get('id')).values(**agreement))

    @classmethod
    async def get_max_agreement_no(cls, db: AsyncSession, date_str: str) -> int:
        result = await db.execute(
            select(func.count('*')).where(DelayAgreement.agreement_no.like(f'DAG{date_str}%'))
        )
        return result.scalar() or 0
