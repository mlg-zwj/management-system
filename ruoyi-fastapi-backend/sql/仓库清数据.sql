BEGIN;

-- Goal:
-- Clear warehouse runtime data and material master/detail data.
-- Preserved examples: warehouse, material_density, purchase, mold, part, work_order,
-- scrap_inventory and scrap_inventory_flow.
-- Cleared examples: material, material_requirement, inbound, batch, allocation, material check,
-- outbound, reservations, stock flows and part inventory.

CREATE TEMP TABLE tmp_material_ids ON COMMIT DROP AS
SELECT id FROM public.material;

CREATE TEMP TABLE tmp_material_requirement_ids ON COMMIT DROP AS
SELECT id FROM public.material_requirement;

CREATE TEMP TABLE tmp_material_requirement_part_link_ids ON COMMIT DROP AS
SELECT id FROM public.material_requirement_part_link;

CREATE TEMP TABLE tmp_material_supplier_ids ON COMMIT DROP AS
SELECT id FROM public.material_supplier;

CREATE TEMP TABLE tmp_material_inbound_ids ON COMMIT DROP AS
SELECT id FROM public.material_inbound;

CREATE TEMP TABLE tmp_material_inbound_detail_ids ON COMMIT DROP AS
SELECT id FROM public.material_inbound_detail;

CREATE TEMP TABLE tmp_material_batch_ids ON COMMIT DROP AS
SELECT id FROM public.material_batch;

CREATE TEMP TABLE tmp_material_stock_flow_ids ON COMMIT DROP AS
SELECT id FROM public.material_stock_flow;

CREATE TEMP TABLE tmp_inbound_allocation_ids ON COMMIT DROP AS
SELECT id FROM public.inbound_allocation;

CREATE TEMP TABLE tmp_material_check_record_ids ON COMMIT DROP AS
SELECT id FROM public.material_check_record;

CREATE TEMP TABLE tmp_material_check_detail_ids ON COMMIT DROP AS
SELECT id FROM public.material_check_detail;

CREATE TEMP TABLE tmp_material_outbound_ids ON COMMIT DROP AS
SELECT id FROM public.material_outbound;

CREATE TEMP TABLE tmp_material_outbound_detail_ids ON COMMIT DROP AS
SELECT id FROM public.material_outbound_detail;

CREATE TEMP TABLE tmp_work_order_material_reservation_ids ON COMMIT DROP AS
SELECT id FROM public.work_order_material_reservation;

CREATE TEMP TABLE tmp_work_order_material_action_ids ON COMMIT DROP AS
SELECT id FROM public.work_order_material_action;

CREATE TEMP TABLE tmp_part_inventory_ids ON COMMIT DROP AS
SELECT id FROM public.part_inventory;

CREATE TEMP TABLE tmp_part_inventory_flow_ids ON COMMIT DROP AS
SELECT id FROM public.part_inventory_flow;

CREATE TEMP TABLE tmp_part_inventory_outbound_ids ON COMMIT DROP AS
SELECT id FROM public.part_inventory_outbound;

CREATE TEMP TABLE tmp_part_inventory_outbound_item_ids ON COMMIT DROP AS
SELECT id FROM public.part_inventory_outbound_item;

CREATE TEMP TABLE tmp_material_inbound_workflow_instance_ids ON COMMIT DROP AS
SELECT id
FROM public.wf_process_instance
WHERE business_type = 'material_inbound';

CREATE TEMP TABLE tmp_material_inbound_notice_ids ON COMMIT DROP AS
SELECT notice_id
FROM public.sys_notice
WHERE remark LIKE '%"bt":"material_inbound"%';

