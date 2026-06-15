import inspect
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_split_group_do import (
    PurchaseRequestSplitGroup,
    PurchaseRequestSplitGroupDetail,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.unified_procurement_flow_service import UnifiedProcurementFlowService


class PurchaseRequestSplitGroupDao:
    @staticmethod
    def _optional_int(value) -> int | None:
        if value is None or value == '':
            return None
        return int(value)

    @staticmethod
    def _build_group_snapshot(group: PurchaseRequestSplitGroup) -> dict:
        return {
            'id': int(group.id),
            'group_no': str(group.group_no),
        }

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
    def _build_group_uid(cls, *, request_id: int, group_no: str | None, group_id: int | None) -> str:
        if group_id is not None:
            return f'MS-{int(request_id)}-{int(group_id)}'
        normalized_group_no = str(group_no or 'pending').replace(' ', '-')
        return f'MS-{int(request_id)}-{normalized_group_no}'

    @classmethod
    def _is_decision_confirmed(cls, status: str | None) -> bool:
        return str(status or '').strip() == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED

    @classmethod
    async def _sync_request_detail_supplier_confirmation(
        cls,
        db: AsyncSession,
        *,
        request_detail_ids: list[int],
        supplier_id: int | None,
        supplier_name: str | None,
        operator_id: int | None,
        now: datetime,
    ) -> None:
        if supplier_id is None or not request_detail_ids:
            return
        await db.execute(
            update(PurchaseRequestDetail)
            .where(PurchaseRequestDetail.id.in_(request_detail_ids))
            .values(
                supplier_id=int(supplier_id),
                supplier_name=supplier_name,
                supplier_confirmed_flag=1,
                updated_by=operator_id,
                updated_at=now,
            )
        )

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
                    PurchaseRequestSplitGroup.group_status != PurchaseStatusRegistry.GROUP_STATUS_ORDERED,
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
            effective_group_status = group.get('group_status') or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
            confirmed_supplier_id = (
                cls._optional_int(group.get('supplier_id')) if cls._is_decision_confirmed(effective_group_status) else None
            )
            confirmed_supplier_name = group.get('supplier_name') if confirmed_supplier_id is not None else None
            flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
                group_status=effective_group_status,
                has_order=False,
                has_delivery=False,
                has_arrival=False,
                has_inbound=False,
                abnormal_flag=bool(group.get('abnormal_flag', False)),
                abnormal_reason=group.get('abnormal_reason'),
                abnormal_note=group.get('abnormal_note'),
                frozen_flag=False,
            )
            db_group = PurchaseRequestSplitGroup(
                group_no=await cls._generate_group_no(db),
                request_id=int(request_id),
                request_no=request_nos[0] if request_nos else None,
                group_uid=group.get('group_uid'),
                group_name=group.get('group_name'),
                biz_type=group.get('biz_type'),
                category_name=group.get('category_name'),
                match_rule_ids=group.get('match_rule_ids') or [],
                split_status=group.get('split_status') or 'grouped',
                group_status=effective_group_status,
                current_stage_code=flow_fields['current_stage_code'],
                stage_snapshot=flow_fields['stage_snapshot'],
                abnormal_flag=flow_fields['abnormal_flag'],
                abnormal_reason=flow_fields['abnormal_reason'],
                abnormal_note=flow_fields['abnormal_note'],
                frozen_flag=flow_fields['frozen_flag'],
                supplier_id=cls._optional_int(group.get('supplier_id')),
                supplier_name=group.get('supplier_name'),
                mold_id=cls._optional_int(group.get('mold_id')),
                mold_no=group.get('mold_no'),
                receive_mode=group.get('receive_mode') or 'company_warehouse',
                receive_site_id=cls._optional_int(group.get('receive_site_id')),
                receive_site_name=group.get('receive_site_name'),
                receive_site_type=group.get('receive_site_type'),
                receive_address_snapshot=group.get('receive_address_snapshot'),
                detail_count=int(group.get('detail_count') or 0),
                total_quantity=float(group.get('total_quantity') or 0),
                total_amount=0,
                created_by=operator_id,
                created_at=now,
                updated_by=operator_id,
                updated_at=now,
                is_deleted=0,
            )
            db.add(db_group)
            await db.flush()
            if not db_group.group_uid:
                db_group.group_uid = cls._build_group_uid(
                    request_id=int(request_id),
                    group_no=getattr(db_group, 'group_no', None),
                    group_id=int(db_group.id) if getattr(db_group, 'id', None) is not None else None,
                )

            confirmed_request_detail_ids: list[int] = []
            for index, detail in enumerate(group.get('details', []), start=1):
                request_detail_id = int(detail['request_detail_id'])
                if confirmed_supplier_id is not None:
                    confirmed_request_detail_ids.append(request_detail_id)
                db.add(
                    PurchaseRequestSplitGroupDetail(
                        group_id=int(db_group.id),
                        request_detail_id=request_detail_id,
                        group_quantity=float(detail.get('remaining_quantity') or 0),
                        sorted_no=index,
                        snapshot_supplier_id=confirmed_supplier_id,
                        snapshot_supplier_name=confirmed_supplier_name,
                        snapshot_receive_mode=detail.get('receive_mode') or 'company_warehouse',
                        material_no=detail.get('material_no'),
                        material_name=detail.get('material_name'),
                        specification=detail.get('specification'),
                        material_mark=detail.get('material_mark'),
                        match_keyword=detail.get('match_keyword'),
                        match_rule_id=cls._optional_int(detail.get('match_rule_id')),
                        match_reason=detail.get('match_reason'),
                        part_name=detail.get('part_name'),
                        unit_price=None,
                        total_price=0,
                        steel_base_unit_price=None,
                        steel_long_fee_rule_id=None,
                        steel_long_fee_price=None,
                        created_at=now,
                    )
                )
            await cls._sync_request_detail_supplier_confirmation(
                db,
                request_detail_ids=confirmed_request_detail_ids,
                supplier_id=confirmed_supplier_id,
                supplier_name=confirmed_supplier_name,
                operator_id=operator_id,
                now=now,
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
    async def create_group(
        cls,
        db: AsyncSession,
        *,
        request_id: int,
        group: dict,
        operator_id: int | None = None,
    ) -> dict:
        now = datetime.now()
        request_nos = group.get('request_nos') or []
        effective_group_status = group.get('group_status') or PurchaseStatusRegistry.GROUP_STATUS_PENDING_SUPPLIER_CONFIRM
        confirmed_supplier_id = (
            cls._optional_int(group.get('supplier_id')) if cls._is_decision_confirmed(effective_group_status) else None
        )
        confirmed_supplier_name = group.get('supplier_name') if confirmed_supplier_id is not None else None
        flow_fields = UnifiedProcurementFlowService.build_group_flow_fields(
            group_status=effective_group_status,
            has_order=False,
            has_delivery=False,
            has_arrival=False,
            has_inbound=False,
            abnormal_flag=bool(group.get('abnormal_flag', False)),
            abnormal_reason=group.get('abnormal_reason'),
            abnormal_note=group.get('abnormal_note'),
            frozen_flag=False,
        )
        db_group = PurchaseRequestSplitGroup(
            group_no=await cls._generate_group_no(db),
            request_id=int(request_id),
            request_no=request_nos[0] if request_nos else None,
            group_uid=group.get('group_uid'),
            group_name=group.get('group_name'),
            biz_type=group.get('biz_type'),
            category_name=group.get('category_name'),
            match_rule_ids=group.get('match_rule_ids') or [],
            split_status=group.get('split_status') or 'grouped',
            group_status=effective_group_status,
            current_stage_code=flow_fields['current_stage_code'],
            stage_snapshot=flow_fields['stage_snapshot'],
            abnormal_flag=flow_fields['abnormal_flag'],
            abnormal_reason=flow_fields['abnormal_reason'],
            abnormal_note=flow_fields['abnormal_note'],
            frozen_flag=flow_fields['frozen_flag'],
            supplier_id=cls._optional_int(group.get('supplier_id')),
            supplier_name=group.get('supplier_name'),
            mold_id=cls._optional_int(group.get('mold_id')),
            mold_no=group.get('mold_no'),
            receive_mode=group.get('receive_mode') or 'company_warehouse',
            receive_site_id=cls._optional_int(group.get('receive_site_id')),
            receive_site_name=group.get('receive_site_name'),
            receive_site_type=group.get('receive_site_type'),
            receive_address_snapshot=group.get('receive_address_snapshot'),
            detail_count=int(group.get('detail_count') or 0),
            total_quantity=float(group.get('total_quantity') or 0),
            total_amount=float(group.get('total_amount') or 0),
            delivery_date=group.get('delivery_date'),
            pricing_mode=group.get('pricing_mode'),
            suggested_price=float(group.get('suggested_price')) if group.get('suggested_price') is not None else None,
            final_confirmed_price=float(group.get('final_confirmed_price')) if group.get('final_confirmed_price') is not None else None,
            pricing_remark=group.get('pricing_remark'),
            decision_confirmed_by=operator_id
            if effective_group_status == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED
            else None,
            decision_confirmed_at=now
            if effective_group_status == PurchaseStatusRegistry.GROUP_STATUS_DECISION_CONFIRMED
            else None,
            source_group_id=cls._optional_int(group.get('source_group_id')),
            source_order_id=cls._optional_int(group.get('source_order_id')),
            source_order_no=group.get('source_order_no'),
            transfer_from_supplier_id=cls._optional_int(group.get('transfer_from_supplier_id')),
            transfer_from_supplier_name=group.get('transfer_from_supplier_name'),
            transfer_reason=group.get('transfer_reason'),
            created_by=operator_id,
            created_at=now,
            updated_by=operator_id,
            updated_at=now,
            is_deleted=0,
        )
        db.add(db_group)
        await db.flush()
        if not db_group.group_uid:
            db_group.group_uid = cls._build_group_uid(
                request_id=int(request_id),
                group_no=getattr(db_group, 'group_no', None),
                group_id=int(db_group.id) if getattr(db_group, 'id', None) is not None else None,
            )

        confirmed_request_detail_ids: list[int] = []
        for index, detail in enumerate(group.get('details', []), start=1):
            request_detail_id = int(detail['request_detail_id'])
            detail_supplier_id = cls._optional_int(detail.get('supplier_id'))
            detail_supplier_name = detail.get('supplier_name')
            if confirmed_supplier_id is not None:
                detail_supplier_id = detail_supplier_id or confirmed_supplier_id
                detail_supplier_name = detail_supplier_name or confirmed_supplier_name
                confirmed_request_detail_ids.append(request_detail_id)
            db.add(
                PurchaseRequestSplitGroupDetail(
                    group_id=int(db_group.id),
                    request_detail_id=request_detail_id,
                    group_quantity=float(detail.get('remaining_quantity') or 0),
                    sorted_no=index,
                    snapshot_supplier_id=detail_supplier_id,
                    snapshot_supplier_name=detail_supplier_name,
                    snapshot_receive_mode=detail.get('receive_mode') or 'company_warehouse',
                    material_no=detail.get('material_no'),
                    material_name=detail.get('material_name'),
                    specification=detail.get('specification'),
                    material_mark=detail.get('material_mark'),
                    match_keyword=detail.get('match_keyword'),
                    match_rule_id=cls._optional_int(detail.get('match_rule_id')),
                    match_reason=detail.get('match_reason'),
                    part_name=detail.get('part_name'),
                    unit_price=float(detail.get('unit_price')) if detail.get('unit_price') is not None else None,
                    total_price=float(detail.get('total_price') or 0),
                    steel_base_unit_price=float(detail.get('steel_base_unit_price'))
                    if detail.get('steel_base_unit_price') is not None
                    else None,
                    steel_long_fee_rule_id=cls._optional_int(detail.get('steel_long_fee_rule_id')),
                    steel_long_fee_price=float(detail.get('steel_long_fee_price'))
                    if detail.get('steel_long_fee_price') is not None
                    else None,
                    created_at=now,
                )
            )
        await cls._sync_request_detail_supplier_confirmation(
            db,
            request_detail_ids=confirmed_request_detail_ids,
            supplier_id=confirmed_supplier_id,
            supplier_name=confirmed_supplier_name,
            operator_id=operator_id,
            now=now,
        )
        return cls._build_group_snapshot(db_group)

    @classmethod
    async def list_group_rows(cls, db: AsyncSession, mold_no: str | None = None) -> list[PurchaseRequestSplitGroup]:
        rows = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(
                PurchaseRequestSplitGroup.is_deleted == 0,
                PurchaseRequestSplitGroup.mold_no.like(f'%{mold_no}%') if mold_no else True,
            )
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
    async def get_group_by_id_for_update(cls, db: AsyncSession, group_id: int) -> PurchaseRequestSplitGroup | None:
        row = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(
                PurchaseRequestSplitGroup.id == int(group_id),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
            .with_for_update()
        )
        return row.scalars().first()

    @classmethod
    async def get_group_by_order_id(cls, db: AsyncSession, order_id: int) -> PurchaseRequestSplitGroup | None:
        row = await db.execute(
            select(PurchaseRequestSplitGroup).where(
                PurchaseRequestSplitGroup.order_id == int(order_id),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
        )
        return row.scalars().first()

    @classmethod
    async def list_groups_by_source_group_id(
        cls, db: AsyncSession, source_group_id: int
    ) -> list[PurchaseRequestSplitGroup]:
        row = await db.execute(
            select(PurchaseRequestSplitGroup)
            .where(
                PurchaseRequestSplitGroup.source_group_id == int(source_group_id),
                PurchaseRequestSplitGroup.is_deleted == 0,
            )
            .order_by(PurchaseRequestSplitGroup.id.asc())
        )
        return list(row.scalars().all())

    @classmethod
    async def get_group_detail_by_request_detail_id(
        cls, db: AsyncSession, group_id: int, request_detail_id: int
    ) -> PurchaseRequestSplitGroupDetail | None:
        row = await db.execute(
            select(PurchaseRequestSplitGroupDetail).where(
                PurchaseRequestSplitGroupDetail.group_id == int(group_id),
                PurchaseRequestSplitGroupDetail.request_detail_id == int(request_detail_id),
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
    async def list_grouped_request_detail_ids(cls, db: AsyncSession) -> set[int]:
        if not hasattr(db, 'execute'):
            return set()
        rows = await db.execute(
            select(PurchaseRequestSplitGroupDetail.request_detail_id)
            .select_from(PurchaseRequestSplitGroupDetail)
            .join(PurchaseRequestSplitGroup, PurchaseRequestSplitGroup.id == PurchaseRequestSplitGroupDetail.group_id)
            .where(PurchaseRequestSplitGroup.is_deleted == 0)
        )
        scalars_result = rows.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return set()
        values = scalars_result.all()
        if inspect.isawaitable(values):
            values = await values
        try:
            return {int(item) for item in values if item is not None}
        except TypeError:
            return set()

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
    async def update_group_detail_supplier_snapshot(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        supplier_id: int,
        supplier_name: str | None,
    ) -> None:
        await db.execute(
            update(PurchaseRequestSplitGroupDetail)
            .where(PurchaseRequestSplitGroupDetail.group_id == int(group_id))
            .values(
                snapshot_supplier_id=int(supplier_id),
                snapshot_supplier_name=supplier_name,
            )
        )

    @classmethod
    async def update_group_detail_price_snapshot(
        cls,
        db: AsyncSession,
        *,
        group_id: int,
        request_detail_id: int,
        supplier_id: int,
        supplier_name: str | None,
        unit_price: float,
        total_price: float,
    ) -> None:
        await db.execute(
            update(PurchaseRequestSplitGroupDetail)
            .where(
                PurchaseRequestSplitGroupDetail.group_id == int(group_id),
                PurchaseRequestSplitGroupDetail.request_detail_id == int(request_detail_id),
            )
            .values(
                snapshot_supplier_id=int(supplier_id),
                snapshot_supplier_name=supplier_name,
                unit_price=float(unit_price),
                total_price=float(total_price),
            )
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
            group_status=PurchaseStatusRegistry.GROUP_STATUS_ORDERED,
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
                group_status=PurchaseStatusRegistry.GROUP_STATUS_ORDERED,
                order_id=order_id,
                order_no=order_no,
                current_stage_code=flow_fields['current_stage_code'],
                stage_snapshot=flow_fields['stage_snapshot'],
                frozen_flag=flow_fields['frozen_flag'],
                updated_by=operator_id,
                updated_at=datetime.now(),
            )
        )
