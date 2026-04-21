ALTER TABLE public.purchase_supplier_delivery_detail
    ADD COLUMN IF NOT EXISTS mold_no VARCHAR(50),
    ADD COLUMN IF NOT EXISTS part_no VARCHAR(50);

COMMENT ON COLUMN public.purchase_supplier_delivery_detail.mold_no IS 'mold no snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery_detail.part_no IS 'part no snapshot';

UPDATE public.purchase_supplier_delivery_detail AS delivery_detail
SET mold_no = source.mold_no,
    part_no = source.part_no
FROM (
    SELECT
        detail.id AS delivery_detail_id,
        order_detail.mold_no AS mold_no,
        part.part_no AS part_no
    FROM public.purchase_supplier_delivery_detail AS detail
    LEFT JOIN public.purchase_order_detail AS order_detail
        ON order_detail.id = detail.purchase_order_detail_id
    LEFT JOIN public.part AS part
        ON part.id = order_detail.part_id
) AS source
WHERE delivery_detail.id = source.delivery_detail_id
  AND (
      COALESCE(delivery_detail.mold_no, '') = ''
      OR COALESCE(delivery_detail.part_no, '') = ''
  );
