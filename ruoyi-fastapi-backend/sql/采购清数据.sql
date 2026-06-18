BEGIN;

-- 2026-05-12_purchase_runtime_cleanup.sql
-- Goal:
-- 1. Clear procurement runtime data from the current PostgreSQL database.
-- 2. Preserve procurement base data such as supplier match rules and price masters.
-- 3. Clean scoped workflow / notice / inbound residue that is created by procurement runtime records.

-- Snapshot runtime identifiers first so preview counts and scoped cleanup use the same target set.
CREATE TEMP TABLE tmp_purchase_request_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_request;

CREATE TEMP TABLE tmp_purchase_request_detail_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_request_detail;

CREATE TEMP TABLE tmp_purchase_request_detail_scrap_decision_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_request_detail_scrap_decision
WHERE request_detail_id IN (SELECT id FROM tmp_purchase_request_detail_ids);

CREATE TEMP TABLE tmp_purchase_request_detail_scrap_decision_release ON COMMIT DROP AS
SELECT scrap_inventory_id, SUM(used_quantity) AS release_quantity
FROM public.purchase_request_detail_scrap_decision
WHERE id IN (SELECT id FROM tmp_purchase_request_detail_scrap_decision_ids)
  AND scrap_inventory_id IS NOT NULL
  AND status = 'active'
GROUP BY scrap_inventory_id;

CREATE TEMP TABLE tmp_purchase_split_group_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_request_split_group;

CREATE TEMP TABLE tmp_purchase_order_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_order;

CREATE TEMP TABLE tmp_purchase_order_detail_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_order_detail;

CREATE TEMP TABLE tmp_purchase_delivery_plan_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_delivery_plan;

CREATE TEMP TABLE tmp_outsource_delivery_receipt_ids ON COMMIT DROP AS
SELECT id
FROM public.outsource_delivery_receipt;

CREATE TEMP TABLE tmp_outsource_delivery_company_confirm_ids ON COMMIT DROP AS
SELECT id
FROM public.outsource_delivery_company_confirm;

CREATE TEMP TABLE tmp_purchase_virtual_stock_flow_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_virtual_stock_flow;

CREATE TEMP TABLE tmp_purchase_delivery_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_delivery;

CREATE TEMP TABLE tmp_purchase_delivery_detail_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_delivery_detail;

CREATE TEMP TABLE tmp_purchase_delivery_change_log_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_delivery_change_log;

CREATE TEMP TABLE tmp_purchase_delivery_modify_request_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_delivery_modify_request;

CREATE TEMP TABLE tmp_purchase_arrival_confirm_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_arrival_confirm;

CREATE TEMP TABLE tmp_purchase_direct_delivery_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_direct_delivery;

CREATE TEMP TABLE tmp_purchase_supplier_return_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_return;

CREATE TEMP TABLE tmp_purchase_supplier_return_detail_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_return_detail;

CREATE TEMP TABLE tmp_purchase_supplier_ai_dispatch_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_ai_dispatch;

CREATE TEMP TABLE tmp_purchase_supplier_ai_message_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_ai_message;

CREATE TEMP TABLE tmp_purchase_supplier_ai_conversation_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_supplier_ai_conversation_index;

CREATE TEMP TABLE tmp_purchase_reject_transfer_task_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_reject_transfer_task;

CREATE TEMP TABLE tmp_purchase_reject_transfer_task_detail_ids ON COMMIT DROP AS
SELECT id
FROM public.purchase_reject_transfer_task_detail;

CREATE TEMP TABLE tmp_design_order_draft_ids ON COMMIT DROP AS
SELECT id
FROM public.design_order_draft;

CREATE TEMP TABLE tmp_design_upload_session_ids ON COMMIT DROP AS
SELECT DISTINCT session_id AS id
FROM public.design_order_draft
WHERE session_id IS NOT NULL;

CREATE TEMP TABLE tmp_purchase_request_workflow_instance_ids ON COMMIT DROP AS
SELECT id
FROM public.wf_process_instance
WHERE business_type = 'purchase_request';

