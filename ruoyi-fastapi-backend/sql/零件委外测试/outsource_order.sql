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

 Date: 26/05/2026 14:54:50
*/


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
  "supplier_id" int8,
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
  "outsource_end_time" timestamp(6),
  "source_no" varchar(100) COLLATE "pg_catalog"."default",
  "material" varchar(100) COLLATE "pg_catalog"."default",
  "length" numeric(14,2),
  "width" numeric(14,2),
  "height" numeric(14,2),
  "theoretical_weight" numeric(14,3),
  "heat_treatment" varchar(100) COLLATE "pg_catalog"."default",
  "accounting_unit_price" numeric(14,2),
  "accounting_heat_treatment_fee" numeric(14,2),
  "accounting_process" varchar(200) COLLATE "pg_catalog"."default",
  "accounting_processing_fee" numeric(14,2),
  "request_line_remark" text COLLATE "pg_catalog"."default",
  "required_ship_date" date,
  "required_receive_date" date,
  "outsource_scope" varchar(20) COLLATE "pg_catalog"."default"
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
COMMENT ON COLUMN "public"."outsource_order"."source_no" IS '源单';
COMMENT ON COLUMN "public"."outsource_order"."material" IS '材质';
COMMENT ON COLUMN "public"."outsource_order"."length" IS '长';
COMMENT ON COLUMN "public"."outsource_order"."width" IS '宽';
COMMENT ON COLUMN "public"."outsource_order"."height" IS '高';
COMMENT ON COLUMN "public"."outsource_order"."theoretical_weight" IS '理论重量（kg）';
COMMENT ON COLUMN "public"."outsource_order"."heat_treatment" IS '热处理';
COMMENT ON COLUMN "public"."outsource_order"."accounting_unit_price" IS '核算单价';
COMMENT ON COLUMN "public"."outsource_order"."accounting_heat_treatment_fee" IS '核算热处理费';
COMMENT ON COLUMN "public"."outsource_order"."accounting_process" IS '核算加工工艺';
COMMENT ON COLUMN "public"."outsource_order"."accounting_processing_fee" IS '核算加工费';
COMMENT ON COLUMN "public"."outsource_order"."request_line_remark" IS '请购行备注';
COMMENT ON COLUMN "public"."outsource_order"."required_ship_date" IS '需求发货日期';
COMMENT ON COLUMN "public"."outsource_order"."required_receive_date" IS '需求收货日期';
COMMENT ON COLUMN "public"."outsource_order"."outsource_scope" IS '委外范围：part-零件委外 operation-工序委外';
COMMENT ON TABLE "public"."outsource_order" IS '委外工单表';

