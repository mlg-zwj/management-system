-- Phase 2 supplement: clarify workbench todo as approval center
-- Reference: base.sql / 20260402_phase2_menu_restructure.sql
-- Notes:
-- 1. Frontend compatibility route `/approval-center` is available after this batch.
-- 2. This script keeps menu_id 6106 unchanged and only updates menu semantics.

UPDATE "public"."sys_menu"
SET
  "menu_name" = '审批中心',
  "path" = 'todo',
  "component" = 'workflow/myTodo/index',
  "route_name" = 'WorkbenchTodo',
  "icon" = 'guide',
  "update_by" = 'admin',
  "update_time" = '2026-04-02 23:10:00',
  "remark" = '第二阶段补充：工作台待办统一命名为审批中心'
WHERE "menu_id" = 6106;