CREATE TEMP TABLE tmp_purchase_request_notice_ids ON COMMIT DROP AS
SELECT notice_id
FROM public.sys_notice
WHERE remark LIKE '%"bt":"purchase_request"%';

CREATE TEMP TABLE tmp_material_inbound_detail_ids ON COMMIT DROP AS
SELECT DISTINCT d.id, d.inbound_id
FROM public.material_inbound_detail d
WHERE EXISTS (
        SELECT 1
        FROM tmp_purchase_order_detail_ids pod
        WHERE pod.id = d.order_detail_id
    )
   OR EXISTS (
        SELECT 1
        FROM tmp_purchase_order_ids po
        WHERE po.id = d.order_id
    )
   OR EXISTS (
        SELECT 1
        FROM tmp_purchase_delivery_detail_ids pdd
        WHERE pdd.id = d.supplier_delivery_detail_id
    )
   OR EXISTS (
        SELECT 1
        FROM tmp_purchase_delivery_ids pd
        WHERE pd.id = d.supplier_delivery_id
    );

CREATE TEMP TABLE tmp_material_inbound_ids_candidate ON COMMIT DROP AS
SELECT DISTINCT inbound_id AS id
FROM tmp_material_inbound_detail_ids
WHERE inbound_id IS NOT NULL;

-- Delete inbound heads only when they become empty after procurement-linked inbound details are removed.
CREATE TEMP TABLE tmp_material_inbound_ids_to_delete ON COMMIT DROP AS
SELECT c.id
FROM tmp_material_inbound_ids_candidate c
WHERE NOT EXISTS (
    SELECT 1
    FROM public.material_inbound_detail d
    WHERE d.inbound_id = c.id
      AND NOT EXISTS (
          SELECT 1
          FROM tmp_material_inbound_detail_ids td
          WHERE td.id = d.id
      )
);

CREATE TEMP TABLE tmp_material_inbound_workflow_instance_ids ON COMMIT DROP AS
SELECT id
FROM public.wf_process_instance
WHERE business_type = 'material_inbound'
  AND business_id IN (SELECT id FROM tmp_material_inbound_ids_to_delete);

CREATE TEMP TABLE tmp_material_inbound_notice_ids ON COMMIT DROP AS
SELECT n.notice_id
FROM public.sys_notice n
WHERE n.remark LIKE '%"bt":"material_inbound"%'
  AND EXISTS (
      SELECT 1
      FROM tmp_material_inbound_ids_to_delete i
      WHERE n.remark LIKE '%"bi":' || i.id || '%'
  );

-- Preview counts before deletion.
SELECT 'purchase_request' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_request_ids
UNION ALL
SELECT 'purchase_request_detail' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_request_detail_ids
UNION ALL
SELECT 'purchase_request_detail_scrap_decision' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_request_detail_scrap_decision_ids
UNION ALL
SELECT 'scrap_inventory_flow[purchase-request-detail]' AS table_name, COUNT(*) AS delete_count
FROM public.scrap_inventory_flow
WHERE business_type = 'purchase_request_detail'
  AND business_id IN (SELECT id FROM tmp_purchase_request_detail_ids)
