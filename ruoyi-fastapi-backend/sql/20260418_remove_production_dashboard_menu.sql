-- 删除“生产驾驶舱”菜单及关联授权

DELETE FROM sys_role_menu
WHERE menu_id IN (
    SELECT menu_id
    FROM sys_menu
    WHERE menu_id = 6090
       OR route_name = 'ProductionDashboard'
       OR component = 'production/dashboard/index'
       OR menu_name = '生产驾驶舱'
);

DELETE FROM sys_menu
WHERE menu_id = 6090
   OR route_name = 'ProductionDashboard'
   OR component = 'production/dashboard/index'
   OR menu_name = '生产驾驶舱';