-- Preview counts before deletion.
SELECT 'inbound_allocation' AS table_name, COUNT(*) AS delete_count FROM tmp_inbound_allocation_ids
UNION ALL
SELECT 'material', COUNT(*) FROM tmp_material_ids
UNION ALL
SELECT 'material_batch', COUNT(*) FROM tmp_material_batch_ids
UNION ALL
SELECT 'material_check_detail', COUNT(*) FROM tmp_material_check_detail_ids
UNION ALL
SELECT 'material_check_record', COUNT(*) FROM tmp_material_check_record_ids
UNION ALL
SELECT 'material_inbound', COUNT(*) FROM tmp_material_inbound_ids
UNION ALL
SELECT 'material_inbound_detail', COUNT(*) FROM tmp_material_inbound_detail_ids
UNION ALL
SELECT 'material_outbound', COUNT(*) FROM tmp_material_outbound_ids
UNION ALL
SELECT 'material_outbound_detail', COUNT(*) FROM tmp_material_outbound_detail_ids
UNION ALL
SELECT 'material_stock_flow', COUNT(*) FROM tmp_material_stock_flow_ids
UNION ALL
SELECT 'material_requirement', COUNT(*) FROM tmp_material_requirement_ids
UNION ALL
SELECT 'material_requirement_part_link', COUNT(*) FROM tmp_material_requirement_part_link_ids
UNION ALL
SELECT 'material_supplier', COUNT(*) FROM tmp_material_supplier_ids
UNION ALL
SELECT 'part_inventory', COUNT(*) FROM tmp_part_inventory_ids
UNION ALL
SELECT 'part_inventory_flow', COUNT(*) FROM tmp_part_inventory_flow_ids
UNION ALL
SELECT 'part_inventory_outbound', COUNT(*) FROM tmp_part_inventory_outbound_ids
UNION ALL
SELECT 'part_inventory_outbound_item', COUNT(*) FROM tmp_part_inventory_outbound_item_ids
UNION ALL
SELECT 'sys_notice[material_inbound]', COUNT(*) FROM tmp_material_inbound_notice_ids
UNION ALL
SELECT 'wf_approval_record[material_inbound]', COUNT(*) FROM public.wf_approval_record WHERE instance_id IN (SELECT id FROM tmp_material_inbound_workflow_instance_ids)
UNION ALL
SELECT 'wf_process_instance[material_inbound]', COUNT(*) FROM tmp_material_inbound_workflow_instance_ids
UNION ALL
SELECT 'wf_todo_task[material_inbound]', COUNT(*) FROM public.wf_todo_task WHERE business_type = 'material_inbound'
UNION ALL
SELECT 'work_order_material_action', COUNT(*) FROM tmp_work_order_material_action_ids
UNION ALL
SELECT 'work_order_material_reservation', COUNT(*) FROM tmp_work_order_material_reservation_ids
ORDER BY table_name;

-- Workflow / notice residue for inbound approvals.
DELETE FROM public.sys_notice_read
WHERE notice_id IN (SELECT notice_id FROM tmp_material_inbound_notice_ids);

DELETE FROM public.sys_notice
WHERE notice_id IN (SELECT notice_id FROM tmp_material_inbound_notice_ids);

DELETE FROM public.wf_todo_task
WHERE business_type = 'material_inbound';

DELETE FROM public.wf_approval_record
WHERE instance_id IN (SELECT id FROM tmp_material_inbound_workflow_instance_ids);

DELETE FROM public.wf_process_instance
WHERE business_type = 'material_inbound';

-- Warehouse runtime cleanup from leaves to heads.
DELETE FROM public.work_order_material_action
WHERE id IN (SELECT id FROM tmp_work_order_material_action_ids);

DELETE FROM public.part_inventory_outbound_item
WHERE id IN (SELECT id FROM tmp_part_inventory_outbound_item_ids);

DELETE FROM public.part_inventory_outbound
WHERE id IN (SELECT id FROM tmp_part_inventory_outbound_ids);

DELETE FROM public.part_inventory_flow
WHERE id IN (SELECT id FROM tmp_part_inventory_flow_ids);

DELETE FROM public.material_outbound_detail
WHERE id IN (SELECT id FROM tmp_material_outbound_detail_ids);

DELETE FROM public.material_outbound
WHERE id IN (SELECT id FROM tmp_material_outbound_ids);

DELETE FROM public.part_inventory
WHERE id IN (SELECT id FROM tmp_part_inventory_ids);

DELETE FROM public.work_order_material_reservation
WHERE id IN (SELECT id FROM tmp_work_order_material_reservation_ids);

DELETE FROM public.material_stock_flow
WHERE id IN (SELECT id FROM tmp_material_stock_flow_ids);

DELETE FROM public.inbound_allocation
WHERE id IN (SELECT id FROM tmp_inbound_allocation_ids);

DELETE FROM public.material_batch
WHERE id IN (SELECT id FROM tmp_material_batch_ids);

DELETE FROM public.material_inbound_detail
WHERE id IN (SELECT id FROM tmp_material_inbound_detail_ids);

DELETE FROM public.material_inbound
WHERE id IN (SELECT id FROM tmp_material_inbound_ids);

DELETE FROM public.material_check_detail
WHERE id IN (SELECT id FROM tmp_material_check_detail_ids);

DELETE FROM public.material_check_record
WHERE id IN (SELECT id FROM tmp_material_check_record_ids);

DELETE FROM public.material_supplier
WHERE id IN (SELECT id FROM tmp_material_supplier_ids);

DELETE FROM public.material_requirement_part_link
WHERE id IN (SELECT id FROM tmp_material_requirement_part_link_ids);

DELETE FROM public.material_requirement
WHERE id IN (SELECT id FROM tmp_material_requirement_ids);

DELETE FROM public.material
WHERE id IN (SELECT id FROM tmp_material_ids);

COMMIT;
