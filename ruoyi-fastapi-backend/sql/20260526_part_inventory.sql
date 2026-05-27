-- 零件库存第一阶段：仓库 + 零件成品/半成品库存

CREATE TABLE IF NOT EXISTS part_inventory (
    id bigserial PRIMARY KEY,
    inventory_no varchar(50) NOT NULL UNIQUE,
    inventory_type varchar(30) NOT NULL,
    warehouse_id bigint NOT NULL,
    warehouse_no varchar(50) NOT NULL,
    warehouse_name varchar(100) NOT NULL,
    project_no varchar(50),
    mold_id bigint,
    mold_no varchar(50),
    mold_name varchar(200),
    part_id bigint,
    part_no varchar(50),
    part_name varchar(200),
    quantity numeric(10, 3) NOT NULL DEFAULT 0,
    unit varchar(20),
    completed_operation_text varchar(500),
    completed_operation_json jsonb,
    stage_remark text,
    delivery_no varchar(100),
    source_type varchar(30),
    source_no varchar(100),
    status varchar(30) NOT NULL DEFAULT 'pending_quality',
    remark text,
    created_at timestamp without time zone DEFAULT now(),
    updated_at timestamp without time zone,
    created_by bigint,
    updated_by bigint,
    CONSTRAINT ck_part_inventory_type
        CHECK (inventory_type IN ('semi_finished', 'finished')),
    CONSTRAINT ck_part_inventory_status
        CHECK (status IN ('pending_quality', 'qualified', 'unqualified')),
    CONSTRAINT ck_part_inventory_quantity
        CHECK (quantity > 0),
    CONSTRAINT ck_part_inventory_stage
        CHECK (
            inventory_type <> 'semi_finished'
            OR NULLIF(btrim(coalesce(completed_operation_text, '')), '') IS NOT NULL
        ),
    CONSTRAINT ck_part_inventory_source_type
        CHECK (source_type IS NULL OR source_type IN ('outsource', 'production', 'manual'))
);

COMMENT ON TABLE part_inventory IS '零件库存表';
COMMENT ON COLUMN part_inventory.inventory_no IS '库存编号';
COMMENT ON COLUMN part_inventory.inventory_type IS '库存类别：semi_finished-半成品，finished-成品';
COMMENT ON COLUMN part_inventory.warehouse_id IS '仓库ID';
COMMENT ON COLUMN part_inventory.warehouse_no IS '仓库编号快照';
COMMENT ON COLUMN part_inventory.warehouse_name IS '仓库名称快照';
COMMENT ON COLUMN part_inventory.completed_operation_text IS '半成品已完成工序，例如 S-Z-QC';
COMMENT ON COLUMN part_inventory.completed_operation_json IS '已完成工序结构化快照';
COMMENT ON COLUMN part_inventory.delivery_no IS '发货单号';
COMMENT ON COLUMN part_inventory.source_type IS '库存来源：outsource-委外入库，production-自制入库，manual-手工调整';
COMMENT ON COLUMN part_inventory.source_no IS '来源单号';
COMMENT ON COLUMN part_inventory.status IS '质检状态：pending_quality-待质检，qualified-合格，unqualified-不合格';

ALTER TABLE part_inventory DROP COLUMN IF EXISTS is_deleted;

UPDATE part_inventory
   SET source_type = 'production'
 WHERE source_type = 'qc';

UPDATE part_inventory
   SET source_type = 'manual'
 WHERE source_type IS NULL OR NULLIF(btrim(source_type), '') IS NULL;

UPDATE part_inventory
   SET delivery_no = NULL
 WHERE source_type = 'production';

UPDATE part_inventory
   SET source_no = 'WO-TEST-FINISHED-001'
 WHERE source_type = 'production'
   AND inventory_no = 'PI-TEST-20260526-006'
   AND source_no IS NULL;

UPDATE part_inventory
   SET source_no = 'WO-TEST-FINISHED-002'
 WHERE source_type = 'production'
   AND inventory_no = 'PI-TEST-20260526-007'
   AND source_no IS NULL;

UPDATE part_inventory
   SET source_no = 'WO-TEST-FINISHED-003'
 WHERE source_type = 'production'
   AND inventory_no = 'PI-TEST-20260526-008'
   AND source_no IS NULL;

ALTER TABLE part_inventory ALTER COLUMN source_type SET DEFAULT 'manual';
ALTER TABLE part_inventory ALTER COLUMN status SET DEFAULT 'pending_quality';

UPDATE part_inventory
   SET status = CASE
       WHEN source_type = 'production' THEN 'qualified'
       WHEN source_type = 'outsource' THEN 'pending_quality'
       WHEN status IN ('available', 'locked', 'shipped', 'depleted') THEN 'pending_quality'
       WHEN status IS NULL OR NULLIF(btrim(status), '') IS NULL THEN 'pending_quality'
       ELSE status
   END;

ALTER TABLE part_inventory DROP CONSTRAINT IF EXISTS ck_part_inventory_source_type;
ALTER TABLE part_inventory ADD CONSTRAINT ck_part_inventory_source_type
    CHECK (source_type IS NULL OR source_type IN ('outsource', 'production', 'manual'));

