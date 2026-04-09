-- 第三阶段菜单初始化（PostgreSQL）
-- 目标：补齐“组装管理”前端菜单与按钮权限

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    6091, '组装管理', 6000, 5, 'assembly', 'system/assembly/index', NULL, 'Assembly',
    1, 0, 'C', '0', '0', 'system:assembly:list', 'setting',
    'admin', NOW(), '', NULL, '第三阶段组装管理菜单'
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE menu_id = 6091 OR component = 'system/assembly/index'
);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT * FROM (
    VALUES
        (6092, '组装查询', 6091, 1, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:assembly:query', '#', 'admin', NOW(), '', NULL::timestamp, ''),
        (6093, '组装新增', 6091, 2, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:assembly:add', '#', 'admin', NOW(), '', NULL::timestamp, ''),
        (6094, '组装修改', 6091, 3, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:assembly:edit', '#', 'admin', NOW(), '', NULL::timestamp, ''),
        (6095, '组装删除', 6091, 4, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:assembly:remove', '#', 'admin', NOW(), '', NULL::timestamp, ''),
        (6096, '组装执行', 6091, 5, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:assembly:execute', '#', 'admin', NOW(), '', NULL::timestamp, '')
) AS v(menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu s WHERE s.menu_id = v.menu_id
);

WITH production_roles AS (
    SELECT DISTINCT role_id
    FROM public.sys_role_menu
    WHERE menu_id IN (6000, 6001, 6020, 6030, 6040, 6050, 6090)
    UNION
    SELECT 1
    UNION
    SELECT 2
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT pr.role_id, menu_ids.menu_id
FROM production_roles pr
CROSS JOIN (VALUES (6091), (6092), (6093), (6094), (6095), (6096)) AS menu_ids(menu_id)
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_role_menu srm
    WHERE srm.role_id = pr.role_id
      AND srm.menu_id = menu_ids.menu_id
);
