from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.delay_agreement_dao import DelayAgreementDao
from module_admin.entity.do.delay_agreement_do import DelayAgreement
from module_admin.entity.vo.delay_agreement_vo import DelayAgreementModel, DelayAgreementQueryModel
from module_admin.entity.vo.delivery_change_vo import DeliveryChangeModel


class DelayAgreementService:
    @classmethod
    async def get_delay_agreement_list_services(
        cls, db: AsyncSession, query_object: DelayAgreementQueryModel, is_page: bool = False
    ) -> PageModel | list[DelayAgreementModel]:
        return await DelayAgreementDao.get_delay_agreement_list(db, query_object, is_page)

    @classmethod
    async def add_delay_agreement_services(cls, db: AsyncSession, agreement: DelayAgreementModel) -> DelayAgreement:
        if not agreement.agreement_no:
            agreement.agreement_no = await cls.generate_agreement_no(db)
        created = await DelayAgreementDao.add_delay_agreement_dao(db, agreement)
        await db.commit()
        return created

    @classmethod
    async def edit_delay_agreement_services(cls, db: AsyncSession, agreement: DelayAgreementModel) -> None:
        payload = agreement.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        if payload.get('original_date') and payload.get('new_date'):
            payload['delay_days'] = (payload['new_date'] - payload['original_date']).days
        await DelayAgreementDao.edit_delay_agreement_dao(db, payload)
        await db.commit()

    @classmethod
    async def sync_by_delivery_change_services(
        cls, db: AsyncSession, delivery_change: DeliveryChangeModel, operator_id: int | None
    ) -> DelayAgreement | None:
        is_delay_change = delivery_change.change_type == 'delay' or (
            delivery_change.change_type == 'schedule' and (delivery_change.change_days or 0) > 0
        )
        if not is_delay_change:
            return None

        existed = None
        if delivery_change.id:
            existed = await DelayAgreementDao.get_delay_agreement_by_delivery_change_id(db, delivery_change.id)

        data = {
            'id': existed.id if existed else None,
            'agreement_no': existed.agreement_no if existed else await cls.generate_agreement_no(db),
            'package_id': delivery_change.package_id,
            'package_no': delivery_change.package_no,
            'project_id': delivery_change.project_id,
            'project_name': delivery_change.project_name,
            'contract_id': delivery_change.contract_id,
            'contract_no': delivery_change.contract_no,
            'delivery_change_id': delivery_change.id,
            'original_date': delivery_change.original_date,
            'new_date': delivery_change.new_date,
            'delay_days': delivery_change.change_days,
            'delay_reason': delivery_change.change_reason or delivery_change.reason or '交期变更自动生成延期协议',
            'status': 2,
            'sign_status': 1,
            'updated_by': operator_id,
            'updated_at': datetime.now(),
            'remark': delivery_change.approval_remark,
        }

        if existed:
            await DelayAgreementDao.edit_delay_agreement_dao(db, data)
            return existed

        create_model = DelayAgreementModel(
            **data,
            created_by=operator_id,
            created_at=datetime.now(),
        )
        return await DelayAgreementDao.add_delay_agreement_dao(db, create_model)

    @classmethod
    async def generate_agreement_no(cls, db: AsyncSession) -> str:
        date_str = datetime.now().strftime('%Y%m%d')
        seq = await DelayAgreementDao.get_max_agreement_no(db, date_str)
        return f'DAG{date_str}{str(seq + 1).zfill(4)}'
