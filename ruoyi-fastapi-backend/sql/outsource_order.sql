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

 Date: 22/05/2026 16:57:41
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
INSERT INTO "public"."outsource_order" VALUES (151, 'OS-20260522095442-F411', 202605220001, NULL, 'M250238', NULL, 'M250238-P7', NULL, 'DIE-07', '下模板', NULL, 'S-PTR', NULL, 'M250238-P7-DIE-07 CNC开粗', NULL, NULL, 1.00, NULL, NULL, NULL, '2026-05-22 16:54:42.082268', NULL, 0, NULL, NULL, NULL, NULL, NULL, 'outsource batch created', '2026-05-22 16:54:42.082268', '2026-05-22 16:57:29.767415', 0, 2, 2, '2026-05-22 16:54:42.082268', NULL, NULL, 'Cr12mov', 224.00, 83.00, 59.46, 8.910, NULL, NULL, NULL, 'S-PTR', NULL, NULL, NULL, NULL, 'operation');
INSERT INTO "public"."outsource_order" VALUES (112, 'OS-M260099-P6-001', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'U2-02', '上垫脚', NULL, NULL, NULL, NULL, NULL, NULL, 2.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', '45#', 264.00, 37.00, 38.00, 254.400, NULL, NULL, 0.00, 'M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (113, 'OS-M260099-P6-002', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'U2-03', '上垫脚', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', '45#', 264.00, 37.00, 38.00, 192.300, NULL, NULL, 0.00, 'M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (114, 'OS-M260099-P6-003', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'U2-04', '上垫脚', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', '45#', 264.00, 37.00, 38.00, 192.300, NULL, NULL, 0.00, 'M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (115, 'OS-M260099-P6-004', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'PS-01', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', 'Cr12mov', 234.00, 225.00, 88.80, 5.800, 'HRC56~58', NULL, 0.00, 'PTR-WE-M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (116, 'OS-M260099-P6-005', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'PS-02', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', 'Cr12mov', 30.10, 70.00, 30.67, 6.100, 'HRC56~58', 3.90, 190.32, 'PTR-WE-YM-EDM-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (117, 'OS-M260099-P6-006', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'PS-03', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', 'Cr12mov', 30.10, 70.00, 30.67, 8.200, 'HRC56~58', 3.90, 223.86, 'PTR-WE-YM-EDM-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (118, 'OS-M260099-P6-007', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'DIE2-02', '上模板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', 'Cr12mov', 60.00, 78.00, 90.65, 7.800, 'HRC56~58', 3.90, 30.42, 'PTR-M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (119, 'OS-M260099-P6-008', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'DIE2-03', '上模板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', 'Cr12mov', 43.60, 78.00, 90.65, 5.900, 'HRC56~58', 3.90, 23.01, 'PTR-M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (120, 'OS-M260099-P6-009', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'DIE2-04', '上模板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', 'Cr12mov', 43.60, 78.00, 90.65, 7.800, 'HRC56~58', 3.90, 30.42, 'PTR-M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (122, 'OS-M260099-P6-011', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'DIE-02', '下模板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-21 17:23:29.322479', 0, NULL, NULL, NULL, NULL, '历史表单', 'Cr12mov', 230.00, 205.00, 54.50, 7.900, 'HRC56~58', 3.90, 30.81, 'PTR-WE-M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (121, 'OS-M260099-P6-010', NULL, NULL, NULL, NULL, 'M260099-P6', NULL, 'DIE2-05', '上模板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-21 17:23:29.322479', '2026-05-22 14:51:41.641206', 0, NULL, 1, NULL, NULL, '历史表单', 'Cr12mov', 60.00, 78.00, 90.65, 7.900, 'HRC56~58', 3.90, 30.81, 'PTR-M-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (38, 'WW202605170005', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'UB-01', '氦气弹簧保护垫', NULL, NULL, NULL, NULL, NULL, NULL, 4.00, NULL, 335.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 09:57:12.578449', NULL, 0, 1, NULL, NULL, NULL, '历史表单', '45#', 76.00, 76.00, 126.00, 5.800, NULL, NULL, 0.00, 'S-Z-M-QC', 335.00, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (43, 'WW202605170010', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PS-03', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 252.42, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 10:10:39.205336', '2026-05-17 10:23:24.426458', 0, 1, 1, NULL, NULL, '历史表单', 'Cr12mov', 376.00, 105.00, 25.00, 7.800, 'HRC52˜54', 3.90, 30.42, 'S-Z-ZKR-M-WZ-QC', 222.00, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (45, 'WW202605170012', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PS-05', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 252.81, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 10:13:01.486816', '2026-05-17 10:23:32.178233', 0, 1, 1, NULL, NULL, '历史表单', 'Cr12mov', 381.00, 105.00, 25.00, 7.900, 'HRC52˜54', 3.90, 30.81, 'S-Z-ZKR-M-WZ-QC', 222.00, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (35, 'WW202605170002', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PH2-01', '下夹板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, NULL, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 09:41:04.905778', '2026-05-17 09:50:18.201122', 0, 1, 1, NULL, NULL, '历史表单', '45#', 1372.00, 300.00, 59.50, 192.300, NULL, NULL, 0.00, 'S-Z-M-WZ-SS-QC', NULL, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (36, 'WW202605170003', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PH2-01', '下夹板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 2148.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 09:52:50.250308', '2026-05-17 09:55:54.687811', 0, 1, 1, NULL, NULL, '历史表单', '45#', 1372.00, 300.00, 59.50, 192.300, NULL, NULL, 0.00, 'S-Z-M-WZ-SS-QC', 2148.00, NULL, '2026-01-14', '2026-01-28', 'operation');
INSERT INTO "public"."outsource_order" VALUES (34, 'WW202605170001', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PPS-01', '止挡板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 1361.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 09:37:12.478312', '2026-05-17 09:55:45.778414', 0, 1, 1, NULL, NULL, '历史表单', '45#', 1570.00, 516.00, 40.00, 254.400, NULL, NULL, 0.00, 'S-Z-M-WZ-SS-QC', 1361.00, NULL, '2026-01-14', '2026-01-28', 'operation');
INSERT INTO "public"."outsource_order" VALUES (37, 'WW202605170004', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PH2-02', '下夹板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 2148.00, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 09:55:11.647972', NULL, 0, 1, NULL, NULL, NULL, '历史表单', '45#', 1372.00, 300.00, 59.50, 192.300, NULL, NULL, 0.00, 'S-Z-M-WZ-SS-QC', 2148.00, NULL, '2026-01-14', '2026-01-28', 'operation');
INSERT INTO "public"."outsource_order" VALUES (39, 'WW202605170006', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PH-01', '上夹板', NULL, NULL, NULL, NULL, NULL, NULL, 8.00, NULL, 739.32, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 09:59:16.522619', '2026-05-17 10:23:03.775925', 0, 1, 1, NULL, NULL, '历史表单', 'Cr12mov', 140.00, 100.00, 55.00, 6.100, 'HRC56˜58', 3.90, 190.32, 'S-Z-ZKR-M-WZ-M-QC', 549.00, NULL, '2026-01-14', '2026-01-28', 'operation');
INSERT INTO "public"."outsource_order" VALUES (44, 'WW202605170011', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PS-04', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 252.81, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 10:11:51.674883', '2026-05-22 14:51:55.331797', 0, 1, 1, NULL, NULL, '历史表单', 'Cr12mov', 381.00, 105.00, 25.00, 7.900, 'HRC52˜54', 3.90, 30.81, 'S-Z-ZKR-M-WZ-QC', 222.00, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (40, 'WW202605170007', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PU-01', '插刀', NULL, NULL, NULL, NULL, NULL, NULL, 7.00, NULL, 2031.86, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 10:05:25.085654', '2026-05-17 10:23:08.878537', 0, 1, 1, NULL, NULL, '历史表单', 'Cr12mov', 140.00, 70.00, 106.00, 8.200, 'HRC56˜58', 3.90, 223.86, 'S-Z-ZKR-M-WC-QC', 1808.00, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (41, 'WW202605170008', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PS-01', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 252.42, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 10:07:46.054438', '2026-05-17 10:23:13.554242', 0, 1, 1, NULL, NULL, '历史表单', 'Cr12mov', 376.00, 105.00, 25.00, 7.800, 'HRC52˜54', 3.90, 30.42, 'S-Z-ZKR-M-WZ-QC', 222.00, NULL, '2026-01-14', '2026-01-28', 'part');
INSERT INTO "public"."outsource_order" VALUES (42, 'WW202605170009', NULL, NULL, NULL, NULL, 'M250301.P5', NULL, 'PS-02', '上脱板', NULL, NULL, NULL, NULL, NULL, NULL, 1.00, NULL, 154.01, 'CNY', NULL, NULL, 0, 0, 0, NULL, NULL, NULL, NULL, '2026-05-17 10:09:17.115099', '2026-05-17 10:23:17.683011', 0, 1, 1, NULL, NULL, '历史表单', 'Cr12mov', 125.00, 240.00, 25.00, 5.900, 'HRC52˜54', 3.90, 23.01, 'S-Z-ZKR-M-WZ', 131.00, NULL, '2026-01-14', '2026-01-28', 'part');

-- ----------------------------
-- Uniques structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_order_no_key" UNIQUE ("order_no");

-- ----------------------------
-- Primary Key structure for table outsource_order
-- ----------------------------
ALTER TABLE "public"."outsource_order" ADD CONSTRAINT "outsource_order_pkey" PRIMARY KEY ("id");
