WITH design_parent AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计管理' AND parent_id = 0
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '设计订单',
    menu_id,
    2,
    'order',
    'design/order/index',
    '',
    'DesignOrder',
    1,
    0,
    'C',
    '0',
    '0',
    'design:order:list',
    'list',
    'admin',
    NOW(),
    '设计订单菜单'
FROM design_parent
WHERE NOT EXISTS (
    SELECT 1 FROM sys_menu WHERE menu_name = '设计订单' AND perms = 'design:order:list'
);

WITH order_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计订单' AND perms = 'design:order:list'
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '设计订单查询',
    menu_id,
    1,
    '#',
    '',
    '',
    '',
    1,
    0,
    'F',
    '0',
    '0',
    'design:order:query',
    '#',
    'admin',
    NOW(),
    ''
FROM order_menu
WHERE NOT EXISTS (
    SELECT 1 FROM sys_menu WHERE perms = 'design:order:query'
);
