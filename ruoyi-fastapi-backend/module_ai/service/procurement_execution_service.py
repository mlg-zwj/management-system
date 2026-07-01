from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_drawing_snapshot_service import PurchaseDrawingSnapshotService
from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService


class ProcurementExecutionService:
    """ERP-authoritative procurement execution read model for Agent pages."""

    STAGES = {"split", "inquiry", "award", "order", "followup", "exception", "all"}
    SUPPLIER_ROLE_KEYS = {"supplier", "supplier_user", "entrust_supplier_user"}

    @classmethod
    async def summary_services(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        counts: dict[str, int] = {stage: 0 for stage in ["split", "inquiry", "award", "order", "followup", "exception"]}
        for stage in counts:
            counts[stage] = int(
                await db.scalar(
                    text(cls._items_sql(count_only=True)),
                    cls._params(page_num=1, page_size=1, stage=stage),
                )
                or 0
            )
        items_payload = await cls.list_items_services(
            db,
            current_user,
            stage="all",
            page_num=1,
            page_size=3,
        )
        return {
            "generatedAt": cls._iso(datetime.now()),
            "counts": counts,
            "pendingCount": sum(counts.values()),
            "items": items_payload["items"],
        }

    @classmethod
    async def list_items_services(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
        *,
        stage: str = "all",
        keyword: str | None = None,
        page_num: int = 1,
        page_size: int = 20,
        updated_after: datetime | None = None,
    ) -> dict[str, Any]:
        del current_user
        normalized_stage = cls._stage(stage)
        params = cls._params(
            page_num=page_num,
            page_size=page_size,
            stage=normalized_stage,
            keyword=keyword,
            updated_after=updated_after,
        )
        total = await db.scalar(text(cls._items_sql(count_only=True)), params)
        rows = await db.execute(text(cls._items_sql(count_only=False)), params)
        items = [cls._normalize_item(row) for row in rows.mappings().all()]
        items = await cls._enrich_split_workbench_items(db, items)
        return {
            "generatedAt": cls._iso(datetime.now()),
            "pageNum": max(1, int(page_num or 1)),
            "pageSize": cls._page_size(page_size),
            "total": int(total or 0),
            "items": items,
        }

    @classmethod
    async def get_item_detail_services(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
        *,
        item_key: str,
    ) -> dict[str, Any]:
        del current_user
        kind, raw_id = cls._parse_item_key(item_key)
        item = await cls._item_by_key(db, kind, raw_id)
        if item is None:
            return {"itemKey": item_key, "found": False}
        detail: dict[str, Any] = {"found": True, "item": item}
        if kind == "request":
            detail["requestDetails"] = await cls._rows(db, cls.REQUEST_DETAILS_SQL, {"request_id": raw_id}, enrich_drawings=True)
            detail["splitGroups"] = await cls._rows(db, cls.REQUEST_GROUPS_SQL, {"request_id": raw_id})
            if not detail["splitGroups"]:
                workbench_detail = await cls._split_workbench_detail(db, raw_id)
                if workbench_detail:
                    detail["splitWorkbench"] = workbench_detail
                    detail["requestDetails"] = workbench_detail.get("pendingDetails") or detail["requestDetails"]
                    detail["splitGroups"] = cls._workbench_split_groups_with_details(workbench_detail)
        elif kind in {"group", "dispatch"}:
            group_id = item.get("groupId") or item.get("sourceId") or raw_id
            detail["groupDetails"] = await cls._rows(db, cls.GROUP_DETAILS_SQL, {"group_id": group_id}, enrich_drawings=True)
            detail["candidateSuppliers"] = await cls._rows(db, cls.GROUP_CANDIDATES_SQL, {"group_id": group_id})
            detail["dispatches"] = await cls._rows(db, cls.GROUP_DISPATCHES_SQL, {"group_id": group_id})
            detail["messages"] = await cls._rows(db, cls.GROUP_MESSAGES_SQL, {"group_id": group_id})
        elif kind == "order":
            detail["orderDetails"] = await cls._rows(db, cls.ORDER_DETAILS_SQL, {"order_id": raw_id}, enrich_drawings=True)
            detail["deliveries"] = await cls._rows(db, cls.ORDER_DELIVERIES_SQL, {"order_id": raw_id})
            detail["inbounds"] = await cls._rows(db, cls.ORDER_INBOUNDS_SQL, {"order_id": raw_id})
        elif kind == "delivery":
            detail["deliveryDetails"] = await cls._rows(db, cls.DELIVERY_DETAILS_SQL, {"delivery_id": raw_id}, enrich_drawings=True)
            detail["arrivalConfirms"] = await cls._rows(db, cls.DELIVERY_ARRIVALS_SQL, {"delivery_id": raw_id})
        return cls._normalize(detail)

    @classmethod
    async def list_supplier_orders_services(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
        *,
        stage: str = "all",
        keyword: str | None = None,
        page_num: int = 1,
        page_size: int = 20,
        updated_after: datetime | None = None,
    ) -> dict[str, Any]:
        partner_id = cls._partner_id(current_user)
        if partner_id is None:
            return {
                "generatedAt": cls._iso(datetime.now()),
                "pageNum": max(1, int(page_num or 1)),
                "pageSize": cls._page_size(page_size),
                "total": 0,
                "items": [],
            }
        params = cls._params(
            page_num=page_num,
            page_size=page_size,
            stage=cls._stage(stage),
            keyword=keyword,
            updated_after=updated_after,
        )
        params["partner_id"] = partner_id
        total = await db.scalar(text(cls._supplier_items_sql(count_only=True)), params)
        rows = await db.execute(text(cls._supplier_items_sql(count_only=False)), params)
        return {
            "generatedAt": cls._iso(datetime.now()),
            "pageNum": max(1, int(page_num or 1)),
            "pageSize": cls._page_size(page_size),
            "total": int(total or 0),
            "items": [cls._normalize_item(row) for row in rows.mappings().all()],
        }

    @classmethod
    async def get_supplier_order_detail_services(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
        *,
        item_key: str,
    ) -> dict[str, Any]:
        partner_id = cls._partner_id(current_user)
        if partner_id is None:
            return {"itemKey": item_key, "found": False}
        kind, raw_id = cls._parse_item_key(item_key)
        item = await cls._supplier_item_by_key(db, kind, raw_id, partner_id)
        if item is None:
            return {"itemKey": item_key, "found": False}
        if kind == "dispatch":
            group_id = item.get("groupId")
            detail: dict[str, Any] = {"found": True, "item": item}
            if group_id:
                detail["groupDetails"] = await cls._rows(db, cls.GROUP_DETAILS_SQL, {"group_id": group_id}, enrich_drawings=True)
                detail["candidateSuppliers"] = await cls._rows(db, cls.GROUP_CANDIDATES_SQL, {"group_id": group_id})
                detail["dispatches"] = await cls._rows(db, cls.GROUP_DISPATCHES_SQL, {"group_id": group_id})
                detail["messages"] = await cls._rows(db, cls.GROUP_MESSAGES_SQL, {"group_id": group_id})
            return cls._normalize(detail)
        detail = await cls.get_item_detail_services(db, current_user, item_key=item_key)
        detail["item"] = item
        return detail

    @classmethod
    def _items_sql(cls, *, count_only: bool) -> str:
        select_clause = "count(*)" if count_only else "*"
        page_clause = "" if count_only else "ORDER BY updated_at DESC NULLS LAST, item_key DESC LIMIT :limit OFFSET :offset"
        return f"""
WITH request_items AS (
  SELECT
    'request:' || pr.id::text AS item_key,
    'split' AS stage,
    '待拆单' AS stage_label,
    coalesce(pr.approval_status, pr.current_stage_code, pr.status::text) AS status,
    '待拆单' AS status_label,
    pr.id AS request_id,
    pr.request_no,
    NULL::bigint AS group_id,
    NULL::text AS group_no,
    NULL::bigint AS dispatch_id,
    NULL::bigint AS order_id,
    NULL::text AS order_no,
    NULL::bigint AS supplier_id,
    NULL::text AS supplier_name,
    max(prd.mold_no) AS mold_no,
    count(prd.id)::int AS item_count,
    jsonb_build_object(
      'orderedQuantity', coalesce(sum(prd.ordered_quantity), 0),
      'deliveryQuantity', 0,
      'arrivalConfirmedQuantity', 0,
      'inboundQuantity', 0
    ) AS progress,
    pr.expected_date AS deadline_at,
    coalesce(pr.updated_at, pr.created_at) AS updated_at,
    jsonb_build_array('confirm_split') AS actions,
    coalesce((
      SELECT jsonb_agg(to_jsonb(prd2) ORDER BY prd2.id)
      FROM purchase_request_detail prd2
      WHERE prd2.request_id = pr.id
    ), '[]'::jsonb) AS details,
    '[]'::jsonb AS split_groups,
    '[]'::jsonb AS candidate_suppliers,
    '[]'::jsonb AS dispatches,
    '[]'::jsonb AS messages,
    concat_ws(' ', pr.request_no, pr.title, max(prd.mold_no), string_agg(coalesce(prd.material_name, ''), ' ')) AS search_text
  FROM purchase_request pr
  JOIN purchase_request_detail prd ON prd.request_id = pr.id
  WHERE coalesce(pr.is_deleted, 0) = 0
    AND coalesce(pr.status, 0) IN (1, 2)
    AND NOT EXISTS (
      SELECT 1 FROM purchase_request_split_group g
      WHERE g.request_id = pr.id AND coalesce(g.is_deleted, 0) = 0
    )
  GROUP BY pr.id
),
group_items AS (
  SELECT
    'group:' || g.id::text AS item_key,
    CASE
      WHEN g.order_id IS NOT NULL OR g.order_no IS NOT NULL THEN 'order'
      WHEN coalesce(max(ppa.has_pending_price_approval), 0) > 0 THEN 'price_approval'
      WHEN coalesce(max(d.id), 0) > 0 THEN 'inquiry'
      WHEN g.decision_confirmed_at IS NOT NULL OR g.supplier_id IS NOT NULL THEN 'award'
      ELSE 'split'
    END AS stage,
    CASE
      WHEN g.order_id IS NOT NULL OR g.order_no IS NOT NULL THEN '已下单'
      WHEN coalesce(max(ppa.has_pending_price_approval), 0) > 0 THEN '价格审批'
      WHEN coalesce(max(d.id), 0) > 0
        AND coalesce(max(CASE WHEN lower(trim(coalesce(d.status, ''))) IN ('quote_replied', 'quote_submitted', 'submitted_to_erp', 'quote_submitted_to_erp') THEN 1 ELSE 0 END), 0) > 0
        THEN '已报价待提交价格审批'
      WHEN coalesce(max(d.id), 0) > 0 THEN '询价中'
      WHEN g.decision_confirmed_at IS NOT NULL OR g.supplier_id IS NOT NULL THEN '待下单'
      ELSE '待拆单'
    END AS stage_label,
    CASE
      WHEN coalesce(max(ppa.has_pending_price_approval), 0) > 0 THEN 'price_approval_pending'
      WHEN coalesce(max(d.id), 0) > 0
        AND coalesce(max(CASE WHEN lower(trim(coalesce(d.status, ''))) IN ('quote_replied', 'quote_submitted', 'submitted_to_erp', 'quote_submitted_to_erp') THEN 1 ELSE 0 END), 0) > 0
        THEN 'quote_replied'
      WHEN coalesce(max(d.id), 0) > 0 THEN 'quote_pending'
      WHEN g.decision_confirmed_at IS NOT NULL OR g.supplier_id IS NOT NULL THEN 'pending_order'
      WHEN lower(trim(coalesce(g.group_status, g.split_status, ''))) = 'pending_pricing_confirm' THEN 'requires_quote'
      ELSE coalesce(g.group_status, g.split_status, g.current_stage_code)
    END AS status,
    CASE
      WHEN coalesce(max(ppa.has_pending_price_approval), 0) > 0 THEN '待总经理审批'
      WHEN coalesce(max(d.id), 0) > 0
        AND coalesce(max(CASE WHEN lower(trim(coalesce(d.status, ''))) IN ('quote_replied', 'quote_submitted', 'submitted_to_erp', 'quote_submitted_to_erp') THEN 1 ELSE 0 END), 0) > 0
        THEN '已报价待提交价格审批'
      WHEN coalesce(max(d.id), 0) > 0 THEN '询价中'
      WHEN g.decision_confirmed_at IS NOT NULL OR g.supplier_id IS NOT NULL THEN '待下单'
      ELSE '待拆单'
    END AS status_label,
    g.request_id,
    g.request_no,
    g.id AS group_id,
    g.group_no,
    max(d.id) AS dispatch_id,
    g.order_id,
    g.order_no,
    coalesce(max(ppa.pending_supplier_id), g.supplier_id) AS supplier_id,
    coalesce(max(ppa.pending_supplier_name), g.supplier_name) AS supplier_name,
    g.mold_no,
    coalesce(g.detail_count, count(gd.id))::int AS item_count,
    jsonb_build_object(
      'orderedQuantity', coalesce(sum(gd.group_quantity), 0),
      'deliveryQuantity', 0,
      'arrivalConfirmedQuantity', 0,
      'inboundQuantity', 0
    ) AS progress,
    g.delivery_date AS deadline_at,
    coalesce(g.updated_at, g.created_at) AS updated_at,
    CASE
      WHEN coalesce(max(ppa.has_pending_price_approval), 0) > 0 THEN jsonb_build_array()
      WHEN coalesce(max(d.id), 0) > 0
        AND coalesce(max(CASE WHEN lower(trim(coalesce(d.status, ''))) IN ('quote_replied', 'quote_submitted', 'submitted_to_erp', 'quote_submitted_to_erp') THEN 1 ELSE 0 END), 0) > 0
        THEN jsonb_build_array('submit_price_approval')
      WHEN coalesce(max(d.id), 0) > 0 THEN jsonb_build_array('send_inquiry')
      WHEN g.decision_confirmed_at IS NOT NULL OR g.supplier_id IS NOT NULL THEN jsonb_build_array('create_order')
      ELSE jsonb_build_array('send_inquiry')
    END AS actions,
    coalesce((
      SELECT jsonb_agg(to_jsonb(gd2) || jsonb_build_object('remark', prd2.remark) ORDER BY gd2.sorted_no NULLS LAST, gd2.id)
      FROM purchase_request_split_group_detail gd2
      LEFT JOIN purchase_request_detail prd2 ON prd2.id = gd2.request_detail_id
      WHERE gd2.group_id = g.id
    ), '[]'::jsonb) AS details,
    '[]'::jsonb AS split_groups,
    coalesce((
      SELECT jsonb_agg(to_jsonb(c) ORDER BY c.rank_no NULLS LAST, c.id)
      FROM purchase_request_group_supplier_candidate c
      WHERE c.split_group_id = g.id
    ), '[]'::jsonb) AS candidate_suppliers,
    coalesce((
      SELECT jsonb_agg(to_jsonb(d2) ORDER BY d2.priority_index NULLS LAST, d2.id)
      FROM purchase_supplier_ai_dispatch d2
      WHERE d2.source_type = 'split_group' AND d2.source_id = g.id AND coalesce(d2.is_deleted, 0) = 0
    ), '[]'::jsonb) AS dispatches,
    coalesce((
      SELECT jsonb_agg(to_jsonb(msg) ORDER BY msg.sequence_no NULLS LAST, msg.id)
      FROM purchase_supplier_ai_message msg
      JOIN purchase_supplier_ai_dispatch d3 ON d3.id = msg.dispatch_id
      WHERE d3.source_type = 'split_group' AND d3.source_id = g.id AND coalesce(d3.is_deleted, 0) = 0
    ), '[]'::jsonb) AS messages,
    concat_ws(' ', g.request_no, g.group_no, coalesce(max(ppa.pending_supplier_name), g.supplier_name), g.mold_no, g.category_name, string_agg(coalesce(gd.material_name, ''), ' ')) AS search_text
  FROM purchase_request_split_group g
  JOIN purchase_request pr ON pr.id = g.request_id
  LEFT JOIN purchase_request_split_group_detail gd ON gd.group_id = g.id
  LEFT JOIN purchase_supplier_ai_dispatch d
    ON d.source_type = 'split_group' AND d.source_id = g.id AND coalesce(d.is_deleted, 0) = 0
  LEFT JOIN LATERAL (
    SELECT
      1 AS has_pending_price_approval,
      coalesce(hp.supplier_id, pa.supplier_id) AS pending_supplier_id,
      coalesce(hp.supplier_name, pa.supplier_name) AS pending_supplier_name
    FROM procure_hardware_price hp
    JOIN procure_price_approval pa ON pa.price_id = hp.id
    WHERE coalesce(hp.is_deleted, 0) = 0
      AND coalesce(pa.is_deleted, 0) = 0
      AND hp.source_type = 'split_group_quote'
      AND hp.source_ref LIKE ('split_group:' || g.id::text || ':%')
      AND hp.approval_status = 'pending'
      AND pa.price_type = 'hardware'
      AND pa.status = 'pending'
    GROUP BY coalesce(hp.supplier_id, pa.supplier_id), coalesce(hp.supplier_name, pa.supplier_name)
    ORDER BY max(pa.applied_at) DESC NULLS LAST, max(pa.id) DESC
    LIMIT 1
  ) ppa ON true
  WHERE coalesce(g.is_deleted, 0) = 0
    AND coalesce(pr.is_deleted, 0) = 0
    AND coalesce(pr.status, 0) IN (1, 2)
    AND g.order_id IS NULL
    AND g.order_no IS NULL
    AND lower(trim(coalesce(g.group_status, ''))) NOT IN ('cancelled', 'canceled', 'deleted', 'rejected')
  GROUP BY g.id
),
order_dispatches AS (
  SELECT source_id AS order_id, max(id) AS dispatch_id
  FROM purchase_supplier_ai_dispatch
  WHERE source_type = 'purchase_order' AND coalesce(is_deleted, 0) = 0
  GROUP BY source_id
),
order_detail_delivery_totals AS (
  SELECT
    dd.purchase_order_detail_id,
    sum(coalesce(dd.delivery_qty, 0)) AS delivery_qty,
    sum(coalesce(dd.arrival_confirmed_qty, 0)) AS arrival_confirmed_qty,
    sum(coalesce(dd.arrival_exception_qty, 0)) AS arrival_exception_qty,
    sum(coalesce(dd.received_qty, 0)) AS received_qty,
    sum(coalesce(dd.return_qty, 0)) AS return_qty
  FROM purchase_supplier_delivery_detail dd
  JOIN purchase_supplier_delivery dhead ON dhead.id = dd.delivery_id
  WHERE coalesce(dhead.is_deleted, 0) = 0
    AND lower(coalesce(dhead.status, '')) <> 'cancelled'
    AND lower(coalesce(dhead.arrival_status, '')) <> 'cancelled'
  GROUP BY dd.purchase_order_detail_id
),
order_items AS (
  SELECT
    'order:' || po.id::text AS item_key,
    CASE
      WHEN po.supplier_confirm_status = 1 THEN 'followup'
      ELSE 'order'
    END AS stage,
    CASE
      WHEN po.supplier_confirm_status = 1 THEN '跟单中'
      ELSE '已下单'
    END AS stage_label,
    po.status::text AS status,
    CASE
      WHEN po.supplier_confirm_status = 2 THEN '已拒单'
      WHEN coalesce(po.supplier_confirm_status, 0) = 0 THEN '待供应商接单'
      WHEN po.supplier_confirm_status = 1 THEN
        CASE po.status
          WHEN 2 THEN '部分入库'
          WHEN 3 THEN '已完成'
          ELSE '已接单'
        END
      ELSE '采购订单'
    END AS status_label,
    po.request_id,
    po.request_no,
    NULL::bigint AS group_id,
    NULL::text AS group_no,
    max(od.dispatch_id) AS dispatch_id,
    po.id AS order_id,
    po.order_no,
    po.partner_id AS supplier_id,
    po.partner_name AS supplier_name,
    po.mold_no,
    count(pod.id)::int AS item_count,
    jsonb_build_object(
      'orderedQuantity', coalesce(sum(pod.quantity), 0),
      'deliveryQuantity', coalesce(max(del.delivery_qty), 0),
      'arrivalConfirmedQuantity', coalesce(max(del.arrival_confirmed_qty), 0),
      'inboundQuantity', coalesce(max(inb.inbound_qty), 0)
    ) AS progress,
    po.expected_date AS deadline_at,
    coalesce(po.updated_at, po.created_at) AS updated_at,
    CASE
      WHEN po.supplier_confirm_status = 1 THEN jsonb_build_array('create_delivery')
      ELSE '[]'::jsonb
    END AS actions,
    coalesce((
      SELECT jsonb_agg(
        to_jsonb(pod2) || jsonb_build_object(
          'remark', prd2.remark,
          'deliveryQty', coalesce(detail_del.delivery_qty, 0),
          'deliveryQuantity', coalesce(detail_del.delivery_qty, 0),
          'deliveredQuantity', coalesce(detail_del.delivery_qty, 0),
          'arrivalConfirmedQty', coalesce(detail_del.arrival_confirmed_qty, 0),
          'arrivalConfirmedQuantity', coalesce(detail_del.arrival_confirmed_qty, 0),
          'arrivalExceptionQty', coalesce(detail_del.arrival_exception_qty, 0),
          'receivedQty', greatest(coalesce(detail_del.received_qty, 0), coalesce(pod2.inbound_quantity, 0)),
          'receivedQuantity', greatest(coalesce(detail_del.received_qty, 0), coalesce(pod2.inbound_quantity, 0)),
          'inboundQuantity', greatest(coalesce(detail_del.received_qty, 0), coalesce(pod2.inbound_quantity, 0)),
          'returnQty', coalesce(detail_del.return_qty, 0),
          'returnQuantity', coalesce(detail_del.return_qty, 0),
          'deliveryStatus',
            CASE
              WHEN coalesce(detail_del.delivery_qty, 0) <= 0 THEN 'not_shipped'
              WHEN coalesce(detail_del.delivery_qty, 0) < coalesce(pod2.quantity, 0) THEN 'partial_delivery'
              ELSE 'delivered'
            END
        )
        ORDER BY pod2.id
      )
      FROM purchase_order_detail pod2
      LEFT JOIN purchase_request_detail prd2 ON prd2.id = pod2.request_detail_id
      LEFT JOIN order_detail_delivery_totals detail_del ON detail_del.purchase_order_detail_id = pod2.id
      WHERE pod2.order_id = po.id
    ), '[]'::jsonb) AS details,
    '[]'::jsonb AS split_groups,
    '[]'::jsonb AS candidate_suppliers,
    coalesce((
      SELECT jsonb_agg(to_jsonb(d2) ORDER BY d2.priority_index NULLS LAST, d2.id)
      FROM purchase_supplier_ai_dispatch d2
      WHERE d2.source_type = 'purchase_order' AND d2.source_id = po.id AND coalesce(d2.is_deleted, 0) = 0
    ), '[]'::jsonb) AS dispatches,
    coalesce((
      SELECT jsonb_agg(to_jsonb(msg) ORDER BY msg.sequence_no NULLS LAST, msg.id)
      FROM purchase_supplier_ai_message msg
      JOIN purchase_supplier_ai_dispatch d3 ON d3.id = msg.dispatch_id
      WHERE d3.source_type = 'purchase_order' AND d3.source_id = po.id AND coalesce(d3.is_deleted, 0) = 0
    ), '[]'::jsonb) AS messages,
    concat_ws(' ', po.request_no, po.order_no, po.partner_name, po.mold_no, string_agg(coalesce(pod.material_name, ''), ' ')) AS search_text
  FROM purchase_order po
  LEFT JOIN purchase_order_detail pod ON pod.order_id = po.id
  LEFT JOIN order_dispatches od ON od.order_id = po.id
  LEFT JOIN (
    SELECT purchase_order_id, sum(delivery_qty) AS delivery_qty, sum(arrival_confirmed_qty) AS arrival_confirmed_qty
    FROM purchase_supplier_delivery
    WHERE coalesce(is_deleted, 0) = 0
    GROUP BY purchase_order_id
  ) del ON del.purchase_order_id = po.id
  LEFT JOIN (
    SELECT order_id, sum(total_quantity) AS inbound_qty
    FROM material_inbound
    WHERE coalesce(is_deleted, 0) = 0
    GROUP BY order_id
  ) inb ON inb.order_id = po.id
  WHERE coalesce(po.is_deleted, 0) = 0 AND coalesce(po.status, 0) <> 4
  GROUP BY po.id
),
delivery_items AS (
  SELECT
    'delivery:' || del.id::text AS item_key,
    'followup' AS stage,
    '跟单中' AS stage_label,
    coalesce(del.arrival_status, del.status) AS status,
    CASE del.arrival_status
      WHEN 'arrival_confirmed' THEN '已到货'
      WHEN 'partial_arrival_confirmed' THEN '部分到货'
      ELSE '待到货确认'
    END AS status_label,
    po.request_id,
    po.request_no,
    NULL::bigint AS group_id,
    NULL::text AS group_no,
    NULL::bigint AS dispatch_id,
    del.purchase_order_id AS order_id,
    del.purchase_order_no AS order_no,
    del.partner_id AS supplier_id,
    del.partner_name AS supplier_name,
    max(dd.mold_no) AS mold_no,
    count(dd.id)::int AS item_count,
    jsonb_build_object(
      'orderedQuantity', coalesce(sum(pod.quantity), 0),
      'deliveryQuantity', coalesce(del.delivery_qty, 0),
      'arrivalConfirmedQuantity', coalesce(del.arrival_confirmed_qty, 0),
      'inboundQuantity', coalesce(inb.inbound_qty, 0)
    ) AS progress,
    del.expected_arrival_time AS deadline_at,
    coalesce(del.updated_at, del.created_at) AS updated_at,
    jsonb_build_array('arrival_confirm') AS actions,
    coalesce((
      SELECT jsonb_agg(to_jsonb(dd2) ORDER BY dd2.id)
      FROM purchase_supplier_delivery_detail dd2
      WHERE dd2.delivery_id = del.id
    ), '[]'::jsonb) AS details,
    '[]'::jsonb AS split_groups,
    '[]'::jsonb AS candidate_suppliers,
    '[]'::jsonb AS dispatches,
    '[]'::jsonb AS messages,
    concat_ws(' ', del.delivery_no, del.purchase_order_no, del.partner_name, max(dd.mold_no), string_agg(coalesce(dd.material_name, ''), ' ')) AS search_text
  FROM purchase_supplier_delivery del
  JOIN purchase_order po ON po.id = del.purchase_order_id
  LEFT JOIN purchase_supplier_delivery_detail dd ON dd.delivery_id = del.id
  LEFT JOIN purchase_order_detail pod ON pod.id = dd.purchase_order_detail_id
  LEFT JOIN (
    SELECT order_id, sum(total_quantity) AS inbound_qty
    FROM material_inbound
    WHERE coalesce(is_deleted, 0) = 0
    GROUP BY order_id
  ) inb ON inb.order_id = del.purchase_order_id
  WHERE coalesce(del.is_deleted, 0) = 0
    AND coalesce(po.is_deleted, 0) = 0
    AND coalesce(del.status, '') <> 'cancelled'
  GROUP BY del.id, po.id, inb.inbound_qty
),
exception_items AS (
  SELECT
    'exception:' || ex.id::text AS item_key,
    'exception' AS stage,
    '异常处理中' AS stage_label,
    coalesce(ex.process_status, 'created') AS status,
    '异常处理中' AS status_label,
    po.request_id,
    po.request_no,
    NULL::bigint AS group_id,
    NULL::text AS group_no,
    NULL::bigint AS dispatch_id,
    ex.purchase_order_id AS order_id,
    ex.purchase_order_no AS order_no,
    ex.partner_id AS supplier_id,
    ex.partner_name AS supplier_name,
    NULL::text AS mold_no,
    1 AS item_count,
    jsonb_build_object(
      'orderedQuantity', 0,
      'deliveryQuantity', 0,
      'arrivalConfirmedQuantity', 0,
      'inboundQuantity', 0
    ) AS progress,
    NULL::timestamp AS deadline_at,
    coalesce(ex.updated_at, ex.created_at) AS updated_at,
    jsonb_build_array('handle_exception') AS actions,
    jsonb_build_array(to_jsonb(ex)) AS details,
    '[]'::jsonb AS split_groups,
    '[]'::jsonb AS candidate_suppliers,
    '[]'::jsonb AS dispatches,
    '[]'::jsonb AS messages,
    concat_ws(' ', ex.purchase_order_no, ex.partner_name, ex.material_name, ex.exception_type, ex.remark) AS search_text
  FROM purchase_supplier_delivery_exception ex
  LEFT JOIN purchase_order po ON po.id = ex.purchase_order_id
  WHERE coalesce(ex.process_status, 'created') <> 'closed'
),
items AS (
  SELECT * FROM request_items
  UNION ALL SELECT * FROM group_items
  UNION ALL SELECT * FROM order_items
  UNION ALL SELECT * FROM exception_items
)
SELECT {select_clause}
FROM items
WHERE (CAST(:stage AS text) = 'all' OR stage = CAST(:stage AS text))
  AND (CAST(:keyword_pattern AS text) IS NULL OR search_text ILIKE CAST(:keyword_pattern AS text))
  AND (CAST(:updated_after AS timestamp) IS NULL OR updated_at >= CAST(:updated_after AS timestamp))
{page_clause}
"""

    @classmethod
    def _supplier_items_sql(cls, *, count_only: bool) -> str:
        select_clause = "count(*)" if count_only else "*"
        page_clause = "" if count_only else "ORDER BY updated_at DESC NULLS LAST, item_key DESC LIMIT :limit OFFSET :offset"
        return f"""
WITH dispatch_items AS (
  SELECT
    'dispatch:' || d.id::text AS item_key,
    CASE WHEN d.stage = 'quote' THEN 'inquiry' ELSE d.stage END AS stage,
    CASE WHEN d.stage = 'quote' THEN '询价报价' WHEN d.stage = 'accept' THEN '接单确认' ELSE '供应商协同' END AS stage_label,
    d.status,
    CASE d.status
      WHEN 'quote_pending' THEN '待报价'
      WHEN 'quote_replied' THEN '已报价'
      WHEN 'accept_pending' THEN '待接单'
      WHEN 'accepted' THEN '已接单'
      WHEN 'rejected' THEN '已拒单'
      ELSE d.status
    END AS status_label,
    g.request_id,
    g.request_no,
    CASE WHEN d.source_type = 'split_group' THEN d.source_id ELSE NULL END AS group_id,
    g.group_no,
    d.id AS dispatch_id,
    CASE WHEN d.source_type = 'purchase_order' THEN d.source_id ELSE NULL END AS order_id,
    po.order_no,
    d.supplier_id,
    d.supplier_name,
    coalesce(g.mold_no, po.mold_no) AS mold_no,
    coalesce(g.detail_count, 0)::int AS item_count,
    jsonb_build_object(
      'orderedQuantity', coalesce(g.total_quantity, 0),
      'deliveryQuantity', 0,
      'arrivalConfirmedQuantity', 0,
      'inboundQuantity', 0
    ) AS progress,
    d.deadline_at,
    coalesce(
      d.payload ->> 'requiredDeliveryDate',
      d.payload ->> 'expectedDate',
      d.payload ->> 'deliveryDate',
      g.delivery_date::text,
      po.expected_date::text
    ) AS delivery_at,
    coalesce(d.updated_at, d.created_at) AS updated_at,
    CASE
      WHEN d.stage = 'quote' AND d.status IN ('quote_pending', 'pending_quote') THEN jsonb_build_array('submit_quote')
      WHEN d.stage = 'accept' AND d.status IN ('accept_pending', 'pending') THEN jsonb_build_array('accept_order', 'reject_order')
      ELSE jsonb_build_array()
    END AS actions,
    coalesce((
      SELECT jsonb_agg(to_jsonb(gd2) || jsonb_build_object('remark', prd2.remark) ORDER BY gd2.sorted_no NULLS LAST, gd2.id)
      FROM purchase_request_split_group_detail gd2
      LEFT JOIN purchase_request_detail prd2 ON prd2.id = gd2.request_detail_id
      WHERE gd2.group_id = g.id
    ), '[]'::jsonb) AS details,
    concat_ws(' ', d.source_no, d.supplier_name, g.request_no, g.group_no, po.order_no, coalesce(g.mold_no, po.mold_no)) AS search_text
  FROM purchase_supplier_ai_dispatch d
  LEFT JOIN purchase_request_split_group g ON d.source_type = 'split_group' AND g.id = d.source_id
  LEFT JOIN purchase_order po ON d.source_type = 'purchase_order' AND po.id = d.source_id
  WHERE coalesce(d.is_deleted, 0) = 0
    AND d.supplier_id = :partner_id
    AND d.source_type = 'split_group'
    AND g.order_id IS NULL
    AND g.order_no IS NULL
    AND NOT EXISTS (
      SELECT 1
      FROM purchase_order po_done
      JOIN purchase_order_detail pod_done ON pod_done.order_id = po_done.id
      JOIN purchase_request_split_group_detail gd_done
        ON gd_done.request_detail_id = pod_done.request_detail_id
      WHERE gd_done.group_id = g.id
        AND po_done.partner_id = d.supplier_id
        AND coalesce(po_done.is_deleted, 0) = 0
        AND coalesce(po_done.status, 0) <> 4
    )
    AND (
      (d.stage = 'quote' AND lower(trim(coalesce(d.status, ''))) IN ('quote_pending', 'pending_quote'))
      OR (d.stage = 'accept' AND lower(trim(coalesce(d.status, ''))) IN ('accept_pending', 'pending'))
    )
),
order_dispatches AS (
  SELECT source_id AS order_id, max(id) AS dispatch_id
  FROM purchase_supplier_ai_dispatch
  WHERE source_type = 'purchase_order' AND coalesce(is_deleted, 0) = 0
  GROUP BY source_id
),
order_items AS (
  SELECT
    'order:' || po.id::text AS item_key,
    CASE WHEN po.supplier_confirm_status = 1 THEN 'followup' ELSE 'order' END AS stage,
    CASE WHEN po.supplier_confirm_status = 1 THEN '跟单发货' ELSE '接单确认' END AS stage_label,
    po.status::text AS status,
    CASE po.supplier_confirm_status WHEN 1 THEN '已接单' WHEN 2 THEN '已拒单' ELSE '待接单' END AS status_label,
    po.request_id,
    po.request_no,
    max(g_order.id) AS group_id,
    max(g_order.group_no) AS group_no,
    max(od.dispatch_id) AS dispatch_id,
    po.id AS order_id,
    po.order_no,
    po.partner_id AS supplier_id,
    po.partner_name AS supplier_name,
    po.mold_no,
    count(pod.id)::int AS item_count,
    jsonb_build_object(
      'orderedQuantity', coalesce(sum(pod.quantity), 0),
      'deliveryQuantity', coalesce(max(del.delivery_qty), 0),
      'arrivalConfirmedQuantity', coalesce(max(del.arrival_confirmed_qty), 0),
      'inboundQuantity', 0
    ) AS progress,
    po.expected_date AS deadline_at,
    po.expected_date::text AS delivery_at,
    coalesce(po.updated_at, po.created_at) AS updated_at,
    CASE
      WHEN po.supplier_confirm_status = 1 THEN jsonb_build_array('create_delivery')
      WHEN coalesce(po.supplier_confirm_status, 0) = 0 THEN jsonb_build_array('accept_order', 'reject_order')
      ELSE jsonb_build_array()
    END AS actions,
    coalesce((
      SELECT jsonb_agg(to_jsonb(pod2) || jsonb_build_object('remark', prd2.remark) ORDER BY pod2.id)
      FROM purchase_order_detail pod2
      LEFT JOIN purchase_request_detail prd2 ON prd2.id = pod2.request_detail_id
      WHERE pod2.order_id = po.id
    ), '[]'::jsonb) AS details,
    concat_ws(' ', po.request_no, po.order_no, po.partner_name, po.mold_no, string_agg(coalesce(pod.material_name, ''), ' ')) AS search_text
  FROM purchase_order po
  LEFT JOIN purchase_order_detail pod ON pod.order_id = po.id
  LEFT JOIN purchase_request_split_group_detail gd_order ON gd_order.request_detail_id = pod.request_detail_id
  LEFT JOIN purchase_request_split_group g_order ON g_order.id = gd_order.group_id AND coalesce(g_order.is_deleted, 0) = 0
  LEFT JOIN order_dispatches od ON od.order_id = po.id
  LEFT JOIN (
    SELECT purchase_order_id, sum(delivery_qty) AS delivery_qty, sum(arrival_confirmed_qty) AS arrival_confirmed_qty
    FROM purchase_supplier_delivery
    WHERE coalesce(is_deleted, 0) = 0
    GROUP BY purchase_order_id
  ) del ON del.purchase_order_id = po.id
  WHERE coalesce(po.is_deleted, 0) = 0
    AND coalesce(po.status, 0) <> 4
    AND po.partner_id = :partner_id
  GROUP BY po.id
),
items AS (
  SELECT * FROM dispatch_items
  UNION ALL SELECT * FROM order_items
)
SELECT {select_clause}
FROM items
WHERE (CAST(:stage AS text) = 'all' OR stage = CAST(:stage AS text))
  AND (CAST(:keyword_pattern AS text) IS NULL OR search_text ILIKE CAST(:keyword_pattern AS text))
  AND (CAST(:updated_after AS timestamp) IS NULL OR updated_at >= CAST(:updated_after AS timestamp))
{page_clause}
"""

    REQUEST_DETAILS_SQL = """
SELECT *
FROM purchase_request_detail
WHERE request_id = :request_id
ORDER BY id
"""
    REQUEST_GROUPS_SQL = """
SELECT *
FROM purchase_request_split_group
WHERE request_id = :request_id AND coalesce(is_deleted, 0) = 0
ORDER BY id
"""
    GROUP_DETAILS_SQL = """
SELECT gd.*, prd.remark
FROM purchase_request_split_group_detail gd
LEFT JOIN purchase_request_detail prd ON prd.id = gd.request_detail_id
WHERE gd.group_id = :group_id
ORDER BY gd.sorted_no NULLS LAST, gd.id
"""
    GROUP_CANDIDATES_SQL = """
SELECT *
FROM purchase_request_group_supplier_candidate
WHERE split_group_id = :group_id
ORDER BY rank_no NULLS LAST, id
"""
    GROUP_DISPATCHES_SQL = """
SELECT *
FROM purchase_supplier_ai_dispatch
WHERE source_type = 'split_group' AND source_id = :group_id AND coalesce(is_deleted, 0) = 0
ORDER BY priority_index NULLS LAST, id
"""
    GROUP_MESSAGES_SQL = """
SELECT msg.*
FROM purchase_supplier_ai_message msg
JOIN purchase_supplier_ai_dispatch d ON d.id = msg.dispatch_id
WHERE d.source_type = 'split_group' AND d.source_id = :group_id
ORDER BY msg.sequence_no NULLS LAST, msg.id
"""
    ORDER_DETAILS_SQL = """
SELECT
  pod.*,
  prd.remark,
  coalesce(del_detail.delivery_qty, 0) AS delivery_qty,
  coalesce(del_detail.delivery_qty, 0) AS delivery_quantity,
  coalesce(del_detail.delivery_qty, 0) AS delivered_quantity,
  coalesce(del_detail.arrival_confirmed_qty, 0) AS arrival_confirmed_qty,
  coalesce(del_detail.arrival_confirmed_qty, 0) AS arrival_confirmed_quantity,
  coalesce(del_detail.arrival_exception_qty, 0) AS arrival_exception_qty,
  coalesce(del_detail.received_qty, 0) AS received_qty,
  greatest(coalesce(del_detail.received_qty, 0), coalesce(pod.inbound_quantity, 0)) AS received_quantity,
  coalesce(del_detail.return_qty, 0) AS return_qty,
  coalesce(del_detail.return_qty, 0) AS return_quantity,
  CASE
    WHEN coalesce(del_detail.delivery_qty, 0) <= 0 THEN 'not_shipped'
    WHEN coalesce(del_detail.delivery_qty, 0) < coalesce(pod.quantity, 0) THEN 'partial_delivery'
    ELSE 'delivered'
  END AS delivery_status
FROM purchase_order_detail pod
LEFT JOIN purchase_request_detail prd ON prd.id = pod.request_detail_id
LEFT JOIN (
  SELECT
    dd.purchase_order_detail_id,
    sum(coalesce(dd.delivery_qty, 0)) AS delivery_qty,
    sum(coalesce(dd.arrival_confirmed_qty, 0)) AS arrival_confirmed_qty,
    sum(coalesce(dd.arrival_exception_qty, 0)) AS arrival_exception_qty,
    sum(coalesce(dd.received_qty, 0)) AS received_qty,
    sum(coalesce(dd.return_qty, 0)) AS return_qty
  FROM purchase_supplier_delivery_detail dd
  JOIN purchase_supplier_delivery dhead ON dhead.id = dd.delivery_id
  WHERE coalesce(dhead.is_deleted, 0) = 0
    AND lower(coalesce(dhead.status, '')) <> 'cancelled'
    AND lower(coalesce(dhead.arrival_status, '')) <> 'cancelled'
  GROUP BY dd.purchase_order_detail_id
) del_detail ON del_detail.purchase_order_detail_id = pod.id
WHERE pod.order_id = :order_id
ORDER BY pod.id
"""
    ORDER_DELIVERIES_SQL = """
SELECT *
FROM purchase_supplier_delivery
WHERE purchase_order_id = :order_id AND coalesce(is_deleted, 0) = 0
ORDER BY id
"""
    ORDER_INBOUNDS_SQL = """
SELECT *
FROM material_inbound
WHERE order_id = :order_id AND coalesce(is_deleted, 0) = 0
ORDER BY id
"""
    DELIVERY_DETAILS_SQL = """
SELECT pdd.*, prd.remark
FROM purchase_supplier_delivery_detail pdd
LEFT JOIN purchase_order_detail pod ON pod.id = pdd.purchase_order_detail_id
LEFT JOIN purchase_request_detail prd ON prd.id = pod.request_detail_id
WHERE pdd.delivery_id = :delivery_id
ORDER BY pdd.id
"""
    DELIVERY_ARRIVALS_SQL = """
SELECT ac.*, acd.*
FROM purchase_supplier_arrival_confirm ac
LEFT JOIN purchase_supplier_arrival_confirm_detail acd ON acd.arrival_confirm_id = ac.id
WHERE ac.delivery_id = :delivery_id AND coalesce(ac.is_deleted, 0) = 0
ORDER BY ac.id, acd.id
"""

    @classmethod
    async def _item_by_key(cls, db: AsyncSession, kind: str, raw_id: int) -> dict[str, Any] | None:
        rows = await db.execute(
            text(
                cls._items_sql(count_only=False).replace(
                    "ORDER BY updated_at DESC NULLS LAST, item_key DESC LIMIT :limit OFFSET :offset",
                    "AND item_key = :item_key LIMIT 1",
                )
            ),
            {
                "stage": "all",
                "keyword_pattern": None,
                "updated_after": None,
                "limit": 1,
                "offset": 0,
                "item_key": f"{kind}:{raw_id}",
            },
        )
        key = f"{kind}:{raw_id}"
        for row in rows.mappings().all():
            item = cls._normalize_item(row)
            if item.get("itemKey") == key:
                return item
        return None

    @classmethod
    async def _supplier_item_by_key(
        cls,
        db: AsyncSession,
        kind: str,
        raw_id: int,
        partner_id: int,
    ) -> dict[str, Any] | None:
        rows = await db.execute(
            text(
                cls._supplier_items_sql(count_only=False).replace(
                    "ORDER BY updated_at DESC NULLS LAST, item_key DESC LIMIT :limit OFFSET :offset",
                    "AND item_key = :item_key LIMIT 1",
                )
            ),
            {
                "stage": "all",
                "keyword_pattern": None,
                "updated_after": None,
                "limit": 1,
                "offset": 0,
                "partner_id": partner_id,
                "item_key": f"{kind}:{raw_id}",
            },
        )
        key = f"{kind}:{raw_id}"
        for row in rows.mappings().all():
            item = cls._normalize_item(row)
            if item.get("itemKey") == key:
                return item
        return None

    @classmethod
    async def _rows(
        cls,
        db: AsyncSession,
        sql: str,
        params: dict[str, Any],
        *,
        enrich_drawings: bool = False,
    ) -> list[dict[str, Any]]:
        result = await db.execute(text(sql), params)
        rows = [dict(row) for row in result.mappings().all()]
        return cls._normalize_detail_rows(rows) if enrich_drawings else [cls._normalize(row) for row in rows]

    @classmethod
    async def _enrich_split_workbench_items(cls, db: AsyncSession, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        enriched: list[dict[str, Any]] = []
        for item in items:
            if item.get("stage") != "split" or not str(item.get("itemKey") or "").startswith("request:"):
                enriched.append(item)
                continue
            request_id = item.get("requestId")
            try:
                normalized_request_id = int(request_id)
            except (TypeError, ValueError):
                enriched.append(item)
                continue
            workbench_detail = await cls._split_workbench_detail(db, normalized_request_id)
            if not workbench_detail:
                enriched.append(item)
                continue
            pending_details = workbench_detail.get("pendingDetails") if isinstance(workbench_detail.get("pendingDetails"), list) else []
            split_groups = cls._workbench_split_groups_with_details(workbench_detail)
            item = {
                **item,
                "details": pending_details or item.get("details") or [],
                "splitGroups": split_groups,
                "candidateSuppliers": cls._flatten_group_suppliers(split_groups),
                "itemCount": len(pending_details) or item.get("itemCount") or 0,
            }
            enriched.append(item)
        return enriched

    @classmethod
    async def _split_workbench_detail(cls, db: AsyncSession, request_id: int) -> dict[str, Any] | None:
        try:
            detail = await PurchaseWorkbenchService.get_split_workbench_detail_services(db, int(request_id))
        except ValueError:
            return None
        if hasattr(detail, "model_dump"):
            payload = detail.model_dump(mode="json")
        else:
            payload = detail
        normalized = cls._normalize(payload)
        return normalized if isinstance(normalized, dict) else None

    @classmethod
    def _workbench_split_groups_with_details(cls, detail: dict[str, Any]) -> list[dict[str, Any]]:
        pending_details = detail.get("pendingDetails") if isinstance(detail.get("pendingDetails"), list) else []
        detail_by_id: dict[int, dict[str, Any]] = {}
        for row in pending_details:
            if not isinstance(row, dict):
                continue
            try:
                detail_by_id[int(row.get("requestDetailId"))] = row
            except (TypeError, ValueError):
                continue
        result: list[dict[str, Any]] = []
        groups = detail.get("groups") if isinstance(detail.get("groups"), list) else []
        for group in groups:
            if not isinstance(group, dict):
                continue
            detail_ids = group.get("detailIds") if isinstance(group.get("detailIds"), list) else []
            group_details = [
                detail_by_id[int(detail_id)]
                for detail_id in detail_ids
                if str(detail_id).isdigit() and int(detail_id) in detail_by_id
            ]
            result.append({**group, "details": group_details, "detailCount": len(group_details) or group.get("detailCount") or 0})
        return result

    @classmethod
    def _flatten_group_suppliers(cls, groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        seen: set[str] = set()
        for group in groups:
            suppliers = group.get("candidateSuppliers") if isinstance(group.get("candidateSuppliers"), list) else []
            for supplier in suppliers:
                if not isinstance(supplier, dict):
                    continue
                key = str(supplier.get("supplierId") or supplier.get("partnerId") or supplier.get("supplierName") or supplier)
                if key in seen:
                    continue
                seen.add(key)
                result.append(supplier)
        return result

    @classmethod
    def _params(
        cls,
        *,
        page_num: int,
        page_size: int,
        stage: str,
        keyword: str | None = None,
        updated_after: datetime | None = None,
    ) -> dict[str, Any]:
        size = cls._page_size(page_size)
        page = max(1, int(page_num or 1))
        keyword_text = (keyword or "").strip()
        return {
            "stage": stage,
            "keyword_pattern": f"%{keyword_text}%" if keyword_text else None,
            "updated_after": updated_after,
            "limit": size,
            "offset": (page - 1) * size,
        }

    @classmethod
    def _page_size(cls, value: int) -> int:
        return max(1, min(int(value or 20), 100))

    @classmethod
    def _stage(cls, value: str | None) -> str:
        stage = (value or "all").strip().lower()
        return stage if stage in cls.STAGES else "all"

    @classmethod
    def _parse_item_key(cls, item_key: str) -> tuple[str, int]:
        kind, _, raw = (item_key or "").partition(":")
        if kind not in {"request", "group", "dispatch", "order", "delivery", "exception"} or not raw.isdigit():
            raise ValueError("itemKey 格式不正确。")
        return kind, int(raw)

    @classmethod
    def _partner_id(cls, current_user: CurrentUserModel) -> int | None:
        value = getattr(getattr(current_user, "user", None), "partner_id", None)
        try:
            return int(value) if value not in (None, "") else None
        except (TypeError, ValueError):
            return None

    @classmethod
    def _normalize_item(cls, row: Any) -> dict[str, Any]:
        raw = dict(row)
        delivery_at = cls._iso(raw.get("delivery_at"))
        return {
            "itemKey": raw.get("item_key"),
            "stage": raw.get("stage"),
            "stageLabel": raw.get("stage_label"),
            "status": raw.get("status"),
            "statusLabel": raw.get("status_label"),
            "requestId": raw.get("request_id"),
            "requestNo": raw.get("request_no"),
            "groupId": raw.get("group_id"),
            "groupNo": raw.get("group_no"),
            "dispatchId": raw.get("dispatch_id"),
            "orderId": raw.get("order_id"),
            "orderNo": raw.get("order_no"),
            "supplierId": raw.get("supplier_id"),
            "supplierName": raw.get("supplier_name"),
            "moldNo": raw.get("mold_no"),
            "itemCount": raw.get("item_count") or 0,
            "progress": cls._normalize(raw.get("progress") or {}),
            "deadlineAt": cls._iso(raw.get("deadline_at")),
            "requiredDeliveryDate": delivery_at,
            "expectedDate": delivery_at,
            "deliveryDate": delivery_at,
            "updatedAt": cls._iso(raw.get("updated_at")),
            "actions": cls._normalize(raw.get("actions") or []),
            "details": cls._normalize_detail_rows(raw.get("details") or []),
            "splitGroups": cls._normalize(raw.get("split_groups") or []),
            "candidateSuppliers": cls._normalize(raw.get("candidate_suppliers") or []),
            "dispatches": cls._normalize(raw.get("dispatches") or []),
            "messages": cls._normalize(raw.get("messages") or []),
        }

    @classmethod
    def _normalize_detail_rows(cls, value: Any) -> list[Any]:
        rows = cls._normalize(value)
        if not isinstance(rows, list):
            return []
        enriched_rows: list[Any] = []
        for row in rows:
            if not isinstance(row, dict):
                enriched_rows.append(row)
                continue
            snapshot = cls._normalize(PurchaseDrawingSnapshotService.parse_remark(row.get("remark")))
            enriched_rows.append({**snapshot, **row})
        return enriched_rows

    @classmethod
    def _normalize(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {cls._camel(key): cls._normalize(item) for key, item in value.items()}
        if isinstance(value, list):
            return [cls._normalize(item) for item in value]
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return cls._iso(value)
        return value

    @classmethod
    def _camel(cls, value: str) -> str:
        parts = value.split("_")
        return parts[0] + "".join(part[:1].upper() + part[1:] for part in parts[1:])

    @classmethod
    def _iso(cls, value: Any) -> str | None:
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value if isinstance(value, str) else None
