ALTER TABLE "public"."outsource_order"
  ADD COLUMN IF NOT EXISTS "source_no" varchar(100),
  ADD COLUMN IF NOT EXISTS "material" varchar(100),
  ADD COLUMN IF NOT EXISTS "length" numeric(14,2),
  ADD COLUMN IF NOT EXISTS "width" numeric(14,2),
  ADD COLUMN IF NOT EXISTS "height" numeric(14,2),
  ADD COLUMN IF NOT EXISTS "theoretical_weight" numeric(14,3),
  ADD COLUMN IF NOT EXISTS "heat_treatment" varchar(100),
  ADD COLUMN IF NOT EXISTS "accounting_unit_price" numeric(14,2),
  ADD COLUMN IF NOT EXISTS "accounting_heat_treatment_fee" numeric(14,2),
  ADD COLUMN IF NOT EXISTS "accounting_process" varchar(200),
  ADD COLUMN IF NOT EXISTS "accounting_processing_fee" numeric(14,2),
  ADD COLUMN IF NOT EXISTS "outsource_scope" varchar(20),
  ADD COLUMN IF NOT EXISTS "request_line_remark" text,
  ADD COLUMN IF NOT EXISTS "required_ship_date" date,
  ADD COLUMN IF NOT EXISTS "required_receive_date" date;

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
COMMENT ON COLUMN "public"."outsource_order"."outsource_scope" IS '委外范围：part-零件委外 operation-工序委外';
COMMENT ON COLUMN "public"."outsource_order"."request_line_remark" IS '请购行备注';
COMMENT ON COLUMN "public"."outsource_order"."required_ship_date" IS '需求发货日期';
COMMENT ON COLUMN "public"."outsource_order"."required_receive_date" IS '需求收货日期';
