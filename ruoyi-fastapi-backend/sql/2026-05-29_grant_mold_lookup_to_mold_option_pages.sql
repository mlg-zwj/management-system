-- Grant mold lookup to roles that can use pages requiring mold options.
-- These pages load /system/mold/list for mold selectors.

BEGIN;

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT rm.role_id, mold_menu.menu_id
FROM public.sys_role_menu rm
JOIN public.sys_menu page_menu
  ON page_menu.menu_id = rm.menu_id
JOIN public.sys_menu mold_menu
  ON mold_menu.perms = 'system:mold:list'
WHERE page_menu.perms IN (
    'delivery:list',
    'material:check:list',
    'part:check:list',
    'system:assembly:list',
    'system:bom:list',
    'system:deliveryChange:list',
    'system:material:list',
    'system:part:list',
    'system:project:list',
    'system:repair:list',
    'trial:mold:list',
    'warehouse:partInventory:list'
  )
  AND mold_menu.status = '0'
ON CONFLICT DO NOTHING;

COMMIT;
