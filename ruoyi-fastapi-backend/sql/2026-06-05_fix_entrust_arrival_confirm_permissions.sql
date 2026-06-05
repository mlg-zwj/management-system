-- 修复委外到货确认按钮权限：旧脚本使用固定 menu_id=9530/9531，
-- 当这些 ID 已被占用时会跳过按钮菜单，导致采购提交接口鉴权失败。
-- 可重复执行。

UPDATE public.sys_menu
SET menu_name = '到货确认',
    path = 'arrivalConfirm',
    component = 'entrust/arrivalConfirm/index',
    perms = 'entrust:arrivalConfirm:list',
    remark = '委外成品到货确认（采购中间环节，确认后进入仓储入库）',
    update_by = 'admin',
    update_time = now()
WHERE menu_id = 9512
   OR perms = 'entrust:arrivalConfirm:list';

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '到货确认提交', page.menu_id, 1, '#', '', '', '', 1, 0, 'F', '0', '0',
       'entrust:arrivalConfirm:confirm', '#', 'admin', now(), '', NULL, '提交委外到货确认'
FROM (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'entrust:arrivalConfirm:list'
     ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
     LIMIT 1
) page
WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'entrust:arrivalConfirm:confirm');

UPDATE public.sys_menu child
   SET menu_name = '到货确认提交',
       parent_id = page.menu_id,
       order_num = 1,
       path = '#',
       component = '',
       query = '',
       route_name = '',
       is_frame = 1,
       is_cache = 0,
       menu_type = 'F',
       visible = '0',
       status = '0',
       icon = '#',
       update_by = 'admin',
       update_time = now(),
       remark = '提交委外到货确认'
  FROM (
      SELECT menu_id
        FROM public.sys_menu
       WHERE perms = 'entrust:arrivalConfirm:list'
       ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
       LIMIT 1
  ) page
 WHERE child.perms = 'entrust:arrivalConfirm:confirm';

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '委外入库确认', page.menu_id, 2, '#', '', '', '', 1, 0, 'F', '0', '0',
       'entrust:arrivalConfirm:inbound', '#', 'admin', now(), '', NULL, '委外成品仓储入库确认'
FROM (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'entrust:arrivalConfirm:list'
     ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
     LIMIT 1
) page
WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'entrust:arrivalConfirm:inbound');

UPDATE public.sys_menu child
   SET menu_name = '委外入库确认',
       parent_id = page.menu_id,
       order_num = 2,
       path = '#',
       component = '',
       query = '',
       route_name = '',
       is_frame = 1,
       is_cache = 0,
       menu_type = 'F',
       visible = '0',
       status = '0',
       icon = '#',
       update_by = 'admin',
       update_time = now(),
       remark = '委外成品仓储入库确认'
  FROM (
      SELECT menu_id
        FROM public.sys_menu
       WHERE perms = 'entrust:arrivalConfirm:list'
       ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
       LIMIT 1
  ) page
 WHERE child.perms = 'entrust:arrivalConfirm:inbound';

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT page_role.role_id, confirm_menu.menu_id
  FROM public.sys_role_menu page_role
  JOIN public.sys_menu page_menu
    ON page_menu.menu_id = page_role.menu_id
  JOIN public.sys_menu confirm_menu
    ON confirm_menu.perms = 'entrust:arrivalConfirm:confirm'
 WHERE page_menu.perms = 'entrust:arrivalConfirm:list'
   AND NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = page_role.role_id
          AND existing.menu_id = confirm_menu.menu_id
   );

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT inbound_role.role_id, inbound_menu.menu_id
  FROM public.sys_role_menu inbound_role
  JOIN public.sys_menu material_inbound_menu
    ON material_inbound_menu.menu_id = inbound_role.menu_id
  JOIN public.sys_menu inbound_menu
    ON inbound_menu.perms = 'entrust:arrivalConfirm:inbound'
 WHERE material_inbound_menu.perms = 'material:inbound:add'
   AND NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = inbound_role.role_id
          AND existing.menu_id = inbound_menu.menu_id
   );

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);
