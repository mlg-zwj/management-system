BEGIN;

-- 第5版阶段六：菜单与页面口径统一
-- 目标：
-- 1. 让采购管理菜单更贴近“工作台 -> 申请 -> 拆单分组 -> 决策 -> 订单执行 -> 发货执行 -> 到货确认 -> 异常处理”
-- 2. 保留既有页面与权限，不做大规模权限重构
-- 3. 入库确认仍归属仓储管理，不在采购管理下重复挂载
-- 4. 采购视图作为辅助页保留路由，不挂一级菜单

-- 统一现有采购菜单名称与排序
UPDATE sys_menu
SET menu_name = '采购申请',
    order_num = 1,
    update_by = 'phase6_navigation',
    update_time = now(),
    remark = '采购申请'
WHERE component = 'purchase/request/index';

UPDATE sys_menu
SET menu_name = '采购订单',
    order_num = 5,
    update_by = 'phase6_navigation',
    update_time = now(),
    remark = '采购订单'
WHERE component = 'purchase/order/index';

UPDATE sys_menu
SET menu_name = '直送委外',
    order_num = 10,
    update_by = 'phase6_navigation',
    update_time = now(),
    remark = '直送委外特殊分支'
WHERE component = 'purchase/directDelivery/index';

UPDATE sys_menu
SET menu_name = '发货处理',
    order_num = 6,
    update_by = 'phase6_navigation',
    update_time = now(),
    remark = '旧发货处理入口'
WHERE component = 'purchase/supplierDelivery/index';

UPDATE sys_menu
SET menu_name = '异常处理',
    order_num = 9,
    update_by = 'phase6_navigation',
    update_time = now(),
    remark = '异常处理'
WHERE component = 'purchase/supplierDeliveryException/index';

UPDATE sys_menu
SET menu_name = '采购工作台',
    order_num = 0,
    update_by = 'phase6_navigation',
    update_time = now(),
    remark = '采购工作台'
WHERE component = 'purchase/workbench/index';

UPDATE sys_menu
SET menu_name = '入库确认',
    update_by = 'phase6_navigation',
    update_time = now(),
    remark = '入库确认'
WHERE component = 'warehouse/inbound/index';

-- 清理采购管理下误插的“入库确认 / 采购视图”菜单
DELETE FROM sys_role_menu
WHERE menu_id IN (
    SELECT menu_id
    FROM sys_menu
    WHERE parent_id = 4000
      AND path IN ('inboundConfirm', 'overview')
);

DELETE FROM sys_menu
WHERE parent_id = 4000
  AND path IN ('inboundConfirm', 'overview');

-- 在采购管理下补齐新主线页面入口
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
    'phase6_navigation',
    now(),
    'phase6_navigation',
    now(),
    remark
FROM (
    VALUES
        ('拆单分组', 2, 'splitWorkbench', 'purchase/splitWorkbench/index', 'PurchaseSplitWorkbench', 'purchase:workbench:list', 'share', '阶段六新增拆单分组入口'),
        ('采购决策', 3, 'decision', 'purchase/decision/index', 'PurchaseDecision', 'purchase:workbench:list', 'finished', '阶段六新增采购决策入口'),
        ('到货确认', 7, 'arrivalConfirm', 'purchase/arrivalConfirm/index', 'PurchaseArrivalConfirm', 'purchase:supplierDelivery:list', 'guide', '阶段六新增到货确认入口')
) AS planned(menu_name, order_num, path, component, route_name, perms, icon, remark)
CROSS JOIN LATERAL (
    SELECT menu_id
    FROM sys_menu
    WHERE path = 'purchase'
      AND parent_id = 0
    LIMIT 1
) AS purchase_parent
WHERE NOT EXISTS (
    SELECT 1
    FROM sys_menu existing
    WHERE existing.parent_id = purchase_parent.menu_id
      AND existing.component = planned.component
);

COMMIT;
