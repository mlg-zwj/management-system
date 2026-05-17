insert into contract (
    id, contract_no, contract_type, supplier_id, supplier_name, contract_name,
    contract_amount, sign_date, latest_delivery_date, status, created_by, created_by_name, created_at, is_deleted
) values
    (-910001, 'TW-HT-001', 1, -1, 'risk-test-customer', 'risk warning test contract', 100000, now() - interval '30 day', now() + interval '20 day', 2, -1, 'risk-test', now(), 0),
    (-910002, 'TW-HT-002', 1, -1, 'risk-test-customer', 'risk warning normal contract', 100000, now() - interval '30 day', now() + interval '30 day', 2, -1, 'risk-test', now(), 0);

insert into project (
    id, project_no, project_name, project_type, contract_id, contract_no,
    status, start_date, end_date, created_by, created_at, is_deleted
) values
    (-910101, 'TW-PRJ-001', 'risk warning test project', 1, -910001, 'TW-HT-001', 2, now() - interval '20 day', now() + interval '10 day', -1, now(), 0),
    (-910102, 'TW-PRJ-002', 'risk warning normal project', 1, -910002, 'TW-HT-002', 2, now() - interval '20 day', now() + interval '20 day', -1, now(), 0);

insert into mold (
    id, mold_no, mold_name, project_id, project_no, quantity, completed_quantity,
    material_complete, part_complete, status, planned_start_time, planned_end_time,
    assembly_status, is_complete, created_at, is_deleted, created_by
) values
    (-910201, 'TW-MOLD-001', 'risk warning test mold', -910101, 'TW-PRJ-001', 1, 0, 0, 0, 'machining', now() - interval '15 day', now() + interval '10 day', 0, 0, now(), 0, -1),
    (-910202, 'TW-MOLD-002', 'risk warning normal mold', -910102, 'TW-PRJ-002', 1, 1, 1, 1, 'completed', now() - interval '15 day', now() + interval '10 day', 2, 1, now(), 0, -1);

insert into part (
    id, part_no, part_name, mold_id, mold_no, quantity, completed_quantity, status, created_at, is_deleted, created_by
) values
    (-910301, 'TW-PART-PROD', 'production diagnostic test part', -910201, 'TW-MOLD-001', 1, 0, 'machining', now(), 0, -1),
    (-910311, 'TW-PART-WH-001', 'warehouse not allocated test part', -910201, 'TW-MOLD-001', 1, 0, 'machining', now(), 0, -1),
    (-910312, 'TW-PART-WH-002', 'warehouse not reserved test part', -910201, 'TW-MOLD-001', 1, 0, 'machining', now(), 0, -1),
    (-910313, 'TW-PART-WH-003', 'warehouse not issued test part', -910201, 'TW-MOLD-001', 1, 0, 'machining', now(), 0, -1),
    (-910314, 'TW-PART-WH-004', 'warehouse issued insufficient test part', -910201, 'TW-MOLD-001', 1, 0, 'machining', now(), 0, -1),
    (-910303, 'TW-PART-EX', 'exception diagnostic test part', -910201, 'TW-MOLD-001', 1, 0, 'machining', now(), 0, -1),
    (-910304, 'TW-PART-NORMAL', 'normal diagnostic test part', -910202, 'TW-MOLD-002', 1, 1, 'completed', now(), 0, -1);

