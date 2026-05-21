ALTER TABLE purchase_request
    ADD COLUMN IF NOT EXISTS tech_requirements JSONB;

COMMENT ON COLUMN purchase_request.tech_requirements IS '下单时的技术要求快照';
