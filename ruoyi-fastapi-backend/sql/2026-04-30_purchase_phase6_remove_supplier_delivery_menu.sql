BEGIN;

-- 第6版后续收口：移除“供应商发货单/发货处理”旧菜单入口
-- 目标：
-- 1. 普通采购页面主线统一为“采购订单 -> 到货确认 -> 入库确认”
-- 2. 删除采购管理下 supplierDelivery 菜单暴露，避免用户继续从菜单理解为“发货执行节点还能直接推进入库”
-- 3. 保留 supplierDeliveryException 异常处理菜单
-- 4. 保留旧路由兼容页，不依赖菜单继续暴露

-- 删除 supplierDelivery 按钮权限菜单与角色关联
DELETE FROM sys_role_menu
WHERE menu_id IN (
    SELECT menu_id
    FROM sys_menu
    WHERE perms IN (
        'purchase:supplierDelivery:remove',
        'purchase:supplierDelivery:edit',
        'purchase:supplierDelivery:query',
        'purchase:supplierDelivery:inbound'
    )
);

DELETE FROM sys_menu
WHERE perms IN (
    'purchase:supplierDelivery:remove',
    'purchase:supplierDelivery:edit',
    'purchase:supplierDelivery:query',
    'purchase:supplierDelivery:inbound'
);

-- 删除采购管理下 supplierDelivery 页面菜单与角色关联
DELETE FROM sys_role_menu
WHERE menu_id IN (
    SELECT menu_id
    FROM sys_menu
    WHERE component = 'purchase/supplierDelivery/index'
       OR path = 'supplierDelivery'
);

DELETE FROM sys_menu
WHERE component = 'purchase/supplierDelivery/index'
   OR path = 'supplierDelivery';

COMMIT;
