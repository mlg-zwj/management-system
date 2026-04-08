BEGIN;

-- 审批管理下新增“审批消息”入口，作为审批与关键业务节点的统一留痕入口
-- 执行日期：2026-04-05
-- 适用数据库：PostgreSQL

-- 1. 将审批管理下原有菜单顺序后移，为“审批消息”预留位置
UPDATE public.sys_menu
SET order_num = CASE
    WHEN menu_id = 6109 THEN 4
    WHEN menu_id = 6111 THEN 5
    ELSE order_num
END,
    update_by = 'sql_approval_message_20260405',
    update_time = CURRENT_TIMESTAMP
WHERE menu_id IN (6109, 6111);

-- 2. 新增审批消息菜单，直接进入消息中心的全量视图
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
VALUES (
    6114,
    '审批消息',
    6100,
    3,
    'approvalMessage',
    'message/index',
    '{"readStatus":"all","from":"approvalManage"}',
    'ApprovalMessage',
    1,
    0,
    'C',
    '0',
    '0',
    'system:message:list',
    'message',
    'sql_approval_message_20260405',
    CURRENT_TIMESTAMP,
    'sql_approval_message_20260405',
    CURRENT_TIMESTAMP,
    '审批管理第一阶段统一留痕入口，聚合审批与关键业务节点消息'
)
ON CONFLICT (menu_id) DO UPDATE SET
    menu_name = EXCLUDED.menu_name,
    parent_id = EXCLUDED.parent_id,
    order_num = EXCLUDED.order_num,
    path = EXCLUDED.path,
    component = EXCLUDED.component,
    query = EXCLUDED.query,
    route_name = EXCLUDED.route_name,
    is_frame = EXCLUDED.is_frame,
    is_cache = EXCLUDED.is_cache,
    menu_type = EXCLUDED.menu_type,
    visible = EXCLUDED.visible,
    status = EXCLUDED.status,
    perms = EXCLUDED.perms,
    icon = EXCLUDED.icon,
    update_by = EXCLUDED.update_by,
    update_time = EXCLUDED.update_time,
    remark = EXCLUDED.remark;

-- 3. 已有整修单菜单权限的角色补齐审批管理一级菜单权限
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT rm.role_id, 6100
FROM public.sys_role_menu rm
WHERE rm.menu_id = 3500
  AND NOT EXISTS (
    SELECT 1
    FROM public.sys_role_menu existing_rm
    WHERE existing_rm.role_id = rm.role_id
      AND existing_rm.menu_id = 6100
  );

-- 4. 给已有审批管理或整修单权限的角色补齐审批消息入口权限
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT rm.role_id, 6114
FROM public.sys_role_menu rm
WHERE rm.menu_id IN (6100, 6106, 6109, 6111, 3500)
  AND NOT EXISTS (
    SELECT 1
    FROM public.sys_role_menu existing_rm
    WHERE existing_rm.role_id = rm.role_id
      AND existing_rm.menu_id = 6114
  );

-- 5. 同步菜单序列，避免后续新增菜单主键冲突
SELECT setval('"public"."sys_menu_menu_id_seq"', (SELECT GREATEST(COALESCE(MAX(menu_id), 0), 6114) FROM public.sys_menu), true);

COMMIT;

-- 建议执行后核对：
-- SELECT menu_id, menu_name, parent_id, order_num, path, component, query, perms
-- FROM public.sys_menu
-- WHERE parent_id = 6100
-- ORDER BY order_num, menu_id;
--
-- SELECT role_id, menu_id
-- FROM public.sys_role_menu
-- WHERE menu_id IN (6100, 6114, 3500)
-- ORDER BY role_id, menu_id;
