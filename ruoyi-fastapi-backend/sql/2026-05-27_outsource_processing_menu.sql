-- 委外管理菜单收口
-- 目标：将现有委外工单、委外批次和外部委外加工系统统一收进一级菜单“委外管理”。
-- 菜单位置：生产管理之后，采购管理之前。

UPDATE "public"."sys_menu"
   SET order_num = order_num + 1,
       update_by = 'admin',
       update_time = '2026-05-27 00:00:00'
 WHERE parent_id = 0
   AND order_num >= 6
   AND menu_id <> 6212
   AND NOT EXISTS (
       SELECT 1
         FROM "public"."sys_menu" existing_outsource
        WHERE existing_outsource.menu_id = 6212
          AND existing_outsource.parent_id = 0
          AND existing_outsource.order_num = 6
   );

INSERT INTO "public"."sys_menu"
    (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
VALUES
    (6212, '委外管理', 0, 6, 'outsource', NULL, '', 'OutsourceManagement', 1, 0, 'M', '0', '0', '', 'guide', 'admin', '2026-05-27 00:00:00', 'admin', '2026-05-27 00:00:00', '一级委外管理菜单')
ON CONFLICT (menu_id) DO UPDATE
   SET menu_name = EXCLUDED.menu_name,
       parent_id = EXCLUDED.parent_id,
       order_num = EXCLUDED.order_num,
       path = EXCLUDED.path,
       component = EXCLUDED.component,
       query = EXCLUDED.query,
       route_name = EXCLUDED.route_name,
       is_frame = EXCLUDED.is_frame,
       is_cache = EXCLUDED.is_cache,
       menu_type = EXCLUDED.menu_type,
       visible = EXCLUDED.visible,
       status = EXCLUDED.status,
       perms = EXCLUDED.perms,
       icon = EXCLUDED.icon,
       update_by = EXCLUDED.update_by,
       update_time = EXCLUDED.update_time,
       remark = EXCLUDED.remark;

UPDATE "public"."sys_menu"
   SET parent_id = 6212,
       order_num = 3,
       menu_name = '委外工单',
       update_by = 'admin',
       update_time = '2026-05-27 00:00:00',
       remark = '委外管理-委外工单菜单'
 WHERE menu_id = 2040;

UPDATE "public"."sys_menu"
   SET parent_id = 6212,
       order_num = 2,
       update_by = 'admin',
       update_time = '2026-05-27 00:00:00',
       remark = '委外管理-委外批次菜单'
 WHERE menu_id = 2050;

INSERT INTO "public"."sys_menu"
    (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
VALUES
    (6213, '委外系统', 6212, 1, 'http://192.168.3.139:5173/index', NULL, '', 'ExternalOutsourceProcessing', 0, 0, 'C', '0', '0', '', 'link', 'admin', '2026-05-27 00:00:00', 'admin', '2026-05-27 00:00:00', '外部委外加工系统入口')
ON CONFLICT (menu_id) DO UPDATE
   SET menu_name = EXCLUDED.menu_name,
       parent_id = EXCLUDED.parent_id,
       order_num = EXCLUDED.order_num,
       path = EXCLUDED.path,
       component = EXCLUDED.component,
       query = EXCLUDED.query,
       route_name = EXCLUDED.route_name,
       is_frame = EXCLUDED.is_frame,
       is_cache = EXCLUDED.is_cache,
       menu_type = EXCLUDED.menu_type,
       visible = EXCLUDED.visible,
       status = EXCLUDED.status,
       perms = EXCLUDED.perms,
       icon = EXCLUDED.icon,
       update_by = EXCLUDED.update_by,
       update_time = EXCLUDED.update_time,
       remark = EXCLUDED.remark;

INSERT INTO "public"."sys_role_menu" (role_id, menu_id)
SELECT role_id, 6212
  FROM "public"."sys_role_menu"
 WHERE menu_id IN (6000, 4000)
ON CONFLICT DO NOTHING;

INSERT INTO "public"."sys_role_menu" (role_id, menu_id)
SELECT role_id, 6213
  FROM "public"."sys_role_menu"
 WHERE menu_id IN (2040, 2050, 6000)
ON CONFLICT DO NOTHING;

INSERT INTO "public"."sys_role_menu" (role_id, menu_id)
SELECT role_id, 2050
  FROM "public"."sys_role_menu"
 WHERE menu_id IN (6212, 6000)
ON CONFLICT DO NOTHING;

INSERT INTO "public"."sys_role_menu" (role_id, menu_id)
SELECT role_id, 2040
  FROM "public"."sys_role_menu"
 WHERE menu_id IN (6212, 6000)
ON CONFLICT DO NOTHING;
