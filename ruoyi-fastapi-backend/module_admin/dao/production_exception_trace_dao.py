from sqlalchemy import desc, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.production_exception_trace_do import ProductionExceptionTrace


class ProductionExceptionTraceDao:
    _schema_ready = False
    _schema_ready_version = 0
    _required_schema_version = 2

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready and cls._schema_ready_version >= cls._required_schema_version:
            return
        await db.execute(
            text(
                """
            CREATE TABLE IF NOT EXISTS production_exception_trace (
                id BIGSERIAL PRIMARY KEY,
                exception_id INTEGER,
                event_type VARCHAR(50) NOT NULL,
                event_name VARCHAR(100),
                source_type VARCHAR(50),
                source_module VARCHAR(50),
                project_no VARCHAR(50),
                mold_no VARCHAR(50),
                part_no VARCHAR(100),
                related_doc_type VARCHAR(50),
                related_doc_no VARCHAR(100),
                related_doc_id BIGINT,
                related_doc_line_id BIGINT,
                affected_qty NUMERIC(12, 3),
                unit VARCHAR(20),
                batch_no VARCHAR(100),
                object_type VARCHAR(50),
                object_no VARCHAR(100),
                before_status VARCHAR(50),
                after_status VARCHAR(50),
                before_sub_status VARCHAR(50),
                after_sub_status VARCHAR(50),
                owner_dept VARCHAR(100),
                owner_user VARCHAR(100),
                operator VARCHAR(100),
                content TEXT,
                evidence TEXT,
                created_at TIMESTAMP
            )
                """
            )
        )
        await db.execute(
            text(
                """
            ALTER TABLE production_exception_trace
                ADD COLUMN IF NOT EXISTS related_doc_id BIGINT,
                ADD COLUMN IF NOT EXISTS related_doc_line_id BIGINT,
                ADD COLUMN IF NOT EXISTS affected_qty NUMERIC(12, 3),
                ADD COLUMN IF NOT EXISTS unit VARCHAR(20),
                ADD COLUMN IF NOT EXISTS batch_no VARCHAR(100),
                ADD COLUMN IF NOT EXISTS object_type VARCHAR(50),
                ADD COLUMN IF NOT EXISTS object_no VARCHAR(100)
                """
            )
        )
        await db.execute(
            text(
                """
            CREATE INDEX IF NOT EXISTS idx_pet_exception_created
            ON production_exception_trace (exception_id, created_at DESC, id DESC)
                """
            )
        )
        await db.execute(
            text(
                """
            CREATE INDEX IF NOT EXISTS idx_pet_event_created
            ON production_exception_trace (event_type, created_at DESC)
                """
            )
        )
        await db.execute(
            text(
                """
            CREATE INDEX IF NOT EXISTS idx_pet_mold_part
            ON production_exception_trace (mold_no, part_no)
                """
            )
        )
        await db.execute(
            text(
                """
            CREATE INDEX IF NOT EXISTS idx_pet_source_line
            ON production_exception_trace (related_doc_type, related_doc_id, related_doc_line_id)
                """
            )
        )
        cls._schema_ready = True
        cls._schema_ready_version = cls._required_schema_version

    @classmethod
    async def add_trace_dao(cls, db: AsyncSession, trace: ProductionExceptionTrace) -> ProductionExceptionTrace:
        await cls.ensure_schema(db)
        db_trace = trace
        db.add(db_trace)
        await db.flush()
        return db_trace

    @classmethod
    async def get_traces_by_exception_id(cls, db: AsyncSession, exception_id: int) -> list[ProductionExceptionTrace]:
        await cls.ensure_schema(db)
        return (
            await db.execute(
                select(ProductionExceptionTrace)
                .where(ProductionExceptionTrace.exception_id == exception_id)
                .order_by(desc(ProductionExceptionTrace.created_at), desc(ProductionExceptionTrace.id))
            )
        ).scalars().all()

    @classmethod
    async def get_trace_list(
        cls,
        db: AsyncSession,
        *,
        exception_id: int | None = None,
        project_no: str | None = None,
        mold_no: str | None = None,
        part_no: str | None = None,
        source_type: str | None = None,
        keyword: str | None = None,
        limit: int = 100,
    ) -> list[ProductionExceptionTrace]:
        await cls.ensure_schema(db)
        normalized_limit = max(1, min(int(limit or 100), 500))
        conditions = []
        if exception_id is not None:
            conditions.append(ProductionExceptionTrace.exception_id == int(exception_id))
        if project_no:
            conditions.append(ProductionExceptionTrace.project_no == project_no)
        if mold_no:
            conditions.append(ProductionExceptionTrace.mold_no == mold_no)
        if part_no:
            conditions.append(ProductionExceptionTrace.part_no == part_no)
        if source_type:
            conditions.append(ProductionExceptionTrace.source_type == source_type)
        if keyword:
            like = f'%{keyword}%'
            conditions.append(
                or_(
                    ProductionExceptionTrace.event_name.like(like),
                    ProductionExceptionTrace.content.like(like),
                    ProductionExceptionTrace.related_doc_no.like(like),
                    ProductionExceptionTrace.operator.like(like),
                )
            )
        return (
            await db.execute(
                select(ProductionExceptionTrace)
                .where(*conditions)
                .order_by(desc(ProductionExceptionTrace.created_at), desc(ProductionExceptionTrace.id))
                .limit(normalized_limit)
            )
        ).scalars().all()
