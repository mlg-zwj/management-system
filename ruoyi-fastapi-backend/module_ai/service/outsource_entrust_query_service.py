"""Read-only queries for entrust EO fulfillment orders used by outsource AI."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_query_vo import OutsourceAiQueryRequestModel
from module_entrust.entity.do.entrust_do import (
    EntrustMold,
    EntrustOrderPart,
    EntrustOutsourceOrder,
    EntrustOutsourceRequest,
    EntrustProject,
    EntrustSupplier,
)
from module_entrust.service.entrust_order_display import (
    ORDER_STAGE_LABELS,
    display_order_status_label,
    stage_label,
)
from module_entrust.service.order_fulfillment_constants import ORDER_STATUS_OPEN
from module_entrust.service.order_fulfillment_service import OrderFulfillmentService


class OutsourceEntrustQueryService:
    """Query entrust_outsource_orders (EO-*) for AI outsource read paths."""

    STAGE_LABELS = ORDER_STAGE_LABELS

    STATUS_TEXT_TO_STAGE = {
        '待接单': 'pending_accept',
        '待发单': 'pending_accept',
        '已发单': 'accepted',
        '生产中': 'producing',
        '已完成': 'delivered',
    }

    @classmethod
    async def list_orders(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
        *,
        include_parts: bool = False,
    ) -> tuple[int, list[dict[str, Any]]]:
        order_query = select(EntrustOutsourceOrder)
        order_query = cls._apply_scope(order_query, current_user)
        order_query = await cls._apply_filters(db, order_query, query.filters or {})
        total = await cls._count(db, order_query)
        rows = (
            await db.scalars(
                order_query.order_by(EntrustOutsourceOrder.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        payloads = [
            await cls._order_payload(db, row, include_parts=include_parts)
            for row in rows
        ]
        return total, payloads

    @classmethod
    async def order_detail(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any] | None:
        order_query = select(EntrustOutsourceOrder)
        order_query = cls._apply_scope(order_query, current_user)
        order_query = await cls._apply_filters(db, order_query, query.filters or {})
        order = (await db.scalars(order_query.order_by(EntrustOutsourceOrder.id.desc()).limit(1))).first()
        if order is None:
            return None
        payload = await cls._order_payload(db, order, include_parts=True)
        return payload

    @classmethod
    async def count_pending_accept(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
        *,
        filters: dict[str, Any] | None = None,
    ) -> int:
        order_query = select(EntrustOutsourceOrder).where(
            EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
            EntrustOutsourceOrder.stage == 'pending_accept',
        )
        order_query = cls._apply_scope(order_query, current_user)
        order_query = await cls._apply_filters(db, order_query, filters or {})
        return await cls._count(db, order_query)

    @classmethod
    async def _order_payload(
        cls,
        db: AsyncSession,
        row: EntrustOutsourceOrder,
        *,
        include_parts: bool = False,
    ) -> dict[str, Any]:
        supplier_name = None
        if row.supplier_id:
            supplier_name = (
                await db.execute(
                    select(EntrustSupplier.name).where(EntrustSupplier.id == int(row.supplier_id))
                )
            ).scalar_one_or_none()

        project_no = None
        if row.project_id:
            project_no = (
                await db.execute(
                    select(EntrustProject.project_no).where(EntrustProject.id == int(row.project_id))
                )
            ).scalar_one_or_none()

        stage = str(row.stage or '')
        material_preparation = None
        if row.request_id:
            material_preparation = (
                await db.execute(
                    select(EntrustOutsourceRequest.material_preparation).where(
                        EntrustOutsourceRequest.id == int(row.request_id)
                    )
                )
            ).scalar_one_or_none()
        if material_preparation == 'supplier':
            material_supply_status = 'not_required'
        else:
            material_supply_status = await OrderFulfillmentService.calc_material_supply_ship_status(
                db,
                int(row.id),
            )
        display_row = {
            'status': row.status,
            'stage': stage,
            'material_preparation': material_preparation,
            'material_supply_status': material_supply_status,
        }
        menu_status_label = display_order_status_label(display_row)
        payload: dict[str, Any] = {
            'id': cls._json_value(row.id),
            'orderNo': cls._json_value(row.order_no),
            'projectId': cls._json_value(row.project_id),
            'projectNo': cls._json_value(project_no),
            'supplierId': cls._json_value(row.supplier_id),
            'supplierName': cls._json_value(supplier_name),
            'processName': cls._json_value(row.process_name),
            'quantity': cls._json_value(row.quantity),
            'unitPrice': cls._json_value(row.unit_price),
            'totalAmount': cls._json_value(row.total_amount),
            'status': cls._json_value(row.status),
            'statusLabel': menu_status_label,
            'menuStatusLabel': menu_status_label,
            'stage': stage,
            'stageLabel': stage_label(stage),
            'materialPreparation': cls._json_value(material_preparation),
            'materialSupplyStatus': cls._json_value(material_supply_status),
            'planDeliveryDate': cls._json_value(row.plan_delivery_date),
            'actualDeliveryDate': cls._json_value(row.actual_delivery_date),
            'qualityStatus': cls._json_value(row.quality_status),
            'remark': cls._json_value(row.remark),
            'createdAt': cls._json_value(row.created_at),
            'updatedAt': cls._json_value(row.updated_at),
            'dataSource': 'entrust_outsource_orders',
            'dataSourceLabel': '委外工单',
            'outsourceScope': cls._json_value(row.outsource_type) or 'part',
            'outsourceScopeLabel': '工序委外'
            if str(row.outsource_type or '') == 'operation'
            else '零件委外',
        }
        part_rows = (
            await db.scalars(
                select(EntrustOrderPart)
                .where(EntrustOrderPart.order_id == row.id)
                .order_by(EntrustOrderPart.id.asc())
            )
        ).all()
        if part_rows:
            first_part = part_rows[0]
            payload['moldNo'] = cls._json_value(first_part.mold_code)
            if len(part_rows) == 1:
                payload['partNo'] = cls._json_value(first_part.part_no)
                payload['partName'] = cls._json_value(first_part.part_name)
            else:
                payload['partNo'] = f'{first_part.part_no or "-"} 等{len(part_rows)}件'
                payload['partName'] = cls._json_value(first_part.part_name)
            payload['partCount'] = len(part_rows)
        if include_parts:
            payload['parts'] = [
                {
                    'partNo': cls._json_value(part.part_no),
                    'partName': cls._json_value(part.part_name),
                    'moldCode': cls._json_value(part.mold_code),
                    'orderQty': cls._json_value(part.order_qty),
                }
                for part in part_rows
            ]
        return payload

    @classmethod
    def _apply_scope(cls, query: Select, current_user: CurrentUserModel) -> Select:
        user = current_user.user
        if not user or user.admin:
            return query
        partner_id = getattr(user, 'partner_id', None)
        if partner_id is not None:
            return query.where(EntrustOutsourceOrder.supplier_id == int(partner_id))
        return query

    @classmethod
    async def _apply_filters(
        cls,
        db: AsyncSession,
        query: Select,
        filters: dict[str, Any],
    ) -> Select:
        order_id = cls._first_filter(filters, 'orderId', 'id')
        if order_id is not None:
            query = query.where(EntrustOutsourceOrder.id == int(order_id))

        order_no = cls._first_filter(filters, 'orderNo', 'outsourceOrderNo')
        if order_no:
            query = query.where(EntrustOutsourceOrder.order_no.ilike(f'%{str(order_no).strip()}%'))

        project_no = cls._first_filter(filters, 'projectNo')
        if project_no:
            project_ids = [
                int(item)
                for item in (
                    await db.scalars(
                        select(EntrustProject.id).where(
                            EntrustProject.project_no.ilike(f'%{str(project_no).strip()}%')
                        )
                    )
                ).all()
                if item is not None
            ]
            if project_ids:
                query = query.where(EntrustOutsourceOrder.project_id.in_(sorted(set(project_ids))))
            else:
                query = query.where(EntrustOutsourceOrder.id == -1)

        supplier_id = cls._first_filter(filters, 'supplierId', 'partnerId')
        if supplier_id is not None:
            query = query.where(EntrustOutsourceOrder.supplier_id == int(supplier_id))

        mold_no = cls._first_filter(filters, 'moldNo')
        keyword = cls._first_filter(filters, 'keyword')
        part_keyword = mold_no or keyword
        if part_keyword:
            part_like = f'%{str(part_keyword).strip()}%'
            order_ids = [
                int(item)
                for item in (
                    await db.scalars(
                        select(EntrustOrderPart.order_id).where(
                            or_(
                                EntrustOrderPart.part_no.ilike(part_like),
                                EntrustOrderPart.part_name.ilike(part_like),
                                EntrustOrderPart.mold_code.ilike(part_like),
                            )
                        )
                    )
                ).all()
                if item is not None
            ]
            mold_project_ids = [
                int(item)
                for item in (
                    await db.scalars(
                        select(EntrustMold.project_id).where(
                            EntrustMold.name.ilike(f'%{str(part_keyword).strip()}%')
                        )
                    )
                ).all()
                if item is not None
            ]
            conditions = []
            if order_ids:
                conditions.append(EntrustOutsourceOrder.id.in_(sorted(set(order_ids))))
            if mold_project_ids:
                conditions.append(EntrustOutsourceOrder.project_id.in_(sorted(set(mold_project_ids))))
            conditions.append(EntrustOutsourceOrder.order_no.ilike(part_like))
            conditions.append(EntrustOutsourceOrder.process_name.ilike(part_like))
            query = query.where(or_(*conditions))

        status_text = cls._first_filter(filters, 'statusText')
        if status_text:
            stage = cls.STATUS_TEXT_TO_STAGE.get(str(status_text).strip())
            if stage == 'pending_accept':
                query = query.where(
                    EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
                    EntrustOutsourceOrder.stage == 'pending_accept',
                )
            elif stage:
                query = query.where(EntrustOutsourceOrder.stage == stage)

        active_only = cls._first_filter(filters, 'activeOnly', 'activeScope')
        if active_only in (True, 'true', 'active', '1', 1):
            query = query.where(
                EntrustOutsourceOrder.status == ORDER_STATUS_OPEN,
                EntrustOutsourceOrder.stage.notin_(('delivered',)),
            )
        return query

    @classmethod
    async def _count(cls, db: AsyncSession, query: Select) -> int:
        return int((await db.scalar(select(func.count()).select_from(query.subquery()))) or 0)

    @classmethod
    def _offset(cls, query: OutsourceAiQueryRequestModel) -> int:
        return (query.page_num - 1) * query.page_size

    @classmethod
    def _first_filter(cls, filters: dict[str, Any] | None, *keys: str) -> Any:
        data = filters or {}
        for key in keys:
            if key in data and data[key] not in (None, ''):
                return data[key]
        return None

    @classmethod
    def _json_value(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value
