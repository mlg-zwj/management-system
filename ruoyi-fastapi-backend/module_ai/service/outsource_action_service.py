from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.outsource_action_vo import OutsourceAiActionRequestModel
from module_entrust.controller.project_controller import _run_background_in_thread
from module_entrust.entity.do.entrust_do import (
    EntrustInvitation,
    EntrustMold,
    EntrustOrderPart,
    EntrustOutsourceOrder,
    EntrustOutsourceRequest,
    EntrustPart,
    EntrustProcessMethod,
    EntrustProductShipment,
    EntrustProductShipmentLine,
    EntrustProject,
    EntrustQuotation,
    EntrustSupplier,
    EntrustSupplierTodo,
    EntrustUploadBatch,
)
from module_entrust.service.inquiry_service import InquiryService
from module_entrust.service.match_service import MatchService
from module_entrust.service.order_fulfillment_service import OrderFulfillmentService
from module_entrust.service.upload_service import UploadService
from module_entrust.service.chat_notify_service import ChatNotifyService

PROJECT_NO_RE = re.compile(r'(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])', re.I)
ORDER_NO_RE = re.compile(r'(?<![A-Za-z0-9_.-])EO-\d+[^\s，,。.?？]*(?![A-Za-z0-9_.-])', re.I)
MOLD_NO_RE = re.compile(r'(?<![A-Za-z0-9_.-])M\d{4,}[A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])', re.I)
EFFECTIVE_ORDER_STATUSES = ('open',)


