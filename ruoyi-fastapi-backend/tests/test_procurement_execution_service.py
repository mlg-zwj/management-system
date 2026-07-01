import sys

sys.argv = [sys.argv[0]]

from module_ai.service.procurement_execution_service import ProcurementExecutionService


def test_execution_item_details_include_drawing_snapshot_from_remark():
    item = ProcurementExecutionService._normalize_item(
        {
            "item_key": "request:597",
            "stage": "split",
            "stage_label": "待拆单",
            "status": "approved",
            "status_label": "待拆单",
            "request_id": 597,
            "request_no": "PR20260629171514",
            "item_count": 1,
            "details": [
                {
                    "id": 1,
                    "material_name": "顶料销",
                    "remark": (
                        "图纸:有图 | 图纸预览:/entrust/drawing/preview-file/363 | "
                        "图纸下载:/entrust/drawing/download/363 | 图纸文件:A01-M250238-P4.png"
                    ),
                }
            ],
        }
    )

    detail = item["details"][0]
    assert detail["drawingStatus"] == "has_drawing"
    assert detail["drawingStatusLabel"] == "有图"
    assert detail["drawingPreviewUrl"] == "/entrust/drawing/preview-file/363"
    assert detail["drawingDownloadUrl"] == "/entrust/drawing/download/363"
    assert detail["drawingFileName"] == "A01-M250238-P4.png"


def test_execution_sql_keeps_drawing_remark_on_group_and_order_details():
    purchase_sql = ProcurementExecutionService._items_sql(count_only=False)
    supplier_sql = ProcurementExecutionService._supplier_items_sql(count_only=False)

    for sql in [purchase_sql, supplier_sql]:
        assert "jsonb_build_object('remark', prd2.remark)" in sql
        assert "LEFT JOIN purchase_request_detail prd2" in sql
    assert "LEFT JOIN purchase_request_detail prd ON prd.id = gd.request_detail_id" in ProcurementExecutionService.GROUP_DETAILS_SQL
    assert "LEFT JOIN purchase_request_detail prd ON prd.id = pod.request_detail_id" in ProcurementExecutionService.ORDER_DETAILS_SQL


def test_supplier_execution_item_includes_required_delivery_date():
    supplier_sql = ProcurementExecutionService._supplier_items_sql(count_only=False)

    assert "AS delivery_at" in supplier_sql
    assert "d.payload ->> 'requiredDeliveryDate'" in supplier_sql
    assert "g.delivery_date::text" in supplier_sql
    assert "po.expected_date::text AS delivery_at" in supplier_sql

    item = ProcurementExecutionService._normalize_item(
        {
            "item_key": "order:390",
            "stage": "order",
            "status": "pending_supplier",
            "deadline_at": "2026-06-30T12:00:00",
            "delivery_at": "2026-07-13T00:00:00",
        }
    )

    assert item["deadlineAt"] == "2026-06-30T12:00:00"
    assert item["requiredDeliveryDate"] == "2026-07-13T00:00:00"
    assert item["expectedDate"] == "2026-07-13T00:00:00"
    assert item["deliveryDate"] == "2026-07-13T00:00:00"


def test_supplier_sql_hides_split_group_dispatch_after_order_creation():
    purchase_sql = ProcurementExecutionService._items_sql(count_only=False)
    supplier_sql = ProcurementExecutionService._supplier_items_sql(count_only=False)

    assert "order_dispatches AS" in purchase_sql
    assert "max(od.dispatch_id) AS dispatch_id" in purchase_sql
    assert "LEFT JOIN order_dispatches od ON od.order_id = po.id" in purchase_sql
    assert "AND g.order_id IS NULL" in supplier_sql
    assert "AND g.order_no IS NULL" in supplier_sql
    assert "FROM purchase_order po_done" in supplier_sql
    assert "JOIN purchase_order_detail pod_done ON pod_done.order_id = po_done.id" in supplier_sql
    assert "WHERE gd_done.group_id = g.id" in supplier_sql
    assert "AND po_done.partner_id = d.supplier_id" in supplier_sql
    assert "order_dispatches AS" in supplier_sql
    assert "max(od.dispatch_id) AS dispatch_id" in supplier_sql
    assert "LEFT JOIN order_dispatches od ON od.order_id = po.id" in supplier_sql
    assert "LEFT JOIN purchase_supplier_ai_dispatch d ON d.source_type = 'purchase_order'" not in supplier_sql
    assert "max(g_order.id) AS group_id" in supplier_sql
    assert "max(g_order.group_no) AS group_no" in supplier_sql


def test_price_approval_pending_uses_pending_price_supplier_snapshot():
    purchase_sql = ProcurementExecutionService._items_sql(count_only=False)

    assert "coalesce(max(ppa.pending_supplier_id), g.supplier_id) AS supplier_id" in purchase_sql
    assert "coalesce(max(ppa.pending_supplier_name), g.supplier_name) AS supplier_name" in purchase_sql
    assert "coalesce(hp.supplier_id, pa.supplier_id) AS pending_supplier_id" in purchase_sql
    assert "coalesce(hp.supplier_name, pa.supplier_name) AS pending_supplier_name" in purchase_sql
    assert "GROUP BY coalesce(hp.supplier_id, pa.supplier_id), coalesce(hp.supplier_name, pa.supplier_name)" in purchase_sql


def test_purchase_order_stage_waits_for_supplier_acceptance_before_followup():
    purchase_sql = ProcurementExecutionService._items_sql(count_only=False)

    assert "WHEN po.supplier_confirm_status = 1 THEN 'followup'" in purchase_sql
    assert "WHEN coalesce(po.status, 0) IN (2, 3) THEN 'followup'" not in purchase_sql
    assert "WHEN coalesce(po.supplier_confirm_status, 0) = 0 THEN '待供应商接单'" in purchase_sql
    assert "WHEN po.supplier_confirm_status = 1 THEN jsonb_build_array('create_delivery')" in purchase_sql
    assert "jsonb_build_array('followup')" not in purchase_sql


def test_purchase_order_details_include_supplier_delivery_totals():
    purchase_sql = ProcurementExecutionService._items_sql(count_only=False)
    detail_sql = ProcurementExecutionService.ORDER_DETAILS_SQL

    for sql in [purchase_sql, detail_sql]:
        assert "purchase_supplier_delivery_detail dd" in sql
        assert "JOIN purchase_supplier_delivery dhead ON dhead.id = dd.delivery_id" in sql
        assert "sum(coalesce(dd.delivery_qty, 0)) AS delivery_qty" in sql
        assert "sum(coalesce(dd.received_qty, 0)) AS received_qty" in sql
        assert "lower(coalesce(dhead.status, '')) <> 'cancelled'" in sql

    assert "LEFT JOIN order_detail_delivery_totals detail_del ON detail_del.purchase_order_detail_id = pod2.id" in purchase_sql
    assert "'deliveredQuantity', coalesce(detail_del.delivery_qty, 0)" in purchase_sql
    assert "'receivedQuantity', greatest(coalesce(detail_del.received_qty, 0), coalesce(pod2.inbound_quantity, 0))" in purchase_sql
    assert "coalesce(del_detail.delivery_qty, 0) AS delivered_quantity" in detail_sql
    assert "greatest(coalesce(del_detail.received_qty, 0), coalesce(pod.inbound_quantity, 0)) AS received_quantity" in detail_sql
    assert "END AS delivery_status" in detail_sql
