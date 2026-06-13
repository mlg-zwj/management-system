-- Procurement AI follow-up reminders.
-- Chat only reads/calls ERP actions; these jobs create ERP dispatch reminders.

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
    '采购AI交期前异常询问',
    'default',
    'default',
    'module_task.procurement_agent_followup_jobs.scan_pre_delivery_exception_followups',
    '',
    '{"days_before": 1, "limit": 200}',
    '0 * * * *',
    '3',
    '1',
    '0',
    'admin',
    NOW(),
    'admin',
    NOW(),
    '扫描已接单且交期临近、尚未足量发货的采购订单，生成供应商 followup dispatch。'
WHERE NOT EXISTS (
    SELECT 1
    FROM sys_job
    WHERE invoke_target = 'module_task.procurement_agent_followup_jobs.scan_pre_delivery_exception_followups'
);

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
    '采购AI到期发货询问',
    'default',
    'default',
    'module_task.procurement_agent_followup_jobs.scan_due_shipment_followups',
    '',
    '{"limit": 200}',
    '*/30 * * * *',
    '3',
    '1',
    '0',
    'admin',
    NOW(),
    'admin',
    NOW(),
    '扫描已接单且到期未足量发货的采购订单，生成供应商发货确认 followup dispatch。'
WHERE NOT EXISTS (
    SELECT 1
    FROM sys_job
    WHERE invoke_target = 'module_task.procurement_agent_followup_jobs.scan_due_shipment_followups'
);
