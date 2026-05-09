from datetime import datetime

from sqlalchemy import delete, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_split_group_do import (
    PurchaseRequestSplitGroup,
    PurchaseRequestSplitGroupDetail,
)
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseRequestSplitGroupDao:
    @staticmethod
    def _build_group_snapshot(group: PurchaseRequestSplitGroup) -> dict:
        return {
            'id': int(group.id),
            'group_no': str(group.group_no),
        }

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        await db.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS purchase_request_split_group (
                    id BIGSERIAL PRIMARY KEY,
                    group_no VARCHAR(40) NOT NULL,
                    request_id BIGINT NOT NULL,
                    request_no VARCHAR(100),
                    group_status VARCHAR(30) NOT NULL DEFAULT 'pending_supplier_confirm',
                    supplier_id BIGINT NOT NULL,
                    supplier_name VARCHAR(200),
                    mold_id BIGINT NOT NULL,
                    mold_no VARCHAR(100),
                    receive_mode VARCHAR(50) DEFAULT 'company_warehouse',
                    detail_count BIGINT DEFAULT 0,
                    total_quantity NUMERIC(18, 3) DEFAULT 0,
                    total_amount NUMERIC(18, 2) DEFAULT 0,
                    delivery_region VARCHAR(100),
                    delivery_date TIMESTAMP,
                    pricing_mode VARCHAR(50),
                    suggested_price NUMERIC(18, 2),
                    final_confirmed_price NUMERIC(18, 2),
                    pricing_remark VARCHAR(500),
                    decision_confirmed_by BIGINT,
                    decision_confirmed_at TIMESTAMP,
                    decision_version VARCHAR(50) DEFAULT 'phase4_v1',
                    order_id BIGINT,
                    order_no VARCHAR(100),
                    created_by BIGINT,
                    created_at TIMESTAMP DEFAULT now(),
                    updated_by BIGINT,
                    updated_at TIMESTAMP DEFAULT now(),
                    is_deleted SMALLINT DEFAULT 0
                )
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS purchase_request_split_group_detail (
                    id BIGSERIAL PRIMARY KEY,
                    group_id BIGINT NOT NULL,
                    request_detail_id BIGINT NOT NULL,
                    group_quantity NUMERIC(18, 3) DEFAULT 0,
                    sorted_no BIGINT DEFAULT 0,
                    snapshot_supplier_id BIGINT,
                    snapshot_supplier_name VARCHAR(200),
                    snapshot_receive_mode VARCHAR(50),
                    material_no VARCHAR(100),
                    material_name VARCHAR(200),
                    specification VARCHAR(500),
                    part_name VARCHAR(200),
                    unit_price NUMERIC(18, 4),
                    total_price NUMERIC(18, 2),
                    created_at TIMESTAMP DEFAULT now()
                )
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_request_id
                ON purchase_request_split_group (request_id, is_deleted)
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_status
                ON purchase_request_split_group (group_status, is_deleted)
                """
            )
        )
        await db.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_detail_group_id
                ON purchase_request_split_group_detail (group_id)
                """
            )
        )

    @classmethod
    async def _generate_group_no(cls, db: AsyncSession) -> str:
        prefix = f"PG{datetime.now().strftime('%Y%m%d')}"
        last_no = (
            await db.execute(
                select(PurchaseRequestSplitGroup.group_no)
                .where(PurchaseRequestSplitGroup.group_no.like(f'{prefix}%'))
                .order_by(PurchaseRequestSplitGroup.group_no.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if not last_no:
            return f'{prefix}001'
        serial = int(str(last_no)[-3:]) + 1
        return f'{prefix}{serial:03d}'

    @classmethod
    async def replace_request_groups(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        groups: list[dict],
        operator_id: int | None = None,
    ) -> list[dict]:
        existing_rows = (
            await db.execute(
                select(PurchaseRequestSplitGroup).where(
                    PurchaseRequestSplitGroup.request_id == int(request_id),
                    PurchaseRequestSplitGroup.is_deleted == 0,
                    PurchaseRequestSplitGroup.group_status != 'ordered',
                )
            )
        ).scalars().all()
        existing_group_ids = [int(row.id) for row in existing_rows if getattr(row, 'id', None) is not None]
        if existing_group_ids:
            await db.execute(
                delete(PurchaseRequestSplitGroupDetail).where(PurchaseRequestSplitGroupDetail.group_id.in_(existing_group_ids))
            )
            await db.execute(
                update(PurchaseRequestSplitGroup)
                .where(PurchaseRequestSplitGroup.id.in_(existing_group_ids))
                .values(is_deleted=1, updated_by=operator_id, updated_at=datetime.now())
            )

        created_group_models: list[PurchaseRequestSplitGroup] = []
        now = datetime.now()
        for group in groups:
            request_nos = group.get('request_nos') or []
            flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
                group_status='pending_supplier_confirm',
                has_order=False,
                has_delivery=False,
                has_arrival=False,
                has_inbound=False,
                abnormal_flag=False,
                abnormal_reason=None,
                abnormal_note=None,
                frozen_flag=False,
            )
            db_group = PurchaseRequestSplitGroup(
                group_no=await cls._generate_group_no(db),
                request_id=int(request_id),
                request_no=request_nos[0] if request_nos else None,
                group_status='pending_supplier_confirm',
                current_stage_code=flow_fields['current_stage_code'],
                stage_snapshot=flow_fields['stage_snapshot'],
                abnormal_flag=flow_fields['abnormal_flag'],
                abnormal_reason=flow_fields['abnormal_reason'],
                abnormal_note=flow_fields['abnormal_note'],
                frozen_flag=flow_fields['frozen_flag'],
                supplier_id=int(group['supplier_id']),
                supplier_name=group.get('supplier_name'),
                mold_id=int(group['mold_id']),
                mold_no=group.get('mold_no'),
                receive_mode=group.get('receive_mode') or 'company_warehouse',
                detail_count=int(group.get('detail_count') or 0),
                total_quantity=float(group.get('total_quantity') or 0),
                total_amount=float(group.get('total_amount') or 0),
                created_by=operator_id,
                created_at=now,
                updated_by=operator_id,
                updated_at=now,
                is_deleted=0,
            )
            db.add(db_group)
            await db.flush()

            for index, detail in enumerate(group.get('details', []), start=1):
                db.add(
                    PurchaseRequestSplitGroupDetail(
                        group_id=int(db_group.id),
                        request_detail_id=int(detail['request_detail_id']),
                        group_quantity=float(detail.get('remaining_quantity') or 0),
                        sorted_no=index,
                        snapshot_supplier_id=int(detail['supplier_id']) if detail.get('supplier_id') is not None else None,
                        snapshot_supplier_name=detail.get('supplier_name'),
                        snapshot_receive_mode=detail.get('receive_mode') or 'company_warehouse',
                        material_no=detail.get('material_no'),
                        material_name=detail.get('material_name'),
                        specification=detail.get('specification'),
                        part_name=detail.get('part_name'),
                        unit_price=float(detail.get('unit_price')) if detail.get('unit_price') is not None else None,
                        total_price=float(detail.get('total_price') or 0),
                        created_at=now,
                    )
                )
            created_group_models.append(db_group)

        created_group_snapshots = [
            cls._build_group_snapshot(group)
            for group in created_group_models
            if getattr(group, 'id', None) is not None and getattr(group, 'group_no', None) is not None
        ]
        await db.commit()
        return created_group_snapshots

    @classmethod
    async def list_group_rows(cls, db: AsyncSession) -> list[PurchaseRequestSplitGroup]:
        rows = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(PurchaseRequestSplitGroup.is_deleted == 0)
            .order_by(PurchaseRequestSplitGroup.created_at.desc(), PurchaseRequestSplitGroup.id.desc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def get_group_by_id(cls, db: AsyncSession, group_id: int) -> PurchaseRequestSplitGroup | None:
        row = await db.execute(
            select(PurchaseRequestSplitGroup).where(
                PurchaseRequestSplitGroup.id == int(group_id),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
        )
        return row.scalars().first()

    @classmethod
    async def list_group_details(cls, db: AsyncSession, group_id: int) -> list[PurchaseRequestSplitGroupDetail]:
        rows = await db.execute(
            select(PurchaseRequestSplitGroupDetail)
            .where(PurchaseRequestSplitGroupDetail.group_id == int(group_id))
            .order_by(PurchaseRequestSplitGroupDetail.sorted_no.asc(), PurchaseRequestSplitGroupDetail.id.asc())
        )
        return list(rows.scalars().all())

    @classmethod
    async def delete_groups_by_request_ids(
        cls, db: AsyncSession, request_ids: list[int] | set[int], operator_id: int | None = None
    ) -> None:
        normalized_request_ids = [int(request_id) for request_id in request_ids if request_id is not None]
        if not normalized_request_ids:
            return

        existing_rows = (
            await db.execute(
                select(PurchaseRequestSplitGroup).where(
                    PurchaseRequestSplitGroup.request_id.in_(normalized_request_ids),
                    PurchaseRequestSplitGroup.is_deleted == 0,
                )
            )
        ).scalars().all()
        existing_group_ids = [int(row.id) for row in existing_rows if getattr(row, 'id', None) is not None]
        if not existing_group_ids:
            return

        await db.execute(
            delete(PurchaseRequestSplitGroupDetail).where(PurchaseRequestSplitGroupDetail.group_id.in_(existing_group_ids))
        )
        await db.execute(
            update(PurchaseRequestSplitGroup)
            .where(PurchaseRequestSplitGroup.id.in_(existing_group_ids))
            .values(is_deleted=1, updated_by=operator_id, updated_at=datetime.now())
        )

    @classmethod
    async def update_group(cls, db: AsyncSession, group_id: int, payload: dict) -> None:
        await db.execute(
            update(PurchaseRequestSplitGroup).where(PurchaseRequestSplitGroup.id == int(group_id)).values(**payload)
        )

    @classmethod
    async def mark_group_ordered(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        order_id: int | None,
        order_no: str | None,
        operator_id: int | None = None,
    ) -> None:
        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status='ordered',
            has_order=True,
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=False,
            abnormal_reason=None,
            abnormal_note=None,
            frozen_flag=True,
        )
        await db.execute(
            update(PurchaseRequestSplitGroup)
            .where(PurchaseRequestSplitGroup.id == int(group_id))
            .values(
                group_status='ordered',
                order_id=order_id,
                order_no=order_no,
                current_stage_code=flow_fields['current_stage_code'],
                stage_snapshot=flow_fields['stage_snapshot'],
                frozen_flag=flow_fields['frozen_flag'],
                updated_by=operator_id,
                updated_at=datetime.now(),
            )
        )
