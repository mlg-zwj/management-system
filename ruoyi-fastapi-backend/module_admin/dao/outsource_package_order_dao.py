from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.outsource_package_order_do import OutsourcePackageOrder
from module_admin.entity.vo.outsource_package_order_vo import OutsourcePackageOrderModel


class OutsourcePackageOrderDao:
    @classmethod
    async def get_outsource_package_by_project_id(
        cls, db: AsyncSession, project_id: int
    ) -> OutsourcePackageOrder | None:
        result = await db.execute(
            select(OutsourcePackageOrder).where(
                OutsourcePackageOrder.project_id == project_id,
                OutsourcePackageOrder.is_deleted == 0,
            )
        )
        return result.scalars().first()

    @classmethod
    async def add_outsource_package_dao(
        cls, db: AsyncSession, package_order: OutsourcePackageOrderModel
    ) -> OutsourcePackageOrder:
        db_package = OutsourcePackageOrder(
            **package_order.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_package)
        await db.flush()
        return db_package

    @classmethod
    async def edit_outsource_package_dao(cls, db: AsyncSession, package_order: dict) -> None:
        await db.execute(
            update(OutsourcePackageOrder)
            .where(OutsourcePackageOrder.id == package_order.get('id'))
            .values(**package_order)
        )

    @classmethod
    async def delete_outsource_packages_by_project_ids(cls, db: AsyncSession, project_ids: list[int]) -> None:
        if not project_ids:
            return
        await db.execute(delete(OutsourcePackageOrder).where(OutsourcePackageOrder.project_id.in_(project_ids)))

    @classmethod
    async def get_latest_package_no(cls, db: AsyncSession, prefix: str) -> str | None:
        result = await db.execute(
            text(
                "SELECT package_no FROM outsource_package_order "
                "WHERE package_no LIKE :prefix ORDER BY package_no DESC LIMIT 1"
            ),
            {'prefix': f'{prefix}%'},
        )
        return result.scalar()
