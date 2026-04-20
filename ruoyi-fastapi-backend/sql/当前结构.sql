/*
 Navicat Premium Dump SQL

 Source Server         : localhost_5432
 Source Server Type    : PostgreSQL
 Source Server Version : 180003 (180003)
 Source Host           : 192.168.3.178:5432
 Source Catalog        : postgres
 Source Schema         : public

 Target Server Type    : PostgreSQL
 Target Server Version : 180003 (180003)
 File Encoding         : 65001

 Date: 20/04/2026 14:40:45
*/


-- ----------------------------
-- Type structure for dblink_pkey_results
-- ----------------------------
DROP TYPE IF EXISTS "public"."dblink_pkey_results";
CREATE TYPE "public"."dblink_pkey_results" AS (
  "position" int4,
  "colname" text COLLATE "pg_catalog"."default"
);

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
-- Sequence structure for auth_group_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_id_seq";
CREATE SEQUENCE "public"."auth_group_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_group_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_id_seq1";
CREATE SEQUENCE "public"."auth_group_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_group_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_id_seq2";
CREATE SEQUENCE "public"."auth_group_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_group_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_id_seq3";
CREATE SEQUENCE "public"."auth_group_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_group_permissions_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_permissions_id_seq";
CREATE SEQUENCE "public"."auth_group_permissions_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_group_permissions_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_permissions_id_seq1";
CREATE SEQUENCE "public"."auth_group_permissions_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_group_permissions_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_permissions_id_seq2";
CREATE SEQUENCE "public"."auth_group_permissions_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_group_permissions_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_group_permissions_id_seq3";
CREATE SEQUENCE "public"."auth_group_permissions_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_permission_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_permission_id_seq";
CREATE SEQUENCE "public"."auth_permission_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_permission_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_permission_id_seq1";
CREATE SEQUENCE "public"."auth_permission_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_permission_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_permission_id_seq2";
CREATE SEQUENCE "public"."auth_permission_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for auth_permission_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."auth_permission_id_seq3";
CREATE SEQUENCE "public"."auth_permission_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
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
-- Sequence structure for buffer_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."buffer_id_seq";
CREATE SEQUENCE "public"."buffer_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for buffer_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."buffer_id_seq1";
CREATE SEQUENCE "public"."buffer_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for calendarbucket_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."calendarbucket_id_seq";
CREATE SEQUENCE "public"."calendarbucket_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for calendarbucket_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."calendarbucket_id_seq1";
CREATE SEQUENCE "public"."calendarbucket_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_apikey_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_apikey_id_seq";
CREATE SEQUENCE "public"."common_apikey_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_apikey_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_apikey_id_seq1";
CREATE SEQUENCE "public"."common_apikey_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_attribute_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_attribute_id_seq";
CREATE SEQUENCE "public"."common_attribute_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_attribute_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_attribute_id_seq1";
CREATE SEQUENCE "public"."common_attribute_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_bucketdetail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_bucketdetail_id_seq";
CREATE SEQUENCE "public"."common_bucketdetail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_bucketdetail_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_bucketdetail_id_seq1";
CREATE SEQUENCE "public"."common_bucketdetail_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_comment_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_comment_id_seq";
CREATE SEQUENCE "public"."common_comment_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_comment_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_comment_id_seq1";
CREATE SEQUENCE "public"."common_comment_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_follower_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_follower_id_seq";
CREATE SEQUENCE "public"."common_follower_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_follower_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_follower_id_seq1";
CREATE SEQUENCE "public"."common_follower_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_notification_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_notification_id_seq";
CREATE SEQUENCE "public"."common_notification_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_notification_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_notification_id_seq1";
CREATE SEQUENCE "public"."common_notification_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_preference_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_preference_id_seq";
CREATE SEQUENCE "public"."common_preference_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_preference_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_preference_id_seq1";
CREATE SEQUENCE "public"."common_preference_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_systemmessage_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_systemmessage_id_seq";
CREATE SEQUENCE "public"."common_systemmessage_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_systemmessage_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_systemmessage_id_seq1";
CREATE SEQUENCE "public"."common_systemmessage_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_groups_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_groups_id_seq";
CREATE SEQUENCE "public"."common_user_groups_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_groups_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_groups_id_seq1";
CREATE SEQUENCE "public"."common_user_groups_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_id_seq";
CREATE SEQUENCE "public"."common_user_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_id_seq1";
CREATE SEQUENCE "public"."common_user_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_id_seq2";
CREATE SEQUENCE "public"."common_user_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_id_seq3";
CREATE SEQUENCE "public"."common_user_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_user_permissions_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_user_permissions_id_seq";
CREATE SEQUENCE "public"."common_user_user_permissions_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for common_user_user_permissions_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."common_user_user_permissions_id_seq1";
CREATE SEQUENCE "public"."common_user_user_permissions_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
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
-- Sequence structure for device_output_history_output_history_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."device_output_history_output_history_id_seq";
CREATE SEQUENCE "public"."device_output_history_output_history_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for device_runtime_raw_event_raw_event_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."device_runtime_raw_event_raw_event_id_seq";
CREATE SEQUENCE "public"."device_runtime_raw_event_raw_event_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for device_runtime_status_runtime_status_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."device_runtime_status_runtime_status_id_seq";
CREATE SEQUENCE "public"."device_runtime_status_runtime_status_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for device_runtime_status_runtime_status_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."device_runtime_status_runtime_status_id_seq1";
CREATE SEQUENCE "public"."device_runtime_status_runtime_status_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_admin_log_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_admin_log_id_seq";
CREATE SEQUENCE "public"."django_admin_log_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_admin_log_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_admin_log_id_seq1";
CREATE SEQUENCE "public"."django_admin_log_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_content_type_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_content_type_id_seq";
CREATE SEQUENCE "public"."django_content_type_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_content_type_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_content_type_id_seq1";
CREATE SEQUENCE "public"."django_content_type_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_migrations_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_migrations_id_seq";
CREATE SEQUENCE "public"."django_migrations_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_migrations_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_migrations_id_seq1";
CREATE SEQUENCE "public"."django_migrations_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_migrations_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_migrations_id_seq2";
CREATE SEQUENCE "public"."django_migrations_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for django_migrations_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."django_migrations_id_seq3";
CREATE SEQUENCE "public"."django_migrations_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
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
-- Sequence structure for execute_log_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."execute_log_id_seq";
CREATE SEQUENCE "public"."execute_log_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for execute_log_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."execute_log_id_seq1";
CREATE SEQUENCE "public"."execute_log_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for execute_log_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."execute_log_id_seq2";
CREATE SEQUENCE "public"."execute_log_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for execute_log_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."execute_log_id_seq3";
CREATE SEQUENCE "public"."execute_log_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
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
-- Sequence structure for itemdistribution_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."itemdistribution_id_seq";
CREATE SEQUENCE "public"."itemdistribution_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for itemdistribution_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."itemdistribution_id_seq1";
CREATE SEQUENCE "public"."itemdistribution_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for itemsupplier_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."itemsupplier_id_seq";
CREATE SEQUENCE "public"."itemsupplier_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for itemsupplier_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."itemsupplier_id_seq1";
CREATE SEQUENCE "public"."itemsupplier_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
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
-- Sequence structure for material_supplier_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."material_supplier_id_seq";
CREATE SEQUENCE "public"."material_supplier_id_seq" 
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
-- Sequence structure for operation_dependency_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operation_dependency_id_seq";
CREATE SEQUENCE "public"."operation_dependency_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operation_dependency_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operation_dependency_id_seq1";
CREATE SEQUENCE "public"."operation_dependency_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operation_dependency_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operation_dependency_id_seq2";
CREATE SEQUENCE "public"."operation_dependency_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operation_dependency_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operation_dependency_id_seq3";
CREATE SEQUENCE "public"."operation_dependency_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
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
-- Sequence structure for operationmaterial_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationmaterial_id_seq";
CREATE SEQUENCE "public"."operationmaterial_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operationmaterial_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationmaterial_id_seq1";
CREATE SEQUENCE "public"."operationmaterial_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operationplanmaterial_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationplanmaterial_id_seq";
CREATE SEQUENCE "public"."operationplanmaterial_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operationplanmaterial_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationplanmaterial_id_seq1";
CREATE SEQUENCE "public"."operationplanmaterial_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operationplanresource_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationplanresource_id_seq";
CREATE SEQUENCE "public"."operationplanresource_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
CYCLE ;

-- ----------------------------
-- Sequence structure for operationplanresource_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationplanresource_id_seq1";
CREATE SEQUENCE "public"."operationplanresource_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
CYCLE ;

-- ----------------------------
-- Sequence structure for operationresource_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationresource_id_seq";
CREATE SEQUENCE "public"."operationresource_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operationresource_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationresource_id_seq1";
CREATE SEQUENCE "public"."operationresource_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operationresource_id_seq2
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationresource_id_seq2";
CREATE SEQUENCE "public"."operationresource_id_seq2" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for operationresource_id_seq3
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."operationresource_id_seq3";
CREATE SEQUENCE "public"."operationresource_id_seq3" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for out_constraint_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."out_constraint_id_seq";
CREATE SEQUENCE "public"."out_constraint_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for out_constraint_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."out_constraint_id_seq1";
CREATE SEQUENCE "public"."out_constraint_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for out_problem_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."out_problem_id_seq";
CREATE SEQUENCE "public"."out_problem_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for out_problem_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."out_problem_id_seq1";
CREATE SEQUENCE "public"."out_problem_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for out_resourceplan_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."out_resourceplan_id_seq";
CREATE SEQUENCE "public"."out_resourceplan_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for out_resourceplan_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."out_resourceplan_id_seq1";
CREATE SEQUENCE "public"."out_resourceplan_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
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
-- Sequence structure for pan_jiang_pan_jiang_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."pan_jiang_pan_jiang_id_seq";
CREATE SEQUENCE "public"."pan_jiang_pan_jiang_id_seq" 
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
-- Sequence structure for part_nc_requirement_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."part_nc_requirement_id_seq";
CREATE SEQUENCE "public"."part_nc_requirement_id_seq" 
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
-- Sequence structure for process_operation_face_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."process_operation_face_id_seq";
CREATE SEQUENCE "public"."process_operation_face_id_seq" 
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
-- Sequence structure for production_exception_machine_fault_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."production_exception_machine_fault_id_seq";
CREATE SEQUENCE "public"."production_exception_machine_fault_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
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
-- Sequence structure for purchase_direct_delivery_confirm_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_direct_delivery_confirm_id_seq";
CREATE SEQUENCE "public"."purchase_direct_delivery_confirm_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for purchase_direct_delivery_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_direct_delivery_id_seq";
CREATE SEQUENCE "public"."purchase_direct_delivery_id_seq" 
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
-- Sequence structure for purchase_supplier_delivery_detail_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_supplier_delivery_detail_id_seq";
CREATE SEQUENCE "public"."purchase_supplier_delivery_detail_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for purchase_supplier_delivery_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."purchase_supplier_delivery_id_seq";
CREATE SEQUENCE "public"."purchase_supplier_delivery_id_seq" 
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
-- Sequence structure for schedule_trigger_event_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."schedule_trigger_event_id_seq";
CREATE SEQUENCE "public"."schedule_trigger_event_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for scheduling_constraint_constraint_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."scheduling_constraint_constraint_id_seq";
CREATE SEQUENCE "public"."scheduling_constraint_constraint_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for scheduling_event_event_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."scheduling_event_event_id_seq";
CREATE SEQUENCE "public"."scheduling_event_event_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for scheduling_event_event_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."scheduling_event_event_id_seq1";
CREATE SEQUENCE "public"."scheduling_event_event_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for setup_execution_execution_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."setup_execution_execution_id_seq";
CREATE SEQUENCE "public"."setup_execution_execution_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for setup_type_setup_type_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."setup_type_setup_type_id_seq";
CREATE SEQUENCE "public"."setup_type_setup_type_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for setuprule_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."setuprule_id_seq";
CREATE SEQUENCE "public"."setuprule_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for setuprule_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."setuprule_id_seq1";
CREATE SEQUENCE "public"."setuprule_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for suboperation_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."suboperation_id_seq";
CREATE SEQUENCE "public"."suboperation_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for suboperation_id_seq1
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."suboperation_id_seq1";
CREATE SEQUENCE "public"."suboperation_id_seq1" 
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for supplier_material_quote_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."supplier_material_quote_id_seq";
CREATE SEQUENCE "public"."supplier_material_quote_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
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
-- Sequence structure for tooling_adaptation_adaptation_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."tooling_adaptation_adaptation_id_seq";
CREATE SEQUENCE "public"."tooling_adaptation_adaptation_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for tooling_library_tool_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."tooling_library_tool_id_seq";
CREATE SEQUENCE "public"."tooling_library_tool_id_seq" 
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1;

-- ----------------------------
-- Sequence structure for tooling_temperature_temperature_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."tooling_temperature_temperature_id_seq";
CREATE SEQUENCE "public"."tooling_temperature_temperature_id_seq" 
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
-- Sequence structure for user_work_time_id_seq
-- ----------------------------
DROP SEQUENCE IF EXISTS "public"."user_work_time_id_seq";
CREATE SEQUENCE "public"."user_work_time_id_seq" 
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
  "create_time" timestamp(6),
  "update_time" timestamp(6)
)
;
COMMENT ON COLUMN "public"."ai_chat_config"."chat_config_id" IS '配置主键';
COMMENT ON COLUMN "public"."ai_chat_config"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."ai_chat_config"."temperature" IS '默认温度';
COMMENT ON COLUMN "public"."ai_chat_config"."add_history_to_context" IS '是否添加历史记录(0是, 1否)';
COMMENT ON COLUMN "public"."ai_chat_config"."num_history_runs" IS '历史记录条数';
COMMENT ON COLUMN "public"."ai_chat_config"."system_prompt" IS '系统提示词';
COMMENT ON COLUMN "public"."ai_chat_config"."metrics_default_visible" IS '默认显示指标(0是, 1否)';
COMMENT ON COLUMN "public"."ai_chat_config"."vision_enabled" IS '是否开启视觉(0是, 1否)';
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
  "created_at" timestamp(6),
  "from_history" bool NOT NULL,
  "reasoning_content" text COLLATE "pg_catalog"."default",
  "stop_after_tool_call" bool NOT NULL,
  "model_id" int8,
  "model_code" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "provider" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "sequence_no" int4 NOT NULL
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
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
COMMENT ON TABLE "public"."apscheduler_jobs" IS '定时任务表';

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
-- Table structure for auth_group
-- ----------------------------
DROP TABLE IF EXISTS "public"."auth_group";
CREATE TABLE "public"."auth_group" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "name" varchar(150) COLLATE "pg_catalog"."default" NOT NULL
)
;
COMMENT ON TABLE "public"."auth_group" IS 'Django用户组表';

-- ----------------------------
-- Table structure for auth_group_permissions
-- ----------------------------
DROP TABLE IF EXISTS "public"."auth_group_permissions";
CREATE TABLE "public"."auth_group_permissions" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "group_id" int4 NOT NULL,
  "permission_id" int4 NOT NULL
)
;
COMMENT ON TABLE "public"."auth_group_permissions" IS 'Django用户组权限关联表';

-- ----------------------------
-- Table structure for auth_permission
-- ----------------------------
DROP TABLE IF EXISTS "public"."auth_permission";
CREATE TABLE "public"."auth_permission" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "name" varchar(255) COLLATE "pg_catalog"."default" NOT NULL,
  "content_type_id" int4 NOT NULL,
  "codename" varchar(100) COLLATE "pg_catalog"."default" NOT NULL
)
;
COMMENT ON TABLE "public"."auth_permission" IS 'Django权限表';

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
  "created_at" timestamp(6) NOT NULL,
  "updated_at" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "is_deleted" int2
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
COMMENT ON TABLE "public"."bom" IS 'BOM物料表';

-- ----------------------------
-- Table structure for buffer
-- ----------------------------
DROP TABLE IF EXISTS "public"."buffer";
CREATE TABLE "public"."buffer" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "type" varchar COLLATE "pg_catalog"."default",
  "location_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "item_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "batch" varchar COLLATE "pg_catalog"."default",
  "onhand" numeric(20,8),
  "minimum" numeric(20,8),
  "minimum_calendar_id" varchar COLLATE "pg_catalog"."default",
  "min_interval" interval(6),
  "maximum" numeric(20,8),
  "maximum_calendar_id" varchar COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."buffer" IS '库存表';

-- ----------------------------
-- Table structure for calendar
-- ----------------------------
DROP TABLE IF EXISTS "public"."calendar";
CREATE TABLE "public"."calendar" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "defaultvalue" numeric(20,8)
)
;
COMMENT ON TABLE "public"."calendar" IS '日历表';

-- ----------------------------
-- Table structure for calendarbucket
-- ----------------------------
DROP TABLE IF EXISTS "public"."calendarbucket";
CREATE TABLE "public"."calendarbucket" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "calendar_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "startdate" timestamptz(6),
  "enddate" timestamptz(6),
  "value" numeric(20,8) NOT NULL,
  "priority" int4,
  "monday" bool NOT NULL,
  "tuesday" bool NOT NULL,
  "wednesday" bool NOT NULL,
  "thursday" bool NOT NULL,
  "friday" bool NOT NULL,
  "saturday" bool NOT NULL,
  "sunday" bool NOT NULL,
  "starttime" time(6),
  "endtime" time(6)
)
;
COMMENT ON TABLE "public"."calendarbucket" IS '日历时间段明细表';

-- ----------------------------
-- Table structure for common_apikey
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_apikey";
CREATE TABLE "public"."common_apikey" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "user_id" int4 NOT NULL,
  "expiry_date" timestamptz(6) NOT NULL,
  "created" timestamptz(6) NOT NULL,
  "hashed_key" varchar(150) COLLATE "pg_catalog"."default" NOT NULL
)
;
COMMENT ON TABLE "public"."common_apikey" IS 'API密钥表';

-- ----------------------------
-- Table structure for common_attribute
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_attribute";
CREATE TABLE "public"."common_attribute" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "model" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "label" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "type" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "editable" bool NOT NULL,
  "initially_hidden" bool NOT NULL
)
;
COMMENT ON TABLE "public"."common_attribute" IS '扩展属性定义表';

-- ----------------------------
-- Table structure for common_bucket
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_bucket";
CREATE TABLE "public"."common_bucket" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "level" int4 NOT NULL
)
;
COMMENT ON TABLE "public"."common_bucket" IS '时间桶类型表';

-- ----------------------------
-- Table structure for common_bucketdetail
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_bucketdetail";
CREATE TABLE "public"."common_bucketdetail" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "bucket_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "startdate" timestamptz(6) NOT NULL,
  "enddate" timestamptz(6) NOT NULL
)
;
COMMENT ON TABLE "public"."common_bucketdetail" IS '时间桶明细表';

-- ----------------------------
-- Table structure for common_comment
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_comment";
CREATE TABLE "public"."common_comment" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "type" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "content_type_id" int4 NOT NULL,
  "object_repr" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "object_pk" text COLLATE "pg_catalog"."default" NOT NULL,
  "comment" text COLLATE "pg_catalog"."default" NOT NULL,
  "attachment" varchar(100) COLLATE "pg_catalog"."default",
  "user_id" int4,
  "lastmodified" timestamptz(6) NOT NULL,
  "processed" bool NOT NULL
)
;
COMMENT ON TABLE "public"."common_comment" IS '评论记录表';

-- ----------------------------
-- Table structure for common_follower
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_follower";
CREATE TABLE "public"."common_follower" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "content_type_id" int4 NOT NULL,
  "object_pk" text COLLATE "pg_catalog"."default",
  "user_id" int4 NOT NULL,
  "type" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "args" jsonb
)
;
COMMENT ON TABLE "public"."common_follower" IS '关注关系表';

-- ----------------------------
-- Table structure for common_notification
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_notification";
CREATE TABLE "public"."common_notification" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "comment_id" int4,
  "user_id" int4 NOT NULL,
  "status" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "type" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "follower_id" int4
)
;
COMMENT ON TABLE "public"."common_notification" IS '系统通知表';

-- ----------------------------
-- Table structure for common_parameter
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_parameter";
CREATE TABLE "public"."common_parameter" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "value" varchar COLLATE "pg_catalog"."default",
  "description" varchar COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."common_parameter" IS '系统参数表';

-- ----------------------------
-- Table structure for common_preference
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_preference";
CREATE TABLE "public"."common_preference" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "user_id" int4,
  "property" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "value" jsonb NOT NULL
)
;
COMMENT ON TABLE "public"."common_preference" IS '用户偏好设置表';

-- ----------------------------
-- Table structure for common_scenario
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_scenario";
CREATE TABLE "public"."common_scenario" (
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "status" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "help_url" varchar(200) COLLATE "pg_catalog"."default",
  "info" jsonb
)
;
COMMENT ON TABLE "public"."common_scenario" IS '场景配置表';

-- ----------------------------
-- Table structure for common_systemmessage
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_systemmessage";
CREATE TABLE "public"."common_systemmessage" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
)
)
;
COMMENT ON TABLE "public"."common_systemmessage" IS '系统消息表';

-- ----------------------------
-- Table structure for common_user
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_user";
CREATE TABLE "public"."common_user" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "password" varchar(128) COLLATE "pg_catalog"."default" NOT NULL,
  "last_login" timestamptz(6),
  "is_superuser" bool NOT NULL,
  "username" varchar(150) COLLATE "pg_catalog"."default" NOT NULL,
  "first_name" varchar(150) COLLATE "pg_catalog"."default" NOT NULL,
  "last_name" varchar(150) COLLATE "pg_catalog"."default" NOT NULL,
  "email" varchar(254) COLLATE "pg_catalog"."default" NOT NULL,
  "is_staff" bool NOT NULL,
  "is_active" bool NOT NULL,
  "date_joined" timestamptz(6) NOT NULL,
  "language" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "theme" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "pagesize" int4 NOT NULL,
  "horizonbuckets" varchar COLLATE "pg_catalog"."default",
  "horizonstart" timestamptz(6),
  "horizonend" timestamptz(6),
  "horizontype" bool NOT NULL,
  "horizonlength" int4,
  "horizonunit" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) DEFAULT now(),
  "avatar" varchar(100) COLLATE "pg_catalog"."default",
  "horizonbefore" int4,
  "default_scenario" varchar COLLATE "pg_catalog"."default",
  "scenario_themes" jsonb,
  "databases" varchar[] COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."common_user" IS '用户表';

-- ----------------------------
-- Table structure for common_user_groups
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_user_groups";
CREATE TABLE "public"."common_user_groups" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "user_id" int4 NOT NULL,
  "group_id" int4 NOT NULL
)
;
COMMENT ON TABLE "public"."common_user_groups" IS '用户与用户组关联表';

-- ----------------------------
-- Table structure for common_user_user_permissions
-- ----------------------------
DROP TABLE IF EXISTS "public"."common_user_user_permissions";
CREATE TABLE "public"."common_user_user_permissions" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "user_id" int4 NOT NULL,
  "permission_id" int4 NOT NULL
)
;
COMMENT ON TABLE "public"."common_user_user_permissions" IS '用户权限关联表';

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
  "change_date" timestamp(6),
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "file_url" varchar(500) COLLATE "pg_catalog"."default",
  "created_by" int8 NOT NULL,
  "created_by_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "created_at" timestamp(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."contract_change"."id" IS '主键ID';
COMMENT ON COLUMN "public"."contract_change"."contract_id" IS '合同ID';
COMMENT ON COLUMN "public"."contract_change"."change_type" IS '变更类型';
COMMENT ON COLUMN "public"."contract_change"."change_reason" IS '变更原因';
COMMENT ON COLUMN "public"."contract_change"."change_amount" IS '变更金额';
COMMENT ON COLUMN "public"."contract_change"."change_date" IS '变更日期';
COMMENT ON COLUMN "public"."contract_change"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."contract_change"."file_url" IS '附件地址';
COMMENT ON COLUMN "public"."contract_change"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."contract_change"."created_by_name" IS '创建人名称';
COMMENT ON COLUMN "public"."contract_change"."created_at" IS '创建时间';
COMMENT ON TABLE "public"."contract_change" IS '合同变更表';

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
-- Table structure for customer
-- ----------------------------
DROP TABLE IF EXISTS "public"."customer";
CREATE TABLE "public"."customer" (
  "lft" int4,
  "rght" int4,
  "lvl" int4,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."customer" IS '客户表';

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
  "status" int2 NOT NULL,
  "sign_status" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6) NOT NULL,
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."delay_agreement"."id" IS '主键';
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
COMMENT ON TABLE "public"."delivery_change" IS '交付变更';

-- ----------------------------
-- Table structure for demand
-- ----------------------------
DROP TABLE IF EXISTS "public"."demand";
CREATE TABLE "public"."demand" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "owner" varchar COLLATE "pg_catalog"."default",
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "customer_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "item_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "location_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "due" timestamptz(6) NOT NULL,
  "status" varchar COLLATE "pg_catalog"."default",
  "operation_id" varchar COLLATE "pg_catalog"."default",
  "quantity" numeric(20,8) NOT NULL,
  "priority" int4 NOT NULL,
  "minshipment" numeric(20,8),
  "maxlateness" interval(6),
  "policy" varchar COLLATE "pg_catalog"."default",
  "batch" varchar COLLATE "pg_catalog"."default",
  "delay" interval(6),
  "plannedquantity" numeric(20,8),
  "deliverydate" timestamptz(6),
  "plan" jsonb,
  "project_code" varchar COLLATE "pg_catalog"."default",
  "mold_code" varchar COLLATE "pg_catalog"."default",
  "part_code" varchar COLLATE "pg_catalog"."default",
  "mold_priority" int4,
  "delivery_node" date,
  "urgent" bool
)
;
COMMENT ON TABLE "public"."demand" IS '销售订单表';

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
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "change_type" int2 NOT NULL,
  "change_source" varchar(50) COLLATE "pg_catalog"."default",
  "urgency" int2,
  "reason" text COLLATE "pg_catalog"."default" NOT NULL,
  "change_content" text COLLATE "pg_catalog"."default" NOT NULL,
  "impact_analysis" text COLLATE "pg_catalog"."default",
  "estimated_cost" numeric(14,2),
  "estimated_days" int2,
  "fee_type" int2,
  "status" int2 NOT NULL,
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
  "created_at" timestamp(6) NOT NULL,
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8 NOT NULL,
  "updated_by" int8,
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
COMMENT ON COLUMN "public"."design_change"."mold_id" IS '关联模具ID';
COMMENT ON COLUMN "public"."design_change"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."design_change"."mold_name" IS '模具名称';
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
-- Table structure for design_change_item
-- ----------------------------
DROP TABLE IF EXISTS "public"."design_change_item";
CREATE TABLE "public"."design_change_item" (
  "id" int8 NOT NULL DEFAULT nextval('design_change_item_id_seq'::regclass),
  "change_id" int8 NOT NULL,
  "item_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "item_type" int2 NOT NULL,
  "part_id" int8,
  "part_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_name" varchar(200) COLLATE "pg_catalog"."default",
  "process_id" int8,
  "process_name" varchar(200) COLLATE "pg_catalog"."default",
  "operation_id" int8,
  "operation_no" varchar(50) COLLATE "pg_catalog"."default",
  "operation_name" varchar(200) COLLATE "pg_catalog"."default",
  "before_content" text COLLATE "pg_catalog"."default",
  "after_content" text COLLATE "pg_catalog"."default",
  "change_reason" text COLLATE "pg_catalog"."default",
  "estimated_cost" numeric(14,2),
  "estimated_hours" numeric(10,2),
  "actual_cost" numeric(14,2),
  "actual_hours" numeric(10,2),
  "status" int2 NOT NULL,
  "executor_id" int8,
  "executor_name" varchar(50) COLLATE "pg_catalog"."default",
  "start_time" timestamp(6),
  "finish_time" timestamp(6),
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) NOT NULL,
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8 NOT NULL,
  "updated_by" int8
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
COMMENT ON COLUMN "public"."design_change_item"."operation_id" IS '关联工序ID';
COMMENT ON COLUMN "public"."design_change_item"."operation_no" IS '工序编号';
COMMENT ON COLUMN "public"."design_change_item"."operation_name" IS '工序名称';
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
-- Table structure for device_output_history
-- ----------------------------
DROP TABLE IF EXISTS "public"."device_output_history";
CREATE TABLE "public"."device_output_history" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "output_history_id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "resource_id" varchar(300) COLLATE "pg_catalog"."default" NOT NULL,
  "part_name" varchar(300) COLLATE "pg_catalog"."default" NOT NULL,
  "program_name" varchar(300) COLLATE "pg_catalog"."default" NOT NULL,
  "raw_status_code" varchar(60) COLLATE "pg_catalog"."default" NOT NULL,
  "runtime_status" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "result_code" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "sample_time" timestamptz(6),
  "quantity_total" int8 NOT NULL,
  "quantity_increment" int8 NOT NULL,
  "counter_reset_flag" bool NOT NULL,
  "process_start_time" timestamptz(6),
  "process_end_time" timestamptz(6),
  "created_at" timestamptz(6) NOT NULL,
  "raw_event_id" int8 NOT NULL
)
;

-- ----------------------------
-- Table structure for device_runtime_raw_event
-- ----------------------------
DROP TABLE IF EXISTS "public"."device_runtime_raw_event";
CREATE TABLE "public"."device_runtime_raw_event" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "raw_event_id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "resource_id" varchar(300) COLLATE "pg_catalog"."default" NOT NULL,
  "raw_nc_name" varchar(300) COLLATE "pg_catalog"."default" NOT NULL,
  "raw_status_code" varchar(60) COLLATE "pg_catalog"."default" NOT NULL,
  "sample_time" timestamptz(6),
  "server_time" timestamptz(6),
  "device_time" timestamptz(6),
  "start_time" timestamptz(6),
  "end_time" timestamptz(6),
  "run_time_text" varchar(60) COLLATE "pg_catalog"."default" NOT NULL,
  "run_time_hours" numeric(20,8) NOT NULL,
  "quantity_total" int8 NOT NULL,
  "source_file" varchar(500) COLLATE "pg_catalog"."default" NOT NULL,
  "batch_no" varchar(120) COLLATE "pg_catalog"."default" NOT NULL,
  "event_hash" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "payload_json" jsonb NOT NULL,
  "created_at" timestamptz(6) NOT NULL
)
;

