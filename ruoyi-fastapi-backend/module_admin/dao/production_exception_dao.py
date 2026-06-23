from datetime import datetime

from sqlalchemy import delete, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.production_exception_do import ProductionException
from module_admin.entity.vo.production_exception_vo import ProductionExceptionListQueryModel, ProductionExceptionModel


class ProductionExceptionDao:
    """Production exception data access."""

    _schema_ready = False
    _schema_ready_version = 0
    _required_schema_version = 5

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready and cls._schema_ready_version >= cls._required_schema_version:
            return
        from config.database import async_engine

        statements = [
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS work_order_id BIGINT",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS project_no VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS mold_no VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS part_no VARCHAR(100)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS drawing_no VARCHAR(100)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS drawing_version VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS source_type VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS source_module VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS related_doc_type VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS related_doc_no VARCHAR(100)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS related_doc_id BIGINT",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS related_doc_line_id BIGINT",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS affected_qty NUMERIC(12, 3)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS unit VARCHAR(20)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS batch_no VARCHAR(100)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS object_type VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS object_no VARCHAR(100)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS owner_dept VARCHAR(100)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS owner_user VARCHAR(100)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS sub_status VARCHAR(50)",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS need_repair INTEGER",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS need_remold INTEGER",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS need_plan INTEGER",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS repair_order_id BIGINT",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS created_by BIGINT",
            "ALTER TABLE production_exception ADD COLUMN IF NOT EXISTS attachments TEXT",
            "CREATE INDEX IF NOT EXISTS idx_prod_exception_created_by ON production_exception (created_by, source_type)",
            """
            UPDATE production_exception
            SET part_no = part_id
            WHERE COALESCE(part_no, '') = ''
              AND COALESCE(part_id, '') <> ''
            """,
            "CREATE INDEX IF NOT EXISTS idx_prod_exception_mold_part ON production_exception (mold_no, part_no)",
            "CREATE INDEX IF NOT EXISTS idx_prod_exception_source_doc ON production_exception (related_doc_type, related_doc_no)",
            "CREATE INDEX IF NOT EXISTS idx_prod_exception_source_line ON production_exception (related_doc_type, related_doc_id, related_doc_line_id)",
            "CREATE INDEX IF NOT EXISTS idx_prod_exception_status_source ON production_exception (status, source_type)",
        ]
        async with async_engine.begin() as conn:
            for statement in statements:
                await conn.execute(text(statement))
            result = await conn.execute(
                text(
                    """
                    SELECT 1
                    FROM information_schema.columns
                    WHERE table_name = 'production_exception'
                      AND column_name = 'attachments'
                    """
                )
            )
            if result.first() is None:
                raise RuntimeError('production_exception.attachments column was not created')
        cls._schema_ready = True
        cls._schema_ready_version = cls._required_schema_version

    @classmethod
    async def get_production_exception_by_id(cls, db: AsyncSession, exception_id: int) -> ProductionException | None:
        await cls.ensure_schema(db)
        return (
            await db.execute(select(ProductionException).where(ProductionException.id == exception_id))
        ).scalars().first()

    @classmethod
    async def get_pending_auto_consume_exceptions(
        cls,
        db: AsyncSession,
        *,
        handle_type: str,
        limit: int = 20,
    ) -> list[ProductionException]:
        await cls.ensure_schema(db)
        normalized_limit = max(1, min(int(limit or 20), 100))
        statement = (
            select(ProductionException)
            .where(
                ProductionException.handle_type == handle_type,
                ProductionException.status == 'open',
                ProductionException.work_id.is_not(None),
                ProductionException.work_id != '',
            )
            .order_by(ProductionException.created_at.asc(), ProductionException.id.asc())
            .limit(normalized_limit)
        )
        return (await db.execute(statement)).scalars().all()

    @classmethod
    async def get_processing_exceptions_by_work_id_and_handle_type(
        cls,
        db: AsyncSession,
        *,
        work_id: str,
        handle_type: str,
    ) -> list[ProductionException]:
        await cls.ensure_schema(db)
        normalized_work_id = str(work_id or '').strip()
        if not normalized_work_id:
            return []
        statement = (
            select(ProductionException)
            .where(
                ProductionException.work_id == normalized_work_id,
                ProductionException.handle_type == handle_type,
                ProductionException.status == 'processing',
            )
            .order_by(ProductionException.created_at.desc(), ProductionException.id.desc())
        )
        return (await db.execute(statement)).scalars().all()

    @classmethod
    async def get_production_exception_list(
        cls,
        db: AsyncSession,
        query: ProductionExceptionListQueryModel,
        *,
        created_by_user_id: int | None = None,
        allowed_source_types: list[str] | None = None,
    ) -> list[ProductionException]:
        await cls.ensure_schema(db)
        keyword = (query.keyword or '').strip()
        mold_no = (query.mold_no or '').strip()
        part_no = (query.part_no or '').strip()
        limit = max(1, min(int(query.limit or 200), 500))

        statement = (
            select(ProductionException)
            .where(
                ProductionException.type == query.type if query.type else True,
                ProductionException.level == query.level if query.level else True,
                ProductionException.status == query.status if query.status else True,
                ProductionException.source_type == query.source_type if query.source_type else True,
                ProductionException.mold_no.like(f'%{mold_no}%') if mold_no else True,
                or_(ProductionException.part_no.like(f'%{part_no}%'), ProductionException.part_id.like(f'%{part_no}%')) if part_no else True,
                ProductionException.status.in_(('open', 'processing')) if int(query.active_only or 0) else True,
                or_(
                    ProductionException.work_id.like(f'%{keyword}%'),
                    ProductionException.mold_no.like(f'%{keyword}%'),
                    ProductionException.part_no.like(f'%{keyword}%'),
                    ProductionException.part_id.like(f'%{keyword}%'),
                    ProductionException.affected_resource.like(f'%{keyword}%'),
                    ProductionException.description.like(f'%{keyword}%'),
                    ProductionException.handler.like(f'%{keyword}%'),
                    ProductionException.resolution.like(f'%{keyword}%'),
                )
                if keyword
                else True,
            )
        )
        if created_by_user_id is not None:
            statement = statement.where(ProductionException.created_by == int(created_by_user_id))
        if allowed_source_types is not None:
            if not allowed_source_types:
                return []
            statement = statement.where(ProductionException.source_type.in_(allowed_source_types))
        statement = (
            statement.order_by(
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
        await cls.ensure_schema(db)
        db_production_exception = ProductionException(**production_exception.model_dump(exclude={'id'}, exclude_none=True))
        db.add(db_production_exception)
        await db.flush()
        return db_production_exception

    @classmethod
    async def edit_production_exception_dao(cls, db: AsyncSession, exception_id: int, payload: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            update(ProductionException)
            .where(ProductionException.id == exception_id)
            .values(**payload, lastmodified=datetime.now())
        )

    @classmethod
    async def claim_production_exception_for_auto_processing(
        cls,
        db: AsyncSession,
        *,
        exception_id: int,
        handle_type: str,
        handler: str,
        resolution: str,
    ) -> bool:
        await cls.ensure_schema(db)
        result = await db.execute(
            update(ProductionException)
            .where(
                ProductionException.id == exception_id,
                ProductionException.handle_type == handle_type,
                ProductionException.status == 'open',
            )
            .values(
                status='processing',
                handler=handler,
                resolution=resolution,
                lastmodified=datetime.now(),
            )
        )
        return int(result.rowcount or 0) > 0

    @classmethod
    async def delete_production_exception_dao(cls, db: AsyncSession, exception_ids: list[int]) -> None:
        await cls.ensure_schema(db)
        normalized_ids = [int(item) for item in exception_ids if item is not None]
        if not normalized_ids:
            return
        await db.execute(delete(ProductionException).where(ProductionException.id.in_(normalized_ids)))
