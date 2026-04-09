-- 生产驾驶舱菜单初始化
-- 说明：
-- 1. 本脚本用于补充“生产驾驶舱”在 sys_menu / sys_role_menu 中的菜单与授权数据
-- 2. 脚本为幂等写法，可重复执行
-- 3. 不涉及业务表结构变更

-- 新增“生产驾驶舱”菜单
INSERT INTO public.sys_menu (
    menu_id,
    menu_name,
    parent_id,
    order_num,
    path,
    component,
    query,
    route_name,
    is_frame,
    is_cache,
    menu_type,
    visible,
    status,
    perms,
    icon,
    create_by,
    create_time,
    update_by,
    update_time,
    remark
)
SELECT
    6090,
    '生产驾驶舱',
    6000,
    3,
    'dashboard',
    'production/dashboard/index',
    NULL,
    'ProductionDashboard',
    1,
    0,
    'C',
    '0',
    '0',
    'production:workOrder:list',
    'dashboard',
    'admin',
    NOW(),
    '',
    NULL,
    '生产驾驶舱菜单'
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_menu
    WHERE menu_id = 6090
       OR component = 'production/dashboard/index'
);

-- 对已存在的菜单做一次配置兜底，避免历史脏数据导致菜单不显示
UPDATE public.sys_menu
SET menu_name = '生产驾驶舱',
    parent_id = 6000,
    order_num = 3,
    path = 'dashboard',
    component = 'production/dashboard/index',
    query = NULL,
    route_name = 'ProductionDashboard',
    is_frame = 1,
    is_cache = 0,
    menu_type = 'C',
    visible = '0',
    status = '0',
    perms = 'production:workOrder:list',
    icon = 'dashboard',
    update_by = 'admin',
    update_time = NOW(),
    remark = '生产驾驶舱菜单'
WHERE menu_id = 6090;

-- 为已有生产管理角色补齐父菜单授权，避免只有子菜单没有目录的情况
WITH production_roles AS (
    SELECT DISTINCT role_id
    FROM public.sys_role_menu
    WHERE menu_id IN (6000, 6001, 6010, 6020, 6030, 6040, 6050)
    UNION
    SELECT 1
    UNION
    SELECT 2
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT role_id, 6000
FROM production_roles pr
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_role_menu srm
    WHERE srm.role_id = pr.role_id
      AND srm.menu_id = 6000
);

-- 为已有生产管理角色补齐“生产驾驶舱”菜单授权
WITH production_roles AS (
    SELECT DISTINCT role_id
    FROM public.sys_role_menu
    WHERE menu_id IN (6000, 6001, 6010, 6020, 6030, 6040, 6050)
    UNION
    SELECT 1
    UNION
    SELECT 2
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT role_id, 6090
FROM production_roles pr
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_role_menu srm
    WHERE srm.role_id = pr.role_id
      AND srm.menu_id = 6090
);
