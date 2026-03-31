from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.trial_mold_dao import TrialMoldDao, DeliveryDao
from module_admin.entity.do.trial_mold_do import TrialMold, Delivery
from module_admin.entity.vo.trial_mold_vo import (
    TrialMoldModel,
    TrialMoldPageQueryModel,
    DeleteTrialMoldModel,
    DeliveryModel,
    DeliveryPageQueryModel,
    DeleteDeliveryModel,
)


class TrialMoldService:
    @classmethod
    async def get_trial_mold_list_services(cls, db: AsyncSession, query_object: TrialMoldPageQueryModel, is_page: bool = False) -> PageModel | list[TrialMoldModel]:
        return await TrialMoldDao.get_trial_mold_list(db, query_object, is_page)

    @classmethod
    async def get_trial_mold_detail_services(cls, db: AsyncSession, trial_id: int) -> TrialMold | None:
        return await TrialMoldDao.get_trial_mold_by_id(db, trial_id)

    @classmethod
    async def add_trial_mold_services(cls, db: AsyncSession, trial: TrialMoldModel, user_id: int) -> None:
        trial_no = f'TM{datetime.now().strftime("%Y%m%d%H%M%S")}'
        trial_entity = TrialMold(
            trial_no=trial_no,
            mold_id=trial.mold_id,
            mold_no=trial.mold_no,
            mold_name=trial.mold_name,
            trial_type=trial.trial_type,
            trial_machine=trial.trial_machine,
            trial_material=trial.trial_material,
            trial_quantity=trial.trial_quantity,
            trial_date=trial.trial_date,
            status='pending',
            trial_params=trial.trial_params,
            defect_description=trial.defect_description,
            improvement_suggestion=trial.improvement_suggestion,
            remark=trial.remark,
            created_at=datetime.now(),
            created_by=user_id
        )
        await TrialMoldDao.add_trial_mold_dao(db, trial_entity)
        await db.commit()

    @classmethod
    async def edit_trial_mold_services(cls, db: AsyncSession, trial: TrialMoldModel, user_id: int) -> None:
        trial_dict = {
            'id': trial.id,
            'trial_type': trial.trial_type,
            'trial_machine': trial.trial_machine,
            'trial_material': trial.trial_material,
            'trial_quantity': trial.trial_quantity,
            'trial_date': trial.trial_date,
            'trial_params': trial.trial_params,
            'defect_description': trial.defect_description,
            'improvement_suggestion': trial.improvement_suggestion,
            'remark': trial.remark,
            'updated_at': datetime.now(),
            'updated_by': user_id
        }
        await TrialMoldDao.update_trial_mold_dao(db, trial_dict)
        await db.commit()

    @classmethod
    async def start_trial_services(cls, db: AsyncSession, trial_id: int, user_id: int, user_name: str) -> None:
        trial_dict = {
            'id': trial_id,
            'status': 'running',
            'trial_by': user_id,
            'trial_by_name': user_name,
            'updated_at': datetime.now()
        }
        await TrialMoldDao.update_trial_mold_dao(db, trial_dict)
        await db.commit()

    @classmethod
    async def complete_trial_services(cls, db: AsyncSession, trial_id: int, user_id: int, user_name: str) -> None:
        trial_dict = {
            'id': trial_id,
            'status': 'completed',
            'confirm_by': user_id,
            'confirm_by_name': user_name,
            'confirm_time': datetime.now(),
            'updated_at': datetime.now()
        }
        await TrialMoldDao.update_trial_mold_dao(db, trial_dict)
        await db.commit()

    @classmethod
    async def delete_trial_mold_services(cls, db: AsyncSession, delete_trial: DeleteTrialMoldModel) -> None:
        trial_id_list = delete_trial.ids.split(',') if delete_trial.ids else []
        if trial_id_list:
            await TrialMoldDao.delete_trial_mold_dao(db, [int(trial_id) for trial_id in trial_id_list])
            await db.commit()


class DeliveryService:
    @classmethod
    async def get_delivery_list_services(cls, db: AsyncSession, query_object: DeliveryPageQueryModel, is_page: bool = False) -> PageModel | list[DeliveryModel]:
        return await DeliveryDao.get_delivery_list(db, query_object, is_page)

    @classmethod
    async def get_delivery_detail_services(cls, db: AsyncSession, delivery_id: int) -> Delivery | None:
        return await DeliveryDao.get_delivery_by_id(db, delivery_id)

    @classmethod
    async def add_delivery_services(cls, db: AsyncSession, delivery: DeliveryModel, user_id: int) -> None:
        delivery_no = f'DL{datetime.now().strftime("%Y%m%d%H%M%S")}'
        delivery_entity = Delivery(
            delivery_no=delivery_no,
            mold_id=delivery.mold_id,
            mold_no=delivery.mold_no,
            mold_name=delivery.mold_name,
            contract_id=delivery.contract_id,
            contract_no=delivery.contract_no,
            customer_id=delivery.customer_id,
            customer_name=delivery.customer_name,
            delivery_date=delivery.delivery_date,
            delivery_type=delivery.delivery_type,
            receiver_name=delivery.receiver_name,
            receiver_phone=delivery.receiver_phone,
            receiver_address=delivery.receiver_address,
            status='pending',
            remark=delivery.remark,
            created_at=datetime.now(),
            created_by=user_id
        )
        await DeliveryDao.add_delivery_dao(db, delivery_entity)
        await db.commit()

    @classmethod
    async def edit_delivery_services(cls, db: AsyncSession, delivery: DeliveryModel, user_id: int) -> None:
        delivery_dict = {
            'id': delivery.id,
            'delivery_date': delivery.delivery_date,
            'delivery_type': delivery.delivery_type,
            'receiver_name': delivery.receiver_name,
            'receiver_phone': delivery.receiver_phone,
            'receiver_address': delivery.receiver_address,
            'remark': delivery.remark,
            'updated_at': datetime.now(),
            'updated_by': user_id
        }
        await DeliveryDao.update_delivery_dao(db, delivery_dict)
        await db.commit()

    @classmethod
    async def deliver_services(cls, db: AsyncSession, delivery_id: int, user_id: int, user_name: str) -> None:
        delivery_dict = {
            'id': delivery_id,
            'status': 'delivered',
            'delivery_by': user_id,
            'delivery_by_name': user_name,
            'updated_at': datetime.now()
        }
        await DeliveryDao.update_delivery_dao(db, delivery_dict)
        await db.commit()

    @classmethod
    async def receive_services(cls, db: AsyncSession, delivery_id: int, acceptance_result: int, acceptance_remark: str) -> None:
        delivery_dict = {
            'id': delivery_id,
            'status': 'received',
            'acceptance_result': acceptance_result,
            'acceptance_remark': acceptance_remark,
            'receive_time': datetime.now(),
            'updated_at': datetime.now()
        }
        await DeliveryDao.update_delivery_dao(db, delivery_dict)
        await db.commit()

    @classmethod
    async def delete_delivery_services(cls, db: AsyncSession, delete_delivery: DeleteDeliveryModel) -> None:
        delivery_id_list = delete_delivery.ids.split(',') if delete_delivery.ids else []
        if delivery_id_list:
            await DeliveryDao.delete_delivery_dao(db, [int(delivery_id) for delivery_id in delivery_id_list])
            await db.commit()
