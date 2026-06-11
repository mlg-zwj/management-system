-- Grant production planners access to mold ZIP import, progress query, and work-order generation.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

WITH RECURSIVE
planner_roles AS (
    SELECT role_id
      FROM public.sys_role
     WHERE status = '0'
       AND del_flag = '0'
       AND (
           role_key IN ('entrust_production_user', 'production_planner', 'planner', 'scheduling_planner')
           OR role_name LIKE U&'%\6392\4ea7%'
       )
),
target_menus AS (
    SELECT menu_id, parent_id
      FROM public.sys_menu
     WHERE status = '0'
       AND perms IN (
           'system:mold:list',
           'system:mold:add',
           'system:mold:query',
           'production:workOrder:list',
           'production:workOrder:query',
           'production:workOrder:add'
       )
),
menu_tree AS (
    SELECT menu_id, parent_id
      FROM target_menus
    UNION
    SELECT parent.menu_id, parent.parent_id
      FROM public.sys_menu parent
      JOIN menu_tree child
        ON child.parent_id = parent.menu_id
     WHERE parent.status = '0'
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT planner_roles.role_id, menu_tree.menu_id
  FROM planner_roles
 CROSS JOIN menu_tree
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = planner_roles.role_id
          AND existing.menu_id = menu_tree.menu_id
   );

COMMIT;
