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

 Date: 26/05/2026 14:54:44
*/


-- ----------------------------
-- Table structure for outsource_batch_item
-- ----------------------------
DROP TABLE IF EXISTS "public"."outsource_batch_item";
CREATE TABLE "public"."outsource_batch_item" (
  "id" int8 NOT NULL DEFAULT nextval('outsource_batch_item_id_seq'::regclass),
  "batch_id" int8 NOT NULL,
  "batch_no" varchar(50) COLLATE "pg_catalog"."default",
  "outsource_order_id" int8 NOT NULL,
  "order_no" varchar(50) COLLATE "pg_catalog"."default",
  "source_no" varchar(100) COLLATE "pg_catalog"."default",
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
  "outsource_scope" varchar(20) COLLATE "pg_catalog"."default" NOT NULL,
  "supplier_id" int8,
  "supplier_name" varchar(200) COLLATE "pg_catalog"."default",
  "quantity" numeric(10,2),
  "unit_price" numeric(14,2),
  "accounting_unit_price" numeric(14,2),
  "accounting_heat_treatment_fee" numeric(14,2),
  "accounting_process" varchar(200) COLLATE "pg_catalog"."default",
  "accounting_processing_fee" numeric(14,2),
  "total_amount" numeric(14,2),
  "sort_no" int8,
  "remark" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6),
  "updated_at" timestamp(6),
  "is_deleted" int2,
  "created_by" int8,
  "updated_by" int8,
  "material" varchar(100) COLLATE "pg_catalog"."default",
  "length" numeric(14,2),
  "width" numeric(14,2),
  "height" numeric(14,2),
  "theoretical_weight" numeric(14,3),
  "heat_treatment" varchar(100) COLLATE "pg_catalog"."default",
  "request_line_remark" text COLLATE "pg_catalog"."default",
  "required_ship_date" date,
  "required_receive_date" date
)
;
COMMENT ON COLUMN "public"."outsource_batch_item"."id" IS '主键';
COMMENT ON COLUMN "public"."outsource_batch_item"."batch_id" IS '批次ID';
COMMENT ON COLUMN "public"."outsource_batch_item"."batch_no" IS '批次号快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."outsource_order_id" IS '委外工单ID';
COMMENT ON COLUMN "public"."outsource_batch_item"."order_no" IS '委外单号快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."source_no" IS '源单快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."project_id" IS '项目ID快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."project_no" IS '项目编号快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."mold_id" IS '模具ID快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."mold_no" IS '模具号快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."part_id" IS '零件ID快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."part_no" IS '零件编号快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."part_name" IS '零件名称快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."process_id" IS '工艺ID快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."process_name" IS '工艺名称快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."operation_id" IS '工序ID快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."operation_name" IS '工序名称快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."outsource_scope" IS '委外范围快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."supplier_id" IS '供应商ID快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."supplier_name" IS '供应商名称快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."quantity" IS '数量快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."unit_price" IS '单价快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."accounting_unit_price" IS '核算单价快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."accounting_heat_treatment_fee" IS '核算热处理费快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."accounting_process" IS '核算加工工艺快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."accounting_processing_fee" IS '核算加工费快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."total_amount" IS '金额快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."sort_no" IS '排序号';
COMMENT ON COLUMN "public"."outsource_batch_item"."remark" IS '备注';
COMMENT ON COLUMN "public"."outsource_batch_item"."created_at" IS '创建时间';
COMMENT ON COLUMN "public"."outsource_batch_item"."updated_at" IS '更新时间';
COMMENT ON COLUMN "public"."outsource_batch_item"."is_deleted" IS '软删除标记';
COMMENT ON COLUMN "public"."outsource_batch_item"."created_by" IS '创建人';
COMMENT ON COLUMN "public"."outsource_batch_item"."updated_by" IS '更新人';
COMMENT ON COLUMN "public"."outsource_batch_item"."material" IS '材质快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."length" IS '长快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."width" IS '宽快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."height" IS '高快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."theoretical_weight" IS '理论重量快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."heat_treatment" IS '热处理快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."request_line_remark" IS '请购行备注快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."required_ship_date" IS '需求发货日期快照';
COMMENT ON COLUMN "public"."outsource_batch_item"."required_receive_date" IS '需求收货日期快照';
COMMENT ON TABLE "public"."outsource_batch_item" IS '委外批次明细表';

