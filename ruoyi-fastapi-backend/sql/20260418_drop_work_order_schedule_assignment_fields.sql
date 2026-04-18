ALTER TABLE work_order
    DROP COLUMN IF EXISTS schedule_batch_no,
    DROP COLUMN IF EXISTS schedule_version,
    DROP COLUMN IF EXISTS equipment_id,
    DROP COLUMN IF EXISTS equipment_no,
    DROP COLUMN IF EXISTS equipment_name,
    DROP COLUMN IF EXISTS worker_id,
    DROP COLUMN IF EXISTS worker_name;
