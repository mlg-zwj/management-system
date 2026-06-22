-- 启用通用审批“流程定义”菜单入口。
-- 适用场景：
-- 1. 前端已有页面 src/views/workflow/processDefinition/index.vue；
-- 2. 远端库存在审批菜单但“流程定义”被隐藏，或菜单缺失；
-- 3. 需要在侧边栏“消息管理”下看到“流程定义”，用于维护审批模板、节点和人员选择规则。
--
-- 可重复执行：使用固定 menu_id + ON CONFLICT 做幂等 upsert。
-- 注意：本脚本只修改 sys_menu / sys_role_menu 菜单权限配置，不修改业务数据。

BEGIN;

-- 父级：审批管理。后端菜单展示层会把 route_name/path 为 Workflow 的菜单显示为“消息管理”。
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
VALUES (
    6100, '审批管理', 0, 9, 'workflow', NULL, NULL, 'Workflow',
    1, 0, 'M', '0', '0', '', 'checkbox',
    'system', now(), 'system', now(), '通用审批中心'
)
ON CONFLICT (menu_id) DO UPDATE
SET menu_name = EXCLUDED.menu_name,
    parent_id = EXCLUDED.parent_id,
    order_num = EXCLUDED.order_num,
    path = EXCLUDED.path,
    component = EXCLUDED.component,
    route_name = EXCLUDED.route_name,
    is_frame = EXCLUDED.is_frame,
    is_cache = EXCLUDED.is_cache,
    menu_type = EXCLUDED.menu_type,
    visible = '0',
    status = '0',
    perms = EXCLUDED.perms,
    icon = EXCLUDED.icon,
    update_by = 'system',
    update_time = now(),
    remark = EXCLUDED.remark;

-- 子级：流程定义。这里必须 visible='0' 才会在侧边栏显示。
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
VALUES (
    6101, '流程定义', 6100, 1, 'processDefinition', 'workflow/processDefinition/index', NULL, 'ProcessDefinition',
    1, 0, 'C', '0', '0', 'workflow:process:list', 'tree-table',
    'system', now(), 'system', now(), '维护通用审批流程模板、节点、角色和可选人员'
)
ON CONFLICT (menu_id) DO UPDATE
SET menu_name = EXCLUDED.menu_name,
    parent_id = EXCLUDED.parent_id,
    order_num = EXCLUDED.order_num,
    path = EXCLUDED.path,
    component = EXCLUDED.component,
    route_name = EXCLUDED.route_name,
    is_frame = EXCLUDED.is_frame,
    is_cache = EXCLUDED.is_cache,
    menu_type = EXCLUDED.menu_type,
    visible = '0',
    status = '0',
    perms = EXCLUDED.perms,
    icon = EXCLUDED.icon,
    update_by = 'system',
    update_time = now(),
    remark = EXCLUDED.remark;

-- 流程定义按钮权限。
INSERT INTO sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
VALUES
    (6102, '流程查询', 6101, 1, '', NULL, NULL, '', 1, 0, 'F', '0', '0', 'workflow:process:query', '#', 'system', now(), 'system', now(), ''),
    (6103, '流程新增', 6101, 2, '', NULL, NULL, '', 1, 0, 'F', '0', '0', 'workflow:process:add', '#', 'system', now(), 'system', now(), ''),
    (6104, '流程修改', 6101, 3, '', NULL, NULL, '', 1, 0, 'F', '0', '0', 'workflow:process:edit', '#', 'system', now(), 'system', now(), ''),
    (6105, '流程删除', 6101, 4, '', NULL, NULL, '', 1, 0, 'F', '0', '0', 'workflow:process:remove', '#', 'system', now(), 'system', now(), '')
ON CONFLICT (menu_id) DO UPDATE
SET menu_name = EXCLUDED.menu_name,
    parent_id = EXCLUDED.parent_id,
    order_num = EXCLUDED.order_num,
    menu_type = EXCLUDED.menu_type,
    visible = '0',
    status = '0',
    perms = EXCLUDED.perms,
    icon = EXCLUDED.icon,
    update_by = 'system',
    update_time = now();

-- 给超级管理员角色显式绑定菜单，兼容未启用“超级管理员全权限绕过”的环境。
INSERT INTO sys_role_menu (role_id, menu_id)
SELECT 1, menu_id
FROM sys_menu
WHERE menu_id IN (6100, 6101, 6102, 6103, 6104, 6105)
  AND EXISTS (SELECT 1 FROM sys_role WHERE role_id = 1)
  AND NOT EXISTS (
      SELECT 1
      FROM sys_role_menu rm
      WHERE rm.role_id = 1
        AND rm.menu_id = sys_menu.menu_id
  );

-- 如后续只允许超级管理员维护审批模板，可手动取消下方注释，移除普通业务角色的流程定义入口。
-- DELETE FROM sys_role_menu
-- WHERE menu_id IN (6101, 6102, 6103, 6104, 6105)
--   AND role_id <> 1;

COMMIT;
