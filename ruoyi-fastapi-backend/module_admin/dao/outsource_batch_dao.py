from datetime import datetime
from typing import Any

from sqlalchemy import case, delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.do.outsource_batch_do import OutsourceBatch, OutsourceBatchItem
from module_admin.entity.do.outsource_order_do import OutsourceOrder
from module_admin.entity.vo.outsource_batch_vo import (
    OutsourceBatchItemModel,
    OutsourceBatchItemPageQueryModel,
    OutsourceBatchModel,
    OutsourceBatchPageQueryModel,
)
from utils.page_util import PageUtil


class OutsourceBatchDao:
    """
    委外批次数据库操作层
    """
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        statements = [
            """
            CREATE TABLE IF NOT EXISTS outsource_batch (
                id BIGSERIAL PRIMARY KEY,
                batch_no VARCHAR(50) NOT NULL UNIQUE,
                project_id BIGINT,
                project_no VARCHAR(50),
                mold_id BIGINT,
                mold_no VARCHAR(50),
                mold_name VARCHAR(200),
                outsource_scope VARCHAR(20) NOT NULL,
                supplier_id BIGINT,
                supplier_name VARCHAR(200),
                status SMALLINT DEFAULT 0,
                item_count BIGINT DEFAULT 0,
                total_quantity NUMERIC(14, 3) DEFAULT 0,
                total_amount NUMERIC(14, 2) DEFAULT 0,
                export_count BIGINT DEFAULT 0,
                last_export_time TIMESTAMP,
                remark TEXT,
                created_at TIMESTAMP DEFAULT now(),
                updated_at TIMESTAMP,
                is_deleted SMALLINT DEFAULT 0,
                created_by BIGINT,
                updated_by BIGINT
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS outsource_batch_item (
                id BIGSERIAL PRIMARY KEY,
                batch_id BIGINT NOT NULL,
                batch_no VARCHAR(50),
                outsource_order_id BIGINT NOT NULL,
                order_no VARCHAR(50),
                source_no VARCHAR(100),
                project_id BIGINT,
                project_no VARCHAR(50),
                mold_id BIGINT,
                mold_no VARCHAR(50),
                part_id BIGINT,
                part_no VARCHAR(50),
                part_name VARCHAR(200),
                material VARCHAR(100),
                length NUMERIC(14, 2),
                width NUMERIC(14, 2),
                height NUMERIC(14, 2),
                theoretical_weight NUMERIC(14, 3),
                heat_treatment VARCHAR(100),
                process_id BIGINT,
                process_name VARCHAR(200),
                operation_id BIGINT,
                operation_name VARCHAR(200),
                outsource_scope VARCHAR(20) NOT NULL,
                supplier_id BIGINT,
                supplier_name VARCHAR(200),
                quantity NUMERIC(10, 2),
                unit_price NUMERIC(14, 2),
                accounting_unit_price NUMERIC(14, 2),
                accounting_heat_treatment_fee NUMERIC(14, 2),
                accounting_process VARCHAR(200),
                accounting_processing_fee NUMERIC(14, 2),
                total_amount NUMERIC(14, 2),
                request_line_remark TEXT,
                required_ship_date DATE,
                required_receive_date DATE,
                sort_no BIGINT DEFAULT 0,
                remark TEXT,
                created_at TIMESTAMP DEFAULT now(),
                updated_at TIMESTAMP,
                is_deleted SMALLINT DEFAULT 0,
                created_by BIGINT,
                updated_by BIGINT
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_outsource_batch_mold_scope ON outsource_batch (mold_no, outsource_scope)",
            "CREATE INDEX IF NOT EXISTS idx_outsource_batch_status ON outsource_batch (status)",
            "CREATE INDEX IF NOT EXISTS idx_outsource_batch_item_batch ON outsource_batch_item (batch_id)",
            "CREATE INDEX IF NOT EXISTS idx_outsource_batch_item_order ON outsource_batch_item (outsource_order_id)",
            "DROP INDEX IF EXISTS uk_outsource_batch_item_active_order",
        ]
        alter_statements = [
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS material VARCHAR(100)",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS length NUMERIC(14, 2)",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS width NUMERIC(14, 2)",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS height NUMERIC(14, 2)",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS theoretical_weight NUMERIC(14, 3)",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS heat_treatment VARCHAR(100)",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS request_line_remark TEXT",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS required_ship_date DATE",
            "ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS required_receive_date DATE",
        ]
        for statement in statements:
            await db.execute(text(statement))
        for statement in alter_statements:
            await db.execute(text(statement))
        cls._schema_ready = True

    @classmethod
    async def get_outsource_batch_by_id(cls, db: AsyncSession, batch_id: int) -> OutsourceBatch | None:
        await cls.ensure_schema(db)
        result = await db.execute(
            select(OutsourceBatch).where(OutsourceBatch.id == batch_id, OutsourceBatch.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_outsource_batch_by_no(cls, db: AsyncSession, batch_no: str) -> OutsourceBatch | None:
        await cls.ensure_schema(db)
        result = await db.execute(
            select(OutsourceBatch).where(OutsourceBatch.batch_no == batch_no, OutsourceBatch.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_outsource_batch_list(
        cls, db: AsyncSession, query_object: OutsourceBatchPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await cls.ensure_schema(db)
        query = (
            select(OutsourceBatch)
            .where(
                OutsourceBatch.is_deleted == 0,
                OutsourceBatch.batch_no.like(f'%{query_object.batch_no}%') if query_object.batch_no else True,
                OutsourceBatch.project_no.like(f'%{query_object.project_no}%') if query_object.project_no else True,
                OutsourceBatch.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                OutsourceBatch.outsource_scope == query_object.outsource_scope if query_object.outsource_scope else True,
                OutsourceBatch.supplier_id == query_object.supplier_id if query_object.supplier_id is not None else True,
                OutsourceBatch.status == query_object.status if query_object.status is not None else True,
            )
            .order_by(OutsourceBatch.created_at.desc().nullslast(), OutsourceBatch.id.desc())
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_outsource_batch_dao(cls, db: AsyncSession, batch: OutsourceBatchModel) -> OutsourceBatch:
        await cls.ensure_schema(db)
        db_batch = OutsourceBatch(
            **batch.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_batch)
        await db.flush()
        return db_batch

    @classmethod
    async def edit_outsource_batch_dao(cls, db: AsyncSession, batch: dict) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            update(OutsourceBatch)
            .where(OutsourceBatch.id == batch.get('id'), OutsourceBatch.is_deleted == 0)
            .values(**batch)
        )

    @classmethod
    async def delete_outsource_batch_dao(cls, db: AsyncSession, batch_ids: list[int], updated_by: int | None = None) -> None:
        await cls.ensure_schema(db)
        await db.execute(
            delete(OutsourceBatchItem)
            .where(OutsourceBatchItem.batch_id.in_(batch_ids))
        )
        await db.execute(
            delete(OutsourceBatch)
            .where(OutsourceBatch.id.in_(batch_ids))
        )

    @classmethod
    async def refresh_batch_summary(cls, db: AsyncSession, batch_id: int) -> None:
        await cls.ensure_schema(db)
        summary = (
            await db.execute(
                select(
                    func.count(OutsourceBatchItem.id).label('item_count'),
                    func.coalesce(func.sum(OutsourceBatchItem.quantity), 0).label('total_quantity'),
                    func.coalesce(func.sum(OutsourceBatchItem.total_amount), 0).label('total_amount'),
                )
                .where(OutsourceBatchItem.batch_id == batch_id, OutsourceBatchItem.is_deleted == 0)
            )
        ).mappings().first()
        await db.execute(
            update(OutsourceBatch)
            .where(OutsourceBatch.id == batch_id)
            .values(
                item_count=summary['item_count'] if summary else 0,
                total_quantity=summary['total_quantity'] if summary else 0,
                total_amount=summary['total_amount'] if summary else 0,
            )
        )

    @classmethod
    async def mark_batch_exported(cls, db: AsyncSession, batch_id: int, updated_by: int | None = None) -> None:
        await cls.ensure_schema(db)
        await cls.mark_batches_exported(db, [batch_id], updated_by)

    @classmethod
    async def mark_batches_exported(
        cls, db: AsyncSession, batch_ids: list[int], updated_by: int | None = None
    ) -> None:
        await cls.ensure_schema(db)
        if not batch_ids:
            return
        export_time = datetime.now()
        await db.execute(
            update(OutsourceBatch)
            .where(OutsourceBatch.id.in_(batch_ids), OutsourceBatch.is_deleted == 0)
            .values(
                export_count=func.coalesce(OutsourceBatch.export_count, 0) + 1,
                last_export_time=export_time,
                status=case((OutsourceBatch.status == 0, 1), else_=OutsourceBatch.status),
                updated_by=updated_by,
                updated_at=export_time,
            )
        )

    @classmethod
    async def update_batch_status(cls, db: AsyncSession, batch_id: int, status: int, updated_by: int | None = None) -> None:
        await cls.ensure_schema(db)
        update_time = datetime.now()
        await db.execute(
            update(OutsourceBatch)
            .where(OutsourceBatch.id == batch_id, OutsourceBatch.is_deleted == 0)
            .values(status=status, updated_by=updated_by, updated_at=update_time)
        )


class OutsourceBatchItemDao:
    """
    委外批次明细数据库操作层
    """

    @classmethod
    async def get_outsource_batch_item_by_id(cls, db: AsyncSession, item_id: int) -> OutsourceBatchItem | None:
        await OutsourceBatchDao.ensure_schema(db)
        result = await db.execute(
            select(OutsourceBatchItem).where(OutsourceBatchItem.id == item_id, OutsourceBatchItem.is_deleted == 0)
        )
        return result.scalars().first()

    @classmethod
    async def get_outsource_batch_item_list(
        cls, db: AsyncSession, query_object: OutsourceBatchItemPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        await OutsourceBatchDao.ensure_schema(db)
        query = (
            select(OutsourceBatchItem, OutsourceOrder)
            .outerjoin(OutsourceOrder, OutsourceOrder.id == OutsourceBatchItem.outsource_order_id)
            .where(
                OutsourceBatchItem.is_deleted == 0,
                OutsourceBatchItem.batch_id == query_object.batch_id if query_object.batch_id is not None else True,
                OutsourceBatchItem.part_no.like(f'%{query_object.part_no}%') if query_object.part_no else True,
                OutsourceBatchItem.operation_name.like(f'%{query_object.operation_name}%') if query_object.operation_name else True,
            )
            .order_by(OutsourceBatchItem.sort_no.asc().nullslast(), OutsourceBatchItem.id.asc())
        )
        if is_page:
            total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
            page_result = await db.execute(
                query.offset((query_object.page_num - 1) * query_object.page_size).limit(query_object.page_size)
            )
            rows = [cls._build_export_row(item, order) for item, order in page_result.all()]
            return PageModel(
                rows=rows,
                total=total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=(total + query_object.page_size - 1) // query_object.page_size > query_object.page_num,
            )

        result = await db.execute(query)
        return [cls._build_export_row(item, order) for item, order in result.all()]

    @classmethod
    async def get_export_item_rows(cls, db: AsyncSession, batch_id: int) -> list[dict[str, Any]]:
        await OutsourceBatchDao.ensure_schema(db)
        result = await db.execute(
            select(OutsourceBatchItem, OutsourceOrder)
            .outerjoin(OutsourceOrder, OutsourceOrder.id == OutsourceBatchItem.outsource_order_id)
            .where(OutsourceBatchItem.batch_id == batch_id, OutsourceBatchItem.is_deleted == 0)
            .order_by(OutsourceBatchItem.sort_no.asc().nullslast(), OutsourceBatchItem.id.asc())
        )
        return [cls._build_export_row(item, order) for item, order in result.all()]

    @classmethod
    async def get_export_operation_item_rows(
        cls, db: AsyncSession, batch_ids: list[int], operation_no: str
    ) -> list[dict[str, Any]]:
        await OutsourceBatchDao.ensure_schema(db)
        normalized_operation_no = str(operation_no or '').strip().upper()
        if not batch_ids or not normalized_operation_no:
            return []
        result = await db.execute(
            select(OutsourceBatchItem, OutsourceOrder, Operation)
            .join(OutsourceBatch, OutsourceBatch.id == OutsourceBatchItem.batch_id)
            .outerjoin(OutsourceOrder, OutsourceOrder.id == OutsourceBatchItem.outsource_order_id)
            .outerjoin(Operation, Operation.id == OutsourceBatchItem.operation_id)
            .where(
                OutsourceBatch.is_deleted == 0,
                OutsourceBatch.outsource_scope == 'operation',
                OutsourceBatchItem.is_deleted == 0,
                OutsourceBatchItem.batch_id.in_(batch_ids),
                or_(
                    func.upper(func.trim(OutsourceBatchItem.accounting_process)) == normalized_operation_no,
                    func.upper(func.trim(Operation.operation_no)) == normalized_operation_no,
                ),
            )
            .order_by(
                OutsourceBatch.batch_no.asc().nullslast(),
                OutsourceBatchItem.sort_no.asc().nullslast(),
                OutsourceBatchItem.id.asc(),
            )
        )
        return [cls._build_export_row(item, order, operation) for item, order, operation in result.all()]

    @classmethod
    async def get_export_part_mold_item_rows(cls, db: AsyncSession, batch: OutsourceBatch) -> list[dict[str, Any]]:
        await OutsourceBatchDao.ensure_schema(db)
        conditions = [
            OutsourceBatch.is_deleted == 0,
            OutsourceBatchItem.is_deleted == 0,
            OutsourceBatch.outsource_scope == 'part',
        ]
        if batch.mold_id is not None:
            conditions.append(OutsourceBatch.mold_id == batch.mold_id)
        elif str(batch.mold_no or '').strip():
            conditions.append(OutsourceBatch.mold_no == batch.mold_no)
        else:
            conditions.append(OutsourceBatchItem.batch_id == batch.id)

        result = await db.execute(
            select(OutsourceBatchItem, OutsourceOrder)
            .join(OutsourceBatch, OutsourceBatch.id == OutsourceBatchItem.batch_id)
            .outerjoin(OutsourceOrder, OutsourceOrder.id == OutsourceBatchItem.outsource_order_id)
            .where(*conditions)
            .order_by(
                OutsourceBatch.batch_no.asc().nullslast(),
                OutsourceBatchItem.sort_no.asc().nullslast(),
                OutsourceBatchItem.id.asc(),
            )
        )
        return [cls._build_export_row(item, order) for item, order in result.all()]

    @staticmethod
    def _build_export_row(
        item: OutsourceBatchItem, order: OutsourceOrder | None, operation: Operation | None = None
    ) -> dict[str, Any]:
        def first_present(*values):
            return next((item for item in values if item not in (None, '')), None)

        def clean_source_no(value):
            return None if str(value or '').strip().lower() == 'manual' else value

        def operation_no_snapshot():
            operation_no = getattr(operation, 'operation_no', None)
            if operation_no:
                return operation_no
            accounting_process = str(item.accounting_process or '').strip()
            if str(item.outsource_scope or '').strip().lower() == 'operation' and accounting_process and '-' not in accounting_process:
                return accounting_process
            return None

        return {
            'id': item.id,
            'batchId': item.batch_id,
            'batchNo': item.batch_no,
            'outsourceOrderId': item.outsource_order_id,
            'orderNo': first_present(item.order_no, getattr(order, 'order_no', None)),
            'sourceNo': clean_source_no(first_present(getattr(order, 'source_no', None), item.source_no)),
            'projectId': first_present(item.project_id, getattr(order, 'project_id', None)),
            'projectNo': first_present(item.project_no, getattr(order, 'project_no', None)),
            'moldId': first_present(item.mold_id, getattr(order, 'mold_id', None)),
            'moldNo': first_present(item.mold_no, getattr(order, 'mold_no', None)),
            'partId': first_present(item.part_id, getattr(order, 'part_id', None)),
            'partNo': first_present(item.part_no, getattr(order, 'part_no', None)),
            'partName': first_present(item.part_name, getattr(order, 'part_name', None)),
            'material': first_present(item.material, getattr(order, 'material', None)),
            'length': first_present(item.length, getattr(order, 'length', None)),
            'width': first_present(item.width, getattr(order, 'width', None)),
            'height': first_present(item.height, getattr(order, 'height', None)),
            'theoreticalWeight': first_present(item.theoretical_weight, getattr(order, 'theoretical_weight', None)),
            'heatTreatment': first_present(item.heat_treatment, getattr(order, 'heat_treatment', None)),
            'processId': first_present(item.process_id, getattr(order, 'process_id', None)),
            'processName': first_present(item.process_name, getattr(order, 'process_name', None)),
            'operationId': first_present(item.operation_id, getattr(order, 'operation_id', None)),
            'operationNo': operation_no_snapshot(),
            'operationName': first_present(item.operation_name, getattr(order, 'operation_name', None)),
            'outsourceScope': first_present(item.outsource_scope, getattr(order, 'outsource_scope', None)),
            'supplierId': first_present(item.supplier_id, getattr(order, 'supplier_id', None)),
            'supplierName': first_present(item.supplier_name, getattr(order, 'supplier_name', None)),
            'quantity': first_present(item.quantity, getattr(order, 'quantity', None)),
            'unitPrice': first_present(item.unit_price, getattr(order, 'unit_price', None)),
            'accountingUnitPrice': first_present(
                item.accounting_unit_price, getattr(order, 'accounting_unit_price', None)
            ),
            'accountingHeatTreatmentFee': first_present(
                item.accounting_heat_treatment_fee, getattr(order, 'accounting_heat_treatment_fee', None)
            ),
            'accountingProcess': first_present(item.accounting_process, getattr(order, 'accounting_process', None)),
            'accountingProcessingFee': first_present(
                item.accounting_processing_fee, getattr(order, 'accounting_processing_fee', None)
            ),
            'totalAmount': first_present(item.total_amount, getattr(order, 'total_amount', None)),
            'requestLineRemark': first_present(
                item.request_line_remark, getattr(order, 'request_line_remark', None)
            ),
            'requiredShipDate': first_present(item.required_ship_date, getattr(order, 'required_ship_date', None)),
            'requiredReceiveDate': first_present(
                item.required_receive_date, getattr(order, 'required_receive_date', None)
            ),
            'outsourceStartTime': getattr(order, 'outsource_start_time', None),
            'remark': first_present(item.remark, getattr(order, 'remark', None)),
            'createdAt': first_present(item.created_at, getattr(order, 'created_at', None)),
        }

    @classmethod
    async def get_batch_ids_by_item_ids(cls, db: AsyncSession, item_ids: list[int]) -> list[int]:
        await OutsourceBatchDao.ensure_schema(db)
        if not item_ids:
            return []
        result = await db.execute(
            select(OutsourceBatchItem.batch_id).where(
                OutsourceBatchItem.id.in_(item_ids),
                OutsourceBatchItem.is_deleted == 0,
            )
        )
        return sorted({int(item) for item in result.scalars().all()})

    @classmethod
    async def get_outsource_orders_by_ids(cls, db: AsyncSession, outsource_order_ids: list[int]) -> list[OutsourceOrder]:
        if not outsource_order_ids:
            return []
        result = await db.execute(
            select(OutsourceOrder).where(
                OutsourceOrder.id.in_(outsource_order_ids),
                or_(OutsourceOrder.is_deleted == 0, OutsourceOrder.is_deleted.is_(None)),
            )
        )
        return list(result.scalars().all())

    @classmethod
    async def get_max_sort_no(cls, db: AsyncSession, batch_id: int) -> int:
        await OutsourceBatchDao.ensure_schema(db)
        result = await db.execute(
            select(func.coalesce(func.max(OutsourceBatchItem.sort_no), 0)).where(
                OutsourceBatchItem.batch_id == batch_id,
                OutsourceBatchItem.is_deleted == 0,
            )
        )
        return int(result.scalar() or 0)

    @classmethod
    async def add_outsource_batch_item_dao(cls, db: AsyncSession, item: OutsourceBatchItemModel) -> OutsourceBatchItem:
        await OutsourceBatchDao.ensure_schema(db)
        db_item = OutsourceBatchItem(
            **item.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_item)
        await db.flush()
        return db_item

    @classmethod
    async def delete_outsource_batch_item_dao(
        cls, db: AsyncSession, item_ids: list[int], updated_by: int | None = None
    ) -> list[int]:
        await OutsourceBatchDao.ensure_schema(db)
        result = await db.execute(
            select(OutsourceBatchItem.batch_id).where(
                OutsourceBatchItem.id.in_(item_ids),
                OutsourceBatchItem.is_deleted == 0,
            )
        )
        affected_batch_ids = sorted({int(item) for item in result.scalars().all()})
        await db.execute(
            delete(OutsourceBatchItem)
            .where(OutsourceBatchItem.id.in_(item_ids))
        )
        return affected_batch_ids
