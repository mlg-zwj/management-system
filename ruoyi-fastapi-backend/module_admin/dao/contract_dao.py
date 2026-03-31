from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.contract_do import Contract, ContractChange, ContractPaymentPlan, PaymentRecord
from module_admin.entity.vo.contract_vo import (
    ContractChangeModel,
    ContractModel,
    ContractPageQueryModel,
    ContractPaymentPlanModel,
    PaymentRecordModel,
)
from utils.page_util import PageUtil


class ContractDao:
    @classmethod
    async def get_contract_by_id(cls, db: AsyncSession, contract_id: int) -> Contract | None:
        return (await db.execute(select(Contract).where(Contract.id == contract_id))).scalars().first()

    @classmethod
    async def get_contract_by_no(cls, db: AsyncSession, contract_no: str) -> Contract | None:
        return (await db.execute(select(Contract).where(Contract.contract_no == contract_no))).scalars().first()

    @classmethod
    async def get_contract_list_by_ids(cls, db: AsyncSession, contract_ids: list[int]) -> list[Contract]:
        if not contract_ids:
            return []
        query = select(Contract).where(Contract.id.in_(contract_ids)).order_by(Contract.id.desc())
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def get_contract_list(
        cls, db: AsyncSession, query_object: ContractPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        contract_ids = []
        ids_value = getattr(query_object, 'ids', None)
        if ids_value:
            contract_ids = [int(contract_id) for contract_id in str(ids_value).split(',') if str(contract_id).strip()]

        query = (
            select(Contract)
            .where(
                Contract.id.in_(contract_ids) if contract_ids else True,
                Contract.contract_no.like(f'%{query_object.contract_no}%') if query_object.contract_no else True,
                Contract.contract_name.like(f'%{query_object.contract_name}%') if query_object.contract_name else True,
                Contract.supplier_name.like(f'%{query_object.supplier_name}%') if query_object.supplier_name else True,
                Contract.status == query_object.status if query_object.status is not None else True,
            )
            .order_by(Contract.id.desc())
            .distinct()
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_contract_dao(cls, db: AsyncSession, contract: ContractModel) -> Contract:
        db_contract = Contract(
            **contract.model_dump(exclude={'id', 'created_at', 'updated_at', 'created_by_name'}, exclude_none=True)
        )
        if getattr(contract, 'created_by_name', None):
            db_contract.created_by_name = contract.created_by_name
        db.add(db_contract)
        await db.flush()
        return db_contract

    @classmethod
    async def edit_contract_dao(cls, db: AsyncSession, contract: dict) -> None:
        await db.execute(update(Contract).where(Contract.id == contract.get('id')).values(**contract))

    @classmethod
    async def delete_contract_dao(cls, db: AsyncSession, contract_ids: list[int]) -> None:
        await db.execute(delete(Contract).where(Contract.id.in_(contract_ids)))

    @classmethod
    async def delete_contract_relations_by_contract_ids(cls, db: AsyncSession, contract_ids: list[int]) -> None:
        if not contract_ids:
            return
        await db.execute(delete(ContractChange).where(ContractChange.contract_id.in_(contract_ids)))
        await db.execute(delete(ContractPaymentPlan).where(ContractPaymentPlan.contract_id.in_(contract_ids)))
        await db.execute(delete(PaymentRecord).where(PaymentRecord.contract_id.in_(contract_ids)))

    @classmethod
    async def get_contract_change_list(cls, db: AsyncSession, contract_id: int) -> list[ContractChange]:
        query = select(ContractChange).where(ContractChange.contract_id == contract_id).order_by(ContractChange.id.desc())
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def get_contract_change_by_id(cls, db: AsyncSession, change_id: int) -> ContractChange | None:
        query = select(ContractChange).where(ContractChange.id == change_id)
        return (await db.execute(query)).scalars().first()

    @classmethod
    async def add_contract_change_dao(cls, db: AsyncSession, change: ContractChangeModel) -> ContractChange:
        db_change = ContractChange(**change.model_dump(exclude={'id', 'created_at'}, exclude_none=True))
        db.add(db_change)
        await db.flush()
        return db_change

    @classmethod
    async def edit_contract_change_dao(cls, db: AsyncSession, change: dict) -> None:
        await db.execute(update(ContractChange).where(ContractChange.id == change.get('id')).values(**change))

    @classmethod
    async def delete_contract_change_dao(cls, db: AsyncSession, change_id: int) -> None:
        await db.execute(delete(ContractChange).where(ContractChange.id == change_id))

    @classmethod
    async def get_payment_plan_list(cls, db: AsyncSession, contract_id: int) -> list[ContractPaymentPlan]:
        query = (
            select(ContractPaymentPlan)
            .where(ContractPaymentPlan.contract_id == contract_id, ContractPaymentPlan.is_deleted == 0)
            .order_by(ContractPaymentPlan.stage_order)
        )
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def add_payment_plan_dao(cls, db: AsyncSession, plan: ContractPaymentPlanModel) -> ContractPaymentPlan:
        db_plan = ContractPaymentPlan(**plan.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_plan)
        await db.flush()
        return db_plan

    @classmethod
    async def edit_payment_plan_dao(cls, db: AsyncSession, plan: dict) -> None:
        await db.execute(update(ContractPaymentPlan).where(ContractPaymentPlan.id == plan.get('id')).values(**plan))

    @classmethod
    async def delete_payment_plan_dao(cls, db: AsyncSession, plan_id: int) -> None:
        await db.execute(update(ContractPaymentPlan).where(ContractPaymentPlan.id == plan_id).values(is_deleted=1))

    @classmethod
    async def get_payment_record_list(cls, db: AsyncSession, contract_id: int) -> list[PaymentRecord]:
        query = (
            select(PaymentRecord)
            .where(PaymentRecord.contract_id == contract_id, PaymentRecord.is_deleted == 0)
            .order_by(PaymentRecord.id.desc())
        )
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def add_payment_record_dao(cls, db: AsyncSession, record: PaymentRecordModel) -> PaymentRecord:
        db_record = PaymentRecord(
            **record.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_record)
        await db.flush()
        return db_record

    @classmethod
    async def edit_payment_record_dao(cls, db: AsyncSession, record: dict) -> None:
        await db.execute(update(PaymentRecord).where(PaymentRecord.id == record.get('id')).values(**record))

    @classmethod
    async def delete_payment_record_dao(cls, db: AsyncSession, record_id: int) -> None:
        await db.execute(update(PaymentRecord).where(PaymentRecord.id == record_id).values(is_deleted=1))