-- ----------------------------
-- Table structure for device_runtime_status
-- ----------------------------
DROP TABLE IF EXISTS "public"."device_runtime_status";
CREATE TABLE "public"."device_runtime_status" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "runtime_status_id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "resource_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "runtime_status" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "result_code" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "cycle_no" int4 NOT NULL,
  "updated_at" timestamptz(6) NOT NULL,
  "remark" varchar(200) COLLATE "pg_catalog"."default" NOT NULL
)
;
COMMENT ON TABLE "public"."device_runtime_status" IS '设备运行状态表';

-- ----------------------------
-- Table structure for django_admin_log
-- ----------------------------
DROP TABLE IF EXISTS "public"."django_admin_log";
CREATE TABLE "public"."django_admin_log" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "action_time" timestamptz(6) NOT NULL,
  "user_id" int4 NOT NULL,
  "content_type_id" int4,
  "object_id" text COLLATE "pg_catalog"."default",
  "object_repr" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "action_flag" int2 NOT NULL,
  "change_message" text COLLATE "pg_catalog"."default" NOT NULL
)
;
COMMENT ON TABLE "public"."django_admin_log" IS 'Django管理日志表';

-- ----------------------------
-- Table structure for django_content_type
-- ----------------------------
DROP TABLE IF EXISTS "public"."django_content_type";
CREATE TABLE "public"."django_content_type" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "app_label" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "model" varchar(100) COLLATE "pg_catalog"."default" NOT NULL
)
;
COMMENT ON TABLE "public"."django_content_type" IS 'Django内容类型表';

-- ----------------------------
-- Table structure for django_migrations
-- ----------------------------
DROP TABLE IF EXISTS "public"."django_migrations";
CREATE TABLE "public"."django_migrations" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "app" varchar(255) COLLATE "pg_catalog"."default" NOT NULL,
  "name" varchar(255) COLLATE "pg_catalog"."default" NOT NULL,
  "applied" timestamptz(6) NOT NULL
)
;
COMMENT ON TABLE "public"."django_migrations" IS 'Django迁移记录表';

-- ----------------------------
-- Table structure for equipment
-- ----------------------------
DROP TABLE IF EXISTS "public"."equipment";
CREATE TABLE "public"."equipment" (
  "id" int8 NOT NULL DEFAULT nextval('equipment_id_seq'::regclass),
  "equipment_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "category" varchar(100) COLLATE "pg_catalog"."default",
  "equipment_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "production_capacity" varchar(50) COLLATE "pg_catalog"."default",
  "brand" varchar(100) COLLATE "pg_catalog"."default",
  "system_software" varchar(100) COLLATE "pg_catalog"."default",
  "travel_range" varchar(200) COLLATE "pg_catalog"."default",
  "model" varchar(100) COLLATE "pg_catalog"."default",
  "department" varchar(100) COLLATE "pg_catalog"."default",
  "status" int2 NOT NULL,
  "commission_year_month" varchar(20) COLLATE "pg_catalog"."default",
  "machining_accuracy" varchar(100) COLLATE "pg_catalog"."default",
  "machining_range" varchar(200) COLLATE "pg_catalog"."default",
  "created_by" int8 NOT NULL,
  "created_at" timestamp(6) NOT NULL,
  "updated_by" int8,
  "updated_at" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."equipment"."id" IS '主键';
COMMENT ON COLUMN "public"."equipment"."equipment_code" IS '设备编号';
COMMENT ON COLUMN "public"."equipment"."category" IS '类别';
COMMENT ON COLUMN "public"."equipment"."equipment_name" IS '设备名称';
COMMENT ON COLUMN "public"."equipment"."production_capacity" IS '产能';
COMMENT ON COLUMN "public"."equipment"."brand" IS '品牌';
COMMENT ON COLUMN "public"."equipment"."system_software" IS '系统软件';
COMMENT ON COLUMN "public"."equipment"."travel_range" IS '机台行程';
COMMENT ON COLUMN "public"."equipment"."model" IS '设备型号';
COMMENT ON COLUMN "public"."equipment"."department" IS '使用部门';
COMMENT ON COLUMN "public"."equipment"."status" IS '状态：1-正常，2-维修，3-报废';
COMMENT ON COLUMN "public"."equipment"."commission_year_month" IS '启用年月';
COMMENT ON COLUMN "public"."equipment"."machining_accuracy" IS '加工精度';
COMMENT ON COLUMN "public"."equipment"."machining_range" IS '可加工范围';
COMMENT ON COLUMN "public"."equipment"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."equipment"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."equipment"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."equipment"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."equipment"."remark" IS '备注';
COMMENT ON COLUMN "public"."equipment"."is_deleted" IS '软删除标记';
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
COMMENT ON TABLE "public"."equipment_operation" IS '设备工序能力表';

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
  "created_at" timestamp(6) NOT NULL,
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."equipment_time_window"."id" IS '主键';
COMMENT ON COLUMN "public"."equipment_time_window"."equipment_id" IS '设备ID';
COMMENT ON COLUMN "public"."equipment_time_window"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."equipment_time_window"."end_time" IS '结束时间';
COMMENT ON COLUMN "public"."equipment_time_window"."time_window_type" IS '时间窗类型：正常班次/加班等';
COMMENT ON COLUMN "public"."equipment_time_window"."weekday" IS '星期几（1-7，1=周一）';
COMMENT ON COLUMN "public"."equipment_time_window"."description" IS '描述';
COMMENT ON COLUMN "public"."equipment_time_window"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."equipment_time_window"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."equipment_time_window"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."equipment_time_window"."created_by" IS '创建人ID';
COMMENT ON COLUMN "public"."equipment_time_window"."updated_by" IS '更新人ID';
COMMENT ON TABLE "public"."equipment_time_window" IS '设备可用时间窗表';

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
COMMENT ON TABLE "public"."equipment_unavailable" IS '设备不可用时段表';

-- ----------------------------
-- Table structure for execute_export
-- ----------------------------
DROP TABLE IF EXISTS "public"."execute_export";
CREATE TABLE "public"."execute_export" (
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "sql" text COLLATE "pg_catalog"."default",
  "report" varchar COLLATE "pg_catalog"."default",
  "arguments" jsonb
)
;

-- ----------------------------
-- Table structure for execute_log
-- ----------------------------
DROP TABLE IF EXISTS "public"."execute_log";
CREATE TABLE "public"."execute_log" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "submitted" timestamptz(6) NOT NULL,
  "started" timestamptz(6),
  "finished" timestamptz(6),
  "arguments" text COLLATE "pg_catalog"."default",
  "status" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "message" text COLLATE "pg_catalog"."default",
  "user_id" int4,
  "logfile" text COLLATE "pg_catalog"."default",
  "processid" int4
)
;
COMMENT ON TABLE "public"."execute_log" IS '执行任务日志表';

-- ----------------------------
-- Table structure for execute_schedule
-- ----------------------------
DROP TABLE IF EXISTS "public"."execute_schedule";
CREATE TABLE "public"."execute_schedule" (
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "next_run" timestamptz(6),
  "email_failure" varchar COLLATE "pg_catalog"."default",
  "email_success" varchar COLLATE "pg_catalog"."default",
  "data" jsonb,
  "user_id" int4,
  "tz" varchar COLLATE "pg_catalog"."default"
)
;

-- ----------------------------
-- Table structure for gen_table
-- ----------------------------
DROP TABLE IF EXISTS "public"."gen_table";
CREATE TABLE "public"."gen_table" (
  "table_id" int8 NOT NULL DEFAULT nextval('gen_table_table_id_seq'::regclass),
  "table_name" varchar(200) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "table_comment" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "sub_table_name" varchar(64) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "sub_table_fk_name" varchar(64) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "class_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "tpl_category" varchar(200) COLLATE "pg_catalog"."default" DEFAULT 'crud'::character varying,
  "tpl_web_type" varchar(30) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "package_name" varchar(100) COLLATE "pg_catalog"."default",
  "module_name" varchar(30) COLLATE "pg_catalog"."default",
  "business_name" varchar(30) COLLATE "pg_catalog"."default",
  "function_name" varchar(50) COLLATE "pg_catalog"."default",
  "function_author" varchar(50) COLLATE "pg_catalog"."default",
  "gen_type" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "gen_path" varchar(200) COLLATE "pg_catalog"."default" DEFAULT '/'::character varying,
  "options" varchar(1000) COLLATE "pg_catalog"."default",
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
  "dict_type" varchar(200) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "sort" int4,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6)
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
  "status" int2,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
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
-- Table structure for item
-- ----------------------------
DROP TABLE IF EXISTS "public"."item";
CREATE TABLE "public"."item" (
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "cost" numeric(20,8),
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "lft" int4,
  "rght" int4,
  "lvl" int4,
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "type" varchar COLLATE "pg_catalog"."default",
  "volume" numeric(20,8),
  "weight" numeric(20,8),
  "periodofcover" int4,
  "uom" varchar COLLATE "pg_catalog"."default",
  "adi" numeric(15,6),
  "cv2" numeric(15,6),
  "demand_pattern" varchar(32) COLLATE "pg_catalog"."default",
  "outlier_1b" int4,
  "outlier_6b" int4,
  "outlier_12b" int4,
  "dimension_x" numeric(15,6),
  "dimension_y" numeric(15,6),
  "dimension_z" numeric(15,6),
  "machining_allowance" numeric(15,6),
  "material_hardness" varchar COLLATE "pg_catalog"."default",
  "material_type" varchar COLLATE "pg_catalog"."default",
  "part_code" varchar COLLATE "pg_catalog"."default",
  "precision_grade" varchar COLLATE "pg_catalog"."default",
  "latedemandcount" int4,
  "latedemandquantity" numeric(20,8),
  "latedemandvalue" numeric(20,8),
  "unplanneddemandcount" int4,
  "unplanneddemandquantity" numeric(20,8),
  "unplanneddemandvalue" numeric(20,8),
  "material" varchar(64) COLLATE "pg_catalog"."default",
  "process_id" varchar(32) COLLATE "pg_catalog"."default",
  "quantity" numeric(20,8)
)
;
COMMENT ON TABLE "public"."item" IS '产品表';

-- ----------------------------
-- Table structure for itemdistribution
-- ----------------------------
DROP TABLE IF EXISTS "public"."itemdistribution";
CREATE TABLE "public"."itemdistribution" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "item_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "location_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "origin_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "leadtime" interval(6),
  "sizeminimum" numeric(20,8),
  "sizemultiple" numeric(20,8),
  "sizemaximum" numeric(20,8),
  "batchwindow" interval(6),
  "cost" numeric(20,8),
  "priority" int4,
  "effective_start" timestamptz(6),
  "effective_end" timestamptz(6),
  "resource_id" varchar COLLATE "pg_catalog"."default",
  "resource_qty" numeric(20,8),
  "fence" interval(6)
)
;
COMMENT ON TABLE "public"."itemdistribution" IS '产品配送路径表';

-- ----------------------------
-- Table structure for itemsupplier
-- ----------------------------
DROP TABLE IF EXISTS "public"."itemsupplier";
CREATE TABLE "public"."itemsupplier" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "item_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "location_id" varchar COLLATE "pg_catalog"."default",
  "supplier_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "leadtime" interval(6),
  "extra_safety_leadtime" interval(6),
  "hard_safety_leadtime" interval(6),
  "sizeminimum" numeric(20,8),
  "sizemultiple" numeric(20,8),
  "sizemaximum" numeric(20,8),
  "batchwindow" interval(6),
  "cost" numeric(20,8),
  "priority" int4,
  "effective_start" timestamptz(6),
  "effective_end" timestamptz(6),
  "resource_id" varchar COLLATE "pg_catalog"."default",
  "resource_qty" numeric(20,8),
  "fence" interval(6)
)
;
COMMENT ON TABLE "public"."itemsupplier" IS '产品供应商关联表';

-- ----------------------------
-- Table structure for location
-- ----------------------------
DROP TABLE IF EXISTS "public"."location";
CREATE TABLE "public"."location" (
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "available_id" varchar COLLATE "pg_catalog"."default",
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "lft" int4,
  "rght" int4,
  "lvl" int4,
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now()
)
;
COMMENT ON TABLE "public"."location" IS '地点表';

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
COMMENT ON COLUMN "public"."material"."stock_quantity" IS '可用库存数量；下达工单时直接扣减，不采用先占用后扣减口径';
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
  "production_date" timestamp(6),
  "expiry_date" timestamp(6),
  "warehouse" varchar(100) COLLATE "pg_catalog"."default",
  "location" varchar(100) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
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
  "available_quantity" numeric(10,3),
  "shortage_quantity" numeric(10,3),
  "is_complete" int2,
  "part_id" int8,
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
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
  "total_items" int4,
  "complete_items" int4,
  "incomplete_items" int4,
  "complete_rate" numeric(5,2),
  "status" int2,
  "check_result" int2,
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
  "inbound_type" int2,
  "total_quantity" numeric(10,3),
  "total_amount" numeric(12,2),
  "status" int2,
  "inbound_date" timestamp(6),
  "warehouse" varchar(100) COLLATE "pg_catalog"."default",
  "inspector_id" int8,
  "inspector_name" varchar(50) COLLATE "pg_catalog"."default",
  "inspect_time" timestamp(6),
  "inspect_result" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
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
  "production_date" timestamp(6),
  "expiry_date" timestamp(6),
  "inspect_result" int2,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "order_id" int8,
  "order_no" varchar(50) COLLATE "pg_catalog"."default",
  "supplier_delivery_id" int8,
  "supplier_delivery_detail_id" int8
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
COMMENT ON COLUMN "public"."material_inbound_detail"."order_id" IS '采购订单ID';
COMMENT ON COLUMN "public"."material_inbound_detail"."order_no" IS '采购订单号';
COMMENT ON COLUMN "public"."material_inbound_detail"."supplier_delivery_id" IS 'supplier delivery id';
COMMENT ON COLUMN "public"."material_inbound_detail"."supplier_delivery_detail_id" IS 'supplier delivery detail id';
COMMENT ON TABLE "public"."material_inbound_detail" IS '物料入库明细表';

-- ----------------------------
-- Table structure for material_supplier
-- ----------------------------
DROP TABLE IF EXISTS "public"."material_supplier";
CREATE TABLE "public"."material_supplier" (
  "id" int8 NOT NULL DEFAULT nextval('material_supplier_id_seq'::regclass),
  "material_id" int8 NOT NULL,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "supplier_id" int8 NOT NULL,
  "supplier_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "is_default" int2 DEFAULT 0,
  "priority" int4 DEFAULT 100,
  "unit_price" numeric(18,4),
  "lead_days" int4,
  "min_order_qty" numeric(18,3),
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'active'::character varying,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."material_supplier"."material_id" IS '物料ID';
COMMENT ON COLUMN "public"."material_supplier"."material_no" IS '物料编号';
COMMENT ON COLUMN "public"."material_supplier"."material_name" IS '物料名称';
COMMENT ON COLUMN "public"."material_supplier"."supplier_id" IS '供应商ID';
COMMENT ON COLUMN "public"."material_supplier"."supplier_name" IS '供应商名称';
COMMENT ON COLUMN "public"."material_supplier"."is_default" IS '是否默认供应商';
COMMENT ON COLUMN "public"."material_supplier"."priority" IS '优先级，数字越小越优先';
COMMENT ON COLUMN "public"."material_supplier"."unit_price" IS '采购单价';
COMMENT ON COLUMN "public"."material_supplier"."lead_days" IS '交期天数';
COMMENT ON COLUMN "public"."material_supplier"."min_order_qty" IS '最小起订量';
COMMENT ON COLUMN "public"."material_supplier"."status" IS '状态：active/inactive';
COMMENT ON TABLE "public"."material_supplier" IS '物料供应商关系表';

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
COMMENT ON TABLE "public"."md_equipment_type" IS '设备类型主数据表';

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
COMMENT ON COLUMN "public"."md_unit"."id" IS 'id';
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
  "price_per_hour" numeric(10,2),
  "requires_program_sheet" int2 DEFAULT 0,
  "program_sheet_type" varchar(30) COLLATE "pg_catalog"."default",
  "program_check_mode" varchar(30) COLLATE "pg_catalog"."default",
  "supports_face_detail" int2 DEFAULT 0,
  "requires_face_detail" int2 DEFAULT 0,
  "face_name" varchar COLLATE "pg_catalog"."default",
  "actual_start" timestamptz(6),
  "actual_end" timestamptz(6),
  "reserve_hours" numeric(10,2)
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
COMMENT ON COLUMN "public"."operation"."requires_program_sheet" IS '是否要求程序单（0否 1是）';
COMMENT ON COLUMN "public"."operation"."program_sheet_type" IS '程序单类型（nc_program / edm_program / wire_program / operation_sheet）';
COMMENT ON COLUMN "public"."operation"."program_check_mode" IS '程序单校验模式（by_requirement / by_operation_type）';
COMMENT ON COLUMN "public"."operation"."supports_face_detail" IS '是否支持按面配置（0否 1是）';
COMMENT ON COLUMN "public"."operation"."requires_face_detail" IS '是否必须按面配置（0否 1是）';
COMMENT ON TABLE "public"."operation" IS '工序表';

-- ----------------------------
-- Table structure for operation_dependency
-- ----------------------------
DROP TABLE IF EXISTS "public"."operation_dependency";
CREATE TABLE "public"."operation_dependency" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "operation_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "blockedby_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "quantity" numeric(20,8),
  "safety_leadtime" interval(6),
  "hard_safety_leadtime" interval(6),
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now()
)
;
COMMENT ON TABLE "public"."operation_dependency" IS '工序依赖关系表';

-- ----------------------------
-- Table structure for operation_p
-- ----------------------------
DROP TABLE IF EXISTS "public"."operation_p";
CREATE TABLE "public"."operation_p" (
  "id" int8 NOT NULL DEFAULT nextval('operation_id_seq'::regclass),
  "operation_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "type" varchar COLLATE "pg_catalog"."default",
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "priority" int4,
  "effective_start" timestamptz(6),
  "effective_end" timestamptz(6),
  "fence" interval(6),
  "posttime" interval(6),
  "sizeminimum" numeric(20,8),
  "sizemultiple" numeric(20,8),
  "sizemaximum" numeric(20,8),
  "cost" numeric(20,8),
  "available_id" varchar COLLATE "pg_catalog"."default",
  "duration" interval(6),
  "duration_per" interval(6),
  "search" varchar COLLATE "pg_catalog"."default",
  "item_id" varchar COLLATE "pg_catalog"."default",
  "location_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "is_outsourced" bool,
  "process_type" varchar COLLATE "pg_catalog"."default",
  "program_status" varchar COLLATE "pg_catalog"."default",
  "program_version" varchar COLLATE "pg_catalog"."default",
  "setup_time" numeric(15,6),
  "tool_requirement" varchar COLLATE "pg_catalog"."default",
  "transfer_time" numeric(15,6),
  "standard_time" int4,
  "department" varchar(100) COLLATE "pg_catalog"."default",
  "outsource_process_type" varchar(100) COLLATE "pg_catalog"."default",
  "sequence" int4 DEFAULT 0,
  "created_at" timestamp(0),
  "updated_at" timestamp(0),
  "is_deleted" int2 DEFAULT 0,
  "face_name" varchar COLLATE "pg_catalog"."default",
  "reserve_hours" numeric(10,2),
  "actual_start" timestamptz(6),
  "actual_end" timestamptz(6)
)
;
COMMENT ON TABLE "public"."operation_p" IS '工序表';

-- ----------------------------
-- Table structure for operationmaterial
-- ----------------------------
DROP TABLE IF EXISTS "public"."operationmaterial";
CREATE TABLE "public"."operationmaterial" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "operation_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "item_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "location_id" varchar COLLATE "pg_catalog"."default",
  "quantity" numeric(20,8),
  "quantity_fixed" numeric(20,8),
  "type" varchar COLLATE "pg_catalog"."default",
  "effective_start" timestamptz(6),
  "effective_end" timestamptz(6),
  "name" varchar COLLATE "pg_catalog"."default",
  "priority" int4,
  "search" varchar COLLATE "pg_catalog"."default",
  "transferbatch" numeric(20,8),
  "offset" interval(6)
)
;
COMMENT ON TABLE "public"."operationmaterial" IS '工序用料表';

-- ----------------------------
-- Table structure for operationplan
-- ----------------------------
DROP TABLE IF EXISTS "public"."operationplan";
CREATE TABLE "public"."operationplan" (
  "reference" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "status" varchar COLLATE "pg_catalog"."default",
  "type" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "quantity" numeric(20,8) NOT NULL,
  "color" numeric(20,8),
  "startdate" timestamptz(6),
  "enddate" timestamptz(6),
  "criticality" numeric(20,8),
  "delay" interval(6),
  "due" timestamptz(6),
  "name" varchar COLLATE "pg_catalog"."default",
  "project_id" varchar COLLATE "pg_catalog"."default",
  "mold_id" varchar COLLATE "pg_catalog"."default",
  "destination_id" varchar COLLATE "pg_catalog"."default",
  "gongdan_id" varchar COLLATE "pg_catalog"."default",
  "location_id" varchar COLLATE "pg_catalog"."default",
  "operation_id" varchar COLLATE "pg_catalog"."default",
  "origin_id" varchar COLLATE "pg_catalog"."default",
  "plan" jsonb,
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "batch" varchar COLLATE "pg_catalog"."default",
  "quantity_completed" numeric(20,8),
  "remark" varchar COLLATE "pg_catalog"."default",
  "forecast" varchar COLLATE "pg_catalog"."default",
  "actual_start" timestamptz(6),
  "actual_end" timestamptz(6),
  "schedule_type" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'auto'::character varying,
  "is_locked" bool DEFAULT false,
  "locked_by" varchar(100) COLLATE "pg_catalog"."default",
  "locked_reason" varchar(255) COLLATE "pg_catalog"."default",
  "operator" varchar(100) COLLATE "pg_catalog"."default",
  "quantity_qualified" numeric,
  "quantity_unqualified" numeric,
  "check_status" int2 DEFAULT 0,
  "result_status" int2 DEFAULT 0,
  "is_outsourced" bool DEFAULT false,
  "outsource_id" varchar(32) COLLATE "pg_catalog"."default",
  "manual_notes" text COLLATE "pg_catalog"."default",
  "repair_count" int4 DEFAULT 0,
  "face_name" varchar COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."operationplan" IS '操作计划表';

-- ----------------------------
-- Table structure for operationplanmaterial
-- ----------------------------
DROP TABLE IF EXISTS "public"."operationplanmaterial";
CREATE TABLE "public"."operationplanmaterial" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "item_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "location_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "operationplan_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "quantity" numeric(20,8) NOT NULL,
  "flowdate" timestamptz(6) NOT NULL,
  "onhand" numeric(20,8),
  "minimum" numeric(20,8),
  "periodofcover" numeric(20,8),
  "status" varchar COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."operationplanmaterial" IS '操作计划物料明细表';

-- ----------------------------
-- Table structure for operationplanresource
-- ----------------------------
DROP TABLE IF EXISTS "public"."operationplanresource";
CREATE TABLE "public"."operationplanresource" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
CYCLE
),
  "operationplan_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "resource_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "quantity" numeric(20,8),
  "setup" varchar COLLATE "pg_catalog"."default",
  "status" varchar COLLATE "pg_catalog"."default",
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now()
)
;
COMMENT ON TABLE "public"."operationplanresource" IS '操作计划资源明细表';

-- ----------------------------
-- Table structure for operationresource
-- ----------------------------
DROP TABLE IF EXISTS "public"."operationresource";
CREATE TABLE "public"."operationresource" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "operation_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "resource_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "quantity" numeric(20,8),
  "quantity_fixed" numeric(20,8),
  "effective_start" timestamptz(6) DEFAULT '1971-01-01 00:00:00'::timestamp without time zone,
  "effective_end" timestamptz(6),
  "name" varchar COLLATE "pg_catalog"."default",
  "priority" int4,
  "setup" varchar COLLATE "pg_catalog"."default",
  "search" varchar COLLATE "pg_catalog"."default",
  "skill_id" varchar COLLATE "pg_catalog"."default",
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "processing_time" int4,
  "efficiency" float8,
  "max_batch_size" int4
)
;
COMMENT ON TABLE "public"."operationresource" IS '工序资源表';

-- ----------------------------
-- Table structure for out_constraint
-- ----------------------------
DROP TABLE IF EXISTS "public"."out_constraint";
CREATE TABLE "public"."out_constraint" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "demand" varchar COLLATE "pg_catalog"."default",
  "forecast" varchar COLLATE "pg_catalog"."default",
  "item" varchar COLLATE "pg_catalog"."default",
  "entity" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "owner" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "startdate" timestamptz(6) NOT NULL,
  "enddate" timestamptz(6) NOT NULL
)
;
COMMENT ON TABLE "public"."out_constraint" IS '排程约束结果表';

-- ----------------------------
-- Table structure for out_problem
-- ----------------------------
DROP TABLE IF EXISTS "public"."out_problem";
CREATE TABLE "public"."out_problem" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "entity" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "owner" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "startdate" timestamptz(6) NOT NULL,
  "enddate" timestamptz(6) NOT NULL
)
;
COMMENT ON TABLE "public"."out_problem" IS '排程问题结果表';

-- ----------------------------
-- Table structure for out_resourceplan
-- ----------------------------
DROP TABLE IF EXISTS "public"."out_resourceplan";
CREATE TABLE "public"."out_resourceplan" (
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "resource" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "startdate" timestamptz(6) NOT NULL,
  "available" numeric(20,8),
  "unavailable" numeric(20,8),
  "setup" numeric(20,8),
  "load" numeric(20,8),
  "free" numeric(20,8),
  "load_confirmed" numeric(20,8)
)
;
COMMENT ON TABLE "public"."out_resourceplan" IS '资源计划汇总表';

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
  "quantity" numeric(10,2),
  "unit_price" numeric(14,2),
  "total_amount" numeric(14,2),
  "currency" varchar(10) COLLATE "pg_catalog"."default",
  "plan_delivery_date" timestamp(6),
  "actual_delivery_date" timestamp(6),
  "status" int2,
  "priority" int2,
  "quality_status" int2,
  "contact_person" varchar(50) COLLATE "pg_catalog"."default",
  "contact_phone" varchar(20) COLLATE "pg_catalog"."default",
  "delivery_address" varchar(500) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
  "outsource_start_time" timestamp(6),
  "outsource_end_time" timestamp(6)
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
COMMENT ON COLUMN "public"."outsource_order"."plan_delivery_date" IS '计划委外时间';
COMMENT ON COLUMN "public"."outsource_order"."actual_delivery_date" IS '计划委外结束时间';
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
COMMENT ON COLUMN "public"."outsource_order"."outsource_start_time" IS '委外开始时间';
COMMENT ON COLUMN "public"."outsource_order"."outsource_end_time" IS '委外结束时间';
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
  "is_outsource_snapshot" int2,
  "outsource_type_snapshot" varchar(20) COLLATE "pg_catalog"."default",
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "supplier_id" int8,
  "supplier_name" varchar(200) COLLATE "pg_catalog"."default",
  "responsible_user_id" int8,
  "responsible_user_name" varchar(100) COLLATE "pg_catalog"."default",
  "status" int2 NOT NULL,
  "current_node" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6) NOT NULL,
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."outsource_package_order"."id" IS '主键';
COMMENT ON COLUMN "public"."outsource_package_order"."package_no" IS '承接单号';
COMMENT ON COLUMN "public"."outsource_package_order"."package_name" IS '承接名称';
COMMENT ON COLUMN "public"."outsource_package_order"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."outsource_package_order"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."outsource_package_order"."project_name" IS '项目名称';
COMMENT ON COLUMN "public"."outsource_package_order"."is_outsource_snapshot" IS '项目是否委外快照：0否1是';
COMMENT ON COLUMN "public"."outsource_package_order"."outsource_type_snapshot" IS '项目委外类型快照';
COMMENT ON COLUMN "public"."outsource_package_order"."contract_id" IS '采购合同ID';
COMMENT ON COLUMN "public"."outsource_package_order"."contract_no" IS '采购合同编号';
COMMENT ON COLUMN "public"."outsource_package_order"."supplier_id" IS '供应商ID';
COMMENT ON COLUMN "public"."outsource_package_order"."supplier_name" IS '供应商名称';
COMMENT ON COLUMN "public"."outsource_package_order"."responsible_user_id" IS '责任人ID';
COMMENT ON COLUMN "public"."outsource_package_order"."responsible_user_name" IS '责任人姓名';
COMMENT ON COLUMN "public"."outsource_package_order"."status" IS '状态：1-待启动 2-进行中 3-待确认 4-已完成 5-已关闭';
COMMENT ON COLUMN "public"."outsource_package_order"."current_node" IS '当前节点';
COMMENT ON COLUMN "public"."outsource_package_order"."remark" IS '备注';
COMMENT ON COLUMN "public"."outsource_package_order"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."outsource_package_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."outsource_package_order"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."outsource_package_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."outsource_package_order"."is_deleted" IS '删除标记：0存在1删除';
COMMENT ON TABLE "public"."outsource_package_order" IS '外部整套承接记录表';

