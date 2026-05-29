-- Grant density lookup to roles that can use steel price maintenance pages.
-- These pages load /design/density/list for material mark options.

BEGIN;

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT rm.role_id, density_menu.menu_id
FROM public.sys_role_menu rm
JOIN public.sys_menu page_menu
  ON page_menu.menu_id = rm.menu_id
JOIN public.sys_menu density_menu
  ON density_menu.perms = 'design:density:list'
WHERE page_menu.perms IN ('master:steelPrice:list', 'master:steelLongFee:list')
  AND density_menu.status = '0'
ON CONFLICT DO NOTHING;

COMMIT;
