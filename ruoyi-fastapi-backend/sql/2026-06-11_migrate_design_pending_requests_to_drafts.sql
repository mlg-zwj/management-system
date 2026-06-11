-- Migrate legacy design-upload purchase_request rows back to design_order_draft.
-- Scope is intentionally narrow:
--   1. source_system = design_upload
--   2. approval_status = design_pending
--   3. workflow_instance_id is null
--   4. no purchase order
--   5. no split group
-- The original purchase_request rows are soft-deleted after draft creation.

BEGIN;

CREATE TABLE IF NOT EXISTS public.design_order_draft (
    id bigserial PRIMARY KEY,
    draft_no varchar(50) NOT NULL UNIQUE,
    session_id bigint,
    legacy_request_id bigint,
    legacy_request_no varchar(50),
    mold_code varchar(100),
    sheet_type varchar(50) NOT NULL,
    file_name varchar(255),
    parsed_payload_json text NOT NULL,
    tech_requirements_json text,
    design_order_type varchar(50),
    design_order_sub_type varchar(50),
    urgency_level varchar(20),
    expected_date timestamp,
    status varchar(32) NOT NULL DEFAULT 'pending',
    approval_user_id bigint,
    approval_user_name varchar(50),
    approval_time timestamp,
    reject_reason text,
    converted_request_id bigint,
    converted_request_no varchar(50),
    remark text,
    created_by bigint,
    updated_by bigint,
    created_at timestamp DEFAULT now(),
    updated_at timestamp DEFAULT now(),
    is_deleted smallint DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_design_order_draft_status ON public.design_order_draft (status, created_at);
CREATE INDEX IF NOT EXISTS idx_design_order_draft_mold ON public.design_order_draft (mold_code);
CREATE INDEX IF NOT EXISTS idx_design_order_draft_session ON public.design_order_draft (session_id);
CREATE INDEX IF NOT EXISTS idx_design_order_draft_converted_request ON public.design_order_draft (converted_request_id);

WITH legacy_requests AS (
    SELECT pr.*
    FROM purchase_request pr
    WHERE pr.source_system = 'design_upload'
      AND pr.approval_status = 'design_pending'
      AND pr.workflow_instance_id IS NULL
      AND COALESCE(pr.is_deleted, 0) = 0
      AND NOT EXISTS (
          SELECT 1
          FROM purchase_order po
          WHERE po.request_id = pr.id
            AND COALESCE(po.is_deleted, 0) = 0
      )
      AND NOT EXISTS (
          SELECT 1
          FROM purchase_request_split_group sg
          WHERE sg.request_id = pr.id
            AND COALESCE(sg.is_deleted, 0) = 0
      )
),
detail_payload AS (
    SELECT
        pr.id AS request_id,
        MAX(prd.mold_no) AS mold_code,
        COALESCE(
            jsonb_agg(
                jsonb_build_object(
                    'item_code_full', prd.material_no,
                    'item_name', prd.material_name,
                    'material_mark', prd.material_mark,
                    'spec_raw', prd.specification,
                    'qty', prd.quantity,
                    'unit', prd.unit,
                    'material_type', prd.material_type,
                    'brand', prd.brand,
                    'post_treatment', prd.post_treatment,
                    'milling_surface', prd.milling_surface,
                    'grinding', prd.grinding,
                    'chamfer_c', prd.chamfer_c,
                    'angle_degree', prd.angle_degree,
                    'deep_cooling', prd.deep_cooling,
                    'weight', prd.weight,
                    'length', prd.length,
                    'width', prd.width,
                    'height', prd.height,
                    'remark', prd.remark
                )
                ORDER BY prd.id
            ),
            '[]'::jsonb
        )::text AS parsed_payload_json
    FROM legacy_requests pr
    LEFT JOIN purchase_request_detail prd ON prd.request_id = pr.id
    GROUP BY pr.id
),
inserted AS (
    INSERT INTO design_order_draft (
        draft_no,
        legacy_request_id,
        legacy_request_no,
        mold_code,
        sheet_type,
        file_name,
        parsed_payload_json,
        tech_requirements_json,
        design_order_type,
        design_order_sub_type,
        urgency_level,
        expected_date,
        status,
        remark,
        created_by,
        updated_by,
        created_at,
        updated_at
    )
    SELECT
        'DODLEGACY' || pr.request_no AS draft_no,
        pr.id AS legacy_request_id,
        pr.request_no AS legacy_request_no,
        COALESCE(dp.mold_code, regexp_replace(pr.title, ' design upload purchase request$', '')) AS mold_code,
        COALESCE(NULLIF(split_part(pr.source_type, ':', 1), ''), 'unknown') AS sheet_type,
        pr.source_file_name AS file_name,
        dp.parsed_payload_json,
        COALESCE(pr.tech_requirements::text, NULL) AS tech_requirements_json,
        pr.design_order_type,
        pr.change_reason_sub_type AS design_order_sub_type,
        pr.urgency_level,
        pr.expected_date,
        'pending' AS status,
        'migrated_from_purchase_request=' || pr.request_no AS remark,
        pr.created_by,
        pr.updated_by,
        pr.created_at,
        now()
    FROM legacy_requests pr
    JOIN detail_payload dp ON dp.request_id = pr.id
    ON CONFLICT (draft_no) DO NOTHING
    RETURNING legacy_request_id
)
UPDATE purchase_request pr
SET
    status = 4,
    approval_status = 'migrated_to_draft',
    approval_comment = 'migrated to design_order_draft before design approval',
    current_stage_code = 'cancelled',
    stage_snapshot = NULL,
    is_deleted = 1,
    updated_at = now()
WHERE pr.id IN (SELECT legacy_request_id FROM inserted);

COMMIT;
