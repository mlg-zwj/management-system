-- 采购管理：采购申请 -> 物料采购，并新增板料采购菜单

UPDATE sys_menu
SET menu_name = '物料采购',
    order_num = 1,
    remark = '物料采购菜单',
    update_by = 'admin',
    update_time = NOW()
WHERE menu_id = 4001;

INSERT INTO sys_menu (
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
    4006,
    '板料采购',
    4000,
    2,
    'plate',
    'purchase/plate/index',
    '',
    '',
    1,
    0,
    'C',
    '0',
    '0',
    'purchase:request:list',
    'grid',
    'admin',
    NOW(),
    'admin',
    NOW(),
    '板料采购菜单'
WHERE NOT EXISTS (
    SELECT 1 FROM sys_menu WHERE menu_id = 4006
);

INSERT INTO sys_role_menu (role_id, menu_id)
SELECT rm.role_id, 4006
FROM sys_role_menu rm
WHERE rm.menu_id = 4001
  AND NOT EXISTS (
      SELECT 1
      FROM sys_role_menu existing
      WHERE existing.role_id = rm.role_id
        AND existing.menu_id = 4006
  );
