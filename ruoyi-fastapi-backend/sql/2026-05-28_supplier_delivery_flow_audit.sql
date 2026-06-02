-- Supplier delivery flow audit.
-- This script is read-only. Run it before fixing historical data so mixed
-- factory/outsource flow issues are visible and reviewable.

-- 1. Supplier delivery orders that are explicitly marked as outsource delivery.
SELECT
    psd.id AS delivery_id,
    psd.delivery_no,
    psdd.id AS delivery_detail_id,
    psdd.purchase_order_id,
    psdd.purchase_order_no,
    psdd.purchase_order_detail_id,
    psd.receive_mode AS delivery_receive_mode,
    psdd.receive_mode AS detail_receive_mode,
    psdd.source_direct_delivery_id,
    psdd.material_no,
    psdd.material_name,
    psdd.delivery_qty
FROM public.purchase_supplier_delivery psd
JOIN public.purchase_supplier_delivery_detail psdd ON psdd.delivery_id = psd.id
WHERE COALESCE(psd.is_deleted, 0) != 1
  AND COALESCE(psd.status, '') != 'cancelled'
  AND COALESCE(psdd.receive_mode, psd.receive_mode, 'company_warehouse') = 'direct_to_outsource'
ORDER BY psd.id, psdd.id;

-- 2. Outsource supplier delivery details that have been consumed by normal factory inbound.
SELECT
    psd.id AS delivery_id,
    psd.delivery_no,
    psdd.id AS delivery_detail_id,
    psdd.source_direct_delivery_id,
    psdd.purchase_order_id,
    psdd.purchase_order_no,
    psdd.purchase_order_detail_id,
    psdd.material_no,
    psdd.material_name,
    psdd.delivery_qty AS supplier_delivery_qty,
    COALESCE(SUM(mid.inbound_quantity), 0) AS factory_inbound_qty
FROM public.purchase_supplier_delivery_detail psdd
JOIN public.purchase_supplier_delivery psd ON psd.id = psdd.delivery_id
JOIN public.material_inbound_detail mid ON mid.supplier_delivery_detail_id = psdd.id
JOIN public.material_inbound mi ON mi.id = mid.inbound_id
WHERE COALESCE(psd.is_deleted, 0) != 1
  AND COALESCE(psd.status, '') != 'cancelled'
  AND COALESCE(mi.is_deleted, 0) != 1
  AND COALESCE(mi.status, 0) != 2
  AND (
      COALESCE(psdd.receive_mode, psd.receive_mode, 'company_warehouse') = 'direct_to_outsource'
      OR psdd.source_direct_delivery_id IS NOT NULL
  )
GROUP BY
    psd.id,
    psd.delivery_no,
    psdd.id,
    psdd.source_direct_delivery_id,
    psdd.purchase_order_id,
    psdd.purchase_order_no,
    psdd.purchase_order_detail_id,
    psdd.material_no,
    psdd.material_name,
    psdd.delivery_qty
HAVING COALESCE(SUM(mid.inbound_quantity), 0) > 0
ORDER BY psd.id, psdd.id;

-- 3. Direct delivery records whose purchase order detail has already been consumed by factory inbound.
-- This is a broad historical risk check. The detail-level check above is the stricter source-of-truth
-- check once supplier_delivery_detail_id is populated.
SELECT
    pdd.id AS direct_delivery_id,
    pdd.delivery_no,
    pdd.purchase_order_id,
    pdd.purchase_order_no,
    pdd.purchase_order_detail_id,
    pdd.material_no,
    pdd.material_name,
    pdd.delivery_qty AS direct_delivery_qty,
    COALESCE(SUM(mid.inbound_quantity), 0) AS factory_inbound_qty
FROM public.purchase_direct_delivery pdd
LEFT JOIN public.material_inbound_detail mid ON mid.order_detail_id = pdd.purchase_order_detail_id
LEFT JOIN public.material_inbound mi
    ON mi.id = mid.inbound_id
    AND COALESCE(mi.is_deleted, 0) != 1
    AND COALESCE(mi.status, 0) != 2
WHERE COALESCE(pdd.is_deleted, 0) != 1
  AND COALESCE(pdd.status, '') != 'cancelled'
GROUP BY
    pdd.id,
    pdd.delivery_no,
    pdd.purchase_order_id,
    pdd.purchase_order_no,
    pdd.purchase_order_detail_id,
    pdd.material_no,
    pdd.material_name,
    pdd.delivery_qty
HAVING COALESCE(SUM(mid.inbound_quantity), 0) > 0
ORDER BY pdd.id;

