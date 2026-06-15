-- Grant warehouse staff the menu and API permissions needed by /warehouse/inbound.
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
           component = 'warehouse/inbound/index'
           OR perms IN (
               'material:inbound:list',
               'material:inbound:query',
               'material:inbound:add',
               'material:inbound:edit',
               'material:inbound:modifyDelivery',
               'material:inbound:remove',
               'master:supplier:list',
               'system:material:list',
               'system:warehouse:list',
               'purchase:order:list',
               'purchase:supplierDelivery:list',
               'purchase:supplierDelivery:query',
               'system:outsourceBatch:list',
               'system:outsourceBatch:query',
               'entrust:arrivalConfirm:list'
           )
       )
),
inbound_page_tree AS (
    SELECT menu_id, parent_id
      FROM target_menus
    UNION
    SELECT parent.menu_id, parent.parent_id
      FROM public.sys_menu parent
      JOIN inbound_page_tree child
        ON child.parent_id = parent.menu_id
     WHERE parent.status = '0'
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT warehouse_roles.role_id, inbound_page_tree.menu_id
  FROM warehouse_roles
 CROSS JOIN inbound_page_tree
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = warehouse_roles.role_id
          AND existing.menu_id = inbound_page_tree.menu_id
   );

COMMIT;
