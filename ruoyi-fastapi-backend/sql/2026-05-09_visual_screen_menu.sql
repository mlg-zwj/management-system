BEGIN;

-- 第一阶段：新增运营看板模块，并放置在首页之后、AI 管理之前
-- 说明：
-- 1. 顶级目录采用 M + 子菜单 C 的方式，确保动态路由稳定挂载到 Layout
-- 2. 仅补充本次菜单、页面权限与管理员授权
-- 3. 原始 postgres.sql 不做改动
-- 4. 使用 path/component 判重，并通过序列自动分配 menu_id，避免与现有菜单冲突

UPDATE sys_menu
SET order_num = 2,
    update_by = 'sql_visual_screen_20260509',
    update_time = now(),
    remark = coalesce(remark, 'AI 管理目录')
WHERE menu_id = 4
  AND order_num <> 2;

UPDATE sys_menu
SET order_num = 3,
    update_by = 'sql_visual_screen_20260509',
    update_time = now(),
    remark = coalesce(remark, '数据管理目录')
WHERE menu_id = 5
  AND order_num <> 3;

UPDATE sys_menu
SET order_num = 4,
    update_by = 'sql_visual_screen_20260509',
    update_time = now(),
    remark = coalesce(remark, '设备管理目录')
WHERE menu_id = 6
  AND order_num <> 4;

WITH root_menu AS (
    INSERT INTO sys_menu (
        menu_id,
        menu_name,
        parent_id,
        order_num,
        path,
        component,
        "query",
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
        nextval('public.sys_menu_menu_id_seq'),
        '运营看板',
        0,
        1,
        'visualScreen',
        NULL,
        '',
        'VisualScreenRoot',
        1,
        0,
        'M',
        '0',
        '0',
        '',
        'dashboard',
        'sql_visual_screen_20260509',
        now(),
        'sql_visual_screen_20260509',
        now(),
        '第一阶段运营看板目录'
    WHERE NOT EXISTS (
        SELECT 1
        FROM sys_menu
        WHERE parent_id = 0
          AND path = 'visualScreen'
          AND menu_type = 'M'
    )
    RETURNING menu_id
),
root_ref AS (
    SELECT menu_id
    FROM root_menu
    UNION ALL
    SELECT menu_id
    FROM sys_menu
    WHERE parent_id = 0
      AND path = 'visualScreen'
      AND menu_type = 'M'
    LIMIT 1
),
child_menu AS (
    INSERT INTO sys_menu (
        menu_id,
        menu_name,
        parent_id,
        order_num,
        path,
        component,
        "query",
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
        nextval('public.sys_menu_menu_id_seq'),
        '看板首页',
        root_ref.menu_id,
        1,
        'index',
        'production/visualScreen/index',
        '',
        'ProductionVisualScreen',
        1,
        0,
        'C',
        '0',
        '0',
        'production:visualScreen:list',
        'monitor',
        'sql_visual_screen_20260509',
        now(),
        'sql_visual_screen_20260509',
        now(),
        '第一阶段运营看板页面'
    FROM root_ref
    WHERE NOT EXISTS (
        SELECT 1
        FROM sys_menu
        WHERE component = 'production/visualScreen/index'
    )
    RETURNING menu_id
),
menu_targets AS (
    SELECT menu_id
    FROM root_ref
    UNION ALL
    SELECT menu_id
    FROM child_menu
    UNION ALL
    SELECT menu_id
    FROM sys_menu
    WHERE component = 'production/visualScreen/index'
)
INSERT INTO sys_role_menu (role_id, menu_id)
SELECT planned.role_id, planned.menu_id
FROM (
    SELECT 1 AS role_id, menu_id FROM menu_targets
    UNION ALL
    SELECT 2 AS role_id, menu_id FROM menu_targets
) AS planned
WHERE NOT EXISTS (
    SELECT 1
    FROM sys_role_menu existing
    WHERE existing.role_id = planned.role_id
      AND existing.menu_id = planned.menu_id
);

COMMIT;
