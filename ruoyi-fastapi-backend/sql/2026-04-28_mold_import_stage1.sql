ALTER TABLE IF EXISTS mold
    ADD COLUMN IF NOT EXISTS import_status varchar(32),
    ADD COLUMN IF NOT EXISTS last_import_task_id varchar(64),
    ADD COLUMN IF NOT EXISTS last_import_at timestamp;

ALTER TABLE IF EXISTS part
    ADD COLUMN IF NOT EXISTS import_status varchar(32),
    ADD COLUMN IF NOT EXISTS last_import_task_id varchar(64),
    ADD COLUMN IF NOT EXISTS last_import_error text,
    ADD COLUMN IF NOT EXISTS last_verified_at timestamp;

CREATE TABLE IF NOT EXISTS mold_import_task (
    id bigserial PRIMARY KEY,
    task_id varchar(64) NOT NULL UNIQUE,
    mold_id bigint NOT NULL,
    mold_no varchar(50) NOT NULL,
    status varchar(32) NOT NULL DEFAULT 'pending',
    zip_file_name varchar(255),
    workspace_root text,
    total_json_files integer NOT NULL DEFAULT 0,
    skeleton_created_count integer NOT NULL DEFAULT 0,
    processed_part_count integer NOT NULL DEFAULT 0,
    success_part_count integer NOT NULL DEFAULT 0,
    failed_part_count integer NOT NULL DEFAULT 0,
    current_part_no varchar(100),
    current_stage varchar(32),
    error_summary text,
    part_failures_json text,
    started_at timestamp,
    finished_at timestamp,
    created_at timestamp DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp DEFAULT CURRENT_TIMESTAMP,
    is_deleted smallint DEFAULT 0,
    created_by bigint,
    updated_by bigint
);

CREATE INDEX IF NOT EXISTS idx_mold_import_task_mold_id ON mold_import_task(mold_id);
CREATE INDEX IF NOT EXISTS idx_mold_import_task_status ON mold_import_task(status);
