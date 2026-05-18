-- 将“生产管理 / 排产调度”由本地页面改为外链。
-- 依据现有后端路由规则：
-- sys_menu.is_frame = 0 且 path 为 http(s) 地址时，前端生成 InnerLink iframe 路由。

BEGIN;

UPDATE sys_menu
SET
    path = 'http://192.168.3.101:8010/vue/',
    component = NULL,
    query = '',
    route_name = 'ProductionScheduleExternal',
    is_frame = 0,
    perms = '',
    update_by = 'schedule_external_link_20260517',
    update_time = NOW(),
    remark = '排产调度外链菜单'
WHERE menu_id = 6020;

DELETE FROM sys_role_menu
WHERE menu_id IN (6021, 6022, 6023, 6024, 6025);

DELETE FROM sys_menu
WHERE menu_id IN (6021, 6022, 6023, 6024, 6025);

COMMIT;
