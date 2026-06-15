from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.outsource_batch_do import OutsourceBatch, OutsourceBatchItem
from module_admin.entity.do.outsource_order_do import OutsourceOrder, OutsourceTracking
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_query_vo import OutsourceAiQueryRequestModel
from module_ai.service.outsource_action_service import OutsourceActionService
from module_ai.service.outsource_ai_adapter import OutsourceAiAdapter
from module_ai.service.outsource_entrust_query_service import OutsourceEntrustQueryService
from module_ai.service.outsource_followup_progress_service import OutsourceFollowupProgressService
from module_ai.service.outsource_followup_service import OutsourceFollowupService
from module_ai.service.outsource_project_flow_status_service import OutsourceProjectFlowStatusService
from module_entrust.entity.do.entrust_do import (
    EntrustDrawing,
    EntrustInvitation,
    EntrustMold,
    EntrustOutsourceRequest,
    EntrustPart,
    EntrustProject,
    EntrustQuotation,
    EntrustSupplier,
)
from module_entrust.service.inquiry_service import InquiryService
from module_entrust.service.drawing_service import (
    PREVIEW_IMAGE_EXTENSIONS,
    _get_cad_config,
    _iter_attached_order_preview_candidates,
    _register_existing_preview_image,
    latest_drawing_order,
    normalize_mold_code,
    normalize_part_code,
)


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
        'drafted': '待决策',
        'pending_decision': '待决策',
        'confirmed': '已确认',
        'in_progress': '进行中',
        'completed': '已完成',
    }

    PENDING_PROJECT_STATUSES = ('drafted', 'pending_decision')
    ACTIVE_PROJECT_STATUSES = ('confirmed', 'in_progress')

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
        if intent == 'list_projects':
            return await cls._query_all_projects(db, query, current_user)
        if intent == 'list_match_suppliers':
            return await cls._query_match_suppliers(db, query, current_user)
        if intent == 'list_mold_outsource':
            return await cls._query_mold_outsource(db, query, current_user)
        if intent == 'list_project_quotations':
            return await cls._query_project_quotations(db, query, current_user)
        if intent == 'list_active_orders':
            return await cls._query_active_orders(db, query, current_user)
        if intent in {'followup_progress', 'list_exceptions'}:
            return await OutsourceFollowupProgressService.query_services(db, query, current_user)
        if intent == 'list_followups':
            followup_result = await OutsourceFollowupService.query_followups(db, query, current_user)
            return cls._result(
                query,
                current_user,
                total=int(followup_result.get('total') or 0),
                followups=followup_result.get('followups') or [],
                hints=followup_result.get('hints') or [],
                searched_sources=['entrust_followup_tasks'],
            )
        if intent == 'list_delivery_risks':
            risk_result = await OutsourceFollowupService.preview_delivery_risks(db, query, current_user)
            return cls._result(
                query,
                current_user,
                total=int(risk_result.get('total') or 0),
                risks=risk_result.get('risks') or [],
                livePreviewCount=int(risk_result.get('livePreviewCount') or 0),
                persistedCount=int(risk_result.get('persistedCount') or 0),
                hints=risk_result.get('hints') or [],
                searched_sources=['entrust_followup_tasks', 'entrust_outsource_orders'],
            )
        return await cls._query_orders(db, query, current_user)

    @classmethod
    async def _query_active_orders(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        active_filters = {**(query.filters or {}), 'activeOnly': True}
        active_query = OutsourceAiQueryRequestModel(
            intent='list_active_orders',
            scope=query.scope,
            question=query.question,
            filters=active_filters,
            page_num=query.page_num,
            page_size=query.page_size,
            read_only=True,
        )
        order_result = await cls._query_orders(db, active_query, current_user)
        orders = order_result.get('orders') or []
        order_total = int(order_result.get('total') or len(orders))

        project_query = select(EntrustProject).where(
            EntrustProject.status.in_(cls.ACTIVE_PROJECT_STATUSES),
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
            if mold_project_ids:
                project_query = project_query.where(EntrustProject.id.in_(sorted(set(mold_project_ids))))
            else:
                project_query = project_query.where(EntrustProject.id == -1)

        project_total = await cls._count(db, project_query)
        project_rows = (
            await db.scalars(
                project_query.order_by(EntrustProject.updated_at.desc().nullslast(), EntrustProject.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        projects = [await cls._project_payload(db, row) for row in project_rows]

        return cls._result(
            query,
            current_user,
            total=order_total + project_total,
            orders=orders,
            projects=projects,
            pending_summary={
                'activeOrderCount': order_total,
                'activeProjectCount': project_total,
            },
        )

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
        for group_key in ('A', 'B', 'C'):
            for row in match_result.get('groups', {}).get(group_key, []) or []:
                if not isinstance(row, dict):
                    continue
                rows.append(
                    {
                        **row,
                        'group': group_key,
                    }
                )
        return rows

    INVITATION_STATUS_LABELS = {
        'sent': '待报价',
        'draft_quoted': '草稿报价',
        'quoted': '已报价',
        'declined': '已拒绝',
    }

    INQUIRY_STATUS_LABELS = {
        'draft': '草稿',
        'sent': '已发送',
        'quoted': '已有报价',
        'closed': '已截止',
        'awarded': '已定标',
    }

    @classmethod
    async def _query_project_quotations(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        project_no = cls._first_filter(query.filters, 'projectNo')
        project_id = cls._first_filter(query.filters, 'projectId', 'id')
        project: EntrustProject | None = None
        if project_id not in (None, ''):
            project = await db.get(EntrustProject, int(project_id))
        elif project_no not in (None, ''):
            project = (
                await db.execute(
                    select(EntrustProject).where(
                        EntrustProject.project_no.ilike(str(project_no).strip())
                    )
                )
            ).scalar_one_or_none()

        if project is None:
            payload = cls._result(query, current_user, total=0, projects=[], quotations=[], inquiries=[])
            payload['status'] = 'missing_project'
            payload['message'] = (
                f'未找到项目 {project_no or project_id}，请确认委外项目编号，例如 E26-0001。'
            )
            payload['hints'] = ['查询报价需要在消息里带上项目号。']
            return payload

        project_payload = await cls._project_payload(db, project)
        inquiry_rows = (
            await db.scalars(
                select(EntrustOutsourceRequest)
                .where(EntrustOutsourceRequest.project_id == project.id)
                .order_by(
                    EntrustOutsourceRequest.created_at.desc(),
                    EntrustOutsourceRequest.id.desc(),
                )
            )
        ).all()
        inquiries = [
            {
                'id': cls._json_value(row.id),
                'title': cls._json_value(row.title),
                'status': cls._json_value(row.status),
                'statusLabel': cls.INQUIRY_STATUS_LABELS.get(str(row.status or ''), str(row.status or '')),
                'deadline': cls._json_value(row.deadline),
                'deliveryDate': cls._json_value(row.delivery_date),
                'createdAt': cls._json_value(row.created_at),
            }
            for row in inquiry_rows
        ]

        quote_stmt = (
            select(
                EntrustQuotation,
                EntrustInvitation,
                EntrustOutsourceRequest,
                EntrustSupplier,
            )
            .join(EntrustInvitation, EntrustQuotation.invitation_id == EntrustInvitation.id)
            .join(
                EntrustOutsourceRequest,
                EntrustInvitation.request_id == EntrustOutsourceRequest.id,
            )
            .outerjoin(EntrustSupplier, EntrustInvitation.supplier_id == EntrustSupplier.id)
            .where(EntrustOutsourceRequest.project_id == project.id)
            .order_by(EntrustQuotation.submitted_at.desc(), EntrustQuotation.id.desc())
        )
        quote_rows = (await db.execute(quote_stmt)).all()
        quotations: list[dict[str, Any]] = []
        quoted_invitation_ids: set[int] = set()
        for quote, invitation, inquiry, supplier in quote_rows:
            quoted_invitation_ids.add(int(invitation.id))
            delivery_label = None
            if inquiry is not None:
                delivery_label = await InquiryService._format_delivery_date_label(db, inquiry)
            if quote.delivery_date is not None:
                delivery_label = quote.delivery_date.isoformat()
            elif quote.lead_time_days is not None:
                delivery_label = f'{quote.lead_time_days} 天'
            payload_item = OutsourceAiAdapter.build_quote_notification_payload(
                quotation_id=int(quote.id),
                invitation_id=int(invitation.id),
                inquiry_id=int(inquiry.id) if inquiry else None,
                project_id=int(project.id),
                project_no=project.project_no,
                project_name=project.name,
                supplier_id=int(supplier.id) if supplier else int(invitation.supplier_id),
                supplier_name=(supplier.name if supplier else None),
                unit_price=quote.unit_price,
                delivery_label=delivery_label if delivery_label and delivery_label != '未设置' else None,
                quoted_at=quote.submitted_at,
            )
            payload_item.update(
                {
                    'status': 'quoted',
                    'statusLabel': '已报价',
                    'inquiryTitle': inquiry.title if inquiry else None,
                    'inquiryStatus': cls._json_value(inquiry.status) if inquiry else None,
                    'leadTimeDays': cls._json_value(quote.lead_time_days),
                    'note': cls._json_value(quote.note),
                }
            )
            quotations.append(payload_item)

        pending_stmt = (
            select(EntrustInvitation, EntrustOutsourceRequest, EntrustSupplier)
            .join(
                EntrustOutsourceRequest,
                EntrustInvitation.request_id == EntrustOutsourceRequest.id,
            )
            .outerjoin(EntrustSupplier, EntrustInvitation.supplier_id == EntrustSupplier.id)
            .outerjoin(EntrustQuotation, EntrustQuotation.invitation_id == EntrustInvitation.id)
            .where(
                EntrustOutsourceRequest.project_id == project.id,
                EntrustInvitation.status.in_(('sent', 'draft_quoted', 'declined')),
                EntrustQuotation.id.is_(None),
            )
            .order_by(EntrustInvitation.sent_at.desc(), EntrustInvitation.id.desc())
        )
        pending_rows = (await db.execute(pending_stmt)).all()
        for invitation, inquiry, supplier in pending_rows:
            if int(invitation.id) in quoted_invitation_ids:
                continue
            status = str(invitation.status or 'sent')
            quotations.append(
                {
                    'id': f'erp-outsource-invitation-{invitation.id}',
                    'quotationId': None,
                    'invitationId': int(invitation.id),
                    'inquiryId': int(inquiry.id) if inquiry else None,
                    'projectId': int(project.id),
                    'projectNo': cls._json_value(project.project_no),
                    'projectName': cls._json_value(project.name),
                    'supplierId': int(supplier.id) if supplier else int(invitation.supplier_id),
                    'supplierName': (supplier.name if supplier else None),
                    'unitPrice': None,
                    'deliveryDate': None,
                    'quotedAt': cls._json_value(invitation.quoted_at),
                    'status': status,
                    'statusLabel': cls.INVITATION_STATUS_LABELS.get(status, status),
                    'inquiryTitle': inquiry.title if inquiry else None,
                    'inquiryStatus': cls._json_value(inquiry.status) if inquiry else None,
                    'note': cls._json_value(invitation.decline_remark),
                }
            )

        hints: list[str] = []
        if not inquiries:
            hints.append('该项目尚未发送询价，可说「E26-0001 询价加工商」发起询价。')
        elif not any(item.get('quotationId') for item in quotations):
            hints.append('加工商可能尚在报价中，请稍后再查或跟进询价进度。')

        payload = cls._result(
            query,
            current_user,
            total=len(quotations),
            projects=[project_payload],
            inquiries=inquiries,
            quotations=quotations,
            pending_summary={
                'inquiryCount': len(inquiries),
                'quotedCount': sum(1 for item in quotations if item.get('quotationId')),
                'pendingCount': sum(1 for item in quotations if not item.get('quotationId')),
            },
            hints=hints,
            searched_sources=['entrust_outsource_requests', 'entrust_invitations', 'entrust_quotations'],
        )
        payload['status'] = 'ok'
        payload['message'] = (
            f'项目 {project.project_no} 共 {len(quotations)} 条报价记录。'
            if quotations
            else f'项目 {project.project_no} 暂无加工商报价。'
        )
        return payload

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
        production_result = await cls._query_production_orders(db, order_query_model, current_user)
        entrust_total, entrust_orders = await OutsourceEntrustQueryService.list_orders(
            db,
            order_query_model,
            current_user,
            include_parts=True,
        )
        orders = [
            cls._normalize_entrust_order(await cls._enrich_order_parts_with_drawings(db, order))
            for order in cls._merge_order_payloads(
                production_result.get('orders') or [],
                entrust_orders,
            )
        ]
        order_total = int(production_result.get('total') or 0) + int(entrust_total or 0)

        return cls._result(
            query,
            current_user,
            total=len(projects) + order_total,
            projects=projects,
            orders=orders,
            pending_summary={
                'moldNo': str(mold_no),
                'projectCount': len(projects),
                'orderCount': order_total,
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

        eo_pending_count = await OutsourceEntrustQueryService.count_pending_accept(
            db,
            current_user,
            filters={'statusText': '待接单', **(query.filters or {})},
        )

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
            if mold_project_ids:
                project_query = project_query.where(EntrustProject.id.in_(sorted(set(mold_project_ids))))
            else:
                project_query = project_query.where(EntrustProject.id == -1)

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
                'pendingEoAcceptCount': eo_pending_count,
                'moldNo': str(mold_no) if mold_no else None,
            },
        )

    @classmethod
    async def _query_all_projects(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        """List all entrust projects regardless of status, matching the project management page."""

        project_query = select(EntrustProject)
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
            if mold_project_ids:
                project_query = project_query.where(EntrustProject.id.in_(sorted(set(mold_project_ids))))
            else:
                project_query = project_query.where(EntrustProject.id == -1)

        project_no = cls._first_filter(query.filters, 'projectNo')
        if project_no:
            project_query = project_query.where(
                EntrustProject.project_no.ilike(cls._like(str(project_no)))
            )

        keyword = cls._first_filter(query.filters, 'keyword')
        if keyword:
            keyword_like = cls._like(str(keyword))
            project_query = project_query.where(
                or_(
                    EntrustProject.project_no.ilike(keyword_like),
                    EntrustProject.name.ilike(keyword_like),
                    EntrustProject.customer.ilike(keyword_like),
                )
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
            total=int(total_projects or 0),
            projects=projects,
            pending_summary={
                'projectCount': total_projects,
                'moldNo': str(mold_no) if mold_no else None,
            },
            searched_sources=['entrust_projects'],
        )

    @classmethod
    async def _query_orders(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        production_result = await cls._query_production_orders(db, query, current_user)
        entrust_total, entrust_orders = await OutsourceEntrustQueryService.list_orders(
            db,
            query,
            current_user,
            include_parts=True,
        )
        merged_orders = cls._merge_order_payloads(
            production_result.get('orders') or [],
            entrust_orders,
        )
        enriched_orders: list[dict[str, Any]] = []
        for order in merged_orders:
            enriched = await cls._enrich_order_parts_with_drawings(db, order)
            enriched_orders.append(cls._normalize_entrust_order(enriched))
        merged_orders = enriched_orders
        total = int(production_result.get('total') or 0) + int(entrust_total or 0)
        hints: list[str] = []
        searched_sources = ['outsource_order', 'entrust_outsource_orders']
        if not merged_orders:
            hints.append('未找到匹配的委外工单，可尝试提供 EO 单号、项目号、模号或零件 keyword。')
        payload = cls._result(
            query,
            current_user,
            total=total,
            orders=merged_orders[: query.page_size],
            hints=hints,
            searched_sources=searched_sources,
        )
        return payload

    @classmethod
    async def _query_production_orders(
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
        payloads = [cls._order_payload(order) for order in orders]
        for item in payloads:
            item['dataSource'] = 'outsource_order'
            item['dataSourceLabel'] = '生产工单'
        return {'total': total, 'orders': payloads}

    @classmethod
    async def _query_order_detail(
        cls,
        db: AsyncSession,
        query: OutsourceAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        filters = query.filters or {}
        order_no = str(cls._first_filter(filters, 'orderNo') or '').strip()
        prefer_entrust = bool(cls._first_filter(filters, 'projectNo')) or order_no.upper().startswith('EO-')
        if prefer_entrust:
            entrust_order = await OutsourceEntrustQueryService.order_detail(db, query, current_user)
            if entrust_order is not None:
                normalized = cls._normalize_entrust_order(entrust_order)
                return cls._result(
                    query,
                    current_user,
                    total=1,
                    orders=[normalized],
                    order=normalized,
                    searched_sources=['entrust_outsource_orders'],
                )

        order_query = select(OutsourceOrder).where(OutsourceOrder.is_deleted == 0)
        order_query = cls._apply_order_scope(order_query, current_user)
        order_query = cls._apply_order_filters(order_query, query.filters)
        order = (await db.scalars(order_query.order_by(OutsourceOrder.id.desc()).limit(1))).first()
        if order is not None:
            order_payload = cls._order_payload(order)
            order_payload['dataSource'] = 'outsource_order'
            order_payload['dataSourceLabel'] = '生产工单'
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
                searched_sources=['outsource_order'],
            )

        entrust_order = await OutsourceEntrustQueryService.order_detail(db, query, current_user)
        if entrust_order is None:
            return cls._result(
                query,
                current_user,
                total=0,
                orders=[],
                hints=['未找到生产清单或 EO 履约工单，请核对单号/模号/零件 keyword。'],
                searched_sources=['outsource_order', 'entrust_outsource_orders'],
            )
        normalized = cls._normalize_entrust_order(entrust_order)
        return cls._result(
            query,
            current_user,
            total=1,
            orders=[normalized],
            order=normalized,
            searched_sources=['entrust_outsource_orders'],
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
        if not user or user.admin:
            return query
        partner_id = getattr(user, 'partner_id', None)
        if partner_id is not None:
            return query.where(OutsourceOrder.supplier_id == int(partner_id))
        return query

    @classmethod
    def _apply_batch_scope(cls, query: Select, current_user: CurrentUserModel) -> Select:
        user = current_user.user
        if not user or user.admin:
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
            mold_like = cls._like(str(mold_no))
            query = query.where(
                or_(
                    OutsourceOrder.mold_no.like(mold_like),
                    OutsourceOrder.part_no.like(mold_like),
                    OutsourceOrder.part_name.like(mold_like),
                    OutsourceOrder.project_no.like(mold_like),
                    OutsourceOrder.source_no.like(mold_like),
                    OutsourceOrder.order_no.like(mold_like),
                )
            )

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

        active_only = cls._first_filter(filters, 'activeOnly', 'activeScope')
        if active_only in (True, 'true', 'active', '1', 1):
            query = query.where(OutsourceOrder.status.in_([1, 2]))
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
            mold_like = cls._like(str(mold_no))
            query = query.where(
                or_(
                    OutsourceBatch.mold_no.like(mold_like),
                    OutsourceBatch.mold_name.like(mold_like),
                    OutsourceBatch.project_no.like(mold_like),
                    OutsourceBatch.batch_no.like(mold_like),
                    OutsourceBatch.remark.like(mold_like),
                )
            )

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
        followups: list[dict[str, Any]] | None = None,
        risks: list[dict[str, Any]] | None = None,
        hints: list[str] | None = None,
        searched_sources: list[str] | None = None,
        **extra: Any,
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
        if followups is not None:
            payload['followups'] = followups
        if risks is not None:
            payload['risks'] = risks
        if hints is not None:
            payload['hints'] = hints
        if searched_sources is not None:
            payload['searchedSources'] = searched_sources
        payload.update(extra)
        return payload

    @classmethod
    def _merge_order_payloads(
        cls,
        production_orders: list[dict[str, Any]],
        entrust_orders: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        merged: dict[str, dict[str, Any]] = {}
        for item in production_orders:
            key = f"production:{item.get('orderNo') or item.get('id')}"
            merged[key] = item
        for item in entrust_orders:
            key = f"entrust:{item.get('orderNo') or item.get('id')}"
            merged[key] = item
        rows = list(merged.values())
        rows.sort(key=lambda row: str(row.get('updatedAt') or row.get('createdAt') or ''), reverse=True)
        return rows

    @classmethod
    def _normalize_entrust_order(cls, order: dict[str, Any]) -> dict[str, Any]:
        item = dict(order)
        parts = [part for part in (item.get('parts') or []) if isinstance(part, dict)]
        if parts:
            first = parts[0]
            item.setdefault('moldNo', first.get('moldCode') or first.get('moldNo'))
            if not item.get('partNo'):
                item['partNo'] = first.get('partNo')
            if len(parts) > 1:
                item['partNo'] = f"{first.get('partNo') or '-'} 等{len(parts)}件"
        stage_label_value = item.get('stageLabel')
        menu_status = item.get('menuStatusLabel')
        if menu_status not in (None, '', '-'):
            item['statusLabel'] = menu_status
        elif stage_label_value not in (None, '', '-'):
            item['statusLabel'] = stage_label_value
        item['partCount'] = len(parts) if parts else (1 if item.get('partNo') else 0)
        return item

    @classmethod
    async def _enrich_order_parts_with_drawings(
        cls,
        db: AsyncSession,
        order: dict[str, Any],
    ) -> dict[str, Any]:
        item = dict(order)
        parts = [part for part in (item.get('parts') or []) if isinstance(part, dict)]
        if not parts:
            part_no = item.get('partNo')
            part_name = item.get('partName')
            if part_no or part_name:
                parts = [
                    {
                        'partNo': part_no,
                        'partName': part_name,
                        'moldCode': item.get('moldNo'),
                    }
                ]
        item['parts'] = await cls._attach_drawing_previews(db, parts)
        item['partCount'] = len(item['parts'])
        return item

    @classmethod
    async def _attach_drawing_previews(
        cls,
        db: AsyncSession,
        parts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        cad_root, _ = _get_cad_config()
        enriched: list[dict[str, Any]] = []
        for part in parts:
            payload = dict(part)
            mold_code = normalize_mold_code(str(payload.get('moldCode') or payload.get('moldNo') or ''))
            part_no = normalize_part_code(mold_code, str(payload.get('partNo') or ''))
            if not mold_code or not part_no:
                enriched.append(payload)
                continue

            drawing = (
                await db.scalars(
                    select(EntrustDrawing)
                    .where(
                        EntrustDrawing.mold_code == mold_code,
                        EntrustDrawing.part_code.like(f'{part_no}%'),
                        EntrustDrawing.status == 'available',
                    )
                    .order_by(*latest_drawing_order())
                    .limit(1)
                )
            ).first()

            file_path = str(getattr(drawing, 'file_path', '') or '')
            if drawing is None and cad_root:
                preview_candidates = _iter_attached_order_preview_candidates(cad_root, mold_code, part_no)
                if preview_candidates:
                    drawing = await _register_existing_preview_image(
                        db,
                        mold_code,
                        part_no,
                        preview_candidates[0],
                    )
                    file_path = str(drawing.file_path or preview_candidates[0])
                    await db.flush()

            if drawing is not None:
                suffix = Path(file_path).suffix.lower()
                source_type = str(getattr(drawing, 'source_type', '') or '')
                preview_kind = (
                    'image'
                    if suffix in PREVIEW_IMAGE_EXTENSIONS or source_type == 'preview_image'
                    else 'dxf'
                )
                payload['drawingId'] = cls._json_value(drawing.id)
                payload['previewKind'] = preview_kind
            enriched.append(payload)
        return enriched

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
        mold_list = list(dict.fromkeys(mold_names))
        part_rows = (
            await db.scalars(
                select(EntrustPart.part_no)
                .where(EntrustPart.project_id == row.id)
                .order_by(EntrustPart.id)
            )
        ).all()
        part_nos = [str(pn).strip() for pn in part_rows if str(pn or '').strip()]
        part_list = list(dict.fromkeys(part_nos))
        outsource_type = cls._json_value(row.outsource_type) or 'part'
        status = cls._json_value(row.status) or 'pending_decision'
        flow = await OutsourceProjectFlowStatusService.resolve(db, row)
        flow_status_label = str(flow.get('flowStatusLabel') or cls.PROJECT_STATUS_LABELS.get(str(status), str(status)))
        payload = {
            'id': cls._json_value(row.id),
            'projectNo': cls._json_value(row.project_no),
            'name': cls._json_value(row.name),
            'customer': cls._json_value(row.customer),
            'moldNos': '、'.join(mold_list) if mold_list else None,
            'moldNoList': mold_list,
            'partNos': part_list,
            'outsourceType': outsource_type,
            'outsourceTypeLabel': {
                'part': '零件委外',
                'operation': '工序委外',
                'mold': '模具委外',
            }.get(str(outsource_type), str(outsource_type)),
            'status': status,
            'rawStatusLabel': cls.PROJECT_STATUS_LABELS.get(str(status), str(status)),
            'flowStatus': flow.get('flowStatus'),
            'flowStatusLabel': flow_status_label,
            'statusLabel': flow_status_label,
            'statusPhase': flow.get('phase'),
            'statusSource': flow.get('statusSource'),
            'createdAt': cls._json_value(row.created_at),
            'route': {
                'path': '/outsource/project',
                'query': {'projectNo': cls._json_value(row.project_no)},
            },
        }
        if flow.get('orderNo'):
            payload['orderNo'] = flow.get('orderNo')
        return payload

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
    def _status_label(cls, labels: dict[int, str], value: Any, *, default: str = '-') -> str:
        if value is None or value == '':
            return default
        try:
            return labels.get(int(value), str(value))
        except (TypeError, ValueError):
            return str(value)

    @classmethod
    def _order_payload(cls, row: OutsourceOrder) -> dict[str, Any]:
        status = cls._json_value(row.status)
        quality_status = cls._json_value(row.quality_status)
        status_label = cls._status_label(cls.ORDER_STATUS_LABELS, status)
        quality_label = cls._status_label(cls.QUALITY_STATUS_LABELS, quality_status, default='')
        if quality_label:
            status_label = f'{status_label} / {quality_label}'
        scope = cls._json_value(row.outsource_scope) or 'part'
        raw_project_no = cls._json_value(row.project_no)
        mold_no = cls._json_value(row.mold_no)
        # Old outsource_order table stores mold project code (e.g. M250238) in
        # project_no, not the E26-xxx entrust project number.  Don't expose it as
        # projectNo to avoid confusing users who expect E26-xxx identifiers.
        is_mold_project = bool(raw_project_no) and not str(raw_project_no).upper().startswith('E26')
        return {
            'id': cls._json_value(row.id),
            'orderNo': cls._json_value(row.order_no),
            'sourceNo': cls._json_value(row.source_no),
            'projectNo': None if is_mold_project else raw_project_no,
            'moldProjectNo': raw_project_no if is_mold_project else None,
            'moldNo': mold_no,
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
            'statusLabel': cls._status_label(cls.BATCH_STATUS_LABELS, status),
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
