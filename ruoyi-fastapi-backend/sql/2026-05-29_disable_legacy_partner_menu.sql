-- Disable legacy partner menu/API grants.
-- Supplier master data is maintained through /master/supplier and master:supplier:* permissions.

BEGIN;

WITH legacy_partner_menu AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE menu_id = 2020 OR parent_id = 2020
)
DELETE FROM public.sys_role_menu
 WHERE menu_id IN (SELECT menu_id FROM legacy_partner_menu);

UPDATE public.sys_menu
   SET visible = '1',
       status = '1',
       update_by = 'admin',
       update_time = now(),
       remark = COALESCE(NULLIF(remark, ''), 'Legacy partner menu disabled; use master supplier page')
 WHERE menu_id = 2020 OR parent_id = 2020;

COMMIT;
