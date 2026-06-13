from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_supplier_ai_dispatch_do import PurchaseSupplierAiDispatch
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.procurement_query_vo import ProcurementAiQueryRequestModel


class ProcurementQueryService:
    """Read-only procurement query service scoped by the current ERP user."""

    CLOSED_DISPATCH_STATUSES = {'closed', 'cancelled'}

    SUPPLIER_ROLE_KEYS = {
        'supplier',
        'supplier_user',
        'entrust_supplier_user',
    }

    ORDER_STATUS_TEXT = {
        '待确认': ('status', 0),
        '已确认': ('status', 1),
        '部分入库': ('status', 2),
        '已完成': ('status', 3),
        '已取消': ('status', 4),
        '待入库': ('status', 0),
        '已入库': ('status', 3),
        '待接单': ('supplier_confirm_status', 0),
        '已接单': ('supplier_confirm_status', 1),
        '拒单': ('supplier_confirm_status', 2),
        '已拒绝': ('supplier_confirm_status', 2),
    }

    SUPPLIER_HIDDEN_ORDER_STATUSES = (4,)
    SUPPLIER_PENDING_DELIVERY_TEXTS = {'待交付', '待交货', '未完成', '没干完', '未发货', '没交完'}

    @classmethod
    async def query_services(
        cls,
        db: AsyncSession,
        query: ProcurementAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if cls._is_supplier_scope(current_user):
            return await cls._query_supplier_orders(db, query, current_user)
        intent = query.intent or 'list_orders'
        if intent == 'order_detail':
            return await cls._query_order_detail(db, query, current_user)
        if intent == 'list_dispatches':
            return await cls._query_dispatches(db, query, current_user)
        if intent == 'dispatch_detail':
            return await cls._query_dispatch_detail(db, query, current_user)
        return await cls._query_orders(db, query, current_user)

    @classmethod
    async def list_suppliers(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
        *,
        keyword: str | None = None,
        receive_site: str | None = None,
        limit: int = 200,
    ) -> dict[str, Any]:
        if cls._is_supplier_scope(current_user):
            return {
                'scope': cls._scope_payload(current_user),
                'total': 0,
                'items': [],
            }
        query = select(Partner).where(
            Partner.partner_type == 2,
            Partner.status == 'active',
            Partner.is_deleted == 0,
        )
        keyword_text = cls._clean_text(keyword)
        if keyword_text:
            like = f'%{keyword_text}%'
            query = query.where(
                or_(
                    Partner.partner_code.like(like),
                    Partner.partner_name.like(like),
                    Partner.category_name.like(like),
                    Partner.region_name.like(like),
                )
            )
        site_text = cls._clean_text(receive_site)
        if site_text:
            site_like = f'%{site_text}%'
            query = query.where(or_(Partner.region_name.is_(None), Partner.region_name.like(site_like)))
        total = await cls._count(db, query)
        rows = (
            await db.scalars(
                query.order_by(
                    Partner.priority.is_(None),
                    Partner.priority,
                    Partner.id,
                ).limit(max(1, min(int(limit or 200), 500)))
            )
        ).all()
        return {
            'scope': cls._scope_payload(current_user),
            'total': total,
            'items': [cls._supplier_payload(row) for row in rows],
        }

    @classmethod
    async def _query_orders(
        cls,
        db: AsyncSession,
        query: ProcurementAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order_query = select(PurchaseOrder).where(PurchaseOrder.is_deleted == 0)
        order_query = cls._apply_order_scope(order_query, current_user)
        order_query = cls._apply_order_filters(order_query, query.filters)
        total = await cls._count(db, order_query)
        orders = (
            await db.scalars(
                order_query.order_by(PurchaseOrder.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        order_payloads = [cls._order_payload(order) for order in orders]
        await cls._attach_details(db, order_payloads)
        await cls._attach_supplier_delivery_progress(db, order_payloads)
        await cls._attach_delivery_rows(db, order_payloads)
        await cls._attach_inbound_rows(db, order_payloads)
        return cls._result(
            query,
            current_user,
            total=total,
            orders=order_payloads,
        )

    @classmethod
    async def _query_order_detail(
        cls,
        db: AsyncSession,
        query: ProcurementAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order_query = select(PurchaseOrder).where(PurchaseOrder.is_deleted == 0)
        order_query = cls._apply_order_scope(order_query, current_user)
        order_query = cls._apply_order_filters(order_query, query.filters)
        order_query = order_query.order_by(PurchaseOrder.id.desc()).limit(1)
        order = (await db.scalars(order_query)).first()
        if order is None:
            return cls._result(query, current_user, total=0, orders=[])

        order_payload = cls._order_payload(order)
        await cls._attach_details(db, [order_payload])
        await cls._attach_supplier_delivery_progress(db, [order_payload], include_details=True)
        await cls._attach_delivery_rows(db, [order_payload])
        await cls._attach_inbound_rows(db, [order_payload])
        return cls._result(
            query,
            current_user,
            total=1,
            orders=[order_payload],
            delivery_plans=order_payload.get('deliveryPlans') or [],
            inbounds=order_payload.get('inbounds') or [],
        )

    @classmethod
    async def _query_supplier_orders(
        cls,
        db: AsyncSession,
        query: ProcurementAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order_query = select(PurchaseOrder).where(PurchaseOrder.is_deleted == 0)
        order_query = cls._apply_order_scope(order_query, current_user)
        order_query = cls._apply_order_filters(order_query, query.filters)
        total = await cls._count(db, order_query)
        orders = (
            await db.scalars(
                order_query.order_by(PurchaseOrder.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        include_details = cls._should_include_supplier_details(query)
        order_payloads = [cls._supplier_order_payload(order) for order in orders]
        await cls._attach_supplier_delivery_progress(db, order_payloads, include_details=include_details)
        return cls._result(
            query,
            current_user,
            total=total,
            orders=order_payloads,
            dispatches=[],
        )

    @classmethod
    async def _query_dispatches(
        cls,
        db: AsyncSession,
        query: ProcurementAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        dispatch_query = select(PurchaseSupplierAiDispatch).where(
            PurchaseSupplierAiDispatch.is_deleted == 0
        )
        dispatch_query = cls._apply_dispatch_scope(dispatch_query, current_user)
        dispatch_query = cls._apply_dispatch_filters(dispatch_query, query.filters, hide_closed_by_default=True)
        total = await cls._count(db, dispatch_query)
        dispatches = (
            await db.scalars(
                dispatch_query.order_by(PurchaseSupplierAiDispatch.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        return cls._result(
            query,
            current_user,
            total=total,
            dispatches=[cls._dispatch_payload(dispatch) for dispatch in dispatches],
        )

    @classmethod
    async def _query_dispatch_detail(
        cls,
        db: AsyncSession,
        query: ProcurementAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        dispatch_query = select(PurchaseSupplierAiDispatch).where(
            PurchaseSupplierAiDispatch.is_deleted == 0
        )
        dispatch_query = cls._apply_dispatch_scope(dispatch_query, current_user)
        dispatch_query = cls._apply_dispatch_filters(dispatch_query, query.filters)
        dispatch = (
            await db.scalars(
                dispatch_query.order_by(PurchaseSupplierAiDispatch.id.desc()).limit(1)
            )
        ).first()
        return cls._result(
            query,
            current_user,
            total=1 if dispatch else 0,
            dispatches=[cls._dispatch_payload(dispatch)] if dispatch else [],
        )

    @classmethod
    def _apply_order_scope(
        cls,
        query: Select,
        current_user: CurrentUserModel,
    ) -> Select:
        user = current_user.user
        if not user or user.admin:
            return query
        partner_id = getattr(user, 'partner_id', None)
        if partner_id is not None:
            return query.where(
                PurchaseOrder.partner_id == int(partner_id),
                PurchaseOrder.status.notin_(cls.SUPPLIER_HIDDEN_ORDER_STATUSES),
            )
        return query.where(PurchaseOrder.buyer_id == int(user.user_id))

    @classmethod
    def _apply_dispatch_scope(
        cls,
        query: Select,
        current_user: CurrentUserModel,
    ) -> Select:
        user = current_user.user
        if not user or user.admin:
            return query
        partner_id = getattr(user, 'partner_id', None)
        if partner_id is not None:
            return query.where(PurchaseSupplierAiDispatch.supplier_id == int(partner_id))
        buyer_order_ids = select(PurchaseOrder.id).where(
            PurchaseOrder.is_deleted == 0,
            PurchaseOrder.buyer_id == int(user.user_id),
        )
        return query.where(
            or_(
                PurchaseSupplierAiDispatch.created_by == int(user.user_id),
                PurchaseSupplierAiDispatch.source_id.in_(buyer_order_ids),
            )
        )

    @classmethod
    def _apply_order_filters(cls, query: Select, filters: dict[str, Any]) -> Select:
        order_id = cls._first_filter(filters, 'orderId', 'id')
        if order_id is not None:
            query = query.where(PurchaseOrder.id == int(order_id))

        order_no = cls._first_filter(filters, 'orderNo', 'purchaseOrderNo')
        if order_no:
            query = query.where(PurchaseOrder.order_no.like(cls._like(str(order_no))))

        source_no = cls._first_filter(filters, 'sourceNo')
        if source_no and not order_no:
            query = query.where(PurchaseOrder.order_no.like(cls._like(str(source_no))))

        keyword = cls._first_filter(filters, 'keyword')
        if keyword:
            keyword_like = cls._like(str(keyword))
            query = query.where(
                or_(
                    PurchaseOrder.order_no.like(keyword_like),
                    PurchaseOrder.request_no.like(keyword_like),
                    PurchaseOrder.partner_name.like(keyword_like),
                    PurchaseOrder.project_no.like(keyword_like),
                    PurchaseOrder.mold_no.like(keyword_like),
                )
            )

        partner_id = cls._first_filter(filters, 'partnerId', 'supplierId')
        if partner_id is not None:
            query = query.where(PurchaseOrder.partner_id == int(partner_id))

        buyer_id = cls._first_filter(filters, 'buyerId')
        if buyer_id is not None:
            query = query.where(PurchaseOrder.buyer_id == int(buyer_id))

        status = cls._first_filter(filters, 'status')
        if status is not None:
            query = query.where(PurchaseOrder.status == int(status))

        supplier_confirm_status = cls._first_filter(filters, 'supplierConfirmStatus')
        if supplier_confirm_status is not None:
            query = query.where(PurchaseOrder.supplier_confirm_status == int(supplier_confirm_status))

        status_text = cls._first_filter(filters, 'statusText')
        if str(status_text or '') in cls.SUPPLIER_PENDING_DELIVERY_TEXTS:
            return query.where(PurchaseOrder.status.notin_((3, 4)))
        status_filter = cls.ORDER_STATUS_TEXT.get(str(status_text or ''))
        if status_filter:
            field_name, value = status_filter
            if field_name == 'supplier_confirm_status':
                query = query.where(PurchaseOrder.supplier_confirm_status == value)
            else:
                query = query.where(PurchaseOrder.status == value)
        return query

    @classmethod
    def _apply_dispatch_filters(
        cls,
        query: Select,
        filters: dict[str, Any],
        *,
        hide_closed_by_default: bool = False,
    ) -> Select:
        dispatch_id = cls._first_filter(filters, 'dispatchId', 'id')
        if dispatch_id is not None:
            query = query.where(PurchaseSupplierAiDispatch.id == int(dispatch_id))

        source_no = cls._first_filter(filters, 'sourceNo', 'orderNo', 'purchaseOrderNo')
        if source_no:
            query = query.where(PurchaseSupplierAiDispatch.source_no.like(cls._like(str(source_no))))

        supplier_id = cls._first_filter(filters, 'supplierId', 'partnerId')
        if supplier_id is not None:
            query = query.where(PurchaseSupplierAiDispatch.supplier_id == int(supplier_id))

        status = cls._first_filter(filters, 'status', 'statusText')
        if status:
            query = query.where(PurchaseSupplierAiDispatch.status.like(cls._like(str(status))))
        elif hide_closed_by_default and dispatch_id is None:
            query = query.where(PurchaseSupplierAiDispatch.status.notin_(cls.CLOSED_DISPATCH_STATUSES))

        keyword = cls._first_filter(filters, 'keyword')
        if keyword:
            keyword_like = cls._like(str(keyword))
            query = query.where(
                or_(
                    PurchaseSupplierAiDispatch.source_no.like(keyword_like),
                    PurchaseSupplierAiDispatch.supplier_name.like(keyword_like),
                    PurchaseSupplierAiDispatch.status.like(keyword_like),
                    PurchaseSupplierAiDispatch.stage.like(keyword_like),
                )
            )
        return query

    @classmethod
    async def _attach_details(cls, db: AsyncSession, orders: list[dict[str, Any]]) -> None:
        order_ids = [int(order['id']) for order in orders if order.get('id') is not None]
        if not order_ids:
            return
        details = (
            await db.scalars(
                select(PurchaseOrderDetail)
                .where(PurchaseOrderDetail.order_id.in_(order_ids))
                .order_by(PurchaseOrderDetail.id.asc())
            )
        ).all()
        grouped: dict[int, list[dict[str, Any]]] = {}
        for detail in details:
            grouped.setdefault(int(detail.order_id), []).append(cls._detail_payload(detail))
        for order in orders:
            order['details'] = grouped.get(int(order['id']), [])

    @classmethod
    async def _attach_delivery_rows(cls, db: AsyncSession, orders: list[dict[str, Any]]) -> None:
        order_ids = [int(order['id']) for order in orders if order.get('id') is not None]
        if not order_ids:
            return
        deliveries = (
            await db.scalars(
                select(PurchaseSupplierDelivery)
                .where(
                    PurchaseSupplierDelivery.purchase_order_id.in_(order_ids),
                    PurchaseSupplierDelivery.is_deleted == 0,
                    or_(
                        PurchaseSupplierDelivery.status.is_(None),
                        PurchaseSupplierDelivery.status != 'cancelled',
                    ),
                )
                .order_by(PurchaseSupplierDelivery.id.desc())
            )
        ).all()
        grouped: dict[int, list[dict[str, Any]]] = {}
        for delivery in deliveries:
            grouped.setdefault(int(delivery.purchase_order_id), []).append(cls._delivery_payload(delivery))
        for order in orders:
            order['deliveryPlans'] = grouped.get(int(order['id']), [])

    @classmethod
    async def _attach_inbound_rows(cls, db: AsyncSession, orders: list[dict[str, Any]]) -> None:
        order_ids = [int(order['id']) for order in orders if order.get('id') is not None]
        if not order_ids:
            return
        inbounds = (
            await db.scalars(
                select(MaterialInbound)
                .where(MaterialInbound.order_id.in_(order_ids), MaterialInbound.is_deleted == 0)
                .order_by(MaterialInbound.id.desc())
            )
        ).all()
        grouped: dict[int, list[dict[str, Any]]] = {}
        for inbound in inbounds:
            grouped.setdefault(int(inbound.order_id), []).append(cls._inbound_payload(inbound))
        for order in orders:
            order['inbounds'] = grouped.get(int(order['id']), [])

    @classmethod
    async def _attach_supplier_delivery_progress(
        cls,
        db: AsyncSession,
        orders: list[dict[str, Any]],
        *,
        include_details: bool = False,
    ) -> None:
        order_ids = [int(order['id']) for order in orders if order.get('id') is not None]
        if not order_ids:
            return
        details = (
            await db.scalars(
                select(PurchaseOrderDetail)
                .where(PurchaseOrderDetail.order_id.in_(order_ids))
                .order_by(PurchaseOrderDetail.id.asc())
            )
        ).all()
        detail_summary, detail_order_map, detail_rows = cls._supplier_detail_index(details)
        delivery_summary, detail_delivery_summary = await cls._supplier_delivery_summary(
            db,
            order_ids,
            detail_order_map,
            detail_summary,
        )
        detail_payloads = (
            cls._supplier_detail_payloads(detail_order_map, detail_rows, detail_delivery_summary)
            if include_details
            else {}
        )
        cls._apply_supplier_progress_to_orders(
            orders,
            detail_summary,
            delivery_summary,
            detail_payloads,
            include_details=include_details,
        )

    @classmethod
    def _supplier_detail_index(
        cls,
        details: list[PurchaseOrderDetail],
    ) -> tuple[dict[int, dict[str, Any]], dict[int, int], dict[int, PurchaseOrderDetail]]:
        detail_summary: dict[int, dict[str, Any]] = {}
        detail_order_map: dict[int, int] = {}
        detail_rows: dict[int, PurchaseOrderDetail] = {}
        for detail in details:
            order_id = int(detail.order_id)
            detail_id = int(detail.id)
            detail_order_map[detail_id] = order_id
            detail_rows[detail_id] = detail
            summary = cls._supplier_order_summary(detail_summary, order_id)
            summary['detailCount'] += 1
            summary['totalQuantity'] += cls._decimal_value(detail.quantity)
        return detail_summary, detail_order_map, detail_rows

    @classmethod
    async def _supplier_delivery_summary(
        cls,
        db: AsyncSession,
        order_ids: list[int],
        detail_order_map: dict[int, int],
        detail_summary: dict[int, dict[str, Any]],
    ) -> tuple[dict[int, Decimal], dict[int, Decimal]]:
        deliveries = (
            await db.scalars(
                select(PurchaseSupplierDelivery)
                .where(
                    PurchaseSupplierDelivery.purchase_order_id.in_(order_ids),
                    PurchaseSupplierDelivery.is_deleted == 0,
                    or_(
                        PurchaseSupplierDelivery.status.is_(None),
                        PurchaseSupplierDelivery.status != 'cancelled',
                    ),
                )
                .order_by(PurchaseSupplierDelivery.id.desc())
            )
        ).all()
        delivery_summary = cls._supplier_delivery_header_summary(deliveries)
        detail_delivery_summary = await cls._supplier_delivery_detail_summary(
            db,
            deliveries,
            detail_order_map,
            detail_summary,
        )
        return delivery_summary, detail_delivery_summary

    @classmethod
    def _supplier_delivery_header_summary(
        cls,
        deliveries: list[PurchaseSupplierDelivery],
    ) -> dict[int, Decimal]:
        delivery_summary: dict[int, Decimal] = {}
        for delivery in deliveries:
            order_id = int(delivery.purchase_order_id)
            delivery_summary[order_id] = delivery_summary.get(
                order_id,
                Decimal('0'),
            ) + cls._decimal_value(delivery.delivery_qty)
        return delivery_summary

    @classmethod
    async def _supplier_delivery_detail_summary(
        cls,
        db: AsyncSession,
        deliveries: list[PurchaseSupplierDelivery],
        detail_order_map: dict[int, int],
        detail_summary: dict[int, dict[str, Any]],
    ) -> dict[int, Decimal]:
        delivery_ids = [int(delivery.id) for delivery in deliveries if delivery.id is not None]
        if not delivery_ids:
            return {}
        delivery_details = (
            await db.scalars(
                select(PurchaseSupplierDeliveryDetail)
                .where(PurchaseSupplierDeliveryDetail.delivery_id.in_(delivery_ids))
                .order_by(PurchaseSupplierDeliveryDetail.id.asc())
            )
        ).all()
        return cls._summarize_supplier_delivery_details(
            delivery_details,
            detail_order_map,
            detail_summary,
        )

    @classmethod
    def _summarize_supplier_delivery_details(
        cls,
        delivery_details: list[PurchaseSupplierDeliveryDetail],
        detail_order_map: dict[int, int],
        detail_summary: dict[int, dict[str, Any]],
    ) -> dict[int, Decimal]:
        detail_delivery_summary: dict[int, Decimal] = {}
        for delivery_detail in delivery_details:
            detail_id = int(delivery_detail.purchase_order_detail_id)
            order_id = detail_order_map.get(detail_id)
            if order_id is None:
                continue
            quantity = cls._decimal_value(delivery_detail.delivery_qty)
            detail_delivery_summary[detail_id] = detail_delivery_summary.get(
                detail_id,
                Decimal('0'),
            ) + quantity
            cls._supplier_order_summary(detail_summary, order_id)['deliveredQuantity'] += quantity
        return detail_delivery_summary

    @classmethod
    def _supplier_detail_payloads(
        cls,
        detail_order_map: dict[int, int],
        detail_rows: dict[int, PurchaseOrderDetail],
        detail_delivery_summary: dict[int, Decimal],
    ) -> dict[int, list[dict[str, Any]]]:
        detail_payloads: dict[int, list[dict[str, Any]]] = {}
        for detail_id, detail in detail_rows.items():
            order_id = detail_order_map[detail_id]
            quantity = cls._decimal_value(detail.quantity)
            delivered_quantity = detail_delivery_summary.get(detail_id, Decimal('0'))
            remaining_quantity = cls._remaining_quantity(quantity, delivered_quantity)
            detail_payloads.setdefault(order_id, []).append(
                cls._supplier_detail_payload(
                    detail,
                    delivered_quantity=delivered_quantity,
                    remaining_quantity=remaining_quantity,
                )
            )
        return detail_payloads

    @classmethod
    def _apply_supplier_progress_to_orders(
        cls,
        orders: list[dict[str, Any]],
        detail_summary: dict[int, dict[str, Any]],
        delivery_summary: dict[int, Decimal],
        detail_payloads: dict[int, list[dict[str, Any]]],
        *,
        include_details: bool,
    ) -> None:
        for order in orders:
            order_id = int(order['id'])
            summary = detail_summary.get(order_id, {})
            total_quantity = summary.get('totalQuantity', Decimal('0'))
            delivered_quantity = summary.get('deliveredQuantity') or delivery_summary.get(
                order_id,
                Decimal('0'),
            )
            remaining_quantity = cls._remaining_quantity(total_quantity, delivered_quantity)
            order['detailCount'] = summary.get('detailCount', 0)
            order['totalQuantity'] = cls._json_value(total_quantity)
            order['deliveredQuantity'] = cls._json_value(delivered_quantity)
            order['remainingQuantity'] = cls._json_value(remaining_quantity)
            order['unfinishedQuantity'] = cls._json_value(remaining_quantity)
            order['deliveryStatus'] = cls._supplier_delivery_status(total_quantity, delivered_quantity)
            if include_details:
                order['details'] = detail_payloads.get(order_id, [])

    @classmethod
    def _supplier_order_summary(
        cls,
        detail_summary: dict[int, dict[str, Any]],
        order_id: int,
    ) -> dict[str, Any]:
        return detail_summary.setdefault(
            order_id,
            {
                'detailCount': 0,
                'totalQuantity': Decimal('0'),
                'deliveredQuantity': Decimal('0'),
            },
        )

    @classmethod
    async def _count(cls, db: AsyncSession, query: Select) -> int:
        return int(
            await db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
            or 0
        )

    @classmethod
    def _result(
        cls,
        query: ProcurementAiQueryRequestModel,
        current_user: CurrentUserModel,
        *,
        total: int = 0,
        orders: list[dict[str, Any]] | None = None,
        dispatches: list[dict[str, Any]] | None = None,
        delivery_plans: list[dict[str, Any]] | None = None,
        arrivals: list[dict[str, Any]] | None = None,
        inbounds: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return {
            'intent': query.intent,
            'scope': cls._scope_payload(current_user),
            'question': query.question,
            'filters': query.filters,
            'pageNum': query.page_num,
            'pageSize': query.page_size,
            'total': total,
            'orders': orders or [],
            'dispatches': dispatches or [],
            'deliveryPlans': delivery_plans or [],
            'arrivals': arrivals or [],
            'inbounds': inbounds or [],
        }

    @classmethod
    def _scope_payload(cls, current_user: CurrentUserModel) -> dict[str, Any]:
        user = current_user.user
        if not user:
            return {'type': 'anonymous'}
        if user.admin:
            scope_type = 'admin'
        elif getattr(user, 'partner_id', None) is not None:
            scope_type = 'supplier'
        else:
            scope_type = 'buyer'
        return {
            'type': scope_type,
            'userId': user.user_id,
            'userName': user.user_name,
            'nickName': user.nick_name,
            'partnerId': user.partner_id,
            'partnerName': user.partner_name,
            'roleKeys': sorted(cls._role_keys(current_user)),
        }

    @classmethod
    def _is_supplier_scope(cls, current_user: CurrentUserModel) -> bool:
        user = current_user.user
        if not user or user.admin:
            return False
        return getattr(user, 'partner_id', None) is not None

    @classmethod
    def _should_include_supplier_details(cls, query: ProcurementAiQueryRequestModel) -> bool:
        if query.intent == 'order_detail':
            return True
        return cls._first_filter(query.filters, 'orderId', 'id', 'orderNo', 'purchaseOrderNo', 'sourceNo') is not None

    @classmethod
    def _role_keys(cls, current_user: CurrentUserModel) -> set[str]:
        role_keys: set[str] = set()
        for role in current_user.roles or []:
            if isinstance(role, str) and role:
                role_keys.add(role)
        user = current_user.user
        for role in list(getattr(user, 'role', []) or []):
            role_key = getattr(role, 'role_key', None)
            if role_key:
                role_keys.add(str(role_key))
        return role_keys

    @staticmethod
    def _offset(query: ProcurementAiQueryRequestModel) -> int:
        return max(query.page_num - 1, 0) * query.page_size

    @staticmethod
    def _first_filter(filters: dict[str, Any], *keys: str) -> Any | None:
        for key in keys:
            value = filters.get(key)
            if value not in (None, ''):
                return value
        return None

    @staticmethod
    def _like(value: str) -> str:
        return f'%{value.strip()}%'

    @classmethod
    def _order_payload(cls, order: PurchaseOrder) -> dict[str, Any]:
        return {
            'id': cls._json_value(order.id),
            'orderId': cls._json_value(order.id),
            'orderNo': cls._json_value(order.order_no),
            'requestId': cls._json_value(order.request_id),
            'requestNo': cls._json_value(order.request_no),
            'contractNo': cls._json_value(order.contract_no),
            'projectNo': cls._json_value(order.project_no),
            'moldNo': cls._json_value(order.mold_no),
            'partnerId': cls._json_value(order.partner_id),
            'partnerName': cls._json_value(order.partner_name),
            'supplierName': cls._json_value(order.partner_name),
            'receiveMode': cls._json_value(order.receive_mode),
            'receivePartyName': cls._json_value(order.receive_party_name),
            'totalAmount': cls._json_value(order.total_amount),
            'status': cls._json_value(order.status),
            'supplierConfirmStatus': cls._json_value(order.supplier_confirm_status),
            'supplierConfirmTime': cls._json_value(order.supplier_confirm_time),
            'orderDate': cls._json_value(order.order_date),
            'expectedDate': cls._json_value(order.expected_date),
            'paymentStatus': cls._json_value(order.payment_status),
            'paymentAmount': cls._json_value(order.payment_amount),
            'buyerId': cls._json_value(order.buyer_id),
            'buyerName': cls._json_value(order.buyer_name),
            'remark': cls._json_value(order.remark),
            'createdAt': cls._json_value(order.created_at),
            'updatedAt': cls._json_value(order.updated_at),
        }

    @classmethod
    def _supplier_order_payload(cls, order: PurchaseOrder) -> dict[str, Any]:
        return {
            'id': cls._json_value(order.id),
            'orderId': cls._json_value(order.id),
            'orderNo': cls._json_value(order.order_no),
            'status': cls._json_value(order.status),
            'statusText': cls._order_status_text(order.status),
            'supplierConfirmStatus': cls._json_value(order.supplier_confirm_status),
            'expectedDate': cls._json_value(order.expected_date),
            'updatedAt': cls._json_value(order.updated_at),
        }

    @classmethod
    def _supplier_detail_payload(
        cls,
        detail: PurchaseOrderDetail,
        *,
        delivered_quantity: Decimal,
        remaining_quantity: Decimal,
    ) -> dict[str, Any]:
        quantity = cls._decimal_value(detail.quantity)
        return {
            'id': cls._json_value(detail.id),
            'orderDetailId': cls._json_value(detail.id),
            'orderId': cls._json_value(detail.order_id),
            'orderNo': cls._json_value(detail.order_no),
            'materialNo': cls._json_value(detail.material_no),
            'materialName': cls._json_value(detail.material_name),
            'moldNo': cls._json_value(detail.mold_no),
            'partId': cls._json_value(detail.part_id),
            'partName': cls._json_value(detail.part_name),
            'specification': cls._json_value(detail.specification),
            'unit': cls._json_value(detail.unit),
            'quantity': cls._json_value(quantity),
            'deliveredQuantity': cls._json_value(delivered_quantity),
            'inboundQuantity': cls._json_value(detail.inbound_quantity),
            'remainingQuantity': cls._json_value(remaining_quantity),
            'unfinishedQuantity': cls._json_value(remaining_quantity),
            'deliveryStatus': cls._supplier_delivery_status(quantity, delivered_quantity),
            'status': cls._json_value(detail.status),
        }

    @classmethod
    def _order_status_text(cls, status: Any) -> str:
        return {0: '待确认', 1: '已确认', 2: '交付中', 3: '已完成'}.get(status, '进行中')

    @classmethod
    def _detail_payload(cls, detail: PurchaseOrderDetail) -> dict[str, Any]:
        return {
            'id': cls._json_value(detail.id),
            'orderId': cls._json_value(detail.order_id),
            'orderNo': cls._json_value(detail.order_no),
            'materialId': cls._json_value(detail.material_id),
            'materialNo': cls._json_value(detail.material_no),
            'materialName': cls._json_value(detail.material_name),
            'materialMark': cls._json_value(detail.material_mark),
            'specification': cls._json_value(detail.specification),
            'unit': cls._json_value(detail.unit),
            'quantity': cls._json_value(detail.quantity),
            'unitPrice': cls._json_value(detail.unit_price),
            'totalPrice': cls._json_value(detail.total_price),
            'moldNo': cls._json_value(detail.mold_no),
            'partId': cls._json_value(detail.part_id),
            'partName': cls._json_value(detail.part_name),
            'inboundQuantity': cls._json_value(detail.inbound_quantity),
            'status': cls._json_value(detail.status),
            'supplierProgressPercent': cls._json_value(detail.supplier_progress_percent),
            'supplierEstFinishTime': cls._json_value(detail.supplier_est_finish_time),
            'latestExpectedDate': cls._json_value(detail.latest_expected_date),
            'delayFlag': cls._json_value(detail.delay_flag),
            'delayReason': cls._json_value(detail.delay_reason),
            'remark': cls._json_value(detail.remark),
        }

    @classmethod
    def _dispatch_payload(cls, dispatch: PurchaseSupplierAiDispatch) -> dict[str, Any]:
        return {
            'id': cls._json_value(dispatch.id),
            'dispatchId': cls._json_value(dispatch.id),
            'sourceType': cls._json_value(dispatch.source_type),
            'sourceId': cls._json_value(dispatch.source_id),
            'sourceNo': cls._json_value(dispatch.source_no),
            'orderNo': cls._json_value(dispatch.source_no),
            'supplierId': cls._json_value(dispatch.supplier_id),
            'supplierCode': cls._json_value(dispatch.supplier_code),
            'supplierName': cls._json_value(dispatch.supplier_name),
            'stage': cls._json_value(dispatch.stage),
            'status': cls._json_value(dispatch.status),
            'priorityIndex': cls._json_value(dispatch.priority_index),
            'payload': cls._json_value(dispatch.payload),
            'reply': cls._json_value(dispatch.reply),
            'publishedAt': cls._json_value(dispatch.published_at),
            'repliedAt': cls._json_value(dispatch.replied_at),
            'deadlineAt': cls._json_value(dispatch.deadline_at),
            'expiredAt': cls._json_value(dispatch.expired_at),
            'closedAt': cls._json_value(dispatch.closed_at),
            'closedReason': cls._json_value(dispatch.closed_reason),
            'externalOrderId': cls._json_value(dispatch.external_order_id),
            'externalSessionId': cls._json_value(dispatch.external_session_id),
            'remark': cls._json_value(dispatch.remark),
        }

    @classmethod
    def _delivery_payload(cls, delivery: PurchaseSupplierDelivery) -> dict[str, Any]:
        return {
            'id': cls._json_value(delivery.id),
            'deliveryNo': cls._json_value(delivery.delivery_no),
            'orderId': cls._json_value(delivery.purchase_order_id),
            'orderNo': cls._json_value(delivery.purchase_order_no),
            'partnerId': cls._json_value(delivery.partner_id),
            'partnerName': cls._json_value(delivery.partner_name),
            'deliveryQty': cls._json_value(delivery.delivery_qty),
            'arrivalConfirmedQty': cls._json_value(delivery.arrival_confirmed_qty),
            'receivedQty': cls._json_value(delivery.received_qty),
            'logisticsNo': cls._json_value(delivery.logistics_no),
            'deliveryTime': cls._json_value(delivery.delivery_time),
            'expectedArrivalTime': cls._json_value(delivery.expected_arrival_time),
            'receiveSiteName': cls._json_value(delivery.receive_site_name),
            'status': cls._json_value(delivery.status),
            'arrivalStatus': cls._json_value(delivery.arrival_status),
            'remark': cls._json_value(delivery.remark),
        }

    @classmethod
    def _inbound_payload(cls, inbound: MaterialInbound) -> dict[str, Any]:
        return {
            'id': cls._json_value(inbound.id),
            'inboundNo': cls._json_value(inbound.inbound_no),
            'orderId': cls._json_value(inbound.order_id),
            'orderNo': cls._json_value(inbound.order_no),
            'partnerId': cls._json_value(inbound.partner_id),
            'partnerName': cls._json_value(inbound.partner_name),
            'totalQuantity': cls._json_value(inbound.total_quantity),
            'totalAmount': cls._json_value(inbound.total_amount),
            'status': cls._json_value(inbound.status),
            'inboundDate': cls._json_value(inbound.inbound_date),
            'warehouse': cls._json_value(inbound.warehouse),
            'inspectorName': cls._json_value(inbound.inspector_name),
            'remark': cls._json_value(inbound.remark),
        }

    @classmethod
    def _decimal_value(cls, value: Any) -> Decimal:
        if value is None:
            return Decimal('0')
        if isinstance(value, Decimal):
            return value
        try:
            return Decimal(str(value))
        except Exception:
            return Decimal('0')

    @classmethod
    def _remaining_quantity(cls, total_quantity: Decimal, delivered_quantity: Decimal) -> Decimal:
        remaining_quantity = total_quantity - delivered_quantity
        if remaining_quantity < 0:
            return Decimal('0')
        return remaining_quantity

    @classmethod
    def _supplier_delivery_status(
        cls,
        total_quantity: Decimal,
        delivered_quantity: Decimal,
    ) -> str:
        if total_quantity > 0 and delivered_quantity >= total_quantity:
            return '已发货完成'
        if delivered_quantity > 0:
            return '部分发货'
        return '未发货'

    @classmethod
    def _supplier_payload(cls, row: Partner) -> dict[str, Any]:
        return {
            'id': cls._json_value(row.id),
            'externalSupplierId': cls._json_value(row.id),
            'supplierId': cls._json_value(row.id),
            'partnerId': cls._json_value(row.id),
            'supplierCode': cls._json_value(row.partner_code),
            'supplierName': cls._json_value(row.partner_name),
            'category': cls._json_value(row.category_name),
            'region': cls._json_value(row.region_name),
            'provinceCode': cls._json_value(row.province_code),
            'cityCode': cls._json_value(row.city_code),
            'districtCode': cls._json_value(row.district_code),
            'address': cls._json_value(row.address),
            'contactName': cls._json_value(row.contact_name),
            'contactPhone': cls._json_value(row.contact_phone),
            'supplierRank': cls._json_value(row.priority),
            'paymentTerms': cls._json_value(row.payment_terms),
            'isActive': row.status == 'active' and row.is_deleted == 0,
            'status': cls._json_value(row.status),
            'remark': cls._json_value(row.remark),
            'source': 'erp_partner',
        }

    @classmethod
    def _clean_text(cls, value: Any) -> str | None:
        if value in (None, ''):
            return None
        text = str(value).strip()
        return text or None

    @classmethod
    def _json_value(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, datetime | date):
            return value.isoformat()
        if isinstance(value, list):
            return [cls._json_value(item) for item in value]
        if isinstance(value, dict):
            return {key: cls._json_value(item) for key, item in value.items()}
        if isinstance(value, Iterable) and not isinstance(value, str | bytes | bytearray):
            return [cls._json_value(item) for item in value]
        return value
