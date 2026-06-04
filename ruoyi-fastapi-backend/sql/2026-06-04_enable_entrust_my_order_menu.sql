-- Re-enable processor "我的工单" menu if disable migration was already applied.

BEGIN;

UPDATE public.sys_menu
   SET visible = '0',
       status = '0',
       update_by = 'admin',
       update_time = now(),
       remark = '加工方接单与工单管理'
 WHERE menu_id = 9480 OR parent_id = 9480;

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT r.role_id, m.menu_id
  FROM (VALUES (1), (8), (40)) AS r(role_id)
 CROSS JOIN (
    SELECT menu_id FROM public.sys_menu WHERE menu_id = 9480 OR parent_id = 9480
 ) AS m
ON CONFLICT DO NOTHING;

COMMIT;
