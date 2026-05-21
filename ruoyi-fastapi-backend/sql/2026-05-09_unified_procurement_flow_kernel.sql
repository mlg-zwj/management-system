BEGIN;

ALTER TABLE public.purchase_request
    ADD COLUMN IF NOT EXISTS current_stage_code varchar(32),
    ADD COLUMN IF NOT EXISTS stage_snapshot jsonb,
    ADD COLUMN IF NOT EXISTS abnormal_flag boolean DEFAULT false,
    ADD COLUMN IF NOT EXISTS abnormal_reason varchar(100),
    ADD COLUMN IF NOT EXISTS abnormal_note text;

ALTER TABLE public.purchase_request_split_group
    ADD COLUMN IF NOT EXISTS current_stage_code varchar(32),
    ADD COLUMN IF NOT EXISTS stage_snapshot jsonb,
    ADD COLUMN IF NOT EXISTS abnormal_flag boolean DEFAULT false,
    ADD COLUMN IF NOT EXISTS abnormal_reason varchar(100),
    ADD COLUMN IF NOT EXISTS abnormal_note text,
    ADD COLUMN IF NOT EXISTS frozen_flag boolean DEFAULT false;

UPDATE public.purchase_request SET current_stage_code = 'approval_confirm'
WHERE current_stage_code IS NULL
  AND status = 0;

UPDATE public.purchase_request SET current_stage_code = 'split_group'
WHERE current_stage_code IS NULL
  AND status = 1;

UPDATE public.purchase_request
SET stage_snapshot = jsonb_build_object(
        'currentStageCode', current_stage_code,
        'nodes', jsonb_build_array(
            jsonb_build_object('code', 'upload_import', 'label', '上传导入', 'completed', true, 'status', 'completed'),
            jsonb_build_object(
                'code', 'approval_confirm',
                'label', '审批确认',
                'completed', CASE WHEN current_stage_code <> 'approval_confirm' THEN true ELSE false END,
                'status', CASE WHEN current_stage_code = 'approval_confirm' THEN 'current' ELSE 'completed' END
            ),
            jsonb_build_object(
                'code', 'split_group',
                'label', '拆单分组',
                'completed', false,
                'status', CASE WHEN current_stage_code = 'split_group' THEN 'current' ELSE 'pending' END
            ),
            jsonb_build_object('code', 'supplier_decision', 'label', '供应商决策', 'completed', false, 'status', 'pending'),
            jsonb_build_object('code', 'place_order', 'label', '下单', 'completed', false, 'status', 'pending'),
            jsonb_build_object('code', 'follow_up', 'label', '跟单催货', 'completed', false, 'status', 'pending'),
            jsonb_build_object('code', 'shipping_logistics', 'label', '发货物流', 'completed', false, 'status', 'pending'),
            jsonb_build_object('code', 'receiving_inspection', 'label', '收货验收', 'completed', false, 'status', 'pending'),
            jsonb_build_object('code', 'finish_inbound', 'label', '完工入库', 'completed', false, 'status', 'pending')
        )
    )
WHERE stage_snapshot IS NULL
  AND current_stage_code IN ('approval_confirm', 'split_group');

UPDATE public.purchase_request_split_group
SET current_stage_code = CASE
    WHEN group_status = 'ordered' THEN 'follow_up'
    WHEN group_status = 'decision_confirmed' THEN 'place_order'
    ELSE 'supplier_decision'
END,
    frozen_flag = CASE WHEN group_status = 'ordered' THEN true ELSE false END,
    abnormal_flag = COALESCE(abnormal_flag, false)
WHERE current_stage_code IS NULL;

UPDATE public.purchase_request_split_group
SET stage_snapshot = jsonb_build_object(
        'currentStageCode', current_stage_code,
        'nodes', jsonb_build_array(
            jsonb_build_object('code', 'upload_import', 'label', '上传导入', 'completed', true, 'status', 'completed'),
            jsonb_build_object('code', 'approval_confirm', 'label', '审批确认', 'completed', true, 'status', 'completed'),
            jsonb_build_object('code', 'split_group', 'label', '拆单分组', 'completed', true, 'status', 'completed'),
            jsonb_build_object(
                'code', 'supplier_decision',
                'label', '供应商决策',
                'completed', CASE WHEN current_stage_code <> 'supplier_decision' THEN true ELSE false END,
                'status', CASE WHEN current_stage_code = 'supplier_decision' THEN 'current' ELSE 'completed' END
            ),
            jsonb_build_object(
                'code', 'place_order',
                'label', '下单',
                'completed', CASE WHEN current_stage_code IN ('follow_up', 'shipping_logistics', 'receiving_inspection', 'finish_inbound') THEN true ELSE false END,
                'status', CASE WHEN current_stage_code = 'place_order' THEN 'current' ELSE CASE WHEN current_stage_code IN ('follow_up', 'shipping_logistics', 'receiving_inspection', 'finish_inbound') THEN 'completed' ELSE 'pending' END END
            ),
            jsonb_build_object(
                'code', 'follow_up',
                'label', '跟单催货',
                'completed', CASE WHEN current_stage_code IN ('shipping_logistics', 'receiving_inspection', 'finish_inbound') THEN true ELSE false END,
                'status', CASE WHEN current_stage_code = 'follow_up' THEN 'current' ELSE CASE WHEN current_stage_code IN ('shipping_logistics', 'receiving_inspection', 'finish_inbound') THEN 'completed' ELSE 'pending' END END
            ),
            jsonb_build_object('code', 'shipping_logistics', 'label', '发货物流', 'completed', false, 'status', 'pending'),
            jsonb_build_object('code', 'receiving_inspection', 'label', '收货验收', 'completed', false, 'status', 'pending'),
            jsonb_build_object('code', 'finish_inbound', 'label', '完工入库', 'completed', false, 'status', 'pending')
        )
    )
WHERE stage_snapshot IS NULL
  AND current_stage_code IN ('supplier_decision', 'place_order', 'follow_up');

COMMIT;
