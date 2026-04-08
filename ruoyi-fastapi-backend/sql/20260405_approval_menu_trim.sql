BEGIN;

-- 审批管理第一阶段菜单收口
-- 执行日期：2026-04-05
-- 适用数据库：PostgreSQL
-- 目标：审批管理下仅保留“流程定义”和“审批消息”两个可见二级菜单
-- 口径：AI/业务页负责执行动作，审批消息负责统一留痕

-- 1. 审批管理下重新排序
UPDATE public.sys_menu
SET order_num = CASE
    WHEN menu_id = 6101 THEN 1
    WHEN menu_id = 6114 THEN 2
    WHEN menu_id = 6106 THEN 3
    WHEN menu_id = 6109 THEN 4
    WHEN menu_id = 6111 THEN 5
    ELSE order_num
END,
    update_by = 'sql_approval_menu_trim_20260405',
    update_time = CURRENT_TIMESTAMP
WHERE menu_id IN (6101, 6114, 6106, 6109, 6111);

-- 2. 第一阶段仅保留“流程定义”“审批消息”可见
UPDATE public.sys_menu
SET visible = CASE
    WHEN menu_id IN (6101, 6114) THEN '0'
    WHEN menu_id IN (6106, 6109, 6111) THEN '1'
    ELSE visible
END,
    update_by = 'sql_approval_menu_trim_20260405',
    update_time = CURRENT_TIMESTAMP
WHERE menu_id IN (6101, 6114, 6106, 6109, 6111);

-- 3. 统一补充备注，便于后续排查
UPDATE public.sys_menu
SET remark = CASE
    WHEN menu_id = 6101 THEN '审批管理第一阶段保留菜单：流程模板配置入口'
    WHEN menu_id = 6114 THEN '审批管理第一阶段保留菜单：统一审批留痕入口'
    WHEN menu_id = 6106 THEN '审批管理第一阶段隐藏菜单：待后续统一待办闭环后再恢复'
    WHEN menu_id = 6109 THEN '审批管理第一阶段隐藏菜单：当前未形成有效记录页，待后续补齐'
    WHEN menu_id = 6111 THEN '审批管理第一阶段隐藏菜单：待后续统一申请闭环后再恢复'
    ELSE remark
END,
    update_by = 'sql_approval_menu_trim_20260405',
    update_time = CURRENT_TIMESTAMP
WHERE menu_id IN (6101, 6114, 6106, 6109, 6111);

COMMIT;

-- 建议执行后核对：
-- SELECT menu_id, menu_name, order_num, visible, status, remark
-- FROM public.sys_menu
-- WHERE parent_id = 6100
-- ORDER BY order_num, menu_id;
