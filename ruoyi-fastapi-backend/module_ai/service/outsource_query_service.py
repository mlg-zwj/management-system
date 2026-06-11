from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.outsource_batch_do import OutsourceBatch, OutsourceBatchItem
from module_admin.entity.do.outsource_order_do import OutsourceOrder, OutsourceTracking
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_query_vo import OutsourceAiQueryRequestModel
from module_ai.service.outsource_action_service import OutsourceActionService
from module_entrust.entity.do.entrust_do import EntrustMold, EntrustProject


class OutsourceQueryService:
    """Read-only outsource query service scoped by the current ERP user."""

    ORDER_STATUS_TEXT = {
        '待发单': 0,
        '已发单': 1,
        '生产中': 2,
        '已完成': 3,
        '已取消': 4,
        '待检': ('quality_status', 0),
        '合格': ('quality_status', 1),
        '不合格': ('quality_status', 2),
    }

    BATCH_STATUS_TEXT = {
        '草稿': 0,
        '已导出': 1,
        '已发外': 2,
        '已发出': 2,
        '已完成': 3,
        '已作废': 4,
    }

    ORDER_STATUS_LABELS = {
        0: '待发单',
        1: '已发单',
        2: '生产中',
        3: '已完成',
        4: '已取消',
    }

    BATCH_STATUS_LABELS = {
        0: '草稿',
        1: '已导出',
        2: '已发外',
        3: '已完成',
        4: '已作废',
    }

    QUALITY_STATUS_LABELS = {
        0: '待检',
        1: '合格',
        2: '不合格',
    }

    PROJECT_STATUS_LABELS = {
        'drafted': '草稿',
        'pending_decision': '待决策',
        'confirmed': '已确认',
        'in_progress': '进行中',
        'completed': '已完成',
    }

    PENDING_PROJECT_STATUSES = ('drafted', 'pending_decision')

    @classmethod
    async def query_services(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        intent = query.intent or 'list_orders'
        if intent == 'order_detail':
            return await cls._query_order_detail(db, query, current_user)
        if intent == 'list_batches':
            return await cls._query_batches(db, query, current_user)
        if intent == 'batch_detail':
            return await cls._query_batch_detail(db, query, current_user)
        if intent == 'list_pending_projects':
            return await cls._query_pending_outsource(db, query, current_user)
        if intent == 'list_match_suppliers':
            return await cls._query_match_suppliers(db, query, current_user)
        if intent == 'list_mold_outsource':
            return await cls._query_mold_outsource(db, query, current_user)
        return await cls._query_orders(db, query, current_user)

    @classmethod
    async def _query_match_suppliers(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        project_no = cls._first_filter(query.filters, 'projectNo')
        project_id = cls._first_filter(query.filters, 'projectId', 'id')
        result = await OutsourceActionService.query_match_suppliers(
            db,
            project_no=str(project_no) if project_no not in (None, '') else None,
            project_id=int(project_id) if project_id not in (None, '') else None,
            question=query.question,
        )
        status = str(result.get('status') or 'ok')
        if status != 'ok':
            payload = cls._result(query, current_user, total=0, projects=[])
            payload['status'] = status
            payload['message'] = result.get('message')
            payload['matchResult'] = None
            payload['suppliers'] = []
            return payload

        project = result.get('project') if isinstance(result.get('project'), dict) else {}
        match_result = result.get('matchResult') if isinstance(result.get('matchResult'), dict) else {}
        suppliers = cls._flatten_match_suppliers(match_result)
        payload = cls._result(
            query,
            current_user,
            total=len(suppliers),
            projects=[project] if project else [],
            pending_summary={
                'matchedSupplierCount': len(suppliers),
                'outsourceType': match_result.get('outsource_type'),
            },
        )
        payload['status'] = status
        payload['message'] = result.get('message')
        payload['matchResult'] = match_result
        payload['suppliers'] = suppliers
        return payload

    @classmethod
    def _flatten_match_suppliers(cls, match_result: dict[str, Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        groups = match_result.get('groups') if isinstance(match_result.get('groups'), dict) else {}
        for group_key in ('A', 'B', 'C'):
            for row in groups.get(group_key, []) or []:
                if isinstance(row, dict):
                    rows.append({**row, 'group': group_key})
        return rows

    @classmethod
    async def _query_mold_outsource(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        mold_no = cls._first_filter(query.filters, 'moldNo')
        if not mold_no:
            payload = cls._result(query, current_user, total=0, projects=[], orders=[])
            payload['status'] = 'missing_mold_no'
            payload['message'] = '请在消息里提供模号，例如 M250238-P4。'
            return payload

        mold_like = cls._like(str(mold_no))
        mold_project_ids = [
            int(item)
            for item in (
                await db.scalars(
                    select(EntrustMold.project_id).where(EntrustMold.name.ilike(mold_like))
                )
            ).all()
            if item is not None
        ]

        project_query = select(EntrustProject).order_by(EntrustProject.created_at.desc())
        if mold_project_ids:
            project_query = project_query.where(EntrustProject.id.in_(sorted(set(mold_project_ids))))
        else:
            project_query = project_query.where(EntrustProject.id == -1)

        project_rows = (
            await db.scalars(project_query.offset(cls._offset(query)).limit(query.page_size))
        ).all()
        projects = [await cls._project_payload(db, row) for row in project_rows]

        order_query_model = OutsourceAiQueryRequestModel(
            intent='list_orders',
            scope=query.scope,
            question=query.question,
            filters={'moldNo': str(mold_no)},
            page_num=query.page_num,
            page_size=query.page_size,
            read_only=True,
        )
        order_result = await cls._query_orders(db, order_query_model, current_user)
        orders = order_result.get('orders') or []

        return cls._result(
            query,
            current_user,
            total=len(projects) + int(order_result.get('total') or 0),
            projects=projects,
            orders=orders,
            pending_summary={
                'moldNo': str(mold_no),
                'projectCount': len(projects),
                'orderCount': int(order_result.get('total') or 0),
            },
        )

    @classmethod
    async def _query_pending_outsource(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        pending_query = dict(query.filters or {})
        pending_query.setdefault('statusText', '待发单')
        pending_order_query = OutsourceAiQueryRequestModel(
            intent='list_orders',
            scope=query.scope,
            question=query.question,
            filters=pending_query,
            page_num=query.page_num,
            page_size=query.page_size,
            read_only=True,
        )
        order_result = await cls._query_orders(db, pending_order_query, current_user)

        project_query = select(EntrustProject).where(
            EntrustProject.status.in_(cls.PENDING_PROJECT_STATUSES),
        )
        mold_no = cls._first_filter(query.filters, 'moldNo')
        if mold_no:
            mold_project_ids = [
                int(item)
                for item in (
                    await db.scalars(
                        select(EntrustMold.project_id).where(
                            EntrustMold.name.ilike(cls._like(str(mold_no)))
                        )
                    )
                ).all()
                if item is not None
            ]
            project_query = (
                project_query.where(EntrustProject.id.in_(sorted(set(mold_project_ids))))
                if mold_project_ids
                else project_query.where(EntrustProject.id == -1)
            )

        total_projects = await cls._count(db, project_query)
        project_rows = (
            await db.scalars(
                project_query.order_by(EntrustProject.created_at.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        projects = [await cls._project_payload(db, row) for row in project_rows]

        return cls._result(
            query,
            current_user,
            total=int(order_result.get('total') or 0) + int(total_projects or 0),
            orders=order_result.get('orders') or [],
            projects=projects,
            pending_summary={
                'pendingOrderCount': order_result.get('total') or 0,
                'pendingProjectCount': total_projects,
                'moldNo': str(mold_no) if mold_no else None,
            },
        )

    @classmethod
    async def _query_orders(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order_query = select(OutsourceOrder).where(OutsourceOrder.is_deleted == 0)
        order_query = cls._apply_order_scope(order_query, current_user)
        order_query = cls._apply_order_filters(order_query, query.filters)
        total = await cls._count(db, order_query)
        orders = (
            await db.scalars(
                order_query.order_by(OutsourceOrder.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        return cls._result(
            query,
            current_user,
            total=total,
            orders=[cls._order_payload(order) for order in orders],
        )

    @classmethod
    async def _query_order_detail(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order_query = select(OutsourceOrder).where(OutsourceOrder.is_deleted == 0)
        order_query = cls._apply_order_scope(order_query, current_user)
        order_query = cls._apply_order_filters(order_query, query.filters)
        order = (await db.scalars(order_query.order_by(OutsourceOrder.id.desc()).limit(1))).first()
        if order is None:
            return cls._result(query, current_user, total=0, orders=[])

        order_payload = cls._order_payload(order)
        tracking_rows = (
            await db.scalars(
                select(OutsourceTracking)
                .where(OutsourceTracking.outsource_order_id == order.id)
                .order_by(OutsourceTracking.tracking_time.desc().nullslast(), OutsourceTracking.id.desc())
                .limit(20)
            )
        ).all()
        order_payload['tracking'] = [cls._tracking_payload(row) for row in tracking_rows]
        return cls._result(
            query,
            current_user,
            total=1,
            orders=[order_payload],
            order=order_payload,
        )

    @classmethod
    async def _query_batches(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        batch_query = select(OutsourceBatch).where(OutsourceBatch.is_deleted == 0)
        batch_query = cls._apply_batch_scope(batch_query, current_user)
        batch_query = cls._apply_batch_filters(batch_query, query.filters)
        total = await cls._count(db, batch_query)
        batches = (
            await db.scalars(
                batch_query.order_by(OutsourceBatch.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        return cls._result(
            query,
            current_user,
            total=total,
            batches=[cls._batch_payload(batch) for batch in batches],
        )

    @classmethod
    async def _query_batch_detail(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        batch_query = select(OutsourceBatch).where(OutsourceBatch.is_deleted == 0)
        batch_query = cls._apply_batch_scope(batch_query, current_user)
        batch_query = cls._apply_batch_filters(batch_query, query.filters)
        batch = (await db.scalars(batch_query.order_by(OutsourceBatch.id.desc()).limit(1))).first()
        if batch is None:
            return cls._result(query, current_user, total=0, batches=[], items=[])

        batch_payload = cls._batch_payload(batch)
        items = (
            await db.scalars(
                select(OutsourceBatchItem)
                .where(
                    OutsourceBatchItem.batch_id == batch.id,
                    OutsourceBatchItem.is_deleted == 0,
                )
                .order_by(OutsourceBatchItem.id.asc())
                .limit(max(query.page_size, 20))
            )
        ).all()
        item_payloads = [cls._batch_item_payload(item) for item in items]
        batch_payload['items'] = item_payloads
        return cls._result(
            query,
            current_user,
            total=1,
            batches=[batch_payload],
            batch=batch_payload,
            items=item_payloads,
        )

    @classmethod
    def _apply_order_scope(cls, query: Select, current_user: CurrentUserModel) -> Select:
        user = current_user.user
        if not user or getattr(user, 'admin', False):
            return query
        partner_id = getattr(user, 'partner_id', None)
        if partner_id is not None:
            return query.where(OutsourceOrder.supplier_id == int(partner_id))
        return query

    @classmethod
    def _apply_batch_scope(cls, query: Select, current_user: CurrentUserModel) -> Select:
        user = current_user.user
        if not user or getattr(user, 'admin', False):
            return query
        partner_id = getattr(user, 'partner_id', None)
        if partner_id is not None:
            return query.where(OutsourceBatch.supplier_id == int(partner_id))
        return query

    @classmethod
    def _apply_order_filters(cls, query: Select, filters: dict[str, Any]) -> Select:
        order_id = cls._first_filter(filters, 'orderId', 'id')
        if order_id is not None:
            query = query.where(OutsourceOrder.id == int(order_id))

        order_no = cls._first_filter(filters, 'orderNo', 'outsourceOrderNo')
        if order_no:
            query = query.where(OutsourceOrder.order_no.like(cls._like(str(order_no))))

        source_no = cls._first_filter(filters, 'sourceNo')
        if source_no:
            query = query.where(OutsourceOrder.source_no.like(cls._like(str(source_no))))

        mold_no = cls._first_filter(filters, 'moldNo')
        if mold_no:
            query = query.where(OutsourceOrder.mold_no.like(cls._like(str(mold_no))))

        project_no = cls._first_filter(filters, 'projectNo')
        if project_no:
            query = query.where(OutsourceOrder.project_no.like(cls._like(str(project_no))))

        supplier_id = cls._first_filter(filters, 'supplierId', 'partnerId')
        if supplier_id is not None:
            query = query.where(OutsourceOrder.supplier_id == int(supplier_id))

        outsource_scope = cls._first_filter(filters, 'outsourceScope', 'scope')
        if outsource_scope:
            query = query.where(OutsourceOrder.outsource_scope == str(outsource_scope).strip().lower())

        keyword = cls._first_filter(filters, 'keyword')
        if keyword:
            keyword_like = cls._like(str(keyword))
            query = query.where(
                or_(
                    OutsourceOrder.order_no.like(keyword_like),
                    OutsourceOrder.source_no.like(keyword_like),
                    OutsourceOrder.project_no.like(keyword_like),
                    OutsourceOrder.mold_no.like(keyword_like),
                    OutsourceOrder.part_no.like(keyword_like),
                    OutsourceOrder.part_name.like(keyword_like),
                    OutsourceOrder.supplier_name.like(keyword_like),
                    OutsourceOrder.process_name.like(keyword_like),
                    OutsourceOrder.operation_name.like(keyword_like),
                )
            )

        status = cls._first_filter(filters, 'status')
        if status is not None:
            query = query.where(OutsourceOrder.status == int(status))

        status_text = cls._first_filter(filters, 'statusText')
        status_filter = cls.ORDER_STATUS_TEXT.get(str(status_text or ''))
        if isinstance(status_filter, tuple):
            field_name, value = status_filter
            if field_name == 'quality_status':
                query = query.where(OutsourceOrder.quality_status == value)
        elif status_filter is not None:
            query = query.where(OutsourceOrder.status == status_filter)
        return query

    @classmethod
    def _apply_batch_filters(cls, query: Select, filters: dict[str, Any]) -> Select:
        batch_id = cls._first_filter(filters, 'batchId', 'id')
        if batch_id is not None:
            query = query.where(OutsourceBatch.id == int(batch_id))

        batch_no = cls._first_filter(filters, 'batchNo')
        if batch_no:
            query = query.where(OutsourceBatch.batch_no.like(cls._like(str(batch_no))))

        mold_no = cls._first_filter(filters, 'moldNo')
        if mold_no:
            query = query.where(OutsourceBatch.mold_no.like(cls._like(str(mold_no))))

        project_no = cls._first_filter(filters, 'projectNo')
        if project_no:
            query = query.where(OutsourceBatch.project_no.like(cls._like(str(project_no))))

        supplier_id = cls._first_filter(filters, 'supplierId', 'partnerId')
        if supplier_id is not None:
            query = query.where(OutsourceBatch.supplier_id == int(supplier_id))

        outsource_scope = cls._first_filter(filters, 'outsourceScope', 'scope')
        if outsource_scope:
            query = query.where(OutsourceBatch.outsource_scope == str(outsource_scope).strip().lower())

        keyword = cls._first_filter(filters, 'keyword')
        if keyword:
            keyword_like = cls._like(str(keyword))
            query = query.where(
                or_(
                    OutsourceBatch.batch_no.like(keyword_like),
                    OutsourceBatch.project_no.like(keyword_like),
                    OutsourceBatch.mold_no.like(keyword_like),
                    OutsourceBatch.mold_name.like(keyword_like),
                    OutsourceBatch.supplier_name.like(keyword_like),
                    OutsourceBatch.remark.like(keyword_like),
                )
            )

        status = cls._first_filter(filters, 'status')
        if status is not None:
            query = query.where(OutsourceBatch.status == int(status))

        status_text = cls._first_filter(filters, 'statusText')
        status_filter = cls.BATCH_STATUS_TEXT.get(str(status_text or ''))
        if status_filter is not None:
            query = query.where(OutsourceBatch.status == status_filter)
        return query

    @classmethod
    def _result(
        cls,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
        *,
        total: int,
        orders: list[dict[str, Any]] | None = None,
        order: dict[str, Any] | None = None,
        batches: list[dict[str, Any]] | None = None,
        batch: dict[str, Any] | None = None,
        items: list[dict[str, Any]] | None = None,
        projects: list[dict[str, Any]] | None = None,
        pending_summary: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'intent': query.intent,
            'scope': cls._scope_payload(current_user),
            'total': total,
            'orders': orders or [],
            'batches': batches or [],
            'items': items or [],
            'projects': projects or [],
        }
        if order is not None:
            payload['order'] = order
        if batch is not None:
            payload['batch'] = batch
        if pending_summary is not None:
            payload['pendingSummary'] = pending_summary
        return payload

    @classmethod
    async def _project_payload(cls, db: AsyncSession, row: EntrustProject) -> dict[str, Any]:
        mold_rows = (
            await db.scalars(
                select(EntrustMold.name)
                .where(EntrustMold.project_id == row.id)
                .order_by(EntrustMold.sort_no, EntrustMold.id)
            )
        ).all()
        mold_names = [str(name).strip() for name in mold_rows if str(name or '').strip()]
        outsource_type = cls._json_value(row.outsource_type) or 'part'
        status = cls._json_value(row.status) or 'drafted'
        return {
            'id': cls._json_value(row.id),
            'projectNo': cls._json_value(row.project_no),
            'name': cls._json_value(row.name),
            'customer': cls._json_value(row.customer),
            'moldNos': '、'.join(dict.fromkeys(mold_names)) if mold_names else None,
            'outsourceType': outsource_type,
            'outsourceTypeLabel': {
                'part': '零件委外',
                'operation': '工序委外',
                'mold': '模具委外',
            }.get(str(outsource_type), str(outsource_type)),
            'status': status,
            'statusLabel': cls.PROJECT_STATUS_LABELS.get(str(status), str(status)),
            'createdAt': cls._json_value(row.created_at),
            'route': {
                'path': '/entrust/project',
                'query': {'projectNo': cls._json_value(row.project_no)},
            },
        }

    @classmethod
    def _scope_payload(cls, current_user: CurrentUserModel) -> dict[str, Any]:
        user = current_user.user
        return {
            'userId': cls._json_value(getattr(user, 'user_id', None)),
            'userName': cls._json_value(getattr(user, 'user_name', None)),
            'nickName': cls._json_value(getattr(user, 'nick_name', None)),
            'admin': bool(getattr(user, 'admin', False)),
            'partnerId': cls._json_value(getattr(user, 'partner_id', None)),
        }

    @classmethod
    def _order_payload(cls, row: OutsourceOrder) -> dict[str, Any]:
        status = cls._json_value(row.status)
        quality_status = cls._json_value(row.quality_status)
        status_label = cls.ORDER_STATUS_LABELS.get(int(status), str(status or '-')) if status is not None else '-'
        quality_label = (
            cls.QUALITY_STATUS_LABELS.get(int(quality_status), '')
            if quality_status is not None
            else ''
        )
        if quality_label:
            status_label = f'{status_label} / {quality_label}'
        scope = cls._json_value(row.outsource_scope) or 'part'
        return {
            'id': cls._json_value(row.id),
            'orderNo': cls._json_value(row.order_no),
            'sourceNo': cls._json_value(row.source_no),
            'projectNo': cls._json_value(row.project_no),
            'moldNo': cls._json_value(row.mold_no),
            'partNo': cls._json_value(row.part_no),
            'partName': cls._json_value(row.part_name),
            'material': cls._json_value(row.material),
            'processName': cls._json_value(row.process_name),
            'operationName': cls._json_value(row.operation_name),
            'outsourceScope': scope,
            'outsourceScopeLabel': '工序委外' if scope == 'operation' else '零件委外',
            'supplierId': cls._json_value(row.supplier_id),
            'supplierName': cls._json_value(row.supplier_name),
            'quantity': cls._json_value(row.quantity),
            'unitPrice': cls._json_value(row.unit_price),
            'totalAmount': cls._json_value(row.total_amount),
            'status': status,
            'statusLabel': status_label,
            'qualityStatus': quality_status,
            'qualityStatusLabel': quality_label or None,
            'planDeliveryDate': cls._json_value(row.plan_delivery_date),
            'actualDeliveryDate': cls._json_value(row.actual_delivery_date),
            'requiredShipDate': cls._json_value(row.required_ship_date),
            'requiredReceiveDate': cls._json_value(row.required_receive_date),
            'remark': cls._json_value(row.remark),
            'createdAt': cls._json_value(row.created_at),
            'updatedAt': cls._json_value(row.updated_at),
        }

    @classmethod
    def _batch_payload(cls, row: OutsourceBatch) -> dict[str, Any]:
        status = cls._json_value(row.status)
        scope = cls._json_value(row.outsource_scope) or 'part'
        return {
            'id': cls._json_value(row.id),
            'batchNo': cls._json_value(row.batch_no),
            'projectNo': cls._json_value(row.project_no),
            'moldNo': cls._json_value(row.mold_no),
            'moldName': cls._json_value(row.mold_name),
            'outsourceScope': scope,
            'outsourceScopeLabel': '工序委外' if scope == 'operation' else '零件委外',
            'supplierId': cls._json_value(row.supplier_id),
            'supplierName': cls._json_value(row.supplier_name),
            'status': status,
            'statusLabel': cls.BATCH_STATUS_LABELS.get(int(status), str(status or '-')) if status is not None else '-',
            'itemCount': cls._json_value(row.item_count),
            'totalQuantity': cls._json_value(row.total_quantity),
            'totalAmount': cls._json_value(row.total_amount),
            'exportCount': cls._json_value(row.export_count),
            'lastExportTime': cls._json_value(row.last_export_time),
            'remark': cls._json_value(row.remark),
            'createdAt': cls._json_value(row.created_at),
            'updatedAt': cls._json_value(row.updated_at),
        }

    @classmethod
    def _batch_item_payload(cls, row: OutsourceBatchItem) -> dict[str, Any]:
        return {
            'id': cls._json_value(row.id),
            'batchId': cls._json_value(row.batch_id),
            'batchNo': cls._json_value(row.batch_no),
            'outsourceOrderId': cls._json_value(row.outsource_order_id),
            'orderNo': cls._json_value(row.order_no),
            'sourceNo': cls._json_value(row.source_no),
            'projectNo': cls._json_value(row.project_no),
            'moldNo': cls._json_value(row.mold_no),
            'partNo': cls._json_value(row.part_no),
            'partName': cls._json_value(row.part_name),
            'supplierName': cls._json_value(row.supplier_name),
            'quantity': cls._json_value(row.quantity),
            'totalAmount': cls._json_value(row.total_amount),
            'remark': cls._json_value(row.remark),
        }

    @classmethod
    def _tracking_payload(cls, row: OutsourceTracking) -> dict[str, Any]:
        return {
            'id': cls._json_value(row.id),
            'trackingType': cls._json_value(row.tracking_type),
            'trackingContent': cls._json_value(row.tracking_content),
            'progressPercent': cls._json_value(row.progress_percent),
            'quantityCompleted': cls._json_value(row.quantity_completed),
            'trackingTime': cls._json_value(row.tracking_time),
        }

    @classmethod
    async def _count(cls, db: AsyncSession, query: Select) -> int:
        return int((await db.scalar(select(func.count()).select_from(query.subquery()))) or 0)

    @classmethod
    def _offset(cls, query: OutsourceAiQueryRequestModel) -> int:
        return (query.page_num - 1) * query.page_size

    @classmethod
    def _first_filter(cls, filters: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            if key in filters and filters[key] not in (None, ''):
                return filters[key]
        return None

    @classmethod
    def _like(cls, value: str) -> str:
        return f'%{value.strip()}%'

    @classmethod
    def _json_value(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value
