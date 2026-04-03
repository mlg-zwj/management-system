-- Phase 2 finalize: tighten menu semantics for approval/message/notice ownership
-- Reference: base.sql / 20260402_phase2_menu_restructure.sql / 20260402_phase2_approval_center_entry.sql
-- Notes:
-- 1. This script is additive and idempotent.
-- 2. It does not change old menu IDs, only clarifies labels, ordering and remarks.
-- 3. "审批中心" is the user-facing processing入口; "审批配置" is the admin-facing flow configuration入口.

UPDATE "public"."sys_menu"
SET
  "menu_name" = '审批中心',
  "parent_id" = 6115,
  "order_num" = 2,
  "path" = 'todo',
  "component" = 'workflow/myTodo/index',
  "route_name" = 'WorkbenchTodo',
  "icon" = 'guide',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 23:45:00',
  "remark" = '第二阶段收尾：工作台统一处理审批、确认和整修待办'
WHERE "menu_id" = 6106;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '审批配置',
  "order_num" = 7,
  "icon" = 'operation',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 23:45:00',
  "remark" = '第二阶段收尾：仅负责流程配置与审批模板维护'
WHERE "menu_id" = 6100;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '消息中心',
  "parent_id" = 6115,
  "order_num" = 3,
  "path" = 'message',
  "component" = 'message/index',
  "route_name" = 'WorkbenchMessage',
  "icon" = 'message',
  "perms" = 'message:center:list',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 23:45:00',
  "remark" = '第二阶段收尾：统一承接业务提醒、通知查看和公告阅读'
WHERE "menu_id" = 6114;

UPDATE "public"."sys_menu"
SET
  "menu_name" = '公告管理',
  "parent_id" = 1,
  "order_num" = 8,
  "update_by" = 'admin',
  "update_time" = '2026-04-02 23:45:00',
  "remark" = '第二阶段收尾：仅维护制度通知与系统公告内容'
WHERE "menu_id" = 107;
