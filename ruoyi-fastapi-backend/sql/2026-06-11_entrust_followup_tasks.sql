-- 委外履约跟单任务（EO 工单专用）
CREATE TABLE IF NOT EXISTS entrust_followup_tasks (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL,
    order_no VARCHAR(64) NOT NULL,
    supplier_id INTEGER NULL,
    project_id INTEGER NULL,
    followup_type VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    due_at TIMESTAMP NULL,
    last_notified_at TIMESTAMP NULL,
    notify_count INTEGER NOT NULL DEFAULT 0,
    message TEXT NULL,
    created_by BIGINT NULL,
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP NULL,
    remark TEXT NULL,
    CONSTRAINT uk_entrust_followup_order_type UNIQUE (order_id, followup_type)
);

CREATE INDEX IF NOT EXISTS ix_entrust_followup_tasks_status_due
    ON entrust_followup_tasks (status, due_at);

CREATE INDEX IF NOT EXISTS ix_entrust_followup_tasks_order_no
    ON entrust_followup_tasks (order_no);

COMMENT ON TABLE entrust_followup_tasks IS '委外履约跟单任务';
