-- Clear ERP workflow/notice residuals that still appear in the Agent approval tool.
-- Run this file ONLY in the current ERP business database: postgres
-- Do NOT run in mold_cost_db.

BEGIN;

DO $$
BEGIN
    IF current_database() <> 'postgres' THEN
        RAISE EXCEPTION 'This cleanup SQL must run in ERP database postgres, current database is %', current_database();
    END IF;
END $$;

CREATE TEMP TABLE tmp_agent_ui_pr_workflow_instance_ids ON COMMIT DROP AS
SELECT id
FROM public.wf_process_instance
WHERE business_no LIKE 'PR2026%';

CREATE TEMP TABLE tmp_agent_ui_pr_notice_ids ON COMMIT DROP AS
SELECT notice_id
FROM public.sys_notice
WHERE notice_title LIKE '%PR2026%'
   OR remark LIKE '%PR2026%';

-- Preview before cleanup.
SELECT 'wf_process_instance[PR2026]' AS table_name, count(*) AS row_count
FROM public.wf_process_instance
WHERE id IN (SELECT id FROM tmp_agent_ui_pr_workflow_instance_ids)
UNION ALL SELECT 'wf_todo_task[PR2026]', count(*)
FROM public.wf_todo_task
WHERE business_no LIKE 'PR2026%'
UNION ALL SELECT 'wf_approval_record[PR2026 instances]', count(*)
FROM public.wf_approval_record
WHERE instance_id IN (SELECT id FROM tmp_agent_ui_pr_workflow_instance_ids)
UNION ALL SELECT 'sys_notice[PR2026]', count(*)
FROM public.sys_notice
WHERE notice_id IN (SELECT notice_id FROM tmp_agent_ui_pr_notice_ids)
UNION ALL SELECT 'sys_notice_read[PR2026 notices]', count(*)
FROM public.sys_notice_read
WHERE notice_id IN (SELECT notice_id FROM tmp_agent_ui_pr_notice_ids);

-- Workflow children before workflow heads.
DELETE FROM public.wf_approval_record
WHERE instance_id IN (SELECT id FROM tmp_agent_ui_pr_workflow_instance_ids);

DELETE FROM public.wf_todo_task
WHERE business_no LIKE 'PR2026%'
   OR instance_id IN (SELECT id FROM tmp_agent_ui_pr_workflow_instance_ids);

DELETE FROM public.wf_process_instance
WHERE id IN (SELECT id FROM tmp_agent_ui_pr_workflow_instance_ids);

-- Message center notifications generated for those PR workflow rows.
DELETE FROM public.sys_notice_read
WHERE notice_id IN (SELECT notice_id FROM tmp_agent_ui_pr_notice_ids);

DELETE FROM public.sys_notice
WHERE notice_id IN (SELECT notice_id FROM tmp_agent_ui_pr_notice_ids);

-- Verify after cleanup.
SELECT 'wf_process_instance[PR2026]' AS check_name, count(*) AS remaining
FROM public.wf_process_instance
WHERE business_no LIKE 'PR2026%'
UNION ALL SELECT 'wf_todo_task[PR2026]', count(*)
FROM public.wf_todo_task
WHERE business_no LIKE 'PR2026%'
UNION ALL SELECT 'sys_notice[PR2026]', count(*)
FROM public.sys_notice
WHERE notice_title LIKE '%PR2026%'
   OR remark LIKE '%PR2026%';

COMMIT;

