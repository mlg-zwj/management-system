-- Clear Agent-side message records, order center projections, and task cards.
-- Run this file ONLY in database: agent

BEGIN;

DO $$
BEGIN
    IF current_database() <> 'agent' THEN
        RAISE EXCEPTION 'This cleanup SQL must run in database agent, current database is %', current_database();
    END IF;
END $$;

-- Preview before cleanup.
SELECT 'agent_sessions' AS table_name, count(*) AS row_count FROM public.agent_sessions
UNION ALL SELECT 'session_events', count(*) FROM public.session_events
UNION ALL SELECT 'agent_tasks', count(*) FROM public.agent_tasks
UNION ALL SELECT 'agent_task_events', count(*) FROM public.agent_task_events
UNION ALL SELECT 'procurement_purchase_orders', count(*) FROM public.procurement_purchase_orders
UNION ALL SELECT 'procurement_order_suppliers', count(*) FROM public.procurement_order_suppliers
UNION ALL SELECT 'procurement_followup_tasks', count(*) FROM public.procurement_followup_tasks
UNION ALL SELECT 'procurement_order_exceptions', count(*) FROM public.procurement_order_exceptions
UNION ALL SELECT 'procurement_trace_events', count(*) FROM public.procurement_trace_events
UNION ALL SELECT 'external_callback_outbox', count(*) FROM public.external_callback_outbox
UNION ALL SELECT 'procurement_supplier_inquiries', count(*) FROM public.procurement_supplier_inquiries;

-- Unified Agent task center.
DELETE FROM public.agent_task_events;
DELETE FROM public.agent_tasks;

-- Agent conversation/event replay data.
DELETE FROM public.session_events;

-- Agent-side procurement order center projections and callback runtime data.
DELETE FROM public.external_callback_outbox
WHERE aggregate_type IN ('procurement_purchase_order', 'procurement_order_supplier');

DELETE FROM public.procurement_trace_events;
DELETE FROM public.procurement_followup_tasks;
DELETE FROM public.procurement_order_exceptions;
DELETE FROM public.procurement_order_suppliers;
DELETE FROM public.procurement_purchase_orders;
DELETE FROM public.procurement_supplier_inquiries;

-- Clear embedded UI snapshots/messages that live inside agent_sessions.state.
UPDATE public.agent_sessions
SET
    title = NULL,
    state = '{}'::jsonb,
    updated_at = now();

-- Verify after cleanup.
SELECT 'agent_sessions_with_nonempty_state' AS check_name, count(*) AS remaining
FROM public.agent_sessions
WHERE state <> '{}'::jsonb
UNION ALL SELECT 'session_events', count(*) FROM public.session_events
UNION ALL SELECT 'agent_tasks', count(*) FROM public.agent_tasks
UNION ALL SELECT 'agent_task_events', count(*) FROM public.agent_task_events
UNION ALL SELECT 'procurement_purchase_orders', count(*) FROM public.procurement_purchase_orders
UNION ALL SELECT 'procurement_order_suppliers', count(*) FROM public.procurement_order_suppliers
UNION ALL SELECT 'procurement_followup_tasks', count(*) FROM public.procurement_followup_tasks
UNION ALL SELECT 'procurement_order_exceptions', count(*) FROM public.procurement_order_exceptions
UNION ALL SELECT 'procurement_trace_events', count(*) FROM public.procurement_trace_events
UNION ALL SELECT 'external_callback_outbox[procurement]', count(*)
FROM public.external_callback_outbox
WHERE aggregate_type IN ('procurement_purchase_order', 'procurement_order_supplier')
UNION ALL SELECT 'procurement_supplier_inquiries', count(*) FROM public.procurement_supplier_inquiries;

COMMIT;

