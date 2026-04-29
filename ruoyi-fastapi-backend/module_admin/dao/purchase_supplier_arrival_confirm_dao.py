from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_supplier_arrival_confirm_do import (
    PurchaseSupplierArrivalConfirm,
    PurchaseSupplierArrivalConfirmDetail,
)


class PurchaseSupplierArrivalConfirmDao:
    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        await db.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS purchase_supplier_arrival_confirm (
                    id BIGSERIAL PRIMARY KEY,
                    arrival_confirm_no VARCHAR(50) NOT NULL UNIQUE,
                    delivery_id BIGINT NOT NULL,
                    delivery_no VARCHAR(50),
                    arrival_status VARCHAR(30) DEFAULT 'pending_arrival_confirm',
                    confirmed_by BIGINT,
                    confirmed_at TIMESTAMP,
                    remark VARCHAR(500),
                    created_at TIMESTAMP DEFAULT now(),
                    updated_at TIMESTAMP DEFAULT now(),
                    is_deleted SMALLINT DEFAULT 0
                )
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS purchase_supplier_arrival_confirm_detail (
                    id BIGSERIAL PRIMARY KEY,
                    arrival_confirm_id BIGINT NOT NULL,
                    delivery_detail_id BIGINT NOT NULL,
                    shipped_qty NUMERIC(10, 3) DEFAULT 0,
                    confirmed_arrival_qty NUMERIC(10, 3) DEFAULT 0,
                    missing_qty NUMERIC(10, 3) DEFAULT 0,
                    damaged_qty NUMERIC(10, 3) DEFAULT 0,
                    exception_flag SMALLINT DEFAULT 0,
                    remark VARCHAR(500),
                    created_at TIMESTAMP DEFAULT now()
                )
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_supplier_arrival_confirm_delivery_id
                ON purchase_supplier_arrival_confirm (delivery_id, is_deleted)
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_supplier_arrival_confirm_detail_delivery_detail_id
                ON purchase_supplier_arrival_confirm_detail (delivery_detail_id)
                """
            )
        )
        alter_sql_list = [
            "ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS arrival_confirmed_qty NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS arrival_exception_qty NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE purchase_supplier_delivery ADD COLUMN IF NOT EXISTS arrival_status VARCHAR(30) DEFAULT 'pending_arrival_confirm'",
            "ALTER TABLE purchase_supplier_delivery_detail ADD COLUMN IF NOT EXISTS arrival_confirmed_qty NUMERIC(10, 3) DEFAULT 0",
            "ALTER TABLE purchase_supplier_delivery_detail ADD COLUMN IF NOT EXISTS arrival_exception_qty NUMERIC(10, 3) DEFAULT 0",
        ]
        for sql in alter_sql_list:
            await db.execute(text(sql))

    @classmethod
    async def generate_arrival_confirm_no(cls, db: AsyncSession) -> str:
        prefix = f"PAC{datetime.now().strftime('%Y%m%d')}"
        last_no = (
            await db.execute(
                select(PurchaseSupplierArrivalConfirm.arrival_confirm_no)
                .where(PurchaseSupplierArrivalConfirm.arrival_confirm_no.like(f'{prefix}%'))
                .order_by(PurchaseSupplierArrivalConfirm.arrival_confirm_no.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if not last_no:
            return f'{prefix}0001'
        suffix = str(last_no).replace(prefix, '', 1)
        seq = int(suffix) + 1 if suffix.isdigit() else 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def add_confirm(cls, db: AsyncSession, payload: dict) -> PurchaseSupplierArrivalConfirm:
        await cls.ensure_schema(db)
        db_obj = PurchaseSupplierArrivalConfirm(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def add_confirm_detail(cls, db: AsyncSession, payload: dict) -> PurchaseSupplierArrivalConfirmDetail:
        await cls.ensure_schema(db)
        db_obj = PurchaseSupplierArrivalConfirmDetail(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def list_confirms_by_delivery_id(cls, db: AsyncSession, delivery_id: int) -> list[PurchaseSupplierArrivalConfirm]:
        await cls.ensure_schema(db)
        rows = await db.execute(
            select(PurchaseSupplierArrivalConfirm)
            .where(
                PurchaseSupplierArrivalConfirm.delivery_id == int(delivery_id),
                PurchaseSupplierArrivalConfirm.is_deleted == 0,
            )
            .order_by(PurchaseSupplierArrivalConfirm.id.asc())
        )
        return list(rows.scalars().all())