UNION ALL
SELECT 'purchase_request_split_group' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_split_group_ids
UNION ALL
SELECT 'purchase_request_split_group_detail' AS table_name, COUNT(*) AS delete_count
FROM public.purchase_request_split_group_detail
UNION ALL
SELECT 'purchase_request_group_supplier_candidate' AS table_name, COUNT(*) AS delete_count
FROM public.purchase_request_group_supplier_candidate
UNION ALL
SELECT 'purchase_request_supplier_decision' AS table_name, COUNT(*) AS delete_count
FROM public.purchase_request_supplier_decision
UNION ALL
SELECT 'purchase_order' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_order_ids
UNION ALL
SELECT 'purchase_order_detail' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_order_detail_ids
UNION ALL
SELECT 'purchase_delivery_plan' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_delivery_plan_ids
UNION ALL
SELECT 'outsource_delivery_receipt' AS table_name, COUNT(*) AS delete_count
FROM tmp_outsource_delivery_receipt_ids
UNION ALL
SELECT 'outsource_delivery_company_confirm' AS table_name, COUNT(*) AS delete_count
FROM tmp_outsource_delivery_company_confirm_ids
UNION ALL
SELECT 'purchase_virtual_stock_flow' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_virtual_stock_flow_ids
UNION ALL
SELECT 'purchase_supplier_delivery' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_delivery_ids
UNION ALL
SELECT 'purchase_supplier_delivery_detail' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_delivery_detail_ids
UNION ALL
SELECT 'purchase_supplier_delivery_change_log' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_delivery_change_log_ids
UNION ALL
SELECT 'purchase_supplier_delivery_modify_request' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_delivery_modify_request_ids
UNION ALL
SELECT 'purchase_supplier_delivery_exception' AS table_name, COUNT(*) AS delete_count
FROM public.purchase_supplier_delivery_exception
UNION ALL
SELECT 'purchase_supplier_arrival_confirm' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_arrival_confirm_ids
UNION ALL
SELECT 'purchase_supplier_arrival_confirm_detail' AS table_name, COUNT(*) AS delete_count
FROM public.purchase_supplier_arrival_confirm_detail
UNION ALL
SELECT 'purchase_direct_delivery' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_direct_delivery_ids
UNION ALL
SELECT 'purchase_direct_delivery_confirm' AS table_name, COUNT(*) AS delete_count
FROM public.purchase_direct_delivery_confirm
UNION ALL
SELECT 'purchase_supplier_return' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_supplier_return_ids
UNION ALL
SELECT 'purchase_supplier_return_detail' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_supplier_return_detail_ids
UNION ALL
SELECT 'purchase_supplier_ai_dispatch' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_supplier_ai_dispatch_ids
UNION ALL
SELECT 'purchase_supplier_ai_message' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_supplier_ai_message_ids
UNION ALL
SELECT 'purchase_supplier_ai_conversation_index' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_supplier_ai_conversation_ids
UNION ALL
SELECT 'purchase_reject_transfer_task' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_reject_transfer_task_ids
UNION ALL
SELECT 'purchase_reject_transfer_task_detail' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_reject_transfer_task_detail_ids
UNION ALL
SELECT 'design_order_draft' AS table_name, COUNT(*) AS delete_count
FROM tmp_design_order_draft_ids
UNION ALL
SELECT 'design_upload_session[design-order-draft-linked]' AS table_name, COUNT(*) AS delete_count
FROM tmp_design_upload_session_ids
UNION ALL
SELECT 'wf_process_instance[purchase_request]' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_request_workflow_instance_ids
UNION ALL
SELECT 'wf_todo_task[purchase_request]' AS table_name, COUNT(*) AS delete_count
FROM public.wf_todo_task
WHERE business_type = 'purchase_request'
UNION ALL
SELECT 'wf_approval_record[purchase_request]' AS table_name, COUNT(*) AS delete_count
FROM public.wf_approval_record
WHERE instance_id IN (SELECT id FROM tmp_purchase_request_workflow_instance_ids)
UNION ALL
SELECT 'sys_notice[purchase_request]' AS table_name, COUNT(*) AS delete_count
FROM tmp_purchase_request_notice_ids
UNION ALL
SELECT 'material_inbound_detail[purchase-linked]' AS table_name, COUNT(*) AS delete_count
FROM tmp_material_inbound_detail_ids
UNION ALL
SELECT 'material_inbound[empty-after-cleanup]' AS table_name, COUNT(*) AS delete_count
FROM tmp_material_inbound_ids_to_delete
UNION ALL
SELECT 'wf_process_instance[material_inbound-empty]' AS table_name, COUNT(*) AS delete_count
FROM tmp_material_inbound_workflow_instance_ids
UNION ALL
SELECT 'wf_todo_task[material_inbound-empty]' AS table_name, COUNT(*) AS delete_count
FROM public.wf_todo_task
WHERE business_type = 'material_inbound'
  AND business_id IN (SELECT id FROM tmp_material_inbound_ids_to_delete)
