ALTER TABLE "public"."delivery_change"
  ALTER COLUMN "original_date" DROP NOT NULL,
  ALTER COLUMN "new_date" DROP NOT NULL,
  ALTER COLUMN "reason" DROP NOT NULL;

ALTER TABLE "public"."delivery_change"
  ADD COLUMN IF NOT EXISTS "change_category" varchar(20),
  ADD COLUMN IF NOT EXISTS "target_type" varchar(20),
  ADD COLUMN IF NOT EXISTS "target_id" int8,
  ADD COLUMN IF NOT EXISTS "target_no" varchar(50),
  ADD COLUMN IF NOT EXISTS "target_name" varchar(200),
  ADD COLUMN IF NOT EXISTS "source_type" varchar(50),
  ADD COLUMN IF NOT EXISTS "source_id" int8,
  ADD COLUMN IF NOT EXISTS "source_no" varchar(50),
  ADD COLUMN IF NOT EXISTS "impact_scope" varchar(500),
  ADD COLUMN IF NOT EXISTS "impact_level" varchar(20),
  ADD COLUMN IF NOT EXISTS "impact_desc" text,
  ADD COLUMN IF NOT EXISTS "evaluation_status" varchar(20) DEFAULT 'pending',
  ADD COLUMN IF NOT EXISTS "before_content" text,
  ADD COLUMN IF NOT EXISTS "after_content" text,
  ADD COLUMN IF NOT EXISTS "change_reason" text,
  ADD COLUMN IF NOT EXISTS "change_amount" numeric(14,2),
  ADD COLUMN IF NOT EXISTS "change_date" date,
  ADD COLUMN IF NOT EXISTS "responsible_dept_id" int8,
  ADD COLUMN IF NOT EXISTS "responsible_dept_name" varchar(100),
  ADD COLUMN IF NOT EXISTS "responsible_user_id" int8,
  ADD COLUMN IF NOT EXISTS "responsible_user_name" varchar(100),
  ADD COLUMN IF NOT EXISTS "sync_status" varchar(20) DEFAULT 'pending',
  ADD COLUMN IF NOT EXISTS "remark" text;

UPDATE "public"."delivery_change"
SET "change_category" = CASE
      WHEN "mold_id" IS NOT NULL THEN 'mold'
      WHEN "project_id" IS NOT NULL THEN 'project'
      WHEN "contract_id" IS NOT NULL THEN 'contract'
      ELSE 'contract'
    END,
    "target_type" = CASE
      WHEN "mold_id" IS NOT NULL THEN 'mold'
      WHEN "project_id" IS NOT NULL THEN 'project'
      WHEN "contract_id" IS NOT NULL THEN 'contract'
      ELSE 'contract'
    END,
    "target_id" = COALESCE("mold_id", "project_id", "contract_id"),
    "target_no" = COALESCE("mold_no", "project_no", "contract_no"),
    "target_name" = COALESCE("mold_name", "project_name", "contract_no"),
    "impact_desc" = COALESCE("impact_desc", "impact_assessment"),
    "evaluation_status" = COALESCE(
      "evaluation_status",
      CASE
        WHEN "impact_assessment" IS NULL OR "impact_assessment" = '' THEN 'pending'
        ELSE 'completed'
      END
    ),
    "before_content" = COALESCE("before_content", to_char("original_date", 'YYYY-MM-DD')),
    "after_content" = COALESCE("after_content", to_char("new_date", 'YYYY-MM-DD')),
    "change_reason" = COALESCE("change_reason", "reason"),
    "change_date" = COALESCE("change_date", "new_date"),
    "sync_status" = COALESCE(
      "sync_status",
      CASE
        WHEN "status" = 'approved' THEN 'done'
        WHEN "status" = 'pending' THEN 'pending'
        ELSE 'manual'
      END
    );

UPDATE "public"."sys_menu"
SET "menu_name" = '变更管理',
    "remark" = '变更管理菜单'
WHERE "menu_id" = 3050;

UPDATE "public"."sys_menu" SET "menu_name" = '变更管理查询' WHERE "menu_id" = 3051;
UPDATE "public"."sys_menu" SET "menu_name" = '变更管理新增' WHERE "menu_id" = 3052;
UPDATE "public"."sys_menu" SET "menu_name" = '变更管理修改' WHERE "menu_id" = 3053;
UPDATE "public"."sys_menu" SET "menu_name" = '变更管理删除' WHERE "menu_id" = 3054;
UPDATE "public"."sys_menu" SET "menu_name" = '变更管理审批' WHERE "menu_id" = 3055;
