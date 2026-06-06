-- Add the cross-role part status query permission and grant it to roles that
-- already participate in purchase, warehouse, scheduling, or production flows.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

WITH parent_menu AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE path IN ('dashboard', 'index')
        OR perms = 'dashboard:index'
     ORDER BY menu_id
     LIMIT 1
),
inserted AS (
    INSERT INTO public.sys_menu (
        menu_id, menu_name, parent_id, order_num, path, component, query,
        route_name, is_frame, is_cache, menu_type, visible, status, perms, icon,
        create_by, create_time, update_by, update_time, remark
    )
    SELECT nextval('public.sys_menu_menu_id_seq'), '零件状态查询', COALESCE((SELECT menu_id FROM parent_menu), 0), 99,
           'part-status/query', 'partStatus/query/index', '',
           'PartStatusQuery', 1, 0, 'C', '1', '0', 'partStatus:query', 'search',
           'admin', now(), '', NULL, 'Dashboard hidden quick-entry page'
     WHERE NOT EXISTS (
           SELECT 1 FROM public.sys_menu WHERE perms = 'partStatus:query'
       )
    RETURNING menu_id
),
target_menu AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'partStatus:query'
),
target_roles AS (
    SELECT DISTINCT rm.role_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu m ON m.menu_id = rm.menu_id
      JOIN public.sys_role r ON r.role_id = rm.role_id
     WHERE r.status = '0'
       AND r.del_flag = '0'
       AND m.perms IN (
           'purchase:request:list',
           'purchase:order:list',
           'purchase:supplierDelivery:list',
           'purchase:deliveryPlan:list',
           'material:inbound:list',
           'warehouse:partInventory:list',
           'production:workOrder:list',
           'production:schedule:list'
       )
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT target_roles.role_id, target_menu.menu_id
  FROM target_roles
 CROSS JOIN target_menu
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = target_roles.role_id
          AND existing.menu_id = target_menu.menu_id
   );

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    )
);

COMMIT;
