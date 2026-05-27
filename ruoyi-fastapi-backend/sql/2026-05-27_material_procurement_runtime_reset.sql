BEGIN;

-- Goal:
-- Reset the material procurement execution chain while preserving molds, parts, BOM, users and system config.
-- This script clears runtime material / procurement records and their direct workflow / notice residue.

-- Runtime procurement identifiers.
CREATE TEMP TABLE tmp_purchase_request_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_request;

CREATE TEMP TABLE tmp_purchase_request_detail_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_request_detail;

CREATE TEMP TABLE tmp_purchase_split_group_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_request_split_group;

CREATE TEMP TABLE tmp_purchase_order_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_order;

CREATE TEMP TABLE tmp_purchase_order_detail_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_order_detail;

CREATE TEMP TABLE tmp_purchase_delivery_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_supplier_delivery;

CREATE TEMP TABLE tmp_purchase_delivery_detail_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_supplier_delivery_detail;

CREATE TEMP TABLE tmp_purchase_arrival_confirm_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_supplier_arrival_confirm;

CREATE TEMP TABLE tmp_purchase_direct_delivery_ids ON COMMIT DROP AS
SELECT id FROM public.purchase_direct_delivery;

-- Material runtime identifiers.
CREATE TEMP TABLE tmp_material_ids ON COMMIT DROP AS
SELECT id FROM public.material;

CREATE TEMP TABLE tmp_material_requirement_ids ON COMMIT DROP AS
SELECT id FROM public.material_requirement;

CREATE TEMP TABLE tmp_material_batch_ids ON COMMIT DROP AS
SELECT id FROM public.material_batch;

CREATE TEMP TABLE tmp_material_inbound_ids ON COMMIT DROP AS
SELECT id FROM public.material_inbound;

CREATE TEMP TABLE tmp_material_inbound_detail_ids ON COMMIT DROP AS
SELECT id FROM public.material_inbound_detail;

CREATE TEMP TABLE tmp_inbound_allocation_ids ON COMMIT DROP AS
SELECT id FROM public.inbound_allocation;

CREATE TEMP TABLE tmp_work_order_material_reservation_ids ON COMMIT DROP AS
SELECT id FROM public.work_order_material_reservation;

-- Workflow and notice residue.
CREATE TEMP TABLE tmp_purchase_request_workflow_instance_ids ON COMMIT DROP AS
SELECT id
FROM public.wf_process_instance
WHERE business_type = 'purchase_request';

CREATE TEMP TABLE tmp_material_inbound_workflow_instance_ids ON COMMIT DROP AS
SELECT id
FROM public.wf_process_instance
WHERE business_type = 'material_inbound';

CREATE TEMP TABLE tmp_purchase_request_notice_ids ON COMMIT DROP AS
SELECT notice_id
FROM public.sys_notice
WHERE remark LIKE '%"bt":"purchase_request"%';

CREATE TEMP TABLE tmp_material_inbound_notice_ids ON COMMIT DROP AS
SELECT notice_id
FROM public.sys_notice
WHERE remark LIKE '%"bt":"material_inbound"%';

-- Preview counts.
SELECT 'inbound_allocation' AS table_name, COUNT(*) AS delete_count FROM tmp_inbound_allocation_ids
UNION ALL
SELECT 'material', COUNT(*) FROM tmp_material_ids
UNION ALL
SELECT 'material_batch', COUNT(*) FROM tmp_material_batch_ids
UNION ALL
SELECT 'material_inbound', COUNT(*) FROM tmp_material_inbound_ids
UNION ALL
SELECT 'material_inbound_detail', COUNT(*) FROM tmp_material_inbound_detail_ids
UNION ALL
SELECT 'material_requirement', COUNT(*) FROM tmp_material_requirement_ids
UNION ALL
SELECT 'purchase_direct_delivery', COUNT(*) FROM tmp_purchase_direct_delivery_ids
UNION ALL
SELECT 'purchase_direct_delivery_confirm', COUNT(*) FROM public.purchase_direct_delivery_confirm
UNION ALL
SELECT 'purchase_order', COUNT(*) FROM tmp_purchase_order_ids
UNION ALL
SELECT 'purchase_order_detail', COUNT(*) FROM tmp_purchase_order_detail_ids
UNION ALL
SELECT 'purchase_request', COUNT(*) FROM tmp_purchase_request_ids
UNION ALL
SELECT 'purchase_request_detail', COUNT(*) FROM tmp_purchase_request_detail_ids
UNION ALL
SELECT 'purchase_request_group_supplier_candidate', COUNT(*) FROM public.purchase_request_group_supplier_candidate
UNION ALL
SELECT 'purchase_request_split_group', COUNT(*) FROM tmp_purchase_split_group_ids
UNION ALL
SELECT 'purchase_request_split_group_detail', COUNT(*) FROM public.purchase_request_split_group_detail
UNION ALL
SELECT 'purchase_request_supplier_decision', COUNT(*) FROM public.purchase_request_supplier_decision
UNION ALL
SELECT 'purchase_supplier_arrival_confirm', COUNT(*) FROM tmp_purchase_arrival_confirm_ids
UNION ALL
SELECT 'purchase_supplier_arrival_confirm_detail', COUNT(*) FROM public.purchase_supplier_arrival_confirm_detail
UNION ALL
SELECT 'purchase_supplier_delivery', COUNT(*) FROM tmp_purchase_delivery_ids
UNION ALL
SELECT 'purchase_supplier_delivery_detail', COUNT(*) FROM tmp_purchase_delivery_detail_ids
UNION ALL
SELECT 'purchase_supplier_delivery_exception', COUNT(*) FROM public.purchase_supplier_delivery_exception
UNION ALL
SELECT 'sys_notice[material_inbound]', COUNT(*) FROM tmp_material_inbound_notice_ids
UNION ALL
SELECT 'sys_notice[purchase_request]', COUNT(*) FROM tmp_purchase_request_notice_ids
UNION ALL
SELECT 'wf_approval_record[material_inbound]', COUNT(*) FROM public.wf_approval_record WHERE instance_id IN (SELECT id FROM tmp_material_inbound_workflow_instance_ids)
UNION ALL
SELECT 'wf_approval_record[purchase_request]', COUNT(*) FROM public.wf_approval_record WHERE instance_id IN (SELECT id FROM tmp_purchase_request_workflow_instance_ids)
UNION ALL
SELECT 'wf_process_instance[material_inbound]', COUNT(*) FROM tmp_material_inbound_workflow_instance_ids
UNION ALL
SELECT 'wf_process_instance[purchase_request]', COUNT(*) FROM tmp_purchase_request_workflow_instance_ids
UNION ALL
SELECT 'wf_todo_task[material_inbound]', COUNT(*) FROM public.wf_todo_task WHERE business_type = 'material_inbound'
UNION ALL
SELECT 'wf_todo_task[purchase_request]', COUNT(*) FROM public.wf_todo_task WHERE business_type = 'purchase_request'
UNION ALL
SELECT 'work_order_material_reservation', COUNT(*) FROM tmp_work_order_material_reservation_ids
ORDER BY table_name;

