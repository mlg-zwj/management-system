/*
 Navicat Premium Dump SQL

 Source Server         : localhost_5432
 Source Server Type    : PostgreSQL
 Source Server Version : 180003 (180003)
 Source Host           : localhost:5432
 Source Catalog        : ruoyi_fastapi
 Source Schema         : public

 Target Server Type    : PostgreSQL
 Target Server Version : 180003 (180003)
 File Encoding         : 65001

 Date: 10/04/2026 11:19:15
*/


-- ----------------------------
-- Sequence structure for ai_chat_config_chat_config_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."ai_chat_config_chat_config_id_seq";
CREATE SEQUENCE "public"."ai_chat_config_chat_config_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for ai_chat_message_message_pk_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."ai_chat_message_message_pk_seq";
CREATE SEQUENCE "public"."ai_chat_message_message_pk_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for ai_models_model_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."ai_models_model_id_seq";
CREATE SEQUENCE "public"."ai_models_model_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for ai_skills_skill_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."ai_skills_skill_id_seq";
CREATE SEQUENCE "public"."ai_skills_skill_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for assembly_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."assembly_id_seq";
CREATE SEQUENCE "public"."assembly_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auxiliary_resource_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auxiliary_resource_id_seq";
CREATE SEQUENCE "public"."auxiliary_resource_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for bom_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."bom_id_seq";
CREATE SEQUENCE "public"."bom_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for contract_change_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."contract_change_id_seq";
CREATE SEQUENCE "public"."contract_change_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for contract_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."contract_id_seq";
CREATE SEQUENCE "public"."contract_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for contract_payment_plan_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."contract_payment_plan_id_seq";
CREATE SEQUENCE "public"."contract_payment_plan_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for delay_agreement_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."delay_agreement_id_seq";
CREATE SEQUENCE "public"."delay_agreement_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for delivery_change_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."delivery_change_id_seq";
CREATE SEQUENCE "public"."delivery_change_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for delivery_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."delivery_id_seq";
CREATE SEQUENCE "public"."delivery_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for design_change_cost_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."design_change_cost_id_seq";
CREATE SEQUENCE "public"."design_change_cost_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for design_change_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."design_change_detail_id_seq";
CREATE SEQUENCE "public"."design_change_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for design_change_execution_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."design_change_execution_id_seq";
CREATE SEQUENCE "public"."design_change_execution_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for design_change_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."design_change_id_seq";
CREATE SEQUENCE "public"."design_change_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for design_change_item_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."design_change_item_id_seq";
CREATE SEQUENCE "public"."design_change_item_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for equipment_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."equipment_id_seq";
CREATE SEQUENCE "public"."equipment_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for equipment_operation_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."equipment_operation_id_seq";
CREATE SEQUENCE "public"."equipment_operation_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for equipment_time_window_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."equipment_time_window_id_seq";
CREATE SEQUENCE "public"."equipment_time_window_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for equipment_unavailable_unavailable_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."equipment_unavailable_unavailable_id_seq";
CREATE SEQUENCE "public"."equipment_unavailable_unavailable_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for gen_table_column_column_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."gen_table_column_column_id_seq";
CREATE SEQUENCE "public"."gen_table_column_column_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for gen_table_table_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."gen_table_table_id_seq";
CREATE SEQUENCE "public"."gen_table_table_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for inbound_allocation_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."inbound_allocation_id_seq";
CREATE SEQUENCE "public"."inbound_allocation_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for material_batch_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."material_batch_id_seq";
CREATE SEQUENCE "public"."material_batch_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for material_check_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."material_check_detail_id_seq";
CREATE SEQUENCE "public"."material_check_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for material_check_record_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."material_check_record_id_seq";
CREATE SEQUENCE "public"."material_check_record_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for material_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."material_id_seq";
CREATE SEQUENCE "public"."material_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for material_inbound_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."material_inbound_detail_id_seq";
CREATE SEQUENCE "public"."material_inbound_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for material_inbound_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."material_inbound_id_seq";
CREATE SEQUENCE "public"."material_inbound_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for md_equipment_type_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."md_equipment_type_id_seq";
CREATE SEQUENCE "public"."md_equipment_type_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for md_operation_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."md_operation_id_seq";
CREATE SEQUENCE "public"."md_operation_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for md_unit_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."md_unit_id_seq";
CREATE SEQUENCE "public"."md_unit_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for mold_amount_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."mold_amount_id_seq";
CREATE SEQUENCE "public"."mold_amount_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for mold_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."mold_id_seq";
CREATE SEQUENCE "public"."mold_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operation_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operation_id_seq";
CREATE SEQUENCE "public"."operation_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operation_price_rule_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operation_price_rule_id_seq";
CREATE SEQUENCE "public"."operation_price_rule_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for outsource_order_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."outsource_order_id_seq";
CREATE SEQUENCE "public"."outsource_order_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for outsource_package_order_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."outsource_package_order_id_seq";
CREATE SEQUENCE "public"."outsource_package_order_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for outsource_tracking_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."outsource_tracking_id_seq";
CREATE SEQUENCE "public"."outsource_tracking_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for part_check_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."part_check_detail_id_seq";
CREATE SEQUENCE "public"."part_check_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for part_check_record_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."part_check_record_id_seq";
CREATE SEQUENCE "public"."part_check_record_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for part_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."part_id_seq";
CREATE SEQUENCE "public"."part_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for partner_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."partner_id_seq";
CREATE SEQUENCE "public"."partner_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for payment_record_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."payment_record_id_seq";
CREATE SEQUENCE "public"."payment_record_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for procedure_work_report_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."procedure_work_report_id_seq";
CREATE SEQUENCE "public"."procedure_work_report_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for process_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."process_id_seq";
CREATE SEQUENCE "public"."process_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for process_operation_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."process_operation_id_seq";
CREATE SEQUENCE "public"."process_operation_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for production_exception_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."production_exception_id_seq";
CREATE SEQUENCE "public"."production_exception_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for production_schedule_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."production_schedule_detail_id_seq";
CREATE SEQUENCE "public"."production_schedule_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for production_schedule_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."production_schedule_id_seq";
CREATE SEQUENCE "public"."production_schedule_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for project_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."project_id_seq";
CREATE SEQUENCE "public"."project_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for project_node_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."project_node_id_seq";
CREATE SEQUENCE "public"."project_node_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for purchase_order_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_order_detail_id_seq";
CREATE SEQUENCE "public"."purchase_order_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for purchase_order_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_order_id_seq";
CREATE SEQUENCE "public"."purchase_order_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for purchase_request_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_request_detail_id_seq";
CREATE SEQUENCE "public"."purchase_request_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for purchase_request_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_request_id_seq";
CREATE SEQUENCE "public"."purchase_request_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for quality_agreement_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."quality_agreement_id_seq";
CREATE SEQUENCE "public"."quality_agreement_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_acceptance_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_acceptance_id_seq";
CREATE SEQUENCE "public"."repair_order_acceptance_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_acceptance_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_acceptance_id_seq1";
CREATE SEQUENCE "public"."repair_order_acceptance_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_acceptance_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_acceptance_id_seq2";
CREATE SEQUENCE "public"."repair_order_acceptance_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_acceptance_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_acceptance_id_seq3";
CREATE SEQUENCE "public"."repair_order_acceptance_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_acceptance_id_seq4
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_acceptance_id_seq4";
CREATE SEQUENCE "public"."repair_order_acceptance_id_seq4" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_acceptance_id_seq5
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_acceptance_id_seq5";
CREATE SEQUENCE "public"."repair_order_acceptance_id_seq5" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_acceptance_id_seq6
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_acceptance_id_seq6";
CREATE SEQUENCE "public"."repair_order_acceptance_id_seq6" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_action_log_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_action_log_id_seq";
CREATE SEQUENCE "public"."repair_order_action_log_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_action_log_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_action_log_id_seq1";
CREATE SEQUENCE "public"."repair_order_action_log_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_action_log_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_action_log_id_seq2";
CREATE SEQUENCE "public"."repair_order_action_log_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_action_log_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_action_log_id_seq3";
CREATE SEQUENCE "public"."repair_order_action_log_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_action_log_id_seq4
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_action_log_id_seq4";
CREATE SEQUENCE "public"."repair_order_action_log_id_seq4" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_action_log_id_seq5
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_action_log_id_seq5";
CREATE SEQUENCE "public"."repair_order_action_log_id_seq5" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_action_log_id_seq6
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_action_log_id_seq6";
CREATE SEQUENCE "public"."repair_order_action_log_id_seq6" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_id_seq";
CREATE SEQUENCE "public"."repair_order_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_plan_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_plan_id_seq";
CREATE SEQUENCE "public"."repair_order_plan_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_plan_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_plan_id_seq1";
CREATE SEQUENCE "public"."repair_order_plan_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_plan_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_plan_id_seq2";
CREATE SEQUENCE "public"."repair_order_plan_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_plan_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_plan_id_seq3";
CREATE SEQUENCE "public"."repair_order_plan_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_plan_id_seq4
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_plan_id_seq4";
CREATE SEQUENCE "public"."repair_order_plan_id_seq4" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_plan_id_seq5
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_plan_id_seq5";
CREATE SEQUENCE "public"."repair_order_plan_id_seq5" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_plan_id_seq6
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_plan_id_seq6";
CREATE SEQUENCE "public"."repair_order_plan_id_seq6" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_progress_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_progress_id_seq";
CREATE SEQUENCE "public"."repair_order_progress_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_progress_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_progress_id_seq1";
CREATE SEQUENCE "public"."repair_order_progress_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_progress_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_progress_id_seq2";
CREATE SEQUENCE "public"."repair_order_progress_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_progress_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_progress_id_seq3";
CREATE SEQUENCE "public"."repair_order_progress_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_progress_id_seq4
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_progress_id_seq4";
CREATE SEQUENCE "public"."repair_order_progress_id_seq4" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_progress_id_seq5
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_progress_id_seq5";
CREATE SEQUENCE "public"."repair_order_progress_id_seq5" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_progress_id_seq6
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_progress_id_seq6";
CREATE SEQUENCE "public"."repair_order_progress_id_seq6" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_review_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_review_id_seq";
CREATE SEQUENCE "public"."repair_order_review_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_review_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_review_id_seq1";
CREATE SEQUENCE "public"."repair_order_review_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_review_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_review_id_seq2";
CREATE SEQUENCE "public"."repair_order_review_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_review_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_review_id_seq3";
CREATE SEQUENCE "public"."repair_order_review_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_review_id_seq4
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_review_id_seq4";
CREATE SEQUENCE "public"."repair_order_review_id_seq4" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_review_id_seq5
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_review_id_seq5";
CREATE SEQUENCE "public"."repair_order_review_id_seq5" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for repair_order_review_id_seq6
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."repair_order_review_id_seq6";
CREATE SEQUENCE "public"."repair_order_review_id_seq6" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for resourceskill_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."resourceskill_id_seq";
CREATE SEQUENCE "public"."resourceskill_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_config_config_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_config_config_id_seq";
CREATE SEQUENCE "public"."sys_config_config_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_dept_dept_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_dept_dept_id_seq";
CREATE SEQUENCE "public"."sys_dept_dept_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_dict_data_dict_code_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_dict_data_dict_code_seq";
CREATE SEQUENCE "public"."sys_dict_data_dict_code_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_dict_type_dict_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_dict_type_dict_id_seq";
CREATE SEQUENCE "public"."sys_dict_type_dict_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_job_job_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_job_job_id_seq";
CREATE SEQUENCE "public"."sys_job_job_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_job_log_job_log_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_job_log_job_log_id_seq";
CREATE SEQUENCE "public"."sys_job_log_job_log_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_logininfor_info_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_logininfor_info_id_seq";
CREATE SEQUENCE "public"."sys_logininfor_info_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_menu_menu_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_menu_menu_id_seq";
CREATE SEQUENCE "public"."sys_menu_menu_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_message_read_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_message_read_id_seq";
CREATE SEQUENCE "public"."sys_message_read_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_mold_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_mold_id_seq";
CREATE SEQUENCE "public"."sys_mold_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_notice_notice_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_notice_notice_id_seq";
CREATE SEQUENCE "public"."sys_notice_notice_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_notice_read_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_notice_read_id_seq";
CREATE SEQUENCE "public"."sys_notice_read_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_oper_log_oper_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_oper_log_oper_id_seq";
CREATE SEQUENCE "public"."sys_oper_log_oper_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_post_post_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_post_post_id_seq";
CREATE SEQUENCE "public"."sys_post_post_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_role_role_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_role_role_id_seq";
CREATE SEQUENCE "public"."sys_role_role_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for sys_user_user_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."sys_user_user_id_seq";
CREATE SEQUENCE "public"."sys_user_user_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for trial_mold_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."trial_mold_id_seq";
CREATE SEQUENCE "public"."trial_mold_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for warehouse_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."warehouse_id_seq";
CREATE SEQUENCE "public"."warehouse_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for wf_approval_record_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."wf_approval_record_id_seq";
CREATE SEQUENCE "public"."wf_approval_record_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for wf_node_definition_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."wf_node_definition_id_seq";
CREATE SEQUENCE "public"."wf_node_definition_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for wf_process_definition_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."wf_process_definition_id_seq";
CREATE SEQUENCE "public"."wf_process_definition_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for wf_process_instance_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."wf_process_instance_id_seq";
CREATE SEQUENCE "public"."wf_process_instance_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for wf_todo_task_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."wf_todo_task_id_seq";
CREATE SEQUENCE "public"."wf_todo_task_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for work_order_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."work_order_id_seq";
CREATE SEQUENCE "public"."work_order_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for work_report_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."work_report_id_seq";
CREATE SEQUENCE "public"."work_report_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Table structure for ai_chat_config
-- ----------------------------
DROP TABLE IF EXISTS "public"."ai_chat_config";
CREATE TABLE "public"."ai_chat_config" (
  "chat_config_id" int8 NOT NULL DEFAULT nextval('ai_chat_config_chat_config_id_seq'::regclass),
  "user_id" int8 NOT NULL,
  "temperature" float8,
  "add_history_to_context" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "num_history_runs" int4,
  "system_prompt" text COLLATE "pg_catalog"."default",
  "metrics_default_visible" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "vision_enabled" char(1) COLLATE "pg_catalog"."default" DEFAULT '1'::bpchar,
  "image_max_size_mb" int4,
  "create_time" timestamp(0),
  "update_time" timestamp(0)
)
;
COMMENT ON COLUMN "public"."ai_chat_config"."chat_config_id" IS '配置主键';
COMMENT ON COLUMN "public"."ai_chat_config"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."ai_chat_config"."temperature" IS '默认温度';
COMMENT ON COLUMN "public"."ai_chat_config"."add_history_to_context" IS '是否添加历史记录(0是 1否)';
COMMENT ON COLUMN "public"."ai_chat_config"."num_history_runs" IS '历史记录条数';
COMMENT ON COLUMN "public"."ai_chat_config"."system_prompt" IS '系统提示词';
COMMENT ON COLUMN "public"."ai_chat_config"."metrics_default_visible" IS '默认显示指标(0是 1否)';
COMMENT ON COLUMN "public"."ai_chat_config"."vision_enabled" IS '是否开启视觉(0是 1否)';
COMMENT ON COLUMN "public"."ai_chat_config"."image_max_size_mb" IS '图片最大大小(MB)';
COMMENT ON COLUMN "public"."ai_chat_config"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."ai_chat_config"."update_time" IS '更新时间';
COMMENT ON TABLE "public"."ai_chat_config" IS 'AI对话配置表';

-- ----------------------------
-- Table structure for ai_chat_message
-- ----------------------------
DROP TABLE IF EXISTS "public"."ai_chat_message";
CREATE TABLE "public"."ai_chat_message" (
  "message_pk" int8 NOT NULL DEFAULT nextval('ai_chat_message_message_pk_seq'::regclass),
  "message_id" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "session_id" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "user_id" int8 NOT NULL,
  "run_id" varchar(64) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "role" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "content" text COLLATE "pg_catalog"."default",
  "images" json,
  "metrics" json,
  "created_at" timestamp(0),
  "from_history" bool NOT NULL DEFAULT false,
  "reasoning_content" text COLLATE "pg_catalog"."default",
  "stop_after_tool_call" bool NOT NULL DEFAULT false,
  "model_id" int8,
  "model_code" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "provider" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "sequence_no" int4 NOT NULL DEFAULT 0
)
;
COMMENT ON COLUMN "public"."ai_chat_message"."message_pk" IS '消息主键';
COMMENT ON COLUMN "public"."ai_chat_message"."message_id" IS '消息ID';
COMMENT ON COLUMN "public"."ai_chat_message"."session_id" IS '会话ID';
COMMENT ON COLUMN "public"."ai_chat_message"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."ai_chat_message"."run_id" IS '运行ID';
COMMENT ON COLUMN "public"."ai_chat_message"."role" IS '角色';
COMMENT ON COLUMN "public"."ai_chat_message"."content" IS '消息内容';
COMMENT ON COLUMN "public"."ai_chat_message"."images" IS '图片列表';
COMMENT ON COLUMN "public"."ai_chat_message"."metrics" IS '消息指标';
COMMENT ON COLUMN "public"."ai_chat_message"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."ai_chat_message"."from_history" IS '是否来自历史上下文';
COMMENT ON COLUMN "public"."ai_chat_message"."reasoning_content" IS '推理内容';
COMMENT ON COLUMN "public"."ai_chat_message"."stop_after_tool_call" IS '是否在工具调用后停止';
COMMENT ON COLUMN "public"."ai_chat_message"."model_id" IS '模型ID';
COMMENT ON COLUMN "public"."ai_chat_message"."model_code" IS '模型编码';
COMMENT ON COLUMN "public"."ai_chat_message"."provider" IS '模型提供商';
COMMENT ON COLUMN "public"."ai_chat_message"."sequence_no" IS '消息顺序号';
COMMENT ON TABLE "public"."ai_chat_message" IS 'AI对话消息表';

-- ----------------------------
-- Table structure for ai_chat_session
-- ----------------------------
DROP TABLE IF EXISTS "public"."ai_chat_session";
CREATE TABLE "public"."ai_chat_session" (
  "session_id" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "user_id" int8 NOT NULL,
  "session_title" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "agent_id" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "model_id" int8,
  "model_code" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "model_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "provider" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "temperature" float8,
  "session_state" json,
  "session_metrics" json,
  "last_run_id" varchar(64) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
)
;
COMMENT ON COLUMN "public"."ai_chat_session"."session_id" IS '会话ID';
COMMENT ON COLUMN "public"."ai_chat_session"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."ai_chat_session"."session_title" IS '会话标题';
COMMENT ON COLUMN "public"."ai_chat_session"."agent_id" IS '智能体ID';
COMMENT ON COLUMN "public"."ai_chat_session"."model_id" IS '模型ID';
COMMENT ON COLUMN "public"."ai_chat_session"."model_code" IS '模型编码';
COMMENT ON COLUMN "public"."ai_chat_session"."model_name" IS '模型名称';
COMMENT ON COLUMN "public"."ai_chat_session"."provider" IS '模型提供商';
COMMENT ON COLUMN "public"."ai_chat_session"."temperature" IS '温度';
COMMENT ON COLUMN "public"."ai_chat_session"."session_state" IS '会话状态';
COMMENT ON COLUMN "public"."ai_chat_session"."session_metrics" IS '会话指标';
COMMENT ON COLUMN "public"."ai_chat_session"."last_run_id" IS '最近一次运行ID';
COMMENT ON COLUMN "public"."ai_chat_session"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."ai_chat_session"."updated_at" IS '更新时间';
COMMENT ON TABLE "public"."ai_chat_session" IS 'AI对话会话表';

