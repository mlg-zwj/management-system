/*
 Navicat Premium Dump SQL

 Source Server         : 178
 Source Server Type    : PostgreSQL
 Source Server Version : 180003 (180003)
 Source Host           : 192.168.1.178:5432
 Source Catalog        : postgres
 Source Schema         : public

 Target Server Type    : PostgreSQL
 Target Server Version : 180003 (180003)
 File Encoding         : 65001

 Date: 10/04/2026 13:33:17
*/


-- ----------------------------
-- Table structure for operation
-- ----------------------------
DROP TABLE IF EXISTS "public"."operation";
CREATE TABLE "public"."operation" (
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
  "is_deleted" int2 DEFAULT 0
)
;

-- ----------------------------
-- Indexes structure for table operation
-- ----------------------------
CREATE INDEX "idx_operation_item_sync" ON "public"."operation" USING btree (
  "item_id" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_operation_name_sync" ON "public"."operation" USING btree (
  "name" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table operation
-- ----------------------------
ALTER TABLE "public"."operation" ADD CONSTRAINT "operation_pkey" PRIMARY KEY ("id");