-- Workflow / notice cleanup.
DELETE FROM public.sys_notice_read
WHERE notice_id IN (
    SELECT notice_id FROM tmp_purchase_request_notice_ids
    UNION
    SELECT notice_id FROM tmp_material_inbound_notice_ids
);

DELETE FROM public.sys_notice
WHERE notice_id IN (
    SELECT notice_id FROM tmp_purchase_request_notice_ids
    UNION
    SELECT notice_id FROM tmp_material_inbound_notice_ids
);

DELETE FROM public.wf_todo_task
WHERE business_type IN ('purchase_request', 'material_inbound');

DELETE FROM public.wf_approval_record
WHERE instance_id IN (
    SELECT id FROM tmp_purchase_request_workflow_instance_ids
    UNION
    SELECT id FROM tmp_material_inbound_workflow_instance_ids
);

DELETE FROM public.wf_process_instance
WHERE business_type IN ('purchase_request', 'material_inbound');

-- Runtime leaf cleanup.
DELETE FROM public.purchase_supplier_arrival_confirm_detail
WHERE arrival_confirm_id IN (SELECT id FROM tmp_purchase_arrival_confirm_ids);

DELETE FROM public.purchase_supplier_arrival_confirm
WHERE id IN (SELECT id FROM tmp_purchase_arrival_confirm_ids);

DELETE FROM public.purchase_supplier_delivery_exception
WHERE delivery_id IN (SELECT id FROM tmp_purchase_delivery_ids)
   OR delivery_detail_id IN (SELECT id FROM tmp_purchase_delivery_detail_ids)
   OR purchase_order_id IN (SELECT id FROM tmp_purchase_order_ids)
   OR purchase_order_detail_id IN (SELECT id FROM tmp_purchase_order_detail_ids);

DELETE FROM public.purchase_supplier_delivery_detail
WHERE id IN (SELECT id FROM tmp_purchase_delivery_detail_ids);

DELETE FROM public.purchase_supplier_delivery
WHERE id IN (SELECT id FROM tmp_purchase_delivery_ids);

DELETE FROM public.purchase_direct_delivery_confirm
WHERE direct_delivery_id IN (SELECT id FROM tmp_purchase_direct_delivery_ids);

DELETE FROM public.purchase_direct_delivery
WHERE id IN (SELECT id FROM tmp_purchase_direct_delivery_ids);

DELETE FROM public.work_order_material_reservation
WHERE id IN (SELECT id FROM tmp_work_order_material_reservation_ids);

DELETE FROM public.inbound_allocation
WHERE id IN (SELECT id FROM tmp_inbound_allocation_ids);

DELETE FROM public.material_batch
WHERE id IN (SELECT id FROM tmp_material_batch_ids);

DELETE FROM public.material_inbound_detail
WHERE id IN (SELECT id FROM tmp_material_inbound_detail_ids);

DELETE FROM public.material_inbound
WHERE id IN (SELECT id FROM tmp_material_inbound_ids);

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

DELETE FROM public.purchase_request_detail
WHERE id IN (SELECT id FROM tmp_purchase_request_detail_ids);

DELETE FROM public.purchase_request
WHERE id IN (SELECT id FROM tmp_purchase_request_ids);

DELETE FROM public.material_requirement
WHERE id IN (SELECT id FROM tmp_material_requirement_ids);

DELETE FROM public.material
WHERE id IN (SELECT id FROM tmp_material_ids);

COMMIT;
