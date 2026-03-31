from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.quality_agreement_dao import QualityAgreementDao
from module_admin.entity.do.quality_agreement_do import QualityAgreement
from module_admin.entity.vo.quality_agreement_vo import QualityAgreementModel, QualityAgreementQueryModel


class QualityAgreementService:
    @classmethod
    async def get_quality_agreement_list_services(
        cls, db: AsyncSession, query_object: QualityAgreementQueryModel, is_page: bool = False
    ) -> PageModel | list[QualityAgreementModel]:
        return await QualityAgreementDao.get_quality_agreement_list(db, query_object, is_page)

    @classmethod
    async def add_quality_agreement_services(cls, db: AsyncSession, agreement: QualityAgreementModel) -> QualityAgreement:
        if not agreement.agreement_no:
            agreement.agreement_no = await cls.generate_agreement_no(db)
        created = await QualityAgreementDao.add_quality_agreement_dao(db, agreement)
        await db.commit()
        return created

    @classmethod
    async def edit_quality_agreement_services(cls, db: AsyncSession, agreement: QualityAgreementModel) -> None:
        payload = agreement.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await QualityAgreementDao.edit_quality_agreement_dao(db, payload)
        await db.commit()

    @classmethod
    async def generate_agreement_no(cls, db: AsyncSession) -> str:
        date_str = datetime.now().strftime('%Y%m%d')
        seq = await QualityAgreementDao.get_max_agreement_no(db, date_str)
        return f'QAG{date_str}{str(seq + 1).zfill(4)}'
