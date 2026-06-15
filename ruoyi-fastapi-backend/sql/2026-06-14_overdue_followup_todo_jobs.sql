-- Supplier todo: overdue followup auto-reminder job.
-- Scans followup_response todos past their remind_after_hours interval.

INSERT INTO sys_job (
    job_name,
    job_group,
    job_executor,
    invoke_target,
    job_args,
    job_kwargs,
    cron_expression,
    misfire_policy,
    concurrent,
    status,
    create_by,
    create_time,
    update_by,
    update_time,
    remark
)
SELECT
    '委外催单超时自动提醒',
    'default',
    'default',
    'module_task.procurement_agent_followup_jobs.scan_overdue_followup_todos',
    '',
    '{"limit": 100}',
    '0 0 */2 * * ?',
    '3',
    '1',
    '0',
    'admin',
    NOW(),
    'admin',
    NOW(),
    '每2小时扫描催单待办，超时未回复的自动增加提醒次数。'
WHERE NOT EXISTS (
    SELECT 1
    FROM sys_job
    WHERE invoke_target = 'module_task.procurement_agent_followup_jobs.scan_overdue_followup_todos'
);

-- Create supplier todo + notification tables
CREATE TABLE IF NOT EXISTS entrust_supplier_todos (
    id SERIAL PRIMARY KEY,
    supplier_id INTEGER NOT NULL,
    todo_type VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    ref_type VARCHAR(64),
    ref_id INTEGER,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    due_at TIMESTAMP,
    remind_after_hours INTEGER,
    remind_count INTEGER NOT NULL DEFAULT 0,
    last_reminded_at TIMESTAMP,
    payload JSONB,
    response_data JSONB,
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);
COMMENT ON TABLE entrust_supplier_todos IS '加工商统一待办';

CREATE TABLE IF NOT EXISTS entrust_agent_notifications (
    id SERIAL PRIMARY KEY,
    target_user_id BIGINT NOT NULL,
    supplier_id INTEGER,
    supplier_name VARCHAR(128),
    notification_type VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT,
    payload JSONB,
    status VARCHAR(16) NOT NULL DEFAULT 'unread',
    session_id VARCHAR(64),
    created_at TIMESTAMP DEFAULT NOW(),
    read_at TIMESTAMP
);
COMMENT ON TABLE entrust_agent_notifications IS 'AI对话通知';

-- Create index for performance
CREATE INDEX IF NOT EXISTS idx_supplier_todos_supplier_status ON entrust_supplier_todos (supplier_id, status);
CREATE INDEX IF NOT EXISTS idx_agent_notif_user_status ON entrust_agent_notifications (target_user_id, status);

-- Register processor todo menu under 委外管理 (menu_id=6212)
-- Menu path: /outsource/processor-todo
-- Component: entrust/processor/todo/index
INSERT INTO sys_menu (menu_name, parent_id, order_num, path, component, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
SELECT '待办事项', 6212, 15, 'processor-todo', 'entrust/processor/todo/index', 1, 0, 'C', '0', '0', 'entrust:todo:list', 'todo', 'admin', NOW(), 'admin', NOW(), '加工商待办事项'
WHERE NOT EXISTS (
    SELECT 1 FROM sys_menu WHERE path = 'processor-todo' AND component = 'entrust/processor/todo/index'
);

-- Grant todo menu to processor role (role_id=38) and admin role (role_id=1)
INSERT INTO sys_role_menu (role_id, menu_id)
SELECT r.role_id, m.menu_id
FROM sys_menu m
CROSS JOIN (VALUES (1), (38)) AS r(role_id)
WHERE m.path = 'processor-todo' AND m.component = 'entrust/processor/todo/index'
ON CONFLICT DO NOTHING;

