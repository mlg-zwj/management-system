-- 生产管理-异常管理初始化脚本
-- 说明：
-- 1. 复用现有 production_exception 表
-- 2. 如果表不存在，则补齐基础表结构
-- 3. 新增生产管理下的“异常管理”菜单与权限

BEGIN;

CREATE TABLE IF NOT EXISTS "public"."production_exception" (
  "id" serial PRIMARY KEY,
  "type" varchar(64) COLLATE "pg_catalog"."default",
  "level" varchar(32) COLLATE "pg_catalog"."default",
  "affected_resource" varchar(300) COLLATE "pg_catalog"."default",
  "description" text COLLATE "pg_catalog"."default",
  "est_hours" numeric,
  "status" varchar(32) COLLATE "pg_catalog"."default",
  "handler" varchar(100) COLLATE "pg_catalog"."default",
  "resolution" text COLLATE "pg_catalog"."default",
  "created_at" timestamp(6) DEFAULT now(),
  "closed_at" timestamp(6),
  "source" varchar(20) COLLATE "pg_catalog"."default",
  "lastmodified" timestamp(6) DEFAULT now()
);

ALTER TABLE "public"."production_exception"
  ADD COLUMN IF NOT EXISTS "type" varchar(64) COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "level" varchar(32) COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "affected_resource" varchar(300) COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "description" text COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "est_hours" numeric,
  ADD COLUMN IF NOT EXISTS "status" varchar(32) COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "handler" varchar(100) COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "resolution" text COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "created_at" timestamp(6) DEFAULT now(),
  ADD COLUMN IF NOT EXISTS "closed_at" timestamp(6),
  ADD COLUMN IF NOT EXISTS "source" varchar(20) COLLATE "pg_catalog"."default",
  ADD COLUMN IF NOT EXISTS "lastmodified" timestamp(6) DEFAULT now();

CREATE INDEX IF NOT EXISTS "idx_production_exception_status"
  ON "public"."production_exception" ("status");

CREATE INDEX IF NOT EXISTS "idx_production_exception_lastmodified"
  ON "public"."production_exception" ("lastmodified" DESC);

CREATE INDEX IF NOT EXISTS "idx_production_exception_created_at"
  ON "public"."production_exception" ("created_at" DESC);

INSERT INTO "public"."sys_menu"
SELECT 6056, '异常管理', 6000, 8, 'exception', 'production/exception/index', '', '', 1, 0, 'C', '0', '0', 'production:exception:list', 'warning', 'admin', now(), '', NULL, '生产异常管理菜单'
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6056);

INSERT INTO "public"."sys_menu"
SELECT 6057, '异常查询', 6056, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'production:exception:query', '#', 'admin', now(), '', NULL, ''
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6057);

INSERT INTO "public"."sys_menu"
SELECT 6058, '异常上报', 6056, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'production:exception:add', '#', 'admin', now(), '', NULL, ''
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6058);

INSERT INTO "public"."sys_menu"
SELECT 6059, '异常处理', 6056, 3, '#', '', '', '', 1, 0, 'F', '0', '0', 'production:exception:handle', '#', 'admin', now(), '', NULL, ''
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6059);

INSERT INTO "public"."sys_role_menu"
SELECT 1, 6056
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6056);

INSERT INTO "public"."sys_role_menu"
SELECT 1, 6057
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6057);

INSERT INTO "public"."sys_role_menu"
SELECT 1, 6058
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6058);

INSERT INTO "public"."sys_role_menu"
SELECT 1, 6059
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6059);

INSERT INTO "public"."sys_role_menu"
SELECT 2, 6056
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6056);

INSERT INTO "public"."sys_role_menu"
SELECT 2, 6057
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6057);

INSERT INTO "public"."sys_role_menu"
SELECT 2, 6058
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6058);

INSERT INTO "public"."sys_role_menu"
SELECT 2, 6059
WHERE NOT EXISTS (SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6059);

COMMIT;
