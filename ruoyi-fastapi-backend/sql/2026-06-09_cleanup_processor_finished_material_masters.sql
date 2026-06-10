WITH target_details AS (
    SELECT
        mid.id AS inbound_detail_id,
        mid.material_id,
        mid.board_part_code,
        mid.board_part_name
    FROM public.material_inbound_detail AS mid
    JOIN public.material_inbound AS mi
      ON mi.id = mid.inbound_id
    JOIN public.material AS material
      ON material.id = mid.material_id
    WHERE mi.inbound_type = 3
      AND mi.processor_inbound_target IN ('finished', 'semi_finished')
      AND COALESCE(material.stock_quantity, 0) = 0
      AND COALESCE(material.is_deleted, 0) = 0
      AND NOT EXISTS (
          SELECT 1
          FROM public.material_batch AS batch
          WHERE batch.material_id = material.id
      )
      AND NOT EXISTS (
          SELECT 1
          FROM public.bom AS bom
          WHERE bom.material_id = material.id
            AND COALESCE(bom.is_deleted, 0) = 0
      )
      AND NOT EXISTS (
          SELECT 1
          FROM public.material_requirement AS requirement
          WHERE requirement.material_id = material.id
            AND COALESCE(requirement.is_deleted, 0) = 0
      )
      AND NOT EXISTS (
          SELECT 1
          FROM public.purchase_request_detail AS request_detail
          WHERE request_detail.material_id = material.id
      )
      AND NOT EXISTS (
          SELECT 1
          FROM public.purchase_order_detail AS order_detail
          WHERE order_detail.material_id = material.id
      )
),
updated_details AS (
    UPDATE public.material_inbound_detail AS mid
    SET
        material_id = NULL,
        material_no = COALESCE(NULLIF(target_details.board_part_code, ''), mid.material_no),
        updated_at = NOW()
    FROM target_details
    WHERE mid.id = target_details.inbound_detail_id
    RETURNING target_details.material_id
)
UPDATE public.material AS material
SET
    is_deleted = 1,
    updated_at = NOW(),
    remark = CONCAT_WS(
        E'\n',
        NULLIF(material.remark, ''),
        '系统清理：加工商成品/半成品入库应进入零件库存，不进入物料库存。'
    )
WHERE material.id IN (SELECT material_id FROM updated_details);
