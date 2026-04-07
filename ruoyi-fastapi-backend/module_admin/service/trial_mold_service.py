from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.trial_mold_dao import DeliveryDao, TrialMoldDao
from module_admin.entity.do.trial_mold_do import Delivery, TrialMold
from module_admin.entity.vo.repair_order_vo import RepairOrderModel
from module_admin.entity.vo.trial_mold_vo import (
    DeleteDeliveryModel,
    DeleteTrialMoldModel,
    DeliveryModel,
    DeliveryPageQueryModel,
    TrialMoldCompleteModel,
    TrialMoldModel,
    TrialMoldPageQueryModel,
)
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.production_lifecycle_service import ProductionLifecycleService
from module_admin.service.repair_order_service import RepairOrderService


class TrialMoldService:
    @classmethod
    async def get_trial_mold_list_services(
        cls, db: AsyncSession, query_object: TrialMoldPageQueryModel, is_page: bool = False
    ) -> PageModel | list[TrialMoldModel]:
        return await TrialMoldDao.get_trial_mold_list(db, query_object, is_page)

    @classmethod
    async def get_trial_mold_detail_services(cls, db: AsyncSession, trial_id: int) -> TrialMold | None:
        return await TrialMoldDao.get_trial_mold_by_id(db, trial_id)

    @classmethod
    async def add_trial_mold_services(cls, db: AsyncSession, trial: TrialMoldModel, user_id: int, user_name: str) -> None:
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
            trial_result=trial.trial_result,
            trial_params=trial.trial_params,
            defect_description=trial.defect_description,
            improvement_suggestion=trial.improvement_suggestion,
            remark=trial.remark,
            created_at=datetime.now(),
            created_by=user_id,
        )
        await TrialMoldDao.add_trial_mold_dao(db, trial_entity)
        trace_operator = user_name or str(user_id)
        await MessageCenterService.create_business_trace(
            db,
            title=f'试模记录创建-{trial_no}',
            content=f'{trace_operator} 创建了试模记录 {trial_no}，当前状态为待试模。',
            module_name='试模记录',
            business_type='trial_mold',
            business_id=int(trial_entity.id),
            business_no=trial_no,
            operator_name=trace_operator,
            operation_type='create',
            operation_type_label='创建试模',
            operation_status='pending',
            operation_status_label='待试模',
            message_type='business',
        )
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
            'trial_result': trial.trial_result,
            'trial_params': trial.trial_params,
            'defect_description': trial.defect_description,
            'improvement_suggestion': trial.improvement_suggestion,
            'remark': trial.remark,
            'updated_at': datetime.now(),
            'updated_by': user_id,
        }
        await TrialMoldDao.update_trial_mold_dao(db, trial_dict)
        await db.commit()

    @classmethod
    async def start_trial_services(cls, db: AsyncSession, trial_id: int, user_id: int, user_name: str) -> None:
        trial = await TrialMoldDao.get_trial_mold_by_id(db, trial_id)
        if not trial:
            return
        trial_dict = {
            'id': trial_id,
            'status': 'running',
            'trial_by': user_id,
            'trial_by_name': user_name,
            'updated_at': datetime.now(),
        }
        await TrialMoldDao.update_trial_mold_dao(db, trial_dict)
        await ProductionLifecycleService.handle_trial_started(db, trial.mold_id)
        await MessageCenterService.create_business_trace(
            db,
            title=f'试模开始-{trial.trial_no}',
            content=f'{user_name} 开始执行试模单 {trial.trial_no}，当前状态为试模中。',
            module_name='试模记录',
            business_type='trial_mold',
            business_id=int(trial.id),
            business_no=trial.trial_no,
            operator_name=user_name,
            operation_type='start',
            operation_type_label='开始试模',
            operation_status='success',
            operation_status_label='试模中',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def complete_trial_services(
        cls,
        db: AsyncSession,
        trial_id: int,
        payload: TrialMoldCompleteModel,
        user_id: int,
        user_name: str,
    ) -> dict:
        trial = await TrialMoldDao.get_trial_mold_by_id(db, trial_id)
        if not trial:
            return {}
        status = 'completed' if payload.passed else 'failed'
        trial_dict = {
            'id': trial_id,
            'status': status,
            'trial_result': payload.trial_result,
            'remark': payload.remark or trial.remark,
            'confirm_by': user_id,
            'confirm_by_name': user_name,
            'confirm_time': datetime.now(),
            'updated_at': datetime.now(),
        }
        await TrialMoldDao.update_trial_mold_dao(db, trial_dict)
        await ProductionLifecycleService.handle_trial_completed(
            db, trial.mold_id, passed=payload.passed, trial_result=payload.trial_result
        )
        repair_result = None
        if not payload.passed:
            repair_result = await cls._create_trial_failure_repair_order(
                db, trial, payload.trial_result or payload.remark or '试模失败，需转整修处理', user_id, user_name
            )
        await MessageCenterService.create_business_trace(
            db,
            title=f'试模完成-{trial.trial_no}',
            content=(
                f'{user_name} 完成了试模单 {trial.trial_no}，结果为通过。'
                if payload.passed
                else f'{user_name} 完成了试模单 {trial.trial_no}，结果为失败。'
            ),
            module_name='试模记录',
            business_type='trial_mold',
            business_id=int(trial.id),
            business_no=trial.trial_no,
            operator_name=user_name,
            operation_type='complete',
            operation_type_label='完成试模',
            operation_status='success' if payload.passed else 'rejected',
            operation_status_label='试模成功' if payload.passed else '试模失败',
            message_type='business' if payload.passed else 'abnormal',
        )
        if repair_result and repair_result.get('repairOrderNo'):
            await MessageCenterService.create_business_trace(
                db,
                title=f'试模失败转整修-{trial.trial_no}',
                content=f'{user_name} 将试模单 {trial.trial_no} 失败结果转为整修处理，生成整修单 {repair_result.get("repairOrderNo")}。',
                module_name='试模记录',
                business_type='trial_mold',
                business_id=int(trial.id),
                business_no=trial.trial_no,
                operator_name=user_name,
                operation_type='create_repair',
                operation_type_label='转整修',
                operation_status='rejected',
                operation_status_label='已转整修',
                message_type='abnormal',
            )
        await db.commit()
        return repair_result or {}

    @classmethod
    async def delete_trial_mold_services(cls, db: AsyncSession, delete_trial: DeleteTrialMoldModel) -> None:
        trial_id_list = delete_trial.ids.split(',') if delete_trial.ids else []
        if trial_id_list:
            await TrialMoldDao.delete_trial_mold_dao(db, [int(trial_id) for trial_id in trial_id_list])
            await db.commit()

    @classmethod
    async def _create_trial_failure_repair_order(
        cls, db: AsyncSession, trial: TrialMold, reason: str, user_id: int, user_name: str
    ) -> dict:
        mold = await MoldDao.get_mold_by_id(db, int(trial.mold_id or 0))
        if not mold or not mold.project_id:
            return {}
        repair_order = RepairOrderModel(
            target_level=2,
            project_id=int(mold.project_id),
            mold_id=int(mold.id),
            abnormal_stage=5,
            abnormal_type='trial_failed',
            abnormal_desc=reason,
            priority=1,
            repair_level=1,
            remark=f'由试模单[{trial.trial_no}]自动转整修',
        )
        db_order = await RepairOrderService.add_repair_order_services(
            db,
            repair_order,
            {
                'user_id': user_id,
                'user_name': user_name,
                'dept_id': None,
                'is_admin': False,
            },
        )
        return {'repairOrderId': db_order.id, 'repairOrderNo': db_order.repair_no}


class DeliveryService:
    @classmethod
    async def get_delivery_list_services(
        cls, db: AsyncSession, query_object: DeliveryPageQueryModel, is_page: bool = False
    ) -> PageModel | list[DeliveryModel]:
        return await DeliveryDao.get_delivery_list(db, query_object, is_page)

    @classmethod
    async def get_delivery_detail_services(cls, db: AsyncSession, delivery_id: int) -> Delivery | None:
        return await DeliveryDao.get_delivery_by_id(db, delivery_id)

    @classmethod
    async def add_delivery_services(cls, db: AsyncSession, delivery: DeliveryModel, user_id: int, user_name: str) -> None:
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
            created_by=user_id,
        )
        await DeliveryDao.add_delivery_dao(db, delivery_entity)
        trace_operator = user_name or str(user_id)
        await MessageCenterService.create_business_trace(
            db,
            title=f'交付记录创建-{delivery_no}',
            content=f'{trace_operator} 创建了交付记录 {delivery_no}，当前状态为待交付。',
            module_name='交付记录',
            business_type='delivery',
            business_id=int(delivery_entity.id),
            business_no=delivery_no,
            operator_name=trace_operator,
            operation_type='create',
            operation_type_label='创建交付',
            operation_status='pending',
            operation_status_label='待交付',
            message_type='business',
        )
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
            'updated_by': user_id,
        }
        await DeliveryDao.update_delivery_dao(db, delivery_dict)
        await db.commit()

    @classmethod
    async def deliver_services(cls, db: AsyncSession, delivery_id: int, user_id: int, user_name: str) -> None:
        delivery = await DeliveryDao.get_delivery_by_id(db, delivery_id)
        if not delivery:
            return
        delivery_dict = {
            'id': delivery_id,
            'status': 'delivered',
            'delivery_by': user_id,
            'delivery_by_name': user_name,
            'updated_at': datetime.now(),
        }
        await DeliveryDao.update_delivery_dao(db, delivery_dict)
        await ProductionLifecycleService.handle_delivery_delivered(db, delivery.mold_id)
        await MessageCenterService.create_business_trace(
            db,
            title=f'交付发货-{delivery.delivery_no}',
            content=f'{user_name} 完成了交付单 {delivery.delivery_no} 的发货操作。',
            module_name='交付记录',
            business_type='delivery',
            business_id=int(delivery.id),
            business_no=delivery.delivery_no,
            operator_name=user_name,
            operation_type='deliver',
            operation_type_label='发货',
            operation_status='success',
            operation_status_label='已交付',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def receive_services(cls, db: AsyncSession, delivery_id: int, acceptance_result: int, acceptance_remark: str) -> None:
        delivery = await DeliveryDao.get_delivery_by_id(db, delivery_id)
        if not delivery:
            return
        accepted = int(acceptance_result or 0) == 1
        delivery_dict = {
            'id': delivery_id,
            'status': 'received' if accepted else 'returned',
            'acceptance_result': acceptance_result,
            'acceptance_remark': acceptance_remark,
            'receive_time': datetime.now(),
            'updated_at': datetime.now(),
        }
        await DeliveryDao.update_delivery_dao(db, delivery_dict)
        await ProductionLifecycleService.handle_delivery_received(db, delivery.mold_id, accepted=accepted)
        await MessageCenterService.create_business_trace(
            db,
            title=f'交付签收-{delivery.delivery_no}',
            content=(
                f'交付单 {delivery.delivery_no} 已完成签收。'
                if accepted
                else f'交付单 {delivery.delivery_no} 验收不合格，已退回。'
            ) + (f' 备注：{acceptance_remark}' if acceptance_remark else ''),
            module_name='交付记录',
            business_type='delivery',
            business_id=int(delivery.id),
            business_no=delivery.delivery_no,
            operator_name='系统',
            operation_type='receive',
            operation_type_label='签收' if accepted else '退回',
            operation_status='success' if accepted else 'rejected',
            operation_status_label='已签收' if accepted else '已退回',
            message_type='business' if accepted else 'abnormal',
        )
        await db.commit()

    @classmethod
    async def delete_delivery_services(cls, db: AsyncSession, delete_delivery: DeleteDeliveryModel) -> None:
        delivery_id_list = delete_delivery.ids.split(',') if delete_delivery.ids else []
        if delivery_id_list:
            await DeliveryDao.delete_delivery_dao(db, [int(delivery_id) for delivery_id in delivery_id_list])
            await db.commit()
