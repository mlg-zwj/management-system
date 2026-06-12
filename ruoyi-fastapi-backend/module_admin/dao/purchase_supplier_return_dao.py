from datetime import datetime
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_supplier_return_do import (
    PurchaseSupplierReturn,
    PurchaseSupplierReturnDetail,
)


class PurchaseSupplierReturnDao:
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS public.purchase_supplier_return (
                id bigserial PRIMARY KEY,
                return_no varchar(50) NOT NULL UNIQUE,
                inbound_id bigint NOT NULL,
                inbound_no varchar(50),
                order_id bigint,
                order_no varchar(50),
                supplier_id bigint,
                supplier_name varchar(200),
                status varchar(30) NOT NULL DEFAULT 'confirmed',
                returned_at timestamp,
                created_by bigint,
                updated_by bigint,
                remark text,
                created_at timestamp DEFAULT now(),
                updated_at timestamp DEFAULT now(),
                is_deleted smallint DEFAULT 0
            )
        """))
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS public.purchase_supplier_return_detail (
                id bigserial PRIMARY KEY,
                return_id bigint NOT NULL,
                inbound_id bigint NOT NULL,
                inbound_detail_id bigint NOT NULL,
                material_batch_id bigint,
                batch_no varchar(50),
                supplier_delivery_id bigint,
                supplier_delivery_detail_id bigint,
                order_id bigint,
                order_no varchar(50),
                order_detail_id bigint,
                material_id bigint,
                material_no varchar(50),
                material_name varchar(200),
                specification varchar(200),
                unit varchar(20),
                inbound_qty numeric(12, 3) NOT NULL DEFAULT 0,
                return_qty numeric(12, 3) NOT NULL DEFAULT 0,
                reissued_qty numeric(12, 3) NOT NULL DEFAULT 0,
                unit_price numeric(10, 2),
                mold_id bigint,
                mold_no varchar(50),
                part_id bigint,
                part_name varchar(100),
                warehouse varchar(100),
                reason varchar(500),
                remark text,
                created_at timestamp DEFAULT now(),
                updated_at timestamp DEFAULT now()
            )
        """))
        await db.execute(text("""
            ALTER TABLE public.purchase_supplier_return_detail
            ADD COLUMN IF NOT EXISTS reissued_qty numeric(12, 3)
        """))
        await db.execute(text("""
            UPDATE public.purchase_supplier_return_detail
            SET reissued_qty = 0
            WHERE reissued_qty IS NULL
        """))
        await db.execute(text("""
            ALTER TABLE public.purchase_supplier_return_detail
            ALTER COLUMN reissued_qty SET DEFAULT 0
        """))
        await db.execute(text("""
            ALTER TABLE public.purchase_supplier_return_detail
            ALTER COLUMN reissued_qty SET NOT NULL
        """))
        await db.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_ps_return_inbound ON public.purchase_supplier_return (inbound_id, status)'
        ))
        await db.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_ps_return_detail_inbound_detail '
            'ON public.purchase_supplier_return_detail (inbound_detail_id)'
        ))
        await db.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_ps_return_detail_delivery_detail '
            'ON public.purchase_supplier_return_detail (supplier_delivery_detail_id)'
        ))
        cls._schema_ready = True

    @classmethod
    async def generate_return_no(cls, db: AsyncSession) -> str:
        await cls.ensure_schema(db)
        prefix = f"PSR{datetime.now().strftime('%Y%m%d')}"
        last_no = (
            await db.execute(
                select(PurchaseSupplierReturn.return_no)
                .where(PurchaseSupplierReturn.return_no.like(f'{prefix}%'))
                .order_by(PurchaseSupplierReturn.return_no.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if not last_no:
            return f'{prefix}0001'
        suffix = str(last_no).replace(prefix, '', 1)
        seq = int(suffix) + 1 if suffix.isdigit() else 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def add_return(cls, db: AsyncSession, payload: dict[str, Any]) -> PurchaseSupplierReturn:
        await cls.ensure_schema(db)
        db_obj = PurchaseSupplierReturn(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def add_return_detail(cls, db: AsyncSession, payload: dict[str, Any]) -> PurchaseSupplierReturnDetail:
        await cls.ensure_schema(db)
        db_obj = PurchaseSupplierReturnDetail(**payload)
        db.add(db_obj)
        await db.flush()
        return db_obj

    @classmethod
    async def get_return_by_id(cls, db: AsyncSession, return_id: int) -> PurchaseSupplierReturn | None:
        await cls.ensure_schema(db)
        row = await db.execute(
            select(PurchaseSupplierReturn).where(
                PurchaseSupplierReturn.id == int(return_id),
                PurchaseSupplierReturn.is_deleted == 0,
            )
        )
        return row.scalars().first()

    @classmethod
    async def list_details_by_return_id(cls, db: AsyncSession, return_id: int) -> list[PurchaseSupplierReturnDetail]:
        await cls.ensure_schema(db)
        rows = await db.execute(
            select(PurchaseSupplierReturnDetail)
            .where(PurchaseSupplierReturnDetail.return_id == int(return_id))
            .order_by(PurchaseSupplierReturnDetail.id.asc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def list_returns_by_inbound_id(cls, db: AsyncSession, inbound_id: int) -> list[PurchaseSupplierReturn]:
        await cls.ensure_schema(db)
        rows = await db.execute(
            select(PurchaseSupplierReturn)
            .where(
                PurchaseSupplierReturn.inbound_id == int(inbound_id),
                PurchaseSupplierReturn.is_deleted == 0,
            )
            .order_by(PurchaseSupplierReturn.id.desc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def get_returned_summary_by_inbound_detail_ids(
        cls,
        db: AsyncSession,
        inbound_detail_ids: list[int],
    ) -> dict[int, dict[str, float]]:
        await cls.ensure_schema(db)
        if not inbound_detail_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierReturnDetail.inbound_detail_id.label('inbound_detail_id'),
                    func.coalesce(func.sum(PurchaseSupplierReturnDetail.return_qty), 0).label('returned_qty'),
                )
                .select_from(PurchaseSupplierReturnDetail)
                .join(PurchaseSupplierReturn, PurchaseSupplierReturn.id == PurchaseSupplierReturnDetail.return_id)
                .where(
                    PurchaseSupplierReturnDetail.inbound_detail_id.in_(inbound_detail_ids),
                    PurchaseSupplierReturn.is_deleted == 0,
                    PurchaseSupplierReturn.status != 'cancelled',
                )
                .group_by(PurchaseSupplierReturnDetail.inbound_detail_id)
            )
        ).mappings().all()
        return {
            int(row.get('inbound_detail_id')): {
                'returned_qty': float(row.get('returned_qty') or 0),
            }
            for row in rows
            if row.get('inbound_detail_id') is not None
        }