UNION ALL
SELECT 'wf_approval_record[material_inbound-empty]' AS table_name, COUNT(*) AS delete_count
FROM public.wf_approval_record
WHERE instance_id IN (SELECT id FROM tmp_material_inbound_workflow_instance_ids)
UNION ALL
SELECT 'sys_notice[material_inbound-empty]' AS table_name, COUNT(*) AS delete_count
FROM tmp_material_inbound_notice_ids
ORDER BY table_name;

-- Cleanup workflow and notice residue for purchase requests.
DELETE FROM public.sys_notice_read
WHERE notice_id IN (SELECT notice_id FROM tmp_purchase_request_notice_ids);

DELETE FROM public.sys_notice
WHERE notice_id IN (SELECT notice_id FROM tmp_purchase_request_notice_ids);

DELETE FROM public.wf_todo_task
WHERE business_type = 'purchase_request';

DELETE FROM public.wf_approval_record
WHERE instance_id IN (SELECT id FROM tmp_purchase_request_workflow_instance_ids);

DELETE FROM public.wf_process_instance
WHERE business_type = 'purchase_request';

-- Cleanup workflow and notice residue for inbound headers that become empty after procurement cleanup.
DELETE FROM public.sys_notice_read
WHERE notice_id IN (SELECT notice_id FROM tmp_material_inbound_notice_ids);

DELETE FROM public.sys_notice
WHERE notice_id IN (SELECT notice_id FROM tmp_material_inbound_notice_ids);

DELETE FROM public.wf_todo_task
WHERE business_type = 'material_inbound'
  AND business_id IN (SELECT id FROM tmp_material_inbound_ids_to_delete);

DELETE FROM public.wf_approval_record
WHERE instance_id IN (SELECT id FROM tmp_material_inbound_workflow_instance_ids);

DELETE FROM public.wf_process_instance
WHERE business_type = 'material_inbound'
  AND business_id IN (SELECT id FROM tmp_material_inbound_ids_to_delete);

-- Cleanup runtime procurement facts from leaves to heads.
DELETE FROM public.purchase_supplier_ai_message
WHERE id IN (SELECT id FROM tmp_purchase_supplier_ai_message_ids);

DELETE FROM public.purchase_supplier_ai_conversation_index
WHERE id IN (SELECT id FROM tmp_purchase_supplier_ai_conversation_ids);

DELETE FROM public.purchase_supplier_ai_dispatch
WHERE id IN (SELECT id FROM tmp_purchase_supplier_ai_dispatch_ids);

DELETE FROM public.purchase_reject_transfer_task_detail
WHERE id IN (SELECT id FROM tmp_purchase_reject_transfer_task_detail_ids);

DELETE FROM public.purchase_reject_transfer_task
WHERE id IN (SELECT id FROM tmp_purchase_reject_transfer_task_ids);

DELETE FROM public.purchase_virtual_stock_flow
WHERE id IN (SELECT id FROM tmp_purchase_virtual_stock_flow_ids);

DELETE FROM public.outsource_delivery_company_confirm
WHERE id IN (SELECT id FROM tmp_outsource_delivery_company_confirm_ids);

DELETE FROM public.outsource_delivery_receipt
WHERE id IN (SELECT id FROM tmp_outsource_delivery_receipt_ids);

DELETE FROM public.purchase_supplier_arrival_confirm_detail
WHERE arrival_confirm_id IN (SELECT id FROM tmp_purchase_arrival_confirm_ids);

DELETE FROM public.purchase_supplier_arrival_confirm
WHERE id IN (SELECT id FROM tmp_purchase_arrival_confirm_ids);

DELETE FROM public.purchase_supplier_delivery_exception
WHERE delivery_id IN (SELECT id FROM tmp_purchase_delivery_ids)
   OR delivery_detail_id IN (SELECT id FROM tmp_purchase_delivery_detail_ids)
   OR purchase_order_id IN (SELECT id FROM tmp_purchase_order_ids)
   OR purchase_order_detail_id IN (SELECT id FROM tmp_purchase_order_detail_ids);

DELETE FROM public.purchase_supplier_delivery_change_log
WHERE id IN (SELECT id FROM tmp_purchase_delivery_change_log_ids);