-- ----------------------------
-- Records of outsource_order
-- ----------------------------
INSERT INTO "public"."outsource_order" VALUES (180, 'OS-TEST-PART-20260526-001', NULL, 920901, 'M250238', 921259, 'M250238-P4', 922896, 'B2-02', '下垫脚', 921547, 'M250238-P4 / B2-02 / 下垫脚 工艺路线', NULL, NULL, NULL, '测试供应商A', 1.00, 565.00, 565.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-001', '45#', 1650.00, 261.00, 101.00, 341.440, NULL, 565.00, 0.00, 'M-S-Z-SS-QC', 565.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (181, 'OS-TEST-PART-20260526-002', NULL, 920901, 'M250238', 921259, 'M250238-P4', 922897, 'B2-03', '下垫脚', 921548, 'M250238-P4 / B2-03 / 下垫脚 工艺路线', NULL, NULL, NULL, '测试供应商A', 1.00, 610.00, 610.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-002', '45#', 1190.00, 261.00, 60.00, 146.290, NULL, 610.00, 0.00, 'S-Z-SS-QC', 610.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (182, 'OS-TEST-PART-20260526-003', NULL, 920901, 'M250238', 921259, 'M250238-P4', 922898, 'B2-04', '下垫脚', 921549, 'M250238-P4 / B2-04 / 下垫脚 工艺路线', NULL, NULL, NULL, '测试供应商A', 1.00, 655.00, 655.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-003', '45#', 1650.00, 261.00, 101.00, 341.440, NULL, 655.00, 0.00, 'M-S-Z-SS-QC', 655.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (183, 'OS-TEST-PART-20260526-004', NULL, 920901, 'M250238', 921259, 'M250238-P4', 922899, 'B2-05', '下垫脚', 921550, 'M250238-P4 / B2-05 / 下垫脚 工艺路线', NULL, NULL, NULL, '测试供应商A', 1.00, 700.00, 700.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-004', '45#', 1130.00, 261.00, 50.00, 115.760, NULL, 700.00, 0.00, 'Z-S-M-WC-SS-QC', 700.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (184, 'OS-TEST-PART-20260526-005', NULL, 920901, 'M250238', 921259, 'M250238-P4', 922901, 'LB-01', '下垫板', 921552, 'M250238-P4 / LB-01 / 下垫板 工艺路线', NULL, NULL, NULL, '测试供应商A', 1.00, 745.00, 745.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-005', '45#', 255.00, 226.00, 205.50, 92.970, NULL, 745.00, 0.00, 'Z-S-WC-SS-QC', 745.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (185, 'OS-TEST-PART-20260526-006', NULL, 920901, 'M250238', 921316, 'M250238-P7', 923332, 'DIE-07', '下模板', 921934, 'M250238-P7 / DIE-07 / 下模板 工艺路线', NULL, NULL, NULL, '测试供应商B', 1.00, 790.00, 870.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-006', 'Cr12mov', 224.00, 83.00, 59.46, 8.910, 'HRC58~62', 790.00, 80.00, 'S-Z-PTR-YM-WZ-SS-QC', 790.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (186, 'OS-TEST-PART-20260526-007', NULL, 920901, 'M250238', 921316, 'M250238-P7', 923356, 'DIE-08', '下模板', 921935, 'M250238-P7 / DIE-08 / 下模板 工艺路线', NULL, NULL, NULL, '测试供应商B', 1.00, 835.00, 915.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-007', 'Cr12mov', 200.00, 82.79, 59.46, 7.960, 'HRC58~62', 835.00, 80.00, 'S-Z-PTR-YM-WZ-SS-QC', 835.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (187, 'OS-TEST-PART-20260526-008', NULL, 920901, 'M250238', 921316, 'M250238-P7', 923357, 'DIE-09', '下模板', 921936, 'M250238-P7 / DIE-09 / 下模板 工艺路线', NULL, NULL, NULL, '测试供应商B', 1.00, 880.00, 960.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-008', 'Cr12mov', 240.00, 83.00, 59.46, 9.530, 'HRC58~62', 880.00, 80.00, 'S-Z-PTR-YM-WZ-SS-QC', 880.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (188, 'OS-TEST-PART-20260526-009', NULL, 920901, 'M250238', 921316, 'M250238-P7', 923367, 'LB-01', '下垫板', 921946, 'M250238-P7 / LB-01 / 下垫板 工艺路线', NULL, NULL, NULL, '测试供应商C', 1.00, 925.00, 925.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-009', '45#', 1340.00, 640.00, 80.00, 538.570, NULL, 925.00, 0.00, 'Z-S-M-WC-SS-QC', 925.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');
INSERT INTO "public"."outsource_order" VALUES (189, 'OS-TEST-PART-20260526-010', NULL, 920901, 'M250238', 921316, 'M250238-P7', 923408, 'PS2-01', '下脱板', 921987, 'M250238-P7 / PS2-01 / 下脱板 工艺路线', NULL, NULL, NULL, '测试供应商C', 1.00, 970.00, 970.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, '仅用于零件委外导出测试', '2026-05-26 14:51:44.522077', '2026-05-26 14:51:44.522077', 0, 1, 1, '2026-05-26 14:51:44.522077', NULL, 'PART-OUTSOURCE-TEST-010', '45#', 220.00, 210.00, 50.90, 18.460, NULL, 970.00, 0.00, 'S-Z-WZ-SS-QC', 970.00, '独料零件委外测试数据', '2026-05-29', '2026-06-02', 'part');

-- ----------------------------
-- Uniques structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_order_no_key" UNIQUE ("order_no");

-- ----------------------------
-- Primary Key structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_pkey" PRIMARY KEY ("id");