-- ----------------------------
-- Table structure for outsource_tracking
-- ----------------------------
DROP TABLE IF EXISTS "public"."outsource_tracking";
CREATE TABLE "public"."outsource_tracking" (
  "id" int8 NOT NULL DEFAULT nextval('outsource_tracking_id_seq'::regclass),
  "outsource_order_id" int8 NOT NULL,
  "tracking_type" int2,
  "tracking_content" text COLLATE "pg_catalog"."default",
  "progress_percent" int2,
  "quantity_completed" numeric(10,2),
  "quantity_qualified" numeric(10,2),
  "tracking_time" timestamp(6),
  "tracker_id" int8,
  "tracker_name" varchar(50) COLLATE "pg_catalog"."default",
  "attachment_url" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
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
-- Table structure for pan_jiang
-- ----------------------------
DROP TABLE IF EXISTS "public"."pan_jiang";
CREATE TABLE "public"."pan_jiang" (
  "pan_jiang_id" int8 NOT NULL DEFAULT nextval('pan_jiang_pan_jiang_id_seq'::regclass),
  "source" varchar(300) COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "resource_id" varchar(300) COLLATE "pg_catalog"."default" NOT NULL,
  "part_name" varchar(300) COLLATE "pg_catalog"."default" NOT NULL DEFAULT ''::character varying,
  "easy_part_count" int4 NOT NULL DEFAULT 0,
  "process_start_time" timestamptz(6),
  "estimated_end_time" timestamptz(6),
  "current_processed_hours" numeric(20,8) NOT NULL DEFAULT 0,
  "cycle_no" int4 NOT NULL DEFAULT 0
)
;
COMMENT ON TABLE "public"."pan_jiang" IS '盘姜记录表';

-- ----------------------------
-- Table structure for part
-- ----------------------------
DROP TABLE IF EXISTS "public"."part";
CREATE TABLE "public"."part" (
  "id" int8 NOT NULL DEFAULT nextval('part_id_seq'::regclass),
  "part_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "part_name" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "process_id" varchar(32) COLLATE "pg_catalog"."default",
  "process_name" varchar(200) COLLATE "pg_catalog"."default",
  "category" varchar(50) COLLATE "pg_catalog"."default",
  "material" varchar(100) COLLATE "pg_catalog"."default",
  "weight" numeric(10,2),
  "dimension" varchar(100) COLLATE "pg_catalog"."default",
  "drawing_no" varchar(50) COLLATE "pg_catalog"."default",
  "drawing_version" varchar(20) COLLATE "pg_catalog"."default",
  "hardness" varchar(50) COLLATE "pg_catalog"."default",
  "surface_treatment" varchar(100) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "length" numeric(10,2),
  "width" numeric(10,2),
  "height" numeric(10,2),
  "quantity" int4,
  "completed_quantity" int4,
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."part"."id" IS '主键';
COMMENT ON COLUMN "public"."part"."part_no" IS '零件编号';
COMMENT ON COLUMN "public"."part"."part_name" IS '零件名称';
COMMENT ON COLUMN "public"."part"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."part"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."part"."process_id" IS '工艺路线ID';
COMMENT ON COLUMN "public"."part"."process_name" IS '工艺路线名字';
COMMENT ON COLUMN "public"."part"."category" IS '零件类别';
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
-- Table structure for part_nc_requirement
-- ----------------------------
DROP TABLE IF EXISTS "public"."part_nc_requirement";
CREATE TABLE "public"."part_nc_requirement" (
  "id" int8 NOT NULL DEFAULT nextval('part_nc_requirement_id_seq'::regclass),
  "part_id" int8 NOT NULL,
  "process_id" int8,
  "operation_id" int8,
  "requirement_type" varchar(30) COLLATE "pg_catalog"."default" NOT NULL,
  "requirement_code" varchar(30) COLLATE "pg_catalog"."default" NOT NULL,
  "required_flag" int2,
  "source_type" varchar(30) COLLATE "pg_catalog"."default",
  "source_code" varchar(50) COLLATE "pg_catalog"."default",
  "source_value" varchar(100) COLLATE "pg_catalog"."default",
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6),
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."part_nc_requirement"."id" IS '主键';
COMMENT ON COLUMN "public"."part_nc_requirement"."part_id" IS '零件ID';
COMMENT ON COLUMN "public"."part_nc_requirement"."process_id" IS '工艺ID';
COMMENT ON COLUMN "public"."part_nc_requirement"."operation_id" IS '工序ID';
COMMENT ON COLUMN "public"."part_nc_requirement"."requirement_type" IS '需求类型';
COMMENT ON COLUMN "public"."part_nc_requirement"."requirement_code" IS '需求编码';
COMMENT ON COLUMN "public"."part_nc_requirement"."required_flag" IS '是否必需（0否 1是）';
COMMENT ON COLUMN "public"."part_nc_requirement"."source_type" IS '来源类型';
COMMENT ON COLUMN "public"."part_nc_requirement"."source_code" IS '来源字段编码';
COMMENT ON COLUMN "public"."part_nc_requirement"."source_value" IS '来源原始值';
COMMENT ON COLUMN "public"."part_nc_requirement"."remark" IS '备注';
COMMENT ON COLUMN "public"."part_nc_requirement"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."part_nc_requirement"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."part_nc_requirement"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."part_nc_requirement"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."part_nc_requirement"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."part_nc_requirement" IS '零件NC需求表';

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
  "status" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."partner"."id" IS 'id';
COMMENT ON COLUMN "public"."partner"."partner_code" IS 'partner code';
COMMENT ON COLUMN "public"."partner"."partner_name" IS 'partner name';
COMMENT ON COLUMN "public"."partner"."partner_type" IS 'partner type';
COMMENT ON COLUMN "public"."partner"."contact_name" IS 'contact name';
COMMENT ON COLUMN "public"."partner"."contact_phone" IS 'contact phone';
COMMENT ON COLUMN "public"."partner"."payment_terms" IS 'payment terms';
COMMENT ON COLUMN "public"."partner"."status" IS 'status';
COMMENT ON COLUMN "public"."partner"."remark" IS 'remark';
COMMENT ON COLUMN "public"."partner"."created_at" IS 'created at';
COMMENT ON COLUMN "public"."partner"."updated_at" IS 'updated at';
COMMENT ON COLUMN "public"."partner"."is_deleted" IS 'is deleted';
COMMENT ON COLUMN "public"."partner"."created_by" IS 'created by';
COMMENT ON COLUMN "public"."partner"."updated_by" IS 'updated by';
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
  "quality_result" varchar(32) COLLATE "pg_catalog"."default",
  "part_margin_actual" numeric(10,3),
  "material_hardness_actual" numeric(10,3),
  "estimated_completion" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) NOT NULL,
  "updated_at" timestamp(6),
  "created_by" int8,
  "delay_start_time" timestamp(6),
  "delay_end_time" timestamp(6),
  "image_urls" text COLLATE "pg_catalog"."default"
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
COMMENT ON COLUMN "public"."procedure_work_report"."quality_result" IS '质量结果';
COMMENT ON COLUMN "public"."procedure_work_report"."part_margin_actual" IS '实际余量';
COMMENT ON COLUMN "public"."procedure_work_report"."material_hardness_actual" IS '实际硬度';
COMMENT ON COLUMN "public"."procedure_work_report"."estimated_completion" IS '预计完成时间';
COMMENT ON COLUMN "public"."procedure_work_report"."remark" IS '备注';
COMMENT ON COLUMN "public"."procedure_work_report"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."procedure_work_report"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."procedure_work_report"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."procedure_work_report"."delay_start_time" IS '误工开始时间';
COMMENT ON COLUMN "public"."procedure_work_report"."delay_end_time" IS '误工结束时间';
COMMENT ON COLUMN "public"."procedure_work_report"."image_urls" IS '现场图片';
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
  "is_deleted" int2 DEFAULT 0,
  "reserve_hours" numeric(10,2)
)
;
COMMENT ON COLUMN "public"."process_operation"."reserve_hours" IS '预留时间(小时)';
COMMENT ON TABLE "public"."process_operation" IS '工艺工序关联表';

-- ----------------------------
-- Table structure for process_operation_face
-- ----------------------------
DROP TABLE IF EXISTS "public"."process_operation_face";
CREATE TABLE "public"."process_operation_face" (
  "id" int8 NOT NULL DEFAULT nextval('process_operation_face_id_seq'::regclass),
  "process_operation_id" int8 NOT NULL,
  "face_code" varchar(10) COLLATE "pg_catalog"."default" NOT NULL,
  "face_name" varchar(50) COLLATE "pg_catalog"."default",
  "sequence" int4,
  "plan_hours" numeric(10,2),
  "reserve_hours" numeric(10,2),
  "requires_program_sheet" int2,
  "program_requirement_code" varchar(30) COLLATE "pg_catalog"."default",
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."process_operation_face"."id" IS 'ID';
COMMENT ON COLUMN "public"."process_operation_face"."process_operation_id" IS 'Process operation ID';
COMMENT ON COLUMN "public"."process_operation_face"."face_code" IS 'Face code';
COMMENT ON COLUMN "public"."process_operation_face"."face_name" IS 'Face name';
COMMENT ON COLUMN "public"."process_operation_face"."sequence" IS 'Sequence';
COMMENT ON COLUMN "public"."process_operation_face"."plan_hours" IS 'Face processing hours';
COMMENT ON COLUMN "public"."process_operation_face"."reserve_hours" IS 'Face reserve hours';
COMMENT ON COLUMN "public"."process_operation_face"."requires_program_sheet" IS 'Requires program sheet';
COMMENT ON COLUMN "public"."process_operation_face"."program_requirement_code" IS 'Program requirement code';
COMMENT ON COLUMN "public"."process_operation_face"."remark" IS 'Remark';
COMMENT ON COLUMN "public"."process_operation_face"."created_at" IS 'Created at';
COMMENT ON COLUMN "public"."process_operation_face"."updated_at" IS 'Updated at';
COMMENT ON COLUMN "public"."process_operation_face"."is_deleted" IS 'Soft delete flag';
COMMENT ON TABLE "public"."process_operation_face" IS '工艺工序面明细表';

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
  "handle_type" varchar(32) COLLATE "pg_catalog"."default",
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
COMMENT ON COLUMN "public"."production_exception"."handle_type" IS '处理类型';
COMMENT ON COLUMN "public"."production_exception"."status" IS '异常状态';
COMMENT ON COLUMN "public"."production_exception"."handler" IS '处理人';
COMMENT ON COLUMN "public"."production_exception"."resolution" IS '处理说明';
COMMENT ON COLUMN "public"."production_exception"."created_at" IS '上报时间';
COMMENT ON COLUMN "public"."production_exception"."closed_at" IS '关闭时间';
COMMENT ON COLUMN "public"."production_exception"."source" IS '来源';
COMMENT ON COLUMN "public"."production_exception"."lastmodified" IS '最后更新时间';
COMMENT ON TABLE "public"."production_exception" IS '生产异常记录表';

-- ----------------------------
-- Table structure for production_exception_machine_fault
-- ----------------------------
DROP TABLE IF EXISTS "public"."production_exception_machine_fault";
CREATE TABLE "public"."production_exception_machine_fault" (
  "id" int8 NOT NULL DEFAULT nextval('production_exception_machine_fault_id_seq'::regclass),
  "exception_id" int4 NOT NULL,
  "resource_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "resource_name" varchar(200) COLLATE "pg_catalog"."default",
  "fault_start_time" timestamp(6) NOT NULL,
  "fault_end_time" timestamp(6) NOT NULL,
  "downtime_minutes" int4,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
)
;
COMMENT ON COLUMN "public"."production_exception_machine_fault"."id" IS '主键';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."exception_id" IS '异常主表ID';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."resource_id" IS '主资源ID';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."resource_name" IS '主资源名称';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."fault_start_time" IS '故障开始时间';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."fault_end_time" IS '故障结束时间';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."downtime_minutes" IS '停机时长（分钟）';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."remark" IS '备注';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."production_exception_machine_fault"."updated_at" IS '更新时间';
COMMENT ON TABLE "public"."production_exception_machine_fault" IS '机台故障异常明细表';

-- ----------------------------
-- Table structure for production_schedule
-- ----------------------------
DROP TABLE IF EXISTS "public"."production_schedule";
CREATE TABLE "public"."production_schedule" (
  "id" int8 NOT NULL DEFAULT nextval('production_schedule_id_seq'::regclass),
  "schedule_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "schedule_date" date NOT NULL,
  "schedule_time" timestamp(6) NOT NULL,
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "total_molds" int4,
  "total_hours" numeric(10,2),
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."production_schedule"."id" IS 'primary key';
COMMENT ON COLUMN "public"."production_schedule"."schedule_no" IS 'schedule no';
COMMENT ON COLUMN "public"."production_schedule"."schedule_date" IS 'schedule date';
COMMENT ON COLUMN "public"."production_schedule"."schedule_time" IS 'schedule time';
COMMENT ON COLUMN "public"."production_schedule"."status" IS 'status';
COMMENT ON COLUMN "public"."production_schedule"."total_molds" IS 'total molds';
COMMENT ON COLUMN "public"."production_schedule"."total_hours" IS 'total hours';
COMMENT ON COLUMN "public"."production_schedule"."remark" IS 'remark';
COMMENT ON COLUMN "public"."production_schedule"."created_by" IS 'created by';
COMMENT ON COLUMN "public"."production_schedule"."created_at" IS 'created at';
COMMENT ON COLUMN "public"."production_schedule"."updated_at" IS 'updated at';
COMMENT ON COLUMN "public"."production_schedule"."is_deleted" IS 'is deleted';
COMMENT ON TABLE "public"."production_schedule" IS '生产计划表';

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
  "priority" int4,
  "planned_start_time" timestamp(6),
  "planned_end_time" timestamp(6),
  "actual_start_time" timestamp(6),
  "actual_end_time" timestamp(6),
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "hours" numeric(10,2),
  "design_change_impact_flag" int2,
  "design_change_impact_note" text COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."production_schedule_detail"."id" IS 'primary key';
COMMENT ON COLUMN "public"."production_schedule_detail"."schedule_id" IS 'schedule id';
COMMENT ON COLUMN "public"."production_schedule_detail"."mold_id" IS 'mold id';
COMMENT ON COLUMN "public"."production_schedule_detail"."mold_no" IS 'mold no';
COMMENT ON COLUMN "public"."production_schedule_detail"."mold_name" IS 'mold name';
COMMENT ON COLUMN "public"."production_schedule_detail"."part_id" IS 'part id';
COMMENT ON COLUMN "public"."production_schedule_detail"."part_no" IS 'part no';
COMMENT ON COLUMN "public"."production_schedule_detail"."part_name" IS 'part name';
COMMENT ON COLUMN "public"."production_schedule_detail"."process_id" IS 'process id';
COMMENT ON COLUMN "public"."production_schedule_detail"."process_name" IS 'process name';
COMMENT ON COLUMN "public"."production_schedule_detail"."operation_id" IS 'operation id';
COMMENT ON COLUMN "public"."production_schedule_detail"."operation_name" IS 'operation name';
COMMENT ON COLUMN "public"."production_schedule_detail"."equipment_id" IS 'equipment id';
COMMENT ON COLUMN "public"."production_schedule_detail"."equipment_name" IS 'equipment name';
COMMENT ON COLUMN "public"."production_schedule_detail"."worker_id" IS 'worker id';
COMMENT ON COLUMN "public"."production_schedule_detail"."worker_name" IS 'worker name';
COMMENT ON COLUMN "public"."production_schedule_detail"."priority" IS 'priority';
COMMENT ON COLUMN "public"."production_schedule_detail"."planned_start_time" IS 'planned start time';
COMMENT ON COLUMN "public"."production_schedule_detail"."planned_end_time" IS 'planned end time';
COMMENT ON COLUMN "public"."production_schedule_detail"."actual_start_time" IS 'actual start time';
COMMENT ON COLUMN "public"."production_schedule_detail"."actual_end_time" IS 'actual end time';
COMMENT ON COLUMN "public"."production_schedule_detail"."status" IS 'status';
COMMENT ON COLUMN "public"."production_schedule_detail"."hours" IS 'hours';
COMMENT ON COLUMN "public"."production_schedule_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."production_schedule_detail"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON COLUMN "public"."production_schedule_detail"."remark" IS 'remark';
COMMENT ON COLUMN "public"."production_schedule_detail"."created_at" IS 'created at';
COMMENT ON COLUMN "public"."production_schedule_detail"."updated_at" IS 'updated at';
COMMENT ON COLUMN "public"."production_schedule_detail"."is_deleted" IS 'is deleted';
COMMENT ON TABLE "public"."production_schedule_detail" IS '生产计划明细表';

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
  "actual_start_date" timestamp(6)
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
  "plan_start_date" timestamp(6),
  "plan_end_date" timestamp(6),
  "actual_start_date" timestamp(6),
  "actual_end_date" timestamp(6),
  "status" int2,
  "progress" int4,
  "sort_order" int4,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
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
-- Table structure for purchase_direct_delivery
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_direct_delivery";
CREATE TABLE "public"."purchase_direct_delivery" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_direct_delivery_id_seq'::regclass),
  "delivery_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "purchase_order_id" int8 NOT NULL,
  "purchase_order_no" varchar(50) COLLATE "pg_catalog"."default",
  "purchase_order_detail_id" int8 NOT NULL,
  "material_supplier_id" int8,
  "material_supplier_name" varchar(200) COLLATE "pg_catalog"."default",
  "outsource_processor_id" int8 NOT NULL,
  "outsource_processor_name" varchar(200) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "part_id" int8,
  "part_name" varchar(100) COLLATE "pg_catalog"."default",
  "material_id" int8,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "delivery_qty" numeric(10,3) DEFAULT 0,
  "processor_confirmed_qty" numeric(10,3) DEFAULT 0,
  "company_confirmed_qty" numeric(10,3) DEFAULT 0,
  "logistics_no" varchar(100) COLLATE "pg_catalog"."default",
  "supplier_delivery_time" timestamp(6),
  "processor_confirm_time" timestamp(6),
  "company_confirm_time" timestamp(6),
  "settlement_basis_flag" int2 DEFAULT 0,
  "exception_flag" int2 DEFAULT 0,
  "exception_remark" varchar(500) COLLATE "pg_catalog"."default",
  "status" varchar(30) COLLATE "pg_catalog"."default" DEFAULT 'shipping'::character varying,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "updated_at" timestamp(6),
  "is_deleted" int2 DEFAULT 0,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."purchase_direct_delivery"."delivery_no" IS 'direct delivery no';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."purchase_order_id" IS 'purchase order id';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."purchase_order_detail_id" IS 'purchase order detail id';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."material_supplier_id" IS 'material supplier id';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."outsource_processor_id" IS 'outsource processor id';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."delivery_qty" IS 'delivered quantity';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."processor_confirmed_qty" IS 'processor confirmed quantity';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."company_confirmed_qty" IS 'company confirmed quantity';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."settlement_basis_flag" IS 'company confirmation can be used for settlement';
COMMENT ON COLUMN "public"."purchase_direct_delivery"."status" IS 'shipping/processor_confirmed/company_confirmed/cancelled';
COMMENT ON TABLE "public"."purchase_direct_delivery" IS 'purchase direct delivery to outsource processor';

-- ----------------------------
-- Table structure for purchase_direct_delivery_confirm
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_direct_delivery_confirm";
CREATE TABLE "public"."purchase_direct_delivery_confirm" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_direct_delivery_confirm_id_seq'::regclass),
  "direct_delivery_id" int8 NOT NULL,
  "confirm_type" varchar(30) COLLATE "pg_catalog"."default" NOT NULL,
  "confirm_qty" numeric(10,3) DEFAULT 0,
  "confirm_user_id" int8,
  "confirm_user" varchar(100) COLLATE "pg_catalog"."default",
  "confirm_time" timestamp(6) DEFAULT CURRENT_TIMESTAMP,
  "exception_flag" int2 DEFAULT 0,
  "exception_remark" varchar(500) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT CURRENT_TIMESTAMP
)
;
COMMENT ON COLUMN "public"."purchase_direct_delivery_confirm"."direct_delivery_id" IS 'direct delivery id';
COMMENT ON COLUMN "public"."purchase_direct_delivery_confirm"."confirm_type" IS 'processor_receive/company_receive';
COMMENT ON COLUMN "public"."purchase_direct_delivery_confirm"."confirm_qty" IS 'confirmed quantity';
COMMENT ON TABLE "public"."purchase_direct_delivery_confirm" IS 'purchase direct delivery confirmation log';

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
  "total_amount" numeric(12,2),
  "status" int2,
  "order_date" timestamp(6),
  "expected_date" timestamp(6),
  "payment_status" int2,
  "payment_amount" numeric(12,2),
  "buyer_id" int8,
  "buyer_name" varchar(50) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
  "contract_id" int8,
  "contract_no" varchar(50) COLLATE "pg_catalog"."default",
  "project_id" int8,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "receive_mode" varchar(30) COLLATE "pg_catalog"."default" DEFAULT 'company_warehouse'::character varying,
  "receive_party_type" varchar(30) COLLATE "pg_catalog"."default" DEFAULT 'company'::character varying,
  "receive_party_id" int8,
  "receive_party_name" varchar(200) COLLATE "pg_catalog"."default",
  "supplier_confirm_status" int2 DEFAULT 0,
  "supplier_confirm_time" timestamp(6),
  "supplier_confirm_user_id" int8,
  "supplier_confirm_user_name" varchar(100) COLLATE "pg_catalog"."default",
  "supplier_confirm_remark" varchar(500) COLLATE "pg_catalog"."default"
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
COMMENT ON COLUMN "public"."purchase_order"."contract_id" IS '合同ID';
COMMENT ON COLUMN "public"."purchase_order"."contract_no" IS '合同编号';
COMMENT ON COLUMN "public"."purchase_order"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."purchase_order"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."purchase_order"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."purchase_order"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."purchase_order"."receive_mode" IS 'receive mode: company_warehouse/direct_to_outsource';
COMMENT ON COLUMN "public"."purchase_order"."receive_party_type" IS 'receive party type: company/outsourcer';
COMMENT ON COLUMN "public"."purchase_order"."receive_party_id" IS 'receive party id';
COMMENT ON COLUMN "public"."purchase_order"."receive_party_name" IS 'receive party name';
COMMENT ON COLUMN "public"."purchase_order"."supplier_confirm_status" IS 'supplier confirm status: 0 pending, 1 accepted, 2 rejected';
COMMENT ON COLUMN "public"."purchase_order"."supplier_confirm_time" IS 'supplier confirm time';
COMMENT ON COLUMN "public"."purchase_order"."supplier_confirm_user_id" IS 'supplier confirm user id';
COMMENT ON COLUMN "public"."purchase_order"."supplier_confirm_user_name" IS 'supplier confirm user name';
COMMENT ON COLUMN "public"."purchase_order"."supplier_confirm_remark" IS 'supplier confirm remark';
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
  "inbound_quantity" numeric(10,3),
  "status" int2,
  "design_change_impact_flag" int2,
  "design_change_impact_note" varchar(500) COLLATE "pg_catalog"."default",
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "quote_id" int8,
  "price_source" varchar(30) COLLATE "pg_catalog"."default",
  "price_snapshot" text COLLATE "pg_catalog"."default",
  "supplier_progress_percent" numeric(5,2) DEFAULT 0,
  "supplier_est_finish_time" timestamp(6),
  "latest_expected_date" timestamp(6),
  "delay_flag" int2 DEFAULT 0,
  "delay_reason" varchar(500) COLLATE "pg_catalog"."default"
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
COMMENT ON COLUMN "public"."purchase_order_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."purchase_order_detail"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON COLUMN "public"."purchase_order_detail"."remark" IS '备注';
COMMENT ON COLUMN "public"."purchase_order_detail"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."purchase_order_detail"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."purchase_order_detail"."supplier_progress_percent" IS 'supplier progress percent';
COMMENT ON COLUMN "public"."purchase_order_detail"."supplier_est_finish_time" IS 'supplier estimated finish time';
COMMENT ON COLUMN "public"."purchase_order_detail"."latest_expected_date" IS 'latest expected arrival date';
COMMENT ON COLUMN "public"."purchase_order_detail"."delay_flag" IS 'delay flag';
COMMENT ON COLUMN "public"."purchase_order_detail"."delay_reason" IS 'delay reason';
COMMENT ON TABLE "public"."purchase_order_detail" IS '采购订单明细表';

-- ----------------------------
-- Table structure for purchase_request
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_request";
CREATE TABLE "public"."purchase_request" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_request_id_seq'::regclass),
  "request_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "request_type" int2,
  "title" varchar(200) COLLATE "pg_catalog"."default",
  "total_amount" numeric(12,2),
  "status" int2,
  "applicant_id" int8,
  "applicant_name" varchar(50) COLLATE "pg_catalog"."default",
  "department" varchar(100) COLLATE "pg_catalog"."default",
  "expected_date" timestamp(6),
  "approval_id" int8,
  "approval_name" varchar(50) COLLATE "pg_catalog"."default",
  "approval_time" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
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
  "ordered_quantity" numeric(10,3),
  "inbound_quantity" numeric(10,3),
  "status" int2,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "created_by" int8,
  "updated_by" int8,
  "design_change_impact_flag" int2 DEFAULT 0,
  "design_change_impact_note" varchar(500) COLLATE "pg_catalog"."default",
  "supplier_id" int8,
  "supplier_name" varchar(200) COLLATE "pg_catalog"."default",
  "quote_id" int8,
  "price_source" varchar(30) COLLATE "pg_catalog"."default",
  "need_inquiry" int2 DEFAULT 0,
  "inquiry_status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'none'::character varying,
  "quote_valid_to" date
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
COMMENT ON COLUMN "public"."purchase_request_detail"."supplier_id" IS '供应商ID';
COMMENT ON COLUMN "public"."purchase_request_detail"."supplier_name" IS '供应商名称';
COMMENT ON TABLE "public"."purchase_request_detail" IS '采购申请明细表';

-- ----------------------------
-- Table structure for purchase_supplier_delivery
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_supplier_delivery";
CREATE TABLE "public"."purchase_supplier_delivery" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_supplier_delivery_id_seq'::regclass),
  "delivery_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "purchase_order_id" int8 NOT NULL,
  "purchase_order_no" varchar(50) COLLATE "pg_catalog"."default",
  "partner_id" int8 NOT NULL,
  "partner_name" varchar(200) COLLATE "pg_catalog"."default",
  "delivery_qty" numeric(10,3),
  "received_qty" numeric(10,3),
  "logistics_no" varchar(100) COLLATE "pg_catalog"."default",
  "delivery_time" timestamp(6),
  "expected_arrival_time" timestamp(6),
  "status" varchar(30) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."id" IS 'primary key';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."delivery_no" IS 'supplier delivery no';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."purchase_order_id" IS 'purchase order id';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."purchase_order_no" IS 'purchase order no';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."partner_id" IS 'supplier partner id';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."partner_name" IS 'supplier partner name';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."delivery_qty" IS 'delivery quantity';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."received_qty" IS 'company received quantity';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."logistics_no" IS 'logistics no';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."delivery_time" IS 'delivery time';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."expected_arrival_time" IS 'expected arrival time';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."status" IS 'shipping/partial_received/received/cancelled';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."remark" IS 'remark';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."created_at" IS 'created at';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."updated_at" IS 'updated at';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."is_deleted" IS 'soft delete flag';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."created_by" IS 'created by';
COMMENT ON COLUMN "public"."purchase_supplier_delivery"."updated_by" IS 'updated by';
COMMENT ON TABLE "public"."purchase_supplier_delivery" IS 'supplier delivery to company warehouse';

-- ----------------------------
-- Table structure for purchase_supplier_delivery_detail
-- ----------------------------
DROP TABLE IF EXISTS "public"."purchase_supplier_delivery_detail";
CREATE TABLE "public"."purchase_supplier_delivery_detail" (
  "id" int8 NOT NULL DEFAULT nextval('purchase_supplier_delivery_detail_id_seq'::regclass),
  "delivery_id" int8 NOT NULL,
  "delivery_no" varchar(50) COLLATE "pg_catalog"."default",
  "purchase_order_id" int8 NOT NULL,
  "purchase_order_no" varchar(50) COLLATE "pg_catalog"."default",
  "purchase_order_detail_id" int8 NOT NULL,
  "material_id" int8,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "delivery_qty" numeric(10,3),
  "received_qty" numeric(10,3),
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6)
)
;
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."id" IS 'primary key';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."delivery_id" IS 'supplier delivery id';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."delivery_no" IS 'delivery no';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."purchase_order_id" IS 'purchase order id';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."purchase_order_no" IS 'purchase order no';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."purchase_order_detail_id" IS 'purchase order detail id';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."material_id" IS 'material id';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."material_no" IS 'material no';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."material_name" IS 'material name';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."specification" IS 'specification';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."unit" IS 'unit';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."delivery_qty" IS 'delivery quantity';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."received_qty" IS 'company received quantity';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."remark" IS 'remark';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."created_at" IS 'created at';
COMMENT ON COLUMN "public"."purchase_supplier_delivery_detail"."updated_at" IS 'updated at';
COMMENT ON TABLE "public"."purchase_supplier_delivery_detail" IS 'supplier delivery detail';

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
  "status" int2 NOT NULL,
  "sign_status" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6) NOT NULL,
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."quality_agreement"."id" IS '主键';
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
  "process_id" varchar(50) COLLATE "pg_catalog"."default",
  "operation_id" int8,
  "source_type" varchar(30) COLLATE "pg_catalog"."default",
  "source_id" int8,
  "abnormal_stage" int2 NOT NULL,
  "abnormal_type" varchar(100) COLLATE "pg_catalog"."default",
  "abnormal_desc" text COLLATE "pg_catalog"."default" NOT NULL,
  "evidence_files" text COLLATE "pg_catalog"."default",
  "priority" int2,
  "repair_level" int2,
  "status" int2,
  "flow_type" varchar(50) COLLATE "pg_catalog"."default",
  "current_node" varchar(50) COLLATE "pg_catalog"."default",
  "overdue_level" int2,
  "responsible_dept_id" int8,
  "responsible_user_id" int8,
  "assist_dept_ids" varchar(500) COLLATE "pg_catalog"."default",
  "submit_time" timestamp(6),
  "plan_deadline" timestamp(6),
  "actual_finish_time" timestamp(6),
  "accept_time" timestamp(6),
  "is_schedule_locked" int2,
  "schedule_handle_type" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "close_reason" varchar(500) COLLATE "pg_catalog"."default",
  "closed_at" timestamp(6),
  "archived_at" timestamp(6),
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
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
COMMENT ON COLUMN "public"."repair_order"."process_id" IS 'Process id';
COMMENT ON COLUMN "public"."repair_order"."operation_id" IS 'Operation id';
COMMENT ON COLUMN "public"."repair_order"."source_type" IS 'Source type';
COMMENT ON COLUMN "public"."repair_order"."source_id" IS 'Source id';
COMMENT ON COLUMN "public"."repair_order"."abnormal_stage" IS '异常环节：1-设计异常，2-采购异常，3-加工异常，4-组装异常，5-试模异常，6-制程改善';
COMMENT ON COLUMN "public"."repair_order"."abnormal_type" IS '异常细分类';
COMMENT ON COLUMN "public"."repair_order"."abnormal_desc" IS '异常描述';
COMMENT ON COLUMN "public"."repair_order"."evidence_files" IS '异常举证附件';
COMMENT ON COLUMN "public"."repair_order"."priority" IS '优先级：1-普通，2-紧急，3-特急';
COMMENT ON COLUMN "public"."repair_order"."repair_level" IS '整修复杂度：1-简易，2-复杂';
COMMENT ON COLUMN "public"."repair_order"."status" IS '状态：1-草稿，2-待审批，3-整改中，4-待验收，5-已完成，6-已关闭';
COMMENT ON COLUMN "public"."repair_order"."flow_type" IS 'Flow type';
COMMENT ON COLUMN "public"."repair_order"."current_node" IS 'Current node';
COMMENT ON COLUMN "public"."repair_order"."overdue_level" IS 'Overdue level';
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
COMMENT ON COLUMN "public"."repair_order"."close_reason" IS 'Close reason';
COMMENT ON COLUMN "public"."repair_order"."closed_at" IS 'Closed at';
COMMENT ON COLUMN "public"."repair_order"."archived_at" IS 'Archived at';
COMMENT ON COLUMN "public"."repair_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."repair_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."repair_order"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."repair_order"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."repair_order"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."repair_order"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "public"."repair_order"."design_change_impact_note" IS '设计变更影响说明';
COMMENT ON TABLE "public"."repair_order" IS '整修单主数据表';

