"""采购员前置拆单、选地区任务投影服务。"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth_db.models import AuthUser
from backend.app.config.settings import Settings, get_settings
from backend.app.db.models.user import User
from backend.app.events import StandardEvent
from backend.app.services.event_store import EventStore
from backend.app.services.procurement_orders import (
    PRICED_REPLY_TIMEOUT_MINUTES,
    ProcurementOrderService,
)
from backend.app.services.session_state import SessionStateService
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

UTC = timezone.utc
ERP_SPLIT_TIMEOUT_SECONDS = 30.0


class BuyerProcurementTaskService:
    """管理 ERP 审批后落到采购员常驻会话里的待处理任务。"""

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        auth_session_factory: Callable[[], AsyncSession],
        *,
        session_state: SessionStateService,
        event_store: EventStore,
        procurement_orders: ProcurementOrderService,
        erp_client_factory: Callable[[str, str, float], Any] | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._auth_session_factory = auth_session_factory
        self._session_state = session_state
        self._event_store = event_store
        self._procurement_orders = procurement_orders
        self._erp_client_factory = erp_client_factory or (
            lambda base_url, token, timeout: ProcurementApiClient(
                base_url,
                token=token,
                timeout=timeout,
            )
        )

    async def create_from_external_payload(
        self,
        payload: dict[str, Any],
        *,
        settings: Settings | None = None,
    ) -> dict[str, Any]:
        runtime_settings = settings or get_settings()
        normalized_payload = _normalize_intake_payload(payload)
        buyer_user = await self._resolve_buyer_user(normalized_payload, runtime_settings)
        resident_owner = await self._session_state.ensure_role_resident_identity("purchase_user")
        resident = await self._session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
        request_key = str(normalized_payload.get("requestKey") or "")
        existing_task = _find_task_by_request_key(resident.state, request_key)
        existing_history = None if existing_task else _find_task_history_by_request_key(resident.state, request_key)
        existing_record = existing_task or existing_history
        now = datetime.now(UTC).isoformat()
        task = {
            "id": str(existing_record.get("id") if existing_record else uuid4()),
            "status": str(existing_record.get("status") or "pending_split")
            if existing_record
            else "pending_split",
            "source": _str_or_none(normalized_payload.get("source"))
            or "erp_purchase_manager_approved",
            "requestKey": request_key or f"buyer-task:{uuid4()}",
            "externalRequestId": _str_or_none(normalized_payload.get("externalRequestId")),
            "externalOrderId": _str_or_none(normalized_payload.get("externalOrderId")),
            "orderNo": _str_or_none(normalized_payload.get("orderNo"))
            or _str_or_none(normalized_payload.get("requestNo"))
            or "待拆单采购任务",
            "requestNo": _str_or_none(normalized_payload.get("requestNo")),
            "orderType": _str_or_none(normalized_payload.get("orderType")) or "quote",
            "priceStatus": _str_or_none(normalized_payload.get("priceStatus")) or "requires_quote",
            "quoteTtlHours": _positive_int(
                normalized_payload.get("quoteTtlHours"),
                runtime_settings.procurement_default_quote_ttl_hours,
            ),
            "replyTimeoutMinutes": _positive_int(
                normalized_payload.get("replyTimeoutMinutes"),
                runtime_settings.procurement_default_acceptance_timeout_minutes,
            ),
            "details": _list_dicts(normalized_payload.get("details")),
            "candidateSuppliers": _list_dicts(normalized_payload.get("suppliers"))
            or _list_dicts(normalized_payload.get("candidateSuppliers")),
            "splitGroups": _default_split_groups(normalized_payload),
            "buyerUserId": str(buyer_user.id),
            "assignedBuyerUserId": str(buyer_user.id),
            "createdAt": _str_or_none(existing_record.get("createdAt")) if existing_record else now,
            "updatedAt": now,
            "erpPayload": payload,
        }
        if existing_record and existing_record.get("publishResult"):
            task["publishResult"] = existing_record.get("publishResult")
        if existing_record and existing_record.get("publishedAt"):
            task["publishedAt"] = existing_record.get("publishedAt")
        snapshot = await self._upsert_task_in_resident(
            resident.id,
            task,
            announce=existing_record is None,
        )
        return {
            "task": task,
            "session": {
                "session_id": str(snapshot.id),
                "user_id": str(snapshot.user_id),
                "title": snapshot.title,
                "state": snapshot.state,
            },
        }

    async def refresh_split_detail(
        self,
        *,
        task_id: str | UUID,
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        runtime_settings = settings or get_settings()
        resident_owner = await self._session_state.ensure_role_resident_identity("purchase_user")
        resident = await self._session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
        task = _find_task(resident.state, str(task_id))
        if task is None:
            return None
        token = str(erp_token or "").strip()
        if not token:
            raise ValueError("缺少 ERP 登录 token，不能刷新拆单分组。请重新登录后再打开待拆单。")
        base_url = str(runtime_settings.procurement_base_url or "").strip()
        if not base_url:
            raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能刷新拆单分组。")
        request_id = _task_request_id(task)
        if request_id is None:
            raise ValueError("当前采购任务缺少 ERP requestId，不能刷新拆单分组。")

        client = self._erp_client_factory(base_url, token, ERP_SPLIT_TIMEOUT_SECONDS)
        try:
            split_detail = await asyncio.to_thread(client.get_split_detail, request_id)
        except ProcurementApiError as exc:
            raise ValueError(f"ERP 拆单详情读取失败：{exc.message}") from exc
        except Exception as exc:
            raise ValueError(f"ERP 拆单详情读取失败：{exc}") from exc

        split_details = _first_list_dicts(split_detail, "pendingDetails", "details", "items", "rows")
        split_groups = _first_list_dicts(split_detail, "splitGroups", "groups", "dispatchGroups")
        payload = _normalize_intake_payload(
            {
                **task,
                "requestKey": task.get("requestKey") or task.get("id"),
                "details": split_details or task.get("details"),
                "splitGroups": split_groups,
                "splitDetail": split_detail,
            }
        )
        details = _list_dicts(payload.get("details")) or _list_dicts(task.get("details"))
        refreshed_task = {
            **task,
            "requestNo": _str_or_none(payload.get("requestNo")) or _str_or_none(task.get("requestNo")),
            "orderNo": _str_or_none(payload.get("orderNo")) or _str_or_none(task.get("orderNo")),
            "details": details,
            "splitGroups": _default_split_groups({**payload, "details": details}),
            "updatedAt": datetime.now(UTC).isoformat(),
            "erpPayload": {**_dict(task.get("erpPayload")), "splitDetail": split_detail},
        }
        snapshot = await self._upsert_task_in_resident(
            resident.id,
            refreshed_task,
            announce=False,
        )
        return {
            "task": refreshed_task,
            "session": {
                "session_id": str(snapshot.id),
                "user_id": str(snapshot.user_id),
                "title": snapshot.title,
                "state": snapshot.state,
            },
        }

    async def publish_inquiry(
        self,
        *,
        task_id: str | UUID,
        actor_user_id: str | UUID,
        payload: dict[str, Any],
        erp_token: str | None = None,
        settings: Settings | None = None,
    ) -> dict[str, Any] | None:
        runtime_settings = settings or get_settings()
        resident_owner = await self._session_state.ensure_role_resident_identity("purchase_user")
        resident = await self._session_state.ensure_buyer_resident_session(user_id=resident_owner.id)
        task = _find_task(resident.state, str(task_id))
        if task is None:
            return None
        if str(task.get("status")) != "pending_split":
            raise ValueError("当前采购任务已处理，不能重复发布询价。")

        groups = _list_dicts(payload.get("groups")) or _list_dicts(task.get("splitGroups"))
        if not groups:
            raise ValueError("请至少保留一个拆单分组。")

        erp_split = await self._confirm_erp_split(
            task=task,
            groups=groups,
            erp_token=erp_token,
            settings=runtime_settings,
        )
        inquiry_groups = _inquiry_groups_from_erp_split(
            task=task,
            requested_groups=groups,
            erp_split=erp_split,
        )
        if not inquiry_groups:
            raise ValueError("ERP 拆单成功，但未返回可发布询价的拆单分组。")
        route_previews = await self._preview_erp_group_routes(
            groups=inquiry_groups,
            erp_token=erp_token,
            settings=runtime_settings,
        )
        quote_groups = [
            group
            for group in inquiry_groups
            if _group_should_publish_quote(group)
        ]
        direct_award_groups = [
            group
            for group in inquiry_groups
            if _group_should_award_priced(group)
        ]

        now = datetime.now(UTC).isoformat()
        orders: list[dict[str, Any]] = []
        all_assignments: list[dict[str, Any]] = []
        awards: list[dict[str, Any]] = []
        for index, group in enumerate(quote_groups, start=1):
            details = _group_details(group, task)
            suppliers = _publish_suppliers_for_group(group, task)
            if not suppliers:
                raise ValueError(f"分组 {group.get('groupName') or index} 缺少候选供应商，不能发布询价。")
            split_group_id = _first_non_empty(group, "erpSplitGroupId", "erpGroupId")
            split_group_no = _str_or_none(_first_non_empty(group, "erpSplitGroupNo", "groupNo"))
            category_name = _str_or_none(
                _first_non_empty(group, "categoryName", "category_name", "ruleCategory", "rule_category")
            )
            biz_type = _str_or_none(
                _first_non_empty(group, "bizType", "biz_type", "materialCategory", "material_category")
            )
            order_no = (
                f"{task.get('orderNo')}-{split_group_no}"
                if split_group_no
                else f"{task.get('orderNo')}-{index}"
                if len(inquiry_groups) > 1
                else task.get("orderNo")
            )
            order_payload = {
                "requestKey": (
                    f"{task.get('requestKey')}:erp-split:"
                    f"{split_group_id or group.get('groupKey') or index}"
                ),
                "orderType": "quote",
                "externalOrderId": _str_or_none(split_group_id) or task.get("externalOrderId"),
                "externalOrderNo": task.get("orderNo"),
                "orderNo": order_no,
                "requestNo": task.get("requestNo"),
                "priceStatus": "requires_quote",
                "categoryName": category_name,
                "bizType": biz_type,
                "buyerUserId": str(resident.user_id),
                "quoteTtlHours": _positive_int(
                    group.get("quoteTtlHours") or payload.get("quoteTtlHours"),
                    _positive_int(task.get("quoteTtlHours"), 24),
                ),
                "replyTimeoutMinutes": _positive_int(
                    group.get("replyTimeoutMinutes") or payload.get("replyTimeoutMinutes"),
                    _positive_int(task.get("replyTimeoutMinutes"), PRICED_REPLY_TIMEOUT_MINUTES),
                ),
                "details": details,
                "suppliers": suppliers,
                "payload": {
                    "buyerTaskId": str(task_id),
                    "actorUserId": str(actor_user_id),
                    "groupKey": group.get("groupKey") or f"group-{index}",
                    "groupName": group.get("groupName") or f"拆单分组 {index}",
                    "categoryName": category_name,
                    "bizType": biz_type,
                    "erpSplitGroupId": split_group_id,
                    "erpSplitGroupNo": split_group_no,
                },
                "erpPayload": {
                    "buyerTask": task,
                    "publishPayload": payload,
                    "group": group,
                    "erpSplit": erp_split.get("summary"),
                    "routePreview": group.get("erpRoutePreview"),
                },
            }
            result = await self._procurement_orders.create_external_procurement_order(order_payload)
            orders.append(result.get("order") if isinstance(result.get("order"), dict) else result)
            all_assignments.extend(_list_dicts(result.get("assignments")))

        for index, group in enumerate(direct_award_groups, start=1):
            award = await self._award_priced_group(
                task=task,
                group=group,
                group_index=index,
                publish_payload=payload,
                erp_split=erp_split,
                actor_user_id=str(actor_user_id),
                erp_token=erp_token,
                settings=runtime_settings,
                buyer_user_id=str(resident.user_id),
            )
            awards.append(award)
            order = award.get("order")
            if isinstance(order, dict):
                orders.append(order)
            all_assignments.extend(_list_dicts(award.get("assignments")))

        completed_status = (
            "inquiry_published"
            if quote_groups
            else "supplier_acceptance_published"
            if awards
            else "route_resolved"
        )
        completed_task = {
            **task,
            "status": completed_status,
            "publishedAt": now,
            "updatedAt": now,
            "publishResult": {
                "orders": orders,
                "assignmentCount": len(all_assignments),
                "erpSplit": erp_split.get("summary"),
                "routePreviews": route_previews,
                "awards": awards,
                "quoteGroupCount": len(quote_groups),
                "directAwardCount": len(awards),
                "pricedGroupCount": len(
                    [
                        item
                        for item in route_previews
                        if item.get("priceStatus") == "priced"
                        and item.get("shouldDispatchQuote") is False
                    ]
                ),
            },
        }
        await self._upsert_task_in_resident(resident.id, completed_task, announce=False)
        await self._event_store.publish(
            StandardEvent(
                type="workflow.buyer.inquiry_publish_confirmed",
                layer="agent",
                session_id=str(resident.id),
                payload={
                    "task": completed_task,
                    "orders": orders,
                    "assignments": all_assignments,
                },
            )
        )
        return {
            "task": completed_task,
            "orders": orders,
            "assignments": all_assignments,
            "erpSplit": erp_split.get("summary"),
            "routePreviews": route_previews,
            "awards": awards,
        }

    async def _award_priced_group(
        self,
        *,
        task: dict[str, Any],
        group: dict[str, Any],
        group_index: int,
        publish_payload: dict[str, Any],
        erp_split: dict[str, Any],
        actor_user_id: str,
        erp_token: str | None,
        settings: Settings,
        buyer_user_id: str,
    ) -> dict[str, Any]:
        token = str(erp_token or "").strip()
        if not token:
            raise ValueError("缺少 ERP 登录 token，不能确认已有价分组并下单。请重新登录后再发布。")
        base_url = str(settings.procurement_base_url or "").strip()
        if not base_url:
            raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能确认已有价分组并下单。")

        preview = _dict(group.get("erpRoutePreview"))
        supplier = _supplier_from_priced_route(group, preview, fallback_index=group_index)
        award_payload = _priced_group_award_payload(
            task=task,
            group=group,
            preview=preview,
            supplier=supplier,
            actor_user_id=actor_user_id,
        )
        idempotency_key = _award_idempotency_key(task, award_payload)
        client = self._erp_client_factory(base_url, token, ERP_SPLIT_TIMEOUT_SECONDS)
        try:
            erp_award = await asyncio.to_thread(
                client.call_agent_procurement_endpoint,
                "/api/agent/procurement/actions/award",
                {**award_payload, "idempotencyKey": idempotency_key},
                idempotency_key=idempotency_key,
            )
        except ProcurementApiError as exc:
            raise ValueError(f"ERP 已有价分组下单失败：{exc.message}") from exc
        except Exception as exc:
            raise ValueError(f"ERP 已有价分组下单失败：{exc}") from exc

        local_payload = _priced_group_local_order_payload(
            task=task,
            group=group,
            preview=preview,
            supplier=supplier,
            award_payload=award_payload,
            erp_award=erp_award,
            publish_payload=publish_payload,
            erp_split=erp_split,
            buyer_user_id=buyer_user_id,
        )
        local_result = await self._procurement_orders.create_external_procurement_order(local_payload)
        return {
            "groupId": award_payload.get("groupId"),
            "groupNo": award_payload.get("groupNo"),
            "supplierId": award_payload.get("supplierId"),
            "supplierName": award_payload.get("supplierName"),
            "finalConfirmedPrice": award_payload.get("finalConfirmedPrice"),
            "order": local_result.get("order") if isinstance(local_result.get("order"), dict) else None,
            "assignments": _list_dicts(local_result.get("assignments")),
            "erpAward": erp_award,
        }

    async def _confirm_erp_split(
        self,
        *,
        task: dict[str, Any],
        groups: list[dict[str, Any]],
        erp_token: str | None,
        settings: Settings,
    ) -> dict[str, Any]:
        token = str(erp_token or "").strip()
        if not token:
            raise ValueError("缺少 ERP 登录 token，不能生成真实拆单。请重新登录后再发布询价。")
        base_url = str(settings.procurement_base_url or "").strip()
        if not base_url:
            raise ValueError("未配置 ERP 地址 PROCUREMENT_BASE_URL，不能生成真实拆单。")
        request_id = _task_request_id(task)
        if request_id is None:
            raise ValueError("当前采购任务缺少 ERP requestId，不能提交真实拆单。")

        client = self._erp_client_factory(base_url, token, ERP_SPLIT_TIMEOUT_SECONDS)
        split_detail: dict[str, Any] | None = None
        assignments: list[dict[str, Any]] = []
        confirm_payload: dict[str, Any] = {"requestId": request_id, "assignments": assignments, "autoRoute": False}
        try:
            split_detail = await asyncio.to_thread(client.get_split_detail, request_id)
            assignments = _erp_split_assignments(split_detail, groups)
            confirm_payload = {"requestId": request_id, "assignments": assignments, "autoRoute": False}
            split_result = await asyncio.to_thread(client.confirm_split, confirm_payload)
        except ProcurementApiError as exc:
            if _is_no_split_detail_error(exc.message):
                recovered_split = await self._recover_existing_erp_split(
                    client=client,
                    task=task,
                    request_id=request_id,
                    requested_groups=groups,
                    assignments=assignments,
                    reason=exc.message,
                )
                if recovered_split is not None:
                    return recovered_split
            raise ValueError(f"ERP 拆单提交失败：{exc.message}") from exc
        except Exception as exc:
            raise ValueError(f"ERP 拆单提交失败：{exc}") from exc

        if split_detail is None:
            raise ValueError("ERP 拆单提交失败：未返回拆单明细。")
        return {
            "requestId": request_id,
            "detail": split_detail,
            "payload": confirm_payload,
            "result": split_result,
            "summary": _erp_split_summary(
                request_id=request_id,
                assignments=assignments,
                split_result=split_result,
            ),
        }

    async def _recover_existing_erp_split(
        self,
        *,
        client: Any,
        task: dict[str, Any],
        request_id: int,
        requested_groups: list[dict[str, Any]],
        assignments: list[dict[str, Any]],
        reason: str,
    ) -> dict[str, Any] | None:
        try:
            decision_payload = await asyncio.to_thread(client.list_decisions)
        except Exception:
            return None

        decision_rows = _decision_rows_from_payload(decision_payload)
        request_rows = [
            row
            for row in decision_rows
            if _decision_row_request_id(row) == request_id
        ]
        recovered_request_id = request_id
        if not request_rows:
            request_rows = _matching_decision_rows_for_task(decision_rows, task)
            recovered_request_id = (
                _decision_row_request_id(request_rows[0]) if request_rows else request_id
            ) or request_id
        if not request_rows:
            return None

        erp_groups: list[dict[str, Any]] = []
        result_groups: list[dict[str, Any]] = []
        fallback_groups = _fallback_requested_split_groups(task, requested_groups)
        for index, row in enumerate(request_rows, start=1):
            group_id = _int_or_none(
                _first_non_empty(row, "groupId", "group_id", "splitGroupId", "split_group_id", "id")
            )
            if group_id is None:
                continue
            group_no = _str_or_none(_first_non_empty(row, "groupNo", "group_no"))
            fallback_group = _matching_fallback_group(row, fallback_groups, index)
            try:
                detail_payload = await asyncio.to_thread(client.get_decision, group_id)
            except Exception:
                detail_payload = {}
            group = _existing_erp_group_from_decision(
                row=row,
                detail_payload=_dict(detail_payload),
                requested_group=fallback_group,
                index=index,
            )
            if not _list_dicts(group.get("details")):
                continue
            erp_groups.append(group)
            result_groups.append({"groupId": group_id, "groupNo": group_no})

        if not erp_groups:
            return None

        split_detail = {
            "requestId": recovered_request_id,
            "originalRequestId": request_id if recovered_request_id != request_id else None,
            "pendingDetails": [
                detail
                for group in erp_groups
                for detail in _list_dicts(group.get("details"))
            ],
            "groups": erp_groups,
            "alreadyConfirmed": True,
            "recoverReason": reason,
        }
        split_result = {
            "requestId": recovered_request_id,
            "originalRequestId": request_id if recovered_request_id != request_id else None,
            "groupCount": len(result_groups),
            "groups": result_groups,
            "alreadyConfirmed": True,
            "recoverReason": reason,
        }
        return {
            "requestId": recovered_request_id,
            "detail": split_detail,
            "payload": {"requestId": recovered_request_id, "assignments": assignments, "autoRoute": False},
            "result": split_result,
            "summary": _erp_split_summary(
                request_id=recovered_request_id,
                assignments=assignments,
                split_result=split_result,
            ),
        }

    async def _preview_erp_group_routes(
        self,
        *,
        groups: list[dict[str, Any]],
        erp_token: str | None,
        settings: Settings,
    ) -> list[dict[str, Any]]:
        token = str(erp_token or "").strip()
        base_url = str(settings.procurement_base_url or "").strip()
        if not token or not base_url:
            return []

        client = self._erp_client_factory(base_url, token, ERP_SPLIT_TIMEOUT_SECONDS)
        route_previews: list[dict[str, Any]] = []
        for group in groups:
            group_id = _int_or_none(_first_non_empty(group, "erpSplitGroupId", "erpGroupId"))
            if group_id is None:
                continue
            group_no = _str_or_none(_first_non_empty(group, "erpSplitGroupNo", "groupNo", "groupName"))
            if _group_already_ordered(group):
                preview_payload = _already_ordered_route_preview(group, group_id=group_id, group_no=group_no)
                group["erpRoutePreview"] = preview_payload
                route_previews.append(preview_payload)
                continue
            supplier_ids = _supplier_ids_from_group(group)
            try:
                preview = await asyncio.to_thread(
                    client.preview_decision_route,
                    group_id,
                    supplier_ids or None,
                )
            except ProcurementApiError as exc:
                error_payload = {
                    "groupId": group_id,
                    "groupNo": group_no,
                    "routeStatus": "preview_error",
                    "priceStatus": "unknown",
                    "shouldDispatchQuote": True,
                    "routeReason": f"ERP 路由预览失败：{exc.message}",
                }
                group["erpRoutePreview"] = error_payload
                route_previews.append(error_payload)
                continue
            except Exception as exc:
                error_payload = {
                    "groupId": group_id,
                    "groupNo": group_no,
                    "routeStatus": "preview_error",
                    "priceStatus": "unknown",
                    "shouldDispatchQuote": True,
                    "routeReason": f"ERP 路由预览失败：{exc}",
                }
                group["erpRoutePreview"] = error_payload
                route_previews.append(error_payload)
                continue

            preview_payload = _normalize_route_preview(preview, group_id=group_id, group_no=group_no)
            group["erpRoutePreview"] = preview_payload
            route_previews.append(preview_payload)
        return route_previews

    async def _resolve_buyer_user(self, payload: dict[str, Any], settings: Settings) -> User:
        buyer_erp_user_id = payload.get("buyerErpUserId") or payload.get("buyerUserId")
        if buyer_erp_user_id not in (None, ""):
            return await self._session_state.ensure_erp_user_identity(str(buyer_erp_user_id))

        buyer_auth_user_id = payload.get("buyerAuthUserId") or payload.get("authUserId")
        if buyer_auth_user_id not in (None, ""):
            return await self._session_state.ensure_auth_user_identity(UUID(str(buyer_auth_user_id)))

        async with self._auth_session_factory() as session:
            result = await session.execute(
                select(AuthUser).where(
                    AuthUser.is_active.is_(True),
                    AuthUser.role.in_({"buyer", "admin"}),
                )
            )
            users = list(result.scalars().all())
            buyers = [item for item in users if item.role == "buyer"]
            selected = buyers[0] if len(buyers) == 1 else users[0] if len(users) == 1 else None
            if selected is not None:
                return await self._session_state.ensure_auth_user_identity(selected.id)

        if settings.is_dev:
            return await self._session_state.ensure_dev_user()
        raise ValueError("未能确定采购员，请传 buyerErpUserId 或 buyerAuthUserId。")

    async def _upsert_task_in_resident(
        self,
        session_id: str | UUID,
        task: dict[str, Any],
        *,
        announce: bool,
    ):
        snapshot = await self._session_state.get_session(session_id)
        state = dict(snapshot.state)
        current_tasks = [
            item
            for item in state.get("buyer_procurement_tasks", [])
            if isinstance(item, dict) and item.get("id") and _is_open_resident_task(item)
        ]
        task_id = str(task.get("id"))
        next_tasks = [item for item in current_tasks if str(item.get("id")) != task_id]
        if _is_open_resident_task(task):
            next_tasks.insert(0, task)
        patch = {
            "status": "purchase_user_resident_active" if next_tasks else "purchase_user_resident_idle",
            "buyer_procurement_tasks": next_tasks[:40],
            "buyer_procurement_task_history": _upsert_task_history(
                state.get("buyer_procurement_task_history"),
                task,
            ),
        }
        updated = await self._session_state.patch_state(session_id, patch)
        await self._event_store.publish(
            StandardEvent(
                type="workflow.buyer.procurement_intake_received"
                if announce
                else "workflow.buyer.procurement_task_updated",
                layer="agent",
                session_id=str(session_id),
                payload={"task": task},
            )
        )
        return updated


def _default_split_groups(payload: dict[str, Any]) -> list[dict[str, Any]]:
    details = _list_dicts(payload.get("details"))
    groups = _list_dicts(payload.get("splitGroups")) or _list_dicts(payload.get("groups"))
    if groups:
        detail_index_by_id = _detail_index_by_id(details)
        normalized_groups: list[dict[str, Any]] = []
        for index, group in enumerate(groups, start=1):
            detail_indexes = _normalize_detail_indexes(group.get("detailIndexes"), len(details))
            if not detail_indexes:
                detail_indexes = _detail_indexes_from_group_ids(group, detail_index_by_id)
            group_details = _list_dicts(group.get("details"))
            if not group_details and detail_indexes:
                group_details = [details[item] for item in detail_indexes if 0 <= item < len(details)]
            detail_ids = _group_detail_ids(group)
            normalized_groups.append(
                {
                    **group,
                    "groupKey": str(
                        _first_non_empty(
                            group,
                            "groupKey",
                            "group_key",
                            "erpGroupKey",
                            "erpSplitGroupId",
                            "erpGroupId",
                            "groupNo",
                            "id",
                        )
                        or f"group-{index}"
                    ),
                    "groupName": str(
                        _first_non_empty(
                            group,
                            "groupName",
                            "name",
                            "categoryName",
                            "category_name",
                            "bizType",
                            "biz_type",
                        )
                        or f"拆单分组 {index}"
                    ),
                    "detailIds": detail_ids,
                    "detailIndexes": detail_indexes,
                    "details": group_details,
                    "detailCount": _int_or_none(
                        _first_non_empty(group, "detailCount", "detail_count")
                    )
                    or len(group_details)
                    or len(detail_indexes)
                    or len(detail_ids),
                    "receiveSiteId": _first_non_empty(group, "receiveSiteId", "receive_site_id"),
                    "receiveSiteName": _first_non_empty(group, "receiveSiteName", "receive_site_name"),
                    "receiveSiteType": _first_non_empty(group, "receiveSiteType", "receive_site_type"),
                    "receiveAddressSnapshot": _first_non_empty(
                        group,
                        "receiveAddressSnapshot",
                        "receive_address_snapshot",
                    ),
                }
            )
        return normalized_groups
    return [
        {
            "groupKey": "group-1",
            "groupName": "默认拆单分组",
            "detailIndexes": list(range(len(details))),
            "details": details,
        }
    ]


def _detail_index_by_id(details: list[dict[str, Any]]) -> dict[str, int]:
    result: dict[str, int] = {}
    for index, detail in enumerate(details):
        for key in ("requestDetailId", "request_detail_id", "detailId", "detail_id", "id"):
            value = detail.get(key)
            if value not in (None, ""):
                result[_identity_key(value)] = index
    return result


def _detail_indexes_from_group_ids(
    group: dict[str, Any],
    detail_index_by_id: dict[str, int],
) -> list[int]:
    indexes: list[int] = []
    for detail_id in _group_detail_ids(group):
        index = detail_index_by_id.get(_identity_key(detail_id))
        if index is not None and index not in indexes:
            indexes.append(index)
    return indexes


def _group_detail_ids(group: dict[str, Any]) -> list[Any]:
    for key in ("detailIds", "requestDetailIds", "detail_ids", "request_detail_ids"):
        values = _list_values(group.get(key))
        if values:
            return values
    return []


def _normalize_detail_indexes(value: Any, detail_count: int) -> list[int]:
    indexes: list[int] = []
    for item in _list_values(value):
        try:
            index = int(item)
        except (TypeError, ValueError):
            continue
        if 0 <= index < detail_count and index not in indexes:
            indexes.append(index)
    return indexes


def _identity_key(value: Any) -> str:
    try:
        return str(int(str(value).strip()))
    except (TypeError, ValueError):
        return str(value).strip()


def _normalize_intake_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Map ERP/lzm approval envelopes into the buyer task contract."""

    nested_sources = [
        _dict(payload.get("payload")),
        _dict(payload.get("approvalResult")),
        _dict(payload.get("approval")),
        _dict(payload.get("purchaseApproval")),
        _dict(payload.get("purchaseRequest")),
        _dict(payload.get("request")),
        _dict(payload.get("order")),
        _dict(payload.get("splitDetail")),
        _dict(payload.get("designImport")),
        _dict(payload.get("designUpload")),
    ]
    normalized = dict(payload)
    for source in nested_sources:
        for key, value in source.items():
            if normalized.get(key) in (None, "", [], {}):
                normalized[key] = value

    request_key = _first_non_empty(
        normalized,
        "requestKey",
        "taskKey",
        "approvalKey",
        "businessKey",
        "idempotencyKey",
        "requestId",
        "externalRequestId",
        "externalOrderId",
        "orderNo",
        "requestNo",
    )
    if request_key in (None, ""):
        raise ValueError("requestKey 不能为空。")
    normalized["requestKey"] = str(request_key)

    normalized["source"] = (
        _str_or_none(normalized.get("source")) or "erp_purchase_manager_approved"
    )
    normalized["externalRequestId"] = _str_or_none(
        _first_non_empty(
            normalized,
            "externalRequestId",
            "requestId",
            "purchaseRequestId",
            "approvalRequestId",
        )
    )
    normalized["externalOrderId"] = _str_or_none(
        _first_non_empty(normalized, "externalOrderId", "orderId", "purchaseOrderId")
    )
    normalized["orderNo"] = _str_or_none(
        _first_non_empty(
            normalized,
            "orderNo",
            "externalOrderNo",
            "purchaseOrderNo",
            "businessNo",
            "requestNo",
        )
    )
    normalized["requestNo"] = _str_or_none(
        _first_non_empty(normalized, "requestNo", "purchaseRequestNo", "businessNo")
    )
    normalized["details"] = _first_list_dicts(
        normalized,
        "details",
        "items",
        "materials",
        "rows",
        "previewRows",
        "detailList",
        "pendingDetails",
    )
    normalized["suppliers"] = (
        _first_list_dicts(normalized, "suppliers", "candidateSuppliers", "supplierList")
        or _suppliers_from_split_groups(normalized)
    )
    raw_groups = _first_list_dicts(
        normalized,
        "splitGroups",
        "groups",
        "split_groups",
        "dispatchGroups",
    )
    normalized["splitGroups"] = _normalize_split_groups(raw_groups)
    return normalized


