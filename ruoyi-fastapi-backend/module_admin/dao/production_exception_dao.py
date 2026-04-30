from datetime import datetime

from sqlalchemy import case, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.production_exception_do import ProductionException
from module_admin.entity.vo.production_exception_vo import ProductionExceptionListQueryModel, ProductionExceptionModel


class ProductionExceptionDao:
    """
    生产异常数据访问层
    """

    @classmethod
    async def get_production_exception_by_id(cls, db: AsyncSession, exception_id: int) -> ProductionException | None:
        return (
            await db.execute(select(ProductionException).where(ProductionException.id == exception_id))
        ).scalars().first()

    @classmethod
    async def get_production_exception_list(
        cls, db: AsyncSession, query: ProductionExceptionListQueryModel
    ) -> list[ProductionException]:
        keyword = (query.keyword or '').strip()
        limit = max(1, min(int(query.limit or 200), 500))

        statement = (
            select(ProductionException)
            .where(
                ProductionException.type == query.type if query.type else True,
                ProductionException.level == query.level if query.level else True,
                ProductionException.status == query.status if query.status else True,
                ProductionException.status.in_(('open', 'processing')) if int(query.active_only or 0) else True,
                or_(
                    ProductionException.work_id.like(f'%{keyword}%'),
                    ProductionException.part_id.like(f'%{keyword}%'),
                    ProductionException.affected_resource.like(f'%{keyword}%'),
                    ProductionException.description.like(f'%{keyword}%'),
                    ProductionException.handler.like(f'%{keyword}%'),
                    ProductionException.resolution.like(f'%{keyword}%'),
                )
                if keyword
                else True,
            )
            .order_by(
                case(
                    (ProductionException.status == 'open', 0),
                    (ProductionException.status == 'processing', 1),
                    (ProductionException.status == 'closed', 2),
                    else_=3,
                ),
                case(
                    (ProductionException.level == 'urgent', 0),
                    (ProductionException.level == 'important', 1),
                    (ProductionException.level == 'normal', 2),
                    else_=3,
                ),
                ProductionException.lastmodified.desc(),
                ProductionException.created_at.desc(),
                ProductionException.id.desc(),
            )
            .limit(limit)
        )
        return (await db.execute(statement)).scalars().all()

    @classmethod
    async def add_production_exception_dao(
        cls, db: AsyncSession, production_exception: ProductionExceptionModel
    ) -> ProductionException:
        db_production_exception = ProductionException(**production_exception.model_dump(exclude={'id'}, exclude_none=True))
        db.add(db_production_exception)
        await db.flush()
        return db_production_exception

    @classmethod
    async def edit_production_exception_dao(cls, db: AsyncSession, exception_id: int, payload: dict) -> None:
        await db.execute(
            update(ProductionException)
            .where(ProductionException.id == exception_id)
            .values(**payload, lastmodified=datetime.now())
        )

    @classmethod
    async def delete_production_exception_dao(cls, db: AsyncSession, exception_ids: list[int]) -> None:
        normalized_ids = [int(item) for item in exception_ids if item is not None]
        if not normalized_ids:
            return
        await db.execute(delete(ProductionException).where(ProductionException.id.in_(normalized_ids)))
