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
