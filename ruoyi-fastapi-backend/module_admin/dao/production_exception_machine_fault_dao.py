from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.production_exception_do import ProductionException
from module_admin.entity.do.production_exception_machine_fault_do import ProductionExceptionMachineFault
from module_admin.entity.vo.production_exception_vo import ProductionExceptionMachineFaultModel


class ProductionExceptionMachineFaultDao:
    @classmethod
    async def get_machine_fault_by_exception_id(
        cls, db: AsyncSession, exception_id: int
    ) -> ProductionExceptionMachineFault | None:
        return (
            await db.execute(
                select(ProductionExceptionMachineFault).where(ProductionExceptionMachineFault.exception_id == exception_id)
            )
        ).scalars().first()

    @classmethod
    async def add_machine_fault_dao(
        cls, db: AsyncSession, detail: ProductionExceptionMachineFaultModel
    ) -> ProductionExceptionMachineFault:
        db_detail = ProductionExceptionMachineFault(**detail.model_dump(exclude={'id'}, exclude_none=True))
        db.add(db_detail)
        await db.flush()
        return db_detail

    @classmethod
    async def delete_machine_fault_by_exception_ids(cls, db: AsyncSession, exception_ids: list[int]) -> None:
        normalized_ids = [int(item) for item in exception_ids if item is not None]
        if not normalized_ids:
            return
        await db.execute(
            delete(ProductionExceptionMachineFault).where(ProductionExceptionMachineFault.exception_id.in_(normalized_ids))
        )

    @classmethod
    async def get_machine_fault_rows_by_resource_ids(
        cls, db: AsyncSession, resource_ids: list[str]
    ) -> list[tuple[ProductionExceptionMachineFault, str | None]]:
        normalized_ids = [str(item).strip() for item in resource_ids if str(item).strip()]
        if not normalized_ids:
            return []
        result = await db.execute(
            select(ProductionExceptionMachineFault, ProductionException.status)
            .join(
                ProductionException,
                ProductionException.id == ProductionExceptionMachineFault.exception_id,
                isouter=True,
            )
            .where(ProductionExceptionMachineFault.resource_id.in_(normalized_ids))
            .order_by(
                ProductionExceptionMachineFault.resource_id.asc(),
                ProductionExceptionMachineFault.fault_start_time.desc(),
                ProductionExceptionMachineFault.id.desc(),
            )
        )
        return list(result.all())