-- ----------------------------
-- Records of outsource_batch_item
-- ----------------------------
INSERT INTO "public"."outsource_batch_item" VALUES (101, 51, 'OB-TEST-PART-P4-20260526-001', 180, 'OS-TEST-PART-20260526-001', 'PART-OUTSOURCE-TEST-001', 920901, 'M250238', 921259, 'M250238-P4', 922896, 'B2-02', '下垫脚', 921547, 'M250238-P4 / B2-02 / 下垫脚 工艺路线', NULL, NULL, 'part', NULL, '测试供应商A', 1.00, 565.00, 565.00, 0.00, 'M-S-Z-SS-QC', 565.00, 565.00, 1, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '45#', 1650.00, 261.00, 101.00, 341.440, NULL, '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (102, 51, 'OB-TEST-PART-P4-20260526-001', 181, 'OS-TEST-PART-20260526-002', 'PART-OUTSOURCE-TEST-002', 920901, 'M250238', 921259, 'M250238-P4', 922897, 'B2-03', '下垫脚', 921548, 'M250238-P4 / B2-03 / 下垫脚 工艺路线', NULL, NULL, 'part', NULL, '测试供应商A', 1.00, 610.00, 610.00, 0.00, 'S-Z-SS-QC', 610.00, 610.00, 2, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '45#', 1190.00, 261.00, 60.00, 146.290, NULL, '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (103, 51, 'OB-TEST-PART-P4-20260526-001', 182, 'OS-TEST-PART-20260526-003', 'PART-OUTSOURCE-TEST-003', 920901, 'M250238', 921259, 'M250238-P4', 922898, 'B2-04', '下垫脚', 921549, 'M250238-P4 / B2-04 / 下垫脚 工艺路线', NULL, NULL, 'part', NULL, '测试供应商A', 1.00, 655.00, 655.00, 0.00, 'M-S-Z-SS-QC', 655.00, 655.00, 3, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '45#', 1650.00, 261.00, 101.00, 341.440, NULL, '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (104, 51, 'OB-TEST-PART-P4-20260526-001', 183, 'OS-TEST-PART-20260526-004', 'PART-OUTSOURCE-TEST-004', 920901, 'M250238', 921259, 'M250238-P4', 922899, 'B2-05', '下垫脚', 921550, 'M250238-P4 / B2-05 / 下垫脚 工艺路线', NULL, NULL, 'part', NULL, '测试供应商A', 1.00, 700.00, 700.00, 0.00, 'Z-S-M-WC-SS-QC', 700.00, 700.00, 4, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '45#', 1130.00, 261.00, 50.00, 115.760, NULL, '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (105, 51, 'OB-TEST-PART-P4-20260526-001', 184, 'OS-TEST-PART-20260526-005', 'PART-OUTSOURCE-TEST-005', 920901, 'M250238', 921259, 'M250238-P4', 922901, 'LB-01', '下垫板', 921552, 'M250238-P4 / LB-01 / 下垫板 工艺路线', NULL, NULL, 'part', NULL, '测试供应商A', 1.00, 745.00, 745.00, 0.00, 'Z-S-WC-SS-QC', 745.00, 745.00, 5, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '45#', 255.00, 226.00, 205.50, 92.970, NULL, '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (106, 52, 'OB-TEST-PART-P7-20260526-001', 185, 'OS-TEST-PART-20260526-006', 'PART-OUTSOURCE-TEST-006', 920901, 'M250238', 921316, 'M250238-P7', 923332, 'DIE-07', '下模板', 921934, 'M250238-P7 / DIE-07 / 下模板 工艺路线', NULL, NULL, 'part', NULL, '测试供应商B', 1.00, 790.00, 790.00, 80.00, 'S-Z-PTR-YM-WZ-SS-QC', 790.00, 870.00, 1, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, 'Cr12mov', 224.00, 83.00, 59.46, 8.910, 'HRC58~62', '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (107, 52, 'OB-TEST-PART-P7-20260526-001', 186, 'OS-TEST-PART-20260526-007', 'PART-OUTSOURCE-TEST-007', 920901, 'M250238', 921316, 'M250238-P7', 923356, 'DIE-08', '下模板', 921935, 'M250238-P7 / DIE-08 / 下模板 工艺路线', NULL, NULL, 'part', NULL, '测试供应商B', 1.00, 835.00, 835.00, 80.00, 'S-Z-PTR-YM-WZ-SS-QC', 835.00, 915.00, 2, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, 'Cr12mov', 200.00, 82.79, 59.46, 7.960, 'HRC58~62', '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (108, 52, 'OB-TEST-PART-P7-20260526-001', 187, 'OS-TEST-PART-20260526-008', 'PART-OUTSOURCE-TEST-008', 920901, 'M250238', 921316, 'M250238-P7', 923357, 'DIE-09', '下模板', 921936, 'M250238-P7 / DIE-09 / 下模板 工艺路线', NULL, NULL, 'part', NULL, '测试供应商B', 1.00, 880.00, 880.00, 80.00, 'S-Z-PTR-YM-WZ-SS-QC', 880.00, 960.00, 3, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, 'Cr12mov', 240.00, 83.00, 59.46, 9.530, 'HRC58~62', '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (109, 53, 'OB-TEST-PART-P7-20260526-002', 188, 'OS-TEST-PART-20260526-009', 'PART-OUTSOURCE-TEST-009', 920901, 'M250238', 921316, 'M250238-P7', 923367, 'LB-01', '下垫板', 921946, 'M250238-P7 / LB-01 / 下垫板 工艺路线', NULL, NULL, 'part', NULL, '测试供应商C', 1.00, 925.00, 925.00, 0.00, 'Z-S-M-WC-SS-QC', 925.00, 925.00, 1, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '45#', 1340.00, 640.00, 80.00, 538.570, NULL, '独料零件委外测试数据', '2026-05-29', '2026-06-02');
INSERT INTO "public"."outsource_batch_item" VALUES (110, 53, 'OB-TEST-PART-P7-20260526-002', 189, 'OS-TEST-PART-20260526-010', 'PART-OUTSOURCE-TEST-010', 920901, 'M250238', 921316, 'M250238-P7', 923408, 'PS2-01', '下脱板', 921987, 'M250238-P7 / PS2-01 / 下脱板 工艺路线', NULL, NULL, 'part', NULL, '测试供应商C', 1.00, 970.00, 970.00, 0.00, 'S-Z-WZ-SS-QC', 970.00, 970.00, 2, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '45#', 220.00, 210.00, 50.90, 18.460, NULL, '独料零件委外测试数据', '2026-05-29', '2026-06-02');

-- ----------------------------
-- Indexes structure for table outsource_batch_item
-- ----------------------------
CREATE INDEX "idx_outsource_batch_item_batch" ON "public"."outsource_batch_item" USING btree (
  "batch_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);
CREATE INDEX "idx_outsource_batch_item_order" ON "public"."outsource_batch_item" USING btree (
  "outsource_order_id" "pg_catalog"."int8_ops" ASC NULLS LAST
);

-- ----------------------------
-- Primary Key structure for table outsource_batch_item
-- ----------------------------
ALTER TABLE "public"."outsource_batch_item" ADD CONSTRAINT "outsource_batch_item_pkey" PRIMARY KEY ("id");
