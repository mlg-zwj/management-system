/*
 Navicat Premium Dump SQL

 Source Server         : 178
 Source Server Type    : PostgreSQL
 Source Server Version : 180003 (180003)
 Source Host           : 192.168.3.178:5432
 Source Catalog        : postgres
 Source Schema         : public

 Target Server Type    : PostgreSQL
 Target Server Version : 180003 (180003)
 File Encoding         : 65001

 Date: 26/05/2026 14:54:39
*/


-- ----------------------------
-- Table structure for outsource_batch
-- ----------------------------
DROP TABLE IF EXISTS "public"."outsource_batch";
CREATE TABLE "public"."outsource_batch" (
  "id" int8 NOT NULL DEFAULT nextval('outsource_batch_id_seq'::regclass),
  "batch_no" varchar(50) COLLATE "pg_catalog"."default" NOT NULL,
  "project_id" int8,
  "project_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_id" int8,
  "mold_no" varchar(50) COLLATE "pg_catalog"."default",
  "mold_name" varchar(200) COLLATE "pg_catalog"."default",
  "outsource_scope" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "supplier_id" int8,
  "supplier_name" varchar(200) COLLATE "pg_catalog"."default",
  "status" int2,
  "item_count" int8,
  "total_quantity" numeric(14,3),
  "total_amount" numeric(14,2),
  "export_count" int8,
  "last_export_time" timestamp(6),
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8
)
;
COMMENT ON COLUMN "public"."outsource_batch"."id" IS '主键';
COMMENT ON COLUMN "public"."outsource_batch"."batch_no" IS '批次号';
COMMENT ON COLUMN "public"."outsource_batch"."project_id" IS '项目ID';
COMMENT ON COLUMN "public"."outsource_batch"."project_no" IS '项目编号';
COMMENT ON COLUMN "public"."outsource_batch"."mold_id" IS '模具ID';
COMMENT ON COLUMN "public"."outsource_batch"."mold_no" IS '模具号';
COMMENT ON COLUMN "public"."outsource_batch"."mold_name" IS '模具名称';
COMMENT ON COLUMN "public"."outsource_batch"."outsource_scope" IS '委外范围：part-零件委外 operation-工序委外';
COMMENT ON COLUMN "public"."outsource_batch"."supplier_id" IS '供应商ID';
COMMENT ON COLUMN "public"."outsource_batch"."supplier_name" IS '供应商名称';
COMMENT ON COLUMN "public"."outsource_batch"."status" IS '状态：0-草稿 1-已导出 2-已发外 3-已完成 4-已作废';
COMMENT ON COLUMN "public"."outsource_batch"."item_count" IS '明细数量';
COMMENT ON COLUMN "public"."outsource_batch"."total_quantity" IS '批次数量合计';
COMMENT ON COLUMN "public"."outsource_batch"."total_amount" IS '批次金额合计';
COMMENT ON COLUMN "public"."outsource_batch"."export_count" IS '导出次数';
COMMENT ON COLUMN "public"."outsource_batch"."last_export_time" IS '最后导出时间';
COMMENT ON COLUMN "public"."outsource_batch"."remark" IS '备注';
COMMENT ON COLUMN "public"."outsource_batch"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."outsource_batch"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."outsource_batch"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."outsource_batch"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."outsource_batch"."updated_by" IS '更新人';
COMMENT ON TABLE "public"."outsource_batch" IS '委外批次表';

-- ----------------------------
-- Records of outsource_batch
-- ----------------------------
INSERT INTO "public"."outsource_batch" VALUES (52, 'OB-TEST-PART-P7-20260526-001', 920901, 'M250238', 921316, 'M250238-P7', 'M250238-P7', 'part', NULL, '测试供应商B', 1, 3, 3.000, 2745.00, 1, '2026-05-26 14:53:34.650125', '测试零件委外批次-P7-DIE', '2026-05-26 14:51:44.522077', '2026-05-26 14:53:34.650125', 0, 1, 1);
INSERT INTO "public"."outsource_batch" VALUES (53, 'OB-TEST-PART-P7-20260526-002', 920901, 'M250238', 921316, 'M250238-P7', 'M250238-P7', 'part', NULL, '测试供应商C', 1, 2, 2.000, 1895.00, 1, '2026-05-26 14:53:34.650125', '测试零件委外批次-P7-OTH', '2026-05-26 14:51:44.522077', '2026-05-26 14:53:34.650125', 0, 1, 1);
INSERT INTO "public"."outsource_batch" VALUES (51, 'OB-TEST-PART-P4-20260526-001', 920901, 'M250238', 921259, 'M250238-P4', 'M250238-P4', 'part', NULL, '测试供应商A', 1, 5, 5.000, 3275.00, 1, '2026-05-26 14:53:50.777464', '测试零件委外批次-P4', '2026-05-26 14:51:44.522077', '2026-05-26 14:53:50.777464', 0, 1, 1);

-- ----------------------------
-- Indexes structure for table outsource_batch
-- ----------------------------
CREATE INDEX "idx_outsource_batch_mold_scope" ON "public"."outsource_batch" USING btree (
  "mold_no" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST,
  "outsource_scope" COLLATE "pg_catalog"."default" "pg_catalog"."text_ops" ASC NULLS LAST
);
CREATE INDEX "idx_outsource_batch_status" ON "public"."outsource_batch" USING btree (
  "status" "pg_catalog"."int2_ops" ASC NULLS LAST
);

-- ----------------------------
-- Uniques structure for table outsource_batch
-- ----------------------------
ALTER TABLE "public"."outsource_batch" ADD CONSTRAINT "outsource_batch_batch_no_key" UNIQUE ("batch_no");

-- ----------------------------
-- Primary Key structure for table outsource_batch
-- ----------------------------
ALTER TABLE "public"."outsource_batch" ADD CONSTRAINT "outsource_batch_pkey" PRIMARY KEY ("id");
