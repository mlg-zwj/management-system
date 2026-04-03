-- Phase 2: menu regrouping and workbench entry consolidation
-- Reference: base.sql sys_menu / sys_role_menu structure
-- Notes:
-- 1. This script is designed to be idempotent and can be executed after base.sql.
-- 2. It keeps old functional pages unchanged, but reorganizes menu ownership for phase 2 UX.
-- 3. Frontend compatibility routes `/workbench/overview`, `/workbench/todo`, `/workbench/message` must exist before use.

-- 1) Workbench root
INSERT INTO "public"."sys_menu" (
  "menu_id",
  "menu_name",
  "parent_id",
  "order_num",
  "path",
  "component",
  "query",
  "route_name",
  "is_frame",
  "is_cache",
  "menu_type",
  "visible",
  "status",
  "perms",
  "icon",
  "create_by",
  "create_time",
  "update_by",
  "update_time",
  "remark"
)
SELECT
  6115,
  '工作台',
  0,
  1,
  'workbench',
  NULL,
  NULL,
  'WorkbenchRoot',
  1,
  0,
  'M',
  '0',
  '0',
  '',
  'dashboard',
  'admin',
  '2026-04-02 22:00:00',
  'admin',
  '2026-04-02 22:00:00',
  '第二阶段工作台一级菜单'
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6115
);

-- 2) Workbench overview child
INSERT INTO "public"."sys_menu" (
  "menu_id",
  "menu_name",
  "parent_id",
  "order_num",
  "path",
  "component",
  "query",
  "route_name",
  "is_frame",
  "is_cache",
  "menu_type",
  "visible",
  "status",
  "perms",
  "icon",
  "create_by",
  "create_time",
  "update_by",
  "update_time",
  "remark"
)
SELECT
  6116,
  '首页工作台',
  6115,
  1,
  'overview',
  'dashboard/index',
  NULL,
  'WorkbenchOverview',
  1,
  0,
  'C',
  '0',
  '0',
  '',
  'dashboard',
  'admin',
  '2026-04-02 22:00:00',
  'admin',
  '2026-04-02 22:00:00',
  '第二阶段工作台首页菜单'
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6116
);

-- 3) Move existing todo and message into workbench
UPDATE "public"."sys_menu"
SET
  "menu_name" = '我的待办',
  "parent_id" = 6115,
  "order_num" = 2,
  "path" = 'todo',
  "route_name" = 'WorkbenchTodo',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段归口到工作台'
WHERE "menu_id" = 6106;

INSERT INTO "public"."sys_menu" (
  "menu_id",
  "menu_name",
  "parent_id",
  "order_num",
  "path",
  "component",
  "query",
  "route_name",
  "is_frame",
  "is_cache",
  "menu_type",
  "visible",
  "status",
  "perms",
  "icon",
  "create_by",
  "create_time",
  "update_by",
  "update_time",
  "remark"
)
SELECT
  6114,
  '我的消息',
  6115,
  3,
  'message',
  'message/index',
  NULL,
  'WorkbenchMessage',
  1,
  0,
  'C',
  '0',
  '0',
  'message:center:list',
  'message',
  'admin',
  '2026-04-02 22:00:00',
  'admin',
  '2026-04-02 22:00:00',
  '第二阶段工作台消息菜单'
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6114
);

UPDATE "public"."sys_menu"
SET
  "menu_name" = '我的消息',
  "parent_id" = 6115,
  "order_num" = 3,
  "path" = 'message',
  "route_name" = 'WorkbenchMessage',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段归口到工作台'
WHERE "menu_id" = 6114;

-- 4) Menu semantic updates
UPDATE "public"."sys_menu"
SET
  "menu_name" = '系统配置',
  "order_num" = 8,
  "icon" = 'system',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段菜单语义调整'
WHERE "menu_id" = 1;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '系统运维',
  "order_num" = 9,
  "icon" = 'monitor',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段菜单语义调整'
WHERE "menu_id" = 2;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '项目资料',
  "order_num" = 2,
  "icon" = 'folder',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段菜单语义调整'
WHERE "menu_id" = 5;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '设备工艺',
  "order_num" = 3,
  "icon" = 'tool',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段菜单语义调整'
WHERE "menu_id" = 6;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '流程审批',
  "order_num" = 7,
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段审批菜单归口'
WHERE "menu_id" = 6100;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '公告管理',
  "remark" = '第二阶段与消息中心职责拆分',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00'
WHERE "menu_id" = 107;

-- 5) Merge master data into project data
UPDATE "public"."sys_menu"
SET
  "parent_id" = 5,
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段并入项目资料'
WHERE "parent_id" = 7;

UPDATE "public"."sys_menu"
SET
  "visible" = '1',
  "remark" = '第二阶段隐藏旧主数据一级菜单',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00'
WHERE "menu_id" = 7;

-- 6) Merge tool menus into operations
UPDATE "public"."sys_menu"
SET
  "parent_id" = 2,
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00',
  "remark" = '第二阶段并入系统运维'
WHERE "menu_id" IN (115, 116, 117);

UPDATE "public"."sys_menu"
SET
  "visible" = '1',
  "remark" = '第二阶段隐藏旧系统工具一级菜单',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00'
WHERE "menu_id" = 3;

-- 7) Move repair into production
UPDATE "public"."sys_menu"
SET
  "parent_id" = 6000,
  "order_num" = 10,
  "remark" = '第二阶段归口到生产管理',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00'
WHERE "menu_id" = 3500;

UPDATE "public"."sys_menu"
SET
  "visible" = '1',
  "remark" = '第二阶段隐藏旧异常管理一级菜单',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 22:00:00'
WHERE "menu_id" = 9;

-- 8) Roles
INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 1, 6115
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6115
);

INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 2, 6115
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6115
);

INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 1, 6116
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6116
);

INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 2, 6116
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6116
);

INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 1, 6106
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6106
);

INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 2, 6106
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6106
);

INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 1, 6114
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 1 AND "menu_id" = 6114
);

INSERT INTO "public"."sys_role_menu" ("role_id", "menu_id")
SELECT 2, 6114
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_role_menu" WHERE "role_id" = 2 AND "menu_id" = 6114
);
