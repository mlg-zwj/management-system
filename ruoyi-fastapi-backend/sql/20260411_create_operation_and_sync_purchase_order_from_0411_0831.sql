-- Generated from 0411-0831.sql.
-- operation is treated as a new table.
-- purchase_order is synchronized non-destructively to the 0411-0831.sql version.

BEGIN;

CREATE SEQUENCE IF NOT EXISTS "public"."operation_id_seq";

CREATE TABLE IF NOT EXISTS "public"."operation" (
  "id" int8 NOT NULL DEFAULT nextval('"public"."operation_id_seq"'::regclass),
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
);

ALTER SEQUENCE "public"."operation_id_seq" OWNED BY "public"."operation"."id";

ALTER TABLE "public"."operation"
  ALTER COLUMN "id" SET DEFAULT nextval('"public"."operation_id_seq"'::regclass);

DO $$
DECLARE
  v_constraint_name text;
BEGIN
  IF EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conrelid = 'public.operation'::regclass
      AND contype = 'p'
  ) THEN
    NULL;
  ELSE
    IF EXISTS (
      SELECT 1
      FROM pg_constraint c
      JOIN pg_class r
        ON r.oid = c.conrelid
      JOIN pg_namespace n
        ON n.oid = r.relnamespace
      WHERE n.nspname = 'public'
        AND c.conname = 'operation_pkey'
    ) THEN
      v_constraint_name := 'operation_pk';
    ELSE
      v_constraint_name := 'operation_pkey';
    END IF;

    EXECUTE format(
      'ALTER TABLE %I.%I ADD CONSTRAINT %I PRIMARY KEY (%I)',
      'public',
      'operation',
      v_constraint_name,
      'id'
    );
  END IF;
END
$$;

CREATE UNIQUE INDEX IF NOT EXISTS "uk_purchase_order_no"
  ON "public"."purchase_order" USING btree ("order_no");

CREATE INDEX IF NOT EXISTS "idx_purchase_order_status"
  ON "public"."purchase_order" USING btree ("status");

DO $$
DECLARE
  rec record;
BEGIN
  FOR rec IN
    SELECT * FROM (VALUES
      ('operation', 'id', '主键'),
      ('operation', 'operation_no', '工序编号'),
      ('operation', 'operation_name', '工序名称'),
      ('operation', 'process_id', '工艺编号'),
      ('operation', 'hours', '工时(小时)'),
      ('operation', 'is_outsourceable', '是否可委外（0-否，1-是）'),
      ('operation', 'workstation', '工作中心/工位'),
      ('operation', 'equipment_code', '设备编码'),
      ('operation', 'quality_std', '质量标准'),
      ('operation', 'description', '工序描述'),
      ('operation', 'created_at', '创建时间'),
      ('operation', 'updated_at', '更新时间'),
      ('operation', 'is_deleted', '软删除标记'),
      ('operation', 'price_per_hour', '单价/小时'),
      ('purchase_order', 'id', '主键'),
      ('purchase_order', 'order_no', '订单号'),
      ('purchase_order', 'request_id', '采购申请单ID'),
      ('purchase_order', 'request_no', '申请单号'),
      ('purchase_order', 'partner_id', '供应商ID'),
      ('purchase_order', 'partner_name', '供应商名称'),
      ('purchase_order', 'contact_person', '联系人'),
      ('purchase_order', 'contact_phone', '联系电话'),
      ('purchase_order', 'total_amount', '订单总金额'),
      ('purchase_order', 'status', '状态：0-待确认，1-已确认，2-部分入库，3-已完成，4-已取消'),
      ('purchase_order', 'order_date', '下单日期'),
      ('purchase_order', 'expected_date', '预计到货日期'),
      ('purchase_order', 'payment_status', '付款状态：0-未付款，1-部分付款，2-已付款'),
      ('purchase_order', 'payment_amount', '已付款金额'),
      ('purchase_order', 'buyer_id', '采购员ID'),
      ('purchase_order', 'buyer_name', '采购员姓名'),
      ('purchase_order', 'remark', '备注'),
      ('purchase_order', 'created_at', '创建时间'),
      ('purchase_order', 'updated_at', '更新时间'),
      ('purchase_order', 'is_deleted', '软删除标记'),
      ('purchase_order', 'created_by', '创建人'),
      ('purchase_order', 'updated_by', '更新人')
    ) AS t(table_name, column_name, column_comment)
  LOOP
    IF EXISTS (
      SELECT 1
      FROM information_schema.columns
      WHERE table_schema = 'public'
        AND table_name = rec.table_name
        AND column_name = rec.column_name
    ) THEN
      EXECUTE format(
        'COMMENT ON COLUMN %I.%I.%I IS %L',
        'public',
        rec.table_name,
        rec.column_name,
        rec.column_comment
      );
    END IF;
  END LOOP;
END
$$;

COMMIT;
