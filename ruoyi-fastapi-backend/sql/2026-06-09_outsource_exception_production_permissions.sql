-- Grant unified production exception permissions to outsource exception roles.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

UPDATE public.sys_menu
   SET perms = 'production:exception:list',
       update_by = 'admin',
       update_time = now()
 WHERE menu_id IN (9521, 9522)
   AND perms IN ('entrust:exception:list', 'entrust:exception:our');

WITH parent_menu AS (
    SELECT menu_id FROM public.sys_menu WHERE menu_id = 6212
),
new_menus AS (
    INSERT INTO public.sys_menu (
        menu_id, menu_name, parent_id, order_num, path, component, query,
        route_name, is_frame, is_cache, menu_type, visible, status, perms, icon,
        create_by, create_time, update_by, update_time, remark
    )
    SELECT nextval('public.sys_menu_menu_id_seq'), src.menu_name, parent_menu.menu_id, src.order_num,
           '', '', '', '', 1, 0, 'F', '0', '0', src.perms, '#',
           'admin', now(), 'admin', now(), src.remark
      FROM parent_menu
     CROSS JOIN (
        VALUES
            ('异常列表', 1, 'production:exception:list', '统一异常列表权限'),
            ('异常查询', 2, 'production:exception:query', '统一异常详情权限'),
            ('异常上报', 3, 'production:exception:add', '统一异常上报权限'),
            ('异常处理', 4, 'production:exception:handle', '统一异常处理权限')
     ) AS src(menu_name, order_num, perms, remark)
     WHERE NOT EXISTS (
           SELECT 1 FROM public.sys_menu existing WHERE existing.perms = src.perms
       )
    RETURNING menu_id, perms
),
target_menus AS (
    SELECT menu_id, perms
      FROM new_menus
    UNION
    SELECT menu_id, perms
      FROM public.sys_menu
     WHERE perms IN (
         'production:exception:list',
         'production:exception:query',
         'production:exception:add',
         'production:exception:handle'
     )
),
target_roles AS (
    SELECT DISTINCT role_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu m ON m.menu_id = rm.menu_id
     WHERE m.perms IN ('entrust:exception:list', 'entrust:exception:our', 'production:exception:list')
        OR rm.role_id IN (1, 31, 32, 33, 34, 40, 41)
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT target_roles.role_id, target_menus.menu_id
  FROM target_roles
 CROSS JOIN target_menus
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = target_roles.role_id
          AND existing.menu_id = target_menus.menu_id
   );

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    )
);

COMMIT;

-- Read-only master data permissions for exception reporting forms.
BEGIN;

WITH target_menus AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms IN (
         'system:project:list',
         'system:project:query',
         'system:mold:list',
         'system:mold:query',
         'system:part:list',
         'system:part:query',
         'system:dept:list'
     )
),
target_roles AS (
    SELECT DISTINCT role_id
      FROM public.sys_role
     WHERE role_id IN (1, 33, 34, 40, 41)
        OR role_key IN ('entrust_purchaser', 'entrust_purchase_manager', 'entrust_supplier_user', 'entrust_admin')
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT target_roles.role_id, target_menus.menu_id
  FROM target_roles
 CROSS JOIN target_menus
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = target_roles.role_id
          AND existing.menu_id = target_menus.menu_id
   );

COMMIT;
