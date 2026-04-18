-- 2026-04-17
-- Purpose:
-- Add a lightweight schedule trigger event table for the first demo loop:
-- procurement inbound -> material complete -> schedule reminder.

CREATE TABLE IF NOT EXISTS public.schedule_trigger_event (
    id BIGSERIAL PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,
    mold_id BIGINT,
    mold_no VARCHAR(50),
    mold_name VARCHAR(200),
    source_type VARCHAR(50),
    source_id BIGINT,
    source_no VARCHAR(50),
    status VARCHAR(20) DEFAULT 'pending',
    remark TEXT,
    handled_by BIGINT,
    handled_at TIMESTAMP,
    handled_remark TEXT,
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

COMMENT ON TABLE public.schedule_trigger_event IS '排产触发事件表';
COMMENT ON COLUMN public.schedule_trigger_event.event_type IS '事件类型，如 material.complete';
COMMENT ON COLUMN public.schedule_trigger_event.mold_id IS '模具ID';
COMMENT ON COLUMN public.schedule_trigger_event.mold_no IS '模具编号快照';
COMMENT ON COLUMN public.schedule_trigger_event.mold_name IS '模具名称快照';
COMMENT ON COLUMN public.schedule_trigger_event.source_type IS '来源类型，如 material_inbound';
COMMENT ON COLUMN public.schedule_trigger_event.source_id IS '来源单据ID';
COMMENT ON COLUMN public.schedule_trigger_event.source_no IS '来源单据编号';
COMMENT ON COLUMN public.schedule_trigger_event.status IS '状态：pending/handled/ignored';
COMMENT ON COLUMN public.schedule_trigger_event.remark IS '事件说明';
COMMENT ON COLUMN public.schedule_trigger_event.handled_by IS '处理人';
COMMENT ON COLUMN public.schedule_trigger_event.handled_at IS '处理时间';
COMMENT ON COLUMN public.schedule_trigger_event.handled_remark IS '处理说明';

CREATE INDEX IF NOT EXISTS idx_schedule_trigger_event_status
    ON public.schedule_trigger_event (status)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_schedule_trigger_event_mold
    ON public.schedule_trigger_event (mold_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_schedule_trigger_event_source
    ON public.schedule_trigger_event (source_type, source_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE UNIQUE INDEX IF NOT EXISTS ux_schedule_trigger_event_source_once
    ON public.schedule_trigger_event (event_type, mold_id, source_type, source_id)
    WHERE COALESCE(is_deleted, 0) = 0
      AND source_type IS NOT NULL
      AND source_id IS NOT NULL;

-- Ensure the demo page that shows trigger events is visible in the dynamic menu.
INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    6000, '生产管理', 0, 6, 'production', NULL, '', '',
    1, 0, 'M', '0', '0', '', 'tool',
    'admin', CURRENT_TIMESTAMP, '', NULL, '生产管理目录'
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE menu_id = 6000
);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    6020, '排产调度', 6000, 4, 'schedule', 'production/schedule/index', NULL, 'ProductionSchedule',
    1, 0, 'C', '0', '0', 'production:schedule:list', 'calendar',
    'admin', CURRENT_TIMESTAMP, '', NULL, '排产调度菜单'
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE menu_id = 6020
);

UPDATE public.sys_menu
SET visible = '0',
    status = '0',
    path = 'schedule',
    component = 'production/schedule/index',
    route_name = 'ProductionSchedule',
    perms = 'production:schedule:list',
    update_by = 'admin',
    update_time = CURRENT_TIMESTAMP
WHERE menu_id = 6020;

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT item.menu_id, item.menu_name, 6020, item.order_num, '', NULL, NULL, '',
       1, 0, 'F', '0', '0', item.perms, '#',
       'admin', CURRENT_TIMESTAMP, '', NULL, ''
FROM (
    VALUES
        (6021, '排产计划查询', 1, 'production:schedule:query'),
        (6022, '排产计划新增', 2, 'production:schedule:add'),
        (6023, '排产计划修改', 3, 'production:schedule:edit'),
        (6024, '排产计划删除', 4, 'production:schedule:remove'),
        (6025, '执行排产', 5, 'production:schedule:execute')
) AS item(menu_id, menu_name, order_num, perms)
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu existing WHERE existing.menu_id = item.menu_id
);

-- Grant this page to roles that already have the production parent menu.
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT role_ids.role_id, menu_ids.menu_id
FROM (
    SELECT DISTINCT role_id
    FROM public.sys_role_menu
    WHERE menu_id = 6000
) role_ids
CROSS JOIN (
    VALUES (6020), (6021), (6022), (6023), (6024), (6025)
) AS menu_ids(menu_id)
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_role_menu existing
    WHERE existing.role_id = role_ids.role_id
      AND existing.menu_id = menu_ids.menu_id
);
