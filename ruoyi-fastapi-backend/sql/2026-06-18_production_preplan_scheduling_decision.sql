ALTER TABLE public.production_preplan_order
    ADD COLUMN IF NOT EXISTS scheduling_session_id varchar(64),
    ADD COLUMN IF NOT EXISTS scheduling_session_code varchar(64),
    ADD COLUMN IF NOT EXISTS scheduling_decision varchar(32),
    ADD COLUMN IF NOT EXISTS capacity_status varchar(32),
    ADD COLUMN IF NOT EXISTS outsource_decision_status varchar(32),
    ADD COLUMN IF NOT EXISTS outsource_suggestion_count integer,
    ADD COLUMN IF NOT EXISTS mandatory_outsource_count integer,
    ADD COLUMN IF NOT EXISTS promotable_task_count integer,
    ADD COLUMN IF NOT EXISTS scheduling_decision_summary text,
    ADD COLUMN IF NOT EXISTS scheduling_decision_payload text,
    ADD COLUMN IF NOT EXISTS scheduling_decision_at timestamp;

CREATE INDEX IF NOT EXISTS idx_production_preplan_order_decision
    ON public.production_preplan_order (scheduling_decision, scheduling_decision_at DESC);