def _group_details(group: dict[str, Any], task: dict[str, Any]) -> list[dict[str, Any]]:
    details = _list_dicts(group.get("details"))
    if details:
        return details
    all_details = _list_dicts(task.get("details"))
    indexes = group.get("detailIndexes")
    if isinstance(indexes, list):
        selected = []
        for value in indexes:
            try:
                index = int(value)
            except (TypeError, ValueError):
                continue
            if 0 <= index < len(all_details):
                selected.append(all_details[index])
        if selected:
            return selected
    return all_details


def _task_request_id(task: dict[str, Any]) -> int | None:
    sources = [
        task,
        _dict(task.get("approvalResult")),
        _dict(task.get("purchaseApproval")),
        _dict(task.get("payload")),
        _dict(task.get("erpPayload")),
    ]
    for source in sources:
        value = _first_non_empty(
            source,
            "externalRequestId",
            "requestId",
            "purchaseRequestId",
            "approvalRequestId",
            "id",
        )
        parsed = _int_or_none(value)
        if parsed is not None:
            return parsed
    request_key = _str_or_none(task.get("requestKey"))
    if request_key:
        match = re.search(r"(?:purchase-approval|approval|request)[:\-](\d+)", request_key)
        if match:
            return _int_or_none(match.group(1))
    return None


