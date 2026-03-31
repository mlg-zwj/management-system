from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.quality_agreement_do import QualityAgreement
from module_admin.entity.vo.quality_agreement_vo import QualityAgreementModel, QualityAgreementQueryModel
from utils.page_util import PageUtil


class QualityAgreementDao:
    @classmethod
    async def get_quality_agreement_by_id(cls, db: AsyncSession, agreement_id: int) -> QualityAgreement | None:
        result = await db.execute(
            select(QualityAgreement).where(QualityAgreement.id == agreement_id, QualityAgreement.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_quality_agreement_list(
        cls, db: AsyncSession, query_object: QualityAgreementQueryModel, is_page: bool = False
    ):
        query = (
            select(QualityAgreement)
            .where(
                QualityAgreement.package_id == query_object.package_id if query_object.package_id is not None else True,
                QualityAgreement.project_id == query_object.project_id if query_object.project_id is not None else True,
                QualityAgreement.status == query_object.status if query_object.status is not None else True,
                QualityAgreement.is_deleted == 0,
            )
            .order_by(QualityAgreement.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_quality_agreement_dao(cls, db: AsyncSession, agreement: QualityAgreementModel) -> QualityAgreement:
        db_obj = QualityAgreement(**agreement.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def edit_quality_agreement_dao(cls, db: AsyncSession, agreement: dict) -> None:
        await db.execute(update(QualityAgreement).where(QualityAgreement.id == agreement.get('id')).values(**agreement))

    @classmethod
    async def get_max_agreement_no(cls, db: AsyncSession, date_str: str) -> int:
        result = await db.execute(
            select(func.count('*')).where(QualityAgreement.agreement_no.like(f'QAG{date_str}%'))
        )
        return result.scalar() or 0
