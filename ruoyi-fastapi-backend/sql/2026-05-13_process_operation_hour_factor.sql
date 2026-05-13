ALTER TABLE process_operation
  ADD COLUMN IF NOT EXISTS base_hours NUMERIC(10, 2),
  ADD COLUMN IF NOT EXISTS hour_factor NUMERIC(10, 4);

ALTER TABLE process_operation_face
  ADD COLUMN IF NOT EXISTS base_plan_hours NUMERIC(10, 2),
  ADD COLUMN IF NOT EXISTS hour_factor NUMERIC(10, 4);
