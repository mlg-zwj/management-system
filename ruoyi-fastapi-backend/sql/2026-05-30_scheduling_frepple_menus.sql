DO $$
DECLARE
    v_parent_id bigint;
    v_ai_id bigint;
    v_cockpit_id bigint;
    v_planning_id bigint;
    v_production_id bigint;
    v_resource_id bigint;
    v_next_id bigint;
BEGIN
    SELECT menu_id INTO v_parent_id
      FROM public.sys_menu
     WHERE parent_id = 0 AND menu_name = '排产调度管理'
     ORDER BY menu_id
     LIMIT 1;

    IF v_parent_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) + 1 INTO v_parent_id FROM public.sys_menu;
        INSERT INTO public.sys_menu
            (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
        VALUES
            (v_parent_id, 'frePPLe后台', 0, 7, 'scheduling', NULL, '', 'SchedulingManagement', 1, 0, 'M', '0', '0', '', 'schedule', 'admin', now(), 'admin', now(), 'frePPLe排产调度后台菜单');
    ELSE
        UPDATE public.sys_menu
           SET menu_name = 'frePPLe后台',
               path = 'scheduling',
               route_name = 'SchedulingManagement',
               menu_type = 'M',
               visible = '0',
               status = '0',
               remark = 'frePPLe排产调度后台菜单',
               update_by = 'admin',
               update_time = now()
         WHERE menu_id = v_parent_id;
    END IF;

    SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) INTO v_next_id FROM public.sys_menu;
    EXECUTE 'DROP SEQUENCE IF EXISTS pg_temp.scheduling_menu_id_seq';
    EXECUTE format('CREATE TEMP SEQUENCE scheduling_menu_id_seq START WITH %s', v_next_id + 1);

    DELETE FROM public.sys_role_menu
     WHERE menu_id IN (
        SELECT menu_id FROM public.sys_menu WHERE parent_id = v_parent_id OR parent_id IN (
            SELECT menu_id FROM public.sys_menu WHERE parent_id = v_parent_id
        )
     );
    DELETE FROM public.sys_menu
     WHERE parent_id = v_parent_id OR parent_id IN (
        SELECT menu_id FROM public.sys_menu WHERE parent_id = v_parent_id
     );

    v_cockpit_id := nextval('scheduling_menu_id_seq');
    v_ai_id := nextval('scheduling_menu_id_seq');
    v_planning_id := nextval('scheduling_menu_id_seq');
    v_production_id := nextval('scheduling_menu_id_seq');
    v_resource_id := nextval('scheduling_menu_id_seq');

    INSERT INTO public.sys_menu
        (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
    VALUES
        (v_cockpit_id, '仪表盘', v_parent_id, 1, 'cockpit', 'ParentView', '', 'SchedulingCockpit', 1, 0, 'M', '0', '0', '', 'dashboard', 'admin', now(), 'admin', now(), ''),
        (v_ai_id, 'AI 平台', v_parent_id, 2, 'ai', 'ParentView', '', 'SchedulingAi', 1, 0, 'M', '0', '0', '', 'robot', 'admin', now(), 'admin', now(), ''),
        (v_planning_id, '计划排产', v_parent_id, 3, 'planning', 'ParentView', '', 'SchedulingPlanning', 1, 0, 'M', '0', '0', '', 'schedule', 'admin', now(), 'admin', now(), ''),
        (v_production_id, '生产现场', v_parent_id, 4, 'production', 'ParentView', '', 'SchedulingProduction', 1, 0, 'M', '0', '0', '', 'control', 'admin', now(), 'admin', now(), ''),
        (v_resource_id, '资源配置', v_parent_id, 5, 'resource', 'ParentView', '', 'SchedulingResource', 1, 0, 'M', '0', '0', '', 'peoples', 'admin', now(), 'admin', now(), '');

    INSERT INTO public.sys_menu
        (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
    VALUES
        (nextval('scheduling_menu_id_seq'), '工作台', v_cockpit_id, 1, 'dashboard', 'scheduling/dashboard/Dashboard', '', 'SchedulingDashboard', 1, 0, 'C', '0', '0', 'scheduling:dashboard:view', 'dashboard', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '运营看板', v_cockpit_id, 2, 'monitor', 'scheduling/execution/ProductionMonitor', '', 'SchedulingProductionMonitor', 1, 0, 'C', '0', '0', 'scheduling:productionMonitor:list', 'monitor', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), 'AI 助手', v_ai_id, 1, 'assistant', 'scheduling/ai/AIAssistant', '', 'SchedulingAiAssistant', 1, 0, 'C', '0', '0', 'scheduling:ai:assistant', 'message', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '知识库', v_ai_id, 2, 'knowledge', 'scheduling/ai/KnowledgeBase', '', 'SchedulingKnowledgeBase', 1, 0, 'C', '0', '0', 'scheduling:ai:knowledge', 'documentation', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '预排产', v_planning_id, 1, 'smart', 'scheduling/center/SmartScheduling', '', 'SchedulingSmart', 1, 0, 'C', '0', '0', 'scheduling:smart:list', 'guide', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '订单排程', v_planning_id, 2, 'order', 'scheduling/center/OrderScheduling', '', 'SchedulingOrder', 1, 0, 'C', '0', '0', 'scheduling:order:list', 'list', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '甘特计划', v_planning_id, 3, 'gantt', 'scheduling/center/GanttChart', '', 'SchedulingGantt', 1, 0, 'C', '0', '0', 'scheduling:gantt:list', 'chart', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '机台排程', v_planning_id, 4, 'machine-schedule', 'scheduling/center/MachineSchedule', '', 'SchedulingMachineSchedule', 1, 0, 'C', '0', '0', 'scheduling:machine:list', 'tree-table', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '项目进度', v_planning_id, 5, 'project-trace', 'scheduling/project/ProjectTrace', '', 'SchedulingProjectTrace', 1, 0, 'C', '0', '0', 'scheduling:projectTrace:list', 'tree', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '工艺调整', v_planning_id, 6, 'route-adjustment', 'scheduling/center/RouteAdjustment', '', 'SchedulingRouteAdjustment', 1, 0, 'C', '0', '0', 'scheduling:routeAdjustment:list', 'tree', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '异常管理', v_planning_id, 7, 'exception', 'scheduling/center/ExceptionMgmt', '', 'SchedulingException', 1, 0, 'C', '0', '0', 'scheduling:exception:list', 'warning', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '紧急插单', v_planning_id, 8, 'urgent-order', 'scheduling/center/UrgentOrder', '', 'SchedulingUrgentOrder', 1, 0, 'C', '0', '0', 'scheduling:urgentOrder:list', 'time-range', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '设备状态', v_production_id, 1, 'device-runtime-status', 'scheduling/center/DeviceRuntimeStatus', '', 'SchedulingDeviceRuntimeStatus', 1, 0, 'C', '0', '0', 'scheduling:deviceRuntime:list', 'monitor', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '设备报工', v_production_id, 2, 'device-work-report', 'scheduling/center/DeviceWorkReport', '', 'SchedulingDeviceWorkReport', 1, 0, 'C', '0', '0', 'scheduling:deviceWorkReport:list', 'form', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '排班配置', v_resource_id, 1, 'worker-coverage-config', 'scheduling/center/WorkerCoverageConfig', '', 'SchedulingWorkerCoverageConfig', 1, 0, 'C', '0', '0', 'scheduling:workerCoverage:list', 'peoples', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '设备管理', v_resource_id, 2, 'equipment', 'scheduling/assets/EquipmentMgmt', '', 'SchedulingEquipment', 1, 0, 'C', '0', '0', 'scheduling:equipment:list', 'tool', 'admin', now(), 'admin', now(), ''),
        (nextval('scheduling_menu_id_seq'), '刀具中心', v_resource_id, 3, 'tooling', 'scheduling/assets/ToolingCenter', '', 'SchedulingTooling', 1, 0, 'C', '0', '0', 'scheduling:tooling:list', 'skill', 'admin', now(), 'admin', now(), '');

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT r.role_id, m.menu_id
      FROM public.sys_role r
      CROSS JOIN public.sys_menu m
     WHERE r.role_key = 'admin'
       AND (m.menu_id = v_parent_id OR m.parent_id = v_parent_id OR m.parent_id IN (
           SELECT menu_id FROM public.sys_menu WHERE parent_id = v_parent_id
       ))
    ON CONFLICT DO NOTHING;

    SELECT setval('public.sys_menu_menu_id_seq', GREATEST((SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu), (SELECT last_value FROM public.sys_menu_menu_id_seq)), true);
END $$;
