-- Grant warehouse staff read-only supplier delivery detail query permission.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

UPDATE public.sys_menu
   SET status = '0',
       update_by = 'admin',
       update_time = now()
 WHERE perms = 'purchase:supplierDelivery:query'
   AND status <> '0';

WITH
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
query_menu AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE status = '0'
       AND perms = 'purchase:supplierDelivery:query'
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT warehouse_roles.role_id, query_menu.menu_id
  FROM warehouse_roles
 CROSS JOIN query_menu
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = warehouse_roles.role_id
          AND existing.menu_id = query_menu.menu_id
   );

COMMIT;