class OutsourceActionService:
    """Agent-facing outsource project decision and inquiry actions."""

    PROJECT_STATUS_LABELS = {
        'drafted': '草稿',
        'pending_decision': '待决策',
        'confirmed': '已确认',
        'in_progress': '进行中',
        'completed': '已完成',
    }

    @classmethod
    async def run_action(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if request.action in {'scan_followups', 'ack_followup', 'send_followup'}:
            from module_ai.service.outsource_followup_service import OutsourceFollowupService

            return await OutsourceFollowupService.run_action(db, request, current_user)

        if not request.confirm:
            return cls._result(
                request,
                status='confirmation_required',
                message='委外写操作需要 confirm=true 才会执行。',
            )

        project = await cls._resolve_project(
            db,
            project_no=request.project_no,
            project_id=request.project_id,
            question=request.question,
            mold_no=request.mold_no,
        )

        if request.action in {'award_order', 'material_ship', 'product_receipt'}:
            if project is None and request.action != 'product_receipt':
                return cls._result(
                    request,
                    status='missing_project',
                    message='请在消息里带上委外项目编号（如 E26-0001）或模具号（如 M250238）。',
                )
        elif request.action in {'followup_remind', 'report_exception'}:
            if (
                project is None
                and request.order_id is None
                and not cls._extract_order_no_hint(request)
                and not cls._extract_mold_no(request.question, request.mold_no)
            ):
                return cls._result(
                    request,
                    status='missing_project',
                    message='请在消息里带上委外项目编号（如 E26-0001）或模具号（如 M250238）。',
                )
        elif project is None:
            return cls._result(
                request,
                status='missing_project',
                message='请在消息里带上委外项目编号（如 E26-0001）或模具号（如 M250238）。',
            )

        if request.action == 'submit_decision':
            return await cls._submit_decision(db, request, project)
        if request.action == 'batch_inquiry':
            return await cls._batch_inquiry(db, request, project, current_user)
        if request.action == 'award_order':
            return await cls._award_order(db, request, project, current_user)
        if request.action == 'material_ship':
            return await cls._material_ship(db, request, project, current_user)
        if request.action == 'product_receipt':
            return await cls._product_receipt(db, request, project, current_user)
        if request.action == 'followup_remind':
            return await cls._followup_remind(db, request, project, current_user)
        if request.action == 'report_exception':
            return await cls._report_exception(db, request, project, current_user)
        return cls._result(request, status='unsupported_action', message='不支持的委外动作。')

    @classmethod
    async def query_match_suppliers(
        cls,
        db: AsyncSession,
        *,
        project_no: str | None = None,
        project_id: int | None = None,
        question: str | None = None,
    ) -> dict[str, Any]:
        project = await cls._resolve_project(
            db,
            project_no=project_no,
            project_id=project_id,
            question=question,
        )
        if project is None:
            return {
                'status': 'missing_project',
                'message': '请在消息里带上委外项目编号，例如 E26-0001。',
                'project': None,
                'matchResult': None,
            }

        match_result = await MatchService.match_suppliers(db, int(project.id))
        return {
            'status': 'ok',
            'message': '已获取候选加工商匹配结果。',
            'project': cls._project_summary(project),
            'matchResult': match_result,
        }

    @classmethod
    async def _submit_decision(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject,
    ) -> dict[str, Any]:
        if str(project.status or '') not in {'drafted', 'pending_decision'}:
            status_label = cls.PROJECT_STATUS_LABELS.get(str(project.status or ''), str(project.status or ''))
            return cls._result(
                request,
                status='invalid_status',
                message=f'项目 {project.project_no} 当前状态为「{status_label}」，不能重复决策。',
                project=cls._project_summary(project),
            )

        batch = (
            await db.execute(
                select(EntrustUploadBatch).where(EntrustUploadBatch.project_id == project.id)
            )
        ).scalar_one_or_none()

        project.status = 'confirmed'
        project.confirmed_at = datetime.now()
        project.drawing_status = 'splitting'
        await db.flush()

        if batch:
            await UploadService.background_ensure_drawings(batch.id, int(project.id))
            try:
                await UploadService.refresh_batch_prices(db, batch.id)
            except Exception:
                pass
        else:
            await UploadService.background_ensure_project_drawings(int(project.id))

        await db.commit()
        await db.refresh(project)
        _run_background_in_thread(int(project.id))

        return cls._result(
            request,
            status='ok',
            message=(
                f'已对项目 {project.project_no} 完成决策。系统正在后台拆图、核算价格并匹配加工商，'
                '稍后可再问「{project_no} 有哪些加工商可询价」。'
            ).replace('{project_no}', str(project.project_no)),
            project=cls._project_summary(project),
            nextStep='list_match_suppliers',
        )

    @classmethod
    async def _batch_inquiry(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        if str(project.status or '') in {'drafted', 'pending_decision'}:
            return cls._result(
                request,
                status='invalid_status',
                message=f'项目 {project.project_no} 尚未决策，请先说「对 {project.project_no} 做决策」。',
                project=cls._project_summary(project),
            )

        match_result = await MatchService.match_suppliers(db, int(project.id))
        supplier_ids = list(dict.fromkeys(int(item) for item in (request.supplier_ids or []) if item))
        if not supplier_ids:
            supplier_ids = cls._pick_inquiry_supplier_ids(match_result, request.max_suppliers)
        if not supplier_ids:
            return cls._result(
                request,
                status='no_suppliers',
                message=(
                    f'项目 {project.project_no} 暂无可询价的匹配加工商。'
                    '请确认项目已拆图/匹配完成，或在项目管理页手动选择加工方。'
                ),
                project=cls._project_summary(project),
                matchResult=match_result,
            )

        scope_items = await cls._build_scope_items(db, int(project.id))
        inquiry_title = (request.title or '').strip() or f'询价-{project.project_no}-{project.name or ""}'[:255]
        deadline = request.deadline or (date.today() + timedelta(days=7))

        from module_entrust.service.todo_service import SupplierTodoService

        await SupplierTodoService.ensure_schema(db)

        inquiry = EntrustOutsourceRequest(
            project_id=int(project.id),
            title=inquiry_title,
            scope_json=scope_items,
            deadline=deadline,
            status='sent',
            created_by=current_user.user.user_id if current_user.user else 0,
        )
        db.add(inquiry)
        await db.flush()

        now = datetime.now()
        invited_names: list[str] = []
        supplier_name_map = cls._supplier_name_map(match_result)
        user_id = current_user.user.user_id if current_user.user else 0
        invitation_rows: list[tuple[int, EntrustInvitation]] = []
        for supplier_id in supplier_ids:
            invitation = EntrustInvitation(
                request_id=inquiry.id,
                supplier_id=supplier_id,
                status='sent',
                sent_at=now,
            )
            db.add(invitation)
            invitation_rows.append((supplier_id, invitation))
            invited_names.append(supplier_name_map.get(supplier_id, f'加工方#{supplier_id}'))
        await db.flush()
        for supplier_id, invitation in invitation_rows:
            db.add(
                EntrustSupplierTodo(
                    supplier_id=supplier_id,
                    todo_type='inquiry_response',
                    title=f'询价回复：{inquiry_title}',
                    description=f'项目 {project.project_no} 询价，截止 {deadline}',
                    ref_type='invitation',
                    ref_id=inquiry.id,
                    status='pending',
                    due_at=datetime.combine(deadline, datetime.min.time()) if deadline else None,
                    payload={
                        'projectNo': project.project_no,
                        'inquiryId': inquiry.id,
                        'invitationId': invitation.id,
                        'inquiryTitle': inquiry_title,
                        'supplierName': supplier_name_map.get(supplier_id, f'加工方#{supplier_id}'),
                    },
                    created_by=user_id,
                )
            )

        await db.commit()
        await db.refresh(inquiry)

        return cls._result(
            request,
            status='ok',
            message=(
                f'已向项目 {project.project_no} 的 {len(supplier_ids)} 家加工方发送询价：'
                + '、'.join(invited_names[:8])
                + (' 等' if len(invited_names) > 8 else '')
                + f'。截止报价日期：{deadline}。'
            ),
            project=cls._project_summary(project),
            inquiry={
                'inquiryId': inquiry.id,
                'title': inquiry.title,
                'status': inquiry.status,
                'deadline': deadline.isoformat(),
                'supplierIds': supplier_ids,
                'supplierNames': invited_names,
            },
            matchResult=match_result,
        )

    @classmethod
    async def _award_order(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        inquiry = await cls._resolve_inquiry(db, request, project)
        if inquiry is None:
            return cls._result(
                request,
                status='missing_inquiry',
                message=f'项目 {project.project_no} 下没有可定标的询价单，请先发送询价并等待加工商报价。',
                project=cls._project_summary(project),
            )

        quotation_id = request.quotation_id
        supplier_name = str(request.supplier_name or '').strip()
        if quotation_id is None:
            quotation_id = await cls._resolve_quotation_id(
                db,
                inquiry_id=int(inquiry.id),
                supplier_name=supplier_name,
                question=request.question,
            )
        if quotation_id is None:
            return cls._result(
                request,
                status='missing_quotation',
                message=(
                    f'项目 {project.project_no} 的询价单 #{inquiry.id} 下没有找到可定标的报价。'
                    '请指定加工方名称，例如「E26-0001 定标给华东精工」。'
                ),
                project=cls._project_summary(project),
                inquiry={'inquiryId': inquiry.id, 'title': inquiry.title, 'status': inquiry.status},
            )

        user_id = current_user.user.user_id if current_user.user else 0
        try:
            order = await InquiryService.award_inquiry(db, int(inquiry.id), int(quotation_id), user_id)
        except ValueError as exc:
            return cls._result(
                request,
                status='award_failed',
                message=str(exc),
                project=cls._project_summary(project),
                inquiry={'inquiryId': inquiry.id, 'quotationId': quotation_id},
            )
        if order is None:
            return cls._result(
                request,
                status='award_failed',
                message='定标失败，请确认报价仍然有效。',
                project=cls._project_summary(project),
            )

        order_payload = order.model_dump() if hasattr(order, 'model_dump') else {}
        order_no = order_payload.get('orderNo') or order_payload.get('order_no') or getattr(order, 'order_no', '')
        order_id = order_payload.get('id') or getattr(order, 'id', 0)
        # 获取中标加工方
        winning_supplier_id = (
            order_payload.get('supplierId')
            or order_payload.get('supplier_id')
            or getattr(order, 'supplier_id', None)
        )
        if winning_supplier_id:
            from module_entrust.service.todo_service import SupplierTodoService

            await SupplierTodoService.ensure_schema(db)
            db.add(
                EntrustSupplierTodo(
                    supplier_id=int(winning_supplier_id),
                    todo_type='order_accept',
                    title=f'接单确认：{order_no}',
                    description=f'项目 {project.project_no} 已定标，请确认接单',
                    ref_type='order',
                    ref_id=int(order_id) if order_id else None,
                    status='pending',
                    payload={
                        'projectNo': project.project_no,
                        'orderNo': order_no,
                        'orderId': order_id,
                        'quotationId': quotation_id,
                    },
                    created_by=user_id,
                )
            )
            await db.flush()
            await cls._notify_processor_order_pending(
                db,
                supplier_id=int(winning_supplier_id),
                order_no=str(order_no),
                project_no=str(project.project_no),
                order_id=int(order_id) if order_id else 0,
                project_id=int(project.id),
            )
            await db.commit()

        return cls._result(
            request,
            status='ok',
            message=(
                f'已为项目 {project.project_no} 完成定标，生成委外工单 {order_payload.get("orderNo") or order.order_no}，'
                '等待加工商接单。'
            ),
            project=cls._project_summary(project),
            inquiry={'inquiryId': inquiry.id, 'quotationId': quotation_id, 'status': 'awarded'},
            order=order_payload or {'orderNo': order.order_no, 'id': order.id},
        )

    @classmethod
    async def _material_ship(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order = await cls._resolve_order(db, request, project)
        if order is None:
            return cls._result(
                request,
                status='missing_order',
                message=f'项目 {project.project_no} 下没有找到可发料的进行中委外工单。',
                project=cls._project_summary(project),
            )

        await OrderFulfillmentService.ensure_order_parts(db, order)
        parts = (
            await db.scalars(
                select(EntrustOrderPart)
                .where(EntrustOrderPart.order_id == order.id)
                .order_by(EntrustOrderPart.id.asc())
            )
        ).all()
        lines: list[dict[str, Any]] = []
        for part in parts:
            if not part.material_required:
                continue
            shipped = int(await OrderFulfillmentService._material_shipped_qty(db, part.id) or 0)
            remaining = int(part.order_qty or 0) - shipped
            if remaining > 0:
                lines.append({'order_part_id': int(part.id), 'qty': remaining})
        if not lines:
            return cls._result(
                request,
                status='nothing_to_ship',
                message=f'工单 {order.order_no} 没有待发出的原料明细，或原料已全部发出。',
                project=cls._project_summary(project),
                order={'id': order.id, 'orderNo': order.order_no, 'stage': order.stage},
            )

        user_id = current_user.user.user_id if current_user.user else 0
        try:
            shipment = await OrderFulfillmentService.create_material_shipment(
                db,
                int(order.id),
                lines,
                request.logistics_company,
                request.tracking_no,
                None,
                request.remark,
                user_id,
            )
        except ValueError as exc:
            return cls._result(
                request,
                status='material_ship_failed',
                message=str(exc),
                project=cls._project_summary(project),
                order={'id': order.id, 'orderNo': order.order_no, 'stage': order.stage},
            )

        return cls._result(
            request,
            status='ok',
            message=(
                f'已为工单 {order.order_no} 录入原料发货 {shipment.shipment_no}，'
                f'共 {len(lines)} 条明细。'
            ),
            project=cls._project_summary(project),
            order={'id': order.id, 'orderNo': order.order_no, 'stage': order.stage},
            shipment={'id': shipment.id, 'shipmentNo': shipment.shipment_no, 'lineCount': len(lines)},
        )

    @classmethod
    async def _product_receipt(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject | None,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order = await cls._resolve_order(db, request, project)
        if order is None:
            return cls._result(
                request,
                status='missing_order',
                message='没有找到可确认收货的委外工单，请在消息里带上项目号或模具号。',
                project=cls._project_summary(project) if project else None,
            )

        shipment: EntrustProductShipment | None = None
        if request.shipment_id is not None:
            shipment = (
                await db.execute(
                    select(EntrustProductShipment).where(
                        EntrustProductShipment.id == int(request.shipment_id),
                        EntrustProductShipment.order_id == order.id,
                    )
                )
            ).scalar_one_or_none()
        else:
            shipments = (
                await db.scalars(
                    select(EntrustProductShipment)
                    .where(EntrustProductShipment.order_id == order.id)
                    .order_by(EntrustProductShipment.created_at.desc(), EntrustProductShipment.id.desc())
                )
            ).all()
            for candidate in shipments:
                pending_lines = (
                    await db.scalars(
                        select(EntrustProductShipmentLine).where(
                            EntrustProductShipmentLine.shipment_id == candidate.id,
                            EntrustProductShipmentLine.receipt_status != 'received',
                        )
                    )
                ).all()
                if pending_lines:
                    shipment = candidate
                    break

        if shipment is None:
            return cls._result(
                request,
                status='missing_shipment',
                message=f'工单 {order.order_no} 下没有待确认收货的成品发货单。',
                project=cls._project_summary(project) if project else None,
                order={'id': order.id, 'orderNo': order.order_no},
            )

        line_rows = (
            await db.scalars(
                select(EntrustProductShipmentLine).where(
                    EntrustProductShipmentLine.shipment_id == shipment.id,
                    EntrustProductShipmentLine.receipt_status != 'received',
                )
            )
        ).all()
        if not line_rows:
            return cls._result(
                request,
                status='nothing_to_receipt',
                message=f'成品发货单 {shipment.shipment_no} 已全部确认收货。',
                order={'id': order.id, 'orderNo': order.order_no},
                shipment={'id': shipment.id, 'shipmentNo': shipment.shipment_no},
            )

        line_receipts = []
        for line in line_rows:
            pending_qty = max(int(line.qty or 0) - int(line.received_qty or 0), int(line.qty or 0))
            line_receipts.append(
                {
                    'line_id': int(line.id),
                    'receipt_status': 'received',
                    'received_qty': pending_qty,
                }
            )

        user_id = current_user.user.user_id if current_user.user else 0
        try:
            await OrderFulfillmentService.confirm_product_receipt(
                db,
                int(shipment.id),
                line_receipts,
                user_id,
            )
        except ValueError as exc:
            return cls._result(
                request,
                status='product_receipt_failed',
                message=str(exc),
                order={'id': order.id, 'orderNo': order.order_no},
                shipment={'id': shipment.id, 'shipmentNo': shipment.shipment_no},
            )

        return cls._result(
            request,
            status='ok',
            message=(
                f'已确认工单 {order.order_no} 的成品到货，发货单 {shipment.shipment_no}，'
                f'共 {len(line_receipts)} 条明细。'
            ),
            project=cls._project_summary(project) if project else None,
            order={'id': order.id, 'orderNo': order.order_no, 'stage': order.stage},
            shipment={'id': shipment.id, 'shipmentNo': shipment.shipment_no, 'lineCount': len(line_receipts)},
        )

    @classmethod
    async def _followup_remind(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject | None,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order = await cls._resolve_order(db, request, project)
        if order is None:
            return cls._result(
                request,
                status='missing_order',
                message='未找到可催办的委外工单。请确认项目已发单，并提供项目号或模具号。',
                project=cls._project_summary(project) if project else None,
            )
        if str(order.status or '') != 'open':
            return cls._result(
                request,
                status='invalid_status',
                message=f'工单 {order.order_no} 已结束，不能发送催办。',
                order={'id': order.id, 'orderNo': order.order_no, 'status': order.status},
            )

        supplier = (
            await db.execute(select(EntrustSupplier).where(EntrustSupplier.id == order.supplier_id))
        ).scalar_one_or_none()
        supplier_name = str(getattr(supplier, 'name', '') or '').strip() or f'加工方#{order.supplier_id}'
        stage_label = {
            'pending_accept': '待接单',
            'accepted': '已接单',
            'material_receiving': '原料收货中',
            'producing': '生产中',
            'shipping': '成品发货中',
            'delivered': '已交付',
        }.get(str(order.stage or ''), str(order.stage or '-'))
        reminder_text = str(request.remark or '').strip() or cls._build_followup_reminder_text(
            order.order_no,
            stage_label,
            request.question,
        )

        if not request.confirm:
            return cls._result(
                request,
                status='confirmation_required',
                message=(
                    f'将向 {supplier_name} 发送催办消息（工单 {order.order_no}，当前 {stage_label}）：'
                    f'「{reminder_text}」。确认执行请再次说明「确认催办 {order.order_no}」。'
                ),
                project=cls._project_summary(project) if project else None,
                order={'id': order.id, 'orderNo': order.order_no, 'stage': order.stage, 'supplierName': supplier_name},
                reminderPreview=reminder_text,
            )

        from module_entrust.service.chat_notify_service import ChatNotifyService
        from module_entrust.entity.do.entrust_do import EntrustFollowupTask

        user_id = int(current_user.user.user_id)
        # 解析催单间隔（从用户输入提取，如"4小时没回复再催"，默认24小时）
        remind_after_hours = cls._parse_remind_after_hours(request.question) or 24

        ws = await ChatNotifyService.notify_order(
            db,
            order,
            actor_user_id=user_id,
            actor_side='our',
            content=f'【委外主管】{reminder_text}',
            event='followup_remind',
            extra={'source': 'outsource_ai', 'stage': order.stage},
        )

        # 创建/更新跟单任务
        ft_stmt = select(EntrustFollowupTask).where(
            EntrustFollowupTask.order_id == order.id,
            EntrustFollowupTask.followup_type == 'manual',
        )
        followup_task = (await db.execute(ft_stmt)).scalar_one_or_none()
        if followup_task:
            followup_task.status = 'pending'
            followup_task.notify_count = (followup_task.notify_count or 0) + 1
            followup_task.last_notified_at = datetime.now()
            followup_task.message = reminder_text
        else:
            followup_task = EntrustFollowupTask(
                order_id=order.id,
                order_no=order.order_no,
                supplier_id=order.supplier_id,
                project_id=order.project_id,
                followup_type='manual',
                status='pending',
                message=reminder_text,
                last_notified_at=datetime.now(),
                notify_count=1,
                created_by=user_id,
            )
            db.add(followup_task)
            await db.flush()

        from module_entrust.service.todo_service import SupplierTodoService

        await SupplierTodoService.ensure_schema(db)

        # 创建加工商催单回复待办
        db.add(
            EntrustSupplierTodo(
                supplier_id=order.supplier_id,
                todo_type='followup_response',
                title=f'催单回复：{order.order_no}',
                description=f'{reminder_text}（当前阶段：{stage_label}）',
                ref_type='followup',
                ref_id=followup_task.id,
                status='pending',
                remind_after_hours=remind_after_hours,
                payload={
                    'orderNo': order.order_no,
                    'orderId': order.id,
                    'projectNo': project.project_no if project else None,
                    'stage': order.stage,
                    'stageLabel': stage_label,
                    'reminderText': reminder_text,
                    'supplierName': supplier_name,
                },
                created_by=user_id,
            )
        )

        await db.commit()
        if ws:
            await ChatNotifyService.push_after_commit(ws)

        return cls._result(
            request,
            status='ok',
            message=(
                f'已向 {supplier_name} 发送催办（工单 {order.order_no}）。'
                f'如 {remind_after_hours} 小时内未回复将自动再次提醒。'
            ),
            project=cls._project_summary(project) if project else None,
            order={'id': order.id, 'orderNo': order.order_no, 'stage': order.stage, 'supplierName': supplier_name},
            reminderPreview=reminder_text,
        )

    @classmethod
    async def _report_exception(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject | None,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        order = await cls._resolve_order(db, request, project)
        if order is None:
            return cls._result(
                request,
                status='missing_order',
                message='未找到可登记异常的委外工单。若项目尚在询价阶段，请先在 ERP 完成发单。',
                project=cls._project_summary(project) if project else None,
            )

        description = str(request.description or request.remark or request.question or '').strip()
        title = description[:255] if description else '异常上报'
        exception_type = cls._infer_exception_type(description, request.exception_type)
        is_delay = 'yes' if exception_type == 'delay' else 'no'

        if not request.confirm:
            return cls._result(
                request,
                status='confirmation_required',
                message=(
                    f'将为工单 {order.order_no} 登记异常：「{title[:120]}」。'
                    '确认后系统将通知加工方并在委外管理中留痕。'
                ),
                project=cls._project_summary(project) if project else None,
                order={'id': order.id, 'orderNo': order.order_no},
                exceptionPreview={
                    'title': title,
                    'exceptionType': exception_type,
                    'description': description,
                },
            )

        from module_entrust.service.exception_service import ExceptionService

        user_id = int(current_user.user.user_id)
        exc = await ExceptionService.create_exception(
            db,
            {
                'order_id': order.id,
                'description': description,
                'is_delay': is_delay,
                'reporter_role': 'our',
                'severity': request.severity or 'normal',
            },
            user_id,
        )

        return cls._result(
            request,
            status='ok',
            message=f'已登记异常 #{exc.id}（工单 {order.order_no}）：{exc.title}',
            project=cls._project_summary(project) if project else None,
            order={'id': order.id, 'orderNo': order.order_no},
            exception={
                'id': exc.id,
                'title': exc.title,
                'status': exc.status,
                'exceptionType': exc.exception_type,
            },
        )

    @classmethod
    def _build_followup_reminder_text(cls, order_no: str, stage_label: str, question: str | None) -> str:
        custom = str(question or '').strip()
        for token in ('催一下', '催单', '催办', '催', '跟进', '跟一下'):
            custom = custom.replace(token, ' ')
        custom = ' '.join(custom.split())
        if custom and len(custom) >= 4:
            return custom[:200]
        return f'请尽快更新工单 {order_no} 进度（当前 {stage_label}），如有延误请说明原因和预计交期。'

    @classmethod
    def _parse_remind_after_hours(cls, question: str | None) -> int | None:
        """从用户输入解析催单间隔小时数，如 '4小时没回复再催' → 4"""
        import re
        text = str(question or '')
        # 匹配 "4小时" / "4 h" / "4小时后"
        m = re.search(r'(\d+)\s*(?:小时|h|hour)', text, re.I)
        if m:
            hours = int(m.group(1))
            if 1 <= hours <= 168:  # 1小时到7天
                return hours
        # 匹配 "2天" / "2天没回复"
        m = re.search(r'(\d+)\s*(?:天|day)', text, re.I)
        if m:
            days = int(m.group(1))
            if 1 <= days <= 7:
                return days * 24
        return None

    @classmethod
    def _infer_exception_type(cls, description: str, explicit: str | None) -> str:
        if explicit in {'delay', 'other'}:
            return explicit
        text = description.lower()
        delay_markers = ('延期', '延误', '交期', '迟', '晚了', '还没交', '逾期')
        if any(marker in text for marker in delay_markers):
            return 'delay'
        return 'other'

    @classmethod
    async def _resolve_order(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject | None,
    ) -> EntrustOutsourceOrder | None:
        if request.order_id is not None:
            order = (
                await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == int(request.order_id))
                )
            ).scalar_one_or_none()
            if order is not None:
                return order

        mold_no = cls._extract_mold_no(request.question, request.mold_no)
        if project is not None and mold_no:
            order = await cls._resolve_order_for_project_mold(db, int(project.id), mold_no)
            if order is not None:
                return order

        order_no = cls._extract_order_no_hint(request)
        if order_no:
            order = (
                await db.execute(
                    select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.order_no.ilike(order_no))
                )
            ).scalar_one_or_none()
            if order is not None:
                return order

        if project is None:
            return None
        return (
            await db.execute(
                select(EntrustOutsourceOrder)
                .where(
                    EntrustOutsourceOrder.project_id == project.id,
                    EntrustOutsourceOrder.status.in_(EFFECTIVE_ORDER_STATUSES),
                )
                .order_by(EntrustOutsourceOrder.id.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

    @classmethod
    async def _resolve_order_for_project_mold(
        cls,
        db: AsyncSession,
        project_id: int,
        mold_no: str,
    ) -> EntrustOutsourceOrder | None:
        mold_like = f'%{str(mold_no).strip()}%'
        return (
            await db.execute(
                select(EntrustOutsourceOrder)
                .join(EntrustOrderPart, EntrustOrderPart.order_id == EntrustOutsourceOrder.id)
                .where(
                    EntrustOutsourceOrder.project_id == project_id,
                    EntrustOutsourceOrder.status.in_(EFFECTIVE_ORDER_STATUSES),
                    EntrustOrderPart.mold_code.ilike(mold_like),
                )
                .order_by(EntrustOutsourceOrder.id.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

    @classmethod
    def _extract_order_no_hint(cls, request: OutsourceAiActionRequestModel) -> str:
        order_no = str(request.order_no or '').strip()
        if not order_no and request.question:
            match = ORDER_NO_RE.search(request.question)
            if match:
                order_no = match.group(0)
        return order_no

    @classmethod
    def _extract_mold_no(cls, question: str | None, mold_no: str | None = None) -> str:
        normalized = str(mold_no or '').strip()
        if normalized:
            return normalized.upper()
        text = str(question or '').strip()
        if not text:
            return ''
        for pattern in (
            r'模号\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)',
            r'模具号\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)',
            r'模具\s*[:：]?\s*(M\d{4,}[A-Za-z0-9_.-]*)',
        ):
            match = re.search(pattern, text, re.I)
            if match:
                return match.group(1).upper()
        match = MOLD_NO_RE.search(text)
        return match.group(0).upper() if match else ''

    @classmethod
    async def _resolve_project_by_mold(
        cls,
        db: AsyncSession,
        mold_no: str,
    ) -> EntrustProject | None:
        mold_like = f'%{str(mold_no).strip()}%'
        mold = (
            await db.execute(
                select(EntrustMold)
                .where(EntrustMold.name.ilike(mold_like))
                .order_by(EntrustMold.id.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if mold is None or mold.project_id is None:
            return None
        return (
            await db.execute(select(EntrustProject).where(EntrustProject.id == int(mold.project_id)))
        ).scalar_one_or_none()

    @classmethod
    async def _resolve_inquiry(
        cls,
        db: AsyncSession,
        request: OutsourceAiActionRequestModel,
        project: EntrustProject,
    ) -> EntrustOutsourceRequest | None:
        if request.inquiry_id is not None:
            inquiry = (
                await db.execute(
                    select(EntrustOutsourceRequest).where(
                        EntrustOutsourceRequest.id == int(request.inquiry_id),
                        EntrustOutsourceRequest.project_id == project.id,
                    )
                )
            ).scalar_one_or_none()
            if inquiry is not None:
                return inquiry

        return (
            await db.execute(
                select(EntrustOutsourceRequest)
                .where(
                    EntrustOutsourceRequest.project_id == project.id,
                    EntrustOutsourceRequest.status.in_(('sent', 'quoted')),
                )
                .order_by(EntrustOutsourceRequest.created_at.desc(), EntrustOutsourceRequest.id.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

    @classmethod
    async def _resolve_quotation_id(
        cls,
        db: AsyncSession,
        *,
        inquiry_id: int,
        supplier_name: str,
        question: str | None,
    ) -> int | None:
        invitations = (
            await db.scalars(
                select(EntrustInvitation).where(
                    EntrustInvitation.request_id == inquiry_id,
                    EntrustInvitation.status == 'quoted',
                )
            )
        ).all()
        if not invitations:
            return None

        name_hint = supplier_name.strip()
        if not name_hint and question:
            name_hint = cls._extract_supplier_name_hint(question) or ''

        if name_hint:
            for invitation in invitations:
                supplier = (
                    await db.execute(
                        select(EntrustSupplier).where(EntrustSupplier.id == invitation.supplier_id)
                    )
                ).scalar_one_or_none()
                supplier_label = str(getattr(supplier, 'name', '') or '')
                if name_hint in supplier_label or supplier_label in name_hint:
                    quote = (
                        await db.execute(
                            select(EntrustQuotation).where(EntrustQuotation.invitation_id == invitation.id)
                        )
                    ).scalar_one_or_none()
                    if quote is not None:
                        return int(quote.id)

        latest_quote: EntrustQuotation | None = None
        for invitation in invitations:
            quote = (
                await db.execute(
                    select(EntrustQuotation).where(EntrustQuotation.invitation_id == invitation.id)
                )
            ).scalar_one_or_none()
            if quote is None:
                continue
            if latest_quote is None or (quote.submitted_at or datetime.min) >= (latest_quote.submitted_at or datetime.min):
                latest_quote = quote
        return int(latest_quote.id) if latest_quote is not None else None

    @classmethod
    def _extract_supplier_name_hint(cls, question: str | None) -> str | None:
        text = str(question or '').strip()
        if not text:
            return None
        patterns = (
            r'(?:帮)?我对(.+?)下单',
            r'向(.+?)下单',
            r'给(.+?)下单',
            r'(?:定标给|选标给|定标|选标|下单给|授标给|中标给)\s*([^\s，,。.?？]+)',
            r'([^\s，,。.?？]{2,32})(?:的报价|加工方|供应商)',
        )
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                hint = match.group(1).strip().lstrip('给').rstrip('的')
                if hint and hint.upper() not in {'E26', 'EO'} and not PROJECT_NO_RE.fullmatch(hint):
                    return hint
        return None

    @classmethod
    async def _resolve_project(
        cls,
        db: AsyncSession,
        *,
        project_no: str | None,
        project_id: int | None,
        question: str | None,
        mold_no: str | None = None,
    ) -> EntrustProject | None:
        normalized_no = str(project_no or '').strip()
        if not normalized_no and question:
            match = PROJECT_NO_RE.search(question)
            if match:
                normalized_no = match.group(0).upper()

        if project_id is not None:
            project = (
                await db.execute(select(EntrustProject).where(EntrustProject.id == int(project_id)))
            ).scalar_one_or_none()
            if project is not None:
                return project

        if normalized_no:
            project = (
                await db.execute(
                    select(EntrustProject).where(EntrustProject.project_no.ilike(normalized_no))
                )
            ).scalar_one_or_none()
            if project is not None:
                return project

        resolved_mold_no = cls._extract_mold_no(question, mold_no)
        if resolved_mold_no:
            return await cls._resolve_project_by_mold(db, resolved_mold_no)
        return None

    @classmethod
    async def _build_scope_items(cls, db: AsyncSession, project_id: int) -> list[dict[str, Any]]:
        parts = (await db.execute(select(EntrustPart).where(EntrustPart.project_id == project_id))).scalars().all()
        pm_rows = (await db.execute(select(EntrustProcessMethod))).scalars().all()
        pm_map = {row.id: row.name for row in pm_rows}
        molds = (await db.execute(select(EntrustMold).where(EntrustMold.project_id == project_id))).scalars().all()
        mold_map = {row.id: row for row in molds}
        from module_entrust.service.drawing_service import normalize_mold_code

        scope_items: list[dict[str, Any]] = []
        for part in parts:
            mold_code = ''
            if part.mold_id and part.mold_id in mold_map:
                mold_code = normalize_mold_code(mold_map[part.mold_id].name or '')
            elif molds:
                mold_code = normalize_mold_code(molds[0].name or '')
            item = {
                'part_id': part.id,
                'part_no': part.part_no,
                'part_name': part.part_name,
                'qty': part.qty,
                'material': part.material,
                'mold_code': mold_code,
                'length_val': float(part.length_val) if part.length_val is not None else None,
                'width_val': float(part.width_val) if part.width_val is not None else None,
                'thickness_val': float(part.thickness_val) if part.thickness_val is not None else None,
                'spec': part.spec,
            }
            if part.process_method_ids:
                item['processes'] = [pm_map.get(pid, str(pid)) for pid in part.process_method_ids]
            scope_items.append(item)
        return scope_items

    @classmethod
    def _pick_inquiry_supplier_ids(cls, match_result: dict[str, Any], max_suppliers: int) -> list[int]:
        picked: list[int] = []
        for group_key in ('A', 'B', 'C'):
            for row in match_result.get('groups', {}).get(group_key, []) or []:
                supplier_id = row.get('supplier_id')
                if supplier_id in (None, ''):
                    continue
                inquiry_status = row.get('inquiry_status')
                if inquiry_status in {'sent', 'draft_quoted'}:
                    continue
                if row.get('has_effective_order'):
                    continue
                picked.append(int(supplier_id))
                if len(picked) >= max_suppliers:
                    return picked
        return picked

    @classmethod
    def _supplier_name_map(cls, match_result: dict[str, Any]) -> dict[int, str]:
        mapping: dict[int, str] = {}
        for group_key in ('A', 'B', 'C'):
            for row in match_result.get('groups', {}).get(group_key, []) or []:
                supplier_id = row.get('supplier_id')
                if supplier_id is None:
                    continue
                mapping[int(supplier_id)] = str(row.get('supplier_name') or f'加工方#{supplier_id}')
        return mapping

    @classmethod
    def _project_summary(cls, project: EntrustProject) -> dict[str, Any]:
        status = str(project.status or '')
        return {
            'id': project.id,
            'projectNo': project.project_no,
            'name': project.name,
            'status': status,
            'statusLabel': cls.PROJECT_STATUS_LABELS.get(status, status),
            'drawingStatus': project.drawing_status,
        }

    @classmethod
    async def _notify_processor_order_pending(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int,
        order_no: str,
        project_no: str,
        order_id: int,
        project_id: int,
    ) -> None:
        """定标后通知加工方账号：ERP 待办 + Agent 对话轮询通知。"""
        from module_ai.service.agent_notification_service import AgentNotificationService

        processor_user_id = await ChatNotifyService._supplier_login_user_id(db, supplier_id)
        if not processor_user_id:
            return

        supplier = (
            await db.execute(select(EntrustSupplier).where(EntrustSupplier.id == supplier_id))
        ).scalar_one_or_none()
        supplier_name = supplier.name if supplier else f'加工方#{supplier_id}'
        prompt = f'{order_no} 确认接单' if order_no else '确认接单'
        payload = {
            'orderNo': order_no,
            'orderId': order_id,
            'projectNo': project_no,
            'projectId': project_id,
            'uiActions': [
                {
                    'id': f'accept-order-{order_id or order_no}',
                    'title': f'确认接单 {order_no}' if order_no else '确认接单',
                    'description': '查看工单详情并确认是否接单',
                    'actionType': 'chat.suggested_question.send',
                    'prompt': prompt,
                    'riskLevel': 'medium',
                },
            ],
        }
        await AgentNotificationService.create_notification(
            db,
            target_user_id=processor_user_id,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            notification_type='order_pending_accept',
            title=f'新工单待接单：{order_no}',
            message=f'项目 {project_no} 已定标给您（{supplier_name}），请在待办或对话中确认接单。',
            payload=payload,
        )

    @classmethod
    def _result(
        cls,
        request: OutsourceAiActionRequestModel,
        *,
        status: str,
        message: str,
        **extra: Any,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'action': request.action,
            'status': status,
            'message': message,
            'projectNo': request.project_no,
            'projectId': request.project_id,
        }
        payload.update(extra)
        return payload