-- ----------------------------
-- Table structure for repair_order_acceptance
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_acceptance";
CREATE TABLE "public"."repair_order_acceptance" (
  "id" int8 NOT NULL DEFAULT nextval('repair_order_acceptance_id_seq'::regclass),
  "repair_order_id" int8 NOT NULL,
  "acceptance_type" int2 NOT NULL,
  "acceptance_result" int2 NOT NULL,
  "acceptance_comment" varchar(1000) COLLATE "pg_catalog"."default",
  "accepter_id" int8,
  "accepter_name" varchar(100) COLLATE "pg_catalog"."default",
  "accepted_at" timestamp(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."repair_order_acceptance"."acceptance_result" IS '1-pass 2-return';
COMMENT ON TABLE "public"."repair_order_acceptance" IS '整修单验收记录表';

-- ----------------------------
-- Table structure for repair_order_action_log
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_action_log";
CREATE TABLE "public"."repair_order_action_log" (
  "id" int8 NOT NULL DEFAULT nextval('repair_order_action_log_id_seq'::regclass),
  "repair_order_id" int8 NOT NULL,
  "action_code" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "action_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "from_status" int2,
  "to_status" int2,
  "action_content" text COLLATE "pg_catalog"."default",
  "attachments" text COLLATE "pg_catalog"."default",
  "operator_id" int8,
  "operator_name" varchar(100) COLLATE "pg_catalog"."default",
  "operator_dept_id" int8,
  "created_at" timestamp(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."repair_order_action_log"."attachments" IS '附件列表，多个用逗号分隔';
COMMENT ON TABLE "public"."repair_order_action_log" IS '整修单操作日志表';

-- ----------------------------
-- Table structure for repair_order_plan
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_plan";
CREATE TABLE "public"."repair_order_plan" (
  "id" int8 NOT NULL DEFAULT nextval('repair_order_plan_id_seq'::regclass),
  "repair_order_id" int8 NOT NULL,
  "plan_version" int4 NOT NULL,
  "plan_title" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "plan_content" text COLLATE "pg_catalog"."default" NOT NULL,
  "estimated_hours" numeric(10,2),
  "estimated_finish_time" timestamp(6),
  "need_reschedule" int2 NOT NULL,
  "schedule_impact_level" int2 NOT NULL,
  "review_status" int2 NOT NULL,
  "is_current" int2 NOT NULL,
  "submit_by" int8,
  "submit_by_name" varchar(100) COLLATE "pg_catalog"."default",
  "submit_time" timestamp(6),
  "review_time" timestamp(6),
  "review_comment" varchar(1000) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."repair_order_plan"."review_status" IS '1-pending 2-approved 3-rejected';
COMMENT ON TABLE "public"."repair_order_plan" IS '整修单维修方案表';

-- ----------------------------
-- Table structure for repair_order_progress
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_progress";
CREATE TABLE "public"."repair_order_progress" (
  "id" int8 NOT NULL DEFAULT nextval('repair_order_progress_id_seq'::regclass),
  "repair_order_id" int8 NOT NULL,
  "progress_stage" varchar(50) COLLATE "pg_catalog"."default",
  "progress_percent" int2,
  "action_desc" text COLLATE "pg_catalog"."default" NOT NULL,
  "used_material" varchar(500) COLLATE "pg_catalog"."default",
  "used_tool" varchar(500) COLLATE "pg_catalog"."default",
  "reported_hours" numeric(10,2),
  "report_user_id" int8,
  "report_user_name" varchar(100) COLLATE "pg_catalog"."default",
  "report_time" timestamp(6) NOT NULL,
  "attachments" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."repair_order_progress"."attachments" IS '附件列表，多个用逗号分隔';
COMMENT ON TABLE "public"."repair_order_progress" IS '整修单进度反馈表';

-- ----------------------------
-- Table structure for repair_order_review
-- ----------------------------
DROP TABLE IF EXISTS "public"."repair_order_review";
CREATE TABLE "public"."repair_order_review" (
  "id" int8 NOT NULL DEFAULT nextval('repair_order_review_id_seq'::regclass),
  "repair_order_id" int8 NOT NULL,
  "review_type" int2 NOT NULL,
  "review_node" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "reviewer_id" int8,
  "reviewer_name" varchar(100) COLLATE "pg_catalog"."default",
  "review_result" int2 NOT NULL,
  "review_comment" varchar(1000) COLLATE "pg_catalog"."default",
  "reviewed_at" timestamp(6) NOT NULL
)
;
COMMENT ON COLUMN "public"."repair_order_review"."review_type" IS '1-approval 2-plan review 3-close review';
COMMENT ON COLUMN "public"."repair_order_review"."review_result" IS '1-pass 2-return 3-reject';
COMMENT ON TABLE "public"."repair_order_review" IS '整修单审核记录表';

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
  "maxearly" interval(6),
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
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "machine_precision" varchar COLLATE "pg_catalog"."default",
  "machine_status" varchar COLLATE "pg_catalog"."default",
  "machine_type" varchar COLLATE "pg_catalog"."default",
  "maintenance_date" date,
  "rated_capacity_hours" numeric(15,6),
  "workshop" varchar COLLATE "pg_catalog"."default",
  "overloadcount" int4,
  "capacity" int4 DEFAULT 1,
  "min_run_time" int4,
  "max_start_stop" int4,
  "hourly_rate" numeric(10,2),
  "brand" varchar(100) COLLATE "pg_catalog"."default",
  "machine_stroke" varchar(100) COLLATE "pg_catalog"."default",
  "equipment_model" varchar(100) COLLATE "pg_catalog"."default",
  "commission_date" varchar(50) COLLATE "pg_catalog"."default",
  "machining_precision" float8,
  "system_software" varchar(100) COLLATE "pg_catalog"."default",
  "part_size_range" varchar(255) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "capacity_text" varchar(100) COLLATE "pg_catalog"."default",
  "part_size_mode" varchar(16) COLLATE "pg_catalog"."default",
  "min_length" numeric,
  "max_length" numeric,
  "min_width" numeric,
  "max_width" numeric,
  "min_height" numeric,
  "max_height" numeric,
  "max_diameter" numeric,
  "max_radius" numeric,
  "size_unit" varchar(16) COLLATE "pg_catalog"."default",
  "maintenance_start" timestamptz(6),
  "maintenance_end" timestamptz(6)
)
;
COMMENT ON COLUMN "public"."resource"."part_size_mode" IS '????????: LW/LWH/D/R/NA';
COMMENT ON COLUMN "public"."resource"."min_length" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."max_length" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."min_width" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."max_width" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."min_height" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."max_height" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."max_diameter" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."max_radius" IS '????(mm)';
COMMENT ON COLUMN "public"."resource"."size_unit" IS '????';
COMMENT ON TABLE "public"."resource" IS '主资源表';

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
COMMENT ON TABLE "public"."resourceskill" IS '资源技能关联表';

-- ----------------------------
-- Table structure for resourceskill_copy1
-- ----------------------------
DROP TABLE IF EXISTS "public"."resourceskill_copy1";
CREATE TABLE "public"."resourceskill_copy1" (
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
COMMENT ON COLUMN "public"."resourceskill_copy1"."id" IS 'id';
COMMENT ON COLUMN "public"."resourceskill_copy1"."resource_id" IS 'resource id';
COMMENT ON COLUMN "public"."resourceskill_copy1"."skill_id" IS 'skill id';
COMMENT ON COLUMN "public"."resourceskill_copy1"."priority" IS 'priority';
COMMENT ON COLUMN "public"."resourceskill_copy1"."effective_start" IS 'effective start';
COMMENT ON COLUMN "public"."resourceskill_copy1"."effective_end" IS 'effective end';
COMMENT ON COLUMN "public"."resourceskill_copy1"."source" IS 'source';
COMMENT ON COLUMN "public"."resourceskill_copy1"."lastmodified" IS 'last modified';
COMMENT ON TABLE "public"."resourceskill_copy1" IS '资源技能关联表备份1';

-- ----------------------------
-- Table structure for resourceskill_copy2
-- ----------------------------
DROP TABLE IF EXISTS "public"."resourceskill_copy2";
CREATE TABLE "public"."resourceskill_copy2" (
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
COMMENT ON COLUMN "public"."resourceskill_copy2"."id" IS 'id';
COMMENT ON COLUMN "public"."resourceskill_copy2"."resource_id" IS 'resource id';
COMMENT ON COLUMN "public"."resourceskill_copy2"."skill_id" IS 'skill id';
COMMENT ON COLUMN "public"."resourceskill_copy2"."priority" IS 'priority';
COMMENT ON COLUMN "public"."resourceskill_copy2"."effective_start" IS 'effective start';
COMMENT ON COLUMN "public"."resourceskill_copy2"."effective_end" IS 'effective end';
COMMENT ON COLUMN "public"."resourceskill_copy2"."source" IS 'source';
COMMENT ON COLUMN "public"."resourceskill_copy2"."lastmodified" IS 'last modified';
COMMENT ON TABLE "public"."resourceskill_copy2" IS '资源技能关联表备份2';

-- ----------------------------
-- Table structure for schedule_trigger_event
-- ----------------------------
DROP TABLE IF EXISTS "public"."schedule_trigger_event";
CREATE TABLE "public"."schedule_trigger_event" (
  "id" int8 NOT NULL DEFAULT nextval('schedule_trigger_event_id_seq'::regclass),
  "event_type" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "source_type" varchar(50) COLLATE "pg_catalog"."default",
  "source_id" int8,
  "source_no" varchar(50) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "remark" text COLLATE "pg_catalog"."default",
  "handled_by" int8,
  "handled_at" timestamp(6),
  "handled_remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6),
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON COLUMN "public"."schedule_trigger_event"."id" IS '主键';
COMMENT ON COLUMN "public"."schedule_trigger_event"."event_type" IS '事件类型';
COMMENT ON COLUMN "public"."schedule_trigger_event"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."schedule_trigger_event"."mold_no" IS '模具编号';
COMMENT ON COLUMN "public"."schedule_trigger_event"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."schedule_trigger_event"."source_type" IS '来源类型';
COMMENT ON COLUMN "public"."schedule_trigger_event"."source_id" IS '来源单据ID';
COMMENT ON COLUMN "public"."schedule_trigger_event"."source_no" IS '来源单据编号';
COMMENT ON COLUMN "public"."schedule_trigger_event"."status" IS '状态：pending/handled/ignored';
COMMENT ON COLUMN "public"."schedule_trigger_event"."remark" IS '说明';
COMMENT ON COLUMN "public"."schedule_trigger_event"."handled_by" IS '处理人';
COMMENT ON COLUMN "public"."schedule_trigger_event"."handled_at" IS '处理时间';
COMMENT ON COLUMN "public"."schedule_trigger_event"."handled_remark" IS '处理说明';
COMMENT ON COLUMN "public"."schedule_trigger_event"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."schedule_trigger_event"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."schedule_trigger_event"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."schedule_trigger_event"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."schedule_trigger_event"."is_deleted" IS '软删除标记';
COMMENT ON TABLE "public"."schedule_trigger_event" IS '排产触发事件表';

-- ----------------------------
-- Table structure for scheduling_chat_session
-- ----------------------------
DROP TABLE IF EXISTS "public"."scheduling_chat_session";
CREATE TABLE "public"."scheduling_chat_session" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "session_id" uuid NOT NULL,
  "title" varchar(200) COLLATE "pg_catalog"."default" NOT NULL,
  "messages" jsonb NOT NULL,
  "created_at" timestamptz(6) NOT NULL,
  "user_id" int4
)
;
COMMENT ON TABLE "public"."scheduling_chat_session" IS '排程聊天会话表';

-- ----------------------------
-- Table structure for scheduling_constraint
-- ----------------------------
DROP TABLE IF EXISTS "public"."scheduling_constraint";
CREATE TABLE "public"."scheduling_constraint" (
  "constraint_id" int4 NOT NULL DEFAULT nextval('scheduling_constraint_constraint_id_seq'::regclass),
  "name" varchar(255) COLLATE "pg_catalog"."default",
  "type" varchar(100) COLLATE "pg_catalog"."default",
  "priority" int4 DEFAULT 2,
  "is_hard" bool DEFAULT true,
  "description" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."scheduling_constraint" IS '排程约束规则表';

-- ----------------------------
-- Table structure for scheduling_event
-- ----------------------------
DROP TABLE IF EXISTS "public"."scheduling_event";
CREATE TABLE "public"."scheduling_event" (
  "source" varchar(300) COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL DEFAULT now(),
  "event_id" int8 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 9223372036854775807
START 1
CACHE 1
),
  "event_type" varchar(120) COLLATE "pg_catalog"."default" NOT NULL,
  "scope_type" varchar(60) COLLATE "pg_catalog"."default" NOT NULL DEFAULT ''::character varying,
  "scope_key" varchar(300) COLLATE "pg_catalog"."default" NOT NULL DEFAULT ''::character varying,
  "plan_version" timestamptz(6),
  "payload" jsonb NOT NULL DEFAULT '{}'::jsonb,
  "actor" varchar(150) COLLATE "pg_catalog"."default" NOT NULL DEFAULT ''::character varying,
  "created_at" timestamptz(6) NOT NULL DEFAULT now(),
  "database_alias" varchar(60) COLLATE "pg_catalog"."default" NOT NULL DEFAULT ''::character varying
)
;
COMMENT ON TABLE "public"."scheduling_event" IS '排程事件记录表';

-- ----------------------------
-- Table structure for setup_execution
-- ----------------------------
DROP TABLE IF EXISTS "public"."setup_execution";
CREATE TABLE "public"."setup_execution" (
  "execution_id" int8 NOT NULL DEFAULT nextval('setup_execution_execution_id_seq'::regclass),
  "equipment_id" varchar(32) COLLATE "pg_catalog"."default",
  "setup_type_id" int4,
  "start_time" timestamp(6),
  "end_time" timestamp(6),
  "duration" int4,
  "status" varchar(50) COLLATE "pg_catalog"."default" DEFAULT 'pending'::character varying,
  "operator" varchar(255) COLLATE "pg_catalog"."default",
  "notes" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."setup_execution"."execution_id" IS '主键';
COMMENT ON COLUMN "public"."setup_execution"."equipment_id" IS '设备编码';
COMMENT ON COLUMN "public"."setup_execution"."setup_type_id" IS '换型类型ID';
COMMENT ON COLUMN "public"."setup_execution"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."setup_execution"."end_time" IS '结束时间';
COMMENT ON COLUMN "public"."setup_execution"."duration" IS '执行时长(分钟)';
COMMENT ON COLUMN "public"."setup_execution"."status" IS '执行状态';
COMMENT ON COLUMN "public"."setup_execution"."operator" IS '执行人';
COMMENT ON COLUMN "public"."setup_execution"."notes" IS '备注';
COMMENT ON TABLE "public"."setup_execution" IS '换型执行记录';

-- ----------------------------
-- Table structure for setup_type
-- ----------------------------
DROP TABLE IF EXISTS "public"."setup_type";
CREATE TABLE "public"."setup_type" (
  "setup_type_id" int4 NOT NULL DEFAULT nextval('setup_type_setup_type_id_seq'::regclass),
  "name" varchar(255) COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "standard_time" int4
)
;
COMMENT ON COLUMN "public"."setup_type"."setup_type_id" IS '主键';
COMMENT ON COLUMN "public"."setup_type"."name" IS '换型类型名称';
COMMENT ON COLUMN "public"."setup_type"."description" IS '换型类型说明';
COMMENT ON COLUMN "public"."setup_type"."standard_time" IS '标准时长(分钟)';
COMMENT ON TABLE "public"."setup_type" IS '换型类型';

-- ----------------------------
-- Table structure for setupmatrix
-- ----------------------------
DROP TABLE IF EXISTS "public"."setupmatrix";
CREATE TABLE "public"."setupmatrix" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL
)
;
COMMENT ON TABLE "public"."setupmatrix" IS '换线矩阵表';

-- ----------------------------
-- Table structure for setuprule
-- ----------------------------
DROP TABLE IF EXISTS "public"."setuprule";
CREATE TABLE "public"."setuprule" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "setupmatrix_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "priority" int4 NOT NULL,
  "fromsetup" varchar COLLATE "pg_catalog"."default",
  "tosetup" varchar COLLATE "pg_catalog"."default",
  "duration" interval(6),
  "cost" numeric(20,8),
  "resource_id" varchar COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."setuprule" IS '换线矩阵规则表';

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
COMMENT ON TABLE "public"."skill" IS '技能定义表';

-- ----------------------------
-- Table structure for suboperation
-- ----------------------------
DROP TABLE IF EXISTS "public"."suboperation";
CREATE TABLE "public"."suboperation" (
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "id" int4 NOT NULL GENERATED BY DEFAULT AS IDENTITY (
INCREMENT 1
MINVALUE  1
MAXVALUE 2147483647
START 1
CACHE 1
),
  "operation_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "priority" int4 NOT NULL,
  "suboperation_id" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "effective_start" timestamptz(6),
  "effective_end" timestamptz(6)
)
;
COMMENT ON TABLE "public"."suboperation" IS '子工序关联表';

-- ----------------------------
-- Table structure for supplier
-- ----------------------------
DROP TABLE IF EXISTS "public"."supplier";
CREATE TABLE "public"."supplier" (
  "lft" int4,
  "rght" int4,
  "lvl" int4,
  "name" varchar COLLATE "pg_catalog"."default" NOT NULL,
  "owner_id" varchar COLLATE "pg_catalog"."default",
  "source" varchar COLLATE "pg_catalog"."default",
  "lastmodified" timestamptz(6) NOT NULL,
  "description" varchar COLLATE "pg_catalog"."default",
  "category" varchar COLLATE "pg_catalog"."default",
  "subcategory" varchar COLLATE "pg_catalog"."default",
  "available_id" varchar COLLATE "pg_catalog"."default",
  "outsource_processes" varchar COLLATE "pg_catalog"."default",
  "daily_capacity" numeric(15,6),
  "standard_cycle_days" int4,
  "quality_rating" varchar COLLATE "pg_catalog"."default"
)
;
COMMENT ON TABLE "public"."supplier" IS '供应商表';

-- ----------------------------
-- Table structure for supplier_material_quote
-- ----------------------------
DROP TABLE IF EXISTS "public"."supplier_material_quote";
CREATE TABLE "public"."supplier_material_quote" (
  "id" int8 NOT NULL DEFAULT nextval('supplier_material_quote_id_seq'::regclass),
  "partner_id" int8 NOT NULL,
  "partner_name" varchar(200) COLLATE "pg_catalog"."default",
  "material_id" int8 NOT NULL,
  "material_no" varchar(50) COLLATE "pg_catalog"."default",
  "material_name" varchar(200) COLLATE "pg_catalog"."default",
  "specification" varchar(200) COLLATE "pg_catalog"."default",
  "unit" varchar(20) COLLATE "pg_catalog"."default",
  "price" numeric(12,2) NOT NULL,
  "tax_rate" numeric(5,2),
  "currency" varchar(10) COLLATE "pg_catalog"."default" DEFAULT 'CNY'::character varying,
  "moq" numeric(10,3),
  "lead_time_days" int4,
  "valid_from" date,
  "valid_to" date,
  "is_default" int2 DEFAULT 0,
  "source" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'manual'::character varying,
  "status" varchar(20) COLLATE "pg_catalog"."default" DEFAULT 'active'::character varying,
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT now(),
  "updated_at" timestamp(6),
  "created_by" int8,
  "updated_by" int8,
  "is_deleted" int2 DEFAULT 0
)
;

-- ----------------------------
-- Table structure for sys_config
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_config";
CREATE TABLE "public"."sys_config" (
  "config_id" int4 NOT NULL DEFAULT nextval('sys_config_config_id_seq'::regclass),
  "config_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "config_key" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "config_value" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "config_type" char(1) COLLATE "pg_catalog"."default" DEFAULT 'N'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
  "parent_id" int8 DEFAULT '0'::bigint,
  "ancestors" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "dept_name" varchar(30) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "order_num" int4 DEFAULT 0,
  "leader" varchar(20) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "phone" varchar(11) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "email" varchar(50) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "del_flag" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6)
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
  "dict_label" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "dict_value" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "dict_type" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "css_class" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "list_class" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "is_default" char(1) COLLATE "pg_catalog"."default" DEFAULT 'N'::bpchar,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
  "dict_name" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "dict_type" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
  "job_name" varchar(64) COLLATE "pg_catalog"."default" NOT NULL DEFAULT ''''''::character varying,
  "job_group" varchar(64) COLLATE "pg_catalog"."default" NOT NULL DEFAULT 'default'::character varying,
  "job_executor" varchar(64) COLLATE "pg_catalog"."default" DEFAULT 'default'::character varying,
  "invoke_target" varchar(500) COLLATE "pg_catalog"."default" NOT NULL,
  "job_args" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "job_kwargs" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "cron_expression" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "misfire_policy" varchar(20) COLLATE "pg_catalog"."default" DEFAULT '3'::character varying,
  "concurrent" char(1) COLLATE "pg_catalog"."default" DEFAULT '1'::bpchar,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying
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
  "job_args" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "job_kwargs" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "job_trigger" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "job_message" varchar(500) COLLATE "pg_catalog"."default",
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "exception_info" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6)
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
  "user_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "ipaddr" varchar(128) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "login_location" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "browser" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "os" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "msg" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "login_time" timestamp(6)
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
  "parent_id" int8 DEFAULT '0'::bigint,
  "order_num" int4 DEFAULT 0,
  "path" varchar(200) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "component" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "query" varchar(255) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "route_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "is_frame" int4 DEFAULT 1,
  "is_cache" int4 DEFAULT 0,
  "menu_type" char(1) COLLATE "pg_catalog"."default" DEFAULT ''''''::bpchar,
  "visible" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "perms" varchar(100) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "icon" varchar(100) COLLATE "pg_catalog"."default" DEFAULT '#'::character varying,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying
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
-- Table structure for sys_notice
-- ----------------------------
DROP TABLE IF EXISTS "public"."sys_notice";
CREATE TABLE "public"."sys_notice" (
  "notice_id" int4 NOT NULL DEFAULT nextval('sys_notice_notice_id_seq'::regclass),
  "notice_title" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "notice_type" char(1) COLLATE "pg_catalog"."default" NOT NULL,
  "notice_content" bytea,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
  "title" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "business_type" int4 DEFAULT 0,
  "method" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "request_method" varchar(10) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "operator_type" int4 DEFAULT 0,
  "oper_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "dept_name" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "oper_url" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "oper_ip" varchar(128) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "oper_location" varchar(255) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "oper_param" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "json_result" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "status" int4 DEFAULT 0,
  "error_msg" varchar(2000) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "oper_time" timestamp(6),
  "cost_time" int8 DEFAULT '0'::bigint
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
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
  "menu_check_strictly" int2 DEFAULT '1'::smallint,
  "dept_check_strictly" int2 DEFAULT '1'::smallint,
  "status" char(1) COLLATE "pg_catalog"."default" NOT NULL,
  "del_flag" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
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
  "email" varchar(50) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "phonenumber" varchar(11) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "sex" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "avatar" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "password" varchar(100) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "status" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "del_flag" char(1) COLLATE "pg_catalog"."default" DEFAULT '0'::bpchar,
  "login_ip" varchar(128) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "login_date" timestamp(6),
  "pwd_update_date" timestamp(6),
  "create_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "create_time" timestamp(6),
  "update_by" varchar(64) COLLATE "pg_catalog"."default" DEFAULT ''''''::character varying,
  "update_time" timestamp(6),
  "remark" varchar(500) COLLATE "pg_catalog"."default" DEFAULT NULL::character varying,
  "partner_id" int8,
  "partner_name" varchar(200) COLLATE "pg_catalog"."default"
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
COMMENT ON COLUMN "public"."sys_user"."partner_id" IS 'bound partner id for supplier portal';
COMMENT ON COLUMN "public"."sys_user"."partner_name" IS 'bound partner name for supplier portal';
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
-- Table structure for tooling_adaptation
-- ----------------------------
DROP TABLE IF EXISTS "public"."tooling_adaptation";
CREATE TABLE "public"."tooling_adaptation" (
  "adaptation_id" int8 NOT NULL DEFAULT nextval('tooling_adaptation_adaptation_id_seq'::regclass),
  "resource_id" int8,
  "equipment_id" varchar(32) COLLATE "pg_catalog"."default",
  "min_part_size" numeric,
  "max_part_size" numeric,
  "size_unit" varchar(50) COLLATE "pg_catalog"."default",
  "is_compatible" bool DEFAULT true,
  "notes" text COLLATE "pg_catalog"."default"
)
;
COMMENT ON COLUMN "public"."tooling_adaptation"."adaptation_id" IS '主键';
COMMENT ON COLUMN "public"."tooling_adaptation"."resource_id" IS '适配档案关联ID';
COMMENT ON COLUMN "public"."tooling_adaptation"."equipment_id" IS '设备编码';
COMMENT ON COLUMN "public"."tooling_adaptation"."min_part_size" IS '最小适配尺寸';
COMMENT ON COLUMN "public"."tooling_adaptation"."max_part_size" IS '最大适配尺寸';
COMMENT ON COLUMN "public"."tooling_adaptation"."size_unit" IS '尺寸单位';
COMMENT ON COLUMN "public"."tooling_adaptation"."is_compatible" IS '是否兼容';
COMMENT ON COLUMN "public"."tooling_adaptation"."notes" IS '备注';
COMMENT ON TABLE "public"."tooling_adaptation" IS '设备刀具适配档案';

-- ----------------------------
-- Table structure for tooling_library
-- ----------------------------
DROP TABLE IF EXISTS "public"."tooling_library";
CREATE TABLE "public"."tooling_library" (
  "tool_id" int8 NOT NULL DEFAULT nextval('tooling_library_tool_id_seq'::regclass),
  "tool_code" varchar(40) COLLATE "pg_catalog"."default" NOT NULL,
  "tool_name" varchar(120) COLLATE "pg_catalog"."default" NOT NULL,
  "tool_category" varchar(60) COLLATE "pg_catalog"."default" NOT NULL,
  "tool_type" varchar(80) COLLATE "pg_catalog"."default" NOT NULL,
  "specification" varchar(120) COLLATE "pg_catalog"."default",
  "material" varchar(80) COLLATE "pg_catalog"."default",
  "brand" varchar(80) COLLATE "pg_catalog"."default",
  "applicable_machine" varchar(160) COLLATE "pg_catalog"."default",
  "tool_status" varchar(30) COLLATE "pg_catalog"."default" NOT NULL DEFAULT '在库'::character varying,
  "quantity" int4 NOT NULL DEFAULT 1,
  "safety_stock" int4 NOT NULL DEFAULT 0,
  "notes" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) NOT NULL DEFAULT now(),
  "lastmodified" timestamp(6) NOT NULL DEFAULT now()
)
;
COMMENT ON COLUMN "public"."tooling_library"."tool_id" IS '主键';
COMMENT ON COLUMN "public"."tooling_library"."tool_code" IS '刀具编码';
COMMENT ON COLUMN "public"."tooling_library"."tool_name" IS '刀具名称';
COMMENT ON COLUMN "public"."tooling_library"."tool_category" IS '刀具种类';
COMMENT ON COLUMN "public"."tooling_library"."tool_type" IS '刀型';
COMMENT ON COLUMN "public"."tooling_library"."specification" IS '规格';
COMMENT ON COLUMN "public"."tooling_library"."material" IS '材质';
COMMENT ON COLUMN "public"."tooling_library"."brand" IS '品牌';
COMMENT ON COLUMN "public"."tooling_library"."applicable_machine" IS '适用设备';
COMMENT ON COLUMN "public"."tooling_library"."tool_status" IS '库存状态';
COMMENT ON COLUMN "public"."tooling_library"."quantity" IS '当前库存';
COMMENT ON COLUMN "public"."tooling_library"."safety_stock" IS '安全库存';
COMMENT ON COLUMN "public"."tooling_library"."notes" IS '备注';
COMMENT ON COLUMN "public"."tooling_library"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."tooling_library"."lastmodified" IS '最后修改时间';
COMMENT ON TABLE "public"."tooling_library" IS '刀具基础台账';

-- ----------------------------
-- Table structure for tooling_temperature
-- ----------------------------
DROP TABLE IF EXISTS "public"."tooling_temperature";
CREATE TABLE "public"."tooling_temperature" (
  "temperature_id" int8 NOT NULL DEFAULT nextval('tooling_temperature_temperature_id_seq'::regclass),
  "resource_id" int8,
  "preheat_time" int4,
  "cooling_time" int4,
  "min_temperature" numeric,
  "max_temperature" numeric
)
;
COMMENT ON COLUMN "public"."tooling_temperature"."temperature_id" IS '主键';
COMMENT ON COLUMN "public"."tooling_temperature"."resource_id" IS '适配档案关联ID';
COMMENT ON COLUMN "public"."tooling_temperature"."preheat_time" IS '预热时长(分钟)';
COMMENT ON COLUMN "public"."tooling_temperature"."cooling_time" IS '冷却时长(分钟)';
COMMENT ON COLUMN "public"."tooling_temperature"."min_temperature" IS '最低温度';
COMMENT ON COLUMN "public"."tooling_temperature"."max_temperature" IS '最高温度';
COMMENT ON TABLE "public"."tooling_temperature" IS '设备温控档案';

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
-- Table structure for user_work_time
-- ----------------------------
DROP TABLE IF EXISTS "public"."user_work_time";
CREATE TABLE "public"."user_work_time" (
  "id" int8 NOT NULL DEFAULT nextval('user_work_time_id_seq'::regclass),
  "user_id" int8 NOT NULL,
  "work_date" date NOT NULL,
  "start_time" time(6) NOT NULL,
  "end_time" time(6) NOT NULL,
  "shift_type" varchar(50) COLLATE "pg_catalog"."default",
  "status" char(1) COLLATE "pg_catalog"."default",
  "remark" varchar(500) COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6) NOT NULL,
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "end_date" date
)
;
COMMENT ON COLUMN "public"."user_work_time"."id" IS '主键';
COMMENT ON COLUMN "public"."user_work_time"."user_id" IS '用户ID';
COMMENT ON COLUMN "public"."user_work_time"."work_date" IS '工作日期';
COMMENT ON COLUMN "public"."user_work_time"."start_time" IS '开始时间';
COMMENT ON COLUMN "public"."user_work_time"."end_time" IS '结束时间';
COMMENT ON COLUMN "public"."user_work_time"."shift_type" IS '班次类型';
COMMENT ON COLUMN "public"."user_work_time"."status" IS '状态（0正常 1停用）';
COMMENT ON COLUMN "public"."user_work_time"."remark" IS '备注';
COMMENT ON COLUMN "public"."user_work_time"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."user_work_time"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."user_work_time"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."user_work_time"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."user_work_time"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."user_work_time"."end_date" IS '结束日期，跨天夜班时使用';
COMMENT ON TABLE "public"."user_work_time" IS '人员工作时间表';

-- ----------------------------
-- Table structure for warehouse
-- ----------------------------
DROP TABLE IF EXISTS "public"."warehouse";
CREATE TABLE "public"."warehouse" (
  "id" int8 NOT NULL DEFAULT nextval('warehouse_id_seq'::regclass),
  "warehouse_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "warehouse_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "warehouse_type" int2,
  "location" varchar(200) COLLATE "pg_catalog"."default",
  "manager_id" int8,
  "manager_name" varchar(50) COLLATE "pg_catalog"."default",
  "phone" varchar(20) COLLATE "pg_catalog"."default",
  "status" int2,
  "remark" text COLLATE "pg_catalog"."default",
  "created_by" int8,
  "created_at" timestamp(6),
  "updated_by" int8,
  "updated_at" timestamp(6),
  "is_deleted" int2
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
COMMENT ON COLUMN "public"."warehouse"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."warehouse"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."warehouse"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."warehouse"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."warehouse"."is_deleted" IS '软删除标记';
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
  "action_time" timestamp(6),
  "created_at" timestamp(6)
)
;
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
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON TABLE "public"."wf_node_definition" IS '流程节点定义表';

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
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "version" int4,
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON TABLE "public"."wf_process_definition" IS '流程定义表';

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
  "initiator_name" varchar(100) COLLATE "pg_catalog"."default" NOT NULL,
  "current_node_id" int8,
  "current_node_name" varchar(100) COLLATE "pg_catalog"."default",
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "start_time" timestamp(6),
  "end_time" timestamp(6),
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
COMMENT ON TABLE "public"."wf_process_instance" IS '流程实例表';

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
  "status" varchar(20) COLLATE "pg_catalog"."default",
  "due_time" timestamp(6),
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2
)
;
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
  "rework_unqualified_quantity" numeric(10,3) DEFAULT 0,
  "reserve_hours" numeric(10,2),
  "project_no" varchar(50) COLLATE "pg_catalog"."default"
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
COMMENT ON COLUMN "public"."work_order"."plan_quantity" IS '计划数量';
COMMENT ON COLUMN "public"."work_order"."completed_quantity" IS '累计完工数量';
COMMENT ON COLUMN "public"."work_order"."qualified_quantity" IS '累计合格数量';
COMMENT ON COLUMN "public"."work_order"."unqualified_quantity" IS '累计不合格数量';
COMMENT ON COLUMN "public"."work_order"."status" IS '执行状态：0-待开工，1-进行中，2-暂停，3-已完成，4-已取消，5-待质检';
COMMENT ON COLUMN "public"."work_order"."priority" IS '优先级';
COMMENT ON COLUMN "public"."work_order"."plan_start_time" IS '计划开始时间';
COMMENT ON COLUMN "public"."work_order"."plan_end_time" IS '计划结束时间';
COMMENT ON COLUMN "public"."work_order"."actual_start_time" IS '实际开工时间';
COMMENT ON COLUMN "public"."work_order"."actual_end_time" IS '实际完工时间';
COMMENT ON COLUMN "public"."work_order"."plan_hours" IS '计划工时(小时)';
COMMENT ON COLUMN "public"."work_order"."actual_hours" IS '实际工时(小时)';
COMMENT ON COLUMN "public"."work_order"."progress" IS '完成进度(%)';
COMMENT ON COLUMN "public"."work_order"."remark" IS '备注';
COMMENT ON COLUMN "public"."work_order"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."work_order"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."work_order"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."work_order"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."work_order"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."work_order"."reserve_hours" IS '预留时间(小时)';
COMMENT ON COLUMN "public"."work_order"."project_no" IS '项目编号';
COMMENT ON TABLE "public"."work_order" IS '工单表';

-- ----------------------------
-- Table structure for work_report
-- ----------------------------
DROP TABLE IF EXISTS "public"."work_report";
CREATE TABLE "public"."work_report" (
  "id" int8 NOT NULL DEFAULT nextval('work_report_id_seq'::regclass),
  "order_id" int8 NOT NULL,
  "order_no" varchar(50) COLLATE "pg_catalog"."default",
  "order_ref" varchar(32) COLLATE "pg_catalog"."default",
  "report_time" timestamp(6),
  "plan_hours" numeric,
  "actual_hours" numeric,
  "progress" int4,
  "deviation" numeric,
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
COMMENT ON COLUMN "public"."work_report"."report_type" IS '执行类型：1-开工，2-报工(历史保留)，3-完工，4-暂停，5-质检';
COMMENT ON COLUMN "public"."work_report"."report_quantity" IS '本次数量（完工数量或质检数量）';
COMMENT ON COLUMN "public"."work_report"."qualified_quantity" IS '本次质检合格数量';
COMMENT ON COLUMN "public"."work_report"."unqualified_quantity" IS '本次质检不合格数量';
COMMENT ON COLUMN "public"."work_report"."work_hours" IS '工时(小时)';
COMMENT ON COLUMN "public"."work_report"."start_time" IS '动作开始时间';
COMMENT ON COLUMN "public"."work_report"."end_time" IS '动作结束时间';
COMMENT ON COLUMN "public"."work_report"."equipment_id" IS '使用设备ID';
COMMENT ON COLUMN "public"."work_report"."equipment_name" IS '使用设备名称';
COMMENT ON COLUMN "public"."work_report"."remark" IS '??';
COMMENT ON COLUMN "public"."work_report"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."work_report"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."work_report"."created_by" IS '创建人';
COMMENT ON TABLE "public"."work_report" IS '工单报工记录表';

-- ----------------------------
-- Function structure for dblink
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink"(text, bool);
CREATE FUNCTION "public"."dblink"(text, bool)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_record'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink"(text, text);
CREATE FUNCTION "public"."dblink"(text, text)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_record'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink"(text, text, bool);
CREATE FUNCTION "public"."dblink"(text, text, bool)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_record'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink"(text);
CREATE FUNCTION "public"."dblink"(text)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_record'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_build_sql_delete
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_build_sql_delete"(text, int2vector, int4, _text);
CREATE FUNCTION "public"."dblink_build_sql_delete"(text, int2vector, int4, _text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_build_sql_delete'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_build_sql_insert
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_build_sql_insert"(text, int2vector, int4, _text, _text);
CREATE FUNCTION "public"."dblink_build_sql_insert"(text, int2vector, int4, _text, _text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_build_sql_insert'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_build_sql_update
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_build_sql_update"(text, int2vector, int4, _text, _text);
CREATE FUNCTION "public"."dblink_build_sql_update"(text, int2vector, int4, _text, _text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_build_sql_update'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_cancel_query
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_cancel_query"(text);
CREATE FUNCTION "public"."dblink_cancel_query"(text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_cancel_query'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_close
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_close"(text, text, bool);
CREATE FUNCTION "public"."dblink_close"(text, text, bool)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_close'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_close
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_close"(text, text);
CREATE FUNCTION "public"."dblink_close"(text, text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_close'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_close
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_close"(text, bool);
CREATE FUNCTION "public"."dblink_close"(text, bool)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_close'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_close
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_close"(text);
CREATE FUNCTION "public"."dblink_close"(text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_close'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_connect
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_connect"(text, text);
CREATE FUNCTION "public"."dblink_connect"(text, text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_connect'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_connect
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_connect"(text);
CREATE FUNCTION "public"."dblink_connect"(text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_connect'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_connect_u
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_connect_u"(text, text);
CREATE FUNCTION "public"."dblink_connect_u"(text, text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_connect'
  LANGUAGE c VOLATILE STRICT SECURITY DEFINER
  COST 1;

-- ----------------------------
-- Function structure for dblink_connect_u
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_connect_u"(text);
CREATE FUNCTION "public"."dblink_connect_u"(text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_connect'
  LANGUAGE c VOLATILE STRICT SECURITY DEFINER
  COST 1;

-- ----------------------------
-- Function structure for dblink_current_query
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_current_query"();
CREATE FUNCTION "public"."dblink_current_query"()
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_current_query'
  LANGUAGE c VOLATILE
  COST 1;

-- ----------------------------
-- Function structure for dblink_disconnect
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_disconnect"(text);
CREATE FUNCTION "public"."dblink_disconnect"(text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_disconnect'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_disconnect
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_disconnect"();
CREATE FUNCTION "public"."dblink_disconnect"()
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_disconnect'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_error_message
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_error_message"(text);
CREATE FUNCTION "public"."dblink_error_message"(text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_error_message'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_exec
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_exec"(text, bool);
CREATE FUNCTION "public"."dblink_exec"(text, bool)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_exec'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_exec
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_exec"(text, text, bool);
CREATE FUNCTION "public"."dblink_exec"(text, text, bool)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_exec'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_exec
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_exec"(text, text);
CREATE FUNCTION "public"."dblink_exec"(text, text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_exec'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_exec
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_exec"(text);
CREATE FUNCTION "public"."dblink_exec"(text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_exec'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_fdw_validator
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_fdw_validator"("options" _text, "catalog" oid);
CREATE FUNCTION "public"."dblink_fdw_validator"("options" _text, "catalog" oid)
  RETURNS "pg_catalog"."void" AS '$libdir/dblink', 'dblink_fdw_validator'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_fetch
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_fetch"(text, text, int4, bool);
CREATE FUNCTION "public"."dblink_fetch"(text, text, int4, bool)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_fetch'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_fetch
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_fetch"(text, text, int4);
CREATE FUNCTION "public"."dblink_fetch"(text, text, int4)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_fetch'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_fetch
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_fetch"(text, int4, bool);
CREATE FUNCTION "public"."dblink_fetch"(text, int4, bool)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_fetch'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_fetch
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_fetch"(text, int4);
CREATE FUNCTION "public"."dblink_fetch"(text, int4)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_fetch'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_get_connections
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_get_connections"();
CREATE FUNCTION "public"."dblink_get_connections"()
  RETURNS "pg_catalog"."_text" AS '$libdir/dblink', 'dblink_get_connections'
  LANGUAGE c VOLATILE
  COST 1;

-- ----------------------------
-- Function structure for dblink_get_notify
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_get_notify"(OUT "notify_name" text, OUT "be_pid" int4, OUT "extra" text);
CREATE FUNCTION "public"."dblink_get_notify"(OUT "notify_name" text, OUT "be_pid" int4, OUT "extra" text)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_get_notify'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_get_notify
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_get_notify"("conname" text, OUT "notify_name" text, OUT "be_pid" int4, OUT "extra" text);
CREATE FUNCTION "public"."dblink_get_notify"(IN "conname" text, OUT "notify_name" text, OUT "be_pid" int4, OUT "extra" text)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_get_notify'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_get_pkey
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_get_pkey"(text);
CREATE FUNCTION "public"."dblink_get_pkey"(text)
  RETURNS SETOF "public"."dblink_pkey_results" AS '$libdir/dblink', 'dblink_get_pkey'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_get_result
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_get_result"(text);
CREATE FUNCTION "public"."dblink_get_result"(text)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_get_result'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_get_result
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_get_result"(text, bool);
CREATE FUNCTION "public"."dblink_get_result"(text, bool)
  RETURNS SETOF "pg_catalog"."record" AS '$libdir/dblink', 'dblink_get_result'
  LANGUAGE c VOLATILE STRICT
  COST 1
  ROWS 1000;

-- ----------------------------
-- Function structure for dblink_is_busy
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_is_busy"(text);
CREATE FUNCTION "public"."dblink_is_busy"(text)
  RETURNS "pg_catalog"."int4" AS '$libdir/dblink', 'dblink_is_busy'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_open
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_open"(text, text, text);
CREATE FUNCTION "public"."dblink_open"(text, text, text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_open'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_open
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_open"(text, text);
CREATE FUNCTION "public"."dblink_open"(text, text)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_open'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_open
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_open"(text, text, text, bool);
CREATE FUNCTION "public"."dblink_open"(text, text, text, bool)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_open'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_open
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_open"(text, text, bool);
CREATE FUNCTION "public"."dblink_open"(text, text, bool)
  RETURNS "pg_catalog"."text" AS '$libdir/dblink', 'dblink_open'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for dblink_send_query
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."dblink_send_query"(text, text);
CREATE FUNCTION "public"."dblink_send_query"(text, text)
  RETURNS "pg_catalog"."int4" AS '$libdir/dblink', 'dblink_send_query'
  LANGUAGE c VOLATILE STRICT
  COST 1;

-- ----------------------------
-- Function structure for find_in_set
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."find_in_set"("search_id" int8, "str_list" varchar);
CREATE FUNCTION "public"."find_in_set"("search_id" int8, "str_list" varchar)
  RETURNS "pg_catalog"."bool" AS $BODY$
BEGIN
    RETURN POSITION(',' || search_id::text || ',' IN ',' || COALESCE(str_list, '') || ',') > 0;
END;
$BODY$
  LANGUAGE plpgsql VOLATILE
  COST 100;

-- ----------------------------
-- Function structure for find_in_set
-- ----------------------------
DROP FUNCTION IF EXISTS "public"."find_in_set"("search_id" int4, "str_list" varchar);
CREATE FUNCTION "public"."find_in_set"("search_id" int4, "str_list" varchar)
  RETURNS "pg_catalog"."bool" AS $BODY$
BEGIN
    RETURN POSITION(',' || search_id::text || ',' IN ',' || COALESCE(str_list, '') || ',') > 0;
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
SELECT setval('"public"."ai_chat_message_message_pk_seq"', 138, true);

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
SELECT setval('"public"."assembly_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_id_seq"
OWNED BY "public"."auth_group"."id";
SELECT setval('"public"."auth_group_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_id_seq1"
OWNED BY "public"."auth_group"."id";
SELECT setval('"public"."auth_group_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_id_seq2"
OWNED BY "public"."auth_group"."id";
SELECT setval('"public"."auth_group_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_id_seq3"
OWNED BY "public"."auth_group"."id";
SELECT setval('"public"."auth_group_id_seq3"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_permissions_id_seq"
OWNED BY "public"."auth_group_permissions"."id";
SELECT setval('"public"."auth_group_permissions_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_permissions_id_seq1"
OWNED BY "public"."auth_group_permissions"."id";
SELECT setval('"public"."auth_group_permissions_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_permissions_id_seq2"
OWNED BY "public"."auth_group_permissions"."id";
SELECT setval('"public"."auth_group_permissions_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_group_permissions_id_seq3"
OWNED BY "public"."auth_group_permissions"."id";
SELECT setval('"public"."auth_group_permissions_id_seq3"', 3, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_permission_id_seq"
OWNED BY "public"."auth_permission"."id";
SELECT setval('"public"."auth_permission_id_seq"', 223, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_permission_id_seq1"
OWNED BY "public"."auth_permission"."id";
SELECT setval('"public"."auth_permission_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_permission_id_seq2"
OWNED BY "public"."auth_permission"."id";
SELECT setval('"public"."auth_permission_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."auth_permission_id_seq3"
OWNED BY "public"."auth_permission"."id";
SELECT setval('"public"."auth_permission_id_seq3"', 204, true);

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
SELECT setval('"public"."bom_id_seq"', 921257, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."buffer_id_seq"
OWNED BY "public"."buffer"."id";
SELECT setval('"public"."buffer_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."buffer_id_seq1"
OWNED BY "public"."buffer"."id";
SELECT setval('"public"."buffer_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."calendarbucket_id_seq"
OWNED BY "public"."calendarbucket"."id";
SELECT setval('"public"."calendarbucket_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."calendarbucket_id_seq1"
OWNED BY "public"."calendarbucket"."id";
SELECT setval('"public"."calendarbucket_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_apikey_id_seq"
OWNED BY "public"."common_apikey"."id";
SELECT setval('"public"."common_apikey_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_apikey_id_seq1"
OWNED BY "public"."common_apikey"."id";
SELECT setval('"public"."common_apikey_id_seq1"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_attribute_id_seq"
OWNED BY "public"."common_attribute"."id";
SELECT setval('"public"."common_attribute_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_attribute_id_seq1"
OWNED BY "public"."common_attribute"."id";
SELECT setval('"public"."common_attribute_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_bucketdetail_id_seq"
OWNED BY "public"."common_bucketdetail"."id";
SELECT setval('"public"."common_bucketdetail_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_bucketdetail_id_seq1"
OWNED BY "public"."common_bucketdetail"."id";
SELECT setval('"public"."common_bucketdetail_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_comment_id_seq"
OWNED BY "public"."common_comment"."id";
SELECT setval('"public"."common_comment_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_comment_id_seq1"
OWNED BY "public"."common_comment"."id";
SELECT setval('"public"."common_comment_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_follower_id_seq"
OWNED BY "public"."common_follower"."id";
SELECT setval('"public"."common_follower_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_follower_id_seq1"
OWNED BY "public"."common_follower"."id";
SELECT setval('"public"."common_follower_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_notification_id_seq"
OWNED BY "public"."common_notification"."id";
SELECT setval('"public"."common_notification_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_notification_id_seq1"
OWNED BY "public"."common_notification"."id";
SELECT setval('"public"."common_notification_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_preference_id_seq"
OWNED BY "public"."common_preference"."id";
SELECT setval('"public"."common_preference_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_preference_id_seq1"
OWNED BY "public"."common_preference"."id";
SELECT setval('"public"."common_preference_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_systemmessage_id_seq"
OWNED BY "public"."common_systemmessage"."id";
SELECT setval('"public"."common_systemmessage_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_systemmessage_id_seq1"
OWNED BY "public"."common_systemmessage"."id";
SELECT setval('"public"."common_systemmessage_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_groups_id_seq"
OWNED BY "public"."common_user_groups"."id";
SELECT setval('"public"."common_user_groups_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_groups_id_seq1"
OWNED BY "public"."common_user_groups"."id";
SELECT setval('"public"."common_user_groups_id_seq1"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_id_seq"
OWNED BY "public"."common_user"."id";
SELECT setval('"public"."common_user_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_id_seq1"
OWNED BY "public"."common_user"."id";
SELECT setval('"public"."common_user_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_id_seq2"
OWNED BY "public"."common_user"."id";
SELECT setval('"public"."common_user_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_id_seq3"
OWNED BY "public"."common_user"."id";
SELECT setval('"public"."common_user_id_seq3"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_user_permissions_id_seq"
OWNED BY "public"."common_user_user_permissions"."id";
SELECT setval('"public"."common_user_user_permissions_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."common_user_user_permissions_id_seq1"
OWNED BY "public"."common_user_user_permissions"."id";
SELECT setval('"public"."common_user_user_permissions_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."contract_change_id_seq"
OWNED BY "public"."contract_change"."id";
SELECT setval('"public"."contract_change_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."contract_id_seq"
OWNED BY "public"."contract"."id";
SELECT setval('"public"."contract_id_seq"', 920803, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."contract_payment_plan_id_seq"
OWNED BY "public"."contract_payment_plan"."id";
SELECT setval('"public"."contract_payment_plan_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."delay_agreement_id_seq"
OWNED BY "public"."delay_agreement"."id";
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
SELECT setval('"public"."delivery_id_seq"', 1, false);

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
SELECT setval('"public"."design_change_item_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."device_output_history_output_history_id_seq"
OWNED BY "public"."device_output_history"."output_history_id";
SELECT setval('"public"."device_output_history_output_history_id_seq"', 2013, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."device_runtime_raw_event_raw_event_id_seq"
OWNED BY "public"."device_runtime_raw_event"."raw_event_id";
SELECT setval('"public"."device_runtime_raw_event_raw_event_id_seq"', 2013, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."device_runtime_status_runtime_status_id_seq"
OWNED BY "public"."device_runtime_status"."runtime_status_id";
SELECT setval('"public"."device_runtime_status_runtime_status_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."device_runtime_status_runtime_status_id_seq1"
OWNED BY "public"."device_runtime_status"."runtime_status_id";
SELECT setval('"public"."device_runtime_status_runtime_status_id_seq1"', 76, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_admin_log_id_seq"
OWNED BY "public"."django_admin_log"."id";
SELECT setval('"public"."django_admin_log_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_admin_log_id_seq1"
OWNED BY "public"."django_admin_log"."id";
SELECT setval('"public"."django_admin_log_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_content_type_id_seq"
OWNED BY "public"."django_content_type"."id";
SELECT setval('"public"."django_content_type_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_content_type_id_seq1"
OWNED BY "public"."django_content_type"."id";
SELECT setval('"public"."django_content_type_id_seq1"', 56, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_migrations_id_seq"
OWNED BY "public"."django_migrations"."id";
SELECT setval('"public"."django_migrations_id_seq"', 145, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_migrations_id_seq1"
OWNED BY "public"."django_migrations"."id";
SELECT setval('"public"."django_migrations_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_migrations_id_seq2"
OWNED BY "public"."django_migrations"."id";
SELECT setval('"public"."django_migrations_id_seq2"', 15, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."django_migrations_id_seq3"
OWNED BY "public"."django_migrations"."id";
SELECT setval('"public"."django_migrations_id_seq3"', 136, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."equipment_id_seq"
OWNED BY "public"."equipment"."id";
SELECT setval('"public"."equipment_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."equipment_operation_id_seq"
OWNED BY "public"."equipment_operation"."id";
SELECT setval('"public"."equipment_operation_id_seq"', 1, false);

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
ALTER SEQUENCE "public"."execute_log_id_seq"
OWNED BY "public"."execute_log"."id";
SELECT setval('"public"."execute_log_id_seq"', 77, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."execute_log_id_seq1"
OWNED BY "public"."execute_log"."id";
SELECT setval('"public"."execute_log_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."execute_log_id_seq2"
OWNED BY "public"."execute_log"."id";
SELECT setval('"public"."execute_log_id_seq2"', 30, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."execute_log_id_seq3"
OWNED BY "public"."execute_log"."id";
SELECT setval('"public"."execute_log_id_seq3"', 132, true);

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
SELECT setval('"public"."inbound_allocation_id_seq"', 3, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."itemdistribution_id_seq"
OWNED BY "public"."itemdistribution"."id";
SELECT setval('"public"."itemdistribution_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."itemdistribution_id_seq1"
OWNED BY "public"."itemdistribution"."id";
SELECT setval('"public"."itemdistribution_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."itemsupplier_id_seq"
OWNED BY "public"."itemsupplier"."id";
SELECT setval('"public"."itemsupplier_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."itemsupplier_id_seq1"
OWNED BY "public"."itemsupplier"."id";
SELECT setval('"public"."itemsupplier_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_batch_id_seq"
OWNED BY "public"."material_batch"."id";
SELECT setval('"public"."material_batch_id_seq"', 37, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_check_detail_id_seq"
OWNED BY "public"."material_check_detail"."id";
SELECT setval('"public"."material_check_detail_id_seq"', 3, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_check_record_id_seq"
OWNED BY "public"."material_check_record"."id";
SELECT setval('"public"."material_check_record_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_id_seq"
OWNED BY "public"."material"."id";
SELECT setval('"public"."material_id_seq"', 920910, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_inbound_detail_id_seq"
OWNED BY "public"."material_inbound_detail"."id";
SELECT setval('"public"."material_inbound_detail_id_seq"', 55, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_inbound_id_seq"
OWNED BY "public"."material_inbound"."id";
SELECT setval('"public"."material_inbound_id_seq"', 25, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."material_supplier_id_seq"
OWNED BY "public"."material_supplier"."id";
SELECT setval('"public"."material_supplier_id_seq"', 81, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."md_equipment_type_id_seq"
OWNED BY "public"."md_equipment_type"."id";
SELECT setval('"public"."md_equipment_type_id_seq"', 1, false);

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
SELECT setval('"public"."mold_amount_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."mold_id_seq"
OWNED BY "public"."mold"."id";
SELECT setval('"public"."mold_id_seq"', 921052, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operation_dependency_id_seq"
OWNED BY "public"."operation_dependency"."id";
SELECT setval('"public"."operation_dependency_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operation_dependency_id_seq1"
OWNED BY "public"."operation_dependency"."id";
SELECT setval('"public"."operation_dependency_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operation_dependency_id_seq2"
OWNED BY "public"."operation_dependency"."id";
SELECT setval('"public"."operation_dependency_id_seq2"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operation_dependency_id_seq3"
OWNED BY "public"."operation_dependency"."id";
SELECT setval('"public"."operation_dependency_id_seq3"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
SELECT setval('"public"."operation_id_seq"', 920853, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationmaterial_id_seq"
OWNED BY "public"."operationmaterial"."id";
SELECT setval('"public"."operationmaterial_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationmaterial_id_seq1"
OWNED BY "public"."operationmaterial"."id";
SELECT setval('"public"."operationmaterial_id_seq1"', 3, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationplanmaterial_id_seq"
OWNED BY "public"."operationplanmaterial"."id";
SELECT setval('"public"."operationplanmaterial_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationplanmaterial_id_seq1"
OWNED BY "public"."operationplanmaterial"."id";
SELECT setval('"public"."operationplanmaterial_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationplanresource_id_seq"
OWNED BY "public"."operationplanresource"."id";
SELECT setval('"public"."operationplanresource_id_seq"', 164392, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationplanresource_id_seq1"
OWNED BY "public"."operationplanresource"."id";
SELECT setval('"public"."operationplanresource_id_seq1"', 164811, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationresource_id_seq"
OWNED BY "public"."operationresource"."id";
SELECT setval('"public"."operationresource_id_seq"', 444, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationresource_id_seq1"
OWNED BY "public"."operationresource"."id";
SELECT setval('"public"."operationresource_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationresource_id_seq2"
OWNED BY "public"."operationresource"."id";
SELECT setval('"public"."operationresource_id_seq2"', 200, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."operationresource_id_seq3"
OWNED BY "public"."operationresource"."id";
SELECT setval('"public"."operationresource_id_seq3"', 401, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."out_constraint_id_seq"
OWNED BY "public"."out_constraint"."id";
SELECT setval('"public"."out_constraint_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."out_constraint_id_seq1"
OWNED BY "public"."out_constraint"."id";
SELECT setval('"public"."out_constraint_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."out_problem_id_seq"
OWNED BY "public"."out_problem"."id";
SELECT setval('"public"."out_problem_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."out_problem_id_seq1"
OWNED BY "public"."out_problem"."id";
SELECT setval('"public"."out_problem_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."out_resourceplan_id_seq"
OWNED BY "public"."out_resourceplan"."id";
SELECT setval('"public"."out_resourceplan_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."out_resourceplan_id_seq1"
OWNED BY "public"."out_resourceplan"."id";
SELECT setval('"public"."out_resourceplan_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."outsource_order_id_seq"
OWNED BY "public"."outsource_order"."id";
SELECT setval('"public"."outsource_order_id_seq"', 15, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."outsource_package_order_id_seq"
OWNED BY "public"."outsource_package_order"."id";
SELECT setval('"public"."outsource_package_order_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."outsource_tracking_id_seq"
OWNED BY "public"."outsource_tracking"."id";
SELECT setval('"public"."outsource_tracking_id_seq"', 13, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."pan_jiang_pan_jiang_id_seq"
OWNED BY "public"."pan_jiang"."pan_jiang_id";
SELECT setval('"public"."pan_jiang_pan_jiang_id_seq"', 80, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."part_check_detail_id_seq"
OWNED BY "public"."part_check_detail"."id";
SELECT setval('"public"."part_check_detail_id_seq"', 10, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."part_check_record_id_seq"
OWNED BY "public"."part_check_record"."id";
SELECT setval('"public"."part_check_record_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."part_id_seq"
OWNED BY "public"."part"."id";
SELECT setval('"public"."part_id_seq"', 921163, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."part_nc_requirement_id_seq"
OWNED BY "public"."part_nc_requirement"."id";
SELECT setval('"public"."part_nc_requirement_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."partner_id_seq"
OWNED BY "public"."partner"."id";
SELECT setval('"public"."partner_id_seq"', 920225, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."payment_record_id_seq"
OWNED BY "public"."payment_record"."id";
SELECT setval('"public"."payment_record_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."procedure_work_report_id_seq"
OWNED BY "public"."procedure_work_report"."id";
SELECT setval('"public"."procedure_work_report_id_seq"', 16, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."process_id_seq"
OWNED BY "public"."process"."id";
SELECT setval('"public"."process_id_seq"', 920636, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."process_operation_face_id_seq"
OWNED BY "public"."process_operation_face"."id";
SELECT setval('"public"."process_operation_face_id_seq"', 204, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."process_operation_id_seq"
OWNED BY "public"."process_operation"."id";
SELECT setval('"public"."process_operation_id_seq"', 921044, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."production_exception_id_seq"
OWNED BY "public"."production_exception"."id";
SELECT setval('"public"."production_exception_id_seq"', 5, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."production_exception_machine_fault_id_seq"
OWNED BY "public"."production_exception_machine_fault"."id";
SELECT setval('"public"."production_exception_machine_fault_id_seq"', 4, true);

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
SELECT setval('"public"."production_schedule_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."project_id_seq"
OWNED BY "public"."project"."id";
SELECT setval('"public"."project_id_seq"', 920913, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."project_node_id_seq"
OWNED BY "public"."project_node"."id";
SELECT setval('"public"."project_node_id_seq"', 920916, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_direct_delivery_confirm_id_seq"
OWNED BY "public"."purchase_direct_delivery_confirm"."id";
SELECT setval('"public"."purchase_direct_delivery_confirm_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_direct_delivery_id_seq"
OWNED BY "public"."purchase_direct_delivery"."id";
SELECT setval('"public"."purchase_direct_delivery_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_order_detail_id_seq"
OWNED BY "public"."purchase_order_detail"."id";
SELECT setval('"public"."purchase_order_detail_id_seq"', 27, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_order_id_seq"
OWNED BY "public"."purchase_order"."id";
SELECT setval('"public"."purchase_order_id_seq"', 22, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_request_detail_id_seq"
OWNED BY "public"."purchase_request_detail"."id";
SELECT setval('"public"."purchase_request_detail_id_seq"', 34, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_request_id_seq"
OWNED BY "public"."purchase_request"."id";
SELECT setval('"public"."purchase_request_id_seq"', 17, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_supplier_delivery_detail_id_seq"
OWNED BY "public"."purchase_supplier_delivery_detail"."id";
SELECT setval('"public"."purchase_supplier_delivery_detail_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."purchase_supplier_delivery_id_seq"
OWNED BY "public"."purchase_supplier_delivery"."id";
SELECT setval('"public"."purchase_supplier_delivery_id_seq"', 1, true);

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
SELECT setval('"public"."repair_order_acceptance_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_action_log_id_seq"
OWNED BY "public"."repair_order_action_log"."id";
SELECT setval('"public"."repair_order_action_log_id_seq"', 14, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_id_seq"
OWNED BY "public"."repair_order"."id";
SELECT setval('"public"."repair_order_id_seq"', 43, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_plan_id_seq"
OWNED BY "public"."repair_order_plan"."id";
SELECT setval('"public"."repair_order_plan_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_progress_id_seq"
OWNED BY "public"."repair_order_progress"."id";
SELECT setval('"public"."repair_order_progress_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."repair_order_review_id_seq"
OWNED BY "public"."repair_order_review"."id";
SELECT setval('"public"."repair_order_review_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."resourceskill_id_seq"
OWNED BY "public"."resourceskill"."id";
SELECT setval('"public"."resourceskill_id_seq"', 140, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."schedule_trigger_event_id_seq"
OWNED BY "public"."schedule_trigger_event"."id";
SELECT setval('"public"."schedule_trigger_event_id_seq"', 2, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."scheduling_constraint_constraint_id_seq"
OWNED BY "public"."scheduling_constraint"."constraint_id";
SELECT setval('"public"."scheduling_constraint_constraint_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."scheduling_event_event_id_seq"
OWNED BY "public"."scheduling_event"."event_id";
SELECT setval('"public"."scheduling_event_event_id_seq"', 123, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."scheduling_event_event_id_seq1"
OWNED BY "public"."scheduling_event"."event_id";
SELECT setval('"public"."scheduling_event_event_id_seq1"', 403, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."setup_execution_execution_id_seq"
OWNED BY "public"."setup_execution"."execution_id";
SELECT setval('"public"."setup_execution_execution_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."setup_type_setup_type_id_seq"
OWNED BY "public"."setup_type"."setup_type_id";
SELECT setval('"public"."setup_type_setup_type_id_seq"', 4, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."setuprule_id_seq"
OWNED BY "public"."setuprule"."id";
SELECT setval('"public"."setuprule_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."setuprule_id_seq1"
OWNED BY "public"."setuprule"."id";
SELECT setval('"public"."setuprule_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."suboperation_id_seq"
OWNED BY "public"."suboperation"."id";
SELECT setval('"public"."suboperation_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."suboperation_id_seq1"
OWNED BY "public"."suboperation"."id";
SELECT setval('"public"."suboperation_id_seq1"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."supplier_material_quote_id_seq"
OWNED BY "public"."supplier_material_quote"."id";
SELECT setval('"public"."supplier_material_quote_id_seq"', 1, false);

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
SELECT setval('"public"."sys_dept_dept_id_seq"', 920008, true);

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
SELECT setval('"public"."sys_job_job_id_seq"', 1, false);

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
SELECT setval('"public"."sys_logininfor_info_id_seq"', 444, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_menu_menu_id_seq"
OWNED BY "public"."sys_menu"."menu_id";
SELECT setval('"public"."sys_menu_menu_id_seq"', 6135, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_message_read_id_seq"
OWNED BY "public"."sys_message_read"."id";
SELECT setval('"public"."sys_message_read_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_notice_notice_id_seq"
OWNED BY "public"."sys_notice"."notice_id";
SELECT setval('"public"."sys_notice_notice_id_seq"', 138, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_notice_read_id_seq"
OWNED BY "public"."sys_notice_read"."id";
SELECT setval('"public"."sys_notice_read_id_seq"', 66, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_oper_log_oper_id_seq"
OWNED BY "public"."sys_oper_log"."oper_id";
SELECT setval('"public"."sys_oper_log_oper_id_seq"', 1923, true);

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
SELECT setval('"public"."sys_role_role_id_seq"', 8, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."sys_user_user_id_seq"
OWNED BY "public"."sys_user"."user_id";
SELECT setval('"public"."sys_user_user_id_seq"', 920111, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."tooling_adaptation_adaptation_id_seq"
OWNED BY "public"."tooling_adaptation"."adaptation_id";
SELECT setval('"public"."tooling_adaptation_adaptation_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."tooling_library_tool_id_seq"
OWNED BY "public"."tooling_library"."tool_id";
SELECT setval('"public"."tooling_library_tool_id_seq"', 6, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."tooling_temperature_temperature_id_seq"
OWNED BY "public"."tooling_temperature"."temperature_id";
SELECT setval('"public"."tooling_temperature_temperature_id_seq"', 1, false);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."trial_mold_id_seq"
OWNED BY "public"."trial_mold"."id";
SELECT setval('"public"."trial_mold_id_seq"', 1, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."user_work_time_id_seq"
OWNED BY "public"."user_work_time"."id";
SELECT setval('"public"."user_work_time_id_seq"', 4, true);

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
SELECT setval('"public"."wf_process_definition_id_seq"', 1, false);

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
SELECT setval('"public"."work_order_id_seq"', 177, true);

-- ----------------------------
-- Alter sequences owned by
-- ----------------------------
ALTER SEQUENCE "public"."work_report_id_seq"
OWNED BY "public"."work_report"."id";
SELECT setval('"public"."work_report_id_seq"', 8849, true);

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
CREATE INDEX "ix_ai_chat_message_session_id" ON "public"."ai_chat_message" USING btree (
  "session_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "ix_ai_chat_message_user_id" ON "public"."ai_chat_message" USING btree (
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
CREATE INDEX "ix_ai_chat_session_user_id" ON "public"."ai_chat_session" USING btree (
  "user_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table ai_chat_session
-- ----------------------------
ALTER TABLE "public"."ai_chat_session" ADD CONSTRAINT "ai_chat_session_pkey" PRIMARY KEY ("session_id");

-- ----------------------------
-- Primary Key structure for table ai_models
-- ----------------------------
ALTER TABLE "public"."ai_models" ADD CONSTRAINT "ai_models_pkey" PRIMARY KEY ("model_id");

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
-- Indexes structure for table auth_group
-- ----------------------------
CREATE INDEX "auth_group_name_a6ea08ec_like" ON "public"."auth_group" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table auth_group
-- ----------------------------
ALTER TABLE "public"."auth_group" ADD CONSTRAINT "auth_group_name_key" UNIQUE ("name");

-- ----------------------------
-- Primary Key structure for table auth_group
-- ----------------------------
ALTER TABLE "public"."auth_group" ADD CONSTRAINT "auth_group_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table auth_group_permissions
-- ----------------------------
CREATE INDEX "auth_group_permissions_group_id_b120cbf9" ON "public"."auth_group_permissions" USING btree (
  "group_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "auth_group_permissions_permission_id_84c5c92e" ON "public"."auth_group_permissions" USING btree (
  "permission_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table auth_group_permissions
-- ----------------------------
ALTER TABLE "public"."auth_group_permissions" ADD CONSTRAINT "auth_group_permissions_group_id_permission_id_0cd325b0_uniq" UNIQUE ("group_id", "permission_id");

-- ----------------------------
-- Primary Key structure for table auth_group_permissions
-- ----------------------------
ALTER TABLE "public"."auth_group_permissions" ADD CONSTRAINT "auth_group_permissions_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table auth_permission
-- ----------------------------
CREATE INDEX "auth_permission_content_type_id_2f476e4b" ON "public"."auth_permission" USING btree (
  "content_type_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table auth_permission
-- ----------------------------
ALTER TABLE "public"."auth_permission" ADD CONSTRAINT "auth_permission_content_type_id_codename_01ab375a_uniq" UNIQUE ("content_type_id", "codename");

-- ----------------------------
-- Primary Key structure for table auth_permission
-- ----------------------------
ALTER TABLE "public"."auth_permission" ADD CONSTRAINT "auth_permission_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table auxiliary_resource
-- ----------------------------
ALTER TABLE "public"."auxiliary_resource" ADD CONSTRAINT "auxiliary_resource_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table bom
-- ----------------------------
ALTER TABLE "public"."bom" ADD CONSTRAINT "bom_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table buffer
-- ----------------------------
CREATE INDEX "buffer_category_d819db8c" ON "public"."buffer" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_category_d819db8c_like" ON "public"."buffer" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_item_id_693329bb" ON "public"."buffer" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_item_id_693329bb_like" ON "public"."buffer" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_lastmodified_e4428df0" ON "public"."buffer" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_location_id_f867a800" ON "public"."buffer" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_location_id_f867a800_like" ON "public"."buffer" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_maximum_calendar_id_14f6da5f" ON "public"."buffer" USING btree (
  "maximum_calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_maximum_calendar_id_14f6da5f_like" ON "public"."buffer" USING btree (
  "maximum_calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_minimum_calendar_id_4c3effe9" ON "public"."buffer" USING btree (
  "minimum_calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_minimum_calendar_id_4c3effe9_like" ON "public"."buffer" USING btree (
  "minimum_calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_source_fb1f62bc" ON "public"."buffer" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_source_fb1f62bc_like" ON "public"."buffer" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_subcategory_e7c5e1ae" ON "public"."buffer" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "buffer_subcategory_e7c5e1ae_like" ON "public"."buffer" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table buffer
-- ----------------------------
ALTER TABLE "public"."buffer" ADD CONSTRAINT "buffer_item_id_location_id_batch_47dd10d0_uniq" UNIQUE ("item_id", "location_id", "batch");

-- ----------------------------
-- Primary Key structure for table buffer
-- ----------------------------
ALTER TABLE "public"."buffer" ADD CONSTRAINT "buffer_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table calendar
-- ----------------------------
CREATE INDEX "calendar_category_530ffde6" ON "public"."calendar" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "calendar_category_530ffde6_like" ON "public"."calendar" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "calendar_lastmodified_42acfa71" ON "public"."calendar" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "calendar_name_5f05d9eb_like" ON "public"."calendar" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "calendar_source_317f8845" ON "public"."calendar" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "calendar_source_317f8845_like" ON "public"."calendar" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "calendar_subcategory_39e13b60" ON "public"."calendar" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "calendar_subcategory_39e13b60_like" ON "public"."calendar" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table calendar
-- ----------------------------
ALTER TABLE "public"."calendar" ADD CONSTRAINT "calendar_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table calendarbucket
-- ----------------------------
CREATE INDEX "calendarbucket_calendar_id_19d343fa" ON "public"."calendarbucket" USING btree (
  "calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "calendarbucket_calendar_id_19d343fa_like" ON "public"."calendarbucket" USING btree (
  "calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "calendarbucket_lastmodified_d1758881" ON "public"."calendarbucket" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "calendarbucket_source_aec75c42" ON "public"."calendarbucket" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "calendarbucket_source_aec75c42_like" ON "public"."calendarbucket" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table calendarbucket
-- ----------------------------
ALTER TABLE "public"."calendarbucket" ADD CONSTRAINT "calendarbucket_calendar_id_startdate_en_7146ab31_uniq" UNIQUE ("calendar_id", "startdate", "enddate", "priority");

-- ----------------------------
-- Primary Key structure for table calendarbucket
-- ----------------------------
ALTER TABLE "public"."calendarbucket" ADD CONSTRAINT "calendarbucket_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_apikey
-- ----------------------------
CREATE INDEX "common_apikey_hashed_key_490251ca_like" ON "public"."common_apikey" USING btree (
  "hashed_key" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "common_apikey_user_id_aedd417e" ON "public"."common_apikey" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table common_apikey
-- ----------------------------
ALTER TABLE "public"."common_apikey" ADD CONSTRAINT "common_apikey_hashed_key_key" UNIQUE ("hashed_key");

-- ----------------------------
-- Primary Key structure for table common_apikey
-- ----------------------------
ALTER TABLE "public"."common_apikey" ADD CONSTRAINT "common_apikey_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_attribute
-- ----------------------------
CREATE INDEX "common_attribute_label_38e3107f" ON "public"."common_attribute" USING btree (
  "label" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_attribute_label_38e3107f_like" ON "public"."common_attribute" USING btree (
  "label" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "common_attribute_lastmodified_6d435c9e" ON "public"."common_attribute" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "common_attribute_name_996c4ec2" ON "public"."common_attribute" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_attribute_name_996c4ec2_like" ON "public"."common_attribute" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "common_attribute_source_3f9bbf2b" ON "public"."common_attribute" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_attribute_source_3f9bbf2b_like" ON "public"."common_attribute" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table common_attribute
-- ----------------------------
ALTER TABLE "public"."common_attribute" ADD CONSTRAINT "common_attribute_model_name_ccae5224_uniq" UNIQUE ("model", "name");

-- ----------------------------
-- Primary Key structure for table common_attribute
-- ----------------------------
ALTER TABLE "public"."common_attribute" ADD CONSTRAINT "common_attribute_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_bucket
-- ----------------------------
CREATE INDEX "common_bucket_lastmodified_089ff490" ON "public"."common_bucket" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucket_name_d938e79a_like" ON "public"."common_bucket" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucket_source_74827179" ON "public"."common_bucket" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucket_source_74827179_like" ON "public"."common_bucket" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table common_bucket
-- ----------------------------
ALTER TABLE "public"."common_bucket" ADD CONSTRAINT "common_bucket_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table common_bucketdetail
-- ----------------------------
CREATE INDEX "common_bucketdetail_bucket_id_153cfc30" ON "public"."common_bucketdetail" USING btree (
  "bucket_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucketdetail_bucket_id_153cfc30_like" ON "public"."common_bucketdetail" USING btree (
  "bucket_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucketdetail_lastmodified_38ae6d50" ON "public"."common_bucketdetail" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucketdetail_name_29bd06f6" ON "public"."common_bucketdetail" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucketdetail_name_29bd06f6_like" ON "public"."common_bucketdetail" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucketdetail_source_2bb399cf" ON "public"."common_bucketdetail" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_bucketdetail_source_2bb399cf_like" ON "public"."common_bucketdetail" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table common_bucketdetail
-- ----------------------------
ALTER TABLE "public"."common_bucketdetail" ADD CONSTRAINT "common_bucketdetail_bucket_id_startdate_24e1a262_uniq" UNIQUE ("bucket_id", "startdate");

-- ----------------------------
-- Primary Key structure for table common_bucketdetail
-- ----------------------------
ALTER TABLE "public"."common_bucketdetail" ADD CONSTRAINT "common_bucketdetail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_comment
-- ----------------------------
CREATE INDEX "common_comment_content_type_id_76cb40a1" ON "public"."common_comment" USING btree (
  "content_type_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "common_comment_lastmodified_f3361cbf" ON "public"."common_comment" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "common_comment_processed_52d593a6" ON "public"."common_comment" USING btree (
  "processed" "pg_catalog"."bool_ops" ASC NULLS LAST
);
CREATE INDEX "common_comment_user_id_06e537fc" ON "public"."common_comment" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table common_comment
-- ----------------------------
ALTER TABLE "public"."common_comment" ADD CONSTRAINT "common_comment_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_follower
-- ----------------------------
CREATE INDEX "common_follower_content_type_id_fb607dfb" ON "public"."common_follower" USING btree (
  "content_type_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "common_follower_user_id_57a58812" ON "public"."common_follower" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table common_follower
-- ----------------------------
ALTER TABLE "public"."common_follower" ADD CONSTRAINT "common_follower_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_notification
-- ----------------------------
CREATE INDEX "common_notification_comment_id_5332033f" ON "public"."common_notification" USING btree (
  "comment_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "common_notification_follower_id_4f6052dd" ON "public"."common_notification" USING btree (
  "follower_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "common_notification_user_id_b851b5a2" ON "public"."common_notification" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table common_notification
-- ----------------------------
ALTER TABLE "public"."common_notification" ADD CONSTRAINT "common_notification_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_parameter
-- ----------------------------
CREATE INDEX "common_parameter_lastmodified_2364a2db" ON "public"."common_parameter" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "common_parameter_name_2043f3c3_like" ON "public"."common_parameter" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "common_parameter_source_d9d18d08" ON "public"."common_parameter" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "common_parameter_source_d9d18d08_like" ON "public"."common_parameter" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table common_parameter
-- ----------------------------
ALTER TABLE "public"."common_parameter" ADD CONSTRAINT "common_parameter_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table common_preference
-- ----------------------------
CREATE INDEX "common_preference_user_id_fdf1ba19" ON "public"."common_preference" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table common_preference
-- ----------------------------
ALTER TABLE "public"."common_preference" ADD CONSTRAINT "common_preference_user_id_property_8351bc29_uniq" UNIQUE ("user_id", "property");

-- ----------------------------
-- Primary Key structure for table common_preference
-- ----------------------------
ALTER TABLE "public"."common_preference" ADD CONSTRAINT "common_preference_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_scenario
-- ----------------------------
CREATE INDEX "common_scenario_name_344f9d74_like" ON "public"."common_scenario" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table common_scenario
-- ----------------------------
ALTER TABLE "public"."common_scenario" ADD CONSTRAINT "common_scenario_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Primary Key structure for table common_systemmessage
-- ----------------------------
ALTER TABLE "public"."common_systemmessage" ADD CONSTRAINT "common_systemmessage_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_user
-- ----------------------------
CREATE INDEX "common_user_lastmodified_9a510c02" ON "public"."common_user" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "common_user_username_01dcd042_like" ON "public"."common_user" USING btree (
  "username" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table common_user
-- ----------------------------
ALTER TABLE "public"."common_user" ADD CONSTRAINT "common_user_username_key" UNIQUE ("username");

-- ----------------------------
-- Checks structure for table common_user
-- ----------------------------
ALTER TABLE "public"."common_user" ADD CONSTRAINT "common_user_pagesize_check" CHECK (pagesize >= 0);

-- ----------------------------
-- Primary Key structure for table common_user
-- ----------------------------
ALTER TABLE "public"."common_user" ADD CONSTRAINT "common_user_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_user_groups
-- ----------------------------
CREATE INDEX "common_user_groups_group_id_27a26245" ON "public"."common_user_groups" USING btree (
  "group_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "common_user_groups_user_id_92ddbe7a" ON "public"."common_user_groups" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table common_user_groups
-- ----------------------------
ALTER TABLE "public"."common_user_groups" ADD CONSTRAINT "common_user_groups_user_id_group_id_ba201ca9_uniq" UNIQUE ("user_id", "group_id");

-- ----------------------------
-- Primary Key structure for table common_user_groups
-- ----------------------------
ALTER TABLE "public"."common_user_groups" ADD CONSTRAINT "common_user_groups_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table common_user_user_permissions
-- ----------------------------
CREATE INDEX "common_user_user_permissions_permission_id_a6da427c" ON "public"."common_user_user_permissions" USING btree (
  "permission_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "common_user_user_permissions_user_id_56b84879" ON "public"."common_user_user_permissions" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table common_user_user_permissions
-- ----------------------------
ALTER TABLE "public"."common_user_user_permissions" ADD CONSTRAINT "common_user_user_permiss_user_id_permission_id_5694f4c4_uniq" UNIQUE ("user_id", "permission_id");

-- ----------------------------
-- Primary Key structure for table common_user_user_permissions
-- ----------------------------
ALTER TABLE "public"."common_user_user_permissions" ADD CONSTRAINT "common_user_user_permissions_pkey" PRIMARY KEY ("id");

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
-- Indexes structure for table customer
-- ----------------------------
CREATE INDEX "customer_category_b8d0afa1" ON "public"."customer" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "customer_category_b8d0afa1_like" ON "public"."customer" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "customer_lastmodified_a47487e4" ON "public"."customer" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "customer_lft_bf0fb09b" ON "public"."customer" USING btree (
  "lft" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "customer_name_c001e930_like" ON "public"."customer" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "customer_owner_id_b704a31d" ON "public"."customer" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "customer_owner_id_b704a31d_like" ON "public"."customer" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "customer_source_6b2fb1f2" ON "public"."customer" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "customer_source_6b2fb1f2_like" ON "public"."customer" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "customer_subcategory_e4a95c91" ON "public"."customer" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "customer_subcategory_e4a95c91_like" ON "public"."customer" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Checks structure for table customer
-- ----------------------------
ALTER TABLE "public"."customer" ADD CONSTRAINT "customer_rght_check" CHECK (rght >= 0);
ALTER TABLE "public"."customer" ADD CONSTRAINT "customer_lft_check" CHECK (lft >= 0);
ALTER TABLE "public"."customer" ADD CONSTRAINT "customer_lvl_check" CHECK (lvl >= 0);

-- ----------------------------
-- Primary Key structure for table customer
-- ----------------------------
ALTER TABLE "public"."customer" ADD CONSTRAINT "customer_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Uniques structure for table delay_agreement
-- ----------------------------
ALTER TABLE "public"."delay_agreement" ADD CONSTRAINT "delay_agreement_agreement_no_key" UNIQUE ("agreement_no");

-- ----------------------------
-- Primary Key structure for table delay_agreement
-- ----------------------------
ALTER TABLE "public"."delay_agreement" ADD CONSTRAINT "delay_agreement_pkey" PRIMARY KEY ("id");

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
-- Indexes structure for table demand
-- ----------------------------
CREATE INDEX "demand_batch_9514b01b" ON "public"."demand" USING btree (
  "batch" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_batch_9514b01b_like" ON "public"."demand" USING btree (
  "batch" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_category_1b32067a" ON "public"."demand" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_category_1b32067a_like" ON "public"."demand" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_customer_id_1b56bb82" ON "public"."demand" USING btree (
  "customer_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_customer_id_1b56bb82_like" ON "public"."demand" USING btree (
  "customer_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_delivery_node_cafa80cc" ON "public"."demand" USING btree (
  "delivery_node" "pg_catalog"."date_ops" ASC NULLS LAST
);
CREATE INDEX "demand_due_08aa40ea" ON "public"."demand" USING btree (
  "due" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "demand_lastmodified_9fe0c3d1" ON "public"."demand" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "demand_location_id_a9bbee9a" ON "public"."demand" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_location_id_a9bbee9a_like" ON "public"."demand" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_mold_code_d8845daa" ON "public"."demand" USING btree (
  "mold_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_mold_code_d8845daa_like" ON "public"."demand" USING btree (
  "mold_code" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_mold_priority_5d935aa6" ON "public"."demand" USING btree (
  "mold_priority" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "demand_name_49f4a192_like" ON "public"."demand" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_operation_id_1871d688" ON "public"."demand" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_operation_id_1871d688_like" ON "public"."demand" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_owner_727d087f" ON "public"."demand" USING btree (
  "owner" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_owner_727d087f_like" ON "public"."demand" USING btree (
  "owner" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_part_code_ab54e773" ON "public"."demand" USING btree (
  "part_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_part_code_ab54e773_like" ON "public"."demand" USING btree (
  "part_code" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_project_code_734420c7" ON "public"."demand" USING btree (
  "project_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_project_code_734420c7_like" ON "public"."demand" USING btree (
  "project_code" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_sorted" ON "public"."demand" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "customer_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "due" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "demand_source_37ad54b4" ON "public"."demand" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_source_37ad54b4_like" ON "public"."demand" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_subcategory_0897d3ee" ON "public"."demand" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "demand_subcategory_0897d3ee_like" ON "public"."demand" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "demand_urgent_de77a888" ON "public"."demand" USING btree (
  "urgent" "pg_catalog"."bool_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table demand
-- ----------------------------
ALTER TABLE "public"."demand" ADD CONSTRAINT "demand_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Uniques structure for table design_change
-- ----------------------------
ALTER TABLE "public"."design_change" ADD CONSTRAINT "design_change_change_no_key" UNIQUE ("change_no");

-- ----------------------------
-- Primary Key structure for table design_change
-- ----------------------------
ALTER TABLE "public"."design_change" ADD CONSTRAINT "design_change_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table design_change_item
-- ----------------------------
ALTER TABLE "public"."design_change_item" ADD CONSTRAINT "design_change_item_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table device_output_history
-- ----------------------------
CREATE INDEX "device_output_history_counter_reset_flag_29b76fc1" ON "public"."device_output_history" USING btree (
  "counter_reset_flag" "pg_catalog"."bool_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_created_at_1a34cb56" ON "public"."device_output_history" USING btree (
  "created_at" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_lastmodified_7cbd9630" ON "public"."device_output_history" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_resource_id_e5c9175c" ON "public"."device_output_history" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_resource_id_e5c9175c_like" ON "public"."device_output_history" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_result_code_ea374857" ON "public"."device_output_history" USING btree (
  "result_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_result_code_ea374857_like" ON "public"."device_output_history" USING btree (
  "result_code" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_runtime_status_315057dc" ON "public"."device_output_history" USING btree (
  "runtime_status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_runtime_status_315057dc_like" ON "public"."device_output_history" USING btree (
  "runtime_status" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_sample_time_d55fbce3" ON "public"."device_output_history" USING btree (
  "sample_time" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_source_bdf326f6" ON "public"."device_output_history" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_output_history_source_bdf326f6_like" ON "public"."device_output_history" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table device_output_history
-- ----------------------------
ALTER TABLE "public"."device_output_history" ADD CONSTRAINT "device_output_history_raw_event_id_key" UNIQUE ("raw_event_id");

-- ----------------------------
-- Primary Key structure for table device_output_history
-- ----------------------------
ALTER TABLE "public"."device_output_history" ADD CONSTRAINT "device_output_history_pkey" PRIMARY KEY ("output_history_id");

-- ----------------------------
-- Indexes structure for table device_runtime_raw_event
-- ----------------------------
CREATE INDEX "device_runtime_raw_event_batch_no_87586d15" ON "public"."device_runtime_raw_event" USING btree (
  "batch_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_batch_no_87586d15_like" ON "public"."device_runtime_raw_event" USING btree (
  "batch_no" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_created_at_58ddd9b4" ON "public"."device_runtime_raw_event" USING btree (
  "created_at" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_device_time_a9b168e8" ON "public"."device_runtime_raw_event" USING btree (
  "device_time" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_event_hash_b71cc959_like" ON "public"."device_runtime_raw_event" USING btree (
  "event_hash" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_lastmodified_806fb415" ON "public"."device_runtime_raw_event" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_raw_status_code_9f894553" ON "public"."device_runtime_raw_event" USING btree (
  "raw_status_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_raw_status_code_9f894553_like" ON "public"."device_runtime_raw_event" USING btree (
  "raw_status_code" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_resource_id_ae4f38cc" ON "public"."device_runtime_raw_event" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_resource_id_ae4f38cc_like" ON "public"."device_runtime_raw_event" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_sample_time_5159f303" ON "public"."device_runtime_raw_event" USING btree (
  "sample_time" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_server_time_3a45a8bb" ON "public"."device_runtime_raw_event" USING btree (
  "server_time" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_source_092dfe5b" ON "public"."device_runtime_raw_event" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_raw_event_source_092dfe5b_like" ON "public"."device_runtime_raw_event" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table device_runtime_raw_event
-- ----------------------------
ALTER TABLE "public"."device_runtime_raw_event" ADD CONSTRAINT "device_runtime_raw_event_event_hash_key" UNIQUE ("event_hash");

-- ----------------------------
-- Primary Key structure for table device_runtime_raw_event
-- ----------------------------
ALTER TABLE "public"."device_runtime_raw_event" ADD CONSTRAINT "device_runtime_raw_event_pkey" PRIMARY KEY ("raw_event_id");

-- ----------------------------
-- Indexes structure for table device_runtime_status
-- ----------------------------
CREATE INDEX "device_runtime_status_lastmodified_7f86250d" ON "public"."device_runtime_status" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_resource_id_f7fdcb30_like" ON "public"."device_runtime_status" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_result_code_ec2a3aeb" ON "public"."device_runtime_status" USING btree (
  "result_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_result_code_ec2a3aeb_like" ON "public"."device_runtime_status" USING btree (
  "result_code" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_runtime_status_750747a8" ON "public"."device_runtime_status" USING btree (
  "runtime_status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_runtime_status_750747a8_like" ON "public"."device_runtime_status" USING btree (
  "runtime_status" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_source_0a9f7a32" ON "public"."device_runtime_status" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_source_0a9f7a32_like" ON "public"."device_runtime_status" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "device_runtime_status_updated_at_ec6652c1" ON "public"."device_runtime_status" USING btree (
  "updated_at" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table device_runtime_status
-- ----------------------------
ALTER TABLE "public"."device_runtime_status" ADD CONSTRAINT "device_runtime_status_resource_id_key" UNIQUE ("resource_id");

-- ----------------------------
-- Checks structure for table device_runtime_status
-- ----------------------------
ALTER TABLE "public"."device_runtime_status" ADD CONSTRAINT "device_runtime_status_cycle_no_check" CHECK (cycle_no >= 0);

-- ----------------------------
-- Primary Key structure for table device_runtime_status
-- ----------------------------
ALTER TABLE "public"."device_runtime_status" ADD CONSTRAINT "device_runtime_status_pkey" PRIMARY KEY ("runtime_status_id");

-- ----------------------------
-- Indexes structure for table django_admin_log
-- ----------------------------
CREATE INDEX "django_admin_log_content_type_id_c4bce8eb" ON "public"."django_admin_log" USING btree (
  "content_type_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "django_admin_log_user_id_c564eba6" ON "public"."django_admin_log" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Checks structure for table django_admin_log
-- ----------------------------
ALTER TABLE "public"."django_admin_log" ADD CONSTRAINT "django_admin_log_action_flag_check" CHECK (action_flag >= 0);

-- ----------------------------
-- Primary Key structure for table django_admin_log
-- ----------------------------
ALTER TABLE "public"."django_admin_log" ADD CONSTRAINT "django_admin_log_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table django_content_type
-- ----------------------------
ALTER TABLE "public"."django_content_type" ADD CONSTRAINT "django_content_type_app_label_model_76bd3d3b_uniq" UNIQUE ("app_label", "model");

-- ----------------------------
-- Primary Key structure for table django_content_type
-- ----------------------------
ALTER TABLE "public"."django_content_type" ADD CONSTRAINT "django_content_type_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table django_migrations
-- ----------------------------
ALTER TABLE "public"."django_migrations" ADD CONSTRAINT "django_migrations_pkey" PRIMARY KEY ("id");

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
-- Indexes structure for table execute_export
-- ----------------------------
CREATE INDEX "execute_export_name_d3120b51_like" ON "public"."execute_export" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table execute_export
-- ----------------------------
ALTER TABLE "public"."execute_export" ADD CONSTRAINT "execute_export_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table execute_log
-- ----------------------------
CREATE INDEX "execute_log_name_cd5bb4ae" ON "public"."execute_log" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "execute_log_name_cd5bb4ae_like" ON "public"."execute_log" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "execute_log_user_id_1fc263b7" ON "public"."execute_log" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table execute_log
-- ----------------------------
ALTER TABLE "public"."execute_log" ADD CONSTRAINT "execute_log_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table execute_schedule
-- ----------------------------
CREATE INDEX "execute_schedule_name_8bd13dad_like" ON "public"."execute_schedule" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "execute_schedule_next_run_b091ecd3" ON "public"."execute_schedule" USING btree (
  "next_run" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "execute_schedule_user_id_3c4b2ee5" ON "public"."execute_schedule" USING btree (
  "user_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table execute_schedule
-- ----------------------------
ALTER TABLE "public"."execute_schedule" ADD CONSTRAINT "execute_schedule_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Primary Key structure for table gen_table
-- ----------------------------
ALTER TABLE "public"."gen_table" ADD CONSTRAINT "gen_table_pkey" PRIMARY KEY ("table_id");

-- ----------------------------
-- Primary Key structure for table gen_table_column
-- ----------------------------
ALTER TABLE "public"."gen_table_column" ADD CONSTRAINT "gen_table_column_pkey" PRIMARY KEY ("column_id");

-- ----------------------------
-- Primary Key structure for table inbound_allocation
-- ----------------------------
ALTER TABLE "public"."inbound_allocation" ADD CONSTRAINT "inbound_allocation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table item
-- ----------------------------
CREATE INDEX "item_category_c54c9c69" ON "public"."item" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_category_c54c9c69_like" ON "public"."item" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_dimension_x_a6cef41f" ON "public"."item" USING btree (
  "dimension_x" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "item_dimension_y_90a8a135" ON "public"."item" USING btree (
  "dimension_y" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "item_dimension_z_7deedfd9" ON "public"."item" USING btree (
  "dimension_z" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "item_lastmodified_2ec4a1a7" ON "public"."item" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "item_latedemandcount_ddae4622" ON "public"."item" USING btree (
  "latedemandcount" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "item_latedemandquantity_2fd81ab6" ON "public"."item" USING btree (
  "latedemandquantity" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "item_latedemandvalue_a505d6e8" ON "public"."item" USING btree (
  "latedemandvalue" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "item_lft_6992bb47" ON "public"."item" USING btree (
  "lft" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "item_machining_allowance_05e88525" ON "public"."item" USING btree (
  "machining_allowance" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "item_material_hardness_d115ee1e" ON "public"."item" USING btree (
  "material_hardness" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_material_hardness_d115ee1e_like" ON "public"."item" USING btree (
  "material_hardness" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_material_type_6bfb7997" ON "public"."item" USING btree (
  "material_type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_material_type_6bfb7997_like" ON "public"."item" USING btree (
  "material_type" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_name_3e3640c3_like" ON "public"."item" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_owner_id_7d618be3" ON "public"."item" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_part_code_fdce4d1c" ON "public"."item" USING btree (
  "part_code" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_part_code_fdce4d1c_like" ON "public"."item" USING btree (
  "part_code" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_precision_grade_4750a600" ON "public"."item" USING btree (
  "precision_grade" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_precision_grade_4750a600_like" ON "public"."item" USING btree (
  "precision_grade" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_source_1ae0b120" ON "public"."item" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_source_1ae0b120_like" ON "public"."item" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_subcategory_b131311f" ON "public"."item" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "item_subcategory_b131311f_like" ON "public"."item" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "item_unplanneddemandcount_e123c5a0" ON "public"."item" USING btree (
  "unplanneddemandcount" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "item_unplanneddemandquantity_14b9fe70" ON "public"."item" USING btree (
  "unplanneddemandquantity" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "item_unplanneddemandvalue_860bcda3" ON "public"."item" USING btree (
  "unplanneddemandvalue" "pg_catalog"."numeric_ops" ASC NULLS LAST
);

-- ----------------------------
-- Checks structure for table item
-- ----------------------------
ALTER TABLE "public"."item" ADD CONSTRAINT "item_lft_check" CHECK (lft >= 0);
ALTER TABLE "public"."item" ADD CONSTRAINT "item_rght_check" CHECK (rght >= 0);
ALTER TABLE "public"."item" ADD CONSTRAINT "item_lvl_check" CHECK (lvl >= 0);

-- ----------------------------
-- Primary Key structure for table item
-- ----------------------------
ALTER TABLE "public"."item" ADD CONSTRAINT "item_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table itemdistribution
-- ----------------------------
CREATE INDEX "itemdistribution_item_id_0d4b926a" ON "public"."itemdistribution" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_item_id_0d4b926a_like" ON "public"."itemdistribution" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_lastmodified_a4cd5f51" ON "public"."itemdistribution" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_location_id_c83a6d6b" ON "public"."itemdistribution" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_location_id_c83a6d6b_like" ON "public"."itemdistribution" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_origin_id_c3ef019b" ON "public"."itemdistribution" USING btree (
  "origin_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_origin_id_c3ef019b_like" ON "public"."itemdistribution" USING btree (
  "origin_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_resource_id_efb996c3" ON "public"."itemdistribution" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_resource_id_efb996c3_like" ON "public"."itemdistribution" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_source_838dc8d4" ON "public"."itemdistribution" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemdistribution_source_838dc8d4_like" ON "public"."itemdistribution" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table itemdistribution
-- ----------------------------
ALTER TABLE "public"."itemdistribution" ADD CONSTRAINT "itemdistribution_item_id_location_id_orig_d436a873_uniq" UNIQUE ("item_id", "location_id", "origin_id", "effective_start");

-- ----------------------------
-- Primary Key structure for table itemdistribution
-- ----------------------------
ALTER TABLE "public"."itemdistribution" ADD CONSTRAINT "itemdistribution_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table itemsupplier
-- ----------------------------
CREATE INDEX "itemsupplier_item_id_7848e1b0" ON "public"."itemsupplier" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_item_id_7848e1b0_like" ON "public"."itemsupplier" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_lastmodified_017660f7" ON "public"."itemsupplier" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_location_id_17f0b23e" ON "public"."itemsupplier" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_location_id_17f0b23e_like" ON "public"."itemsupplier" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE UNIQUE INDEX "itemsupplier_partial2" ON "public"."itemsupplier" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "supplier_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "effective_start" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
) WHERE location_id IS NULL;
CREATE INDEX "itemsupplier_resource_id_8fbf345c" ON "public"."itemsupplier" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_resource_id_8fbf345c_like" ON "public"."itemsupplier" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_source_6b99d9a9" ON "public"."itemsupplier" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_source_6b99d9a9_like" ON "public"."itemsupplier" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_supplier_id_17bda7a5" ON "public"."itemsupplier" USING btree (
  "supplier_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "itemsupplier_supplier_id_17bda7a5_like" ON "public"."itemsupplier" USING btree (
  "supplier_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table itemsupplier
-- ----------------------------
ALTER TABLE "public"."itemsupplier" ADD CONSTRAINT "itemsupplier_item_id_location_id_supp_75dab627_uniq" UNIQUE ("item_id", "location_id", "supplier_id", "effective_start");

-- ----------------------------
-- Primary Key structure for table itemsupplier
-- ----------------------------
ALTER TABLE "public"."itemsupplier" ADD CONSTRAINT "itemsupplier_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table location
-- ----------------------------
CREATE INDEX "location_available_id_d849bd1f" ON "public"."location" USING btree (
  "available_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "location_category_e149282d" ON "public"."location" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "location_category_e149282d_like" ON "public"."location" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "location_lastmodified_97db6d35" ON "public"."location" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "location_lft_e0cf1e7d" ON "public"."location" USING btree (
  "lft" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "location_name_8c5d29ab_like" ON "public"."location" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "location_owner_id_795de7a3" ON "public"."location" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "location_source_fa8bcc89" ON "public"."location" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "location_source_fa8bcc89_like" ON "public"."location" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "location_subcategory_964dd1be" ON "public"."location" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "location_subcategory_964dd1be_like" ON "public"."location" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Checks structure for table location
-- ----------------------------
ALTER TABLE "public"."location" ADD CONSTRAINT "location_lft_check" CHECK (lft >= 0);
ALTER TABLE "public"."location" ADD CONSTRAINT "location_rght_check" CHECK (rght >= 0);
ALTER TABLE "public"."location" ADD CONSTRAINT "location_lvl_check" CHECK (lvl >= 0);

-- ----------------------------
-- Primary Key structure for table location
-- ----------------------------
ALTER TABLE "public"."location" ADD CONSTRAINT "location_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Primary Key structure for table material
-- ----------------------------
ALTER TABLE "public"."material" ADD CONSTRAINT "material_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table material_batch
-- ----------------------------
ALTER TABLE "public"."material_batch" ADD CONSTRAINT "material_batch_batch_no_key" UNIQUE ("batch_no");

-- ----------------------------
-- Primary Key structure for table material_batch
-- ----------------------------
ALTER TABLE "public"."material_batch" ADD CONSTRAINT "material_batch_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table material_check_detail
-- ----------------------------
ALTER TABLE "public"."material_check_detail" ADD CONSTRAINT "material_check_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table material_check_record
-- ----------------------------
ALTER TABLE "public"."material_check_record" ADD CONSTRAINT "material_check_record_check_no_key" UNIQUE ("check_no");

-- ----------------------------
-- Primary Key structure for table material_check_record
-- ----------------------------
ALTER TABLE "public"."material_check_record" ADD CONSTRAINT "material_check_record_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table material_inbound
-- ----------------------------
ALTER TABLE "public"."material_inbound" ADD CONSTRAINT "material_inbound_inbound_no_key" UNIQUE ("inbound_no");

-- ----------------------------
-- Primary Key structure for table material_inbound
-- ----------------------------
ALTER TABLE "public"."material_inbound" ADD CONSTRAINT "material_inbound_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table material_inbound_detail
-- ----------------------------
CREATE INDEX "idx_material_inbound_detail_order_detail_id" ON "public"."material_inbound_detail" USING btree (
  "order_detail_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_material_inbound_detail_order_id" ON "public"."material_inbound_detail" USING btree (
  "order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_material_inbound_detail_supplier_delivery" ON "public"."material_inbound_detail" USING btree (
  "supplier_delivery_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "supplier_delivery_detail_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table material_inbound_detail
-- ----------------------------
ALTER TABLE "public"."material_inbound_detail" ADD CONSTRAINT "material_inbound_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table material_supplier
-- ----------------------------
CREATE INDEX "idx_material_supplier_material_id" ON "public"."material_supplier" USING btree (
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;
CREATE INDEX "idx_material_supplier_supplier_id" ON "public"."material_supplier" USING btree (
  "supplier_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;
CREATE UNIQUE INDEX "ux_material_supplier_material_supplier" ON "public"."material_supplier" USING btree (
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "supplier_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;

-- ----------------------------
-- Primary Key structure for table material_supplier
-- ----------------------------
ALTER TABLE "public"."material_supplier" ADD CONSTRAINT "material_supplier_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table md_equipment_type
-- ----------------------------
ALTER TABLE "public"."md_equipment_type" ADD CONSTRAINT "md_equipment_type_type_no_key" UNIQUE ("type_no");

-- ----------------------------
-- Primary Key structure for table md_equipment_type
-- ----------------------------
ALTER TABLE "public"."md_equipment_type" ADD CONSTRAINT "md_equipment_type_pkey" PRIMARY KEY ("id");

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
ALTER TABLE "public"."operation" ADD CONSTRAINT "operation_pk" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table operation_dependency
-- ----------------------------
CREATE INDEX "operation_dependency_blockedby_id_62572717" ON "public"."operation_dependency" USING btree (
  "blockedby_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operation_dependency_blockedby_id_62572717_like" ON "public"."operation_dependency" USING btree (
  "blockedby_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operation_dependency_lastmodified_98790c98" ON "public"."operation_dependency" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operation_dependency_operation_id_35319142" ON "public"."operation_dependency" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operation_dependency_operation_id_35319142_like" ON "public"."operation_dependency" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operation_dependency_source_a09f5991" ON "public"."operation_dependency" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operation_dependency_source_a09f5991_like" ON "public"."operation_dependency" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table operation_dependency
-- ----------------------------
ALTER TABLE "public"."operation_dependency" ADD CONSTRAINT "operation_dependency_operation_id_blockedby_id_4dcba5d2_uniq" UNIQUE ("operation_id", "blockedby_id");

-- ----------------------------
-- Primary Key structure for table operation_dependency
-- ----------------------------
ALTER TABLE "public"."operation_dependency" ADD CONSTRAINT "operation_dependency_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table operation_p
-- ----------------------------
CREATE INDEX "idx_operation_item_sync" ON "public"."operation_p" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_operation_name_sync" ON "public"."operation_p" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table operation_p
-- ----------------------------
ALTER TABLE "public"."operation_p" ADD CONSTRAINT "operation_name_uniq" UNIQUE ("name");

-- ----------------------------
-- Primary Key structure for table operation_p
-- ----------------------------
ALTER TABLE "public"."operation_p" ADD CONSTRAINT "operation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table operationmaterial
-- ----------------------------
CREATE INDEX "operationmaterial_item_id_28620151" ON "public"."operationmaterial" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_item_id_28620151_like" ON "public"."operationmaterial" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_lastmodified_7d681437" ON "public"."operationmaterial" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_location_id_fc6a5419" ON "public"."operationmaterial" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_location_id_fc6a5419_like" ON "public"."operationmaterial" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_operation_id_16390afe" ON "public"."operationmaterial" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_operation_id_16390afe_like" ON "public"."operationmaterial" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_source_23df2f19" ON "public"."operationmaterial" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationmaterial_source_23df2f19_like" ON "public"."operationmaterial" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table operationmaterial
-- ----------------------------
ALTER TABLE "public"."operationmaterial" ADD CONSTRAINT "operationmaterial_operation_id_item_id_eff_7b6f7888_uniq" UNIQUE ("operation_id", "item_id", "effective_start");

-- ----------------------------
-- Primary Key structure for table operationmaterial
-- ----------------------------
ALTER TABLE "public"."operationmaterial" ADD CONSTRAINT "operationmaterial_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table operationplan
-- ----------------------------
CREATE INDEX "operationplan_batch_7b1fb8c0" ON "public"."operationplan" USING btree (
  "batch" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_batch_7b1fb8c0_like" ON "public"."operationplan" USING btree (
  "batch" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_demand_id_a7eb4f8e" ON "public"."operationplan" USING btree (
  "project_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_destination_id_0d6c8967" ON "public"."operationplan" USING btree (
  "destination_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_enddate_0e3b28fa" ON "public"."operationplan" USING btree (
  "enddate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_forecast_e834ee69" ON "public"."operationplan" USING btree (
  "forecast" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_forecast_e834ee69_like" ON "public"."operationplan" USING btree (
  "forecast" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_item_id_72b4e129" ON "public"."operationplan" USING btree (
  "gongdan_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_lastmodified_d029ce29" ON "public"."operationplan" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_location_id_4d4d4500" ON "public"."operationplan" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_name_c3328bd1" ON "public"."operationplan" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_name_c3328bd1_like" ON "public"."operationplan" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_operation_id_69023c92" ON "public"."operationplan" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_origin_id_51456690" ON "public"."operationplan" USING btree (
  "origin_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_owner_id_ebfd6581" ON "public"."operationplan" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_reference_cf6ec407_like" ON "public"."operationplan" USING btree (
  "reference" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_source_dd93f249" ON "public"."operationplan" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_source_dd93f249_like" ON "public"."operationplan" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_startdate_f17558d8" ON "public"."operationplan" USING btree (
  "startdate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_supplier_id_baa403a2" ON "public"."operationplan" USING btree (
  "mold_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_type_7f5a4a83" ON "public"."operationplan" USING btree (
  "type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplan_type_7f5a4a83_like" ON "public"."operationplan" USING btree (
  "type" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table operationplan
-- ----------------------------
ALTER TABLE "public"."operationplan" ADD CONSTRAINT "operationplan_pkey" PRIMARY KEY ("reference");

-- ----------------------------
-- Indexes structure for table operationplanmaterial
-- ----------------------------
CREATE INDEX "operationplanmaterial_flowdate_b12a33db" ON "public"."operationplanmaterial" USING btree (
  "flowdate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_item_id_5dd1e449" ON "public"."operationplanmaterial" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_item_id_5dd1e449_like" ON "public"."operationplanmaterial" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_lastmodified_1ad81422" ON "public"."operationplanmaterial" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_location_id_c6676d9e" ON "public"."operationplanmaterial" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_location_id_c6676d9e_like" ON "public"."operationplanmaterial" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_operationplan_id_9bc72dd2" ON "public"."operationplanmaterial" USING btree (
  "operationplan_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_operationplan_id_9bc72dd2_like" ON "public"."operationplanmaterial" USING btree (
  "operationplan_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_source_fac8c226" ON "public"."operationplanmaterial" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationplanmaterial_source_fac8c226_like" ON "public"."operationplanmaterial" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "opplanmat_itemloc" ON "public"."operationplanmaterial" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table operationplanmaterial
-- ----------------------------
ALTER TABLE "public"."operationplanmaterial" ADD CONSTRAINT "operationplanmaterial_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table operationplanresource
-- ----------------------------
CREATE INDEX "idx_opr_operationplan_sync" ON "public"."operationplanresource" USING btree (
  "operationplan_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_opr_resource_sync" ON "public"."operationplanresource" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Indexes structure for table operationresource
-- ----------------------------
CREATE INDEX "operationresource_lastmodified_5bbb4047" ON "public"."operationresource" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "operationresource_operation_id_03b07e52" ON "public"."operationresource" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationresource_resource_id_63487dbf" ON "public"."operationresource" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationresource_skill_id_fe88f104" ON "public"."operationresource" USING btree (
  "skill_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationresource_source_db660d68" ON "public"."operationresource" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "operationresource_source_db660d68_like" ON "public"."operationresource" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table operationresource
-- ----------------------------
ALTER TABLE "public"."operationresource" ADD CONSTRAINT "operationresource_operation_id_resource_id_d00c8d0a_uniq" UNIQUE ("operation_id", "resource_id", "effective_start");

-- ----------------------------
-- Primary Key structure for table operationresource
-- ----------------------------
ALTER TABLE "public"."operationresource" ADD CONSTRAINT "operationresource_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table out_constraint
-- ----------------------------
CREATE INDEX "out_constraint_demand_331fc526" ON "public"."out_constraint" USING btree (
  "demand" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_demand_331fc526_like" ON "public"."out_constraint" USING btree (
  "demand" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_enddate_f31c3d29" ON "public"."out_constraint" USING btree (
  "enddate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_entity_0a86d7de" ON "public"."out_constraint" USING btree (
  "entity" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_entity_0a86d7de_like" ON "public"."out_constraint" USING btree (
  "entity" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_forecast_d4878a75" ON "public"."out_constraint" USING btree (
  "forecast" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_forecast_d4878a75_like" ON "public"."out_constraint" USING btree (
  "forecast" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_item_732edf5b" ON "public"."out_constraint" USING btree (
  "item" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_item_732edf5b_like" ON "public"."out_constraint" USING btree (
  "item" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_name_a1752979" ON "public"."out_constraint" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_name_a1752979_like" ON "public"."out_constraint" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_owner_d64f000c" ON "public"."out_constraint" USING btree (
  "owner" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_owner_d64f000c_like" ON "public"."out_constraint" USING btree (
  "owner" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_constraint_startdate_d684717a" ON "public"."out_constraint" USING btree (
  "startdate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table out_constraint
-- ----------------------------
ALTER TABLE "public"."out_constraint" ADD CONSTRAINT "out_constraint_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table out_problem
-- ----------------------------
CREATE INDEX "out_problem_enddate_9cbe376a" ON "public"."out_problem" USING btree (
  "enddate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "out_problem_entity_533fb18c" ON "public"."out_problem" USING btree (
  "entity" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_problem_entity_533fb18c_like" ON "public"."out_problem" USING btree (
  "entity" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_problem_name_3a06e3e3" ON "public"."out_problem" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_problem_name_3a06e3e3_like" ON "public"."out_problem" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_problem_owner_fa0cea8e" ON "public"."out_problem" USING btree (
  "owner" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "out_problem_owner_fa0cea8e_like" ON "public"."out_problem" USING btree (
  "owner" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "out_problem_startdate_c9d5e002" ON "public"."out_problem" USING btree (
  "startdate" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table out_problem
-- ----------------------------
ALTER TABLE "public"."out_problem" ADD CONSTRAINT "out_problem_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table out_resourceplan
-- ----------------------------
ALTER TABLE "public"."out_resourceplan" ADD CONSTRAINT "out_resourceplan_resource_startdate_9e34b66d_uniq" UNIQUE ("resource", "startdate");

-- ----------------------------
-- Primary Key structure for table out_resourceplan
-- ----------------------------
ALTER TABLE "public"."out_resourceplan" ADD CONSTRAINT "out_resourceplan_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_order_no_key" UNIQUE ("order_no");

-- ----------------------------
-- Primary Key structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table outsource_package_order
-- ----------------------------
ALTER TABLE "public"."outsource_package_order" ADD CONSTRAINT "outsource_package_order_package_no_key" UNIQUE ("package_no");

-- ----------------------------
-- Primary Key structure for table outsource_package_order
-- ----------------------------
ALTER TABLE "public"."outsource_package_order" ADD CONSTRAINT "outsource_package_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table outsource_tracking
-- ----------------------------
ALTER TABLE "public"."outsource_tracking" ADD CONSTRAINT "outsource_tracking_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table pan_jiang
-- ----------------------------
CREATE INDEX "pan_jiang_cycle_idx" ON "public"."pan_jiang" USING btree (
  "cycle_no" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "pan_jiang_lastmodified_idx" ON "public"."pan_jiang" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "pan_jiang_source_idx" ON "public"."pan_jiang" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table pan_jiang
-- ----------------------------
ALTER TABLE "public"."pan_jiang" ADD CONSTRAINT "pan_jiang_resource_id_key" UNIQUE ("resource_id");

-- ----------------------------
-- Primary Key structure for table pan_jiang
-- ----------------------------
ALTER TABLE "public"."pan_jiang" ADD CONSTRAINT "pan_jiang_pkey" PRIMARY KEY ("pan_jiang_id");

-- ----------------------------
-- Indexes structure for table part
-- ----------------------------
CREATE UNIQUE INDEX "uk_part_mold_part_no" ON "public"."part" USING btree (
  COALESCE(mold_id, 0::bigint) "pg_catalog"."int8_ops" ASC NULLS LAST,
  "part_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table part
-- ----------------------------
ALTER TABLE "public"."part" ADD CONSTRAINT "part_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table part_check_detail
-- ----------------------------
ALTER TABLE "public"."part_check_detail" ADD CONSTRAINT "part_check_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table part_check_record
-- ----------------------------
ALTER TABLE "public"."part_check_record" ADD CONSTRAINT "part_check_record_check_no_key" UNIQUE ("check_no");

-- ----------------------------
-- Primary Key structure for table part_check_record
-- ----------------------------
ALTER TABLE "public"."part_check_record" ADD CONSTRAINT "part_check_record_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table part_nc_requirement
-- ----------------------------
ALTER TABLE "public"."part_nc_requirement" ADD CONSTRAINT "part_nc_requirement_pkey" PRIMARY KEY ("id");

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
-- Indexes structure for table procedure_work_report
-- ----------------------------
CREATE INDEX "idx_procedure_work_report_order_ref" ON "public"."procedure_work_report" USING btree (
  "order_ref" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_procedure_work_report_report_time" ON "public"."procedure_work_report" USING btree (
  "report_time" "pg_catalog"."timestamp_ops" DESC NULLS FIRST
);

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
-- Primary Key structure for table process_operation_face
-- ----------------------------
ALTER TABLE "public"."process_operation_face" ADD CONSTRAINT "process_operation_face_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table production_exception
-- ----------------------------
ALTER TABLE "public"."production_exception" ADD CONSTRAINT "production_exception_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table production_exception_machine_fault
-- ----------------------------
CREATE UNIQUE INDEX "idx_pe_machine_fault_exception_id" ON "public"."production_exception_machine_fault" USING btree (
  "exception_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "idx_pe_machine_fault_resource_id" ON "public"."production_exception_machine_fault" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table production_exception_machine_fault
-- ----------------------------
ALTER TABLE "public"."production_exception_machine_fault" ADD CONSTRAINT "production_exception_machine_fault_exception_id_key" UNIQUE ("exception_id");

-- ----------------------------
-- Primary Key structure for table production_exception_machine_fault
-- ----------------------------
ALTER TABLE "public"."production_exception_machine_fault" ADD CONSTRAINT "production_exception_machine_fault_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table production_schedule
-- ----------------------------
ALTER TABLE "public"."production_schedule" ADD CONSTRAINT "production_schedule_schedule_no_key" UNIQUE ("schedule_no");

-- ----------------------------
-- Primary Key structure for table production_schedule
-- ----------------------------
ALTER TABLE "public"."production_schedule" ADD CONSTRAINT "production_schedule_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table production_schedule_detail
-- ----------------------------
ALTER TABLE "public"."production_schedule_detail" ADD CONSTRAINT "production_schedule_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table project
-- ----------------------------
ALTER TABLE "public"."project" ADD CONSTRAINT "project_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table project_node
-- ----------------------------
ALTER TABLE "public"."project_node" ADD CONSTRAINT "project_node_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_direct_delivery
-- ----------------------------
CREATE INDEX "idx_purchase_direct_delivery_detail_id" ON "public"."purchase_direct_delivery" USING btree (
  "purchase_order_detail_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;
CREATE INDEX "idx_purchase_direct_delivery_order_id" ON "public"."purchase_direct_delivery" USING btree (
  "purchase_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;
CREATE INDEX "idx_purchase_direct_delivery_processor_id" ON "public"."purchase_direct_delivery" USING btree (
  "outsource_processor_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;
CREATE INDEX "idx_purchase_direct_delivery_status" ON "public"."purchase_direct_delivery" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;

-- ----------------------------
-- Uniques structure for table purchase_direct_delivery
-- ----------------------------
ALTER TABLE "public"."purchase_direct_delivery" ADD CONSTRAINT "purchase_direct_delivery_delivery_no_key" UNIQUE ("delivery_no");

-- ----------------------------
-- Primary Key structure for table purchase_direct_delivery
-- ----------------------------
ALTER TABLE "public"."purchase_direct_delivery" ADD CONSTRAINT "purchase_direct_delivery_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_direct_delivery_confirm
-- ----------------------------
CREATE INDEX "idx_purchase_direct_delivery_confirm_delivery_id" ON "public"."purchase_direct_delivery_confirm" USING btree (
  "direct_delivery_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table purchase_direct_delivery_confirm
-- ----------------------------
ALTER TABLE "public"."purchase_direct_delivery_confirm" ADD CONSTRAINT "purchase_direct_delivery_confirm_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_order
-- ----------------------------
CREATE INDEX "idx_purchase_order_status" ON "public"."purchase_order" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE UNIQUE INDEX "uk_purchase_order_no" ON "public"."purchase_order" USING btree (
  "order_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table purchase_order
-- ----------------------------
ALTER TABLE "public"."purchase_order" ADD CONSTRAINT "purchase_order_order_no_key" UNIQUE ("order_no");

-- ----------------------------
-- Primary Key structure for table purchase_order
-- ----------------------------
ALTER TABLE "public"."purchase_order" ADD CONSTRAINT "purchase_order_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_order_detail
-- ----------------------------
CREATE INDEX "idx_pod_quote_id" ON "public"."purchase_order_detail" USING btree (
  "quote_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table purchase_order_detail
-- ----------------------------
ALTER TABLE "public"."purchase_order_detail" ADD CONSTRAINT "purchase_order_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table purchase_request
-- ----------------------------
ALTER TABLE "public"."purchase_request" ADD CONSTRAINT "purchase_request_request_no_key" UNIQUE ("request_no");

-- ----------------------------
-- Primary Key structure for table purchase_request
-- ----------------------------
ALTER TABLE "public"."purchase_request" ADD CONSTRAINT "purchase_request_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_request_detail
-- ----------------------------
CREATE INDEX "idx_prd_need_inquiry" ON "public"."purchase_request_detail" USING btree (
  "need_inquiry" "pg_catalog"."int2_ops" ASC NULLS LAST,
  "inquiry_status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_prd_quote_id" ON "public"."purchase_request_detail" USING btree (
  "quote_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_prd_request_supplier_mold" ON "public"."purchase_request_detail" USING btree (
  "request_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "supplier_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "mold_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_prd_supplier_id" ON "public"."purchase_request_detail" USING btree (
  "supplier_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table purchase_request_detail
-- ----------------------------
ALTER TABLE "public"."purchase_request_detail" ADD CONSTRAINT "purchase_request_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_supplier_delivery
-- ----------------------------
CREATE INDEX "idx_purchase_supplier_delivery_order_id" ON "public"."purchase_supplier_delivery" USING btree (
  "purchase_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;
CREATE INDEX "idx_purchase_supplier_delivery_partner_id" ON "public"."purchase_supplier_delivery" USING btree (
  "partner_id" "pg_catalog"."int8_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;
CREATE INDEX "idx_purchase_supplier_delivery_status" ON "public"."purchase_supplier_delivery" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
) WHERE COALESCE(is_deleted::integer, 0) = 0;

-- ----------------------------
-- Uniques structure for table purchase_supplier_delivery
-- ----------------------------
ALTER TABLE "public"."purchase_supplier_delivery" ADD CONSTRAINT "purchase_supplier_delivery_delivery_no_key" UNIQUE ("delivery_no");

-- ----------------------------
-- Primary Key structure for table purchase_supplier_delivery
-- ----------------------------
ALTER TABLE "public"."purchase_supplier_delivery" ADD CONSTRAINT "purchase_supplier_delivery_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table purchase_supplier_delivery_detail
-- ----------------------------
CREATE INDEX "idx_purchase_supplier_delivery_detail_delivery_id" ON "public"."purchase_supplier_delivery_detail" USING btree (
  "delivery_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_purchase_supplier_delivery_detail_order_detail_id" ON "public"."purchase_supplier_delivery_detail" USING btree (
  "purchase_order_detail_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table purchase_supplier_delivery_detail
-- ----------------------------
ALTER TABLE "public"."purchase_supplier_delivery_detail" ADD CONSTRAINT "purchase_supplier_delivery_detail_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table quality_agreement
-- ----------------------------
ALTER TABLE "public"."quality_agreement" ADD CONSTRAINT "quality_agreement_agreement_no_key" UNIQUE ("agreement_no");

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
CREATE INDEX "ix_repair_order_acceptance_repair_order_id" ON "public"."repair_order_acceptance" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_acceptance
-- ----------------------------
ALTER TABLE "public"."repair_order_acceptance" ADD CONSTRAINT "repair_order_acceptance_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_action_log
-- ----------------------------
CREATE INDEX "ix_repair_order_action_log_repair_order_id" ON "public"."repair_order_action_log" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_action_log
-- ----------------------------
ALTER TABLE "public"."repair_order_action_log" ADD CONSTRAINT "repair_order_action_log_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_plan
-- ----------------------------
CREATE INDEX "ix_repair_order_plan_repair_order_id" ON "public"."repair_order_plan" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_plan
-- ----------------------------
ALTER TABLE "public"."repair_order_plan" ADD CONSTRAINT "repair_order_plan_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_progress
-- ----------------------------
CREATE INDEX "ix_repair_order_progress_repair_order_id" ON "public"."repair_order_progress" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_progress
-- ----------------------------
ALTER TABLE "public"."repair_order_progress" ADD CONSTRAINT "repair_order_progress_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table repair_order_review
-- ----------------------------
CREATE INDEX "ix_repair_order_review_repair_order_id" ON "public"."repair_order_review" USING btree (
  "repair_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table repair_order_review
-- ----------------------------
ALTER TABLE "public"."repair_order_review" ADD CONSTRAINT "repair_order_review_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table resource
-- ----------------------------
CREATE INDEX "resource_available_id_aed8531f" ON "public"."resource" USING btree (
  "available_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_category_52b51774" ON "public"."resource" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_category_52b51774_like" ON "public"."resource" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "resource_efficiency_calendar_id_3712a31c" ON "public"."resource" USING btree (
  "efficiency_calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_lastmodified_c3ad3e9d" ON "public"."resource" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "resource_lft_4f99eefd" ON "public"."resource" USING btree (
  "lft" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "resource_location_id_9413174f" ON "public"."resource" USING btree (
  "location_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_machine_precision_9aef96f0" ON "public"."resource" USING btree (
  "machine_precision" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_machine_precision_9aef96f0_like" ON "public"."resource" USING btree (
  "machine_precision" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "resource_machine_status_c68b1058" ON "public"."resource" USING btree (
  "machine_status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_machine_status_c68b1058_like" ON "public"."resource" USING btree (
  "machine_status" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "resource_machine_type_d1769628" ON "public"."resource" USING btree (
  "machine_type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_machine_type_d1769628_like" ON "public"."resource" USING btree (
  "machine_type" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "resource_maintenance_date_f9d3fd46" ON "public"."resource" USING btree (
  "maintenance_date" "pg_catalog"."date_ops" ASC NULLS LAST
);
CREATE INDEX "resource_maintenance_end_c6371aff" ON "public"."resource" USING btree (
  "maintenance_end" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "resource_maintenance_start_78362e58" ON "public"."resource" USING btree (
  "maintenance_start" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "resource_maximum_calendar_id_e8f202d9" ON "public"."resource" USING btree (
  "maximum_calendar_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_name_34067ea0_like" ON "public"."resource" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "resource_overloadcount_b3bfa048" ON "public"."resource" USING btree (
  "overloadcount" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "resource_owner_id_835c3c7f" ON "public"."resource" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_rated_capacity_hours_828d66dd" ON "public"."resource" USING btree (
  "rated_capacity_hours" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "resource_setupmatrix_id_7355f4de" ON "public"."resource" USING btree (
  "setupmatrix_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_source_adc29334" ON "public"."resource" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_source_adc29334_like" ON "public"."resource" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "resource_subcategory_b0059b8b" ON "public"."resource" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_subcategory_b0059b8b_like" ON "public"."resource" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "resource_workshop_f188fa18" ON "public"."resource" USING btree (
  "workshop" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "resource_workshop_f188fa18_like" ON "public"."resource" USING btree (
  "workshop" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Checks structure for table resource
-- ----------------------------
ALTER TABLE "public"."resource" ADD CONSTRAINT "resource_lvl_check" CHECK (lvl >= 0);
ALTER TABLE "public"."resource" ADD CONSTRAINT "resource_lft_check" CHECK (lft >= 0);
ALTER TABLE "public"."resource" ADD CONSTRAINT "resource_rght_check" CHECK (rght >= 0);

-- ----------------------------
-- Primary Key structure for table resource
-- ----------------------------
ALTER TABLE "public"."resource" ADD CONSTRAINT "resource_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Uniques structure for table resourceskill
-- ----------------------------
ALTER TABLE "public"."resourceskill" ADD CONSTRAINT "resourceskill_resource_id_skill_id_uniq" UNIQUE ("resource_id", "skill_id");

-- ----------------------------
-- Primary Key structure for table resourceskill
-- ----------------------------
ALTER TABLE "public"."resourceskill" ADD CONSTRAINT "resourceskill_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table resourceskill_copy1
-- ----------------------------
ALTER TABLE "public"."resourceskill_copy1" ADD CONSTRAINT "resourceskill_copy1_resource_id_skill_id_key" UNIQUE ("resource_id", "skill_id");

-- ----------------------------
-- Primary Key structure for table resourceskill_copy1
-- ----------------------------
ALTER TABLE "public"."resourceskill_copy1" ADD CONSTRAINT "resourceskill_copy1_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table resourceskill_copy2
-- ----------------------------
ALTER TABLE "public"."resourceskill_copy2" ADD CONSTRAINT "resourceskill_copy2_resource_id_skill_id_key" UNIQUE ("resource_id", "skill_id");

-- ----------------------------
-- Primary Key structure for table resourceskill_copy2
-- ----------------------------
ALTER TABLE "public"."resourceskill_copy2" ADD CONSTRAINT "resourceskill_copy2_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table schedule_trigger_event
-- ----------------------------
ALTER TABLE "public"."schedule_trigger_event" ADD CONSTRAINT "schedule_trigger_event_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table scheduling_constraint
-- ----------------------------
ALTER TABLE "public"."scheduling_constraint" ADD CONSTRAINT "scheduling_constraint_pkey" PRIMARY KEY ("constraint_id");

-- ----------------------------
-- Indexes structure for table scheduling_event
-- ----------------------------
CREATE INDEX "scheduling_event_created_at_idx" ON "public"."scheduling_event" USING btree (
  "created_at" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "scheduling_event_database_alias_idx" ON "public"."scheduling_event" USING btree (
  "database_alias" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "scheduling_event_event_type_idx" ON "public"."scheduling_event" USING btree (
  "event_type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "scheduling_event_lastmodified_idx" ON "public"."scheduling_event" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "scheduling_event_plan_version_idx" ON "public"."scheduling_event" USING btree (
  "plan_version" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "scheduling_event_scope_key_idx" ON "public"."scheduling_event" USING btree (
  "scope_key" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "scheduling_event_scope_type_idx" ON "public"."scheduling_event" USING btree (
  "scope_type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "scheduling_event_source_1ad97c_idx" ON "public"."scheduling_event" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table scheduling_event
-- ----------------------------
ALTER TABLE "public"."scheduling_event" ADD CONSTRAINT "scheduling_event_pkey" PRIMARY KEY ("event_id");

-- ----------------------------
-- Indexes structure for table setup_execution
-- ----------------------------
CREATE INDEX "setup_execution_equipment_idx" ON "public"."setup_execution" USING btree (
  "equipment_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "setup_execution_setup_type_idx" ON "public"."setup_execution" USING btree (
  "setup_type_id" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "setup_execution_start_time_idx" ON "public"."setup_execution" USING btree (
  "start_time" "pg_catalog"."timestamp_ops" ASC NULLS LAST
);
CREATE INDEX "setup_execution_status_idx" ON "public"."setup_execution" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table setup_execution
-- ----------------------------
ALTER TABLE "public"."setup_execution" ADD CONSTRAINT "setup_execution_pkey" PRIMARY KEY ("execution_id");

-- ----------------------------
-- Primary Key structure for table setup_type
-- ----------------------------
ALTER TABLE "public"."setup_type" ADD CONSTRAINT "setup_type_pkey" PRIMARY KEY ("setup_type_id");

-- ----------------------------
-- Indexes structure for table setupmatrix
-- ----------------------------
CREATE INDEX "setupmatrix_lastmodified_1d09a87a" ON "public"."setupmatrix" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "setupmatrix_name_f768c1c1_like" ON "public"."setupmatrix" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "setupmatrix_source_dccd217b" ON "public"."setupmatrix" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "setupmatrix_source_dccd217b_like" ON "public"."setupmatrix" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table setupmatrix
-- ----------------------------
ALTER TABLE "public"."setupmatrix" ADD CONSTRAINT "setupmatrix_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table setuprule
-- ----------------------------
CREATE INDEX "setuprule_lastmodified_b27b57a7" ON "public"."setuprule" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "setuprule_resource_id_02a808c6" ON "public"."setuprule" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "setuprule_resource_id_02a808c6_like" ON "public"."setuprule" USING btree (
  "resource_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "setuprule_setupmatrix_id_4103adbb" ON "public"."setuprule" USING btree (
  "setupmatrix_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "setuprule_setupmatrix_id_4103adbb_like" ON "public"."setuprule" USING btree (
  "setupmatrix_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "setuprule_source_a1cc9a96" ON "public"."setuprule" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "setuprule_source_a1cc9a96_like" ON "public"."setuprule" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table setuprule
-- ----------------------------
ALTER TABLE "public"."setuprule" ADD CONSTRAINT "setuprule_setupmatrix_id_priority_12453c33_uniq" UNIQUE ("setupmatrix_id", "priority");

-- ----------------------------
-- Primary Key structure for table setuprule
-- ----------------------------
ALTER TABLE "public"."setuprule" ADD CONSTRAINT "setuprule_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table skill
-- ----------------------------
ALTER TABLE "public"."skill" ADD CONSTRAINT "skill_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table suboperation
-- ----------------------------
CREATE INDEX "suboperation_lastmodified_cda144ea" ON "public"."suboperation" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "suboperation_operation_id_80b197db" ON "public"."suboperation" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "suboperation_operation_id_80b197db_like" ON "public"."suboperation" USING btree (
  "operation_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "suboperation_source_f039e793" ON "public"."suboperation" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "suboperation_source_f039e793_like" ON "public"."suboperation" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "suboperation_suboperation_id_011e580a" ON "public"."suboperation" USING btree (
  "suboperation_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "suboperation_suboperation_id_011e580a_like" ON "public"."suboperation" USING btree (
  "suboperation_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table suboperation
-- ----------------------------
ALTER TABLE "public"."suboperation" ADD CONSTRAINT "suboperation_operation_id_suboperatio_7af2de3d_uniq" UNIQUE ("operation_id", "suboperation_id", "effective_start");

-- ----------------------------
-- Primary Key structure for table suboperation
-- ----------------------------
ALTER TABLE "public"."suboperation" ADD CONSTRAINT "suboperation_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Indexes structure for table supplier
-- ----------------------------
CREATE INDEX "supplier_available_id_2759f10d" ON "public"."supplier" USING btree (
  "available_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_available_id_2759f10d_like" ON "public"."supplier" USING btree (
  "available_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_category_09f74d98" ON "public"."supplier" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_category_09f74d98_like" ON "public"."supplier" USING btree (
  "category" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_daily_capacity_3bf29def" ON "public"."supplier" USING btree (
  "daily_capacity" "pg_catalog"."numeric_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_lastmodified_bf32e001" ON "public"."supplier" USING btree (
  "lastmodified" "pg_catalog"."timestamptz_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_lft_4aeb5393" ON "public"."supplier" USING btree (
  "lft" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_name_e33e3d17_like" ON "public"."supplier" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_outsource_processes_240d92f8" ON "public"."supplier" USING btree (
  "outsource_processes" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_outsource_processes_240d92f8_like" ON "public"."supplier" USING btree (
  "outsource_processes" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_owner_id_0ae43827" ON "public"."supplier" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_owner_id_0ae43827_like" ON "public"."supplier" USING btree (
  "owner_id" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_quality_rating_2789380f" ON "public"."supplier" USING btree (
  "quality_rating" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_quality_rating_2789380f_like" ON "public"."supplier" USING btree (
  "quality_rating" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_source_41e62554" ON "public"."supplier" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_source_41e62554_like" ON "public"."supplier" USING btree (
  "source" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_standard_cycle_days_3e7daed7" ON "public"."supplier" USING btree (
  "standard_cycle_days" "pg_catalog"."int4_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_subcategory_6c68826a" ON "public"."supplier" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "supplier_subcategory_6c68826a_like" ON "public"."supplier" USING btree (
  "subcategory" COLLATE "pg_catalog"."default" "pg_catalog"."varchar_pattern_ops" ASC NULLS LAST
);

-- ----------------------------
-- Checks structure for table supplier
-- ----------------------------
ALTER TABLE "public"."supplier" ADD CONSTRAINT "supplier_rght_check" CHECK (rght >= 0);
ALTER TABLE "public"."supplier" ADD CONSTRAINT "supplier_lvl_check" CHECK (lvl >= 0);
ALTER TABLE "public"."supplier" ADD CONSTRAINT "supplier_lft_check" CHECK (lft >= 0);

-- ----------------------------
-- Primary Key structure for table supplier
-- ----------------------------
ALTER TABLE "public"."supplier" ADD CONSTRAINT "supplier_pkey" PRIMARY KEY ("name");

-- ----------------------------
-- Indexes structure for table supplier_material_quote
-- ----------------------------
CREATE INDEX "idx_smq_default_material" ON "public"."supplier_material_quote" USING btree (
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "is_default" "pg_catalog"."int2_ops" ASC NULLS LAST
) WHERE is_deleted = 0;
CREATE INDEX "idx_smq_material_status_valid" ON "public"."supplier_material_quote" USING btree (
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "valid_from" "pg_catalog"."date_ops" ASC NULLS LAST,
  "valid_to" "pg_catalog"."date_ops" ASC NULLS LAST
);
CREATE INDEX "idx_smq_partner_material" ON "public"."supplier_material_quote" USING btree (
  "partner_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "material_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table supplier_material_quote
-- ----------------------------
ALTER TABLE "public"."supplier_material_quote" ADD CONSTRAINT "supplier_material_quote_pkey" PRIMARY KEY ("id");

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
-- Indexes structure for table tooling_adaptation
-- ----------------------------
CREATE INDEX "tooling_adaptation_equipment_idx" ON "public"."tooling_adaptation" USING btree (
  "equipment_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "tooling_adaptation_resource_idx" ON "public"."tooling_adaptation" USING btree (
  "resource_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table tooling_adaptation
-- ----------------------------
ALTER TABLE "public"."tooling_adaptation" ADD CONSTRAINT "tooling_adaptation_pkey" PRIMARY KEY ("adaptation_id");

-- ----------------------------
-- Indexes structure for table tooling_library
-- ----------------------------
CREATE INDEX "tooling_library_category_idx" ON "public"."tooling_library" USING btree (
  "tool_category" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "tooling_library_status_idx" ON "public"."tooling_library" USING btree (
  "tool_status" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "tooling_library_type_idx" ON "public"."tooling_library" USING btree (
  "tool_type" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table tooling_library
-- ----------------------------
ALTER TABLE "public"."tooling_library" ADD CONSTRAINT "tooling_library_tool_code_key" UNIQUE ("tool_code");

-- ----------------------------
-- Primary Key structure for table tooling_library
-- ----------------------------
ALTER TABLE "public"."tooling_library" ADD CONSTRAINT "tooling_library_pkey" PRIMARY KEY ("tool_id");

-- ----------------------------
-- Indexes structure for table tooling_temperature
-- ----------------------------
CREATE INDEX "tooling_temperature_resource_idx" ON "public"."tooling_temperature" USING btree (
  "resource_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table tooling_temperature
-- ----------------------------
ALTER TABLE "public"."tooling_temperature" ADD CONSTRAINT "tooling_temperature_pkey" PRIMARY KEY ("temperature_id");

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
-- Indexes structure for table user_work_time
-- ----------------------------
CREATE INDEX "idx_user_work_time_status" ON "public"."user_work_time" USING btree (
  "status" COLLATE "pg_catalog"."default" "pg_catalog"."bpchar_ops" ASC NULLS LAST,
  "is_deleted" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_user_work_time_user_date" ON "public"."user_work_time" USING btree (
  "user_id" "pg_catalog"."int8_ops" ASC NULLS LAST,
  "work_date" "pg_catalog"."date_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table user_work_time
-- ----------------------------
ALTER TABLE "public"."user_work_time" ADD CONSTRAINT "user_work_time_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table warehouse
-- ----------------------------
ALTER TABLE "public"."warehouse" ADD CONSTRAINT "warehouse_warehouse_no_key" UNIQUE ("warehouse_no");

-- ----------------------------
-- Primary Key structure for table warehouse
-- ----------------------------
ALTER TABLE "public"."warehouse" ADD CONSTRAINT "warehouse_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table wf_approval_record
-- ----------------------------
ALTER TABLE "public"."wf_approval_record" ADD CONSTRAINT "wf_approval_record_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table wf_node_definition
-- ----------------------------
ALTER TABLE "public"."wf_node_definition" ADD CONSTRAINT "wf_node_definition_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Uniques structure for table wf_process_definition
-- ----------------------------
ALTER TABLE "public"."wf_process_definition" ADD CONSTRAINT "wf_process_definition_process_code_key" UNIQUE ("process_code");

-- ----------------------------
-- Primary Key structure for table wf_process_definition
-- ----------------------------
ALTER TABLE "public"."wf_process_definition" ADD CONSTRAINT "wf_process_definition_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Primary Key structure for table wf_process_instance
-- ----------------------------
ALTER TABLE "public"."wf_process_instance" ADD CONSTRAINT "wf_process_instance_pkey" PRIMARY KEY ("id");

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
CREATE INDEX "idx_work_order_schedule_status" ON "public"."work_order" USING btree (
  "schedule_status" "pg_catalog"."int2_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_order_status" ON "public"."work_order" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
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
CREATE INDEX "idx_work_report_order_ref_link" ON "public"."work_report" USING btree (
  "order_ref" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_work_report_order_ref_sync" ON "public"."work_report" USING btree (
  "order_ref" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table work_report
-- ----------------------------
ALTER TABLE "public"."work_report" ADD CONSTRAINT "work_report_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Foreign Keys structure for table auth_group_permissions
-- ----------------------------
ALTER TABLE "public"."auth_group_permissions" ADD CONSTRAINT "auth_group_permissio_permission_id_84c5c92e_fk_auth_perm" FOREIGN KEY ("permission_id") REFERENCES "public"."auth_permission" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."auth_group_permissions" ADD CONSTRAINT "auth_group_permissions_group_id_b120cbf9_fk_auth_group_id" FOREIGN KEY ("group_id") REFERENCES "public"."auth_group" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table buffer
-- ----------------------------
ALTER TABLE "public"."buffer" ADD CONSTRAINT "buffer_item_id_693329bb_fk_item_name" FOREIGN KEY ("item_id") REFERENCES "public"."item" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."buffer" ADD CONSTRAINT "buffer_location_id_f867a800_fk_location_name" FOREIGN KEY ("location_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."buffer" ADD CONSTRAINT "buffer_maximum_calendar_id_14f6da5f_fk_calendar_name" FOREIGN KEY ("maximum_calendar_id") REFERENCES "public"."calendar" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."buffer" ADD CONSTRAINT "buffer_minimum_calendar_id_4c3effe9_fk_calendar_name" FOREIGN KEY ("minimum_calendar_id") REFERENCES "public"."calendar" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table calendarbucket
-- ----------------------------
ALTER TABLE "public"."calendarbucket" ADD CONSTRAINT "calendarbucket_calendar_id_19d343fa_fk_calendar_name" FOREIGN KEY ("calendar_id") REFERENCES "public"."calendar" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_apikey
-- ----------------------------
ALTER TABLE "public"."common_apikey" ADD CONSTRAINT "common_apikey_user_id_aedd417e_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_bucketdetail
-- ----------------------------
ALTER TABLE "public"."common_bucketdetail" ADD CONSTRAINT "common_bucketdetail_bucket_id_153cfc30_fk_common_bucket_name" FOREIGN KEY ("bucket_id") REFERENCES "public"."common_bucket" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_comment
-- ----------------------------
ALTER TABLE "public"."common_comment" ADD CONSTRAINT "common_comment_content_type_id_76cb40a1_fk_django_co" FOREIGN KEY ("content_type_id") REFERENCES "public"."django_content_type" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."common_comment" ADD CONSTRAINT "common_comment_user_id_06e537fc_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_follower
-- ----------------------------
ALTER TABLE "public"."common_follower" ADD CONSTRAINT "common_follower_content_type_id_fb607dfb_fk_django_co" FOREIGN KEY ("content_type_id") REFERENCES "public"."django_content_type" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."common_follower" ADD CONSTRAINT "common_follower_user_id_57a58812_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_notification
-- ----------------------------
ALTER TABLE "public"."common_notification" ADD CONSTRAINT "common_notification_comment_id_5332033f_fk_common_comment_id" FOREIGN KEY ("comment_id") REFERENCES "public"."common_comment" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."common_notification" ADD CONSTRAINT "common_notification_follower_id_4f6052dd_fk_common_follower_id" FOREIGN KEY ("follower_id") REFERENCES "public"."common_follower" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."common_notification" ADD CONSTRAINT "common_notification_user_id_b851b5a2_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_preference
-- ----------------------------
ALTER TABLE "public"."common_preference" ADD CONSTRAINT "common_preference_user_id_fdf1ba19_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_user_groups
-- ----------------------------
ALTER TABLE "public"."common_user_groups" ADD CONSTRAINT "common_user_groups_group_id_27a26245_fk_auth_group_id" FOREIGN KEY ("group_id") REFERENCES "public"."auth_group" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."common_user_groups" ADD CONSTRAINT "common_user_groups_user_id_92ddbe7a_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table common_user_user_permissions
-- ----------------------------
ALTER TABLE "public"."common_user_user_permissions" ADD CONSTRAINT "common_user_user_per_permission_id_a6da427c_fk_auth_perm" FOREIGN KEY ("permission_id") REFERENCES "public"."auth_permission" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."common_user_user_permissions" ADD CONSTRAINT "common_user_user_permissions_user_id_56b84879_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table customer
-- ----------------------------
ALTER TABLE "public"."customer" ADD CONSTRAINT "customer_owner_id_b704a31d_fk_customer_name" FOREIGN KEY ("owner_id") REFERENCES "public"."customer" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table demand
-- ----------------------------
ALTER TABLE "public"."demand" ADD CONSTRAINT "demand_customer_id_1b56bb82_fk_customer_name" FOREIGN KEY ("customer_id") REFERENCES "public"."customer" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."demand" ADD CONSTRAINT "demand_item_id_25fef36a_fk_item_name" FOREIGN KEY ("item_id") REFERENCES "public"."item" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."demand" ADD CONSTRAINT "demand_location_id_a9bbee9a_fk_location_name" FOREIGN KEY ("location_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."demand" ADD CONSTRAINT "demand_operation_id_1871d688_fk_operation_name" FOREIGN KEY ("operation_id") REFERENCES "public"."operation_p" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table device_output_history
-- ----------------------------
ALTER TABLE "public"."device_output_history" ADD CONSTRAINT "device_output_histor_raw_event_id_14048ed1_fk_device_ru" FOREIGN KEY ("raw_event_id") REFERENCES "public"."device_runtime_raw_event" ("raw_event_id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table device_runtime_status
-- ----------------------------
ALTER TABLE "public"."device_runtime_status" ADD CONSTRAINT "device_runtime_status_resource_id_f7fdcb30_fk_resource_name" FOREIGN KEY ("resource_id") REFERENCES "public"."resource" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table django_admin_log
-- ----------------------------
ALTER TABLE "public"."django_admin_log" ADD CONSTRAINT "django_admin_log_content_type_id_c4bce8eb_fk_django_co" FOREIGN KEY ("content_type_id") REFERENCES "public"."django_content_type" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."django_admin_log" ADD CONSTRAINT "django_admin_log_user_id_c564eba6_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table execute_log
-- ----------------------------
ALTER TABLE "public"."execute_log" ADD CONSTRAINT "execute_log_user_id_1fc263b7_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table execute_schedule
-- ----------------------------
ALTER TABLE "public"."execute_schedule" ADD CONSTRAINT "execute_schedule_user_id_3c4b2ee5_fk_common_user_id" FOREIGN KEY ("user_id") REFERENCES "public"."common_user" ("id") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table item
-- ----------------------------
ALTER TABLE "public"."item" ADD CONSTRAINT "item_owner_id_7d618be3_fk" FOREIGN KEY ("owner_id") REFERENCES "public"."item" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table itemdistribution
-- ----------------------------
ALTER TABLE "public"."itemdistribution" ADD CONSTRAINT "itemdistribution_item_id_0d4b926a_fk_item_name" FOREIGN KEY ("item_id") REFERENCES "public"."item" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."itemdistribution" ADD CONSTRAINT "itemdistribution_location_id_c83a6d6b_fk_location_name" FOREIGN KEY ("location_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."itemdistribution" ADD CONSTRAINT "itemdistribution_origin_id_c3ef019b_fk_location_name" FOREIGN KEY ("origin_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."itemdistribution" ADD CONSTRAINT "itemdistribution_resource_id_efb996c3_fk_resource_name" FOREIGN KEY ("resource_id") REFERENCES "public"."resource" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table itemsupplier
-- ----------------------------
ALTER TABLE "public"."itemsupplier" ADD CONSTRAINT "itemsupplier_item_id_7848e1b0_fk_item_name" FOREIGN KEY ("item_id") REFERENCES "public"."item" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."itemsupplier" ADD CONSTRAINT "itemsupplier_location_id_17f0b23e_fk_location_name" FOREIGN KEY ("location_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."itemsupplier" ADD CONSTRAINT "itemsupplier_resource_id_8fbf345c_fk_resource_name" FOREIGN KEY ("resource_id") REFERENCES "public"."resource" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."itemsupplier" ADD CONSTRAINT "itemsupplier_supplier_id_17bda7a5_fk_supplier_name" FOREIGN KEY ("supplier_id") REFERENCES "public"."supplier" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table location
-- ----------------------------
ALTER TABLE "public"."location" ADD CONSTRAINT "location_owner_id_795de7a3_fk" FOREIGN KEY ("owner_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table operationmaterial
-- ----------------------------
ALTER TABLE "public"."operationmaterial" ADD CONSTRAINT "operationmaterial_item_id_28620151_fk_item_name" FOREIGN KEY ("item_id") REFERENCES "public"."item" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."operationmaterial" ADD CONSTRAINT "operationmaterial_location_id_fc6a5419_fk_location_name" FOREIGN KEY ("location_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."operationmaterial" ADD CONSTRAINT "operationmaterial_operation_id_16390afe_fk_operation_name" FOREIGN KEY ("operation_id") REFERENCES "public"."operation_p" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table operationplanmaterial
-- ----------------------------
ALTER TABLE "public"."operationplanmaterial" ADD CONSTRAINT "operationplanmateria_operationplan_id_9bc72dd2_fk_operation" FOREIGN KEY ("operationplan_id") REFERENCES "public"."operationplan" ("reference") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."operationplanmaterial" ADD CONSTRAINT "operationplanmaterial_item_id_5dd1e449_fk_item_name" FOREIGN KEY ("item_id") REFERENCES "public"."item" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."operationplanmaterial" ADD CONSTRAINT "operationplanmaterial_location_id_c6676d9e_fk_location_name" FOREIGN KEY ("location_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table operationplanresource
-- ----------------------------
ALTER TABLE "public"."operationplanresource" ADD CONSTRAINT "opr_operationplan_ref_fk" FOREIGN KEY ("operationplan_id") REFERENCES "public"."operationplan" ("reference") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table pan_jiang
-- ----------------------------
ALTER TABLE "public"."pan_jiang" ADD CONSTRAINT "pan_jiang_resource_fk" FOREIGN KEY ("resource_id") REFERENCES "public"."resource" ("name") ON DELETE CASCADE ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table production_exception_machine_fault
-- ----------------------------
ALTER TABLE "public"."production_exception_machine_fault" ADD CONSTRAINT "fk_pe_machine_fault_resource_id" FOREIGN KEY ("resource_id") REFERENCES "public"."resource" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION;

-- ----------------------------
-- Foreign Keys structure for table resource
-- ----------------------------
ALTER TABLE "public"."resource" ADD CONSTRAINT "resource_location_id_9413174f_fk" FOREIGN KEY ("location_id") REFERENCES "public"."location" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."resource" ADD CONSTRAINT "resource_owner_id_835c3c7f_fk" FOREIGN KEY ("owner_id") REFERENCES "public"."resource" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table setuprule
-- ----------------------------
ALTER TABLE "public"."setuprule" ADD CONSTRAINT "setuprule_resource_id_02a808c6_fk_resource_name" FOREIGN KEY ("resource_id") REFERENCES "public"."resource" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."setuprule" ADD CONSTRAINT "setuprule_setupmatrix_id_4103adbb_fk_setupmatrix_name" FOREIGN KEY ("setupmatrix_id") REFERENCES "public"."setupmatrix" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table suboperation
-- ----------------------------
ALTER TABLE "public"."suboperation" ADD CONSTRAINT "suboperation_operation_id_80b197db_fk_operation_name" FOREIGN KEY ("operation_id") REFERENCES "public"."operation_p" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."suboperation" ADD CONSTRAINT "suboperation_suboperation_id_011e580a_fk_operation_name" FOREIGN KEY ("suboperation_id") REFERENCES "public"."operation_p" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table supplier
-- ----------------------------
ALTER TABLE "public"."supplier" ADD CONSTRAINT "supplier_available_id_2759f10d_fk_calendar_name" FOREIGN KEY ("available_id") REFERENCES "public"."calendar" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE "public"."supplier" ADD CONSTRAINT "supplier_owner_id_0ae43827_fk_supplier_name" FOREIGN KEY ("owner_id") REFERENCES "public"."supplier" ("name") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;

-- ----------------------------
-- Foreign Keys structure for table work_report
-- ----------------------------
ALTER TABLE "public"."work_report" ADD CONSTRAINT "work_report_order_ref_fk" FOREIGN KEY ("order_ref") REFERENCES "public"."operationplan" ("reference") ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY DEFERRED;
