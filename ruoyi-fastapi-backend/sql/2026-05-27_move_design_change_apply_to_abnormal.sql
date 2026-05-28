-- 将“设变申请”从“设变管理”移动到“异常管理”下。
-- 移动后“设变管理”若已无子菜单，则隐藏该空目录。

UPDATE "public"."sys_menu"
   SET parent_id = 9,
       order_num = 3,
       update_by = 'admin',
       update_time = '2026-05-27 00:00:00',
       remark = '异常管理-设变申请菜单'
 WHERE menu_id = 3070;

INSERT INTO "public"."sys_role_menu" (role_id, menu_id)
SELECT role_id, 9
  FROM "public"."sys_role_menu"
 WHERE menu_id = 3070
ON CONFLICT DO NOTHING;

UPDATE "public"."sys_menu"
   SET visible = '1',
       update_by = 'admin',
       update_time = '2026-05-27 00:00:00',
       remark = '设变申请已移动至异常管理，隐藏空目录'
 WHERE menu_id = 8
   AND NOT EXISTS (
       SELECT 1
         FROM "public"."sys_menu" child
        WHERE child.parent_id = 8
          AND child.visible = '0'
          AND child.status = '0'
   );