ALTER TABLE part_inventory DROP CONSTRAINT IF EXISTS ck_part_inventory_status;
ALTER TABLE part_inventory ADD CONSTRAINT ck_part_inventory_status
    CHECK (status IN ('pending_quality', 'qualified', 'unqualified'));

DROP INDEX IF EXISTS idx_part_inventory_type;
CREATE INDEX IF NOT EXISTS idx_part_inventory_type
    ON part_inventory (inventory_type);

DROP INDEX IF EXISTS idx_part_inventory_warehouse;
CREATE INDEX IF NOT EXISTS idx_part_inventory_warehouse
    ON part_inventory (warehouse_id);

DROP INDEX IF EXISTS idx_part_inventory_mold_part;
CREATE INDEX IF NOT EXISTS idx_part_inventory_mold_part
    ON part_inventory (mold_no, part_no);

DROP INDEX IF EXISTS idx_part_inventory_delivery;
CREATE INDEX IF NOT EXISTS idx_part_inventory_delivery
    ON part_inventory (delivery_no);

DROP INDEX IF EXISTS uk_part_inventory_business;
CREATE UNIQUE INDEX uk_part_inventory_business
    ON part_inventory (
        coalesce(source_type, ''),
        coalesce(source_no, ''),
        coalesce(delivery_no, ''),
        inventory_type,
        warehouse_id,
        coalesce(mold_no, ''),
        coalesce(part_no, ''),
        coalesce(completed_operation_text, '')
    );

CREATE OR REPLACE FUNCTION validate_part_inventory_warehouse()
RETURNS trigger AS $$
DECLARE
    target_warehouse record;
BEGIN
    SELECT id, warehouse_no, warehouse_name, warehouse_type, status, is_deleted
      INTO target_warehouse
      FROM warehouse
     WHERE id = NEW.warehouse_id;

    IF target_warehouse.id IS NULL THEN
        RAISE EXCEPTION '零件库存引用的仓库不存在: %', NEW.warehouse_id;
    END IF;

    IF coalesce(target_warehouse.is_deleted, 0) <> 0 OR coalesce(target_warehouse.status, 0) <> 1 THEN
        RAISE EXCEPTION '零件库存引用的仓库未启用或已删除: %', NEW.warehouse_id;
    END IF;

    IF NEW.inventory_type = 'semi_finished' AND target_warehouse.warehouse_type <> 4 THEN
        RAISE EXCEPTION '半成品库存只能写入半成品库';
    END IF;

    IF NEW.inventory_type = 'finished' AND target_warehouse.warehouse_type <> 5 THEN
        RAISE EXCEPTION '成品库存只能写入成品库';
    END IF;

    NEW.warehouse_no := target_warehouse.warehouse_no;
    NEW.warehouse_name := target_warehouse.warehouse_name;
    NEW.updated_at := now();

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validate_part_inventory_warehouse ON part_inventory;
CREATE TRIGGER trg_validate_part_inventory_warehouse
BEFORE INSERT OR UPDATE OF inventory_type, warehouse_id, warehouse_no, warehouse_name
ON part_inventory
FOR EACH ROW
EXECUTE FUNCTION validate_part_inventory_warehouse();

INSERT INTO "public"."sys_menu" VALUES
(6090, '零件库存', 5000, 10, 'partInventory', 'warehouse/partInventory/index', '', '', 1, 0, 'C', '0', '0', 'warehouse:partInventory:list', 'box', 'admin', '2026-05-26 00:00:00', '', NULL, '零件成品/半成品库存')
ON CONFLICT (menu_id) DO NOTHING;

INSERT INTO "public"."sys_menu" VALUES
(6088, '零件库存查询', 6090, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'warehouse:partInventory:query', '#', 'admin', '2026-05-26 00:00:00', '', NULL, ''),
(6089, '零件库存删除', 6090, 4, '#', '', '', '', 1, 0, 'F', '0', '0', 'warehouse:partInventory:remove', '#', 'admin', '2026-05-26 00:00:00', '', NULL, ''),
(6078, '零件库存新增', 6090, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'warehouse:partInventory:add', '#', 'admin', '2026-05-26 00:00:00', '', NULL, ''),
(6079, '零件库存修改', 6090, 3, '#', '', '', '', 1, 0, 'F', '0', '0', 'warehouse:partInventory:edit', '#', 'admin', '2026-05-26 00:00:00', '', NULL, '')
ON CONFLICT (menu_id) DO NOTHING;

UPDATE "public"."sys_menu"
SET parent_id = 6090, order_num = 1, perms = 'warehouse:partInventory:query'
WHERE menu_id = 6088;

UPDATE "public"."sys_menu"
SET parent_id = 6090, order_num = 2, perms = 'warehouse:partInventory:add'
WHERE menu_id = 6078;

UPDATE "public"."sys_menu"
SET parent_id = 6090, order_num = 3, perms = 'warehouse:partInventory:edit'
WHERE menu_id = 6079;

UPDATE "public"."sys_menu"
SET parent_id = 6090, order_num = 4, perms = 'warehouse:partInventory:remove'
WHERE menu_id = 6089;