-- 4. Purchase order detail execution split by factory and outsource quantities.
WITH supplier_delivery AS (
    SELECT
        psdd.purchase_order_detail_id,
        SUM(COALESCE(psdd.delivery_qty, 0) - COALESCE(psdd.return_qty, 0)) AS factory_delivery_qty,
        SUM(COALESCE(psdd.arrival_confirmed_qty, 0)) AS factory_arrival_qty
    FROM public.purchase_supplier_delivery_detail psdd
    JOIN public.purchase_supplier_delivery psd ON psd.id = psdd.delivery_id
    WHERE COALESCE(psd.is_deleted, 0) != 1
      AND COALESCE(psd.status, '') != 'cancelled'
      AND COALESCE(psdd.receive_mode, psd.receive_mode, 'company_warehouse') = 'company_warehouse'
      AND psdd.source_direct_delivery_id IS NULL
    GROUP BY psdd.purchase_order_detail_id
),
outsource_delivery AS (
    SELECT
        psdd.purchase_order_detail_id,
        SUM(COALESCE(psdd.delivery_qty, 0) - COALESCE(psdd.return_qty, 0)) AS outsource_delivery_qty
    FROM public.purchase_supplier_delivery_detail psdd
    JOIN public.purchase_supplier_delivery psd ON psd.id = psdd.delivery_id
    WHERE COALESCE(psd.is_deleted, 0) != 1
      AND COALESCE(psd.status, '') != 'cancelled'
      AND COALESCE(psdd.receive_mode, psd.receive_mode, 'company_warehouse') = 'direct_to_outsource'
      AND psdd.source_direct_delivery_id IS NOT NULL
    GROUP BY psdd.purchase_order_detail_id
),
outsource_confirm AS (
    SELECT
        pdd.purchase_order_detail_id,
        SUM(COALESCE(pdd.processor_confirmed_qty, 0)) AS outsource_processor_qty,
        SUM(COALESCE(pdd.company_confirmed_qty, 0)) AS outsource_company_qty
    FROM public.purchase_direct_delivery pdd
    WHERE COALESCE(pdd.is_deleted, 0) != 1
      AND COALESCE(pdd.status, '') != 'cancelled'
    GROUP BY pdd.purchase_order_detail_id
),
factory_inbound AS (
    SELECT
        mid.order_detail_id AS purchase_order_detail_id,
        SUM(COALESCE(mid.inbound_quantity, 0)) AS factory_inbound_qty
    FROM public.material_inbound_detail mid
    JOIN public.material_inbound mi ON mi.id = mid.inbound_id
    WHERE COALESCE(mi.is_deleted, 0) != 1
      AND COALESCE(mi.status, 0) = 1
    GROUP BY mid.order_detail_id
)
SELECT
    pod.id AS purchase_order_detail_id,
    pod.order_id,
    pod.order_no,
    pod.material_no,
    pod.material_name,
    pod.quantity AS order_qty,
    COALESCE(sd.factory_delivery_qty, 0) AS factory_delivery_qty,
    COALESCE(sd.factory_arrival_qty, 0) AS factory_arrival_qty,
    COALESCE(fi.factory_inbound_qty, 0) AS factory_inbound_qty,
    COALESCE(od.outsource_delivery_qty, 0) AS outsource_delivery_qty,
    COALESCE(oc.outsource_processor_qty, 0) AS outsource_processor_qty,
    COALESCE(oc.outsource_company_qty, 0) AS outsource_company_qty,
    CASE
        WHEN COALESCE(sd.factory_delivery_qty, 0) + COALESCE(od.outsource_delivery_qty, 0) > COALESCE(pod.quantity, 0)
            THEN 'delivery quantity exceeds order quantity'
        WHEN COALESCE(fi.factory_inbound_qty, 0) > COALESCE(sd.factory_delivery_qty, 0)
            THEN 'factory inbound exceeds factory delivery'
        WHEN COALESCE(oc.outsource_company_qty, 0) > COALESCE(od.outsource_delivery_qty, 0)
            THEN 'outsource company confirmation exceeds outsource delivery'
        ELSE ''
    END AS issue
FROM public.purchase_order_detail pod
LEFT JOIN supplier_delivery sd ON sd.purchase_order_detail_id = pod.id
LEFT JOIN outsource_delivery od ON od.purchase_order_detail_id = pod.id
LEFT JOIN outsource_confirm oc ON oc.purchase_order_detail_id = pod.id
LEFT JOIN factory_inbound fi ON fi.purchase_order_detail_id = pod.id
WHERE
    COALESCE(sd.factory_delivery_qty, 0) > 0
    OR COALESCE(sd.factory_arrival_qty, 0) > 0
    OR COALESCE(fi.factory_inbound_qty, 0) > 0
    OR COALESCE(od.outsource_delivery_qty, 0) > 0
    OR COALESCE(oc.outsource_processor_qty, 0) > 0
    OR COALESCE(oc.outsource_company_qty, 0) > 0
ORDER BY pod.order_no, pod.id;
