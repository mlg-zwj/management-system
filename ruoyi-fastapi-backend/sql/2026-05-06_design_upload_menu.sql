WITH inserted_parent AS (
    INSERT INTO sys_menu (
        menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
        is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
    )
    SELECT
        nextval('public.sys_menu_menu_id_seq'),
        '设计管理',
        0,
        9,
        'design',
        NULL,
        '',
        'DesignDir',
        1,
        0,
        'M',
        '0',
        '0',
        '',
        'edit',
        'admin',
        NOW(),
        '设计管理目录'
    WHERE NOT EXISTS (
        SELECT 1 FROM sys_menu WHERE menu_name = '设计管理' AND parent_id = 0
    )
    RETURNING menu_id
),
design_parent AS (
    SELECT menu_id FROM inserted_parent
    UNION ALL
    SELECT menu_id FROM sys_menu WHERE menu_name = '设计管理' AND parent_id = 0
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '设计上传',
    menu_id,
    1,
    'upload',
    'design/upload/index',
    '',
    'DesignUpload',
    1,
    0,
    'C',
    '0',
    '0',
    'design:upload:list',
    'upload',
    'admin',
    NOW(),
    '设计上传菜单'
FROM design_parent
WHERE NOT EXISTS (
    SELECT 1 FROM sys_menu WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
);

WITH upload_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '设计上传解析', menu_id, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:upload:parse', '#', 'admin', NOW(), ''
FROM upload_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:upload:parse');

WITH upload_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '设计上传导入', menu_id, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:upload:import', '#', 'admin', NOW(), ''
FROM upload_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:upload:import');

WITH upload_menu AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计上传' AND perms = 'design:upload:list'
)
INSERT INTO sys_menu (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '设计变更提交', menu_id, 3, '#', '', '', '', 1, 0, 'F', '0', '0', 'design:upload:change', '#', 'admin', NOW(), ''
FROM upload_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:upload:change');