def _erp_split_assignments(
    split_detail: dict[str, Any],
    requested_groups: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    pending_details = _erp_pending_details(split_detail)
    erp_groups = _list_dicts(split_detail.get("groups"))
    if not pending_details:
        raise ValueError("ERP 未返回可拆单明细。")
    if not erp_groups:
        raise ValueError("ERP 未返回拆单分组。")

    first_group_key = _str_or_none(erp_groups[0].get("groupKey"))
    detail_group_key = _erp_detail_group_key_map(erp_groups)
    site_by_group_key = _receive_sites_by_erp_group_key(erp_groups, requested_groups)

    assignments: list[dict[str, Any]] = []
    for detail in pending_details:
        request_detail_id = _int_or_none(
            _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
        )
        if request_detail_id is None:
            continue
        target_group_key = detail_group_key.get(request_detail_id) or first_group_key
        if not target_group_key:
            raise ValueError("ERP 拆单分组缺少 groupKey。")
        site = site_by_group_key.get(target_group_key)
        if site is None:
            raise ValueError("请为每个拆单分组选择收货地区。")
        assignments.append(
            {
                "requestDetailId": request_detail_id,
                "targetGroupKey": target_group_key,
                "receiveSiteId": site.get("receiveSiteId"),
                "receiveSiteName": site.get("receiveSiteName"),
                "receiveSiteType": site.get("receiveSiteType"),
                "receiveAddressSnapshot": site.get("receiveAddressSnapshot"),
            }
        )
    if not assignments:
        raise ValueError("ERP 拆单明细缺少 requestDetailId。")
    return assignments


def _receive_sites_by_erp_group_key(
    erp_groups: list[dict[str, Any]],
    requested_groups: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    requested_by_key = {
        str(group.get("groupKey")): site
        for group in requested_groups
        if group.get("groupKey") and (site := _receive_site_from_group(group))
    }
    site_by_group_key: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    for index, erp_group in enumerate(erp_groups):
        erp_group_key = _str_or_none(erp_group.get("groupKey"))
        if not erp_group_key:
            continue
        site = requested_by_key.get(erp_group_key)
        if site is None and index < len(requested_groups):
            site = _receive_site_from_group(requested_groups[index])
        if site is None:
            missing.append(
                _str_or_none(
                    _first_non_empty(erp_group, "groupName", "categoryName", "moldNo", "groupKey")
                )
                or f"分组 {index + 1}"
            )
            continue
        site_by_group_key[erp_group_key] = site
    if missing:
        raise ValueError(f"请为每个拆单分组选择收货地区：{', '.join(missing)}。")
    if not site_by_group_key:
        raise ValueError("请为每个拆单分组选择收货地区。")
    return site_by_group_key


def _inquiry_groups_from_erp_split(
    *,
    task: dict[str, Any],
    requested_groups: list[dict[str, Any]],
    erp_split: dict[str, Any],
) -> list[dict[str, Any]]:
    split_detail = _dict(erp_split.get("detail"))
    split_result = _dict(erp_split.get("result"))
    pending_details = _erp_pending_details(split_detail)
    erp_groups = _list_dicts(split_detail.get("groups"))
    result_groups = _split_result_groups(split_result)
    assignments = _list_dicts(_dict(erp_split.get("payload")).get("assignments"))
    assignment_by_detail_id = {
        _int_or_none(item.get("requestDetailId")): item
        for item in assignments
        if _int_or_none(item.get("requestDetailId")) is not None
    }
    details_by_id = {
        _int_or_none(_first_non_empty(item, "requestDetailId", "detailId", "request_detail_id", "id")): item
        for item in pending_details
        if _int_or_none(_first_non_empty(item, "requestDetailId", "detailId", "request_detail_id", "id"))
        is not None
    }
    selected_suppliers = _list_dicts(task.get("candidateSuppliers")) or _selected_suppliers(requested_groups)
    site_by_group_key = _receive_sites_by_erp_group_key(erp_groups, requested_groups)

    groups: list[dict[str, Any]] = []
    used_detail_ids: set[int] = set()
    for index, erp_group in enumerate(erp_groups, start=1):
        group_key = _str_or_none(erp_group.get("groupKey"))
        if not group_key:
            continue
        detail_ids = [_int_or_none(value) for value in _erp_group_detail_ids(erp_group)]
        normalized_ids = [item for item in detail_ids if item is not None]
        if not normalized_ids and index == 1:
            normalized_ids = list(details_by_id)
        group_details: list[dict[str, Any]] = []
        for detail_id in normalized_ids:
            detail = details_by_id.get(detail_id)
            if detail is None:
                continue
            assignment = assignment_by_detail_id.get(detail_id) or {}
            group_details.append(_erp_detail_payload(detail, assignment))
            used_detail_ids.add(detail_id)
        if not group_details:
            continue
        result_group = result_groups[index - 1] if index - 1 < len(result_groups) else {}
        site = (
            _receive_site_from_group(group_details[0])
            or _receive_site_from_group(erp_group)
            or site_by_group_key.get(group_key)
        )
        group_no = _str_or_none(_first_non_empty(result_group, "groupNo", "group_no"))
        category_name = _str_or_none(
            _first_non_empty(erp_group, "categoryName", "category_name", "ruleCategory", "rule_category")
        )
        biz_type = _str_or_none(
            _first_non_empty(erp_group, "bizType", "biz_type", "materialCategory", "material_category")
        )
        groups.append(
            {
                "groupKey": group_key,
                "groupName": group_no
                or category_name
                or _str_or_none(_first_non_empty(erp_group, "moldNo"))
                or f"ERP拆单分组 {index}",
                "categoryName": category_name,
                "bizType": biz_type,
                "details": group_details,
                "suppliers": selected_suppliers,
                "receiveSiteId": site.get("receiveSiteId") if site else None,
                "receiveSiteName": site.get("receiveSiteName") if site else None,
                "receiveSiteType": site.get("receiveSiteType") if site else None,
                "receiveAddressSnapshot": site.get("receiveAddressSnapshot") if site else None,
                "groupStatus": _str_or_none(_first_non_empty(erp_group, "groupStatus", "group_status")),
                "splitStatus": _str_or_none(_first_non_empty(erp_group, "splitStatus", "split_status")),
                "orderId": _first_non_empty(erp_group, "orderId", "order_id"),
                "orderNo": _str_or_none(_first_non_empty(erp_group, "orderNo", "order_no")),
                "quoteTtlHours": _positive_int(requested_groups[0].get("quoteTtlHours"), 24)
                if requested_groups
                else _positive_int(task.get("quoteTtlHours"), 24),
                "replyTimeoutMinutes": _positive_int(
                    requested_groups[0].get("replyTimeoutMinutes"),
                    _positive_int(task.get("replyTimeoutMinutes"), PRICED_REPLY_TIMEOUT_MINUTES),
                )
                if requested_groups
                else _positive_int(task.get("replyTimeoutMinutes"), PRICED_REPLY_TIMEOUT_MINUTES),
                "erpSplitGroupId": _first_non_empty(result_group, "groupId", "group_id"),
                "erpSplitGroupNo": group_no,
            }
        )

    remaining_details = [
        detail
        for detail_id, detail in details_by_id.items()
        if detail_id is not None and detail_id not in used_detail_ids
    ]
    if remaining_details and groups:
        groups[0]["details"].extend(
            _erp_detail_payload(
                detail,
                assignment_by_detail_id.get(
                    _int_or_none(
                        _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
                    )
                )
                or {},
            )
            for detail in remaining_details
        )
    return groups


def _is_no_split_detail_error(message: str | None) -> bool:
    text = str(message or "")
    return any(
        keyword in text
        for keyword in (
            "没有可拆单明细",
            "无可拆单明细",
            "不存在可拆单明细",
            "未返回可拆单明细",
        )
    )


def _decision_rows_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return _list_dicts(payload)
    source = _dict(payload)
    return _first_list_dicts(source, "rows", "items", "list", "groups", "data")


def _decision_row_request_id(row: dict[str, Any]) -> int | None:
    return _int_or_none(
        _first_non_empty(
            row,
            "requestId",
            "request_id",
            "purchaseRequestId",
            "purchase_request_id",
            "approvalRequestId",
            "approval_request_id",
        )
    )


def _fallback_requested_split_groups(
    task: dict[str, Any],
    requested_groups: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    source_groups = requested_groups or _list_dicts(task.get("splitGroups"))
    fallback_groups: list[dict[str, Any]] = []
    for group in source_groups:
        fallback_groups.append(
            {
                **group,
                "details": _group_details(group, task),
            }
        )
    return fallback_groups


def _matching_fallback_group(
    row: dict[str, Any],
    fallback_groups: list[dict[str, Any]],
    index: int,
) -> dict[str, Any]:
    row_group_key = _str_or_none(_first_non_empty(row, "groupKey", "group_key"))
    row_category = _str_or_none(_first_non_empty(row, "categoryName", "category_name"))
    row_biz_type = _str_or_none(_first_non_empty(row, "bizType", "biz_type"))
    row_mold_no = _str_or_none(_first_non_empty(row, "moldNo", "mold_no"))
    for group in fallback_groups:
        group_key = _str_or_none(_first_non_empty(group, "groupKey", "group_key"))
        if row_group_key and group_key == row_group_key:
            return group
    for group in fallback_groups:
        group_category = _str_or_none(_first_non_empty(group, "categoryName", "category_name"))
        group_biz_type = _str_or_none(_first_non_empty(group, "bizType", "biz_type"))
        group_mold_no = _str_or_none(_first_non_empty(group, "moldNo", "mold_no"))
        if row_category and group_category == row_category:
            return group
        if row_biz_type and group_biz_type == row_biz_type:
            return group
        if row_mold_no and group_mold_no == row_mold_no:
            return group
    return fallback_groups[index - 1] if index - 1 < len(fallback_groups) else {}


def _matching_decision_rows_for_task(
    decision_rows: list[dict[str, Any]],
    task: dict[str, Any],
) -> list[dict[str, Any]]:
    request_no = _str_or_none(_first_non_empty(task, "requestNo", "orderNo"))
    mold_nos = _task_mold_nos(task)
    matched = [
        row
        for row in decision_rows
        if _decision_row_matches_task(row, request_no=request_no, mold_nos=mold_nos)
    ]
    matched.sort(
        key=lambda row: (
            _decision_row_request_id(row) or 0,
            _int_or_none(_first_non_empty(row, "groupId", "group_id", "id")) or 0,
        )
    )
    return matched


def _decision_row_matches_task(
    row: dict[str, Any],
    *,
    request_no: str | None,
    mold_nos: set[str],
) -> bool:
    row_request_no = _str_or_none(_first_non_empty(row, "requestNo", "request_no"))
    if request_no and row_request_no == request_no:
        return True
    row_mold_no = _str_or_none(_first_non_empty(row, "moldNo", "mold_no"))
    return bool(row_mold_no and row_mold_no in mold_nos)


def _task_mold_nos(task: dict[str, Any]) -> set[str]:
    mold_nos: set[str] = set()
    for source in [
        task,
        _dict(task.get("payload")),
        _dict(task.get("erpPayload")),
        _dict(task.get("approvalResult")),
    ]:
        mold_no = _str_or_none(_first_non_empty(source, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
    for detail in _list_dicts(task.get("details")):
        mold_no = _str_or_none(_first_non_empty(detail, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
    for group in _list_dicts(task.get("splitGroups")):
        mold_no = _str_or_none(_first_non_empty(group, "moldNo", "mold_no", "moldCode"))
        if mold_no:
            mold_nos.add(mold_no)
        for detail in _list_dicts(group.get("details")):
            detail_mold_no = _str_or_none(
                _first_non_empty(detail, "moldNo", "mold_no", "moldCode")
            )
            if detail_mold_no:
                mold_nos.add(detail_mold_no)
    return mold_nos


def _existing_erp_group_from_decision(
    *,
    row: dict[str, Any],
    detail_payload: dict[str, Any],
    requested_group: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    sources = [detail_payload, row, requested_group]
    group_id = _int_or_none(_first_non_empty_from_sources(sources, "groupId", "group_id", "id"))
    group_no = _str_or_none(_first_non_empty_from_sources(sources, "groupNo", "group_no"))
    group_key = (
        _str_or_none(
            _first_non_empty_from_sources(
                sources,
                "groupKey",
                "group_key",
                "erpGroupKey",
                "erp_group_key",
            )
        )
        or _str_or_none(requested_group.get("groupKey"))
        or f"erp-existing:{group_id or group_no or index}"
    )
    details = (
        _first_list_dicts(detail_payload, "details", "detailRows", "detail_rows", "rows", "items")
        or _first_list_dicts(row, "details", "detailRows", "detail_rows", "rows", "items")
        or _list_dicts(requested_group.get("details"))
    )
    detail_ids = [
        detail_id
        for detail in details
        if (
            detail_id := _int_or_none(
                _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
            )
        )
        is not None
    ]
    return _clean_none(
        {
            "groupKey": group_key,
            "groupId": group_id,
            "groupNo": group_no,
            "categoryName": _str_or_none(
                _first_non_empty_from_sources(
                    sources,
                    "categoryName",
                    "category_name",
                    "ruleCategory",
                    "rule_category",
                )
            ),
            "bizType": _str_or_none(
                _first_non_empty_from_sources(sources, "bizType", "biz_type", "materialCategory")
            ),
            "moldNo": _str_or_none(_first_non_empty_from_sources(sources, "moldNo", "mold_no")),
            "receiveSiteId": _int_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteId", "receive_site_id")
            ),
            "receiveSiteName": _str_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteName", "receive_site_name")
            ),
            "receiveSiteType": _str_or_none(
                _first_non_empty_from_sources(sources, "receiveSiteType", "receive_site_type")
            ),
            "receiveAddressSnapshot": _str_or_none(
                _first_non_empty_from_sources(
                    sources,
                    "receiveAddressSnapshot",
                    "receive_address_snapshot",
                )
            ),
            "groupStatus": _str_or_none(
                _first_non_empty_from_sources(sources, "groupStatus", "group_status")
            ),
            "splitStatus": _str_or_none(
                _first_non_empty_from_sources(sources, "splitStatus", "split_status")
            ),
            "orderId": _first_non_empty_from_sources(sources, "orderId", "order_id"),
            "orderNo": _str_or_none(_first_non_empty_from_sources(sources, "orderNo", "order_no")),
            "detailIds": detail_ids,
            "details": details,
        }
    )


def _erp_pending_details(split_detail: dict[str, Any]) -> list[dict[str, Any]]:
    direct_details = _list_dicts(split_detail.get("pendingDetails")) or _list_dicts(
        split_detail.get("details")
    )
    if direct_details:
        return direct_details
    grouped_details: list[dict[str, Any]] = []
    for group in _list_dicts(split_detail.get("groups")):
        grouped_details.extend(
            _first_list_dicts(group, "pendingDetails", "details", "detailList", "rows")
        )
    return grouped_details


def _erp_detail_group_key_map(erp_groups: list[dict[str, Any]]) -> dict[int, str]:
    detail_group_key: dict[int, str] = {}
    for group in erp_groups:
        group_key = _str_or_none(group.get("groupKey"))
        if not group_key:
            continue
        for value in _erp_group_detail_ids(group):
            detail_id = _int_or_none(value)
            if detail_id is not None:
                detail_group_key[detail_id] = group_key
    return detail_group_key


def _erp_group_detail_ids(group: dict[str, Any]) -> list[Any]:
    direct_ids = (
        _list_values(group.get("detailIds"))
        or _list_values(group.get("requestDetailIds"))
        or _list_values(group.get("detail_ids"))
        or _list_values(group.get("request_detail_ids"))
    )
    if direct_ids:
        return direct_ids
    ids: list[Any] = []
    for detail in _first_list_dicts(group, "pendingDetails", "details", "detailList", "rows"):
        detail_id = _first_non_empty(
            detail,
            "requestDetailId",
            "detailId",
            "request_detail_id",
            "id",
        )
        if detail_id not in (None, ""):
            ids.append(detail_id)
    return ids


def _erp_detail_payload(detail: dict[str, Any], assignment: dict[str, Any]) -> dict[str, Any]:
    return {
        **detail,
        "requestDetailId": _int_or_none(
            _first_non_empty(detail, "requestDetailId", "detailId", "request_detail_id", "id")
        ),
        "materialNo": _first_non_empty(detail, "materialNo", "material_no"),
        "materialName": _first_non_empty(detail, "materialName", "material_name", "name"),
        "specification": _first_non_empty(detail, "specification", "spec"),
        "quantity": _first_non_empty(
            detail,
            "quantity",
            "remainingQuantity",
            "remaining_quantity",
            "groupQuantity",
            "group_quantity",
        ),
        "receiveSiteId": _int_or_none(assignment.get("receiveSiteId")),
        "receiveSiteName": _str_or_none(assignment.get("receiveSiteName")),
        "receiveSiteType": _str_or_none(assignment.get("receiveSiteType")),
        "receiveAddressSnapshot": _str_or_none(assignment.get("receiveAddressSnapshot")),
    }


def _selected_suppliers(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for group in groups:
        for supplier in _list_dicts(group.get("suppliers")):
            key = str(
                _first_non_empty(
                    supplier,
                    "supplierCode",
                    "externalSupplierId",
                    "supplierId",
                    "partnerId",
                    "supplierName",
                )
            )
            if key and key not in seen:
                seen.add(key)
                selected.append(supplier)
    return selected


def _publish_suppliers_for_group(group: dict[str, Any], task: dict[str, Any]) -> list[dict[str, Any]]:
    preview = _dict(group.get("erpRoutePreview"))
    return (
        _list_dicts(task.get("candidateSuppliers"))
        or _first_list_dicts(preview, "suppliers", "candidateSuppliers", "supplierOptions")
        or _list_dicts(group.get("suppliers"))
    )


def _supplier_ids_from_group(group: dict[str, Any]) -> list[int]:
    supplier_ids: list[int] = []
    seen: set[int] = set()
    for supplier in _list_dicts(group.get("suppliers")):
        supplier_id = _int_or_none(
            _first_non_empty(
                supplier,
                "supplierId",
                "externalSupplierId",
                "partnerId",
                "id",
            )
        )
        if supplier_id is None or supplier_id in seen:
            continue
        seen.add(supplier_id)
        supplier_ids.append(supplier_id)
    return supplier_ids


def _normalize_route_preview(
    preview: dict[str, Any],
    *,
    group_id: int,
    group_no: str | None,
) -> dict[str, Any]:
    decision_payload = _dict(_first_non_empty(preview, "decisionPayload", "decision_payload"))
    return {
        **preview,
        "groupId": _first_non_empty(preview, "groupId", "group_id") or group_id,
        "groupNo": _str_or_none(_first_non_empty(preview, "groupNo", "group_no")) or group_no,
        "routeStatus": _str_or_none(_first_non_empty(preview, "routeStatus", "route_status")),
        "priceStatus": _str_or_none(_first_non_empty(preview, "priceStatus", "price_status")),
        "routeReason": _str_or_none(_first_non_empty(preview, "routeReason", "route_reason")),
        "recommendedSupplierId": _first_non_empty(
            preview,
            "recommendedSupplierId",
            "recommended_supplier_id",
        ),
        "recommendedSupplierName": _str_or_none(
            _first_non_empty(preview, "recommendedSupplierName", "recommended_supplier_name")
        ),
        "suggestedPrice": _first_non_empty(preview, "suggestedPrice", "suggested_price"),
        "finalConfirmedPrice": _first_non_empty(
            preview,
            "finalConfirmedPrice",
            "final_confirmed_price",
        ),
        "deliveryDate": _first_non_empty(preview, "deliveryDate", "delivery_date"),
        "pricingMode": _str_or_none(_first_non_empty(preview, "pricingMode", "pricing_mode")),
        "shouldDispatchQuote": bool(
            _first_non_empty(preview, "shouldDispatchQuote", "should_dispatch_quote")
        ),
        "decisionPayload": decision_payload or None,
    }


def _already_ordered_route_preview(
    group: dict[str, Any],
    *,
    group_id: int,
    group_no: str | None,
) -> dict[str, Any]:
    order_no = _str_or_none(_first_non_empty(group, "orderNo", "order_no"))
    return {
        "groupId": group_id,
        "groupNo": group_no,
        "routeStatus": "already_ordered",
        "priceStatus": "priced",
        "routeReason": (
            f"ERP 拆单组已生成采购订单 {order_no}，跳过重复询价/派单。"
            if order_no
            else "ERP 拆单组已生成采购订单，跳过重复询价/派单。"
        ),
        "shouldDispatchQuote": False,
    }


def _group_already_ordered(group: dict[str, Any]) -> bool:
    group_status = _str_or_none(_first_non_empty(group, "groupStatus", "group_status"))
    order_no = _str_or_none(_first_non_empty(group, "orderNo", "order_no"))
    order_id = _first_non_empty(group, "orderId", "order_id")
    return group_status == "ordered" or bool(order_no or order_id)


def _group_should_publish_quote(group: dict[str, Any]) -> bool:
    if _group_already_ordered(group):
        return False
    preview = _dict(group.get("erpRoutePreview"))
    if not preview:
        return True
    route_status = _str_or_none(_first_non_empty(preview, "routeStatus", "route_status"))
    if route_status in {"blocked", "already_ordered"}:
        return False
    return _first_non_empty(preview, "shouldDispatchQuote", "should_dispatch_quote") is not False


def _group_should_award_priced(group: dict[str, Any]) -> bool:
    if _group_already_ordered(group):
        return False
    preview = _dict(group.get("erpRoutePreview"))
    if not preview:
        return False
    route_status = _str_or_none(_first_non_empty(preview, "routeStatus", "route_status"))
    price_status = _str_or_none(_first_non_empty(preview, "priceStatus", "price_status"))
    return (
        route_status == "direct_award"
        and price_status == "priced"
        and _first_non_empty(preview, "shouldDispatchQuote", "should_dispatch_quote") is False
    )


def _supplier_from_priced_route(
    group: dict[str, Any],
    preview: dict[str, Any],
    *,
    fallback_index: int,
) -> dict[str, Any]:
    decision_payload = _dict(preview.get("decisionPayload"))
    supplier_id = _int_or_none(
        _first_non_empty(decision_payload, "supplierId", "supplier_id")
        or _first_non_empty(preview, "recommendedSupplierId", "recommended_supplier_id")
    )
    supplier_name = _str_or_none(
        _first_non_empty(decision_payload, "supplierName", "supplier_name")
        or _first_non_empty(preview, "recommendedSupplierName", "recommended_supplier_name")
    )
    matched: dict[str, Any] = {}
    for supplier in _list_dicts(group.get("suppliers")):
        current_id = _int_or_none(
            _first_non_empty(
                supplier,
                "supplierId",
                "externalSupplierId",
                "partnerId",
                "id",
            )
        )
        current_name = _str_or_none(
            _first_non_empty(supplier, "supplierName", "supplier_name", "name")
        )
        if (supplier_id is not None and current_id == supplier_id) or (
            supplier_name and current_name == supplier_name
        ):
            matched = supplier
            break

    supplier = dict(matched)
    if supplier_id is not None:
        supplier["supplierId"] = supplier.get("supplierId") or supplier_id
        supplier["externalSupplierId"] = supplier.get("externalSupplierId") or supplier_id
        supplier["partnerId"] = supplier.get("partnerId") or supplier_id
    if supplier_name:
        supplier["supplierName"] = supplier_name
    if not supplier.get("supplierCode"):
        supplier["supplierCode"] = (
            f"ERP-PARTNER-{supplier_id}" if supplier_id is not None else f"ERP-SUPPLIER-{fallback_index}"
        )
    supplier["priorityIndex"] = _positive_int(supplier.get("priorityIndex") or supplier.get("rank"), 1)
    supplier["rank"] = supplier["priorityIndex"]
    return supplier


def _priced_group_award_payload(
    *,
    task: dict[str, Any],
    group: dict[str, Any],
    preview: dict[str, Any],
    supplier: dict[str, Any],
    actor_user_id: str,
) -> dict[str, Any]:
    decision_payload = _dict(preview.get("decisionPayload"))
    group_id = _int_or_none(
        _first_non_empty(preview, "groupId", "group_id")
        or _first_non_empty(group, "erpSplitGroupId", "erpGroupId")
    )
    if group_id is None:
        raise ValueError("ERP 已有价分组缺少 groupId，不能下单。")
    group_no = _str_or_none(
        _first_non_empty(preview, "groupNo", "group_no")
        or _first_non_empty(group, "erpSplitGroupNo", "groupNo", "groupName")
    )
    supplier_id = _int_or_none(
        _first_non_empty(decision_payload, "supplierId", "supplier_id")
        or _first_non_empty(supplier, "supplierId", "externalSupplierId", "partnerId", "id")
    )
    if supplier_id is None:
        raise ValueError(f"分组 {group_no or group_id} 缺少 ERP 供应商 ID，不能下单。")
    supplier_name = _str_or_none(
        _first_non_empty(decision_payload, "supplierName", "supplier_name")
        or _first_non_empty(supplier, "supplierName", "supplier_name", "name")
    )
    delivery_date = (
        _first_non_empty(decision_payload, "deliveryDate", "delivery_date")
        or _first_non_empty(preview, "deliveryDate", "delivery_date")
    )
    if delivery_date in (None, ""):
        raise ValueError(f"分组 {group_no or group_id} 缺少 ERP 推荐交期，不能下单。")
    pricing_mode = _str_or_none(
        _first_non_empty(decision_payload, "pricingMode", "pricing_mode")
        or _first_non_empty(preview, "pricingMode", "pricing_mode")
    ) or "system_price"
    final_price = (
        _first_non_empty(decision_payload, "finalConfirmedPrice", "final_confirmed_price")
        or _first_non_empty(preview, "finalConfirmedPrice", "final_confirmed_price")
    )
    if final_price in (None, ""):
        raise ValueError(f"分组 {group_no or group_id} 缺少 ERP 确认价格，不能下单。")
    suggested_price = (
        _first_non_empty(decision_payload, "suggestedPrice", "suggested_price")
        or _first_non_empty(preview, "suggestedPrice", "suggested_price")
        or final_price
    )
    supplier_code = _str_or_none(_first_non_empty(supplier, "supplierCode", "supplier_code"))
    selected_supplier = {
        **supplier,
        "supplierId": supplier_id,
        "externalSupplierId": supplier_id,
        "partnerId": supplier_id,
        "supplierCode": supplier_code,
        "supplierName": supplier_name,
        "priorityIndex": 1,
        "rank": 1,
    }
    return _clean_none(
        {
            "requestKey": task.get("requestKey"),
            "sourceType": "split_group",
            "sourceId": group_id,
            "sourceNo": group_no,
            "groupId": group_id,
            "splitGroupId": group_id,
            "groupNo": group_no,
            "requestNo": task.get("requestNo"),
            "orderNo": task.get("orderNo"),
            "supplierId": supplier_id,
            "partnerId": supplier_id,
            "supplierCode": supplier_code,
            "supplierName": supplier_name,
            "suppliers": [selected_supplier],
            "selectedSuppliers": [selected_supplier],
            "deliveryDate": delivery_date,
            "pricingMode": pricing_mode,
            "suggestedPrice": suggested_price,
            "finalConfirmedPrice": final_price,
            "totalPrice": final_price,
            "pricingRemark": _str_or_none(
                _first_non_empty(decision_payload, "pricingRemark", "pricing_remark")
                or _first_non_empty(preview, "pricingRemark", "pricing_remark")
            )
            or "Agent 按 ERP 路由预览识别到拆单组已有完整价格，自动确认下单并转供应商接单。",
            "createOrder": True,
            "actorUserId": actor_user_id,
            "skillName": "award_supplier_acceptance",
        }
    )


def _priced_group_local_order_payload(
    *,
    task: dict[str, Any],
    group: dict[str, Any],
    preview: dict[str, Any],
    supplier: dict[str, Any],
    award_payload: dict[str, Any],
    erp_award: dict[str, Any],
    publish_payload: dict[str, Any],
    erp_split: dict[str, Any],
    buyer_user_id: str,
) -> dict[str, Any]:
    group_id = _int_or_none(award_payload.get("groupId"))
    group_no = _str_or_none(award_payload.get("groupNo"))
    category_name = _str_or_none(
        _first_non_empty(group, "categoryName", "category_name", "ruleCategory", "rule_category")
    )
    biz_type = _str_or_none(
        _first_non_empty(group, "bizType", "biz_type", "materialCategory", "material_category")
    )
    erp_order = _first_erp_award_order(erp_award)
    erp_order_id = _first_non_empty(erp_order, "orderId", "order_id", "id") or erp_award.get("orderId")
    erp_order_no = _str_or_none(
        _first_non_empty(erp_order, "orderNo", "order_no")
        or _first_non_empty(erp_award, "orderNo", "order_no")
    )
    fallback_order_no = (
        f"{task.get('orderNo')}-{group_no}"
        if group_no
        else f"{task.get('orderNo')}-{group_id}"
        if group_id is not None
        else task.get("orderNo")
    )
    return {
        "requestKey": f"{task.get('requestKey')}:erp-award:{group_id or group_no or uuid4()}",
        "orderType": "purchase",
        "externalOrderId": _str_or_none(erp_order_id) or _str_or_none(group_id) or task.get("externalOrderId"),
        "externalOrderNo": group_no or task.get("orderNo"),
        "orderNo": erp_order_no or fallback_order_no,
        "requestNo": task.get("requestNo"),
        "priceStatus": "priced",
        "categoryName": category_name,
        "bizType": biz_type,
        "buyerUserId": buyer_user_id,
        "replyTimeoutMinutes": _positive_int(
            group.get("replyTimeoutMinutes") or publish_payload.get("replyTimeoutMinutes"),
            _positive_int(task.get("replyTimeoutMinutes"), PRICED_REPLY_TIMEOUT_MINUTES),
        ),
        "details": _group_details(group, task),
        "suppliers": [{**supplier, "priorityIndex": 1, "rank": 1}],
        "payload": {
            "buyerTaskId": task.get("id"),
            "actorUserId": award_payload.get("actorUserId"),
            "groupKey": group.get("groupKey"),
            "groupName": group.get("groupName"),
            "categoryName": category_name,
            "bizType": biz_type,
            "erpSplitGroupId": group_id,
            "erpSplitGroupNo": group_no,
            "requiresPrice": False,
            "routePreview": preview,
            "erpAward": erp_award,
        },
        "erpPayload": {
            "buyerTask": task,
            "publishPayload": publish_payload,
            "group": group,
            "erpSplit": erp_split.get("summary"),
            "routePreview": preview,
            "awardPayload": award_payload,
            "erpAward": erp_award,
        },
    }


def _award_idempotency_key(task: dict[str, Any], award_payload: dict[str, Any]) -> str:
    return (
        f"{task.get('requestKey')}:award:"
        f"{award_payload.get('groupId')}:{award_payload.get('supplierId')}"
    )


def _first_erp_award_order(erp_award: dict[str, Any]) -> dict[str, Any]:
    sources = [
        erp_award,
        _dict(erp_award.get("order")),
        _dict(erp_award.get("orderResult")),
        _dict(erp_award.get("order_result")),
    ]
    for source in sources:
        orders = (
            _list_dicts(source.get("orders"))
            or _list_dicts(source.get("orderList"))
            or _list_dicts(source.get("order_list"))
        )
        if orders:
            return orders[0]
    return {}


def _clean_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}


def _receive_site_from_group(group: dict[str, Any]) -> dict[str, Any] | None:
    receive_site_id = _int_or_none(_first_non_empty(group, "receiveSiteId", "receive_site_id"))
    receive_site_name = _str_or_none(
        _first_non_empty(group, "receiveSiteName", "receive_site_name")
    )
    receive_site_type = _str_or_none(
        _first_non_empty(group, "receiveSiteType", "receive_site_type")
    )
    receive_address = (
        _str_or_none(_first_non_empty(group, "receiveAddressSnapshot", "receive_address_snapshot"))
        or receive_site_name
    )
    if receive_site_id is None and receive_site_name:
        fallback = _fixed_receive_site(receive_site_name)
        receive_site_id = fallback.get("receiveSiteId")
        receive_site_type = receive_site_type or fallback.get("receiveSiteType")
        receive_address = receive_address or fallback.get("receiveAddressSnapshot")
    if receive_site_id is None or not receive_site_name:
        return None
    return {
        "receiveSiteId": receive_site_id,
        "receiveSiteName": receive_site_name,
        "receiveSiteType": receive_site_type or "factory",
        "receiveAddressSnapshot": receive_address or receive_site_name,
    }


def _fixed_receive_site(receive_site_name: str) -> dict[str, Any]:
    normalized = receive_site_name.strip()
    if "江苏" in normalized:
        return {
            "receiveSiteId": 2,
            "receiveSiteType": "factory",
            "receiveAddressSnapshot": normalized,
        }
    return {
        "receiveSiteId": 1,
        "receiveSiteType": "factory",
        "receiveAddressSnapshot": normalized,
    }


def _split_result_groups(split_result: dict[str, Any]) -> list[dict[str, Any]]:
    return _list_dicts(split_result.get("groups"))


def _erp_split_summary(
    *,
    request_id: int,
    assignments: list[dict[str, Any]],
    split_result: dict[str, Any],
) -> dict[str, Any]:
    result_groups = _split_result_groups(split_result)
    return {
        "requestId": request_id,
        "assignmentCount": len(assignments),
        "groupCount": _int_or_none(_first_non_empty(split_result, "groupCount", "group_count"))
        or len(result_groups),
        "groups": [
            {
                "groupId": _first_non_empty(group, "groupId", "group_id"),
                "groupNo": _first_non_empty(group, "groupNo", "group_no"),
            }
            for group in result_groups
        ],
    }


def _find_task(state: dict[str, Any], task_id: str) -> dict[str, Any] | None:
    tasks = state.get("buyer_procurement_tasks")
    if not isinstance(tasks, list):
        return None
    for item in tasks:
        if isinstance(item, dict) and str(item.get("id")) == task_id:
            return dict(item)
    return None


def _find_task_by_request_key(state: dict[str, Any], request_key: str) -> dict[str, Any] | None:
    if not request_key:
        return None
    tasks = state.get("buyer_procurement_tasks")
    if not isinstance(tasks, list):
        return None
    for item in tasks:
        if isinstance(item, dict) and str(item.get("requestKey")) == request_key:
            return dict(item)
    return None


def _find_task_history_by_request_key(state: dict[str, Any], request_key: str) -> dict[str, Any] | None:
    if not request_key:
        return None
    tasks = state.get("buyer_procurement_task_history")
    if not isinstance(tasks, list):
        return None
    for item in tasks:
        if isinstance(item, dict) and str(item.get("requestKey")) == request_key:
            return dict(item)
    return None


def _is_open_resident_task(task: dict[str, Any]) -> bool:
    if str(task.get("status")) != "pending_split":
        return False
    return bool(
        _str_or_none(
            _first_non_empty(
                task,
                "requestNo",
                "orderNo",
                "externalRequestId",
                "externalOrderId",
                "requestKey",
            )
        )
    )


def _upsert_task_history(history_value: Any, task: dict[str, Any]) -> list[dict[str, Any]]:
    history = [
        item
        for item in _list_dicts(history_value)
        if item.get("id") and str(item.get("id")) != str(task.get("id"))
    ]
    history.insert(
        0,
        {
            "id": str(task.get("id")),
            "requestKey": _str_or_none(task.get("requestKey")),
            "requestNo": _str_or_none(task.get("requestNo")),
            "orderNo": _str_or_none(task.get("orderNo")),
            "status": _str_or_none(task.get("status")) or "pending_split",
            "createdAt": _str_or_none(task.get("createdAt")),
            "updatedAt": _str_or_none(task.get("updatedAt")),
            "publishedAt": _str_or_none(task.get("publishedAt")),
            "publishResult": task.get("publishResult") if isinstance(task.get("publishResult"), dict) else None,
        },
    )
    return history[:120]


def _normalize_split_groups(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            **group,
            "groupKey": str(
                _first_non_empty(
                    group,
                    "groupKey",
                    "group_key",
                    "erpGroupKey",
                    "erpSplitGroupId",
                    "erpGroupId",
                    "groupNo",
                    "id",
                )
                or f"group-{index}"
            ),
            "groupName": str(
                _first_non_empty(
                    group,
                    "groupName",
                    "name",
                    "categoryName",
                    "category_name",
                    "bizType",
                    "biz_type",
                )
                or f"拆单分组 {index}"
            ),
        }
        for index, group in enumerate(groups, start=1)
    ]


def _task_message(task: dict[str, Any]) -> str:
    details = _list_dicts(task.get("details"))
    suppliers = _list_dicts(task.get("candidateSuppliers"))
    order_no = task.get("orderNo") or "当前采购任务"
    return (
        f"采购主管审批后的任务已到达：{order_no}，共 {len(details)} 条明细。"
        f"候选供应商 {len(suppliers)} 家，拆单生成后将按 ERP 路由判断有价/无价。"
        "请在下方任务卡确认固定拆单分组和各组收货地区。"
    )


def _positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed > 0 else default


def _int_or_none(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _str_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _list_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _list_values(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _first_list_dicts(source: dict[str, Any], *keys: str) -> list[dict[str, Any]]:
    for key in keys:
        rows = _list_dicts(source.get(key))
        if rows:
            return rows
    return []


def _suppliers_from_split_groups(source: dict[str, Any]) -> list[dict[str, Any]]:
    suppliers: list[dict[str, Any]] = []
    seen: set[str] = set()
    for group in _first_list_dicts(source, "splitGroups", "groups", "split_groups", "dispatchGroups"):
        for supplier in _list_dicts(group.get("suppliers")):
            key = str(
                _first_non_empty(
                    supplier,
                    "supplierCode",
                    "externalSupplierId",
                    "supplierId",
                    "supplierName",
                )
            )
            if key and key not in seen:
                seen.add(key)
                suppliers.append(supplier)
    return suppliers


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _first_non_empty_from_sources(sources: list[dict[str, Any]], *keys: str) -> Any:
    for source in sources:
        value = _first_non_empty(source, *keys)
        if value not in (None, "", [], {}):
            return value
    return None


def _dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}
