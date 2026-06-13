-- Grant warehouse staff access to material, inbound, and part inventory workflows.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

WITH RECURSIVE
warehouse_roles AS (
    SELECT role_id
      FROM public.sys_role
     WHERE status = '0'
       AND del_flag = '0'
       AND (
           role_key IN ('entrust_warehouse_user', 'warehouse_user', 'warehouse_staff', 'warehouse_manager')
           OR role_name LIKE U&'%\4ed3\5e93\4eba\5458%'
       )
),
target_menus AS (
    SELECT menu_id, parent_id
      FROM public.sys_menu
     WHERE status = '0'
       AND (
           perms IN (
               'system:material:list',
               'system:material:query',
               'system:material:add',
               'system:material:edit',
               'system:material:remove',
               'system:bom:list',
               'system:mold:list',
               'system:mold:query',
               'system:part:list',
               'system:part:query',
               'master:supplier:list',
               'purchase:order:list',
               'purchase:supplierDelivery:list',
               'purchase:supplierDelivery:query',
               'system:outsourceBatch:list',
               'system:outsourceBatch:query',
               'material:inbound:list',
               'material:inbound:query',
               'material:inbound:add',
               'material:inbound:edit',
               'material:inbound:modifyDelivery',
               'material:inbound:remove',
               'warehouse:partInventory:list',
               'warehouse:partInventory:query',
               'warehouse:partInventory:add',
               'warehouse:partInventory:edit',
               'warehouse:partInventory:remove'
           )
           OR (
               path IN ('semiFinishedInventory', 'finishedInventory')
               AND component = 'warehouse/partInventory/index'
           )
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
SELECT DISTINCT warehouse_roles.role_id, menu_tree.menu_id
  FROM warehouse_roles
 CROSS JOIN menu_tree
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = warehouse_roles.role_id
          AND existing.menu_id = menu_tree.menu_id
   );

COMMIT;