insert into work_order (
    id, order_no, project_no, mold_id, mold_no, mold_name, part_id, part_no, part_name,
    plan_quantity, completed_quantity, qualified_quantity, unqualified_quantity,
    status, plan_start_time, plan_end_time, required_end_time,
    schedule_status, abnormal_status, reschedule_request_status,
    created_at, is_deleted, created_by
) values
    (-910401, 'TW-WO-PROD-001', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910301, 'TW-PART-PROD', 'production diagnostic test part', 1, 0, 0, 0, 0, now(), now() + interval '2 day', now() + interval '2 day', 1, 0, 0, now(), 0, -1),
    (-910402, 'TW-WO-PROD-002', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910301, 'TW-PART-PROD', 'production diagnostic test part', 1, 0, 0, 0, 0, now() - interval '5 day', now() - interval '2 day', now() - interval '2 day', 1, 0, 0, now(), 0, -1),
    (-910403, 'TW-WO-PROD-003', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910301, 'TW-PART-PROD', 'production diagnostic test part', 1, 0, 0, 0, 2, now() - interval '1 day', now() + interval '3 day', now() + interval '3 day', 1, 0, 0, now(), 0, -1),
    (-910411, 'TW-WO-WH-001', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910311, 'TW-PART-WH-001', 'warehouse not allocated test part', 1, 0, 0, 0, 1, now(), now() + interval '3 day', now() + interval '3 day', 1, 0, 0, now(), 0, -1),
    (-910412, 'TW-WO-WH-002', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910312, 'TW-PART-WH-002', 'warehouse not reserved test part', 1, 0, 0, 0, 1, now(), now() + interval '3 day', now() + interval '3 day', 1, 0, 0, now(), 0, -1),
    (-910413, 'TW-WO-WH-003', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910313, 'TW-PART-WH-003', 'warehouse not issued test part', 1, 0, 0, 0, 1, now(), now() + interval '3 day', now() + interval '3 day', 1, 0, 0, now(), 0, -1),
    (-910414, 'TW-WO-WH-004', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910314, 'TW-PART-WH-004', 'warehouse issued insufficient test part', 1, 0, 0, 0, 1, now(), now() + interval '3 day', now() + interval '3 day', 1, 0, 0, now(), 0, -1),
    (-910421, 'TW-WO-EX-001', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910303, 'TW-PART-EX', 'exception diagnostic test part', 1, 0, 0, 0, 2, now(), now() + interval '3 day', now() + interval '3 day', 1, 1, 0, now(), 0, -1),
    (-910422, 'TW-WO-EX-002', 'TW-PRJ-001', -910201, 'TW-MOLD-001', 'risk warning test mold', -910303, 'TW-PART-EX', 'exception diagnostic test part', 1, 0, 0, 0, 4, now(), now() + interval '3 day', now() + interval '3 day', 1, 4, 1, now(), 0, -1),
    (-910431, 'TW-WO-NORMAL-001', 'TW-PRJ-002', -910202, 'TW-MOLD-002', 'risk warning normal mold', -910304, 'TW-PART-NORMAL', 'normal diagnostic test part', 1, 1, 1, 0, 3, now() - interval '3 day', now() - interval '1 day', now() + interval '5 day', 1, 0, 0, now(), 0, -1);

insert into material_requirement (
    id, mold_id, part_id, scope_type, source_type, source_job_id,
    board_part_code, board_part_name, material_id, material_no, material_name,
    material_specification, unit, quantity, created_by, created_at, is_deleted
) values
    (-910501, -910201, -910311, 'part', 'risk_warning_test', 'TW-RISK-WH-001', 'TW-PART-WH-001', 'warehouse not allocated test part', -910601, 'TW-MAT-001', 'risk test material A', '100x100x20', 'piece', 2, -1, now(), 0),
    (-910502, -910201, -910312, 'part', 'risk_warning_test', 'TW-RISK-WH-002', 'TW-PART-WH-002', 'warehouse not reserved test part', -910601, 'TW-MAT-001', 'risk test material A', '100x100x20', 'piece', 2, -1, now(), 0),
    (-910503, -910201, -910313, 'part', 'risk_warning_test', 'TW-RISK-WH-003', 'TW-PART-WH-003', 'warehouse not issued test part', -910601, 'TW-MAT-001', 'risk test material A', '100x100x20', 'piece', 2, -1, now(), 0),
    (-910504, -910201, -910314, 'part', 'risk_warning_test', 'TW-RISK-WH-004', 'TW-PART-WH-004', 'warehouse issued insufficient test part', -910601, 'TW-MAT-001', 'risk test material A', '100x100x20', 'piece', 2, -1, now(), 0),
    (-910505, -910202, -910304, 'part', 'risk_warning_test', 'TW-RISK-NORMAL-001', 'TW-PART-NORMAL', 'normal diagnostic test part', -910602, 'TW-MAT-002', 'risk test material B', '100x100x20', 'piece', 1, -1, now(), 0);

