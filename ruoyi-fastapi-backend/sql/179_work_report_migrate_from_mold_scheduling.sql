-- 工序报工初始化脚本
-- 适用场景：
-- 1. 你尚未执行之前那份“把 work_report 改造成工序报工”的旧脚本
-- 2. 当前数据库里的 work_report 仍然保持为“工单报工”原结构
-- 3. 本次只需要新增独立的 procedure_work_report 表和对应菜单

BEGIN;

CREATE TABLE IF NOT EXISTS "public"."procedure_work_report" (
  "id" bigserial PRIMARY KEY,
  "report_type" varchar(32) COLLATE "pg_catalog"."default" NOT NULL DEFAULT 'progress',
  "order_ref" varchar(64) COLLATE "pg_catalog"."default" NOT NULL,
  "resource" varchar(100) COLLATE "pg_catalog"."default",
  "operator" varchar(100) COLLATE "pg_catalog"."default",
  "report_time" timestamp(6) NOT NULL DEFAULT now(),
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
  "created_at" timestamp(6) NOT NULL DEFAULT now(),
  "updated_at" timestamp(6),
  "created_by" int8
);

ALTER TABLE "public"."procedure_work_report"
  ADD COLUMN IF NOT EXISTS "plan_hours" numeric(10,2),
  ADD COLUMN IF NOT EXISTS "actual_hours" numeric(10,2),
  ADD COLUMN IF NOT EXISTS "setup_hours" numeric(10,2),
  ADD COLUMN IF NOT EXISTS "progress" int4,
  ADD COLUMN IF NOT EXISTS "deviation" numeric(10,2),
  ADD COLUMN IF NOT EXISTS "delay_start_time" timestamp(6),
  ADD COLUMN IF NOT EXISTS "delay_end_time" timestamp(6),
  ADD COLUMN IF NOT EXISTS "quality_result" varchar(32) COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "part_margin_actual" numeric(10,3),
  ADD COLUMN IF NOT EXISTS "material_hardness_actual" numeric(10,3),
  ADD COLUMN IF NOT EXISTS "image_urls" text COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "estimated_completion" timestamp(6),
  ADD COLUMN IF NOT EXISTS "remark" text COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "created_at" timestamp(6) NOT NULL DEFAULT now(),
  ADD COLUMN IF NOT EXISTS "updated_at" timestamp(6),
  ADD COLUMN IF NOT EXISTS "created_by" int8;

COMMENT ON TABLE "public"."procedure_work_report" IS '工序报工记录表';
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

CREATE INDEX IF NOT EXISTS "idx_procedure_work_report_order_ref"
  ON "public"."procedure_work_report" ("order_ref");

CREATE INDEX IF NOT EXISTS "idx_procedure_work_report_report_time"
  ON "public"."procedure_work_report" ("report_time" DESC);



COMMIT;
