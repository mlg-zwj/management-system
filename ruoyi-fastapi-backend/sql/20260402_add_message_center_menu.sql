-- Phase 1 supplement: add message center menu
-- Reference: base.sql sys_menu / sys_role_menu structure
-- Notes:
-- 1. Frontend route `/message` already exists and can be opened directly.
-- 2. Execute this script only once if you want the left menu to show "消息中心".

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
  '消息中心',
  0,
  10,
  'message',
  'message/index',
  NULL,
  'MessageCenter',
  1,
  0,
  'C',
  '0',
  '0',
  'message:center:list',
  'message',
  'admin',
  '2026-04-02 18:30:00',
  'admin',
  '2026-04-02 18:30:00',
  '第一阶段消息中心菜单'
WHERE NOT EXISTS (
  SELECT 1 FROM "public"."sys_menu" WHERE "menu_id" = 6114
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
