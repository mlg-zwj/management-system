ALTER TABLE IF EXISTS part
    ADD COLUMN IF NOT EXISTS nc_program_status varchar(32),
    ADD COLUMN IF NOT EXISTS nc_program_status_label varchar(32),
    ADD COLUMN IF NOT EXISTS nc_program_check_message varchar(1000),
    ADD COLUMN IF NOT EXISTS nc_program_missing_names text,
    ADD COLUMN IF NOT EXISTS nc_program_verified_at timestamp,
    ADD COLUMN IF NOT EXISTS nc_program_check_source varchar(64),
    ADD COLUMN IF NOT EXISTS nc_program_check_version varchar(32);
