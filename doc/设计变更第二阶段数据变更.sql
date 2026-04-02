ALTER TABLE "design_change"
    ADD COLUMN "part_id" BIGINT NULL,
    ADD COLUMN "part_no" VARCHAR(50) NULL,
    ADD COLUMN "part_name" VARCHAR(200) NULL,
    ADD COLUMN "process_id" BIGINT NULL,
    ADD COLUMN "process_name" VARCHAR(200) NULL;

COMMENT ON COLUMN "design_change"."part_id" IS '关联零件ID';
COMMENT ON COLUMN "design_change"."part_no" IS '零件编号';
COMMENT ON COLUMN "design_change"."part_name" IS '零件名称';
COMMENT ON COLUMN "design_change"."process_id" IS '关联工艺ID';
COMMENT ON COLUMN "design_change"."process_name" IS '工艺名称';

ALTER TABLE "production_schedule_detail"
    ADD COLUMN "design_change_impact_flag" SMALLINT NULL DEFAULT 0,
    ADD COLUMN "design_change_impact_note" TEXT NULL;

COMMENT ON COLUMN "production_schedule_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "production_schedule_detail"."design_change_impact_note" IS '设计变更影响说明';

ALTER TABLE "purchase_request_detail"
    ADD COLUMN "design_change_impact_flag" SMALLINT NULL DEFAULT 0,
    ADD COLUMN "design_change_impact_note" VARCHAR(500) NULL;

COMMENT ON COLUMN "purchase_request_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "purchase_request_detail"."design_change_impact_note" IS '设计变更影响说明';

ALTER TABLE "purchase_order_detail"
    ADD COLUMN "design_change_impact_flag" SMALLINT NULL DEFAULT 0,
    ADD COLUMN "design_change_impact_note" VARCHAR(500) NULL;

COMMENT ON COLUMN "purchase_order_detail"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "purchase_order_detail"."design_change_impact_note" IS '设计变更影响说明';

ALTER TABLE "repair_order"
    ADD COLUMN "design_change_impact_flag" SMALLINT NULL DEFAULT 0,
    ADD COLUMN "design_change_impact_note" TEXT NULL;

COMMENT ON COLUMN "repair_order"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "repair_order"."design_change_impact_note" IS '设计变更影响说明';

ALTER TABLE "trial_mold"
    ADD COLUMN "design_change_impact_flag" SMALLINT NULL DEFAULT 0,
    ADD COLUMN "design_change_impact_note" TEXT NULL;

COMMENT ON COLUMN "trial_mold"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "trial_mold"."design_change_impact_note" IS '设计变更影响说明';

ALTER TABLE "delivery"
    ADD COLUMN "design_change_impact_flag" SMALLINT NULL DEFAULT 0,
    ADD COLUMN "design_change_impact_note" TEXT NULL;

COMMENT ON COLUMN "delivery"."design_change_impact_flag" IS '设计变更影响标记';
COMMENT ON COLUMN "delivery"."design_change_impact_note" IS '设计变更影响说明';