insert into inbound_allocation (
    id, inbound_id, inbound_no, inbound_detail_id, source_type, material_requirement_id,
    material_id, material_no, material_name, specification, unit, allocated_quantity,
    mold_id, mold_no, mold_name, part_id, part_name, batch_no, status, created_at, created_by
) values
    (-910511, -910701, 'TW-IN-WH-002', -910711, 'risk_warning_test', -910502, -910601, 'TW-MAT-001', 'risk test material A', '100x100x20', 'piece', 2, -910201, 'TW-MOLD-001', 'risk warning test mold', -910312, 'warehouse not reserved test part', 'TW-BATCH-002', 0, now(), -1),
    (-910512, -910702, 'TW-IN-WH-003', -910712, 'risk_warning_test', -910503, -910601, 'TW-MAT-001', 'risk test material A', '100x100x20', 'piece', 2, -910201, 'TW-MOLD-001', 'risk warning test mold', -910313, 'warehouse not issued test part', 'TW-BATCH-003', 0, now(), -1),
    (-910513, -910703, 'TW-IN-WH-004', -910713, 'risk_warning_test', -910504, -910601, 'TW-MAT-001', 'risk test material A', '100x100x20', 'piece', 2, -910201, 'TW-MOLD-001', 'risk warning test mold', -910314, 'warehouse issued insufficient test part', 'TW-BATCH-004', 1, now(), -1),
    (-910514, -910704, 'TW-IN-NORMAL-001', -910714, 'risk_warning_test', -910505, -910602, 'TW-MAT-002', 'risk test material B', '100x100x20', 'piece', 1, -910202, 'TW-MOLD-002', 'risk warning normal mold', -910304, 'normal diagnostic test part', 'TW-BATCH-NORMAL', 1, now(), -1);

insert into work_order_material_reservation (
    id, work_order_id, order_no, project_no, mold_id, mold_no, part_id, part_no,
    inbound_allocation_id, material_requirement_id, material_id, material_no, material_name,
    reserved_quantity, released_quantity, reservation_status, created_at, is_deleted, created_by
) values
    (-910521, -910413, 'TW-WO-WH-003', 'TW-PRJ-001', -910201, 'TW-MOLD-001', -910313, 'TW-PART-WH-003', -910512, -910503, -910601, 'TW-MAT-001', 'risk test material A', 2, 0, 0, now(), 0, -1),
    (-910522, -910414, 'TW-WO-WH-004', 'TW-PRJ-001', -910201, 'TW-MOLD-001', -910314, 'TW-PART-WH-004', -910513, -910504, -910601, 'TW-MAT-001', 'risk test material A', 2, 0, 0, now(), 0, -1),
    (-910523, -910431, 'TW-WO-NORMAL-001', 'TW-PRJ-002', -910202, 'TW-MOLD-002', -910304, 'TW-PART-NORMAL', -910514, -910505, -910602, 'TW-MAT-002', 'risk test material B', 1, 0, 0, now(), 0, -1);

insert into material_outbound_detail (
    id, outbound_id, outbound_no, material_id, material_no, material_name,
    batch_no, available_quantity, outbound_quantity, work_order_id, reservation_id,
    inbound_allocation_id, source_business_type, source_business_id, updated_at
) values
    (-910531, -910801, 'TW-MO-WH-004', -910601, 'TW-MAT-001', 'risk test material A', 'TW-BATCH-004', 2, 1, -910414, -910522, -910513, 'work_order', -910414, now()),
    (-910532, -910802, 'TW-MO-NORMAL-001', -910602, 'TW-MAT-002', 'risk test material B', 'TW-BATCH-NORMAL', 1, 1, -910431, -910523, -910514, 'work_order', -910431, now());

insert into repair_order (
    id, repair_no, target_level, project_id, mold_id, part_id, source_type, source_id,
    abnormal_stage, abnormal_type, abnormal_desc, priority, repair_level, status,
    current_node, submit_time, plan_deadline, created_at, is_deleted, created_by
) values
    (-910541, 'TW-RP-001', 3, -910101, -910201, -910303, 'work_order', -910421, 3, 'risk-test', 'risk test repair order open', 1, 1, 3, 'repairing', now() - interval '1 day', now() + interval '2 day', now(), 0, -1);

update work_order
set repair_order_id = -910541,
    repair_order_no = 'TW-RP-001'
where id = -910421;

insert into production_exception (
    id, type, level, work_order_id, work_id, part_id, affected_resource,
    description, handle_type, status, created_at, source, lastmodified
) values
    (-910551, 'quality', 'warning', -910421, 'TW-WO-EX-001', 'TW-PART-EX', 'risk-test-device', 'risk test production exception open', 'repair', 'open', now(), 'risk_warning_test', now());
