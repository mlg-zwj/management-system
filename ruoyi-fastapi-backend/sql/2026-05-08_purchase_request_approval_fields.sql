BEGIN;

ALTER TABLE public.purchase_request
    ADD COLUMN IF NOT EXISTS workflow_instance_id bigint,
    ADD COLUMN IF NOT EXISTS approval_status varchar(32),
    ADD COLUMN IF NOT EXISTS approval_comment text,
    ADD COLUMN IF NOT EXISTS last_approval_time timestamp(6);

COMMENT ON COLUMN public.purchase_request.workflow_instance_id IS 'Workflow instance ID';
COMMENT ON COLUMN public.purchase_request.approval_status IS 'Approval status';
COMMENT ON COLUMN public.purchase_request.approval_comment IS 'Latest approval comment';
COMMENT ON COLUMN public.purchase_request.last_approval_time IS 'Latest approval action time';

CREATE INDEX IF NOT EXISTS idx_purchase_request_workflow_instance_id
    ON public.purchase_request (workflow_instance_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_approval_status
    ON public.purchase_request (approval_status);

COMMIT;