-- ----------------------------
-- Table structure for ai_models
-- ----------------------------
DROP TABLE IF EXISTS "public"."ai_models";
CREATE TABLE "public"."ai_models" (
  "model_id" int8 NOT NULL DEFAULT nextval('ai_models_model_id_seq'::regclass),
  "model_code" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "model_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "provider" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "model_sort" int4 NOT NULL,
  "api_key" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "base_url" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "model_type" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "max_tokens" int4,
  "temperature" float8,
  "support_reasoning" char(1) COLLATE "pg_catalog"."default" DEFAULT 'N'::bpchar,
  "support_images" char(1) COLLATE "pg_catalog"."default" DEFAULT 'N'::bpchar,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "user_id" int8,
  "dept_id" int8,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."ai_models"."model_id" IS '模型主键';
COMMENT ON COLUMN "public"."ai_models"."model_code" IS '模型编码';
COMMENT ON COLUMN "public"."ai_models"."model_name" IS '模型名称';
COMMENT ON COLUMN "public"."ai_models"."provider" IS '提供商';
COMMENT ON COLUMN "public"."ai_models"."model_sort" IS '显示顺序';
COMMENT ON COLUMN "public"."ai_models"."api_key" IS 'API Key';
COMMENT ON COLUMN "public"."ai_models"."base_url" IS 'Base URL';
COMMENT ON COLUMN "public"."ai_models"."model_type" IS '模型类型';
COMMENT ON COLUMN "public"."ai_models"."max_tokens" IS '最大输出token';
COMMENT ON COLUMN "public"."ai_models"."temperature" IS '默认温度';
COMMENT ON COLUMN "public"."ai_models"."support_reasoning" IS '是否支持推理';
COMMENT ON COLUMN "public"."ai_models"."support_images" IS '是否支持图片';
COMMENT ON COLUMN "public"."ai_models"."status" IS '模型状态';
COMMENT ON COLUMN "public"."ai_models"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."ai_models"."dept_id" IS '部门ID';
COMMENT ON COLUMN "public"."ai_models"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."ai_models"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."ai_models"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."ai_models"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."ai_models"."remark" IS '备注';
COMMENT ON TABLE "public"."ai_models" IS 'AI模型表';

-- ----------------------------
-- Table structure for ai_skills
-- ----------------------------
DROP TABLE IF EXISTS "public"."ai_skills";
CREATE TABLE "public"."ai_skills" (
  "skill_id" int8 NOT NULL DEFAULT nextval('ai_skills_skill_id_seq'::regclass),
  "skill_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "skill_code" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "skill_type" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "skill_sort" int4 NOT NULL,
  "description" text COLLATE "pg_catalog"."default",
  "trigger_hint" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "confirm_required" char(1) COLLATE "pg_catalog"."default" NOT NULL DEFAULT 'Y'::bpchar,
  "builtin_flag" char(1) COLLATE "pg_catalog"."default" NOT NULL DEFAULT 'N'::bpchar,
  "allowed_tables" text COLLATE "pg_catalog"."default",
  "status" char(1) COLLATE "pg_catalog"."default" NOT NULL DEFAULT '0'::bpchar,
  "user_id" int8,
  "dept_id" int8,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."ai_skills"."skill_id" IS '技能主键';
COMMENT ON COLUMN "public"."ai_skills"."skill_name" IS '技能名称';
COMMENT ON COLUMN "public"."ai_skills"."skill_code" IS '技能编码';
COMMENT ON COLUMN "public"."ai_skills"."skill_type" IS '技能类型';
COMMENT ON COLUMN "public"."ai_skills"."skill_sort" IS '显示顺序';
COMMENT ON COLUMN "public"."ai_skills"."description" IS '技能描述';
COMMENT ON COLUMN "public"."ai_skills"."trigger_hint" IS '触发提示';
COMMENT ON COLUMN "public"."ai_skills"."confirm_required" IS '写操作是否需要确认';
COMMENT ON COLUMN "public"."ai_skills"."builtin_flag" IS '是否内置技能';
COMMENT ON COLUMN "public"."ai_skills"."allowed_tables" IS '允许访问的数据表';
COMMENT ON COLUMN "public"."ai_skills"."status" IS '技能状态';
COMMENT ON COLUMN "public"."ai_skills"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."ai_skills"."dept_id" IS '部门ID';
COMMENT ON COLUMN "public"."ai_skills"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."ai_skills"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."ai_skills"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."ai_skills"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."ai_skills"."remark" IS '备注';
COMMENT ON TABLE "public"."ai_skills" IS 'AI技能表';

-- ----------------------------
-- Table structure for apscheduler_jobs
-- ----------------------------
DROP TABLE IF EXISTS "public"."apscheduler_jobs";
CREATE TABLE "public"."apscheduler_jobs" (
  "id" varchar(191) COLLATE "pg_catalog"."default" NOT NULL,
  "next_run_time" float8,
  "job_state" bytea NOT NULL
)
;

-- ----------------------------
-- Table structure for assembly
-- ----------------------------
DROP TABLE IF EXISTS "public"."assembly";
CREATE TABLE "public"."assembly" (
  "id" int8 NOT NULL DEFAULT nextval('assembly_id_seq'::regclass),
  "assembly_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "assembly_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "status" int2,
  "priority" int2,
  "planned_start_time" timestamp(6),
  "planned_end_time" timestamp(6),
  "actual_start_time" timestamp(6),
  "actual_end_time" timestamp(6),
  "progress" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."assembly"."id" IS '主键';
COMMENT ON COLUMN "public"."assembly"."assembly_no" IS '组装单号';
COMMENT ON COLUMN "public"."assembly"."assembly_name" IS '组装名称';
COMMENT ON COLUMN "public"."assembly"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."assembly"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."assembly"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."assembly"."status" IS '状态：0-待组装，1-组装中，2-已完成，3-已取消';
COMMENT ON COLUMN "public"."assembly"."priority" IS '优先级';
COMMENT ON COLUMN "public"."assembly"."planned_start_time" IS '计划开始时间';
COMMENT ON COLUMN "public"."assembly"."planned_end_time" IS '计划完成时间';
COMMENT ON COLUMN "public"."assembly"."actual_start_time" IS '实际开始时间';
COMMENT ON COLUMN "public"."assembly"."actual_end_time" IS '实际完成时间';
COMMENT ON COLUMN "public"."assembly"."progress" IS '进度百分比';
COMMENT ON COLUMN "public"."assembly"."remark" IS '备注';
COMMENT ON COLUMN "public"."assembly"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."assembly"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."assembly"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."assembly"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."assembly"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."assembly" IS '组装管理表';

-- ----------------------------
-- Table structure for auxiliary_resource
-- ----------------------------
DROP TABLE IF EXISTS "public"."auxiliary_resource";
CREATE TABLE "public"."auxiliary_resource" (
  "id" int8 NOT NULL DEFAULT nextval('auxiliary_resource_id_seq'::regclass),
  "code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "type" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "quantity" int4 NOT NULL,
  "installation_duration" varchar(50) COLLATE "pg_catalog"."default",
  "disassembly_duration" varchar(50) COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "created_by" int8 NOT NULL,
  "created_at" timestamp(0) NOT NULL,
  "updated_at" timestamp(0),
  "remark" text COLLATE "pg_catalog"."default",
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."auxiliary_resource"."id" IS '主键';
COMMENT ON COLUMN "public"."auxiliary_resource"."code" IS '编码';
COMMENT ON COLUMN "public"."auxiliary_resource"."type" IS '类型';
COMMENT ON COLUMN "public"."auxiliary_resource"."quantity" IS '数量';
COMMENT ON COLUMN "public"."auxiliary_resource"."installation_duration" IS '安装时长';
COMMENT ON COLUMN "public"."auxiliary_resource"."disassembly_duration" IS '拆卸时长';
COMMENT ON COLUMN "public"."auxiliary_resource"."description" IS '描述';
COMMENT ON COLUMN "public"."auxiliary_resource"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."auxiliary_resource"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."auxiliary_resource"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."auxiliary_resource"."remark" IS '备注';
COMMENT ON COLUMN "public"."auxiliary_resource"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."auxiliary_resource" IS '辅资源表';

-- ----------------------------
-- Table structure for bom
-- ----------------------------
DROP TABLE IF EXISTS "public"."bom";
CREATE TABLE "public"."bom" (
  "id" int8 NOT NULL DEFAULT nextval('bom_id_seq'::regclass),
  "bom_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "part_id" int8,
  "material_id" int8,
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(100) COLLATE "pg_catalog"."default",
  "quantity" numeric(10,3),
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "stock_quantity" numeric(10,3),
  "shortage_quantity" numeric(10,3),
  "is_purchased" int2,
  "purchase_id" int8,
  "expected_date" date,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
  "allocated_quantity" numeric(10,3) DEFAULT 0
)
;
COMMENT ON COLUMN "public"."bom"."id" IS '主键';
COMMENT ON COLUMN "public"."bom"."bom_no" IS 'BOM编号';
COMMENT ON COLUMN "public"."bom"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."bom"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."bom"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."bom"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."bom"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."bom"."quantity" IS '需求数量';
COMMENT ON COLUMN "public"."bom"."unit" IS '单位';
COMMENT ON COLUMN "public"."bom"."stock_quantity" IS '库存数量';
COMMENT ON COLUMN "public"."bom"."shortage_quantity" IS '缺料数量';
COMMENT ON COLUMN "public"."bom"."is_purchased" IS '是否已采购';
COMMENT ON COLUMN "public"."bom"."purchase_id" IS '采购单ID';
COMMENT ON COLUMN "public"."bom"."expected_date" IS '预计到货日期';
COMMENT ON COLUMN "public"."bom"."remark" IS '备注';
COMMENT ON COLUMN "public"."bom"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."bom"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."bom"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."bom"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."bom"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."bom"."allocated_quantity" IS '已分配数量';

-- ----------------------------
-- Table structure for contract
-- ----------------------------
DROP TABLE IF EXISTS "public"."contract";
CREATE TABLE "public"."contract" (
  "id" int8 NOT NULL DEFAULT nextval('contract_id_seq'::regclass),
  "contract_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "contract_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "contract_type" int2 NOT NULL,
  "supplier_id" int8 NOT NULL,
  "supplier_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "contract_amount" numeric(14,2),
  "sign_date" timestamp(0) NOT NULL,
  "priority" int2,
  "delivery_method" int2,
  "effective_date" timestamp(0),
  "earliest_delivery_date" timestamp(0),
  "latest_delivery_date" timestamp(0),
  "status" int2 NOT NULL DEFAULT 1,
  "file_url" text COLLATE "pg_catalog"."default",
  "created_by" int8 NOT NULL,
  "created_by_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "created_at" timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(0),
  "remark" text COLLATE "pg_catalog"."default",
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."contract"."id" IS '主键';
COMMENT ON COLUMN "public"."contract"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."contract"."contract_name" IS '合同名称';
COMMENT ON COLUMN "public"."contract"."contract_type" IS '合同类型：1-采购合同，2-设变变更合同，3-质量扣款协议，4-延期扣款协议';
COMMENT ON COLUMN "public"."contract"."supplier_id" IS '往来单位ID';
COMMENT ON COLUMN "public"."contract"."supplier_name" IS '往来单位名称';
COMMENT ON COLUMN "public"."contract"."contract_amount" IS '合同金额';
COMMENT ON COLUMN "public"."contract"."sign_date" IS '签署日期';
COMMENT ON COLUMN "public"."contract"."priority" IS '优先级：1-普通 2-加急 3-特大';
COMMENT ON COLUMN "public"."contract"."delivery_method" IS '交付方式：1-整单交付 2-分批交付';
COMMENT ON COLUMN "public"."contract"."effective_date" IS '生效日期';
COMMENT ON COLUMN "public"."contract"."earliest_delivery_date" IS '最早交期';
COMMENT ON COLUMN "public"."contract"."latest_delivery_date" IS '最晚交期';
COMMENT ON COLUMN "public"."contract"."status" IS '状态：1-草稿，2-待签署，3-已生效，4-已完成，5-已终止';
COMMENT ON COLUMN "public"."contract"."file_url" IS '合同文件地址';
COMMENT ON COLUMN "public"."contract"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."contract"."created_by_name" IS '创建人姓名';
COMMENT ON COLUMN "public"."contract"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."contract"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."contract"."remark" IS '备注';
COMMENT ON COLUMN "public"."contract"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."contract" IS '合同主表';

-- ----------------------------
-- Table structure for contract_change
-- ----------------------------
DROP TABLE IF EXISTS "public"."contract_change";
CREATE TABLE "public"."contract_change" (
  "id" int8 NOT NULL DEFAULT nextval('contract_change_id_seq'::regclass),
  "contract_id" int8 NOT NULL,
  "change_type" int2 NOT NULL,
  "change_reason" varchar(500) COLLATE "pg_catalog"."default",
  "change_amount" numeric(14,2),
  "change_date" timestamp(0),
  "created_by" int8 NOT NULL,
  "created_by_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "created_at" timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "file_url" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."contract_change"."id" IS '主键';
COMMENT ON COLUMN "public"."contract_change"."contract_id" IS '合同ID';
COMMENT ON COLUMN "public"."contract_change"."change_type" IS '变更类型：1-追加，2-变更';
COMMENT ON COLUMN "public"."contract_change"."change_reason" IS '变更原因';
COMMENT ON COLUMN "public"."contract_change"."change_amount" IS '变更金额';
COMMENT ON COLUMN "public"."contract_change"."change_date" IS '变更日期';
COMMENT ON COLUMN "public"."contract_change"."created_by" IS '变更人ID';
COMMENT ON COLUMN "public"."contract_change"."created_by_name" IS '变更人姓名';
COMMENT ON COLUMN "public"."contract_change"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."contract_change"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."contract_change"."file_url" IS '附件地址';
COMMENT ON TABLE "public"."contract_change" IS '合同变更记录表';

-- ----------------------------
-- Table structure for contract_payment_plan
-- ----------------------------
DROP TABLE IF EXISTS "public"."contract_payment_plan";
CREATE TABLE "public"."contract_payment_plan" (
  "id" int8 NOT NULL DEFAULT nextval('contract_payment_plan_id_seq'::regclass),
  "contract_id" int8 NOT NULL,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "payment_stage" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "stage_order" int4 NOT NULL,
  "payment_ratio" numeric(5,2),
  "payment_amount" numeric(14,2),
  "payment_condition" text COLLATE "pg_catalog"."default",
  "payment_trigger" varchar(100) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6),
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."contract_payment_plan"."id" IS '主键ID';
COMMENT ON COLUMN "public"."contract_payment_plan"."contract_id" IS '关联合同ID';
COMMENT ON COLUMN "public"."contract_payment_plan"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."contract_payment_plan"."payment_stage" IS '付款阶段';
COMMENT ON COLUMN "public"."contract_payment_plan"."stage_order" IS '阶段顺序';
COMMENT ON COLUMN "public"."contract_payment_plan"."payment_ratio" IS '付款比例(%)';
COMMENT ON COLUMN "public"."contract_payment_plan"."payment_amount" IS '付款金额';
COMMENT ON COLUMN "public"."contract_payment_plan"."payment_condition" IS '付款条件描述';
COMMENT ON COLUMN "public"."contract_payment_plan"."payment_trigger" IS '触发节点';
COMMENT ON COLUMN "public"."contract_payment_plan"."remark" IS '备注';
COMMENT ON COLUMN "public"."contract_payment_plan"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."contract_payment_plan"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."contract_payment_plan"."updated_by" IS '更新人ID';
COMMENT ON COLUMN "public"."contract_payment_plan"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."contract_payment_plan"."is_deleted" IS '删除标记';
COMMENT ON TABLE "public"."contract_payment_plan" IS '合同付款计划表';

-- ----------------------------
-- Table structure for delay_agreement
-- ----------------------------
DROP TABLE IF EXISTS "public"."delay_agreement";
CREATE TABLE "public"."delay_agreement" (
  "id" int8 NOT NULL DEFAULT nextval('delay_agreement_id_seq'::regclass),
  "agreement_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "package_id" int8,
  "package_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_id" int8,
  "project_name" varchar(200) COLLATE "pg_catalog"."default",
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "delivery_change_id" int8,
  "original_date" date,
  "new_date" date,
  "delay_days" int2,
  "delay_reason" text COLLATE "pg_catalog"."default" NOT NULL,
  "responsibility_type" varchar(50) COLLATE "pg_catalog"."default",
  "deduction_amount" numeric(14,2),
  "status" int2 NOT NULL DEFAULT 1,
  "sign_status" int2 DEFAULT 1,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_by" int8,
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."delay_agreement"."agreement_no" IS '协议编号';
COMMENT ON COLUMN "public"."delay_agreement"."package_id" IS '承接记录ID';
COMMENT ON COLUMN "public"."delay_agreement"."package_no" IS '承接单号';
COMMENT ON COLUMN "public"."delay_agreement"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."delay_agreement"."project_name" IS '项目名称';
COMMENT ON COLUMN "public"."delay_agreement"."contract_id" IS '合同ID';
COMMENT ON COLUMN "public"."delay_agreement"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."delay_agreement"."delivery_change_id" IS '交期变更ID';
COMMENT ON COLUMN "public"."delay_agreement"."original_date" IS '原交期';
COMMENT ON COLUMN "public"."delay_agreement"."new_date" IS '新交期';
COMMENT ON COLUMN "public"."delay_agreement"."delay_days" IS '延期天数';
COMMENT ON COLUMN "public"."delay_agreement"."delay_reason" IS '延期原因';
COMMENT ON COLUMN "public"."delay_agreement"."responsibility_type" IS '责任归属';
COMMENT ON COLUMN "public"."delay_agreement"."deduction_amount" IS '扣款金额';
COMMENT ON COLUMN "public"."delay_agreement"."status" IS '状态：1-草稿，2-待确认，3-已生效，4-已完成，5-已关闭';
COMMENT ON COLUMN "public"."delay_agreement"."sign_status" IS '签署状态：1-未签署，2-已签署';
COMMENT ON COLUMN "public"."delay_agreement"."remark" IS '备注';
COMMENT ON COLUMN "public"."delay_agreement"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."delay_agreement"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."delay_agreement"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."delay_agreement"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."delay_agreement"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."delay_agreement" IS '延期协议表';

-- ----------------------------
-- Table structure for delivery
-- ----------------------------
DROP TABLE IF EXISTS "public"."delivery";
CREATE TABLE "public"."delivery" (
  "id" int8 NOT NULL DEFAULT nextval('delivery_id_seq'::regclass),
  "delivery_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8 NOT NULL,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "customer_id" int8,
  "customer_name" varchar(200) COLLATE "pg_catalog"."default",
  "delivery_date" timestamp(6),
  "delivery_type" varchar(20) COLLATE "pg_catalog"."default",
  "receiver_name" varchar(50) COLLATE "pg_catalog"."default",
  "receiver_phone" varchar(20) COLLATE "pg_catalog"."default",
  "receiver_address" varchar(500) COLLATE "pg_catalog"."default",
  "receive_time" timestamp(6),
  "delivery_by" int8,
  "delivery_by_name" varchar(50) COLLATE "pg_catalog"."default",
  "acceptance_result" int2,
  "acceptance_remark" text COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."delivery"."id" IS '主键';
COMMENT ON COLUMN "public"."delivery"."delivery_no" IS '交付单号';
COMMENT ON COLUMN "public"."delivery"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."delivery"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."delivery"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."delivery"."contract_id" IS '合同ID';
COMMENT ON COLUMN "public"."delivery"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."delivery"."customer_id" IS '客户ID';
COMMENT ON COLUMN "public"."delivery"."customer_name" IS '客户名称';
COMMENT ON COLUMN "public"."delivery"."delivery_date" IS '交付日期';
COMMENT ON COLUMN "public"."delivery"."delivery_type" IS '交付类型：full-整模交付，partial-部分交付';
COMMENT ON COLUMN "public"."delivery"."receiver_name" IS '签收人姓名';
COMMENT ON COLUMN "public"."delivery"."receiver_phone" IS '签收人电话';
COMMENT ON COLUMN "public"."delivery"."receiver_address" IS '签收地址';
COMMENT ON COLUMN "public"."delivery"."receive_time" IS '签收时间';
COMMENT ON COLUMN "public"."delivery"."delivery_by" IS '交付人ID';
COMMENT ON COLUMN "public"."delivery"."delivery_by_name" IS '交付人姓名';
COMMENT ON COLUMN "public"."delivery"."acceptance_result" IS '验收结果：0-不合格，1-合格';
COMMENT ON COLUMN "public"."delivery"."acceptance_remark" IS '验收备注';
COMMENT ON COLUMN "public"."delivery"."status" IS '状态：pending-待交付，delivered-已交付，received-已签收';
COMMENT ON COLUMN "public"."delivery"."remark" IS '备注';
COMMENT ON COLUMN "public"."delivery"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."delivery"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."delivery"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."delivery"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."delivery"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."delivery"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."delivery"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON TABLE "public"."delivery" IS '交付记录表';

-- ----------------------------
-- Table structure for delivery_change
-- ----------------------------
DROP TABLE IF EXISTS "public"."delivery_change";
CREATE TABLE "public"."delivery_change" (
  "id" int8 NOT NULL DEFAULT nextval('delivery_change_id_seq'::regclass),
  "change_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_id" int8,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_name" varchar(200) COLLATE "pg_catalog"."default",
  "package_id" int8,
  "package_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "change_type" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "original_date" date,
  "new_date" date,
  "change_days" int4,
  "reason" text COLLATE "pg_catalog"."default",
  "impact_assessment" text COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'pending'::character varying,
  "approved_by" int8,
  "approved_at" timestamp(6),
  "approval_remark" text COLLATE "pg_catalog"."default",
  "created_by" int8 NOT NULL,
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0,
  "change_category" varchar(20) COLLATE "pg_catalog"."default",
  "target_type" varchar(20) COLLATE "pg_catalog"."default",
  "target_id" int8,
  "target_no" varchar(50) COLLATE "pg_catalog"."default",
  "target_name" varchar(200) COLLATE "pg_catalog"."default",
  "source_type" varchar(50) COLLATE "pg_catalog"."default",
  "source_id" int8,
  "source_no" varchar(50) COLLATE "pg_catalog"."default",
  "impact_scope" varchar(500) COLLATE "pg_catalog"."default",
  "impact_level" varchar(20) COLLATE "pg_catalog"."default",
  "impact_desc" text COLLATE "pg_catalog"."default",
  "evaluation_status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'pending'::character varying,
  "before_content" text COLLATE "pg_catalog"."default",
  "after_content" text COLLATE "pg_catalog"."default",
  "change_reason" text COLLATE "pg_catalog"."default",
  "change_amount" numeric(14,2),
  "change_date" date,
  "responsible_dept_id" int8,
  "responsible_dept_name" varchar(100) COLLATE "pg_catalog"."default",
  "responsible_user_id" int8,
  "responsible_user_name" varchar(100) COLLATE "pg_catalog"."default",
  "sync_status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'pending'::character varying,
  "remark" text COLLATE "pg_catalog"."default"
)
;

-- ----------------------------
-- Table structure for design_change
-- ----------------------------
DROP TABLE IF EXISTS "public"."design_change";
CREATE TABLE "public"."design_change" (
  "id" int8 NOT NULL DEFAULT nextval('design_change_id_seq'::regclass),
  "change_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "change_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "project_id" int8,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "package_id" int8,
  "package_no" varchar(50) COLLATE "pg_catalog"."default",
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "change_type" int2 NOT NULL,
  "change_source" varchar(50) COLLATE "pg_catalog"."default",
  "urgency" int2,
  "reason" text COLLATE "pg_catalog"."default" NOT NULL,
  "change_content" text COLLATE "pg_catalog"."default" NOT NULL,
  "impact_analysis" text COLLATE "pg_catalog"."default",
  "estimated_cost" numeric(14,2),
  "estimated_days" int4,
  "fee_type" int2,
  "status" int2 NOT NULL DEFAULT 1,
  "applicant_id" int8 NOT NULL,
  "applicant_name" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "apply_date" date NOT NULL,
  "reviewer_id" int8,
  "review_date" date,
  "review_comment" text COLLATE "pg_catalog"."default",
  "confirmer_id" int8,
  "confirm_date" date,
  "file_url" varchar(500) COLLATE "pg_catalog"."default",
  "generated_contract_change_id" int8,
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8 NOT NULL,
  "updated_by" int8,
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_name" varchar(200) COLLATE "pg_catalog"."default",
  "process_id" int8,
  "process_name" varchar(200) COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."design_change"."id" IS '主键';
COMMENT ON COLUMN "public"."design_change"."change_no" IS '设变单号';
COMMENT ON COLUMN "public"."design_change"."change_name" IS '设变名称';
COMMENT ON COLUMN "public"."design_change"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."design_change"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."design_change"."package_id" IS '承接记录ID';
COMMENT ON COLUMN "public"."design_change"."package_no" IS '承接单号';
COMMENT ON COLUMN "public"."design_change"."contract_id" IS '关联合同ID';
COMMENT ON COLUMN "public"."design_change"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."design_change"."change_type" IS '设变类型：1-客户设变 2-内部设变 3-工艺优化';
COMMENT ON COLUMN "public"."design_change"."change_source" IS '设变来源：客户要求/设计问题/工艺问题/成本优化';
COMMENT ON COLUMN "public"."design_change"."urgency" IS '紧急程度：1-普通 2-加急 3-特急';
COMMENT ON COLUMN "public"."design_change"."reason" IS '设变原因';
COMMENT ON COLUMN "public"."design_change"."change_content" IS '设变内容描述';
COMMENT ON COLUMN "public"."design_change"."impact_analysis" IS '影响分析';
COMMENT ON COLUMN "public"."design_change"."estimated_cost" IS '预估费用';
COMMENT ON COLUMN "public"."design_change"."estimated_days" IS '预估工期影响（天）';
COMMENT ON COLUMN "public"."design_change"."fee_type" IS '费用承担：1-客户承担 2-公司承担 3-协商';
COMMENT ON COLUMN "public"."design_change"."status" IS '状态：1-草稿 2-待评审 3-待确认 4-执行中 5-已完成 6-已取消';
COMMENT ON COLUMN "public"."design_change"."applicant_id" IS '申请人ID';
COMMENT ON COLUMN "public"."design_change"."applicant_name" IS '申请人姓名';
COMMENT ON COLUMN "public"."design_change"."apply_date" IS '申请日期';
COMMENT ON COLUMN "public"."design_change"."reviewer_id" IS '评审人ID';
COMMENT ON COLUMN "public"."design_change"."review_date" IS '评审日期';
COMMENT ON COLUMN "public"."design_change"."review_comment" IS '评审意见';
COMMENT ON COLUMN "public"."design_change"."confirmer_id" IS '客户确认人ID';
COMMENT ON COLUMN "public"."design_change"."confirm_date" IS '确认日期';
COMMENT ON COLUMN "public"."design_change"."file_url" IS '设变文件地址';
COMMENT ON COLUMN "public"."design_change"."generated_contract_change_id" IS '生成的合同变更记录ID';
COMMENT ON COLUMN "public"."design_change"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."design_change"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."design_change"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."design_change"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."design_change"."updated_by" IS '更新人ID';
COMMENT ON COLUMN "public"."design_change"."part_id" IS '关联零件ID';
COMMENT ON COLUMN "public"."design_change"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."design_change"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."design_change"."process_id" IS '关联工艺ID';
COMMENT ON COLUMN "public"."design_change"."process_name" IS '工艺名称';
COMMENT ON TABLE "public"."design_change" IS '设变申请单表';

-- ----------------------------
-- Table structure for design_change_cost
-- ----------------------------
DROP TABLE IF EXISTS "public"."design_change_cost";
CREATE TABLE "public"."design_change_cost" (
  "id" int8 NOT NULL DEFAULT nextval('design_change_cost_id_seq'::regclass),
  "change_id" int8 NOT NULL,
  "cost_type" int2 NOT NULL,
  "cost_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "estimated_amount" numeric(14,2),
  "actual_amount" numeric(14,2),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP
)
;
COMMENT ON COLUMN "public"."design_change_cost"."id" IS '主键';
COMMENT ON COLUMN "public"."design_change_cost"."change_id" IS '设变单ID';
COMMENT ON COLUMN "public"."design_change_cost"."cost_type" IS '费用类型：1-设计费 2-加工费 3-材料费 4-外协费 5-其他';
COMMENT ON COLUMN "public"."design_change_cost"."cost_name" IS '费用名称';
COMMENT ON COLUMN "public"."design_change_cost"."estimated_amount" IS '预估金额';
COMMENT ON COLUMN "public"."design_change_cost"."actual_amount" IS '实际金额';
COMMENT ON COLUMN "public"."design_change_cost"."remark" IS '备注';
COMMENT ON COLUMN "public"."design_change_cost"."created_at" IS '创建时间';
COMMENT ON TABLE "public"."design_change_cost" IS '设变费用明细表';

-- ----------------------------
-- Table structure for design_change_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."design_change_detail";
CREATE TABLE "public"."design_change_detail" (
  "id" int8 NOT NULL DEFAULT nextval('design_change_detail_id_seq'::regclass),
  "change_id" int8 NOT NULL,
  "item_type" int2 NOT NULL,
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_id" int8,
  "change_before" text COLLATE "pg_catalog"."default",
  "change_after" text COLLATE "pg_catalog"."default",
  "estimated_hours" numeric(10,2),
  "estimated_cost" numeric(14,2),
  "actual_hours" numeric(10,2),
  "actual_cost" numeric(14,2),
  "status" int2 NOT NULL DEFAULT 1,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6)
)
;
COMMENT ON COLUMN "public"."design_change_detail"."id" IS '主键';
COMMENT ON COLUMN "public"."design_change_detail"."change_id" IS '设变单ID';
COMMENT ON COLUMN "public"."design_change_detail"."item_type" IS '影响类型：1-模具 2-零件 3-物料';
COMMENT ON COLUMN "public"."design_change_detail"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."design_change_detail"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."design_change_detail"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."design_change_detail"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."design_change_detail"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."design_change_detail"."change_before" IS '变更前内容';
COMMENT ON COLUMN "public"."design_change_detail"."change_after" IS '变更后内容';
COMMENT ON COLUMN "public"."design_change_detail"."estimated_hours" IS '预估工时';
COMMENT ON COLUMN "public"."design_change_detail"."estimated_cost" IS '预估费用';
COMMENT ON COLUMN "public"."design_change_detail"."actual_hours" IS '实际工时';
COMMENT ON COLUMN "public"."design_change_detail"."actual_cost" IS '实际费用';
COMMENT ON COLUMN "public"."design_change_detail"."status" IS '状态：1-待执行 2-执行中 3-已完成';
COMMENT ON COLUMN "public"."design_change_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."design_change_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."design_change_detail"."updated_at" IS '更新时间';
COMMENT ON TABLE "public"."design_change_detail" IS '设变明细表';

-- ----------------------------
-- Table structure for design_change_execution
-- ----------------------------
DROP TABLE IF EXISTS "public"."design_change_execution";
CREATE TABLE "public"."design_change_execution" (
  "id" int8 NOT NULL DEFAULT nextval('design_change_execution_id_seq'::regclass),
  "change_id" int8 NOT NULL,
  "detail_id" int8,
  "execution_type" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "executor_id" int8 NOT NULL,
  "executor_name" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "start_time" timestamp(6),
  "end_time" timestamp(6),
  "work_content" text COLLATE "pg_catalog"."default",
  "result" text COLLATE "pg_catalog"."default",
  "status" int2 NOT NULL DEFAULT 1,
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP
)
;
COMMENT ON COLUMN "public"."design_change_execution"."id" IS '主键';
COMMENT ON COLUMN "public"."design_change_execution"."change_id" IS '设变单ID';
COMMENT ON COLUMN "public"."design_change_execution"."detail_id" IS '设变明细ID';
COMMENT ON COLUMN "public"."design_change_execution"."execution_type" IS '执行类型：设计修改/加工修改/物料更换';
COMMENT ON COLUMN "public"."design_change_execution"."executor_id" IS '执行人ID';
COMMENT ON COLUMN "public"."design_change_execution"."executor_name" IS '执行人姓名';
COMMENT ON COLUMN "public"."design_change_execution"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."design_change_execution"."end_time" IS '完成时间';
COMMENT ON COLUMN "public"."design_change_execution"."work_content" IS '工作内容';
COMMENT ON COLUMN "public"."design_change_execution"."result" IS '执行结果';
COMMENT ON COLUMN "public"."design_change_execution"."status" IS '状态：1-进行中 2-已完成 3-异常';
COMMENT ON COLUMN "public"."design_change_execution"."created_at" IS '创建时间';
COMMENT ON TABLE "public"."design_change_execution" IS '设变执行记录表';

-- ----------------------------
-- Table structure for design_change_item
-- ----------------------------
DROP TABLE IF EXISTS "public"."design_change_item";
CREATE TABLE "public"."design_change_item" (
  "id" int8 NOT NULL DEFAULT nextval('design_change_item_id_seq'::regclass),
  "change_id" int8 NOT NULL,
  "item_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "item_type" int2 NOT NULL,
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "part_name" varchar(200) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "process_id" int8,
  "process_name" varchar(200) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "before_content" text COLLATE "pg_catalog"."default",
  "after_content" text COLLATE "pg_catalog"."default",
  "change_reason" text COLLATE "pg_catalog"."default",
  "estimated_cost" numeric(14,2) DEFAULT NULL::numeric,
  "estimated_hours" numeric(10,2) DEFAULT NULL::numeric,
  "actual_cost" numeric(14,2) DEFAULT NULL::numeric,
  "actual_hours" numeric(10,2) DEFAULT NULL::numeric,
  "status" int2 DEFAULT 1,
  "executor_id" int8,
  "executor_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "start_time" timestamp(0) DEFAULT NULL::timestamp without time zone,
  "finish_time" timestamp(0) DEFAULT NULL::timestamp without time zone,
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "created_at" timestamp(0) NOT NULL,
  "updated_at" timestamp(0) DEFAULT NULL::timestamp without time zone,
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8 NOT NULL,
  "updated_by" int8,
  "operation_id" int8,
  "operation_no" varchar(50) COLLATE "pg_catalog"."default",
  "operation_name" varchar(200) COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."design_change_item"."id" IS '主键';
COMMENT ON COLUMN "public"."design_change_item"."change_id" IS '设变申请ID';
COMMENT ON COLUMN "public"."design_change_item"."item_no" IS '明细编号';
COMMENT ON COLUMN "public"."design_change_item"."item_type" IS '变更类型：1-零件变更 2-工艺变更 3-材料变更 4-其他';
COMMENT ON COLUMN "public"."design_change_item"."part_id" IS '关联零件ID';
COMMENT ON COLUMN "public"."design_change_item"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."design_change_item"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."design_change_item"."process_id" IS '关联工艺ID';
COMMENT ON COLUMN "public"."design_change_item"."process_name" IS '工艺名称';
COMMENT ON COLUMN "public"."design_change_item"."before_content" IS '变更前内容';
COMMENT ON COLUMN "public"."design_change_item"."after_content" IS '变更后内容';
COMMENT ON COLUMN "public"."design_change_item"."change_reason" IS '变更原因';
COMMENT ON COLUMN "public"."design_change_item"."estimated_cost" IS '预估费用';
COMMENT ON COLUMN "public"."design_change_item"."estimated_hours" IS '预估工时';
COMMENT ON COLUMN "public"."design_change_item"."actual_cost" IS '实际费用';
COMMENT ON COLUMN "public"."design_change_item"."actual_hours" IS '实际工时';
COMMENT ON COLUMN "public"."design_change_item"."status" IS '状态：1-待执行 2-执行中 3-已完成 4-已取消';
COMMENT ON COLUMN "public"."design_change_item"."executor_id" IS '执行人ID';
COMMENT ON COLUMN "public"."design_change_item"."executor_name" IS '执行人姓名';
COMMENT ON COLUMN "public"."design_change_item"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."design_change_item"."finish_time" IS '完成时间';
COMMENT ON COLUMN "public"."design_change_item"."remark" IS '备注';
COMMENT ON COLUMN "public"."design_change_item"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."design_change_item"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."design_change_item"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."design_change_item"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."design_change_item"."updated_by" IS '更新人ID';
COMMENT ON TABLE "public"."design_change_item" IS '设变明细表';

-- ----------------------------
-- Table structure for equipment
-- ----------------------------
DROP TABLE IF EXISTS "public"."equipment";
CREATE TABLE "public"."equipment" (
  "id" int8 NOT NULL DEFAULT nextval('equipment_id_seq'::regclass),
  "equipment_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "equipment_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "resource_group" varchar(100) COLLATE "pg_catalog"."default",
  "capacity" varchar(50) COLLATE "pg_catalog"."default",
  "production_capacity" varchar(50) COLLATE "pg_catalog"."default",
  "status" int2 NOT NULL,
  "created_by" int8 NOT NULL,
  "created_at" timestamp(0) NOT NULL,
  "updated_at" timestamp(0),
  "remark" text COLLATE "pg_catalog"."default",
  "is_deleted" int2 DEFAULT 0,
  "updated_by" int8,
  "category" varchar(100) COLLATE "pg_catalog"."default",
  "brand" varchar(100) COLLATE "pg_catalog"."default",
  "system_software" varchar(100) COLLATE "pg_catalog"."default",
  "travel_range" varchar(200) COLLATE "pg_catalog"."default",
  "model" varchar(100) COLLATE "pg_catalog"."default",
  "department" varchar(100) COLLATE "pg_catalog"."default",
  "commission_year_month" varchar(20) COLLATE "pg_catalog"."default",
  "machining_accuracy" varchar(100) COLLATE "pg_catalog"."default",
  "machining_range" varchar(200) COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."equipment"."id" IS '主键';
COMMENT ON COLUMN "public"."equipment"."equipment_code" IS '设备编码';
COMMENT ON COLUMN "public"."equipment"."equipment_name" IS '设备名称';
COMMENT ON COLUMN "public"."equipment"."resource_group" IS '资源组';
COMMENT ON COLUMN "public"."equipment"."capacity" IS '容量';
COMMENT ON COLUMN "public"."equipment"."production_capacity" IS '产能';
COMMENT ON COLUMN "public"."equipment"."status" IS '状态：1-正常，2-维修，3-报废';
COMMENT ON COLUMN "public"."equipment"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."equipment"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."equipment"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."equipment"."remark" IS '备注';
COMMENT ON COLUMN "public"."equipment"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."equipment"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."equipment"."category" IS '类别';
COMMENT ON COLUMN "public"."equipment"."brand" IS '品牌';
COMMENT ON COLUMN "public"."equipment"."system_software" IS '系统软件';
COMMENT ON COLUMN "public"."equipment"."travel_range" IS '机台行程';
COMMENT ON COLUMN "public"."equipment"."model" IS '设备型号';
COMMENT ON COLUMN "public"."equipment"."department" IS '使用部门';
COMMENT ON COLUMN "public"."equipment"."commission_year_month" IS '启用年月';
COMMENT ON COLUMN "public"."equipment"."machining_accuracy" IS '加工精度';
COMMENT ON COLUMN "public"."equipment"."machining_range" IS '可加工范围';
COMMENT ON TABLE "public"."equipment" IS '主资源表';

-- ----------------------------
-- Table structure for equipment_operation
-- ----------------------------
DROP TABLE IF EXISTS "public"."equipment_operation";
CREATE TABLE "public"."equipment_operation" (
  "id" int8 NOT NULL DEFAULT nextval('equipment_operation_id_seq'::regclass),
  "equipment_id" int8 NOT NULL,
  "operation_id" int8 NOT NULL,
  "is_supported" int2,
  "processing_time" int4,
  "efficiency" float8,
  "setup_time" int4,
  "max_batch_size" int4,
  "notes" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT now(),
  "updated_at" timestamp(6) DEFAULT now(),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."equipment_operation"."id" IS '主键';
COMMENT ON COLUMN "public"."equipment_operation"."equipment_id" IS '设备ID';
COMMENT ON COLUMN "public"."equipment_operation"."operation_id" IS '工序ID';
COMMENT ON COLUMN "public"."equipment_operation"."is_supported" IS '是否支持';
COMMENT ON COLUMN "public"."equipment_operation"."processing_time" IS '加工时间(分钟)';
COMMENT ON COLUMN "public"."equipment_operation"."efficiency" IS '效率系数';
COMMENT ON COLUMN "public"."equipment_operation"."setup_time" IS '调机时间(分钟)';
COMMENT ON COLUMN "public"."equipment_operation"."max_batch_size" IS '最大批号';
COMMENT ON COLUMN "public"."equipment_operation"."notes" IS '备注';
COMMENT ON COLUMN "public"."equipment_operation"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."equipment_operation"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."equipment_operation"."is_deleted" IS '是否删除';
COMMENT ON COLUMN "public"."equipment_operation"."created_by" IS '创建者';
COMMENT ON COLUMN "public"."equipment_operation"."updated_by" IS '更新者';

-- ----------------------------
-- Table structure for equipment_time_window
-- ----------------------------
DROP TABLE IF EXISTS "public"."equipment_time_window";
CREATE TABLE "public"."equipment_time_window" (
  "id" int8 NOT NULL DEFAULT nextval('equipment_time_window_id_seq'::regclass),
  "equipment_id" int8 NOT NULL,
  "start_time" time(6) NOT NULL,
  "end_time" time(6) NOT NULL,
  "time_window_type" varchar(50) COLLATE "pg_catalog"."default",
  "weekday" int4,
  "description" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;

-- ----------------------------
-- Table structure for equipment_unavailable
-- ----------------------------
DROP TABLE IF EXISTS "public"."equipment_unavailable";
CREATE TABLE "public"."equipment_unavailable" (
  "unavailable_id" int8 NOT NULL DEFAULT nextval('equipment_unavailable_unavailable_id_seq'::regclass),
  "equipment_id" int8 NOT NULL,
  "start_time" timestamp(6) NOT NULL,
  "end_time" timestamp(6) NOT NULL,
  "type" varchar(50) COLLATE "pg_catalog"."default",
  "is_hard_constraint" bool,
  "status" varchar(50) COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT now(),
  "updated_at" timestamp(6) DEFAULT now(),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."equipment_unavailable"."unavailable_id" IS '主键';
COMMENT ON COLUMN "public"."equipment_unavailable"."equipment_id" IS '设备ID';
COMMENT ON COLUMN "public"."equipment_unavailable"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."equipment_unavailable"."end_time" IS '结束时间';
COMMENT ON COLUMN "public"."equipment_unavailable"."type" IS '不可用类型';
COMMENT ON COLUMN "public"."equipment_unavailable"."is_hard_constraint" IS '是否硬约束';
COMMENT ON COLUMN "public"."equipment_unavailable"."status" IS '状态';
COMMENT ON COLUMN "public"."equipment_unavailable"."description" IS '描述';
COMMENT ON COLUMN "public"."equipment_unavailable"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."equipment_unavailable"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."equipment_unavailable"."is_deleted" IS '是否删除';
COMMENT ON COLUMN "public"."equipment_unavailable"."created_by" IS '创建者';
COMMENT ON COLUMN "public"."equipment_unavailable"."updated_by" IS '更新者';

-- ----------------------------
-- Table structure for gen_table
-- ----------------------------
DROP TABLE IF EXISTS "public"."gen_table";
CREATE TABLE "public"."gen_table" (
  "table_id" int8 NOT NULL DEFAULT nextval('gen_table_table_id_seq'::regclass),
  "table_name" varchar(200) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "table_comment" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "sub_table_name" varchar(64) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "sub_table_fk_name" varchar(64) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "class_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "tpl_category" varchar(200) COLLATE "pg_catalog"."default" DEFAULT 'crud'::character varying,
  "tpl_web_type" varchar(30) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "package_name" varchar(100) COLLATE "pg_catalog"."default",
  "module_name" varchar(30) COLLATE "pg_catalog"."default",
  "business_name" varchar(30) COLLATE "pg_catalog"."default",
  "function_name" varchar(50) COLLATE "pg_catalog"."default",
  "function_author" varchar(50) COLLATE "pg_catalog"."default",
  "gen_type" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "gen_path" varchar(200) COLLATE "pg_catalog"."default" DEFAULT '/'::character varying,
  "options" varchar(1000) COLLATE "pg_catalog"."default",
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."gen_table"."table_id" IS '编号';
COMMENT ON COLUMN "public"."gen_table"."table_name" IS '表名称';
COMMENT ON COLUMN "public"."gen_table"."table_comment" IS '表描述';
COMMENT ON COLUMN "public"."gen_table"."sub_table_name" IS '关联子表的表名';
COMMENT ON COLUMN "public"."gen_table"."sub_table_fk_name" IS '子表关联的外键名';
COMMENT ON COLUMN "public"."gen_table"."class_name" IS '实体类名称';
COMMENT ON COLUMN "public"."gen_table"."tpl_category" IS '使用的模板（crud单表操作 tree树表操作）';
COMMENT ON COLUMN "public"."gen_table"."tpl_web_type" IS '前端模板类型（element-ui模版 element-plus模版）';
COMMENT ON COLUMN "public"."gen_table"."package_name" IS '生成包路径';
COMMENT ON COLUMN "public"."gen_table"."module_name" IS '生成模块名';
COMMENT ON COLUMN "public"."gen_table"."business_name" IS '生成业务名';
COMMENT ON COLUMN "public"."gen_table"."function_name" IS '生成功能名';
COMMENT ON COLUMN "public"."gen_table"."function_author" IS '生成功能作者';
COMMENT ON COLUMN "public"."gen_table"."gen_type" IS '生成代码方式（0zip压缩包 1自定义路径）';
COMMENT ON COLUMN "public"."gen_table"."gen_path" IS '生成路径（不填默认项目路径）';
COMMENT ON COLUMN "public"."gen_table"."options" IS '其它生成选项';
COMMENT ON COLUMN "public"."gen_table"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."gen_table"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."gen_table"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."gen_table"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."gen_table"."remark" IS '备注';
COMMENT ON TABLE "public"."gen_table" IS '代码生成业务表';

-- ----------------------------
-- Table structure for gen_table_column
-- ----------------------------
DROP TABLE IF EXISTS "public"."gen_table_column";
CREATE TABLE "public"."gen_table_column" (
  "column_id" int8 NOT NULL DEFAULT nextval('gen_table_column_column_id_seq'::regclass),
  "table_id" int8,
  "column_name" varchar(200) COLLATE "pg_catalog"."default",
  "column_comment" varchar(500) COLLATE "pg_catalog"."default",
  "column_type" varchar(100) COLLATE "pg_catalog"."default",
  "python_type" varchar(500) COLLATE "pg_catalog"."default",
  "python_field" varchar(200) COLLATE "pg_catalog"."default",
  "is_pk" char(1) COLLATE "pg_catalog"."default",
  "is_increment" char(1) COLLATE "pg_catalog"."default",
  "is_required" char(1) COLLATE "pg_catalog"."default",
  "is_unique" char(1) COLLATE "pg_catalog"."default",
  "is_insert" char(1) COLLATE "pg_catalog"."default",
  "is_edit" char(1) COLLATE "pg_catalog"."default",
  "is_list" char(1) COLLATE "pg_catalog"."default",
  "is_query" char(1) COLLATE "pg_catalog"."default",
  "query_type" varchar(200) COLLATE "pg_catalog"."default" DEFAULT 'EQ'::character varying,
  "html_type" varchar(200) COLLATE "pg_catalog"."default",
  "dict_type" varchar(200) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "sort" int4,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0)
)
;
COMMENT ON COLUMN "public"."gen_table_column"."column_id" IS '编号';
COMMENT ON COLUMN "public"."gen_table_column"."table_id" IS '归属表编号';
COMMENT ON COLUMN "public"."gen_table_column"."column_name" IS '列名称';
COMMENT ON COLUMN "public"."gen_table_column"."column_comment" IS '列描述';
COMMENT ON COLUMN "public"."gen_table_column"."column_type" IS '列类型';
COMMENT ON COLUMN "public"."gen_table_column"."python_type" IS 'PYTHON类型';
COMMENT ON COLUMN "public"."gen_table_column"."python_field" IS 'PYTHON字段名';
COMMENT ON COLUMN "public"."gen_table_column"."is_pk" IS '是否主键（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."is_increment" IS '是否自增（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."is_required" IS '是否必填（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."is_unique" IS '是否唯一（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."is_insert" IS '是否为插入字段（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."is_edit" IS '是否编辑字段（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."is_list" IS '是否列表字段（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."is_query" IS '是否查询字段（1是）';
COMMENT ON COLUMN "public"."gen_table_column"."query_type" IS '查询方式（等于、不等于、大于、小于、范围）';
COMMENT ON COLUMN "public"."gen_table_column"."html_type" IS '显示类型（文本框、文本域、下拉框、复选框、单选框、日期控件）';
COMMENT ON COLUMN "public"."gen_table_column"."dict_type" IS '字典类型';
COMMENT ON COLUMN "public"."gen_table_column"."sort" IS '排序';
COMMENT ON COLUMN "public"."gen_table_column"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."gen_table_column"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."gen_table_column"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."gen_table_column"."update_time" IS '更新时间';
COMMENT ON TABLE "public"."gen_table_column" IS '代码生成业务表字段';

-- ----------------------------
-- Table structure for inbound_allocation
-- ----------------------------
DROP TABLE IF EXISTS "public"."inbound_allocation";
CREATE TABLE "public"."inbound_allocation" (
  "id" int8 NOT NULL DEFAULT nextval('inbound_allocation_id_seq'::regclass),
  "inbound_id" int8 NOT NULL,
  "inbound_no" varchar(50) COLLATE "pg_catalog"."default",
  "inbound_detail_id" int8,
  "material_id" int8,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "allocated_quantity" numeric(10,3),
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "bom_id" int8,
  "bom_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "batch_no" varchar(50) COLLATE "pg_catalog"."default",
  "status" int2 DEFAULT 0,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."inbound_allocation"."id" IS '主键';
COMMENT ON COLUMN "public"."inbound_allocation"."inbound_id" IS '入库单ID';
COMMENT ON COLUMN "public"."inbound_allocation"."inbound_no" IS '入库单号';
COMMENT ON COLUMN "public"."inbound_allocation"."inbound_detail_id" IS '入库明细ID';
COMMENT ON COLUMN "public"."inbound_allocation"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."inbound_allocation"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."inbound_allocation"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."inbound_allocation"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."inbound_allocation"."unit" IS '单位';
COMMENT ON COLUMN "public"."inbound_allocation"."allocated_quantity" IS '分配数量';
COMMENT ON COLUMN "public"."inbound_allocation"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."inbound_allocation"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."inbound_allocation"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."inbound_allocation"."bom_id" IS 'BOM ID';
COMMENT ON COLUMN "public"."inbound_allocation"."bom_no" IS 'BOM编号';
COMMENT ON COLUMN "public"."inbound_allocation"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."inbound_allocation"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."inbound_allocation"."batch_no" IS '批次号';
COMMENT ON COLUMN "public"."inbound_allocation"."status" IS '状态：0-已分配，1-已领料，2-已消耗';
COMMENT ON COLUMN "public"."inbound_allocation"."remark" IS '备注';
COMMENT ON COLUMN "public"."inbound_allocation"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."inbound_allocation"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."inbound_allocation"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."inbound_allocation"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."inbound_allocation" IS '入库分配表';

-- ----------------------------
-- Table structure for material
-- ----------------------------
DROP TABLE IF EXISTS "public"."material";
CREATE TABLE "public"."material" (
  "id" int8 NOT NULL DEFAULT nextval('material_id_seq'::regclass),
  "material_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "material_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "category" varchar(50) COLLATE "pg_catalog"."default",
  "specification" varchar(100) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "unit_price" numeric(10,2),
  "stock_quantity" numeric(10,3) DEFAULT 0,
  "safety_stock" numeric(10,3) DEFAULT 0,
  "supplier_id" int8,
  "supplier_name" varchar(100) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(0) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."material"."id" IS '主键';
COMMENT ON COLUMN "public"."material"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."material"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."material"."category" IS '类别：钢材/铜材/标准件/配件/耗材';
COMMENT ON COLUMN "public"."material"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."material"."unit" IS '基本单位：KG/PCS/SET';
COMMENT ON COLUMN "public"."material"."unit_price" IS '单价';
COMMENT ON COLUMN "public"."material"."stock_quantity" IS '库存数量';
COMMENT ON COLUMN "public"."material"."safety_stock" IS '安全库存';
COMMENT ON COLUMN "public"."material"."supplier_id" IS '默认供应商ID';
COMMENT ON COLUMN "public"."material"."supplier_name" IS '默认供应商名称';
COMMENT ON COLUMN "public"."material"."remark" IS '备注';
COMMENT ON COLUMN "public"."material"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."material"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."material"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."material"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."material" IS '物料主数据表';

-- ----------------------------
-- Table structure for material_batch
-- ----------------------------
DROP TABLE IF EXISTS "public"."material_batch";
CREATE TABLE "public"."material_batch" (
  "id" int8 NOT NULL DEFAULT nextval('material_batch_id_seq'::regclass),
  "batch_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "material_id" int8 NOT NULL,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "quantity" numeric(10,3),
  "remaining_quantity" numeric(10,3),
  "unit_price" numeric(10,2),
  "partner_id" int8,
  "partner_name" varchar(200) COLLATE "pg_catalog"."default",
  "supplier_batch_no" varchar(50) COLLATE "pg_catalog"."default",
  "inbound_id" int8,
  "inbound_no" varchar(50) COLLATE "pg_catalog"."default",
  "production_date" timestamp(0),
  "expiry_date" timestamp(0),
  "warehouse" varchar(100) COLLATE "pg_catalog"."default",
  "location" varchar(100) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'available'::character varying,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0)
)
;
COMMENT ON COLUMN "public"."material_batch"."id" IS '主键';
COMMENT ON COLUMN "public"."material_batch"."batch_no" IS '批次号';
COMMENT ON COLUMN "public"."material_batch"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."material_batch"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."material_batch"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."material_batch"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."material_batch"."unit" IS '单位';
COMMENT ON COLUMN "public"."material_batch"."quantity" IS '批次数量';
COMMENT ON COLUMN "public"."material_batch"."remaining_quantity" IS '剩余数量';
COMMENT ON COLUMN "public"."material_batch"."unit_price" IS '单价';
COMMENT ON COLUMN "public"."material_batch"."partner_id" IS '供应商ID';
COMMENT ON COLUMN "public"."material_batch"."partner_name" IS '供应商名称';
COMMENT ON COLUMN "public"."material_batch"."supplier_batch_no" IS '供应商批次号';
COMMENT ON COLUMN "public"."material_batch"."inbound_id" IS '入库单ID';
COMMENT ON COLUMN "public"."material_batch"."inbound_no" IS '入库单号';
COMMENT ON COLUMN "public"."material_batch"."production_date" IS '生产日期';
COMMENT ON COLUMN "public"."material_batch"."expiry_date" IS '有效期';
COMMENT ON COLUMN "public"."material_batch"."warehouse" IS '存放仓库';
COMMENT ON COLUMN "public"."material_batch"."location" IS '存放位置';
COMMENT ON COLUMN "public"."material_batch"."status" IS '状态：available-可用，locked-锁定，depleted-耗尽';
COMMENT ON COLUMN "public"."material_batch"."remark" IS '备注';
COMMENT ON COLUMN "public"."material_batch"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."material_batch"."updated_at" IS '更新时间';
COMMENT ON TABLE "public"."material_batch" IS '物料批次表';

-- ----------------------------
-- Table structure for material_check_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."material_check_detail";
CREATE TABLE "public"."material_check_detail" (
  "id" int8 NOT NULL DEFAULT nextval('material_check_detail_id_seq'::regclass),
  "record_id" int8 NOT NULL,
  "check_no" varchar(50) COLLATE "pg_catalog"."default",
  "bom_id" int8,
  "material_id" int8,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "required_quantity" numeric(10,3),
  "available_quantity" numeric(10,3) DEFAULT 0,
  "shortage_quantity" numeric(10,3) DEFAULT 0,
  "is_complete" int2 DEFAULT 0,
  "part_id" int8,
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0)
)
;
COMMENT ON COLUMN "public"."material_check_detail"."id" IS '主键';
COMMENT ON COLUMN "public"."material_check_detail"."record_id" IS '检查记录ID';
COMMENT ON COLUMN "public"."material_check_detail"."check_no" IS '检查单号';
COMMENT ON COLUMN "public"."material_check_detail"."bom_id" IS 'BOM ID';
COMMENT ON COLUMN "public"."material_check_detail"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."material_check_detail"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."material_check_detail"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."material_check_detail"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."material_check_detail"."unit" IS '单位';
COMMENT ON COLUMN "public"."material_check_detail"."required_quantity" IS '需求数量';
COMMENT ON COLUMN "public"."material_check_detail"."available_quantity" IS '可用库存';
COMMENT ON COLUMN "public"."material_check_detail"."shortage_quantity" IS '缺料数量';
COMMENT ON COLUMN "public"."material_check_detail"."is_complete" IS '是否齐套：0-否，1-是';
COMMENT ON COLUMN "public"."material_check_detail"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."material_check_detail"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."material_check_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."material_check_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."material_check_detail"."updated_at" IS '更新时间';
COMMENT ON TABLE "public"."material_check_detail" IS '物料齐套检查明细表';

-- ----------------------------
-- Table structure for material_check_record
-- ----------------------------
DROP TABLE IF EXISTS "public"."material_check_record";
CREATE TABLE "public"."material_check_record" (
  "id" int8 NOT NULL DEFAULT nextval('material_check_record_id_seq'::regclass),
  "check_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8 NOT NULL,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "project_id" int8,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_name" varchar(200) COLLATE "pg_catalog"."default",
  "total_items" int4 DEFAULT 0,
  "complete_items" int4 DEFAULT 0,
  "incomplete_items" int4 DEFAULT 0,
  "complete_rate" numeric(5,2) DEFAULT 0,
  "status" int2 DEFAULT 0,
  "check_result" int2,
  "checker_id" int8,
  "checker_name" varchar(50) COLLATE "pg_catalog"."default",
  "check_time" timestamp(0),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."material_check_record"."id" IS '主键';
COMMENT ON COLUMN "public"."material_check_record"."check_no" IS '检查单号';
COMMENT ON COLUMN "public"."material_check_record"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."material_check_record"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."material_check_record"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."material_check_record"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."material_check_record"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."material_check_record"."project_name" IS '项目名称';
COMMENT ON COLUMN "public"."material_check_record"."total_items" IS '物料总项数';
COMMENT ON COLUMN "public"."material_check_record"."complete_items" IS '齐套项数';
COMMENT ON COLUMN "public"."material_check_record"."incomplete_items" IS '缺料项数';
COMMENT ON COLUMN "public"."material_check_record"."complete_rate" IS '齐套率(%)';
COMMENT ON COLUMN "public"."material_check_record"."status" IS '状态：0-检查中，1-已完成';
COMMENT ON COLUMN "public"."material_check_record"."check_result" IS '检查结果：0-不齐套，1-齐套';
COMMENT ON COLUMN "public"."material_check_record"."checker_id" IS '检查人ID';
COMMENT ON COLUMN "public"."material_check_record"."checker_name" IS '检查人姓名';
COMMENT ON COLUMN "public"."material_check_record"."check_time" IS '检查时间';
COMMENT ON COLUMN "public"."material_check_record"."remark" IS '备注';
COMMENT ON COLUMN "public"."material_check_record"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."material_check_record"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."material_check_record"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."material_check_record"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."material_check_record"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."material_check_record" IS '物料齐套检查记录表';

-- ----------------------------
-- Table structure for material_inbound
-- ----------------------------
DROP TABLE IF EXISTS "public"."material_inbound";
CREATE TABLE "public"."material_inbound" (
  "id" int8 NOT NULL DEFAULT nextval('material_inbound_id_seq'::regclass),
  "inbound_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "order_id" int8,
  "order_no" varchar(50) COLLATE "pg_catalog"."default",
  "partner_id" int8,
  "partner_name" varchar(200) COLLATE "pg_catalog"."default",
  "inbound_type" int2 DEFAULT 1,
  "total_quantity" numeric(10,3) DEFAULT 0,
  "total_amount" numeric(12,2) DEFAULT 0,
  "status" int2 DEFAULT 0,
  "inbound_date" timestamp(0),
  "warehouse" varchar(100) COLLATE "pg_catalog"."default",
  "inspector_id" int8,
  "inspector_name" varchar(50) COLLATE "pg_catalog"."default",
  "inspect_time" timestamp(0),
  "inspect_result" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."material_inbound"."id" IS '主键';
COMMENT ON COLUMN "public"."material_inbound"."inbound_no" IS '入库单号';
COMMENT ON COLUMN "public"."material_inbound"."order_id" IS '采购订单ID';
COMMENT ON COLUMN "public"."material_inbound"."order_no" IS '采购订单号';
COMMENT ON COLUMN "public"."material_inbound"."partner_id" IS '供应商ID';
COMMENT ON COLUMN "public"."material_inbound"."partner_name" IS '供应商名称';
COMMENT ON COLUMN "public"."material_inbound"."inbound_type" IS '入库类型：1-采购入库，2-退货入库，3-其他入库';
COMMENT ON COLUMN "public"."material_inbound"."total_quantity" IS '入库总数量';
COMMENT ON COLUMN "public"."material_inbound"."total_amount" IS '入库总金额';
COMMENT ON COLUMN "public"."material_inbound"."status" IS '状态：0-待入库，1-已入库，2-已取消';
COMMENT ON COLUMN "public"."material_inbound"."inbound_date" IS '入库日期';
COMMENT ON COLUMN "public"."material_inbound"."warehouse" IS '入库仓库';
COMMENT ON COLUMN "public"."material_inbound"."inspector_id" IS '检验人ID';
COMMENT ON COLUMN "public"."material_inbound"."inspector_name" IS '检验人姓名';
COMMENT ON COLUMN "public"."material_inbound"."inspect_time" IS '检验时间';
COMMENT ON COLUMN "public"."material_inbound"."inspect_result" IS '检验结果：0-待检，1-合格，2-不合格';
COMMENT ON COLUMN "public"."material_inbound"."remark" IS '备注';
COMMENT ON COLUMN "public"."material_inbound"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."material_inbound"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."material_inbound"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."material_inbound"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."material_inbound"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."material_inbound" IS '物料入库单表';

-- ----------------------------
-- Table structure for material_inbound_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."material_inbound_detail";
CREATE TABLE "public"."material_inbound_detail" (
  "id" int8 NOT NULL DEFAULT nextval('material_inbound_detail_id_seq'::regclass),
  "inbound_id" int8 NOT NULL,
  "inbound_no" varchar(50) COLLATE "pg_catalog"."default",
  "order_detail_id" int8,
  "bom_id" int8,
  "material_id" int8,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "order_quantity" numeric(10,3),
  "inbound_quantity" numeric(10,3),
  "qualified_quantity" numeric(10,3),
  "unqualified_quantity" numeric(10,3),
  "unit_price" numeric(10,2),
  "total_price" numeric(12,2),
  "batch_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "production_date" timestamp(0),
  "expiry_date" timestamp(0),
  "inspect_result" int2,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0)
)
;
COMMENT ON COLUMN "public"."material_inbound_detail"."id" IS '主键';
COMMENT ON COLUMN "public"."material_inbound_detail"."inbound_id" IS '入库单ID';
COMMENT ON COLUMN "public"."material_inbound_detail"."inbound_no" IS '入库单号';
COMMENT ON COLUMN "public"."material_inbound_detail"."order_detail_id" IS '采购订单明细ID';
COMMENT ON COLUMN "public"."material_inbound_detail"."bom_id" IS 'BOM ID';
COMMENT ON COLUMN "public"."material_inbound_detail"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."material_inbound_detail"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."material_inbound_detail"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."material_inbound_detail"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."material_inbound_detail"."unit" IS '单位';
COMMENT ON COLUMN "public"."material_inbound_detail"."order_quantity" IS '订单数量';
COMMENT ON COLUMN "public"."material_inbound_detail"."inbound_quantity" IS '入库数量';
COMMENT ON COLUMN "public"."material_inbound_detail"."qualified_quantity" IS '合格数量';
COMMENT ON COLUMN "public"."material_inbound_detail"."unqualified_quantity" IS '不合格数量';
COMMENT ON COLUMN "public"."material_inbound_detail"."unit_price" IS '单价';
COMMENT ON COLUMN "public"."material_inbound_detail"."total_price" IS '总价';
COMMENT ON COLUMN "public"."material_inbound_detail"."batch_no" IS '批次号';
COMMENT ON COLUMN "public"."material_inbound_detail"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."material_inbound_detail"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."material_inbound_detail"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."material_inbound_detail"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."material_inbound_detail"."production_date" IS '生产日期';
COMMENT ON COLUMN "public"."material_inbound_detail"."expiry_date" IS '有效期';
COMMENT ON COLUMN "public"."material_inbound_detail"."inspect_result" IS '检验结果：0-待检，1-合格，2-不合格';
COMMENT ON COLUMN "public"."material_inbound_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."material_inbound_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."material_inbound_detail"."updated_at" IS '更新时间';
COMMENT ON TABLE "public"."material_inbound_detail" IS '物料入库明细表';

-- ----------------------------
-- Table structure for md_equipment_type
-- ----------------------------
DROP TABLE IF EXISTS "public"."md_equipment_type";
CREATE TABLE "public"."md_equipment_type" (
  "id" int8 NOT NULL DEFAULT nextval('md_equipment_type_id_seq'::regclass),
  "type_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "type_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "category" varchar(50) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT now(),
  "updated_at" timestamp(6) DEFAULT now(),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."md_equipment_type"."id" IS '主键';
COMMENT ON COLUMN "public"."md_equipment_type"."type_no" IS '类型编号';
COMMENT ON COLUMN "public"."md_equipment_type"."type_name" IS '类型名称';
COMMENT ON COLUMN "public"."md_equipment_type"."category" IS '类别';
COMMENT ON COLUMN "public"."md_equipment_type"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."md_equipment_type"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."md_equipment_type"."is_deleted" IS '是否删除';
COMMENT ON COLUMN "public"."md_equipment_type"."created_by" IS '创建者';
COMMENT ON COLUMN "public"."md_equipment_type"."updated_by" IS '更新者';
COMMENT ON TABLE "public"."md_equipment_type" IS '设备类型表';

-- ----------------------------
-- Table structure for md_operation
-- ----------------------------
DROP TABLE IF EXISTS "public"."md_operation";
CREATE TABLE "public"."md_operation" (
  "id" int8 NOT NULL DEFAULT nextval('md_operation_id_seq'::regclass),
  "operation_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "operation_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "description" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."md_operation"."id" IS '主键';
COMMENT ON COLUMN "public"."md_operation"."operation_no" IS '工序编号';
COMMENT ON COLUMN "public"."md_operation"."operation_name" IS '工序名称';
COMMENT ON COLUMN "public"."md_operation"."description" IS '工序描述';
COMMENT ON COLUMN "public"."md_operation"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."md_operation"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."md_operation"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."md_operation"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."md_operation"."updated_by" IS '更新人';

-- ----------------------------
-- Table structure for md_unit
-- ----------------------------
DROP TABLE IF EXISTS "public"."md_unit";
CREATE TABLE "public"."md_unit" (
  "id" int8 NOT NULL DEFAULT nextval('md_unit_id_seq'::regclass),
  "unit_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "unit_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "unit_type" int2 NOT NULL,
  "contact_name" varchar(100) COLLATE "pg_catalog"."default",
  "contact_phone" varchar(30) COLLATE "pg_catalog"."default",
  "payment_terms" varchar(50) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."md_unit"."id" IS '主键';
COMMENT ON COLUMN "public"."md_unit"."unit_code" IS '单位编码';
COMMENT ON COLUMN "public"."md_unit"."unit_name" IS '单位名称';
COMMENT ON COLUMN "public"."md_unit"."unit_type" IS '单位类型：1-客户，2-供应商，3-委外';
COMMENT ON COLUMN "public"."md_unit"."contact_name" IS '联系人';
COMMENT ON COLUMN "public"."md_unit"."contact_phone" IS '联系电话';
COMMENT ON COLUMN "public"."md_unit"."payment_terms" IS '付款条件';
COMMENT ON COLUMN "public"."md_unit"."status" IS '状态：active-启用，inactive-停用';
COMMENT ON COLUMN "public"."md_unit"."remark" IS '备注';
COMMENT ON COLUMN "public"."md_unit"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."md_unit"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."md_unit"."is_deleted" IS '是否删除';
COMMENT ON COLUMN "public"."md_unit"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."md_unit"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."md_unit" IS '往来单位表';

-- ----------------------------
-- Table structure for mold
-- ----------------------------
DROP TABLE IF EXISTS "public"."mold";
CREATE TABLE "public"."mold" (
  "id" int8 NOT NULL DEFAULT nextval('mold_id_seq'::regclass),
  "mold_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "project_id" int8,
  "mold_type" varchar(50) COLLATE "pg_catalog"."default",
  "cavity_num" int4,
  "material" varchar(100) COLLATE "pg_catalog"."default",
  "weight" numeric(10,2),
  "dimension" varchar(100) COLLATE "pg_catalog"."default",
  "drawing_no" varchar(50) COLLATE "pg_catalog"."default",
  "drawing_version" varchar(20) COLLATE "pg_catalog"."default",
  "quantity" int4,
  "completed_quantity" int4 DEFAULT 0,
  "material_complete" int2 DEFAULT 0,
  "part_complete" int2 DEFAULT 0,
  "material_complete_date" timestamp(0),
  "part_complete_date" timestamp(0),
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "planned_start_time" timestamp(0),
  "planned_end_time" timestamp(0),
  "actual_end_time" timestamp(0),
  "production_end_time" timestamp(0),
  "priority" int2,
  "assembly_status" int2,
  "is_complete" int2,
  "is_outsourced" int2,
  "outsource_status" varchar(50) COLLATE "pg_catalog"."default",
  "outsource_supplier_id" int8,
  "outsource_supplier_name" varchar(100) COLLATE "pg_catalog"."default",
  "outsource_id" varchar(32) COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "trial_status" int2 DEFAULT 0,
  "trial_count" int2 DEFAULT 0,
  "trial_date" timestamp(6),
  "trial_result" text COLLATE "pg_catalog"."default",
  "actual_start_time" timestamp(0)
)
;
COMMENT ON COLUMN "public"."mold"."id" IS '主键';
COMMENT ON COLUMN "public"."mold"."mold_no" IS '模具编号（唯一）';
COMMENT ON COLUMN "public"."mold"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."mold"."project_id" IS '项目ID（外键→md_project）';
COMMENT ON COLUMN "public"."mold"."mold_type" IS '模具类型';
COMMENT ON COLUMN "public"."mold"."cavity_num" IS '型腔数';
COMMENT ON COLUMN "public"."mold"."material" IS '模具材料';
COMMENT ON COLUMN "public"."mold"."weight" IS '重量(KG)';
COMMENT ON COLUMN "public"."mold"."dimension" IS '外形尺寸';
COMMENT ON COLUMN "public"."mold"."drawing_no" IS '图号';
COMMENT ON COLUMN "public"."mold"."drawing_version" IS '图纸版本';
COMMENT ON COLUMN "public"."mold"."quantity" IS '模具数量';
COMMENT ON COLUMN "public"."mold"."completed_quantity" IS '已完成数量';
COMMENT ON COLUMN "public"."mold"."material_complete" IS '物料齐套：0-否 1-是';
COMMENT ON COLUMN "public"."mold"."part_complete" IS '零件齐套：0-否 1-是';
COMMENT ON COLUMN "public"."mold"."material_complete_date" IS '物料齐套日期';
COMMENT ON COLUMN "public"."mold"."part_complete_date" IS '零件齐套日期';
COMMENT ON COLUMN "public"."mold"."status" IS '状态：designing/machining/assembling/completed';
COMMENT ON COLUMN "public"."mold"."planned_start_time" IS '计划开始时间';
COMMENT ON COLUMN "public"."mold"."planned_end_time" IS '预计完成时间';
COMMENT ON COLUMN "public"."mold"."actual_end_time" IS '实际完成时间';
COMMENT ON COLUMN "public"."mold"."production_end_time" IS '排产完成时间';
COMMENT ON COLUMN "public"."mold"."priority" IS '优先级';
COMMENT ON COLUMN "public"."mold"."assembly_status" IS '组装状态（0-待组装，1-组装中，2-组装成功，3-组装失败）';
COMMENT ON COLUMN "public"."mold"."is_complete" IS '是否齐套（0-否，1-是）';
COMMENT ON COLUMN "public"."mold"."is_outsourced" IS '是否委外（0-内部，1-委外）';
COMMENT ON COLUMN "public"."mold"."outsource_status" IS '委外状态';
COMMENT ON COLUMN "public"."mold"."outsource_supplier_id" IS '委外供应商ID';
COMMENT ON COLUMN "public"."mold"."outsource_supplier_name" IS '委外供应商名字';
COMMENT ON COLUMN "public"."mold"."outsource_id" IS '委外工单ID';
COMMENT ON COLUMN "public"."mold"."description" IS '描述';
COMMENT ON COLUMN "public"."mold"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."mold"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."mold"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."mold"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."mold"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."mold"."project_no" IS '项目编号（冗余字段）';
COMMENT ON COLUMN "public"."mold"."trial_status" IS '试模状态：0-待试模 1-试模中 2-试模成功 3-试模失败';
COMMENT ON COLUMN "public"."mold"."trial_count" IS '试模次数';
COMMENT ON COLUMN "public"."mold"."trial_date" IS '最近试模日期';
COMMENT ON COLUMN "public"."mold"."trial_result" IS '试模结果/问题描述';
COMMENT ON COLUMN "public"."mold"."actual_start_time" IS '实际开始时间';
COMMENT ON TABLE "public"."mold" IS '模具表';

-- ----------------------------
-- Table structure for mold_amount
-- ----------------------------
DROP TABLE IF EXISTS "public"."mold_amount";
CREATE TABLE "public"."mold_amount" (
  "id" int8 NOT NULL DEFAULT nextval('mold_amount_id_seq'::regclass),
  "mold_id" int8 NOT NULL,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_id" int8,
  "contract_id" int8,
  "unit_price" numeric(14,2) NOT NULL,
  "quantity" int4 NOT NULL,
  "total_amount" numeric(14,2) NOT NULL,
  "tax_rate" numeric(5,2),
  "tax_amount" numeric(14,2),
  "pretax_amount" numeric(14,2),
  "amount_type" varchar(20) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6),
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."mold_amount"."id" IS '主键ID';
COMMENT ON COLUMN "public"."mold_amount"."mold_id" IS '关联模具ID';
COMMENT ON COLUMN "public"."mold_amount"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."mold_amount"."project_id" IS '关联项目ID';
COMMENT ON COLUMN "public"."mold_amount"."contract_id" IS '关联合同ID';
COMMENT ON COLUMN "public"."mold_amount"."unit_price" IS '模具单价';
COMMENT ON COLUMN "public"."mold_amount"."quantity" IS '模具数量(套)';
COMMENT ON COLUMN "public"."mold_amount"."total_amount" IS '模具总价';
COMMENT ON COLUMN "public"."mold_amount"."tax_rate" IS '税率(%)';
COMMENT ON COLUMN "public"."mold_amount"."tax_amount" IS '税额';
COMMENT ON COLUMN "public"."mold_amount"."pretax_amount" IS '未税金额';
COMMENT ON COLUMN "public"."mold_amount"."amount_type" IS '金额类型';
COMMENT ON COLUMN "public"."mold_amount"."remark" IS '备注';
COMMENT ON COLUMN "public"."mold_amount"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."mold_amount"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."mold_amount"."updated_by" IS '更新人ID';
COMMENT ON COLUMN "public"."mold_amount"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."mold_amount"."is_deleted" IS '删除标记';
COMMENT ON TABLE "public"."mold_amount" IS '模具金额表';

-- ----------------------------
-- Table structure for operation
-- ----------------------------
DROP TABLE IF EXISTS "public"."operation";
CREATE TABLE "public"."operation" (
  "id" int8 NOT NULL DEFAULT nextval('operation_id_seq'::regclass),
  "operation_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "operation_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "process_id" varchar(50) COLLATE "pg_catalog"."default",
  "hours" numeric(10,2),
  "is_outsourceable" int2 DEFAULT 0,
  "workstation" varchar(50) COLLATE "pg_catalog"."default",
  "equipment_code" varchar(50) COLLATE "pg_catalog"."default",
  "quality_std" text COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "price_per_hour" numeric(10,2)
)
;
COMMENT ON COLUMN "public"."operation"."id" IS '主键';
COMMENT ON COLUMN "public"."operation"."operation_no" IS '工序编号';
COMMENT ON COLUMN "public"."operation"."operation_name" IS '工序名称';
COMMENT ON COLUMN "public"."operation"."process_id" IS '工艺编号';
COMMENT ON COLUMN "public"."operation"."hours" IS '工时(小时)';
COMMENT ON COLUMN "public"."operation"."is_outsourceable" IS '是否可委外（0-否，1-是）';
COMMENT ON COLUMN "public"."operation"."workstation" IS '工作中心/工位';
COMMENT ON COLUMN "public"."operation"."equipment_code" IS '设备编码';
COMMENT ON COLUMN "public"."operation"."quality_std" IS '质量标准';
COMMENT ON COLUMN "public"."operation"."description" IS '工序描述';
COMMENT ON COLUMN "public"."operation"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."operation"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."operation"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."operation"."price_per_hour" IS '单价/小时';
COMMENT ON TABLE "public"."operation" IS '工序表';

-- ----------------------------
-- Table structure for operation_price_rule
-- ----------------------------
DROP TABLE IF EXISTS "public"."operation_price_rule";
CREATE TABLE "public"."operation_price_rule" (
  "id" int8 NOT NULL DEFAULT nextval('operation_price_rule_id_seq'::regclass),
  "operation_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "rule_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "min_length" numeric(10,2),
  "max_length" numeric(10,2),
  "min_width" numeric(10,2),
  "max_width" numeric(10,2),
  "min_height" numeric(10,2),
  "max_height" numeric(10,2),
  "price_per_hour" numeric(10,2) NOT NULL,
  "priority" int4 NOT NULL,
  "is_enabled" int2 NOT NULL,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
)
;
COMMENT ON COLUMN "public"."operation_price_rule"."id" IS '主键';
COMMENT ON COLUMN "public"."operation_price_rule"."operation_name" IS '工序名称';
COMMENT ON COLUMN "public"."operation_price_rule"."rule_name" IS '规则名称';
COMMENT ON COLUMN "public"."operation_price_rule"."min_length" IS '最小长度(mm)';
COMMENT ON COLUMN "public"."operation_price_rule"."max_length" IS '最大长度(mm)';
COMMENT ON COLUMN "public"."operation_price_rule"."min_width" IS '最小宽度(mm)';
COMMENT ON COLUMN "public"."operation_price_rule"."max_width" IS '最大宽度(mm)';
COMMENT ON COLUMN "public"."operation_price_rule"."min_height" IS '最小高度(mm)';
COMMENT ON COLUMN "public"."operation_price_rule"."max_height" IS '最大高度(mm)';
COMMENT ON COLUMN "public"."operation_price_rule"."price_per_hour" IS '单价/小时';
COMMENT ON COLUMN "public"."operation_price_rule"."priority" IS '优先级，值越小优先级越高';
COMMENT ON COLUMN "public"."operation_price_rule"."is_enabled" IS '是否启用（0-否，1-是）';
COMMENT ON COLUMN "public"."operation_price_rule"."remark" IS '备注';
COMMENT ON COLUMN "public"."operation_price_rule"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."operation_price_rule"."updated_at" IS '更新时间';

-- ----------------------------
-- Table structure for outsource_order
-- ----------------------------
DROP TABLE IF EXISTS "public"."outsource_order";
CREATE TABLE "public"."outsource_order" (
  "id" int8 NOT NULL DEFAULT nextval('outsource_order_id_seq'::regclass),
  "order_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "work_order_id" int8,
  "project_id" int8,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_name" varchar(200) COLLATE "pg_catalog"."default",
  "process_id" int8,
  "process_name" varchar(200) COLLATE "pg_catalog"."default",
  "operation_id" int8,
  "operation_name" varchar(200) COLLATE "pg_catalog"."default",
  "supplier_id" int8 NOT NULL,
  "supplier_name" varchar(200) COLLATE "pg_catalog"."default",
  "quantity" numeric(10,2) DEFAULT 1,
  "unit_price" numeric(14,2),
  "total_amount" numeric(14,2),
  "currency" varchar(10) COLLATE "pg_catalog"."default" DEFAULT 'CNY'::character varying,
  "plan_delivery_date" timestamp(0),
  "actual_delivery_date" timestamp(0),
  "status" int2 DEFAULT 0,
  "priority" int2 DEFAULT 0,
  "quality_status" int2 DEFAULT 0,
  "contact_person" varchar(50) COLLATE "pg_catalog"."default",
  "contact_phone" varchar(20) COLLATE "pg_catalog"."default",
  "delivery_address" varchar(500) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."outsource_order"."id" IS '主键';
COMMENT ON COLUMN "public"."outsource_order"."order_no" IS '委外单号';
COMMENT ON COLUMN "public"."outsource_order"."work_order_id" IS '关联工单ID';
COMMENT ON COLUMN "public"."outsource_order"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."outsource_order"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."outsource_order"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."outsource_order"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."outsource_order"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."outsource_order"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."outsource_order"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."outsource_order"."process_id" IS '工艺ID';
COMMENT ON COLUMN "public"."outsource_order"."process_name" IS '工艺名称';
COMMENT ON COLUMN "public"."outsource_order"."operation_id" IS '工序ID';
COMMENT ON COLUMN "public"."outsource_order"."operation_name" IS '工序名称';
COMMENT ON COLUMN "public"."outsource_order"."supplier_id" IS '供应商ID';
COMMENT ON COLUMN "public"."outsource_order"."supplier_name" IS '供应商名称';
COMMENT ON COLUMN "public"."outsource_order"."quantity" IS '委外数量';
COMMENT ON COLUMN "public"."outsource_order"."unit_price" IS '单价';
COMMENT ON COLUMN "public"."outsource_order"."total_amount" IS '总金额';
COMMENT ON COLUMN "public"."outsource_order"."currency" IS '币种';
COMMENT ON COLUMN "public"."outsource_order"."plan_delivery_date" IS '计划交付日期';
COMMENT ON COLUMN "public"."outsource_order"."actual_delivery_date" IS '实际交付日期';
COMMENT ON COLUMN "public"."outsource_order"."status" IS '状态：0-待发单 1-已发单 2-生产中 3-已完成 4-已取消';
COMMENT ON COLUMN "public"."outsource_order"."priority" IS '优先级：0-普通 1-加急 2-特急';
COMMENT ON COLUMN "public"."outsource_order"."quality_status" IS '质检状态：0-待检 1-合格 2-不合格';
COMMENT ON COLUMN "public"."outsource_order"."contact_person" IS '联系人';
COMMENT ON COLUMN "public"."outsource_order"."contact_phone" IS '联系电话';
COMMENT ON COLUMN "public"."outsource_order"."delivery_address" IS '送货地址';
COMMENT ON COLUMN "public"."outsource_order"."remark" IS '备注';
COMMENT ON COLUMN "public"."outsource_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."outsource_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."outsource_order"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."outsource_order"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."outsource_order"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."outsource_order" IS '委外工单表';

-- ----------------------------
-- Table structure for outsource_package_order
-- ----------------------------
DROP TABLE IF EXISTS "public"."outsource_package_order";
CREATE TABLE "public"."outsource_package_order" (
  "id" int8 NOT NULL DEFAULT nextval('outsource_package_order_id_seq'::regclass),
  "package_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "package_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "project_id" int8 NOT NULL,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_name" varchar(200) COLLATE "pg_catalog"."default",
  "is_outsource_snapshot" int2 DEFAULT 1,
  "outsource_type_snapshot" varchar(20) COLLATE "pg_catalog"."default",
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "supplier_id" int8,
  "supplier_name" varchar(200) COLLATE "pg_catalog"."default",
  "responsible_user_id" int8,
  "responsible_user_name" varchar(100) COLLATE "pg_catalog"."default",
  "status" int2 NOT NULL DEFAULT 1,
  "current_node" varchar(50) COLLATE "pg_catalog"."default" NOT NULL DEFAULT 'init'::character varying,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_by" int8,
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."outsource_package_order"."id" IS '主键';
COMMENT ON COLUMN "public"."outsource_package_order"."package_no" IS '承接单号';
COMMENT ON COLUMN "public"."outsource_package_order"."package_name" IS '承接名称';
COMMENT ON COLUMN "public"."outsource_package_order"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."outsource_package_order"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."outsource_package_order"."project_name" IS '项目名称';
COMMENT ON COLUMN "public"."outsource_package_order"."is_outsource_snapshot" IS '项目是否委外快照';
COMMENT ON COLUMN "public"."outsource_package_order"."outsource_type_snapshot" IS '项目委外类型快照';
COMMENT ON COLUMN "public"."outsource_package_order"."contract_id" IS '采购合同ID';
COMMENT ON COLUMN "public"."outsource_package_order"."contract_no" IS '采购合同编号';
COMMENT ON COLUMN "public"."outsource_package_order"."supplier_id" IS '供应商ID';
COMMENT ON COLUMN "public"."outsource_package_order"."supplier_name" IS '供应商名称';
COMMENT ON COLUMN "public"."outsource_package_order"."responsible_user_id" IS '负责人ID';
COMMENT ON COLUMN "public"."outsource_package_order"."responsible_user_name" IS '负责人名称';
COMMENT ON COLUMN "public"."outsource_package_order"."status" IS '承接状态：1-待启动，2-进行中，3-待确认，4-已完成，5-已关闭';
COMMENT ON COLUMN "public"."outsource_package_order"."current_node" IS '当前节点';
COMMENT ON COLUMN "public"."outsource_package_order"."remark" IS '备注';
COMMENT ON COLUMN "public"."outsource_package_order"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."outsource_package_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."outsource_package_order"."updated_by" IS '更新人ID';
COMMENT ON COLUMN "public"."outsource_package_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."outsource_package_order"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."outsource_package_order" IS '外部整套承接记录表';

-- ----------------------------
-- Table structure for outsource_tracking
-- ----------------------------
DROP TABLE IF EXISTS "public"."outsource_tracking";
CREATE TABLE "public"."outsource_tracking" (
  "id" int8 NOT NULL DEFAULT nextval('outsource_tracking_id_seq'::regclass),
  "outsource_order_id" int8 NOT NULL,
  "tracking_type" int2 DEFAULT 1,
  "tracking_content" text COLLATE "pg_catalog"."default",
  "progress_percent" int2,
  "quantity_completed" numeric(10,2),
  "quantity_qualified" numeric(10,2),
  "tracking_time" timestamp(0),
  "tracker_id" int8,
  "tracker_name" varchar(50) COLLATE "pg_catalog"."default",
  "attachment_url" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "created_by" int8
)
;
COMMENT ON COLUMN "public"."outsource_tracking"."id" IS '主键';
COMMENT ON COLUMN "public"."outsource_tracking"."outsource_order_id" IS '委外工单ID';
COMMENT ON COLUMN "public"."outsource_tracking"."tracking_type" IS '跟踪类型：1-进度更新 2-质检记录 3-交付记录 4-其他';
COMMENT ON COLUMN "public"."outsource_tracking"."tracking_content" IS '跟踪内容';
COMMENT ON COLUMN "public"."outsource_tracking"."progress_percent" IS '进度百分比';
COMMENT ON COLUMN "public"."outsource_tracking"."quantity_completed" IS '已完成数量';
COMMENT ON COLUMN "public"."outsource_tracking"."quantity_qualified" IS '合格数量';
COMMENT ON COLUMN "public"."outsource_tracking"."tracking_time" IS '跟踪时间';
COMMENT ON COLUMN "public"."outsource_tracking"."tracker_id" IS '跟踪人ID';
COMMENT ON COLUMN "public"."outsource_tracking"."tracker_name" IS '跟踪人姓名';
COMMENT ON COLUMN "public"."outsource_tracking"."attachment_url" IS '附件地址';
COMMENT ON COLUMN "public"."outsource_tracking"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."outsource_tracking"."created_by" IS '创建人';
COMMENT ON TABLE "public"."outsource_tracking" IS '委外跟踪记录表';

-- ----------------------------
-- Table structure for part
-- ----------------------------
DROP TABLE IF EXISTS "public"."part";
CREATE TABLE "public"."part" (
  "id" int8 NOT NULL DEFAULT nextval('part_id_seq'::regclass),
  "part_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "part_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8,
  "process_id" varchar(32) COLLATE "pg_catalog"."default",
  "process_name" varchar(32) COLLATE "pg_catalog"."default",
  "category" varchar(50) COLLATE "pg_catalog"."default",
  "material" varchar(100) COLLATE "pg_catalog"."default",
  "weight" numeric(10,2),
  "dimension" varchar(100) COLLATE "pg_catalog"."default",
  "drawing_no" varchar(50) COLLATE "pg_catalog"."default",
  "drawing_version" varchar(20) COLLATE "pg_catalog"."default",
  "hardness" varchar(50) COLLATE "pg_catalog"."default",
  "surface_treatment" varchar(100) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "length" numeric(10,2),
  "width" numeric(10,2),
  "height" numeric(10,2),
  "quantity" int4 DEFAULT 1,
  "completed_quantity" int4 DEFAULT 0,
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."part"."id" IS '主键';
COMMENT ON COLUMN "public"."part"."part_no" IS '零件编号（唯一）';
COMMENT ON COLUMN "public"."part"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."part"."mold_id" IS '模具ID（外键→md_mold）';
COMMENT ON COLUMN "public"."part"."process_id" IS '工艺路线ID（外键）';
COMMENT ON COLUMN "public"."part"."process_name" IS '工艺路线名字';
COMMENT ON COLUMN "public"."part"."category" IS '零件类别：模仁/模座/导柱/斜导柱/顶出机构等';
COMMENT ON COLUMN "public"."part"."material" IS '材料';
COMMENT ON COLUMN "public"."part"."weight" IS '重量(KG)';
COMMENT ON COLUMN "public"."part"."dimension" IS '尺寸规格';
COMMENT ON COLUMN "public"."part"."drawing_no" IS '图号';
COMMENT ON COLUMN "public"."part"."drawing_version" IS '图纸版本';
COMMENT ON COLUMN "public"."part"."hardness" IS '硬度要求';
COMMENT ON COLUMN "public"."part"."surface_treatment" IS '表面处理';
COMMENT ON COLUMN "public"."part"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."part"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."part"."length" IS '长(mm)';
COMMENT ON COLUMN "public"."part"."width" IS '宽(mm)';
COMMENT ON COLUMN "public"."part"."height" IS '高(mm)';
COMMENT ON COLUMN "public"."part"."quantity" IS '需求数量';
COMMENT ON COLUMN "public"."part"."completed_quantity" IS '已完成数量';
COMMENT ON COLUMN "public"."part"."status" IS '状态：pending/machining/completed';
COMMENT ON COLUMN "public"."part"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."part"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."part"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."part"."mold_no" IS '模具编号（冗余字段）';
COMMENT ON TABLE "public"."part" IS '零件表';

-- ----------------------------
-- Table structure for part_check_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."part_check_detail";
CREATE TABLE "public"."part_check_detail" (
  "id" int8 NOT NULL DEFAULT nextval('part_check_detail_id_seq'::regclass),
  "record_id" int8 NOT NULL,
  "check_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "process_id" int8,
  "process_name" varchar(200) COLLATE "pg_catalog"."default",
  "total_operations" int4,
  "completed_operations" int4,
  "progress" int4,
  "is_complete" int2,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
)
;
COMMENT ON COLUMN "public"."part_check_detail"."id" IS '主键';
COMMENT ON COLUMN "public"."part_check_detail"."record_id" IS '检查记录ID';
COMMENT ON COLUMN "public"."part_check_detail"."check_no" IS '检查单号';
COMMENT ON COLUMN "public"."part_check_detail"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."part_check_detail"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."part_check_detail"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."part_check_detail"."process_id" IS '工艺ID';
COMMENT ON COLUMN "public"."part_check_detail"."process_name" IS '工艺名称';
COMMENT ON COLUMN "public"."part_check_detail"."total_operations" IS '工序总数';
COMMENT ON COLUMN "public"."part_check_detail"."completed_operations" IS '已完成工序数';
COMMENT ON COLUMN "public"."part_check_detail"."progress" IS '完成进度(%)';
COMMENT ON COLUMN "public"."part_check_detail"."is_complete" IS '是否完成：0-未完成，1-已完成';
COMMENT ON COLUMN "public"."part_check_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."part_check_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."part_check_detail"."updated_at" IS '更新时间';
COMMENT ON TABLE "public"."part_check_detail" IS '零件齐套检查明细表';

-- ----------------------------
-- Table structure for part_check_record
-- ----------------------------
DROP TABLE IF EXISTS "public"."part_check_record";
CREATE TABLE "public"."part_check_record" (
  "id" int8 NOT NULL DEFAULT nextval('part_check_record_id_seq'::regclass),
  "check_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8 NOT NULL,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "total_parts" int4,
  "complete_parts" int4,
  "incomplete_parts" int4,
  "complete_rate" int4,
  "check_result" int2,
  "status" int2,
  "checker_id" int8,
  "checker_name" varchar(50) COLLATE "pg_catalog"."default",
  "check_time" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."part_check_record"."id" IS '主键';
COMMENT ON COLUMN "public"."part_check_record"."check_no" IS '检查单号';
COMMENT ON COLUMN "public"."part_check_record"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."part_check_record"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."part_check_record"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."part_check_record"."total_parts" IS '零件总数';
COMMENT ON COLUMN "public"."part_check_record"."complete_parts" IS '已完成零件数';
COMMENT ON COLUMN "public"."part_check_record"."incomplete_parts" IS '未完成零件数';
COMMENT ON COLUMN "public"."part_check_record"."complete_rate" IS '完成率(%)';
COMMENT ON COLUMN "public"."part_check_record"."check_result" IS '检查结果：0-不齐套，1-齐套';
COMMENT ON COLUMN "public"."part_check_record"."status" IS '状态：0-待检查，1-已完成';
COMMENT ON COLUMN "public"."part_check_record"."checker_id" IS '检查人ID';
COMMENT ON COLUMN "public"."part_check_record"."checker_name" IS '检查人姓名';
COMMENT ON COLUMN "public"."part_check_record"."check_time" IS '检查时间';
COMMENT ON COLUMN "public"."part_check_record"."remark" IS '备注';
COMMENT ON COLUMN "public"."part_check_record"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."part_check_record"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."part_check_record"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."part_check_record"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."part_check_record"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."part_check_record" IS '零件齐套检查记录表';

-- ----------------------------
-- Table structure for partner
-- ----------------------------
DROP TABLE IF EXISTS "public"."partner";
CREATE TABLE "public"."partner" (
  "id" int8 NOT NULL DEFAULT nextval('partner_id_seq'::regclass),
  "partner_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "partner_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "partner_type" int2 NOT NULL,
  "contact_name" varchar(100) COLLATE "pg_catalog"."default",
  "contact_phone" varchar(30) COLLATE "pg_catalog"."default",
  "payment_terms" varchar(50) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default" NOT NULL DEFAULT 'active'::character varying,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."partner"."id" IS '主键ID';
COMMENT ON COLUMN "public"."partner"."partner_code" IS '往来单位编码';
COMMENT ON COLUMN "public"."partner"."partner_name" IS '往来单位名称';
COMMENT ON COLUMN "public"."partner"."partner_type" IS '往来单位类型';
COMMENT ON COLUMN "public"."partner"."contact_name" IS '联系人';
COMMENT ON COLUMN "public"."partner"."contact_phone" IS '联系电话';
COMMENT ON COLUMN "public"."partner"."payment_terms" IS '付款条件';
COMMENT ON COLUMN "public"."partner"."status" IS '状态';
COMMENT ON COLUMN "public"."partner"."remark" IS '备注';
COMMENT ON COLUMN "public"."partner"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."partner"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."partner"."is_deleted" IS '是否删除';
COMMENT ON COLUMN "public"."partner"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."partner"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."partner" IS '往来单位表';

-- ----------------------------
-- Table structure for payment_record
-- ----------------------------
DROP TABLE IF EXISTS "public"."payment_record";
CREATE TABLE "public"."payment_record" (
  "id" int8 NOT NULL DEFAULT nextval('payment_record_id_seq'::regclass),
  "payment_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "contract_id" int8 NOT NULL,
  "mold_id" int8,
  "payment_plan_id" int8,
  "payment_amount" numeric(14,2) NOT NULL,
  "payment_date" date,
  "payment_method" varchar(50) COLLATE "pg_catalog"."default",
  "payment_term" int4,
  "invoice_status" int2,
  "invoice_no" varchar(50) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6),
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."payment_record"."id" IS '主键ID';
COMMENT ON COLUMN "public"."payment_record"."payment_no" IS '付款单号';
COMMENT ON COLUMN "public"."payment_record"."contract_id" IS '关联合同ID';
COMMENT ON COLUMN "public"."payment_record"."mold_id" IS '关联模具ID';
COMMENT ON COLUMN "public"."payment_record"."payment_plan_id" IS '关联付款计划ID';
COMMENT ON COLUMN "public"."payment_record"."payment_amount" IS '付款金额';
COMMENT ON COLUMN "public"."payment_record"."payment_date" IS '付款日期';
COMMENT ON COLUMN "public"."payment_record"."payment_method" IS '付款方式';
COMMENT ON COLUMN "public"."payment_record"."payment_term" IS '付款期限(月)';
COMMENT ON COLUMN "public"."payment_record"."invoice_status" IS '发票状态';
COMMENT ON COLUMN "public"."payment_record"."invoice_no" IS '发票号';
COMMENT ON COLUMN "public"."payment_record"."status" IS '状态';
COMMENT ON COLUMN "public"."payment_record"."remark" IS '备注';
COMMENT ON COLUMN "public"."payment_record"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."payment_record"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."payment_record"."updated_by" IS '更新人ID';
COMMENT ON COLUMN "public"."payment_record"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."payment_record"."is_deleted" IS '删除标记';
COMMENT ON TABLE "public"."payment_record" IS '付款记录表';

-- ----------------------------
-- Table structure for procedure_work_report
-- ----------------------------
DROP TABLE IF EXISTS "public"."procedure_work_report";
CREATE TABLE "public"."procedure_work_report" (
  "id" int8 NOT NULL DEFAULT nextval('procedure_work_report_id_seq'::regclass),
  "report_type" varchar(32) COLLATE "pg_catalog"."default" NOT NULL,
  "order_ref" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "resource" varchar(100) COLLATE "pg_catalog"."default",
  "operator" varchar(100) COLLATE "pg_catalog"."default",
  "report_time" timestamp(6) NOT NULL,
  "plan_hours" numeric(10,2),
  "actual_hours" numeric(10,2),
  "setup_hours" numeric(10,2),
  "progress" int4,
  "deviation" numeric(10,2),
  "delay_start_time" timestamp(6),
  "delay_end_time" timestamp(6),
  "quality_result" varchar(32) COLLATE "pg_catalog"."default",
  "part_margin_actual" numeric(10,3),
  "material_hardness_actual" numeric(10,3),
  "image_urls" text COLLATE "pg_catalog"."default",
  "estimated_completion" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) NOT NULL,
  "updated_at" timestamp(6),
  "created_by" int8
)
;
COMMENT ON COLUMN "public"."procedure_work_report"."id" IS '主键';
COMMENT ON COLUMN "public"."procedure_work_report"."report_type" IS '报工类型：start/progress/complete/pause';
COMMENT ON COLUMN "public"."procedure_work_report"."order_ref" IS '生产订单引用号';
COMMENT ON COLUMN "public"."procedure_work_report"."resource" IS '机台/资源';
COMMENT ON COLUMN "public"."procedure_work_report"."operator" IS '操作人员';
COMMENT ON COLUMN "public"."procedure_work_report"."report_time" IS '报工时间';
COMMENT ON COLUMN "public"."procedure_work_report"."plan_hours" IS '计划工时';
COMMENT ON COLUMN "public"."procedure_work_report"."actual_hours" IS '实际工时';
COMMENT ON COLUMN "public"."procedure_work_report"."setup_hours" IS '准备工时';
COMMENT ON COLUMN "public"."procedure_work_report"."progress" IS '完成进度';
COMMENT ON COLUMN "public"."procedure_work_report"."deviation" IS '工时偏差百分比';
COMMENT ON COLUMN "public"."procedure_work_report"."delay_start_time" IS '误工开始时间';
COMMENT ON COLUMN "public"."procedure_work_report"."delay_end_time" IS '误工结束时间';
COMMENT ON COLUMN "public"."procedure_work_report"."quality_result" IS '质量结果';
COMMENT ON COLUMN "public"."procedure_work_report"."part_margin_actual" IS '实际余量';
COMMENT ON COLUMN "public"."procedure_work_report"."material_hardness_actual" IS '实际硬度';
COMMENT ON COLUMN "public"."procedure_work_report"."image_urls" IS '现场图片';
COMMENT ON COLUMN "public"."procedure_work_report"."estimated_completion" IS '预计完成时间';
COMMENT ON COLUMN "public"."procedure_work_report"."remark" IS '备注';
COMMENT ON COLUMN "public"."procedure_work_report"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."procedure_work_report"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."procedure_work_report"."created_by" IS '创建人';
COMMENT ON TABLE "public"."procedure_work_report" IS '工序报工记录表';

-- ----------------------------
-- Table structure for process
-- ----------------------------
DROP TABLE IF EXISTS "public"."process";
CREATE TABLE "public"."process" (
  "id" int8 NOT NULL DEFAULT nextval('process_id_seq'::regclass),
  "process_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "process_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "is_standard" int2 DEFAULT 0,
  "version" varchar(20) COLLATE "pg_catalog"."default",
  "total_hours" numeric(10,2),
  "description" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."process"."id" IS '主键';
COMMENT ON COLUMN "public"."process"."process_no" IS '工艺编号';
COMMENT ON COLUMN "public"."process"."process_name" IS '工艺名称';
COMMENT ON COLUMN "public"."process"."is_standard" IS '是否标准工艺（0-自定义 1-标准）';
COMMENT ON COLUMN "public"."process"."version" IS '工艺版本';
COMMENT ON COLUMN "public"."process"."total_hours" IS '总工时(小时)';
COMMENT ON COLUMN "public"."process"."description" IS '工艺描述';
COMMENT ON COLUMN "public"."process"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."process"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."process"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."process" IS '工艺表';

-- ----------------------------
-- Table structure for process_operation
-- ----------------------------
DROP TABLE IF EXISTS "public"."process_operation";
CREATE TABLE "public"."process_operation" (
  "id" int8 NOT NULL DEFAULT nextval('process_operation_id_seq'::regclass),
  "process_id" int8 NOT NULL,
  "operation_id" int8 NOT NULL,
  "sequence" int4 DEFAULT 0,
  "hours" numeric(10,2),
  "is_outsourceable" int2 DEFAULT 0,
  "workstation" varchar(50) COLLATE "pg_catalog"."default",
  "equipment_type_id" int8,
  "jigs_tools" varchar(200) COLLATE "pg_catalog"."default",
  "quality_std" text COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0
)
;

-- ----------------------------
-- Table structure for production_exception
-- ----------------------------
DROP TABLE IF EXISTS "public"."production_exception";
CREATE TABLE "public"."production_exception" (
  "id" int4 NOT NULL DEFAULT nextval('production_exception_id_seq'::regclass),
  "type" varchar(64) COLLATE "pg_catalog"."default",
  "level" varchar(32) COLLATE "pg_catalog"."default",
  "affected_resource" varchar(300) COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "est_hours" numeric,
  "status" varchar(32) COLLATE "pg_catalog"."default",
  "handler" varchar(100) COLLATE "pg_catalog"."default",
  "resolution" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "closed_at" timestamp(6),
  "source" varchar(20) COLLATE "pg_catalog"."default",
  "lastmodified" timestamp(6)
)
;
COMMENT ON COLUMN "public"."production_exception"."id" IS '主键';
COMMENT ON COLUMN "public"."production_exception"."type" IS '异常类型';
COMMENT ON COLUMN "public"."production_exception"."level" IS '严重程度';
COMMENT ON COLUMN "public"."production_exception"."affected_resource" IS '影响资源/工序';
COMMENT ON COLUMN "public"."production_exception"."description" IS '异常描述';
COMMENT ON COLUMN "public"."production_exception"."est_hours" IS '预计处理工时';
COMMENT ON COLUMN "public"."production_exception"."status" IS '异常状态';
COMMENT ON COLUMN "public"."production_exception"."handler" IS '处理人';
COMMENT ON COLUMN "public"."production_exception"."resolution" IS '处理说明';
COMMENT ON COLUMN "public"."production_exception"."created_at" IS '上报时间';
COMMENT ON COLUMN "public"."production_exception"."closed_at" IS '关闭时间';
COMMENT ON COLUMN "public"."production_exception"."source" IS '来源';
COMMENT ON COLUMN "public"."production_exception"."lastmodified" IS '最后更新时间';
COMMENT ON TABLE "public"."production_exception" IS '生产异常记录表';

-- ----------------------------
-- Table structure for production_schedule
-- ----------------------------
DROP TABLE IF EXISTS "public"."production_schedule";
CREATE TABLE "public"."production_schedule" (
  "id" int8 NOT NULL DEFAULT nextval('production_schedule_id_seq'::regclass),
  "schedule_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "schedule_date" date NOT NULL,
  "schedule_time" timestamp(6) NOT NULL,
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'draft'::character varying,
  "total_molds" int4 DEFAULT 0,
  "total_hours" numeric(10,2) DEFAULT 0,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."production_schedule"."id" IS '主键';
COMMENT ON COLUMN "public"."production_schedule"."schedule_no" IS '排产单号';
COMMENT ON COLUMN "public"."production_schedule"."schedule_date" IS '排产日期';
COMMENT ON COLUMN "public"."production_schedule"."schedule_time" IS '排产时间点';
COMMENT ON COLUMN "public"."production_schedule"."status" IS '状态：draft-草稿，confirmed-已确认，executing-执行中，completed-已完成，cancelled-已取消';
COMMENT ON COLUMN "public"."production_schedule"."total_molds" IS '模具总数';
COMMENT ON COLUMN "public"."production_schedule"."total_hours" IS '总工时';
COMMENT ON COLUMN "public"."production_schedule"."remark" IS '备注';
COMMENT ON COLUMN "public"."production_schedule"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."production_schedule"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."production_schedule"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."production_schedule"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."production_schedule" IS '排产计划表';

-- ----------------------------
-- Table structure for production_schedule_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."production_schedule_detail";
CREATE TABLE "public"."production_schedule_detail" (
  "id" int8 NOT NULL DEFAULT nextval('production_schedule_detail_id_seq'::regclass),
  "schedule_id" int8 NOT NULL,
  "mold_id" int8 NOT NULL,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "process_id" int8,
  "process_name" varchar(200) COLLATE "pg_catalog"."default",
  "operation_id" int8,
  "operation_name" varchar(200) COLLATE "pg_catalog"."default",
  "equipment_id" int8,
  "equipment_name" varchar(200) COLLATE "pg_catalog"."default",
  "worker_id" int8,
  "worker_name" varchar(50) COLLATE "pg_catalog"."default",
  "priority" int4 DEFAULT 0,
  "planned_start_time" timestamp(6),
  "planned_end_time" timestamp(6),
  "actual_start_time" timestamp(6),
  "actual_end_time" timestamp(6),
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'pending'::character varying,
  "hours" numeric(10,2),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0,
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."production_schedule_detail"."id" IS '主键';
COMMENT ON COLUMN "public"."production_schedule_detail"."schedule_id" IS '排产计划ID';
COMMENT ON COLUMN "public"."production_schedule_detail"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."production_schedule_detail"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."production_schedule_detail"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."production_schedule_detail"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."production_schedule_detail"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."production_schedule_detail"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."production_schedule_detail"."process_id" IS '工艺ID';
COMMENT ON COLUMN "public"."production_schedule_detail"."process_name" IS '工艺名称';
COMMENT ON COLUMN "public"."production_schedule_detail"."operation_id" IS '工序ID';
COMMENT ON COLUMN "public"."production_schedule_detail"."operation_name" IS '工序名称';
COMMENT ON COLUMN "public"."production_schedule_detail"."equipment_id" IS '分配设备ID';
COMMENT ON COLUMN "public"."production_schedule_detail"."equipment_name" IS '分配设备名称';
COMMENT ON COLUMN "public"."production_schedule_detail"."worker_id" IS '分配人员ID';
COMMENT ON COLUMN "public"."production_schedule_detail"."worker_name" IS '分配人员姓名';
COMMENT ON COLUMN "public"."production_schedule_detail"."priority" IS '优先级';
COMMENT ON COLUMN "public"."production_schedule_detail"."planned_start_time" IS '计划开始时间';
COMMENT ON COLUMN "public"."production_schedule_detail"."planned_end_time" IS '计划结束时间';
COMMENT ON COLUMN "public"."production_schedule_detail"."actual_start_time" IS '实际开始时间';
COMMENT ON COLUMN "public"."production_schedule_detail"."actual_end_time" IS '实际结束时间';
COMMENT ON COLUMN "public"."production_schedule_detail"."status" IS '状态：pending-待开工，running-进行中，paused-暂停，completed-已完成，cancelled-已取消';
COMMENT ON COLUMN "public"."production_schedule_detail"."hours" IS '工时';
COMMENT ON COLUMN "public"."production_schedule_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."production_schedule_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."production_schedule_detail"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."production_schedule_detail"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."production_schedule_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."production_schedule_detail"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON TABLE "public"."production_schedule_detail" IS '排产明细表';

-- ----------------------------
-- Table structure for project
-- ----------------------------
DROP TABLE IF EXISTS "public"."project";
CREATE TABLE "public"."project" (
  "id" int8 NOT NULL DEFAULT nextval('project_id_seq'::regclass),
  "project_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "project_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "project_type" int2 NOT NULL,
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "is_outsourcing" int2 DEFAULT 0,
  "outsource_type" varchar(20) COLLATE "pg_catalog"."default",
  "status" int2 NOT NULL DEFAULT 1,
  "start_date" timestamp(0),
  "end_date" timestamp(0),
  "production_end_date" timestamp(0),
  "actual_end_date" timestamp(0),
  "created_by" int8 NOT NULL,
  "created_at" timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_by" int8,
  "updated_at" timestamp(0),
  "remark" text COLLATE "pg_catalog"."default",
  "is_deleted" int2 DEFAULT 0,
  "actual_start_date" timestamp(0)
)
;
COMMENT ON COLUMN "public"."project"."id" IS '主键';
COMMENT ON COLUMN "public"."project"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."project"."project_name" IS '项目名称';
COMMENT ON COLUMN "public"."project"."project_type" IS '项目类型：1-新模，2-设变，3-内部修改';
COMMENT ON COLUMN "public"."project"."contract_id" IS '关联合同ID';
COMMENT ON COLUMN "public"."project"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."project"."is_outsourcing" IS '是否委外：0-否，1-是';
COMMENT ON COLUMN "public"."project"."outsource_type" IS '委外类型：normal-普通委外，package-外部整套承接';
COMMENT ON COLUMN "public"."project"."status" IS '项目状态：1-待启动，2-进行中，3-暂停，4-终止，5-完成';
COMMENT ON COLUMN "public"."project"."start_date" IS '启动日期';
COMMENT ON COLUMN "public"."project"."end_date" IS '预计完成日期';
COMMENT ON COLUMN "public"."project"."production_end_date" IS '排产预计完成日期';
COMMENT ON COLUMN "public"."project"."actual_end_date" IS '实际完成日期';
COMMENT ON COLUMN "public"."project"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."project"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."project"."updated_by" IS '更新人ID';
COMMENT ON COLUMN "public"."project"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."project"."remark" IS '备注';
COMMENT ON COLUMN "public"."project"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."project"."actual_start_date" IS '实际开始日期';
COMMENT ON TABLE "public"."project" IS '项目主表';

-- ----------------------------
-- Table structure for project_node
-- ----------------------------
DROP TABLE IF EXISTS "public"."project_node";
CREATE TABLE "public"."project_node" (
  "id" int8 NOT NULL DEFAULT nextval('project_node_id_seq'::regclass),
  "project_id" int8 NOT NULL,
  "node_code" varchar(50) COLLATE "pg_catalog"."default",
  "node_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "node_type" varchar(50) COLLATE "pg_catalog"."default",
  "department_id" int8,
  "assignee_id" int8,
  "plan_start_date" timestamp(0),
  "plan_end_date" timestamp(0),
  "actual_start_date" timestamp(0),
  "actual_end_date" timestamp(0),
  "status" int2 DEFAULT 0,
  "progress" int4 DEFAULT 0,
  "sort_order" int4 DEFAULT 0,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."project_node"."id" IS '主键';
COMMENT ON COLUMN "public"."project_node"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."project_node"."node_code" IS '节点编码';
COMMENT ON COLUMN "public"."project_node"."node_name" IS '节点名称';
COMMENT ON COLUMN "public"."project_node"."node_type" IS '节点类型：设计/采购/加工/组装/试模/整修/入库';
COMMENT ON COLUMN "public"."project_node"."department_id" IS '负责部门ID';
COMMENT ON COLUMN "public"."project_node"."assignee_id" IS '负责人ID';
COMMENT ON COLUMN "public"."project_node"."plan_start_date" IS '计划开始日期';
COMMENT ON COLUMN "public"."project_node"."plan_end_date" IS '计划完成日期';
COMMENT ON COLUMN "public"."project_node"."actual_start_date" IS '实际开始日期';
COMMENT ON COLUMN "public"."project_node"."actual_end_date" IS '实际完成日期';
COMMENT ON COLUMN "public"."project_node"."status" IS '节点状态：0-未开始 1-进行中 2-完成 3-暂停 4-取消';
COMMENT ON COLUMN "public"."project_node"."progress" IS '进度百分比(0-100)';
COMMENT ON COLUMN "public"."project_node"."sort_order" IS '排序';
COMMENT ON COLUMN "public"."project_node"."remark" IS '备注';
COMMENT ON COLUMN "public"."project_node"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."project_node"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."project_node"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."project_node"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."project_node"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."project_node" IS '项目流程节点表';

-- ----------------------------
-- Table structure for purchase_order
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_order";
CREATE TABLE "public"."purchase_order" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_order_id_seq'::regclass),
  "order_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "request_id" int8,
  "request_no" varchar(50) COLLATE "pg_catalog"."default",
  "partner_id" int8,
  "partner_name" varchar(200) COLLATE "pg_catalog"."default",
  "contact_person" varchar(50) COLLATE "pg_catalog"."default",
  "contact_phone" varchar(50) COLLATE "pg_catalog"."default",
  "total_amount" numeric(12,2) DEFAULT 0,
  "status" int2 DEFAULT 0,
  "order_date" timestamp(0),
  "expected_date" timestamp(0),
  "payment_status" int2 DEFAULT 0,
  "payment_amount" numeric(12,2) DEFAULT 0,
  "buyer_id" int8,
  "buyer_name" varchar(50) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."purchase_order"."id" IS '主键';
COMMENT ON COLUMN "public"."purchase_order"."order_no" IS '订单号';
COMMENT ON COLUMN "public"."purchase_order"."request_id" IS '采购申请单ID';
COMMENT ON COLUMN "public"."purchase_order"."request_no" IS '申请单号';
COMMENT ON COLUMN "public"."purchase_order"."partner_id" IS '供应商ID';
COMMENT ON COLUMN "public"."purchase_order"."partner_name" IS '供应商名称';
COMMENT ON COLUMN "public"."purchase_order"."contact_person" IS '联系人';
COMMENT ON COLUMN "public"."purchase_order"."contact_phone" IS '联系电话';
COMMENT ON COLUMN "public"."purchase_order"."total_amount" IS '订单总金额';
COMMENT ON COLUMN "public"."purchase_order"."status" IS '状态：0-待确认，1-已确认，2-部分入库，3-已完成，4-已取消';
COMMENT ON COLUMN "public"."purchase_order"."order_date" IS '下单日期';
COMMENT ON COLUMN "public"."purchase_order"."expected_date" IS '预计到货日期';
COMMENT ON COLUMN "public"."purchase_order"."payment_status" IS '付款状态：0-未付款，1-部分付款，2-已付款';
COMMENT ON COLUMN "public"."purchase_order"."payment_amount" IS '已付款金额';
COMMENT ON COLUMN "public"."purchase_order"."buyer_id" IS '采购员ID';
COMMENT ON COLUMN "public"."purchase_order"."buyer_name" IS '采购员姓名';
COMMENT ON COLUMN "public"."purchase_order"."remark" IS '备注';
COMMENT ON COLUMN "public"."purchase_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."purchase_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."purchase_order"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."purchase_order"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."purchase_order"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."purchase_order" IS '采购订单表';

-- ----------------------------
-- Table structure for purchase_order_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_order_detail";
CREATE TABLE "public"."purchase_order_detail" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_order_detail_id_seq'::regclass),
  "order_id" int8 NOT NULL,
  "order_no" varchar(50) COLLATE "pg_catalog"."default",
  "request_detail_id" int8,
  "bom_id" int8,
  "material_id" int8,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "quantity" numeric(10,3),
  "unit_price" numeric(10,2),
  "total_price" numeric(12,2),
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "inbound_quantity" numeric(10,3) DEFAULT 0,
  "status" int2 DEFAULT 0,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" varchar(500) COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."purchase_order_detail"."id" IS '主键';
COMMENT ON COLUMN "public"."purchase_order_detail"."order_id" IS '采购订单ID';
COMMENT ON COLUMN "public"."purchase_order_detail"."order_no" IS '订单号';
COMMENT ON COLUMN "public"."purchase_order_detail"."request_detail_id" IS '采购申请明细ID';
COMMENT ON COLUMN "public"."purchase_order_detail"."bom_id" IS 'BOM ID';
COMMENT ON COLUMN "public"."purchase_order_detail"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."purchase_order_detail"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."purchase_order_detail"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."purchase_order_detail"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."purchase_order_detail"."unit" IS '单位';
COMMENT ON COLUMN "public"."purchase_order_detail"."quantity" IS '订购数量';
COMMENT ON COLUMN "public"."purchase_order_detail"."unit_price" IS '单价';
COMMENT ON COLUMN "public"."purchase_order_detail"."total_price" IS '总价';
COMMENT ON COLUMN "public"."purchase_order_detail"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."purchase_order_detail"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."purchase_order_detail"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."purchase_order_detail"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."purchase_order_detail"."inbound_quantity" IS '已入库数量';
COMMENT ON COLUMN "public"."purchase_order_detail"."status" IS '状态：0-待入库，1-部分入库，2-已完成';
COMMENT ON COLUMN "public"."purchase_order_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."purchase_order_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."purchase_order_detail"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."purchase_order_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."purchase_order_detail"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON TABLE "public"."purchase_order_detail" IS '采购订单明细表';

-- ----------------------------
-- Table structure for purchase_request
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_request";
CREATE TABLE "public"."purchase_request" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_request_id_seq'::regclass),
  "request_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "request_type" int2 DEFAULT 1,
  "title" varchar(200) COLLATE "pg_catalog"."default",
  "total_amount" numeric(12,2) DEFAULT 0,
  "status" int2 DEFAULT 0,
  "applicant_id" int8,
  "applicant_name" varchar(50) COLLATE "pg_catalog"."default",
  "department" varchar(100) COLLATE "pg_catalog"."default",
  "expected_date" timestamp(0),
  "approval_id" int8,
  "approval_name" varchar(50) COLLATE "pg_catalog"."default",
  "approval_time" timestamp(0),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."purchase_request"."id" IS '主键';
COMMENT ON COLUMN "public"."purchase_request"."request_no" IS '申请单号';
COMMENT ON COLUMN "public"."purchase_request"."request_type" IS '申请类型：1-BOM驱动，2-手动申请';
COMMENT ON COLUMN "public"."purchase_request"."title" IS '申请标题';
COMMENT ON COLUMN "public"."purchase_request"."total_amount" IS '预估总金额';
COMMENT ON COLUMN "public"."purchase_request"."status" IS '状态：0-待审批，1-已审批，2-已下单，3-已完成，4-已取消';
COMMENT ON COLUMN "public"."purchase_request"."applicant_id" IS '申请人ID';
COMMENT ON COLUMN "public"."purchase_request"."applicant_name" IS '申请人姓名';
COMMENT ON COLUMN "public"."purchase_request"."department" IS '申请部门';
COMMENT ON COLUMN "public"."purchase_request"."expected_date" IS '期望到货日期';
COMMENT ON COLUMN "public"."purchase_request"."approval_id" IS '审批人ID';
COMMENT ON COLUMN "public"."purchase_request"."approval_name" IS '审批人姓名';
COMMENT ON COLUMN "public"."purchase_request"."approval_time" IS '审批时间';
COMMENT ON COLUMN "public"."purchase_request"."remark" IS '备注';
COMMENT ON COLUMN "public"."purchase_request"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."purchase_request"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."purchase_request"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."purchase_request"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."purchase_request"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."purchase_request" IS '采购申请单表';

-- ----------------------------
-- Table structure for purchase_request_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_request_detail";
CREATE TABLE "public"."purchase_request_detail" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_request_detail_id_seq'::regclass),
  "request_id" int8 NOT NULL,
  "request_no" varchar(50) COLLATE "pg_catalog"."default",
  "bom_id" int8,
  "material_id" int8,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "quantity" numeric(10,3),
  "unit_price" numeric(10,2),
  "total_price" numeric(12,2),
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "ordered_quantity" numeric(10,3) DEFAULT 0,
  "inbound_quantity" numeric(10,3) DEFAULT 0,
  "status" int2 DEFAULT 0,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "created_by" int8,
  "updated_by" int8,
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" varchar(500) COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."purchase_request_detail"."id" IS '主键';
COMMENT ON COLUMN "public"."purchase_request_detail"."request_id" IS '采购申请单ID';
COMMENT ON COLUMN "public"."purchase_request_detail"."request_no" IS '申请单号';
COMMENT ON COLUMN "public"."purchase_request_detail"."bom_id" IS 'BOM ID';
COMMENT ON COLUMN "public"."purchase_request_detail"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."purchase_request_detail"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."purchase_request_detail"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."purchase_request_detail"."specification" IS '规格型号';
COMMENT ON COLUMN "public"."purchase_request_detail"."unit" IS '单位';
COMMENT ON COLUMN "public"."purchase_request_detail"."quantity" IS '申请数量';
COMMENT ON COLUMN "public"."purchase_request_detail"."unit_price" IS '预估单价';
COMMENT ON COLUMN "public"."purchase_request_detail"."total_price" IS '预估总价';
COMMENT ON COLUMN "public"."purchase_request_detail"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."purchase_request_detail"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."purchase_request_detail"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."purchase_request_detail"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."purchase_request_detail"."ordered_quantity" IS '已下单数量';
COMMENT ON COLUMN "public"."purchase_request_detail"."inbound_quantity" IS '已入库数量';
COMMENT ON COLUMN "public"."purchase_request_detail"."status" IS '状态：0-待采购，1-部分下单，2-已下单，3-部分入库，4-已完成';
COMMENT ON COLUMN "public"."purchase_request_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."purchase_request_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."purchase_request_detail"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."purchase_request_detail"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."purchase_request_detail"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."purchase_request_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."purchase_request_detail"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON TABLE "public"."purchase_request_detail" IS '采购申请明细表';

-- ----------------------------
-- Table structure for quality_agreement
-- ----------------------------
DROP TABLE IF EXISTS "public"."quality_agreement";
CREATE TABLE "public"."quality_agreement" (
  "id" int8 NOT NULL DEFAULT nextval('quality_agreement_id_seq'::regclass),
  "agreement_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "package_id" int8,
  "package_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_id" int8,
  "project_name" varchar(200) COLLATE "pg_catalog"."default",
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "quality_issue_title" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "quality_issue_desc" text COLLATE "pg_catalog"."default" NOT NULL,
  "responsibility_type" varchar(50) COLLATE "pg_catalog"."default",
  "deduction_amount" numeric(14,2),
  "basis_desc" text COLLATE "pg_catalog"."default",
  "evidence_files" text COLLATE "pg_catalog"."default",
  "status" int2 NOT NULL DEFAULT 1,
  "sign_status" int2 DEFAULT 1,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(0) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_by" int8,
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."quality_agreement"."agreement_no" IS '协议编号';
COMMENT ON COLUMN "public"."quality_agreement"."package_id" IS '承接记录ID';
COMMENT ON COLUMN "public"."quality_agreement"."package_no" IS '承接单号';
COMMENT ON COLUMN "public"."quality_agreement"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."quality_agreement"."project_name" IS '项目名称';
COMMENT ON COLUMN "public"."quality_agreement"."contract_id" IS '合同ID';
COMMENT ON COLUMN "public"."quality_agreement"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."quality_agreement"."quality_issue_title" IS '质量事故标题';
COMMENT ON COLUMN "public"."quality_agreement"."quality_issue_desc" IS '质量事故说明';
COMMENT ON COLUMN "public"."quality_agreement"."responsibility_type" IS '责任归属';
COMMENT ON COLUMN "public"."quality_agreement"."deduction_amount" IS '扣款金额';
COMMENT ON COLUMN "public"."quality_agreement"."basis_desc" IS '扣款依据';
COMMENT ON COLUMN "public"."quality_agreement"."evidence_files" IS '依据附件';
COMMENT ON COLUMN "public"."quality_agreement"."status" IS '状态：1-草稿，2-待确认，3-已生效，4-已完成，5-已关闭';
COMMENT ON COLUMN "public"."quality_agreement"."sign_status" IS '签署状态：1-未签署，2-已签署';
COMMENT ON COLUMN "public"."quality_agreement"."remark" IS '备注';
COMMENT ON COLUMN "public"."quality_agreement"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."quality_agreement"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."quality_agreement"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."quality_agreement"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."quality_agreement"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."quality_agreement" IS '质量协议表';

-- ----------------------------
-- Table structure for repair_order
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order";
CREATE TABLE "public"."repair_order" (
  "id" int8 NOT NULL DEFAULT nextval('repair_order_id_seq'::regclass),
  "repair_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "target_level" int2 NOT NULL,
  "project_id" int8 NOT NULL,
  "mold_id" int8,
  "part_id" int8,
  "abnormal_stage" int2 NOT NULL,
  "abnormal_type" varchar(100) COLLATE "pg_catalog"."default",
  "abnormal_desc" text COLLATE "pg_catalog"."default" NOT NULL,
  "evidence_files" text COLLATE "pg_catalog"."default",
  "priority" int2 DEFAULT 1,
  "repair_level" int2 DEFAULT 1,
  "status" int2 DEFAULT 1,
  "responsible_dept_id" int8,
  "responsible_user_id" int8,
  "assist_dept_ids" varchar(500) COLLATE "pg_catalog"."default",
  "submit_time" timestamp(0),
  "plan_deadline" timestamp(0),
  "actual_finish_time" timestamp(0),
  "accept_time" timestamp(0),
  "is_schedule_locked" int2 DEFAULT 0,
  "schedule_handle_type" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8,
  "process_id" varchar(50) COLLATE "pg_catalog"."default",
  "operation_id" int8,
  "source_type" varchar(30) COLLATE "pg_catalog"."default",
  "source_id" int8,
  "flow_type" varchar(50) COLLATE "pg_catalog"."default",
  "current_node" varchar(50) COLLATE "pg_catalog"."default",
  "overdue_level" int2 DEFAULT 0,
  "close_reason" varchar(500) COLLATE "pg_catalog"."default",
  "closed_at" timestamp(0),
  "archived_at" timestamp(0),
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."repair_order"."id" IS '主键';
COMMENT ON COLUMN "public"."repair_order"."repair_no" IS '整修单编号';
COMMENT ON COLUMN "public"."repair_order"."target_level" IS '修整对象层级：1-项目，2-模具，3-零件';
COMMENT ON COLUMN "public"."repair_order"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."repair_order"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."repair_order"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."repair_order"."abnormal_stage" IS '异常环节：1-设计异常，2-采购异常，3-加工异常，4-组装异常，5-试模异常，6-制程改善';
COMMENT ON COLUMN "public"."repair_order"."abnormal_type" IS '异常细分类';
COMMENT ON COLUMN "public"."repair_order"."abnormal_desc" IS '异常描述';
COMMENT ON COLUMN "public"."repair_order"."evidence_files" IS '异常举证附件';
COMMENT ON COLUMN "public"."repair_order"."priority" IS '优先级：1-普通，2-紧急，3-特急';
COMMENT ON COLUMN "public"."repair_order"."repair_level" IS '整修复杂度：1-简易，2-复杂';
COMMENT ON COLUMN "public"."repair_order"."status" IS '状态：1-草稿，2-待审批，3-整改中，4-待验收，5-已完成，6-已关闭';
COMMENT ON COLUMN "public"."repair_order"."responsible_dept_id" IS '主责部门ID';
COMMENT ON COLUMN "public"."repair_order"."responsible_user_id" IS '主责人ID';
COMMENT ON COLUMN "public"."repair_order"."assist_dept_ids" IS '协同部门ID集合';
COMMENT ON COLUMN "public"."repair_order"."submit_time" IS '提交时间';
COMMENT ON COLUMN "public"."repair_order"."plan_deadline" IS '计划完成时间';
COMMENT ON COLUMN "public"."repair_order"."actual_finish_time" IS '实际完成时间';
COMMENT ON COLUMN "public"."repair_order"."accept_time" IS '验收时间';
COMMENT ON COLUMN "public"."repair_order"."is_schedule_locked" IS '是否锁排产：0-否，1-是';
COMMENT ON COLUMN "public"."repair_order"."schedule_handle_type" IS '排产处理方式：1-恢复原计划，2-局部调整，3-重新排产';
COMMENT ON COLUMN "public"."repair_order"."remark" IS '备注';
COMMENT ON COLUMN "public"."repair_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."repair_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."repair_order"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."repair_order"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."repair_order"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."repair_order"."process_id" IS 'Process id';
COMMENT ON COLUMN "public"."repair_order"."operation_id" IS 'Operation id';
COMMENT ON COLUMN "public"."repair_order"."source_type" IS 'Source type';
COMMENT ON COLUMN "public"."repair_order"."source_id" IS 'Source id';
COMMENT ON COLUMN "public"."repair_order"."flow_type" IS 'Flow type';
COMMENT ON COLUMN "public"."repair_order"."current_node" IS 'Current node';
COMMENT ON COLUMN "public"."repair_order"."overdue_level" IS 'Overdue level';
COMMENT ON COLUMN "public"."repair_order"."close_reason" IS 'Close reason';
COMMENT ON COLUMN "public"."repair_order"."closed_at" IS 'Closed at';
COMMENT ON COLUMN "public"."repair_order"."archived_at" IS 'Archived at';
COMMENT ON COLUMN "public"."repair_order"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."repair_order"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON TABLE "public"."repair_order" IS '整修单主表';

-- ----------------------------
-- Table structure for repair_order_acceptance
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_acceptance";
CREATE TABLE "public"."repair_order_acceptance" (
  "id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "repair_order_id" int8 NOT NULL,
  "acceptance_type" int2 NOT NULL DEFAULT 1,
  "acceptance_result" int2 NOT NULL,
  "acceptance_comment" varchar(1000) COLLATE "pg_catalog"."default",
  "accepter_id" int8,
  "accepter_name" varchar(100) COLLATE "pg_catalog"."default",
  "accepted_at" timestamp(0) DEFAULT CURRENT_TIMESTAMP
)
;
COMMENT ON TABLE "public"."repair_order_acceptance" IS 'Repair order acceptance table';

-- ----------------------------
-- Table structure for repair_order_action_log
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_action_log";
CREATE TABLE "public"."repair_order_action_log" (
  "id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "repair_order_id" int8 NOT NULL,
  "action_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "action_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "from_status" int2,
  "to_status" int2,
  "action_content" text COLLATE "pg_catalog"."default",
  "operator_id" int8,
  "operator_name" varchar(100) COLLATE "pg_catalog"."default",
  "operator_dept_id" int8,
  "created_at" timestamp(0) DEFAULT CURRENT_TIMESTAMP,
  "attachments" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."repair_order_action_log"."attachments" IS '附件列表，多个用逗号分隔';
COMMENT ON TABLE "public"."repair_order_action_log" IS 'Repair order action log table';

-- ----------------------------
-- Table structure for repair_order_plan
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_plan";
CREATE TABLE "public"."repair_order_plan" (
  "id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "repair_order_id" int8 NOT NULL,
  "plan_version" int4 NOT NULL DEFAULT 1,
  "plan_title" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "plan_content" text COLLATE "pg_catalog"."default" NOT NULL,
  "estimated_hours" numeric(10,2),
  "estimated_finish_time" timestamp(0),
  "need_reschedule" int2 NOT NULL DEFAULT 0,
  "schedule_impact_level" int2 NOT NULL DEFAULT 1,
  "review_status" int2 NOT NULL DEFAULT 1,
  "is_current" int2 NOT NULL DEFAULT 1,
  "submit_by" int8,
  "submit_by_name" varchar(100) COLLATE "pg_catalog"."default",
  "submit_time" timestamp(0),
  "review_time" timestamp(0),
  "review_comment" varchar(1000) COLLATE "pg_catalog"."default",
  "created_at" timestamp(0) DEFAULT CURRENT_TIMESTAMP
)
;
COMMENT ON TABLE "public"."repair_order_plan" IS 'Repair order plan table';

-- ----------------------------
-- Table structure for repair_order_progress
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_progress";
CREATE TABLE "public"."repair_order_progress" (
  "id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "repair_order_id" int8 NOT NULL,
  "progress_stage" varchar(50) COLLATE "pg_catalog"."default",
  "progress_percent" int2,
  "action_desc" text COLLATE "pg_catalog"."default" NOT NULL,
  "used_material" varchar(500) COLLATE "pg_catalog"."default",
  "used_tool" varchar(500) COLLATE "pg_catalog"."default",
  "reported_hours" numeric(10,2),
  "report_user_id" int8,
  "report_user_name" varchar(100) COLLATE "pg_catalog"."default",
  "report_time" timestamp(0) DEFAULT CURRENT_TIMESTAMP,
  "attachments" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."repair_order_progress"."attachments" IS '附件列表，多个用逗号分隔';
COMMENT ON TABLE "public"."repair_order_progress" IS 'Repair order progress table';

-- ----------------------------
-- Table structure for repair_order_review
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_review";
CREATE TABLE "public"."repair_order_review" (
  "id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "repair_order_id" int8 NOT NULL,
  "review_type" int2 NOT NULL,
  "review_node" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "reviewer_id" int8,
  "reviewer_name" varchar(100) COLLATE "pg_catalog"."default",
  "review_result" int2 NOT NULL,
  "review_comment" varchar(1000) COLLATE "pg_catalog"."default",
  "reviewed_at" timestamp(0) DEFAULT CURRENT_TIMESTAMP
)
;
COMMENT ON TABLE "public"."repair_order_review" IS 'Repair order review table';

-- ----------------------------
-- Table structure for resource
-- ----------------------------
DROP TABLE IF EXISTS "public"."resource";
CREATE TABLE "public"."resource" (
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "type" varchar COLLATE "pg_catalog"."default",
  "constrained" bool,
  "maximum" numeric(20,8),
  "cost" numeric(20,8),
  "setup" varchar COLLATE "pg_catalog"."default",
  "location_id" varchar COLLATE "pg_catalog"."default",
  "available_id" varchar COLLATE "pg_catalog"."default",
  "efficiency" numeric(20,8),
  "efficiency_calendar_id" varchar COLLATE "pg_catalog"."default",
  "maximum_calendar_id" varchar COLLATE "pg_catalog"."default",
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "setupmatrix_id" varchar COLLATE "pg_catalog"."default",
  "lft" int4,
  "rght" int4,
  "lvl" int4,
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "machine_precision" varchar COLLATE "pg_catalog"."default",
  "machine_status" varchar COLLATE "pg_catalog"."default",
  "machine_type" varchar COLLATE "pg_catalog"."default",
  "maintenance_date" date,
  "rated_capacity_hours" numeric(15,6),
  "workshop" varchar COLLATE "pg_catalog"."default",
  "overloadcount" int4,
  "capacity" int4,
  "min_run_time" int4,
  "max_start_stop" int4,
  "hourly_rate" numeric(10,2),
  "brand" varchar(100) COLLATE "pg_catalog"."default",
  "machine_stroke" varchar(100) COLLATE "pg_catalog"."default",
  "equipment_model" varchar(100) COLLATE "pg_catalog"."default",
  "commission_date" varchar(50) COLLATE "pg_catalog"."default",
  "machining_precision" numeric,
  "system_software" varchar(100) COLLATE "pg_catalog"."default",
  "part_size_range" varchar(255) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "capacity_text" varchar(100) COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."resource"."name" IS '资源编码';
COMMENT ON COLUMN "public"."resource"."description" IS '资源描述';
COMMENT ON COLUMN "public"."resource"."category" IS '资源分类';
COMMENT ON COLUMN "public"."resource"."subcategory" IS '资源子分类';
COMMENT ON COLUMN "public"."resource"."type" IS '资源类型';
COMMENT ON COLUMN "public"."resource"."constrained" IS '是否受限';
COMMENT ON COLUMN "public"."resource"."maximum" IS '最大值';
COMMENT ON COLUMN "public"."resource"."cost" IS '成本';
COMMENT ON COLUMN "public"."resource"."setup" IS '准备规则';
COMMENT ON COLUMN "public"."resource"."location_id" IS '位置';
COMMENT ON COLUMN "public"."resource"."available_id" IS '可用日历';
COMMENT ON COLUMN "public"."resource"."efficiency" IS '效率';
COMMENT ON COLUMN "public"."resource"."efficiency_calendar_id" IS '效率日历';
COMMENT ON COLUMN "public"."resource"."maximum_calendar_id" IS '最大值日历';
COMMENT ON COLUMN "public"."resource"."owner_id" IS '父资源';
COMMENT ON COLUMN "public"."resource"."setupmatrix_id" IS '切换矩阵';
COMMENT ON COLUMN "public"."resource"."lft" IS '树左值';
COMMENT ON COLUMN "public"."resource"."rght" IS '树右值';
COMMENT ON COLUMN "public"."resource"."lvl" IS '树层级';
COMMENT ON COLUMN "public"."resource"."source" IS '来源';
COMMENT ON COLUMN "public"."resource"."lastmodified" IS '最后修改时间';
COMMENT ON COLUMN "public"."resource"."machine_precision" IS '机床精度';
COMMENT ON COLUMN "public"."resource"."machine_status" IS '机床状态';
COMMENT ON COLUMN "public"."resource"."machine_type" IS '机床类型';
COMMENT ON COLUMN "public"."resource"."maintenance_date" IS '维保日期';
COMMENT ON COLUMN "public"."resource"."rated_capacity_hours" IS '额定工时';
COMMENT ON COLUMN "public"."resource"."workshop" IS '车间';
COMMENT ON COLUMN "public"."resource"."overloadcount" IS '超载次数';
COMMENT ON COLUMN "public"."resource"."capacity" IS '容量';
COMMENT ON COLUMN "public"."resource"."min_run_time" IS '最小运行时间';
COMMENT ON COLUMN "public"."resource"."max_start_stop" IS '最大启停次数';
COMMENT ON COLUMN "public"."resource"."hourly_rate" IS '小时费率';
COMMENT ON COLUMN "public"."resource"."brand" IS '品牌';
COMMENT ON COLUMN "public"."resource"."machine_stroke" IS '行程';
COMMENT ON COLUMN "public"."resource"."equipment_model" IS '设备型号';
COMMENT ON COLUMN "public"."resource"."commission_date" IS '启用日期';
COMMENT ON COLUMN "public"."resource"."machining_precision" IS '加工精度';
COMMENT ON COLUMN "public"."resource"."system_software" IS '系统软件';
COMMENT ON COLUMN "public"."resource"."part_size_range" IS '加工范围';
COMMENT ON COLUMN "public"."resource"."remark" IS '备注';
COMMENT ON COLUMN "public"."resource"."capacity_text" IS '产能文本';
COMMENT ON TABLE "public"."resource" IS '资源表';

-- ----------------------------
-- Table structure for resourceskill
-- ----------------------------
DROP TABLE IF EXISTS "public"."resourceskill";
CREATE TABLE "public"."resourceskill" (
  "id" int4 NOT NULL DEFAULT nextval('resourceskill_id_seq'::regclass),
  "resource_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "skill_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "priority" int4,
  "effective_start" timestamptz(6),
  "effective_end" timestamptz(6),
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."resourceskill"."id" IS 'id';
COMMENT ON COLUMN "public"."resourceskill"."resource_id" IS 'resource id';
COMMENT ON COLUMN "public"."resourceskill"."skill_id" IS 'skill id';
COMMENT ON COLUMN "public"."resourceskill"."priority" IS 'priority';
COMMENT ON COLUMN "public"."resourceskill"."effective_start" IS 'effective start';
COMMENT ON COLUMN "public"."resourceskill"."effective_end" IS 'effective end';
COMMENT ON COLUMN "public"."resourceskill"."source" IS 'source';
COMMENT ON COLUMN "public"."resourceskill"."lastmodified" IS 'last modified';

-- ----------------------------
-- Table structure for skill
-- ----------------------------
DROP TABLE IF EXISTS "public"."skill";
CREATE TABLE "public"."skill" (
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."skill"."name" IS 'skill code';
COMMENT ON COLUMN "public"."skill"."source" IS 'source';
COMMENT ON COLUMN "public"."skill"."lastmodified" IS 'last modified';

-- ----------------------------
-- Table structure for sys_config
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_config";
CREATE TABLE "public"."sys_config" (
  "config_id" int4 NOT NULL DEFAULT nextval('sys_config_config_id_seq'::regclass),
  "config_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "config_key" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "config_value" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "config_type" char(1) COLLATE "pg_catalog"."default" DEFAULT 'N'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."sys_config"."config_id" IS '参数主键';
COMMENT ON COLUMN "public"."sys_config"."config_name" IS '参数名称';
COMMENT ON COLUMN "public"."sys_config"."config_key" IS '参数键名';
COMMENT ON COLUMN "public"."sys_config"."config_value" IS '参数键值';
COMMENT ON COLUMN "public"."sys_config"."config_type" IS '系统内置（Y是 N否）';
COMMENT ON COLUMN "public"."sys_config"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_config"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_config"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_config"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_config"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_config" IS '参数配置表';

-- ----------------------------
-- Table structure for sys_dept
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_dept";
CREATE TABLE "public"."sys_dept" (
  "dept_id" int8 NOT NULL DEFAULT nextval('sys_dept_dept_id_seq'::regclass),
  "parent_id" int8 DEFAULT 0,
  "ancestors" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "dept_name" varchar(30) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "order_num" int4 DEFAULT 0,
  "leader" varchar(20) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "phone" varchar(11) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "email" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "del_flag" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0)
)
;
COMMENT ON COLUMN "public"."sys_dept"."dept_id" IS '部门id';
COMMENT ON COLUMN "public"."sys_dept"."parent_id" IS '父部门id';
COMMENT ON COLUMN "public"."sys_dept"."ancestors" IS '祖级列表';
COMMENT ON COLUMN "public"."sys_dept"."dept_name" IS '部门名称';
COMMENT ON COLUMN "public"."sys_dept"."order_num" IS '显示顺序';
COMMENT ON COLUMN "public"."sys_dept"."leader" IS '负责人';
COMMENT ON COLUMN "public"."sys_dept"."phone" IS '联系电话';
COMMENT ON COLUMN "public"."sys_dept"."email" IS '邮箱';
COMMENT ON COLUMN "public"."sys_dept"."status" IS '部门状态（0正常 1停用）';
COMMENT ON COLUMN "public"."sys_dept"."del_flag" IS '删除标志（0代表存在 2代表删除）';
COMMENT ON COLUMN "public"."sys_dept"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_dept"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_dept"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_dept"."update_time" IS '更新时间';
COMMENT ON TABLE "public"."sys_dept" IS '部门表';

-- ----------------------------
-- Table structure for sys_dict_data
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_dict_data";
CREATE TABLE "public"."sys_dict_data" (
  "dict_code" int8 NOT NULL DEFAULT nextval('sys_dict_data_dict_code_seq'::regclass),
  "dict_sort" int4 DEFAULT 0,
  "dict_label" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "dict_value" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "dict_type" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "css_class" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "list_class" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "is_default" char(1) COLLATE "pg_catalog"."default" DEFAULT 'N'::bpchar,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."sys_dict_data"."dict_code" IS '字典编码';
COMMENT ON COLUMN "public"."sys_dict_data"."dict_sort" IS '字典排序';
COMMENT ON COLUMN "public"."sys_dict_data"."dict_label" IS '字典标签';
COMMENT ON COLUMN "public"."sys_dict_data"."dict_value" IS '字典键值';
COMMENT ON COLUMN "public"."sys_dict_data"."dict_type" IS '字典类型';
COMMENT ON COLUMN "public"."sys_dict_data"."css_class" IS '样式属性（其他样式扩展）';
COMMENT ON COLUMN "public"."sys_dict_data"."list_class" IS '表格回显样式';
COMMENT ON COLUMN "public"."sys_dict_data"."is_default" IS '是否默认（Y是 N否）';
COMMENT ON COLUMN "public"."sys_dict_data"."status" IS '状态（0正常 1停用）';
COMMENT ON COLUMN "public"."sys_dict_data"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_dict_data"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_dict_data"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_dict_data"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_dict_data"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_dict_data" IS '字典数据表';

-- ----------------------------
-- Table structure for sys_dict_type
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_dict_type";
CREATE TABLE "public"."sys_dict_type" (
  "dict_id" int8 NOT NULL DEFAULT nextval('sys_dict_type_dict_id_seq'::regclass),
  "dict_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "dict_type" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."sys_dict_type"."dict_id" IS '字典主键';
COMMENT ON COLUMN "public"."sys_dict_type"."dict_name" IS '字典名称';
COMMENT ON COLUMN "public"."sys_dict_type"."dict_type" IS '字典类型';
COMMENT ON COLUMN "public"."sys_dict_type"."status" IS '状态（0正常 1停用）';
COMMENT ON COLUMN "public"."sys_dict_type"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_dict_type"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_dict_type"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_dict_type"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_dict_type"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_dict_type" IS '字典类型表';

-- ----------------------------
-- Table structure for sys_job
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_job";
CREATE TABLE "public"."sys_job" (
  "job_id" int8 NOT NULL DEFAULT nextval('sys_job_job_id_seq'::regclass),
  "job_name" varchar(64) COLLATE "pg_catalog"."default" NOT NULL DEFAULT ''::character varying,
  "job_group" varchar(64) COLLATE "pg_catalog"."default" NOT NULL DEFAULT 'default'::character varying,
  "job_executor" varchar(64) COLLATE "pg_catalog"."default" DEFAULT 'default'::character varying,
  "invoke_target" varchar(500) COLLATE "pg_catalog"."default" NOT NULL,
  "job_args" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "job_kwargs" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "cron_expression" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "misfire_policy" varchar(20) COLLATE "pg_catalog"."default" DEFAULT '3'::character varying,
  "concurrent" char(1) COLLATE "pg_catalog"."default" DEFAULT '1'::bpchar,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''::character varying
)
;
COMMENT ON COLUMN "public"."sys_job"."job_id" IS '任务ID';
COMMENT ON COLUMN "public"."sys_job"."job_name" IS '任务名称';
COMMENT ON COLUMN "public"."sys_job"."job_group" IS '任务组名';
COMMENT ON COLUMN "public"."sys_job"."job_executor" IS '任务执行器';
COMMENT ON COLUMN "public"."sys_job"."invoke_target" IS '调用目标字符串';
COMMENT ON COLUMN "public"."sys_job"."job_args" IS '位置参数';
COMMENT ON COLUMN "public"."sys_job"."job_kwargs" IS '关键字参数';
COMMENT ON COLUMN "public"."sys_job"."cron_expression" IS 'cron执行表达式';
COMMENT ON COLUMN "public"."sys_job"."misfire_policy" IS '计划执行错误策略（1立即执行 2执行一次 3放弃执行）';
COMMENT ON COLUMN "public"."sys_job"."concurrent" IS '是否并发执行（0允许 1禁止）';
COMMENT ON COLUMN "public"."sys_job"."status" IS '状态（0正常 1暂停）';
COMMENT ON COLUMN "public"."sys_job"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_job"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_job"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_job"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_job"."remark" IS '备注信息';
COMMENT ON TABLE "public"."sys_job" IS '定时任务调度表';

-- ----------------------------
-- Table structure for sys_job_log
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_job_log";
CREATE TABLE "public"."sys_job_log" (
  "job_log_id" int8 NOT NULL DEFAULT nextval('sys_job_log_job_log_id_seq'::regclass),
  "job_name" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "job_group" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "job_executor" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "invoke_target" varchar(500) COLLATE "pg_catalog"."default" NOT NULL,
  "job_args" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "job_kwargs" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "job_trigger" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "job_message" varchar(500) COLLATE "pg_catalog"."default",
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "exception_info" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0)
)
;
COMMENT ON COLUMN "public"."sys_job_log"."job_log_id" IS '任务日志ID';
COMMENT ON COLUMN "public"."sys_job_log"."job_name" IS '任务名称';
COMMENT ON COLUMN "public"."sys_job_log"."job_group" IS '任务组名';
COMMENT ON COLUMN "public"."sys_job_log"."job_executor" IS '任务执行器';
COMMENT ON COLUMN "public"."sys_job_log"."invoke_target" IS '调用目标字符串';
COMMENT ON COLUMN "public"."sys_job_log"."job_args" IS '位置参数';
COMMENT ON COLUMN "public"."sys_job_log"."job_kwargs" IS '关键字参数';
COMMENT ON COLUMN "public"."sys_job_log"."job_trigger" IS '任务触发器';
COMMENT ON COLUMN "public"."sys_job_log"."job_message" IS '日志信息';
COMMENT ON COLUMN "public"."sys_job_log"."status" IS '执行状态（0正常 1失败）';
COMMENT ON COLUMN "public"."sys_job_log"."exception_info" IS '异常信息';
COMMENT ON COLUMN "public"."sys_job_log"."create_time" IS '创建时间';
COMMENT ON TABLE "public"."sys_job_log" IS '定时任务调度日志表';

-- ----------------------------
-- Table structure for sys_logininfor
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_logininfor";
CREATE TABLE "public"."sys_logininfor" (
  "info_id" int8 NOT NULL DEFAULT nextval('sys_logininfor_info_id_seq'::regclass),
  "user_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "ipaddr" varchar(128) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "login_location" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "browser" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "os" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "msg" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "login_time" timestamp(0)
)
;
COMMENT ON COLUMN "public"."sys_logininfor"."info_id" IS '访问ID';
COMMENT ON COLUMN "public"."sys_logininfor"."user_name" IS '用户账号';
COMMENT ON COLUMN "public"."sys_logininfor"."ipaddr" IS '登录IP地址';
COMMENT ON COLUMN "public"."sys_logininfor"."login_location" IS '登录地点';
COMMENT ON COLUMN "public"."sys_logininfor"."browser" IS '浏览器类型';
COMMENT ON COLUMN "public"."sys_logininfor"."os" IS '操作系统';
COMMENT ON COLUMN "public"."sys_logininfor"."status" IS '登录状态（0成功 1失败）';
COMMENT ON COLUMN "public"."sys_logininfor"."msg" IS '提示消息';
COMMENT ON COLUMN "public"."sys_logininfor"."login_time" IS '访问时间';
COMMENT ON TABLE "public"."sys_logininfor" IS '系统访问记录';

-- ----------------------------
-- Table structure for sys_menu
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_menu";
CREATE TABLE "public"."sys_menu" (
  "menu_id" int8 NOT NULL DEFAULT nextval('sys_menu_menu_id_seq'::regclass),
  "menu_name" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "parent_id" int8 DEFAULT 0,
  "order_num" int4 DEFAULT 0,
  "path" varchar(200) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "component" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "query" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "route_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "is_frame" int4 DEFAULT 1,
  "is_cache" int4 DEFAULT 0,
  "menu_type" char(1) COLLATE "pg_catalog"."default" DEFAULT ''::bpchar,
  "visible" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "perms" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "icon" varchar(100) COLLATE "pg_catalog"."default" DEFAULT '#'::character varying,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''::character varying
)
;
COMMENT ON COLUMN "public"."sys_menu"."menu_id" IS '菜单ID';
COMMENT ON COLUMN "public"."sys_menu"."menu_name" IS '菜单名称';
COMMENT ON COLUMN "public"."sys_menu"."parent_id" IS '父菜单ID';
COMMENT ON COLUMN "public"."sys_menu"."order_num" IS '显示顺序';
COMMENT ON COLUMN "public"."sys_menu"."path" IS '路由地址';
COMMENT ON COLUMN "public"."sys_menu"."component" IS '组件路径';
COMMENT ON COLUMN "public"."sys_menu"."query" IS '路由参数';
COMMENT ON COLUMN "public"."sys_menu"."route_name" IS '路由名称';
COMMENT ON COLUMN "public"."sys_menu"."is_frame" IS '是否为外链（0是 1否）';
COMMENT ON COLUMN "public"."sys_menu"."is_cache" IS '是否缓存（0缓存 1不缓存）';
COMMENT ON COLUMN "public"."sys_menu"."menu_type" IS '菜单类型（M目录 C菜单 F按钮）';
COMMENT ON COLUMN "public"."sys_menu"."visible" IS '菜单状态（0显示 1隐藏）';
COMMENT ON COLUMN "public"."sys_menu"."status" IS '菜单状态（0正常 1停用）';
COMMENT ON COLUMN "public"."sys_menu"."perms" IS '权限标识';
COMMENT ON COLUMN "public"."sys_menu"."icon" IS '菜单图标';
COMMENT ON COLUMN "public"."sys_menu"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_menu"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_menu"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_menu"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_menu"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_menu" IS '菜单权限表';

-- ----------------------------
-- Table structure for sys_message_read
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_message_read";
CREATE TABLE "public"."sys_message_read" (
  "id" int8 NOT NULL DEFAULT nextval('sys_message_read_id_seq'::regclass),
  "message_source" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "message_id" int8 NOT NULL,
  "user_id" int8 NOT NULL,
  "read_time" timestamp(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."sys_message_read"."id" IS '主键';
COMMENT ON COLUMN "public"."sys_message_read"."message_source" IS '消息来源';
COMMENT ON COLUMN "public"."sys_message_read"."message_id" IS '消息ID';
COMMENT ON COLUMN "public"."sys_message_read"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."sys_message_read"."read_time" IS '已读时间';
COMMENT ON TABLE "public"."sys_message_read" IS '业务消息已读记录表';

-- ----------------------------
-- Table structure for sys_mold
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_mold";
CREATE TABLE "public"."sys_mold" (
  "id" int8 NOT NULL DEFAULT nextval('sys_mold_id_seq'::regclass),
  "mold_no" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "mold_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "mold_type" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "cavity_num" int4 DEFAULT 0,
  "material" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "weight" numeric(10,2) DEFAULT 0,
  "dimension" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "quantity" int4 DEFAULT 1,
  "drawing_no" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "drawing_version" varchar(20) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "status" int4 DEFAULT 0,
  "priority" int4 DEFAULT 0,
  "assembly_status" int4 DEFAULT 0,
  "is_outsourced" int4 DEFAULT 0,
  "planned_start_time" date,
  "planned_end_time" date,
  "actual_end_time" date,
  "production_end_time" date,
  "description" text COLLATE "pg_catalog"."default",
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0)
)
;
COMMENT ON COLUMN "public"."sys_mold"."id" IS '模具ID';
COMMENT ON COLUMN "public"."sys_mold"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."sys_mold"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."sys_mold"."mold_type" IS '模具类型';
COMMENT ON COLUMN "public"."sys_mold"."cavity_num" IS '型腔数';
COMMENT ON COLUMN "public"."sys_mold"."material" IS '材料';
COMMENT ON COLUMN "public"."sys_mold"."weight" IS '重量(KG)';
COMMENT ON COLUMN "public"."sys_mold"."dimension" IS '外形尺寸';
COMMENT ON COLUMN "public"."sys_mold"."quantity" IS '数量';
COMMENT ON COLUMN "public"."sys_mold"."drawing_no" IS '图号';
COMMENT ON COLUMN "public"."sys_mold"."drawing_version" IS '图纸版本';
COMMENT ON COLUMN "public"."sys_mold"."status" IS '状态（0未开始 1进行中 2完成）';
COMMENT ON COLUMN "public"."sys_mold"."priority" IS '优先级';
COMMENT ON COLUMN "public"."sys_mold"."assembly_status" IS '组装状态（0待组装 1组装中 2组装成功 3组装失败）';
COMMENT ON COLUMN "public"."sys_mold"."is_outsourced" IS '是否委外（0内部 1委外）';
COMMENT ON COLUMN "public"."sys_mold"."planned_start_time" IS '计划开始时间';
COMMENT ON COLUMN "public"."sys_mold"."planned_end_time" IS '预计完成时间';
COMMENT ON COLUMN "public"."sys_mold"."actual_end_time" IS '实际完成时间';
COMMENT ON COLUMN "public"."sys_mold"."production_end_time" IS '排产完成时间';
COMMENT ON COLUMN "public"."sys_mold"."description" IS '描述';
COMMENT ON COLUMN "public"."sys_mold"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_mold"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_mold"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_mold"."update_time" IS '更新时间';
COMMENT ON TABLE "public"."sys_mold" IS '模具管理表';

-- ----------------------------
-- Table structure for sys_notice
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_notice";
CREATE TABLE "public"."sys_notice" (
  "notice_id" int4 NOT NULL DEFAULT nextval('sys_notice_notice_id_seq'::regclass),
  "notice_title" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "notice_type" char(1) COLLATE "pg_catalog"."default" NOT NULL,
  "notice_content" bytea,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."sys_notice"."notice_id" IS '公告ID';
COMMENT ON COLUMN "public"."sys_notice"."notice_title" IS '公告标题';
COMMENT ON COLUMN "public"."sys_notice"."notice_type" IS '公告类型（1通知 2公告）';
COMMENT ON COLUMN "public"."sys_notice"."notice_content" IS '公告内容';
COMMENT ON COLUMN "public"."sys_notice"."status" IS '公告状态（0正常 1关闭）';
COMMENT ON COLUMN "public"."sys_notice"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_notice"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_notice"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_notice"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_notice"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_notice" IS '通知公告表';

-- ----------------------------
-- Table structure for sys_notice_read
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_notice_read";
CREATE TABLE "public"."sys_notice_read" (
  "id" int8 NOT NULL DEFAULT nextval('sys_notice_read_id_seq'::regclass),
  "notice_id" int8 NOT NULL,
  "user_id" int8 NOT NULL,
  "read_time" timestamp(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."sys_notice_read"."id" IS '主键';
COMMENT ON COLUMN "public"."sys_notice_read"."notice_id" IS '消息ID';
COMMENT ON COLUMN "public"."sys_notice_read"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."sys_notice_read"."read_time" IS '已读时间';
COMMENT ON TABLE "public"."sys_notice_read" IS '用户消息已读记录表';

-- ----------------------------
-- Table structure for sys_oper_log
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_oper_log";
CREATE TABLE "public"."sys_oper_log" (
  "oper_id" int8 NOT NULL DEFAULT nextval('sys_oper_log_oper_id_seq'::regclass),
  "title" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "business_type" int4 DEFAULT 0,
  "method" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "request_method" varchar(10) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "operator_type" int4 DEFAULT 0,
  "oper_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "dept_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "oper_url" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "oper_ip" varchar(128) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "oper_location" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "oper_param" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "json_result" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "status" int4 DEFAULT 0,
  "error_msg" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "oper_time" timestamp(0),
  "cost_time" int8 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."sys_oper_log"."oper_id" IS '日志主键';
COMMENT ON COLUMN "public"."sys_oper_log"."title" IS '模块标题';
COMMENT ON COLUMN "public"."sys_oper_log"."business_type" IS '业务类型（0其它 1新增 2修改 3删除）';
COMMENT ON COLUMN "public"."sys_oper_log"."method" IS '方法名称';
COMMENT ON COLUMN "public"."sys_oper_log"."request_method" IS '请求方式';
COMMENT ON COLUMN "public"."sys_oper_log"."operator_type" IS '操作类别（0其它 1后台用户 2手机端用户）';
COMMENT ON COLUMN "public"."sys_oper_log"."oper_name" IS '操作人员';
COMMENT ON COLUMN "public"."sys_oper_log"."dept_name" IS '部门名称';
COMMENT ON COLUMN "public"."sys_oper_log"."oper_url" IS '请求URL';
COMMENT ON COLUMN "public"."sys_oper_log"."oper_ip" IS '主机地址';
COMMENT ON COLUMN "public"."sys_oper_log"."oper_location" IS '操作地点';
COMMENT ON COLUMN "public"."sys_oper_log"."oper_param" IS '请求参数';
COMMENT ON COLUMN "public"."sys_oper_log"."json_result" IS '返回参数';
COMMENT ON COLUMN "public"."sys_oper_log"."status" IS '操作状态（0正常 1异常）';
COMMENT ON COLUMN "public"."sys_oper_log"."error_msg" IS '错误消息';
COMMENT ON COLUMN "public"."sys_oper_log"."oper_time" IS '操作时间';
COMMENT ON COLUMN "public"."sys_oper_log"."cost_time" IS '消耗时间';
COMMENT ON TABLE "public"."sys_oper_log" IS '操作日志记录';

-- ----------------------------
-- Table structure for sys_post
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_post";
CREATE TABLE "public"."sys_post" (
  "post_id" int8 NOT NULL DEFAULT nextval('sys_post_post_id_seq'::regclass),
  "post_code" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "post_name" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "post_sort" int4 NOT NULL,
  "status" char(1) COLLATE "pg_catalog"."default" NOT NULL,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."sys_post"."post_id" IS '岗位ID';
COMMENT ON COLUMN "public"."sys_post"."post_code" IS '岗位编码';
COMMENT ON COLUMN "public"."sys_post"."post_name" IS '岗位名称';
COMMENT ON COLUMN "public"."sys_post"."post_sort" IS '显示顺序';
COMMENT ON COLUMN "public"."sys_post"."status" IS '状态（0正常 1停用）';
COMMENT ON COLUMN "public"."sys_post"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_post"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_post"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_post"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_post"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_post" IS '岗位信息表';

-- ----------------------------
-- Table structure for sys_role
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_role";
CREATE TABLE "public"."sys_role" (
  "role_id" int8 NOT NULL DEFAULT nextval('sys_role_role_id_seq'::regclass),
  "role_name" varchar(30) COLLATE "pg_catalog"."default" NOT NULL,
  "role_key" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "role_sort" int4 NOT NULL,
  "data_scope" char(1) COLLATE "pg_catalog"."default" DEFAULT '1'::bpchar,
  "menu_check_strictly" int2 DEFAULT 1,
  "dept_check_strictly" int2 DEFAULT 1,
  "status" char(1) COLLATE "pg_catalog"."default" NOT NULL,
  "del_flag" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."sys_role"."role_id" IS '角色ID';
COMMENT ON COLUMN "public"."sys_role"."role_name" IS '角色名称';
COMMENT ON COLUMN "public"."sys_role"."role_key" IS '角色权限字符串';
COMMENT ON COLUMN "public"."sys_role"."role_sort" IS '显示顺序';
COMMENT ON COLUMN "public"."sys_role"."data_scope" IS '数据范围（1：全部数据权限 2：自定数据权限 3：本部门数据权限 4：本部门及以下数据权限）';
COMMENT ON COLUMN "public"."sys_role"."menu_check_strictly" IS '菜单树选择项是否关联显示';
COMMENT ON COLUMN "public"."sys_role"."dept_check_strictly" IS '部门树选择项是否关联显示';
COMMENT ON COLUMN "public"."sys_role"."status" IS '角色状态（0正常 1停用）';
COMMENT ON COLUMN "public"."sys_role"."del_flag" IS '删除标志（0代表存在 2代表删除）';
COMMENT ON COLUMN "public"."sys_role"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_role"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_role"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_role"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_role"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_role" IS '角色信息表';

-- ----------------------------
-- Table structure for sys_role_dept
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_role_dept";
CREATE TABLE "public"."sys_role_dept" (
  "role_id" int8 NOT NULL,
  "dept_id" int8 NOT NULL
)
;
COMMENT ON COLUMN "public"."sys_role_dept"."role_id" IS '角色ID';
COMMENT ON COLUMN "public"."sys_role_dept"."dept_id" IS '部门ID';
COMMENT ON TABLE "public"."sys_role_dept" IS '角色和部门关联表';

-- ----------------------------
-- Table structure for sys_role_menu
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_role_menu";
CREATE TABLE "public"."sys_role_menu" (
  "role_id" int8 NOT NULL,
  "menu_id" int8 NOT NULL
)
;
COMMENT ON COLUMN "public"."sys_role_menu"."role_id" IS '角色ID';
COMMENT ON COLUMN "public"."sys_role_menu"."menu_id" IS '菜单ID';
COMMENT ON TABLE "public"."sys_role_menu" IS '角色和菜单关联表';

-- ----------------------------
-- Table structure for sys_user
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_user";
CREATE TABLE "public"."sys_user" (
  "user_id" int8 NOT NULL DEFAULT nextval('sys_user_user_id_seq'::regclass),
  "dept_id" int8,
  "user_name" varchar(30) COLLATE "pg_catalog"."default" NOT NULL,
  "nick_name" varchar(30) COLLATE "pg_catalog"."default" NOT NULL,
  "user_type" varchar(2) COLLATE "pg_catalog"."default" DEFAULT '00'::character varying,
  "email" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "phonenumber" varchar(11) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "sex" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "avatar" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "password" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "del_flag" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "login_ip" varchar(128) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "login_date" timestamp(0),
  "pwd_update_date" timestamp(0),
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "create_time" timestamp(0),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''::character varying,
  "update_time" timestamp(0),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying
)
;
COMMENT ON COLUMN "public"."sys_user"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."sys_user"."dept_id" IS '部门ID';
COMMENT ON COLUMN "public"."sys_user"."user_name" IS '用户账号';
COMMENT ON COLUMN "public"."sys_user"."nick_name" IS '用户昵称';
COMMENT ON COLUMN "public"."sys_user"."user_type" IS '用户类型（00系统用户）';
COMMENT ON COLUMN "public"."sys_user"."email" IS '用户邮箱';
COMMENT ON COLUMN "public"."sys_user"."phonenumber" IS '手机号码';
COMMENT ON COLUMN "public"."sys_user"."sex" IS '用户性别（0男 1女 2未知）';
COMMENT ON COLUMN "public"."sys_user"."avatar" IS '头像地址';
COMMENT ON COLUMN "public"."sys_user"."password" IS '密码';
COMMENT ON COLUMN "public"."sys_user"."status" IS '帐号状态（0正常 1停用）';
COMMENT ON COLUMN "public"."sys_user"."del_flag" IS '删除标志（0代表存在 2代表删除）';
COMMENT ON COLUMN "public"."sys_user"."login_ip" IS '最后登录IP';
COMMENT ON COLUMN "public"."sys_user"."login_date" IS '最后登录时间';
COMMENT ON COLUMN "public"."sys_user"."pwd_update_date" IS '密码最后更新时间';
COMMENT ON COLUMN "public"."sys_user"."create_by" IS '创建者';
COMMENT ON COLUMN "public"."sys_user"."create_time" IS '创建时间';
COMMENT ON COLUMN "public"."sys_user"."update_by" IS '更新者';
COMMENT ON COLUMN "public"."sys_user"."update_time" IS '更新时间';
COMMENT ON COLUMN "public"."sys_user"."remark" IS '备注';
COMMENT ON TABLE "public"."sys_user" IS '用户信息表';

-- ----------------------------
-- Table structure for sys_user_post
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_user_post";
CREATE TABLE "public"."sys_user_post" (
  "user_id" int8 NOT NULL,
  "post_id" int8 NOT NULL
)
;
COMMENT ON COLUMN "public"."sys_user_post"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."sys_user_post"."post_id" IS '岗位ID';
COMMENT ON TABLE "public"."sys_user_post" IS '用户与岗位关联表';

-- ----------------------------
-- Table structure for sys_user_role
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_user_role";
CREATE TABLE "public"."sys_user_role" (
  "user_id" int8 NOT NULL,
  "role_id" int8 NOT NULL
)
;
COMMENT ON COLUMN "public"."sys_user_role"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."sys_user_role"."role_id" IS '角色ID';
COMMENT ON TABLE "public"."sys_user_role" IS '用户和角色关联表';

-- ----------------------------
-- Table structure for trial_mold
-- ----------------------------
DROP TABLE IF EXISTS "public"."trial_mold";
CREATE TABLE "public"."trial_mold" (
  "id" int8 NOT NULL DEFAULT nextval('trial_mold_id_seq'::regclass),
  "trial_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8 NOT NULL,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "trial_type" varchar(20) COLLATE "pg_catalog"."default",
  "trial_machine" varchar(100) COLLATE "pg_catalog"."default",
  "trial_material" varchar(100) COLLATE "pg_catalog"."default",
  "trial_quantity" int4,
  "trial_date" timestamp(6),
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "trial_params" text COLLATE "pg_catalog"."default",
  "defect_description" text COLLATE "pg_catalog"."default",
  "improvement_suggestion" text COLLATE "pg_catalog"."default",
  "trial_by" int8,
  "trial_by_name" varchar(50) COLLATE "pg_catalog"."default",
  "confirm_by" int8,
  "confirm_by_name" varchar(50) COLLATE "pg_catalog"."default",
  "confirm_time" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" text COLLATE "pg_catalog"."default",
  "trial_result" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."trial_mold"."id" IS '主键';
COMMENT ON COLUMN "public"."trial_mold"."trial_no" IS '试模单号';
COMMENT ON COLUMN "public"."trial_mold"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."trial_mold"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."trial_mold"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."trial_mold"."trial_type" IS '试模类型：first-首次试模，modify-改模试模，final-最终试模';
COMMENT ON COLUMN "public"."trial_mold"."trial_machine" IS '试模机台';
COMMENT ON COLUMN "public"."trial_mold"."trial_material" IS '试模材料';
COMMENT ON COLUMN "public"."trial_mold"."trial_quantity" IS '试模数量';
COMMENT ON COLUMN "public"."trial_mold"."trial_date" IS '试模日期';
COMMENT ON COLUMN "public"."trial_mold"."status" IS '状态：pending-待试模，running-试模中，completed-已完成';
COMMENT ON COLUMN "public"."trial_mold"."trial_params" IS '试模参数(JSON)';
COMMENT ON COLUMN "public"."trial_mold"."defect_description" IS '缺陷描述';
COMMENT ON COLUMN "public"."trial_mold"."improvement_suggestion" IS '改进建议';
COMMENT ON COLUMN "public"."trial_mold"."trial_by" IS '试模人员ID';
COMMENT ON COLUMN "public"."trial_mold"."trial_by_name" IS '试模人员姓名';
COMMENT ON COLUMN "public"."trial_mold"."confirm_by" IS '确认人员ID';
COMMENT ON COLUMN "public"."trial_mold"."confirm_by_name" IS '确认人员姓名';
COMMENT ON COLUMN "public"."trial_mold"."confirm_time" IS '确认时间';
COMMENT ON COLUMN "public"."trial_mold"."remark" IS '备注';
COMMENT ON COLUMN "public"."trial_mold"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."trial_mold"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."trial_mold"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."trial_mold"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."trial_mold"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."trial_mold"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."trial_mold"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON COLUMN "public"."trial_mold"."trial_result" IS '试模结果/问题描述';
COMMENT ON TABLE "public"."trial_mold" IS '试模记录表';

-- ----------------------------
-- Table structure for warehouse
-- ----------------------------
DROP TABLE IF EXISTS "public"."warehouse";
CREATE TABLE "public"."warehouse" (
  "id" int8 NOT NULL DEFAULT nextval('warehouse_id_seq'::regclass),
  "warehouse_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "warehouse_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "warehouse_type" int2 DEFAULT 1,
  "location" varchar(200) COLLATE "pg_catalog"."default",
  "manager_id" int8,
  "manager_name" varchar(50) COLLATE "pg_catalog"."default",
  "phone" varchar(20) COLLATE "pg_catalog"."default",
  "status" int2 DEFAULT 1,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."warehouse"."id" IS '主键';
COMMENT ON COLUMN "public"."warehouse"."warehouse_no" IS '仓库编号';
COMMENT ON COLUMN "public"."warehouse"."warehouse_name" IS '仓库名称';
COMMENT ON COLUMN "public"."warehouse"."warehouse_type" IS '仓库类型：1-原材料仓，2-标准件仓，3-模具配件仓，4-半成品仓，5-成品仓，6-工具仓，7-辅料仓';
COMMENT ON COLUMN "public"."warehouse"."location" IS '仓库位置';
COMMENT ON COLUMN "public"."warehouse"."manager_id" IS '负责人ID';
COMMENT ON COLUMN "public"."warehouse"."manager_name" IS '负责人姓名';
COMMENT ON COLUMN "public"."warehouse"."phone" IS '联系电话';
COMMENT ON COLUMN "public"."warehouse"."status" IS '状态：0-禁用，1-启用';
COMMENT ON COLUMN "public"."warehouse"."remark" IS '备注';
COMMENT ON COLUMN "public"."warehouse"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."warehouse"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."warehouse"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."warehouse"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."warehouse"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."warehouse" IS '仓库表';

-- ----------------------------
-- Table structure for wf_approval_record
-- ----------------------------
DROP TABLE IF EXISTS "public"."wf_approval_record";
CREATE TABLE "public"."wf_approval_record" (
  "id" int8 NOT NULL DEFAULT nextval('wf_approval_record_id_seq'::regclass),
  "instance_id" int8 NOT NULL,
  "node_id" int8 NOT NULL,
  "node_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "approver_id" int8 NOT NULL,
  "approver_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "action" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "comment" text COLLATE "pg_catalog"."default",
  "attachment" varchar(500) COLLATE "pg_catalog"."default",
  "action_time" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP
)
;
COMMENT ON COLUMN "public"."wf_approval_record"."id" IS '主键';
COMMENT ON COLUMN "public"."wf_approval_record"."instance_id" IS '审批实例ID';
COMMENT ON COLUMN "public"."wf_approval_record"."node_id" IS '节点ID';
COMMENT ON COLUMN "public"."wf_approval_record"."node_name" IS '节点名称';
COMMENT ON COLUMN "public"."wf_approval_record"."approver_id" IS '审批人ID';
COMMENT ON COLUMN "public"."wf_approval_record"."approver_name" IS '审批人姓名';
COMMENT ON COLUMN "public"."wf_approval_record"."action" IS '操作：submit-提交, approve-通过, reject-驳回, cancel-撤销, transfer-转交';
COMMENT ON COLUMN "public"."wf_approval_record"."comment" IS '审批意见';
COMMENT ON COLUMN "public"."wf_approval_record"."attachment" IS '附件';
COMMENT ON COLUMN "public"."wf_approval_record"."action_time" IS '操作时间';
COMMENT ON COLUMN "public"."wf_approval_record"."created_at" IS '创建时间';
COMMENT ON TABLE "public"."wf_approval_record" IS '审批记录表';

-- ----------------------------
-- Table structure for wf_node_definition
-- ----------------------------
DROP TABLE IF EXISTS "public"."wf_node_definition";
CREATE TABLE "public"."wf_node_definition" (
  "id" int8 NOT NULL DEFAULT nextval('wf_node_definition_id_seq'::regclass),
  "process_id" int8 NOT NULL,
  "node_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "node_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "node_type" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "node_order" int4 NOT NULL,
  "approver_type" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "approver_ids" text COLLATE "pg_catalog"."default",
  "role_ids" text COLLATE "pg_catalog"."default",
  "next_node_id" int8,
  "reject_node_id" int8,
  "timeout_hours" int4,
  "timeout_action" varchar(20) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."wf_node_definition"."id" IS '主键';
COMMENT ON COLUMN "public"."wf_node_definition"."process_id" IS '流程ID';
COMMENT ON COLUMN "public"."wf_node_definition"."node_code" IS '节点编码';
COMMENT ON COLUMN "public"."wf_node_definition"."node_name" IS '节点名称';
COMMENT ON COLUMN "public"."wf_node_definition"."node_type" IS '节点类型：start-开始, approval-审批, end-结束';
COMMENT ON COLUMN "public"."wf_node_definition"."node_order" IS '节点顺序';
COMMENT ON COLUMN "public"."wf_node_definition"."approver_type" IS '审批人类型：user-指定用户, role-指定角色, dept_head-部门主管, initiator-发起人';
COMMENT ON COLUMN "public"."wf_node_definition"."approver_ids" IS '审批人ID列表(逗号分隔)';
COMMENT ON COLUMN "public"."wf_node_definition"."role_ids" IS '角色ID列表(逗号分隔)';
COMMENT ON COLUMN "public"."wf_node_definition"."next_node_id" IS '下一节点ID';
COMMENT ON COLUMN "public"."wf_node_definition"."reject_node_id" IS '驳回节点ID';
COMMENT ON COLUMN "public"."wf_node_definition"."timeout_hours" IS '超时时间(小时)';
COMMENT ON COLUMN "public"."wf_node_definition"."timeout_action" IS '超时动作：auto_pass-自动通过, auto_reject-自动驳回, notify-仅通知';
COMMENT ON COLUMN "public"."wf_node_definition"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."wf_node_definition"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."wf_node_definition"."is_deleted" IS '是否删除';
COMMENT ON TABLE "public"."wf_node_definition" IS '审批节点配置表';

-- ----------------------------
-- Table structure for wf_process_definition
-- ----------------------------
DROP TABLE IF EXISTS "public"."wf_process_definition";
CREATE TABLE "public"."wf_process_definition" (
  "id" int8 NOT NULL DEFAULT nextval('wf_process_definition_id_seq'::regclass),
  "process_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "process_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "process_type" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "description" text COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'active'::character varying,
  "version" int4 DEFAULT 1,
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."wf_process_definition"."id" IS '主键';
COMMENT ON COLUMN "public"."wf_process_definition"."process_code" IS '流程编码';
COMMENT ON COLUMN "public"."wf_process_definition"."process_name" IS '流程名称';
COMMENT ON COLUMN "public"."wf_process_definition"."process_type" IS '流程类型：purchase_request-采购申请, delivery_change-交期变更, design_change-设变申请';
COMMENT ON COLUMN "public"."wf_process_definition"."description" IS '流程描述';
COMMENT ON COLUMN "public"."wf_process_definition"."status" IS '状态：active-启用, inactive-停用';
COMMENT ON COLUMN "public"."wf_process_definition"."version" IS '版本号';
COMMENT ON COLUMN "public"."wf_process_definition"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."wf_process_definition"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."wf_process_definition"."is_deleted" IS '是否删除';
COMMENT ON COLUMN "public"."wf_process_definition"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."wf_process_definition"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."wf_process_definition" IS '审批流程配置表';

-- ----------------------------
-- Table structure for wf_process_instance
-- ----------------------------
DROP TABLE IF EXISTS "public"."wf_process_instance";
CREATE TABLE "public"."wf_process_instance" (
  "id" int8 NOT NULL DEFAULT nextval('wf_process_instance_id_seq'::regclass),
  "process_id" int8 NOT NULL,
  "process_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "process_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "business_type" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "business_id" int8 NOT NULL,
  "business_no" varchar(100) COLLATE "pg_catalog"."default",
  "title" varchar(200) COLLATE "pg_catalog"."default",
  "initiator_id" int8 NOT NULL,
  "initiator_name" varchar(100) COLLATE "pg_catalog"."default",
  "current_node_id" int8,
  "current_node_name" varchar(100) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'pending'::character varying,
  "start_time" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "end_time" timestamp(6),
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."wf_process_instance"."id" IS '主键';
COMMENT ON COLUMN "public"."wf_process_instance"."process_id" IS '流程定义ID';
COMMENT ON COLUMN "public"."wf_process_instance"."process_code" IS '流程编码';
COMMENT ON COLUMN "public"."wf_process_instance"."process_name" IS '流程名称';
COMMENT ON COLUMN "public"."wf_process_instance"."business_type" IS '业务类型：purchase_request, delivery_change, design_change';
COMMENT ON COLUMN "public"."wf_process_instance"."business_id" IS '业务ID';
COMMENT ON COLUMN "public"."wf_process_instance"."business_no" IS '业务单号';
COMMENT ON COLUMN "public"."wf_process_instance"."title" IS '审批标题';
COMMENT ON COLUMN "public"."wf_process_instance"."initiator_id" IS '发起人ID';
COMMENT ON COLUMN "public"."wf_process_instance"."initiator_name" IS '发起人姓名';
COMMENT ON COLUMN "public"."wf_process_instance"."current_node_id" IS '当前节点ID';
COMMENT ON COLUMN "public"."wf_process_instance"."current_node_name" IS '当前节点名称';
COMMENT ON COLUMN "public"."wf_process_instance"."status" IS '状态：pending-审批中, approved-已通过, rejected-已驳回, cancelled-已取消';
COMMENT ON COLUMN "public"."wf_process_instance"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."wf_process_instance"."end_time" IS '结束时间';
COMMENT ON COLUMN "public"."wf_process_instance"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."wf_process_instance"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."wf_process_instance"."is_deleted" IS '是否删除';
COMMENT ON TABLE "public"."wf_process_instance" IS '审批实例表';

-- ----------------------------
-- Table structure for wf_todo_task
-- ----------------------------
DROP TABLE IF EXISTS "public"."wf_todo_task";
CREATE TABLE "public"."wf_todo_task" (
  "id" int8 NOT NULL DEFAULT nextval('wf_todo_task_id_seq'::regclass),
  "instance_id" int8 NOT NULL,
  "node_id" int8 NOT NULL,
  "node_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "business_type" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "business_id" int8 NOT NULL,
  "business_no" varchar(100) COLLATE "pg_catalog"."default",
  "title" varchar(200) COLLATE "pg_catalog"."default",
  "assignee_id" int8 NOT NULL,
  "assignee_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'pending'::character varying,
  "due_time" timestamp(6),
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0
)
;
COMMENT ON COLUMN "public"."wf_todo_task"."id" IS '主键';
COMMENT ON COLUMN "public"."wf_todo_task"."instance_id" IS '审批实例ID';
COMMENT ON COLUMN "public"."wf_todo_task"."node_id" IS '节点ID';
COMMENT ON COLUMN "public"."wf_todo_task"."node_name" IS '节点名称';
COMMENT ON COLUMN "public"."wf_todo_task"."business_type" IS '业务类型';
COMMENT ON COLUMN "public"."wf_todo_task"."business_id" IS '业务ID';
COMMENT ON COLUMN "public"."wf_todo_task"."business_no" IS '业务单号';
COMMENT ON COLUMN "public"."wf_todo_task"."title" IS '任务标题';
COMMENT ON COLUMN "public"."wf_todo_task"."assignee_id" IS '处理人ID';
COMMENT ON COLUMN "public"."wf_todo_task"."assignee_name" IS '处理人姓名';
COMMENT ON COLUMN "public"."wf_todo_task"."status" IS '状态：pending-待处理, completed-已完成, cancelled-已取消';
COMMENT ON COLUMN "public"."wf_todo_task"."due_time" IS '截止时间';
COMMENT ON COLUMN "public"."wf_todo_task"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."wf_todo_task"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."wf_todo_task"."is_deleted" IS '是否删除';
COMMENT ON TABLE "public"."wf_todo_task" IS '待办任务表';

-- ----------------------------
-- Table structure for work_order
-- ----------------------------
DROP TABLE IF EXISTS "public"."work_order";
CREATE TABLE "public"."work_order" (
  "id" int8 NOT NULL DEFAULT nextval('work_order_id_seq'::regclass),
  "order_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "schedule_id" int8,
  "schedule_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "operation_id" int8,
  "operation_no" varchar(50) COLLATE "pg_catalog"."default",
  "operation_name" varchar(200) COLLATE "pg_catalog"."default",
  "equipment_id" int8,
  "equipment_no" varchar(50) COLLATE "pg_catalog"."default",
  "equipment_name" varchar(200) COLLATE "pg_catalog"."default",
  "worker_id" int8,
  "worker_name" varchar(50) COLLATE "pg_catalog"."default",
  "plan_quantity" numeric(10,3),
  "completed_quantity" numeric(10,3) DEFAULT 0,
  "qualified_quantity" numeric(10,3) DEFAULT 0,
  "unqualified_quantity" numeric(10,3) DEFAULT 0,
  "status" int2 DEFAULT 0,
  "priority" int2 DEFAULT 0,
  "plan_start_time" timestamp(0),
  "plan_end_time" timestamp(0),
  "actual_start_time" timestamp(0),
  "actual_end_time" timestamp(0),
  "plan_hours" numeric(10,2),
  "actual_hours" numeric(10,2),
  "progress" int2 DEFAULT 0,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8,
  "process_id" int8,
  "process_name" varchar(200) COLLATE "pg_catalog"."default",
  "operation_sequence" int4,
  "required_end_time" timestamp(6),
  "source_type" varchar(30) COLLATE "pg_catalog"."default" DEFAULT 'part_process'::character varying,
  "schedule_status" int2 DEFAULT 0,
  "bom_version" varchar(50) COLLATE "pg_catalog"."default",
  "schedule_batch_no" varchar(50) COLLATE "pg_catalog"."default",
  "schedule_version" varchar(50) COLLATE "pg_catalog"."default",
  "conflict_flag" int2 DEFAULT 0,
  "conflict_reason" text COLLATE "pg_catalog"."default",
  "schedule_feedback_time" timestamp(6),
  "abnormal_status" int2 DEFAULT 0,
  "repair_order_id" int8,
  "repair_order_no" varchar(50) COLLATE "pg_catalog"."default",
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" text COLLATE "pg_catalog"."default",
  "is_rework_order" int2 DEFAULT 0,
  "parent_order_id" int8,
  "parent_order_no" varchar(50) COLLATE "pg_catalog"."default",
  "reschedule_request_status" int2 DEFAULT 0,
  "reschedule_request_reason" text COLLATE "pg_catalog"."default",
  "reschedule_request_time" timestamp(6),
  "reschedule_processed_time" timestamp(6),
  "reschedule_processed_note" text COLLATE "pg_catalog"."default",
  "rework_order_count" int4 DEFAULT 0,
  "rework_completed_quantity" numeric(10,3) DEFAULT 0,
  "rework_qualified_quantity" numeric(10,3) DEFAULT 0,
  "rework_unqualified_quantity" numeric(10,3) DEFAULT 0
)
;
COMMENT ON COLUMN "public"."work_order"."id" IS '主键';
COMMENT ON COLUMN "public"."work_order"."order_no" IS '工单号';
COMMENT ON COLUMN "public"."work_order"."schedule_id" IS '排产计划ID';
COMMENT ON COLUMN "public"."work_order"."schedule_no" IS '排产单号';
COMMENT ON COLUMN "public"."work_order"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."work_order"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."work_order"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."work_order"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."work_order"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."work_order"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."work_order"."operation_id" IS '工序ID';
COMMENT ON COLUMN "public"."work_order"."operation_no" IS '工序编号';
COMMENT ON COLUMN "public"."work_order"."operation_name" IS '工序名称';
COMMENT ON COLUMN "public"."work_order"."equipment_id" IS '分配设备ID';
COMMENT ON COLUMN "public"."work_order"."equipment_no" IS '设备编号';
COMMENT ON COLUMN "public"."work_order"."equipment_name" IS '设备名称';
COMMENT ON COLUMN "public"."work_order"."worker_id" IS '分配人员ID';
COMMENT ON COLUMN "public"."work_order"."worker_name" IS '分配人员姓名';
COMMENT ON COLUMN "public"."work_order"."plan_quantity" IS '计划数量';
COMMENT ON COLUMN "public"."work_order"."completed_quantity" IS '完成数量';
COMMENT ON COLUMN "public"."work_order"."qualified_quantity" IS '合格数量';
COMMENT ON COLUMN "public"."work_order"."unqualified_quantity" IS '不合格数量';
COMMENT ON COLUMN "public"."work_order"."status" IS '状态：0-待开工，1-进行中，2-暂停，3-已完成，4-已取消';
COMMENT ON COLUMN "public"."work_order"."priority" IS '优先级';
COMMENT ON COLUMN "public"."work_order"."plan_start_time" IS '计划开始时间';
COMMENT ON COLUMN "public"."work_order"."plan_end_time" IS '计划结束时间';
COMMENT ON COLUMN "public"."work_order"."actual_start_time" IS '实际开始时间';
COMMENT ON COLUMN "public"."work_order"."actual_end_time" IS '实际结束时间';
COMMENT ON COLUMN "public"."work_order"."plan_hours" IS '计划工时(小时)';
COMMENT ON COLUMN "public"."work_order"."actual_hours" IS '实际工时(小时)';
COMMENT ON COLUMN "public"."work_order"."progress" IS '完成进度(%)';
COMMENT ON COLUMN "public"."work_order"."remark" IS '备注';
COMMENT ON COLUMN "public"."work_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."work_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."work_order"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."work_order"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."work_order"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."work_order" IS '工单表';

-- ----------------------------
-- Table structure for work_report
-- ----------------------------
DROP TABLE IF EXISTS "public"."work_report";
CREATE TABLE "public"."work_report" (
  "id" int8 NOT NULL DEFAULT nextval('work_report_id_seq'::regclass),
  "order_id" int8 NOT NULL,
  "order_no" varchar(50) COLLATE "pg_catalog"."default",
  "worker_id" int8,
  "worker_name" varchar(50) COLLATE "pg_catalog"."default",
  "report_type" int2 DEFAULT 1,
  "report_quantity" numeric(10,3),
  "qualified_quantity" numeric(10,3),
  "unqualified_quantity" numeric(10,3),
  "work_hours" numeric(10,2),
  "start_time" timestamp(0),
  "end_time" timestamp(0),
  "equipment_id" int8,
  "equipment_name" varchar(200) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "created_by" int8
)
;
COMMENT ON COLUMN "public"."work_report"."id" IS '主键';
COMMENT ON COLUMN "public"."work_report"."order_id" IS '工单ID';
COMMENT ON COLUMN "public"."work_report"."order_no" IS '工单号';
COMMENT ON COLUMN "public"."work_report"."worker_id" IS '报工人ID';
COMMENT ON COLUMN "public"."work_report"."worker_name" IS '报工人姓名';
COMMENT ON COLUMN "public"."work_report"."report_type" IS '报工类型：1-开工，2-报工，3-完工，4-暂停';
COMMENT ON COLUMN "public"."work_report"."report_quantity" IS '报工数量';
COMMENT ON COLUMN "public"."work_report"."qualified_quantity" IS '合格数量';
COMMENT ON COLUMN "public"."work_report"."unqualified_quantity" IS '不合格数量';
COMMENT ON COLUMN "public"."work_report"."work_hours" IS '工时(小时)';
COMMENT ON COLUMN "public"."work_report"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."work_report"."end_time" IS '结束时间';
COMMENT ON COLUMN "public"."work_report"."equipment_id" IS '使用设备ID';
COMMENT ON COLUMN "public"."work_report"."equipment_name" IS '使用设备名称';
COMMENT ON COLUMN "public"."work_report"."remark" IS '备注';
COMMENT ON COLUMN "public"."work_report"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."work_report"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."work_report"."created_by" IS '创建人';
COMMENT ON TABLE "public"."work_report" IS '工单报工记录表';

-- ----------------------------
-- Function structure for find_in_set
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."find_in_set"(int8, varchar);
CREATE FUNCTION "public"."find_in_set"(int8, varchar)
  RETURNS "pg_catalog"."bool" AS $BODY$
DECLARE
    STR ALIAS FOR $1;
    STRS ALIAS FOR $2;
    POS INTEGER;
    STATUS BOOLEAN;
BEGIN
    SELECT POSITION( ','||STR||',' IN ','||STRS||',') INTO POS;
    IF POS > 0 THEN
        STATUS = TRUE;
    ELSE
        STATUS = FALSE;
    END IF;
    RETURN STATUS;
END;
$BODY$
  LANGUAGE plpgsql VOLATILE
  COST 100;

-- ----------------------------
-- Function structure for notify_work_order_generated
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."notify_work_order_generated"();
CREATE FUNCTION "public"."notify_work_order_generated"()
  RETURNS "pg_catalog"."trigger" AS $BODY$
BEGIN
    IF COALESCE(NEW.is_deleted, 0) = 0 THEN
        PERFORM pg_notify(
            'work_order_generated',
            json_build_object(
                'id', NEW.id,
                'order_no', NEW.order_no
            )::text
        );
    END IF;
    RETURN NEW;
END;
$BODY$
  LANGUAGE plpgsql VOLATILE
  COST 100;

-- ----------------------------
-- Function structure for substring_index
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."substring_index"(varchar, varchar, int4);
CREATE FUNCTION "public"."substring_index"(varchar, varchar, int4)
  RETURNS "pg_catalog"."varchar" AS $BODY$
DECLARE
tokens varchar[];
length integer ;
indexnum integer;
BEGIN
tokens := pg_catalog.string_to_array($1, $2);
length := pg_catalog.array_upper(tokens, 1);
indexnum := length - ($3 * -1) + 1;
IF $3 >= 0 THEN
RETURN pg_catalog.array_to_string(tokens[1:$3], $2);
ELSE
RETURN pg_catalog.array_to_string(tokens[indexnum:length], $2);
END IF;
END;
$BODY$
  LANGUAGE plpgsql IMMUTABLE STRICT
  COST 100;

-- ----------------------------
-- View structure for list_column
-- ----------------------------
DROP VIEW IF EXISTS "public"."list_column";
CREATE VIEW "public"."list_column" AS  SELECT c.relname AS table_name,
    a.attname AS column_name,
    d.description AS column_comment,
        CASE
            WHEN a.attnotnull AND con.conname IS NULL THEN '1'::text
            ELSE '0'::text
        END AS is_required,
        CASE
            WHEN con.conname IS NOT NULL THEN '1'::text
            ELSE '0'::text
        END AS is_pk,
    a.attnum AS sort,
        CASE
            WHEN "position"(pg_get_expr(ad.adbin, ad.adrelid), ((c.relname::text || '_'::text) || a.attname::text) || '_seq'::text) > 0 THEN '1'::text
            ELSE '0'::text
        END AS is_increment,
    btrim(
        CASE
            WHEN t.typelem <> 0::oid AND t.typlen = '-1'::integer THEN 'ARRAY'::text
            ELSE
            CASE
                WHEN t.typtype = 'd'::"char" THEN format_type(t.typbasetype, NULL::integer)
                ELSE format_type(a.atttypid, NULL::integer)
            END
        END, '"'::text) AS column_type
   FROM pg_attribute a
     JOIN (pg_class c
     JOIN pg_namespace n ON c.relnamespace = n.oid) ON a.attrelid = c.oid
     LEFT JOIN pg_description d ON d.objoid = c.oid AND a.attnum = d.objsubid
     LEFT JOIN pg_constraint con ON con.conrelid = c.oid AND (a.attnum = ANY (con.conkey))
     LEFT JOIN pg_attrdef ad ON a.attrelid = ad.adrelid AND a.attnum = ad.adnum
     LEFT JOIN pg_type t ON a.atttypid = t.oid
  WHERE (c.relkind = ANY (ARRAY['r'::"char", 'p'::"char"])) AND a.attnum > 0 AND n.nspname = 'public'::name AND NOT a.attisdropped
  ORDER BY c.relname, a.attnum;

-- ----------------------------
-- View structure for list_table
-- ----------------------------
DROP VIEW IF EXISTS "public"."list_table";
CREATE VIEW "public"."list_table" AS  SELECT c.relname AS table_name,
    obj_description(c.oid) AS table_comment,
    CURRENT_TIMESTAMP AS create_time,
    CURRENT_TIMESTAMP AS update_time
   FROM pg_class c
     LEFT JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE (c.relkind = ANY (ARRAY['r'::"char", 'p'::"char"])) AND c.relname !~~ 'spatial_%'::text AND n.nspname = 'public'::name AND n.nspname <> ''::name;

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."ai_chat_config_chat_config_id_seq"
OWNED BY "public"."ai_chat_config"."chat_config_id";
SELECT setval('"public"."ai_chat_config_chat_config_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."ai_chat_message_message_pk_seq"
OWNED BY "public"."ai_chat_message"."message_pk";
SELECT setval('"public"."ai_chat_message_message_pk_seq"', 124, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."ai_models_model_id_seq"
OWNED BY "public"."ai_models"."model_id";
SELECT setval('"public"."ai_models_model_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."ai_skills_skill_id_seq"
OWNED BY "public"."ai_skills"."skill_id";
SELECT setval('"public"."ai_skills_skill_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."assembly_id_seq"
OWNED BY "public"."assembly"."id";
SELECT setval('"public"."assembly_id_seq"', 4, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auxiliary_resource_id_seq"
OWNED BY "public"."auxiliary_resource"."id";
SELECT setval('"public"."auxiliary_resource_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."bom_id_seq"
OWNED BY "public"."bom"."id";
SELECT setval('"public"."bom_id_seq"', 921216, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."contract_change_id_seq"
OWNED BY "public"."contract_change"."id";
SELECT setval('"public"."contract_change_id_seq"', 31, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."contract_id_seq"
OWNED BY "public"."contract"."id";
SELECT setval('"public"."contract_id_seq"', 920802, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."contract_payment_plan_id_seq"
OWNED BY "public"."contract_payment_plan"."id";
SELECT setval('"public"."contract_payment_plan_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
SELECT setval('"public"."delay_agreement_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."delivery_change_id_seq"
OWNED BY "public"."delivery_change"."id";
SELECT setval('"public"."delivery_change_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."delivery_id_seq"
OWNED BY "public"."delivery"."id";
SELECT setval('"public"."delivery_id_seq"', 3, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."design_change_cost_id_seq"
OWNED BY "public"."design_change_cost"."id";
SELECT setval('"public"."design_change_cost_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."design_change_detail_id_seq"
OWNED BY "public"."design_change_detail"."id";
SELECT setval('"public"."design_change_detail_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."design_change_execution_id_seq"
OWNED BY "public"."design_change_execution"."id";
SELECT setval('"public"."design_change_execution_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."design_change_id_seq"
OWNED BY "public"."design_change"."id";
SELECT setval('"public"."design_change_id_seq"', 5, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."design_change_item_id_seq"
OWNED BY "public"."design_change_item"."id";
SELECT setval('"public"."design_change_item_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."equipment_id_seq"
OWNED BY "public"."equipment"."id";
SELECT setval('"public"."equipment_id_seq"', 920702, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."equipment_operation_id_seq"
OWNED BY "public"."equipment_operation"."id";
SELECT setval('"public"."equipment_operation_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."equipment_time_window_id_seq"
OWNED BY "public"."equipment_time_window"."id";
SELECT setval('"public"."equipment_time_window_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."equipment_unavailable_unavailable_id_seq"
OWNED BY "public"."equipment_unavailable"."unavailable_id";
SELECT setval('"public"."equipment_unavailable_unavailable_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."gen_table_column_column_id_seq"
OWNED BY "public"."gen_table_column"."column_id";
SELECT setval('"public"."gen_table_column_column_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."gen_table_table_id_seq"
OWNED BY "public"."gen_table"."table_id";
SELECT setval('"public"."gen_table_table_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."inbound_allocation_id_seq"
OWNED BY "public"."inbound_allocation"."id";
SELECT setval('"public"."inbound_allocation_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_batch_id_seq"
OWNED BY "public"."material_batch"."id";
SELECT setval('"public"."material_batch_id_seq"', 920506, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_check_detail_id_seq"
OWNED BY "public"."material_check_detail"."id";
SELECT setval('"public"."material_check_detail_id_seq"', 83, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_check_record_id_seq"
OWNED BY "public"."material_check_record"."id";
SELECT setval('"public"."material_check_record_id_seq"', 52, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_id_seq"
OWNED BY "public"."material"."id";
SELECT setval('"public"."material_id_seq"', 920408, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_inbound_detail_id_seq"
OWNED BY "public"."material_inbound_detail"."id";
SELECT setval('"public"."material_inbound_detail_id_seq"', 69, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_inbound_id_seq"
OWNED BY "public"."material_inbound"."id";
SELECT setval('"public"."material_inbound_id_seq"', 41, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."md_equipment_type_id_seq"
OWNED BY "public"."md_equipment_type"."id";
SELECT setval('"public"."md_equipment_type_id_seq"', 25, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."md_operation_id_seq"
OWNED BY "public"."md_operation"."id";
SELECT setval('"public"."md_operation_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."md_unit_id_seq"
OWNED BY "public"."md_unit"."id";
SELECT setval('"public"."md_unit_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."mold_amount_id_seq"
OWNED BY "public"."mold_amount"."id";
SELECT setval('"public"."mold_amount_id_seq"', 8, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."mold_id_seq"
OWNED BY "public"."mold"."id";
SELECT setval('"public"."mold_id_seq"', 921026, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operation_id_seq"
OWNED BY "public"."operation"."id";
SELECT setval('"public"."operation_id_seq"', 920507, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operation_price_rule_id_seq"
OWNED BY "public"."operation_price_rule"."id";
SELECT setval('"public"."operation_price_rule_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."outsource_order_id_seq"
OWNED BY "public"."outsource_order"."id";
SELECT setval('"public"."outsource_order_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."outsource_package_order_id_seq"
OWNED BY "public"."outsource_package_order"."id";
SELECT setval('"public"."outsource_package_order_id_seq"', 66, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."outsource_tracking_id_seq"
OWNED BY "public"."outsource_tracking"."id";
SELECT setval('"public"."outsource_tracking_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."part_check_detail_id_seq"
OWNED BY "public"."part_check_detail"."id";
SELECT setval('"public"."part_check_detail_id_seq"', 49, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."part_check_record_id_seq"
OWNED BY "public"."part_check_record"."id";
SELECT setval('"public"."part_check_record_id_seq"', 37, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."part_id_seq"
OWNED BY "public"."part"."id";
SELECT setval('"public"."part_id_seq"', 921137, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."partner_id_seq"
OWNED BY "public"."partner"."id";
SELECT setval('"public"."partner_id_seq"', 920203, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."payment_record_id_seq"
OWNED BY "public"."payment_record"."id";
SELECT setval('"public"."payment_record_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."procedure_work_report_id_seq"
OWNED BY "public"."procedure_work_report"."id";
SELECT setval('"public"."procedure_work_report_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."process_id_seq"
OWNED BY "public"."process"."id";
SELECT setval('"public"."process_id_seq"', 920612, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."process_operation_id_seq"
OWNED BY "public"."process_operation"."id";
SELECT setval('"public"."process_operation_id_seq"', 920718, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."production_exception_id_seq"
OWNED BY "public"."production_exception"."id";
SELECT setval('"public"."production_exception_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."production_schedule_detail_id_seq"
OWNED BY "public"."production_schedule_detail"."id";
SELECT setval('"public"."production_schedule_detail_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."production_schedule_id_seq"
OWNED BY "public"."production_schedule"."id";
SELECT setval('"public"."production_schedule_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."project_id_seq"
OWNED BY "public"."project"."id";
SELECT setval('"public"."project_id_seq"', 920907, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."project_node_id_seq"
OWNED BY "public"."project_node"."id";
SELECT setval('"public"."project_node_id_seq"', 920916, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_order_detail_id_seq"
OWNED BY "public"."purchase_order_detail"."id";
SELECT setval('"public"."purchase_order_detail_id_seq"', 32, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_order_id_seq"
OWNED BY "public"."purchase_order"."id";
SELECT setval('"public"."purchase_order_id_seq"', 13, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_request_detail_id_seq"
OWNED BY "public"."purchase_request_detail"."id";
SELECT setval('"public"."purchase_request_detail_id_seq"', 50, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_request_id_seq"
OWNED BY "public"."purchase_request"."id";
SELECT setval('"public"."purchase_request_id_seq"', 87, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."quality_agreement_id_seq"
OWNED BY "public"."quality_agreement"."id";
SELECT setval('"public"."quality_agreement_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_acceptance_id_seq"
OWNED BY "public"."repair_order_acceptance"."id";
SELECT setval('"public"."repair_order_acceptance_id_seq"', 4, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_acceptance_id_seq1"
OWNED BY "public"."repair_order_acceptance"."id";
SELECT setval('"public"."repair_order_acceptance_id_seq1"', 5, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_acceptance_id_seq2"
OWNED BY "public"."repair_order_acceptance"."id";
SELECT setval('"public"."repair_order_acceptance_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_acceptance_id_seq3"
OWNED BY "public"."repair_order_acceptance"."id";
SELECT setval('"public"."repair_order_acceptance_id_seq3"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_acceptance_id_seq4"
OWNED BY "public"."repair_order_acceptance"."id";
SELECT setval('"public"."repair_order_acceptance_id_seq4"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_acceptance_id_seq5"
OWNED BY "public"."repair_order_acceptance"."id";
SELECT setval('"public"."repair_order_acceptance_id_seq5"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_acceptance_id_seq6"
OWNED BY "public"."repair_order_acceptance"."id";
SELECT setval('"public"."repair_order_acceptance_id_seq6"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq"', 52, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq1"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq1"', 114, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq2"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq3"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq3"', 9, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq4"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq4"', 13, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq5"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq5"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq6"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq6"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_id_seq"
OWNED BY "public"."repair_order"."id";
SELECT setval('"public"."repair_order_id_seq"', 42, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq1"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq2"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq3"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq3"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq4"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq4"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq5"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq5"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq6"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq6"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq1"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq1"', 9, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq2"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq3"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq3"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq4"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq4"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq5"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq5"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq6"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq6"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq"', 8, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq1"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq1"', 13, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq2"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq3"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq3"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq4"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq4"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq5"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq5"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq6"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq6"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."resourceskill_id_seq"
OWNED BY "public"."resourceskill"."id";
SELECT setval('"public"."resourceskill_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_config_config_id_seq"
OWNED BY "public"."sys_config"."config_id";
SELECT setval('"public"."sys_config_config_id_seq"', 8, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_dept_dept_id_seq"
OWNED BY "public"."sys_dept"."dept_id";
SELECT setval('"public"."sys_dept_dept_id_seq"', 920007, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_dict_data_dict_code_seq"
OWNED BY "public"."sys_dict_data"."dict_code";
SELECT setval('"public"."sys_dict_data_dict_code_seq"', 69, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_dict_type_dict_id_seq"
OWNED BY "public"."sys_dict_type"."dict_id";
SELECT setval('"public"."sys_dict_type_dict_id_seq"', 12, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_job_job_id_seq"
OWNED BY "public"."sys_job"."job_id";
SELECT setval('"public"."sys_job_job_id_seq"', 3, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_job_log_job_log_id_seq"
OWNED BY "public"."sys_job_log"."job_log_id";
SELECT setval('"public"."sys_job_log_job_log_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_logininfor_info_id_seq"
OWNED BY "public"."sys_logininfor"."info_id";
SELECT setval('"public"."sys_logininfor_info_id_seq"', 286, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_menu_menu_id_seq"
OWNED BY "public"."sys_menu"."menu_id";
SELECT setval('"public"."sys_menu_menu_id_seq"', 6114, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_message_read_id_seq"
OWNED BY "public"."sys_message_read"."id";
SELECT setval('"public"."sys_message_read_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_mold_id_seq"
OWNED BY "public"."sys_mold"."id";
SELECT setval('"public"."sys_mold_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_notice_notice_id_seq"
OWNED BY "public"."sys_notice"."notice_id";
SELECT setval('"public"."sys_notice_notice_id_seq"', 77, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_notice_read_id_seq"
OWNED BY "public"."sys_notice_read"."id";
SELECT setval('"public"."sys_notice_read_id_seq"', 62, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_oper_log_oper_id_seq"
OWNED BY "public"."sys_oper_log"."oper_id";
SELECT setval('"public"."sys_oper_log_oper_id_seq"', 1407, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_post_post_id_seq"
OWNED BY "public"."sys_post"."post_id";
SELECT setval('"public"."sys_post_post_id_seq"', 4, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_role_role_id_seq"
OWNED BY "public"."sys_role"."role_id";
SELECT setval('"public"."sys_role_role_id_seq"', 7, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_user_user_id_seq"
OWNED BY "public"."sys_user"."user_id";
SELECT setval('"public"."sys_user_user_id_seq"', 920107, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."trial_mold_id_seq"
OWNED BY "public"."trial_mold"."id";
SELECT setval('"public"."trial_mold_id_seq"', 4, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."warehouse_id_seq"
OWNED BY "public"."warehouse"."id";
SELECT setval('"public"."warehouse_id_seq"', 920301, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."wf_approval_record_id_seq"
OWNED BY "public"."wf_approval_record"."id";
SELECT setval('"public"."wf_approval_record_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."wf_node_definition_id_seq"
OWNED BY "public"."wf_node_definition"."id";
SELECT setval('"public"."wf_node_definition_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."wf_process_definition_id_seq"
OWNED BY "public"."wf_process_definition"."id";
SELECT setval('"public"."wf_process_definition_id_seq"', 3, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."wf_process_instance_id_seq"
OWNED BY "public"."wf_process_instance"."id";
SELECT setval('"public"."wf_process_instance_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."wf_todo_task_id_seq"
OWNED BY "public"."wf_todo_task"."id";
SELECT setval('"public"."wf_todo_task_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."work_order_id_seq"
OWNED BY "public"."work_order"."id";
SELECT setval('"public"."work_order_id_seq"', 42, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."work_report_id_seq"
OWNED BY "public"."work_report"."id";
SELECT setval('"public"."work_report_id_seq"', 19, true);

-- ----------------------------
-- Uniques structure for table ai_chat_config
-- ----------------------------
ALTER TABLE "public"."ai_chat_config" ADD CONSTRAINT "ai_chat_config_user_id_key" UNIQUE ("user_id");

-- ----------------------------
-- Primary Key structure for table ai_chat_config
-- ----------------------------
ALTER TABLE "public"."ai_chat_config" ADD CONSTRAINT "ai_chat_config_pkey" PRIMARY KEY ("chat_config_id");

-- ----------------------------
-- Indexes structure for table ai_chat_message
-- ----------------------------
CREATE INDEX "idx_ai_chat_message_session_id" ON "public"."ai_chat_message" USING btree (
  "session_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_ai_chat_message_session_run_id" ON "public"."ai_chat_message" USING btree (
  "session_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "run_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_ai_chat_message_user_id" ON "public"."ai_chat_message" USING btree (
  "user_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table ai_chat_message
-- ----------------------------
ALTER TABLE "public"."ai_chat_message" ADD CONSTRAINT "ai_chat_message_message_id_key" UNIQUE ("message_id");

-- ----------------------------
-- Primary Key structure for table ai_chat_message
-- ----------------------------
ALTER TABLE "public"."ai_chat_message" ADD CONSTRAINT "ai_chat_message_pkey" PRIMARY KEY ("message_pk");

-- ----------------------------
-- Indexes structure for table ai_chat_session
-- ----------------------------
CREATE INDEX "idx_ai_chat_session_user_id" ON "public"."ai_chat_session" USING btree (
  "user_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "ix_ai_chat_session_user_id" ON "public"."ai_chat_session" USING btree (
  "user_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table ai_chat_session
-- ----------------------------
ALTER TABLE "public"."ai_chat_session" ADD CONSTRAINT "ai_chat_session_pkey" PRIMARY KEY ("session_id");

-- ----------------------------
-- Uniques structure for table ai_models
-- ----------------------------
ALTER TABLE "public"."ai_models" ADD CONSTRAINT "ai_models_model_code_key" UNIQUE ("model_code");

-- ----------------------------
-- Primary Key structure for table ai_models
-- ----------------------------
ALTER TABLE "public"."ai_models" ADD CONSTRAINT "ai_models_pkey" PRIMARY KEY ("model_id");

-- ----------------------------
-- Uniques structure for table ai_skills
-- ----------------------------
ALTER TABLE "public"."ai_skills" ADD CONSTRAINT "ai_skills_skill_code_key" UNIQUE ("skill_code");

-- ----------------------------
-- Primary Key structure for table ai_skills
-- ----------------------------
ALTER TABLE "public"."ai_skills" ADD CONSTRAINT "ai_skills_pkey" PRIMARY KEY ("skill_id");

-- ----------------------------
-- Indexes structure for table apscheduler_jobs
-- ----------------------------
CREATE INDEX "ix_apscheduler_jobs_next_run_time" ON "public"."apscheduler_jobs" USING btree (
  "next_run_time" "pg_catalog"."float8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table apscheduler_jobs
-- ----------------------------
ALTER TABLE "public"."apscheduler_jobs" ADD CONSTRAINT "apscheduler_jobs_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table assembly
-- ----------------------------
ALTER TABLE "public"."assembly" ADD CONSTRAINT "assembly_assembly_no_key" UNIQUE ("assembly_no");

-- ----------------------------
-- Primary Key structure for table assembly
-- ----------------------------
ALTER TABLE "public"."assembly" ADD CONSTRAINT "assembly_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table auxiliary_resource
-- ----------------------------
ALTER TABLE "public"."auxiliary_resource" ADD CONSTRAINT "auxiliary_resource_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table bom
-- ----------------------------
ALTER TABLE "public"."bom" ADD CONSTRAINT "bom_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table contract
-- ----------------------------
ALTER TABLE "public"."contract" ADD CONSTRAINT "contract_contract_no_key" UNIQUE ("contract_no");

-- ----------------------------
-- Primary Key structure for table contract
-- ----------------------------
ALTER TABLE "public"."contract" ADD CONSTRAINT "contract_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table contract_change
-- ----------------------------
ALTER TABLE "public"."contract_change" ADD CONSTRAINT "contract_change_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table contract_payment_plan
-- ----------------------------
ALTER TABLE "public"."contract_payment_plan" ADD CONSTRAINT "contract_payment_plan_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table delay_agreement
-- ----------------------------
CREATE UNIQUE INDEX "idx_delay_agreement_no" ON "public"."delay_agreement" USING btree (
  "agreement_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table delay_agreement
-- ----------------------------
ALTER TABLE "public"."delay_agreement" ADD CONSTRAINT "delay_agreement_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table delivery
-- ----------------------------
CREATE INDEX "idx_delivery_mold_id" ON "public"."delivery" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_delivery_no" ON "public"."delivery" USING btree (
  "delivery_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_delivery_status" ON "public"."delivery" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table delivery
-- ----------------------------
ALTER TABLE "public"."delivery" ADD CONSTRAINT "delivery_delivery_no_key" UNIQUE ("delivery_no");

-- ----------------------------
-- Primary Key structure for table delivery
-- ----------------------------
ALTER TABLE "public"."delivery" ADD CONSTRAINT "delivery_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table delivery_change
-- ----------------------------
ALTER TABLE "public"."delivery_change" ADD CONSTRAINT "delivery_change_change_no_key" UNIQUE ("change_no");

-- ----------------------------
-- Primary Key structure for table delivery_change
-- ----------------------------
ALTER TABLE "public"."delivery_change" ADD CONSTRAINT "delivery_change_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table design_change
-- ----------------------------
ALTER TABLE "public"."design_change" ADD CONSTRAINT "design_change_change_no_key" UNIQUE ("change_no");

-- ----------------------------
-- Primary Key structure for table design_change
-- ----------------------------
ALTER TABLE "public"."design_change" ADD CONSTRAINT "design_change_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table design_change_cost
-- ----------------------------
ALTER TABLE "public"."design_change_cost" ADD CONSTRAINT "design_change_cost_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table design_change_detail
-- ----------------------------
ALTER TABLE "public"."design_change_detail" ADD CONSTRAINT "design_change_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table design_change_execution
-- ----------------------------
ALTER TABLE "public"."design_change_execution" ADD CONSTRAINT "design_change_execution_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table design_change_item
-- ----------------------------
CREATE INDEX "idx_design_change_item_change_id" ON "public"."design_change_item" USING btree (
  "change_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_design_change_item_status" ON "public"."design_change_item" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table design_change_item
-- ----------------------------
ALTER TABLE "public"."design_change_item" ADD CONSTRAINT "design_change_item_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table equipment
-- ----------------------------
ALTER TABLE "public"."equipment" ADD CONSTRAINT "equipment_equipment_code_key" UNIQUE ("equipment_code");

-- ----------------------------
-- Primary Key structure for table equipment
-- ----------------------------
ALTER TABLE "public"."equipment" ADD CONSTRAINT "equipment_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table equipment_operation
-- ----------------------------
ALTER TABLE "public"."equipment_operation" ADD CONSTRAINT "equipment_operation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table equipment_time_window
-- ----------------------------
ALTER TABLE "public"."equipment_time_window" ADD CONSTRAINT "equipment_time_window_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table equipment_unavailable
-- ----------------------------
ALTER TABLE "public"."equipment_unavailable" ADD CONSTRAINT "equipment_unavailable_pkey" PRIMARY KEY ("unavailable_id");

-- ----------------------------
-- Primary Key structure for table gen_table
-- ----------------------------
ALTER TABLE "public"."gen_table" ADD CONSTRAINT "gen_table_pkey" PRIMARY KEY ("table_id");

-- ----------------------------
-- Primary Key structure for table gen_table_column
-- ----------------------------
ALTER TABLE "public"."gen_table_column" ADD CONSTRAINT "gen_table_column_pkey" PRIMARY KEY ("column_id");

-- ----------------------------
-- Indexes structure for table inbound_allocation
-- ----------------------------
CREATE INDEX "idx_inbound_allocation_bom_id" ON "public"."inbound_allocation" USING btree (
  "bom_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_inbound_allocation_inbound_id" ON "public"."inbound_allocation" USING btree (
  "inbound_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_inbound_allocation_material_id" ON "public"."inbound_allocation" USING btree (
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_inbound_allocation_mold_id" ON "public"."inbound_allocation" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_inbound_allocation_status" ON "public"."inbound_allocation" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table inbound_allocation
-- ----------------------------
ALTER TABLE "public"."inbound_allocation" ADD CONSTRAINT "inbound_allocation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table material
-- ----------------------------
ALTER TABLE "public"."material" ADD CONSTRAINT "material_material_no_key" UNIQUE ("material_no");

-- ----------------------------
-- Primary Key structure for table material
-- ----------------------------
ALTER TABLE "public"."material" ADD CONSTRAINT "material_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table material_batch
-- ----------------------------
CREATE INDEX "idx_material_batch_material_id" ON "public"."material_batch" USING btree (
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_material_batch_status" ON "public"."material_batch" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table material_batch
-- ----------------------------
ALTER TABLE "public"."material_batch" ADD CONSTRAINT "uk_material_batch_no" UNIQUE ("batch_no");

-- ----------------------------
-- Primary Key structure for table material_batch
-- ----------------------------
ALTER TABLE "public"."material_batch" ADD CONSTRAINT "material_batch_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table material_check_detail
-- ----------------------------
CREATE INDEX "idx_material_check_detail_is_complete" ON "public"."material_check_detail" USING btree (
  "is_complete" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_material_check_detail_material_id" ON "public"."material_check_detail" USING btree (
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_material_check_detail_record_id" ON "public"."material_check_detail" USING btree (
  "record_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table material_check_detail
-- ----------------------------
ALTER TABLE "public"."material_check_detail" ADD CONSTRAINT "material_check_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table material_check_record
-- ----------------------------
CREATE INDEX "idx_material_check_record_mold_id" ON "public"."material_check_record" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_material_check_record_status" ON "public"."material_check_record" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table material_check_record
-- ----------------------------
ALTER TABLE "public"."material_check_record" ADD CONSTRAINT "uk_material_check_no" UNIQUE ("check_no");

-- ----------------------------
-- Primary Key structure for table material_check_record
-- ----------------------------
ALTER TABLE "public"."material_check_record" ADD CONSTRAINT "material_check_record_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table material_inbound
-- ----------------------------
CREATE INDEX "idx_material_inbound_status" ON "public"."material_inbound" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table material_inbound
-- ----------------------------
ALTER TABLE "public"."material_inbound" ADD CONSTRAINT "uk_material_inbound_no" UNIQUE ("inbound_no");

-- ----------------------------
-- Primary Key structure for table material_inbound
-- ----------------------------
ALTER TABLE "public"."material_inbound" ADD CONSTRAINT "material_inbound_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table material_inbound_detail
-- ----------------------------
CREATE INDEX "idx_material_inbound_detail_inbound_id" ON "public"."material_inbound_detail" USING btree (
  "inbound_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table material_inbound_detail
-- ----------------------------
ALTER TABLE "public"."material_inbound_detail" ADD CONSTRAINT "material_inbound_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table md_equipment_type
-- ----------------------------
CREATE INDEX "idx_equipment_type_category" ON "public"."md_equipment_type" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_equipment_type_no" ON "public"."md_equipment_type" USING btree (
  "type_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table md_equipment_type
-- ----------------------------
ALTER TABLE "public"."md_equipment_type" ADD CONSTRAINT "md_equipment_type_type_no_key" UNIQUE ("type_no");

-- ----------------------------
-- Primary Key structure for table md_equipment_type
-- ----------------------------
ALTER TABLE "public"."md_equipment_type" ADD CONSTRAINT "md_equipment_type_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table md_operation
-- ----------------------------
ALTER TABLE "public"."md_operation" ADD CONSTRAINT "md_operation_operation_no_key" UNIQUE ("operation_no");

-- ----------------------------
-- Primary Key structure for table md_operation
-- ----------------------------
ALTER TABLE "public"."md_operation" ADD CONSTRAINT "md_operation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table md_unit
-- ----------------------------
CREATE INDEX "idx_unit_code" ON "public"."md_unit" USING btree (
  "unit_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_unit_status" ON "public"."md_unit" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_unit_type" ON "public"."md_unit" USING btree (
  "unit_type" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table md_unit
-- ----------------------------
ALTER TABLE "public"."md_unit" ADD CONSTRAINT "md_unit_unit_code_key" UNIQUE ("unit_code");

-- ----------------------------
-- Primary Key structure for table md_unit
-- ----------------------------
ALTER TABLE "public"."md_unit" ADD CONSTRAINT "md_unit_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table mold
-- ----------------------------
ALTER TABLE "public"."mold" ADD CONSTRAINT "mold_mold_no_key" UNIQUE ("mold_no");

-- ----------------------------
-- Primary Key structure for table mold
-- ----------------------------
ALTER TABLE "public"."mold" ADD CONSTRAINT "mold_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table mold_amount
-- ----------------------------
ALTER TABLE "public"."mold_amount" ADD CONSTRAINT "mold_amount_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table operation
-- ----------------------------
ALTER TABLE "public"."operation" ADD CONSTRAINT "operation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table operation_price_rule
-- ----------------------------
ALTER TABLE "public"."operation_price_rule" ADD CONSTRAINT "operation_price_rule_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table outsource_order
-- ----------------------------
CREATE INDEX "idx_outsource_order_mold" ON "public"."outsource_order" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_outsource_order_no" ON "public"."outsource_order" USING btree (
  "order_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_outsource_order_project" ON "public"."outsource_order" USING btree (
  "project_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_outsource_order_status" ON "public"."outsource_order" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_outsource_order_supplier" ON "public"."outsource_order" USING btree (
  "supplier_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_order_no_key" UNIQUE ("order_no");

-- ----------------------------
-- Primary Key structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table outsource_package_order
-- ----------------------------
CREATE UNIQUE INDEX "idx_outsource_package_order_no" ON "public"."outsource_package_order" USING btree (
  "package_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_outsource_package_order_project" ON "public"."outsource_package_order" USING btree (
  "project_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table outsource_package_order
-- ----------------------------
ALTER TABLE "public"."outsource_package_order" ADD CONSTRAINT "outsource_package_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table outsource_tracking
-- ----------------------------
CREATE INDEX "idx_outsource_tracking_order" ON "public"."outsource_tracking" USING btree (
  "outsource_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table outsource_tracking
-- ----------------------------
ALTER TABLE "public"."outsource_tracking" ADD CONSTRAINT "outsource_tracking_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table part
-- ----------------------------
ALTER TABLE "public"."part" ADD CONSTRAINT "part_part_no_key" UNIQUE ("part_no");

-- ----------------------------
-- Primary Key structure for table part
-- ----------------------------
ALTER TABLE "public"."part" ADD CONSTRAINT "part_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table part_check_detail
-- ----------------------------
CREATE INDEX "idx_part_check_detail_is_complete" ON "public"."part_check_detail" USING btree (
  "is_complete" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_part_check_detail_part_id" ON "public"."part_check_detail" USING btree (
  "part_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_part_check_detail_record_id" ON "public"."part_check_detail" USING btree (
  "record_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table part_check_detail
-- ----------------------------
ALTER TABLE "public"."part_check_detail" ADD CONSTRAINT "part_check_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table part_check_record
-- ----------------------------
CREATE INDEX "idx_part_check_record_mold_id" ON "public"."part_check_record" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_part_check_record_no" ON "public"."part_check_record" USING btree (
  "check_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_part_check_record_status" ON "public"."part_check_record" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table part_check_record
-- ----------------------------
ALTER TABLE "public"."part_check_record" ADD CONSTRAINT "part_check_record_check_no_key" UNIQUE ("check_no");

-- ----------------------------
-- Primary Key structure for table part_check_record
-- ----------------------------
ALTER TABLE "public"."part_check_record" ADD CONSTRAINT "part_check_record_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table partner
-- ----------------------------
ALTER TABLE "public"."partner" ADD CONSTRAINT "partner_partner_code_key" UNIQUE ("partner_code");

-- ----------------------------
-- Primary Key structure for table partner
-- ----------------------------
ALTER TABLE "public"."partner" ADD CONSTRAINT "partner_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table payment_record
-- ----------------------------
ALTER TABLE "public"."payment_record" ADD CONSTRAINT "payment_record_payment_no_key" UNIQUE ("payment_no");

-- ----------------------------
-- Primary Key structure for table payment_record
-- ----------------------------
ALTER TABLE "public"."payment_record" ADD CONSTRAINT "payment_record_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table procedure_work_report
-- ----------------------------
ALTER TABLE "public"."procedure_work_report" ADD CONSTRAINT "procedure_work_report_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table process
-- ----------------------------
ALTER TABLE "public"."process" ADD CONSTRAINT "process_process_no_key" UNIQUE ("process_no");

-- ----------------------------
-- Primary Key structure for table process
-- ----------------------------
ALTER TABLE "public"."process" ADD CONSTRAINT "process_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table process_operation
-- ----------------------------
ALTER TABLE "public"."process_operation" ADD CONSTRAINT "process_operation_process_id_operation_id_key" UNIQUE ("process_id", "operation_id");

-- ----------------------------
-- Primary Key structure for table process_operation
-- ----------------------------
ALTER TABLE "public"."process_operation" ADD CONSTRAINT "process_operation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table production_exception
-- ----------------------------
ALTER TABLE "public"."production_exception" ADD CONSTRAINT "production_exception_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table production_schedule
-- ----------------------------
CREATE INDEX "idx_production_schedule_date" ON "public"."production_schedule" USING btree (
  "schedule_date" "pg_catalog"."date_ops" ASC NULLS LAST
);
CREATE INDEX "idx_production_schedule_no" ON "public"."production_schedule" USING btree (
  "schedule_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_production_schedule_status" ON "public"."production_schedule" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table production_schedule
-- ----------------------------
ALTER TABLE "public"."production_schedule" ADD CONSTRAINT "production_schedule_schedule_no_key" UNIQUE ("schedule_no");

-- ----------------------------
-- Primary Key structure for table production_schedule
-- ----------------------------
ALTER TABLE "public"."production_schedule" ADD CONSTRAINT "production_schedule_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table production_schedule_detail
-- ----------------------------
CREATE INDEX "idx_production_schedule_detail_equipment_id" ON "public"."production_schedule_detail" USING btree (
  "equipment_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_production_schedule_detail_mold_id" ON "public"."production_schedule_detail" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_production_schedule_detail_schedule_id" ON "public"."production_schedule_detail" USING btree (
  "schedule_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_production_schedule_detail_status" ON "public"."production_schedule_detail" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table production_schedule_detail
-- ----------------------------
ALTER TABLE "public"."production_schedule_detail" ADD CONSTRAINT "production_schedule_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table project
-- ----------------------------
ALTER TABLE "public"."project" ADD CONSTRAINT "project_project_no_key" UNIQUE ("project_no");

-- ----------------------------
-- Primary Key structure for table project
-- ----------------------------
ALTER TABLE "public"."project" ADD CONSTRAINT "project_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table project_node
-- ----------------------------
CREATE INDEX "idx_project_node_assignee" ON "public"."project_node" USING btree (
  "assignee_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_project_node_project_id" ON "public"."project_node" USING btree (
  "project_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_project_node_status" ON "public"."project_node" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table project_node
-- ----------------------------
ALTER TABLE "public"."project_node" ADD CONSTRAINT "project_node_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_order
-- ----------------------------
CREATE INDEX "idx_purchase_order_status" ON "public"."purchase_order" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table purchase_order
-- ----------------------------
ALTER TABLE "public"."purchase_order" ADD CONSTRAINT "uk_purchase_order_no" UNIQUE ("order_no");

-- ----------------------------
-- Primary Key structure for table purchase_order
-- ----------------------------
ALTER TABLE "public"."purchase_order" ADD CONSTRAINT "purchase_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_order_detail
-- ----------------------------
CREATE INDEX "idx_purchase_order_detail_order_id" ON "public"."purchase_order_detail" USING btree (
  "order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table purchase_order_detail
-- ----------------------------
ALTER TABLE "public"."purchase_order_detail" ADD CONSTRAINT "purchase_order_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_request
-- ----------------------------
CREATE INDEX "idx_purchase_request_status" ON "public"."purchase_request" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table purchase_request
-- ----------------------------
ALTER TABLE "public"."purchase_request" ADD CONSTRAINT "uk_purchase_request_no" UNIQUE ("request_no");

-- ----------------------------
-- Primary Key structure for table purchase_request
-- ----------------------------
ALTER TABLE "public"."purchase_request" ADD CONSTRAINT "purchase_request_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_request_detail
-- ----------------------------
CREATE INDEX "idx_purchase_request_detail_request_id" ON "public"."purchase_request_detail" USING btree (
  "request_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table purchase_request_detail
-- ----------------------------
ALTER TABLE "public"."purchase_request_detail" ADD CONSTRAINT "purchase_request_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table quality_agreement
-- ----------------------------
CREATE UNIQUE INDEX "idx_quality_agreement_no" ON "public"."quality_agreement" USING btree (
  "agreement_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table quality_agreement
-- ----------------------------
ALTER TABLE "public"."quality_agreement" ADD CONSTRAINT "quality_agreement_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table repair_order
-- ----------------------------
ALTER TABLE "public"."repair_order" ADD CONSTRAINT "repair_order_repair_no_key" UNIQUE ("repair_no");

-- ----------------------------
-- Primary Key structure for table repair_order
-- ----------------------------
ALTER TABLE "public"."repair_order" ADD CONSTRAINT "repair_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_acceptance
-- ----------------------------
CREATE INDEX "idx_repair_order_acceptance_order_id" ON "public"."repair_order_acceptance" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_acceptance
-- ----------------------------
ALTER TABLE "public"."repair_order_acceptance" ADD CONSTRAINT "repair_order_acceptance_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_action_log
-- ----------------------------
CREATE INDEX "idx_repair_order_action_log_order_id" ON "public"."repair_order_action_log" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_action_log
-- ----------------------------
ALTER TABLE "public"."repair_order_action_log" ADD CONSTRAINT "repair_order_action_log_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_plan
-- ----------------------------
CREATE INDEX "idx_repair_order_plan_order_id" ON "public"."repair_order_plan" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_plan
-- ----------------------------
ALTER TABLE "public"."repair_order_plan" ADD CONSTRAINT "repair_order_plan_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_progress
-- ----------------------------
CREATE INDEX "idx_repair_order_progress_order_id" ON "public"."repair_order_progress" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_progress
-- ----------------------------
ALTER TABLE "public"."repair_order_progress" ADD CONSTRAINT "repair_order_progress_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_review
-- ----------------------------
CREATE INDEX "idx_repair_order_review_order_id" ON "public"."repair_order_review" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_review
-- ----------------------------
ALTER TABLE "public"."repair_order_review" ADD CONSTRAINT "repair_order_review_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table resource
-- ----------------------------
ALTER TABLE "public"."resource" ADD CONSTRAINT "resource_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Primary Key structure for table resourceskill
-- ----------------------------
ALTER TABLE "public"."resourceskill" ADD CONSTRAINT "resourceskill_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table skill
-- ----------------------------
ALTER TABLE "public"."skill" ADD CONSTRAINT "skill_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Primary Key structure for table sys_config
-- ----------------------------
ALTER TABLE "public"."sys_config" ADD CONSTRAINT "sys_config_pkey" PRIMARY KEY ("config_id");

-- ----------------------------
-- Primary Key structure for table sys_dept
-- ----------------------------
ALTER TABLE "public"."sys_dept" ADD CONSTRAINT "sys_dept_pkey" PRIMARY KEY ("dept_id");

-- ----------------------------
-- Primary Key structure for table sys_dict_data
-- ----------------------------
ALTER TABLE "public"."sys_dict_data" ADD CONSTRAINT "sys_dict_data_pkey" PRIMARY KEY ("dict_code");

-- ----------------------------
-- Uniques structure for table sys_dict_type
-- ----------------------------
ALTER TABLE "public"."sys_dict_type" ADD CONSTRAINT "sys_dict_type_dict_type_key" UNIQUE ("dict_type");

-- ----------------------------
-- Primary Key structure for table sys_dict_type
-- ----------------------------
ALTER TABLE "public"."sys_dict_type" ADD CONSTRAINT "sys_dict_type_pkey" PRIMARY KEY ("dict_id");

-- ----------------------------
-- Primary Key structure for table sys_job
-- ----------------------------
ALTER TABLE "public"."sys_job" ADD CONSTRAINT "sys_job_pkey" PRIMARY KEY ("job_id", "job_name", "job_group");

-- ----------------------------
-- Primary Key structure for table sys_job_log
-- ----------------------------
ALTER TABLE "public"."sys_job_log" ADD CONSTRAINT "sys_job_log_pkey" PRIMARY KEY ("job_log_id");

-- ----------------------------
-- Indexes structure for table sys_logininfor
-- ----------------------------
CREATE INDEX "idx_sys_logininfor_lt" ON "public"."sys_logininfor" USING btree (
  "login_time" "pg_catalog"."timestamp_ops" ASC NULLS LAST
);
CREATE INDEX "idx_sys_logininfor_s" ON "public"."sys_logininfor" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."bpchar_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table sys_logininfor
-- ----------------------------
ALTER TABLE "public"."sys_logininfor" ADD CONSTRAINT "sys_logininfor_pkey" PRIMARY KEY ("info_id");

-- ----------------------------
-- Primary Key structure for table sys_menu
-- ----------------------------
ALTER TABLE "public"."sys_menu" ADD CONSTRAINT "sys_menu_pkey" PRIMARY KEY ("menu_id");

-- ----------------------------
-- Uniques structure for table sys_message_read
-- ----------------------------
ALTER TABLE "public"."sys_message_read" ADD CONSTRAINT "uk_sys_message_read_source_message_user" UNIQUE ("message_source", "message_id", "user_id");

-- ----------------------------
-- Primary Key structure for table sys_message_read
-- ----------------------------
ALTER TABLE "public"."sys_message_read" ADD CONSTRAINT "sys_message_read_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table sys_mold
-- ----------------------------
ALTER TABLE "public"."sys_mold" ADD CONSTRAINT "sys_mold_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table sys_notice
-- ----------------------------
ALTER TABLE "public"."sys_notice" ADD CONSTRAINT "sys_notice_pkey" PRIMARY KEY ("notice_id");

-- ----------------------------
-- Uniques structure for table sys_notice_read
-- ----------------------------
ALTER TABLE "public"."sys_notice_read" ADD CONSTRAINT "uk_sys_notice_read_notice_user" UNIQUE ("notice_id", "user_id");

-- ----------------------------
-- Primary Key structure for table sys_notice_read
-- ----------------------------
ALTER TABLE "public"."sys_notice_read" ADD CONSTRAINT "sys_notice_read_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table sys_oper_log
-- ----------------------------
CREATE INDEX "idx_sys_oper_log_bt" ON "public"."sys_oper_log" USING btree (
  "business_type" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "idx_sys_oper_log_ot" ON "public"."sys_oper_log" USING btree (
  "oper_time" "pg_catalog"."timestamp_ops" ASC NULLS LAST
);
CREATE INDEX "idx_sys_oper_log_s" ON "public"."sys_oper_log" USING btree (
  "status" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table sys_oper_log
-- ----------------------------
ALTER TABLE "public"."sys_oper_log" ADD CONSTRAINT "sys_oper_log_pkey" PRIMARY KEY ("oper_id");

-- ----------------------------
-- Primary Key structure for table sys_post
-- ----------------------------
ALTER TABLE "public"."sys_post" ADD CONSTRAINT "sys_post_pkey" PRIMARY KEY ("post_id");

-- ----------------------------
-- Primary Key structure for table sys_role
-- ----------------------------
ALTER TABLE "public"."sys_role" ADD CONSTRAINT "sys_role_pkey" PRIMARY KEY ("role_id");

-- ----------------------------
-- Primary Key structure for table sys_role_dept
-- ----------------------------
ALTER TABLE "public"."sys_role_dept" ADD CONSTRAINT "sys_role_dept_pkey" PRIMARY KEY ("role_id", "dept_id");

-- ----------------------------
-- Primary Key structure for table sys_role_menu
-- ----------------------------
ALTER TABLE "public"."sys_role_menu" ADD CONSTRAINT "sys_role_menu_pkey" PRIMARY KEY ("role_id", "menu_id");

-- ----------------------------
-- Primary Key structure for table sys_user
-- ----------------------------
ALTER TABLE "public"."sys_user" ADD CONSTRAINT "sys_user_pkey" PRIMARY KEY ("user_id");

-- ----------------------------
-- Primary Key structure for table sys_user_post
-- ----------------------------
ALTER TABLE "public"."sys_user_post" ADD CONSTRAINT "sys_user_post_pkey" PRIMARY KEY ("user_id", "post_id");

-- ----------------------------
-- Primary Key structure for table sys_user_role
-- ----------------------------
ALTER TABLE "public"."sys_user_role" ADD CONSTRAINT "sys_user_role_pkey" PRIMARY KEY ("user_id", "role_id");

-- ----------------------------
-- Indexes structure for table trial_mold
-- ----------------------------
CREATE INDEX "idx_trial_mold_mold_id" ON "public"."trial_mold" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_trial_mold_no" ON "public"."trial_mold" USING btree (
  "trial_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_trial_mold_status" ON "public"."trial_mold" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table trial_mold
-- ----------------------------
ALTER TABLE "public"."trial_mold" ADD CONSTRAINT "trial_mold_trial_no_key" UNIQUE ("trial_no");

-- ----------------------------
-- Primary Key structure for table trial_mold
-- ----------------------------
ALTER TABLE "public"."trial_mold" ADD CONSTRAINT "trial_mold_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table warehouse
-- ----------------------------
ALTER TABLE "public"."warehouse" ADD CONSTRAINT "warehouse_warehouse_no_key" UNIQUE ("warehouse_no");

-- ----------------------------
-- Primary Key structure for table warehouse
-- ----------------------------
ALTER TABLE "public"."warehouse" ADD CONSTRAINT "warehouse_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table wf_approval_record
-- ----------------------------
CREATE INDEX "idx_approval_approver" ON "public"."wf_approval_record" USING btree (
  "approver_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_approval_inst" ON "public"."wf_approval_record" USING btree (
  "instance_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table wf_approval_record
-- ----------------------------
ALTER TABLE "public"."wf_approval_record" ADD CONSTRAINT "wf_approval_record_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table wf_node_definition
-- ----------------------------
CREATE INDEX "idx_node_def_process" ON "public"."wf_node_definition" USING btree (
  "process_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table wf_node_definition
-- ----------------------------
ALTER TABLE "public"."wf_node_definition" ADD CONSTRAINT "wf_node_definition_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table wf_process_definition
-- ----------------------------
CREATE INDEX "idx_process_def_code" ON "public"."wf_process_definition" USING btree (
  "process_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_process_def_type" ON "public"."wf_process_definition" USING btree (
  "process_type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table wf_process_definition
-- ----------------------------
ALTER TABLE "public"."wf_process_definition" ADD CONSTRAINT "wf_process_definition_process_code_key" UNIQUE ("process_code");

-- ----------------------------
-- Primary Key structure for table wf_process_definition
-- ----------------------------
ALTER TABLE "public"."wf_process_definition" ADD CONSTRAINT "wf_process_definition_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table wf_process_instance
-- ----------------------------
CREATE INDEX "idx_process_inst_business" ON "public"."wf_process_instance" USING btree (
  "business_type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "business_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_process_inst_initiator" ON "public"."wf_process_instance" USING btree (
  "initiator_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_process_inst_status" ON "public"."wf_process_instance" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table wf_process_instance
-- ----------------------------
ALTER TABLE "public"."wf_process_instance" ADD CONSTRAINT "wf_process_instance_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table wf_todo_task
-- ----------------------------
CREATE INDEX "idx_todo_assignee" ON "public"."wf_todo_task" USING btree (
  "assignee_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_todo_status" ON "public"."wf_todo_task" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table wf_todo_task
-- ----------------------------
ALTER TABLE "public"."wf_todo_task" ADD CONSTRAINT "wf_todo_task_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table work_order
-- ----------------------------
CREATE INDEX "idx_work_order_abnormal_status" ON "public"."work_order" USING btree (
  "abnormal_status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_conflict_flag" ON "public"."work_order" USING btree (
  "conflict_flag" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_design_change_impact_flag" ON "public"."work_order" USING btree (
  "design_change_impact_flag" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_equipment_id" ON "public"."work_order" USING btree (
  "equipment_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_is_rework_order" ON "public"."work_order" USING btree (
  "is_rework_order" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_mold_id" ON "public"."work_order" USING btree (
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_operation_id" ON "public"."work_order" USING btree (
  "operation_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_parent_order_id" ON "public"."work_order" USING btree (
  "parent_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_parent_order_no" ON "public"."work_order" USING btree (
  "parent_order_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_part_id" ON "public"."work_order" USING btree (
  "part_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_part_status" ON "public"."work_order" USING btree (
  "part_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_process_id" ON "public"."work_order" USING btree (
  "process_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_repair_order_id" ON "public"."work_order" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_reschedule_processed_time" ON "public"."work_order" USING btree (
  "reschedule_processed_time" "pg_catalog"."timestamp_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_reschedule_request_status" ON "public"."work_order" USING btree (
  "reschedule_request_status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_schedule_batch_no" ON "public"."work_order" USING btree (
  "schedule_batch_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_schedule_status" ON "public"."work_order" USING btree (
  "schedule_status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_schedule_version" ON "public"."work_order" USING btree (
  "schedule_version" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_status" ON "public"."work_order" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_worker_id" ON "public"."work_order" USING btree (
  "worker_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Triggers structure for table work_order
-- ----------------------------
CREATE TRIGGER "trg_notify_work_order_generated" AFTER INSERT ON "public"."work_order"
FOR EACH ROW
EXECUTE PROCEDURE "public"."notify_work_order_generated"();

-- ----------------------------
-- Uniques structure for table work_order
-- ----------------------------
ALTER TABLE "public"."work_order" ADD CONSTRAINT "uk_work_order_no" UNIQUE ("order_no");

-- ----------------------------
-- Primary Key structure for table work_order
-- ----------------------------
ALTER TABLE "public"."work_order" ADD CONSTRAINT "work_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table work_report
-- ----------------------------
CREATE INDEX "idx_work_report_order_id" ON "public"."work_report" USING btree (
  "order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_report_worker_id" ON "public"."work_report" USING btree (
  "worker_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table work_report
-- ----------------------------
ALTER TABLE "public"."work_report" ADD CONSTRAINT "work_report_pkey" PRIMARY KEY ("id");