DELETE FROM public.purchase_supplier_delivery_modify_request
WHERE id IN (SELECT id FROM tmp_purchase_delivery_modify_request_ids);

DELETE FROM public.purchase_supplier_delivery_detail
WHERE id IN (SELECT id FROM tmp_purchase_delivery_detail_ids);

DELETE FROM public.purchase_supplier_delivery
WHERE id IN (SELECT id FROM tmp_purchase_delivery_ids);

DELETE FROM public.purchase_direct_delivery_confirm
WHERE direct_delivery_id IN (SELECT id FROM tmp_purchase_direct_delivery_ids);

DELETE FROM public.purchase_direct_delivery
WHERE id IN (SELECT id FROM tmp_purchase_direct_delivery_ids);

DELETE FROM public.purchase_delivery_plan
WHERE id IN (SELECT id FROM tmp_purchase_delivery_plan_ids);

DELETE FROM public.purchase_supplier_return_detail
WHERE id IN (SELECT id FROM tmp_purchase_supplier_return_detail_ids);

DELETE FROM public.purchase_supplier_return
WHERE id IN (SELECT id FROM tmp_purchase_supplier_return_ids);

DELETE FROM public.material_inbound_detail
WHERE id IN (SELECT id FROM tmp_material_inbound_detail_ids);

DELETE FROM public.material_inbound i
WHERE i.id IN (SELECT id FROM tmp_material_inbound_ids_to_delete)
  AND NOT EXISTS (
      SELECT 1
      FROM public.material_inbound_detail d
      WHERE d.inbound_id = i.id
  );

DELETE FROM public.purchase_order_detail
WHERE id IN (SELECT id FROM tmp_purchase_order_detail_ids);

DELETE FROM public.purchase_order
WHERE id IN (SELECT id FROM tmp_purchase_order_ids);

DELETE FROM public.purchase_request_group_supplier_candidate
WHERE split_group_id IN (SELECT id FROM tmp_purchase_split_group_ids)
   OR request_id IN (SELECT id FROM tmp_purchase_request_ids);

DELETE FROM public.purchase_request_split_group_detail
WHERE group_id IN (SELECT id FROM tmp_purchase_split_group_ids)
   OR request_detail_id IN (SELECT id FROM tmp_purchase_request_detail_ids);

DELETE FROM public.purchase_request_split_group
WHERE id IN (SELECT id FROM tmp_purchase_split_group_ids);

DELETE FROM public.purchase_request_supplier_decision
WHERE request_id IN (SELECT id FROM tmp_purchase_request_ids)
   OR request_detail_id IN (SELECT id FROM tmp_purchase_request_detail_ids);

UPDATE public.scrap_inventory s
SET available_quantity = COALESCE(s.available_quantity, 0) + COALESCE(r.release_quantity, 0),
    reserved_quantity = GREATEST(0, COALESCE(s.reserved_quantity, 0) - COALESCE(r.release_quantity, 0)),
    status = CASE
        WHEN COALESCE(s.available_quantity, 0) + COALESCE(r.release_quantity, 0) > 0 THEN 'available'
        ELSE s.status
    END,
    updated_at = now()
FROM tmp_purchase_request_detail_scrap_decision_release r
WHERE s.id = r.scrap_inventory_id;

DELETE FROM public.scrap_inventory_flow
WHERE business_type = 'purchase_request_detail'
  AND business_id IN (SELECT id FROM tmp_purchase_request_detail_ids);

DELETE FROM public.purchase_request_detail_scrap_decision
WHERE id IN (SELECT id FROM tmp_purchase_request_detail_scrap_decision_ids);

DELETE FROM public.purchase_request_detail
WHERE id IN (SELECT id FROM tmp_purchase_request_detail_ids);

DELETE FROM public.purchase_request
WHERE id IN (SELECT id FROM tmp_purchase_request_ids);

DELETE FROM public.design_order_draft
WHERE id IN (SELECT id FROM tmp_design_order_draft_ids);

DELETE FROM public.design_upload_session
WHERE id IN (SELECT id FROM tmp_design_upload_session_ids);

COMMIT;
