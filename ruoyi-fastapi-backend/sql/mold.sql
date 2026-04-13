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

 Date: 13/04/2026 08:18:18
*/


-- ----------------------------
-- Table structure for mold
-- ----------------------------
DROP TABLE IF EXISTS "public"."mold";
DROP SEQUENCE IF EXISTS "public"."mold_id_seq";
CREATE SEQUENCE "public"."mold_id_seq"
INCREMENT 1
MINVALUE 1
MAXVALUE 9223372036854775807
START 1
CACHE 1;
CREATE TABLE "public"."mold" (
  "id" int8 NOT NULL DEFAULT nextval('"public"."mold_id_seq"'::regclass),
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
-- Records of mold
-- ----------------------------
INSERT INTO "public"."mold" VALUES (921003, 'M260040.P3', 'M260040.P3零件模具', 920901, '注塑模', 1, '718H', 420.00, '900x650x520', 'DWG-M260040-P3-01', 'A', 1, 0, 0, 0, NULL, NULL, 'designing', '2026-04-08 09:00:00', '2026-04-10 18:00:00', NULL, NULL, 1, 0, 0, 0, NULL, NULL, NULL, NULL, '在现有项目下补充 M260040.P3 零件与工序样例数据', '2026-04-02 10:12:00', '2026-04-11 15:26:26', 0, 920104, 1, 'M260040', 0, 0, NULL, NULL, NULL);

-- ----------------------------
-- Uniques structure for table mold
-- ----------------------------
ALTER SEQUENCE "public"."mold_id_seq"
OWNED BY "public"."mold"."id";

ALTER TABLE "public"."mold" ADD CONSTRAINT "mold_mold_no_key" UNIQUE ("mold_no");

-- ----------------------------
-- Primary Key structure for table mold
-- ----------------------------
ALTER TABLE "public"."mold" ADD CONSTRAINT "mold_pkey" PRIMARY KEY ("id");

-- ----------------------------
-- Sequence current value for mold_id_seq
-- ----------------------------
SELECT setval('"public"."mold_id_seq"', COALESCE((SELECT MAX("id") FROM "public"."mold"), 1), true);
