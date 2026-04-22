-- 2026-04-22
-- Third version: supplier delivery exception pages

WITH purchase_exception_menu AS (
    INSERT INTO public.sys_menu (
        menu_name, parent_id, order_num, path, component, query, route_name,
        is_frame, is_cache, menu_type, visible, status, perms, icon,
        create_by, create_time, update_by, update_time, remark
    )
    SELECT
        '发货异常记录', 4000, 6, 'supplierDeliveryException', 'purchase/supplierDeliveryException/index', '', 'PurchaseSupplierDeliveryException',
        1, 0, 'C', '0', '0', 'purchase:supplierDeliveryException:list', 'warning',
        'admin', CURRENT_TIMESTAMP, '', NULL, '供应商发货异常记录菜单'
    WHERE NOT EXISTS (
        SELECT 1 FROM public.sys_menu WHERE perms = 'purchase:supplierDeliveryException:list'
    )
    RETURNING menu_id
),
purchase_exception_page AS (
    SELECT menu_id FROM purchase_exception_menu
    UNION ALL
    SELECT menu_id FROM public.sys_menu WHERE perms = 'purchase:supplierDeliveryException:list'
    LIMIT 1
),
purchase_exception_buttons(menu_name, order_num, perms) AS (
    VALUES
        ('异常记录查询', 1, 'purchase:supplierDeliveryException:query'),
        ('异常记录处理', 2, 'purchase:supplierDeliveryException:handle')
)
INSERT INTO public.sys_menu (
    menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    purchase_exception_buttons.menu_name, purchase_exception_page.menu_id, purchase_exception_buttons.order_num,
    '#', '', '', '',
    1, 0, 'F', '0', '0', purchase_exception_buttons.perms, '#',
    'admin', CURRENT_TIMESTAMP, '', NULL, ''
FROM purchase_exception_buttons
CROSS JOIN purchase_exception_page
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE sys_menu.perms = purchase_exception_buttons.perms
);

WITH supplier_root AS (
    SELECT menu_id FROM public.sys_menu WHERE path = 'supplier' AND parent_id = 0 LIMIT 1
),
supplier_exception_menu AS (
    INSERT INTO public.sys_menu (
        menu_name, parent_id, order_num, path, component, query, route_name,
        is_frame, is_cache, menu_type, visible, status, perms, icon,
        create_by, create_time, update_by, update_time, remark
    )
    SELECT
        '发货异常', supplier_root.menu_id, 4, 'deliveryException', 'supplier/deliveryException/index', '', 'SupplierDeliveryException',
        1, 0, 'C', '0', '0', 'supplier:deliveryException:list', 'warning',
        'admin', CURRENT_TIMESTAMP, '', NULL, '供应商发货异常结果'
    FROM supplier_root
    WHERE NOT EXISTS (
        SELECT 1 FROM public.sys_menu WHERE perms = 'supplier:deliveryException:list'
    )
    RETURNING menu_id
),
supplier_exception_page AS (
    SELECT menu_id FROM supplier_exception_menu
    UNION ALL
    SELECT menu_id FROM public.sys_menu WHERE perms = 'supplier:deliveryException:list'
    LIMIT 1
),
supplier_exception_buttons(menu_name, order_num, perms) AS (
    VALUES
        ('异常结果查询', 1, 'supplier:deliveryException:query')
)
INSERT INTO public.sys_menu (
    menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    supplier_exception_buttons.menu_name, supplier_exception_page.menu_id, supplier_exception_buttons.order_num,
    '#', '', '', '',
    1, 0, 'F', '0', '0', supplier_exception_buttons.perms, '#',
    'admin', CURRENT_TIMESTAMP, '', NULL, ''
FROM supplier_exception_buttons
CROSS JOIN supplier_exception_page
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE sys_menu.perms = supplier_exception_buttons.perms
);

UPDATE public.sys_menu
SET route_name = 'PurchaseSupplierDeliveryException'
WHERE perms = 'purchase:supplierDeliveryException:list'
  AND COALESCE(route_name, '') = '';

UPDATE public.sys_menu
SET route_name = 'SupplierDeliveryException'
WHERE perms = 'supplier:deliveryException:list'
  AND COALESCE(route_name, '') = '';

WITH role_ref AS (
    SELECT role_id FROM public.sys_role WHERE role_key = 'material_supplier' LIMIT 1
),
supplier_exception_menus AS (
    SELECT menu_id
    FROM public.sys_menu
    WHERE perms IN ('supplier:deliveryException:list', 'supplier:deliveryException:query')
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT role_ref.role_id, supplier_exception_menus.menu_id
FROM role_ref
CROSS JOIN supplier_exception_menus
WHERE role_ref.role_id IS NOT NULL
  AND NOT EXISTS (
      SELECT 1
      FROM public.sys_role_menu
      WHERE sys_role_menu.role_id = role_ref.role_id
        AND sys_role_menu.menu_id = supplier_exception_menus.menu_id
  );
