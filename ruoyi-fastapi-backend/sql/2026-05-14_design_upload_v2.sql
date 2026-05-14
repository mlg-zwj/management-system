ALTER TABLE purchase_request
ADD COLUMN IF NOT EXISTS design_order_type VARCHAR(50);

COMMENT ON COLUMN purchase_request.design_order_type IS '设计上传业务类型：新模/客户设变/过程异常/制程改善';

ALTER TABLE purchase_request_detail
ADD COLUMN IF NOT EXISTS milling_surface VARCHAR(50),
ADD COLUMN IF NOT EXISTS grinding VARCHAR(50),
ADD COLUMN IF NOT EXISTS chamfer_c VARCHAR(50),
ADD COLUMN IF NOT EXISTS angle_degree VARCHAR(50),
ADD COLUMN IF NOT EXISTS deep_cooling VARCHAR(50);

COMMENT ON COLUMN purchase_request_detail.milling_surface IS '钢料铣面';
COMMENT ON COLUMN purchase_request_detail.grinding IS '钢料研磨';
COMMENT ON COLUMN purchase_request_detail.chamfer_c IS '钢料倒角C';
COMMENT ON COLUMN purchase_request_detail.angle_degree IS '钢料度数';
COMMENT ON COLUMN purchase_request_detail.deep_cooling IS '钢料深冷';

WITH design_parent AS (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_name = '设计管理' AND parent_id = 0
    LIMIT 1
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '材质密度',
    menu_id,
    2,
    'density',
    'design/density/index',
    '',
    'DesignDensity',
    1,
    0,
    'C',
    '0',
    '0',
    'design:density:list',
    'dict',
    'admin',
    NOW(),
    '设计管理材质密度维护'
FROM design_parent
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:list');

WITH density_menu AS (
    SELECT menu_id FROM sys_menu WHERE perms = 'design:density:list' LIMIT 1
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '材质密度新增',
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
    'design:density:add',
    '#',
    'admin',
    NOW(),
    ''
FROM density_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:add');

WITH density_menu AS (
    SELECT menu_id FROM sys_menu WHERE perms = 'design:density:list' LIMIT 1
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '材质密度编辑',
    menu_id,
    2,
    '#',
    '',
    '',
    '',
    1,
    0,
    'F',
    '0',
    '0',
    'design:density:edit',
    '#',
    'admin',
    NOW(),
    ''
FROM density_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:edit');

WITH density_menu AS (
    SELECT menu_id FROM sys_menu WHERE perms = 'design:density:list' LIMIT 1
)
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '材质密度删除',
    menu_id,
    3,
    '#',
    '',
    '',
    '',
    1,
    0,
    'F',
    '0',
    '0',
    'design:density:remove',
    '#',
    'admin',
    NOW(),
    ''
FROM density_menu
WHERE NOT EXISTS (SELECT 1 FROM sys_menu WHERE perms = 'design:density:remove');
