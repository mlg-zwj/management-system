delete from work_order_material_action where order_no like 'TW-WO-%' or work_order_id between -910999 and -910000;
delete from material_outbound_detail where outbound_no like 'TW-MO-%' or work_order_id between -910999 and -910000;
delete from work_order_material_reservation where order_no like 'TW-WO-%' or work_order_id between -910999 and -910000;
delete from inbound_allocation where inbound_no like 'TW-IN-%' or mold_no like 'TW-MOLD-%';
delete from material_requirement where source_job_id like 'TW-RISK-%' or material_no like 'TW-MAT-%';
delete from production_exception where work_id like 'TW-WO-%' or work_order_id between -910999 and -910000;
delete from repair_order where repair_no like 'TW-RP-%' or source_id between -910999 and -910000;
delete from work_order where order_no like 'TW-WO-%' or id between -910999 and -910000;
delete from part where part_no like 'TW-PART-%' or id between -910999 and -910000;
delete from mold where mold_no like 'TW-MOLD-%' or id between -910999 and -910000;
delete from project where project_no like 'TW-PRJ-%' or id between -910999 and -910000;
delete from contract where contract_no like 'TW-HT-%' or id between -910999 and -910000;

