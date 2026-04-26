BEGIN;

-- 第5版阶段二：采购工作台菜单
-- 说明：
-- 1. 挂在现有采购管理（path = 'purchase'）一级菜单下
-- 2. 只新增“采购工作台”导航入口，不替换现有采购申请/采购订单/发货处理菜单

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
    '采购工作台',
    parent.menu_id,
    0,
    'workbench',
    'purchase/workbench/index',
    '',
    'PurchaseWorkbench',
    1,
    0,
    'C',
    '0',
    '0',
    'purchase:workbench:list',
    'dashboard',
    'admin',
    now(),
    'admin',
    now(),
    '采购工作台首页'
FROM sys_menu parent
WHERE parent.path = 'purchase'
  AND parent.parent_id = 0
  AND NOT EXISTS (
      SELECT 1
      FROM sys_menu child
      WHERE child.parent_id = parent.menu_id
        AND child.path = 'workbench'
  );

COMMIT;
