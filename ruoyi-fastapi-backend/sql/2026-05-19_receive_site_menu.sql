BEGIN;

WITH purchase_parent AS (
    SELECT menu_id
    FROM public.sys_menu
    WHERE path = 'purchase'
      AND parent_id = 0
    LIMIT 1
)
INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache,
    menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    menu_name,
    purchase_parent.menu_id,
    order_num,
    path,
    component,
    '',
    route_name,
    1,
    0,
    'C',
    '0',
    '0',
    perms,
    icon,
    'receive_site_menu',
    now(),
    'receive_site_menu',
    now(),
    remark
FROM (
    VALUES
        ('收货点', 4, 'receiveSite', 'purchase/receiveSite/index', 'PurchaseReceiveSite', 'purchase:receiveSite:list', 'guide', '收货点菜单'),
        ('收货供应商', 5, 'receiveSitePriority', 'purchase/receiveSitePriority/index', 'PurchaseReceiveSitePriority', 'purchase:receiveSitePriority:list', 'discount', '收货供应商菜单')
) AS planned(menu_name, order_num, path, component, route_name, perms, icon, remark)
CROSS JOIN purchase_parent
WHERE purchase_parent.menu_id IS NOT NULL
  AND NOT EXISTS (
    SELECT 1
    FROM public.sys_menu existing
    WHERE existing.parent_id = purchase_parent.menu_id
      AND existing.component = planned.component
  );

COMMIT;
