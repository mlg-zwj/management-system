-- 2026-04-16
-- 目的：
-- 1) 为 material_inbound_detail 增加订单来源字段 order_id/order_no
-- 2) 回填历史数据，保证入库明细可追溯到来源采购订单
-- 3) 同步整理 material_inbound 单头 order_id/order_no：
--    - 仅单一来源订单时保留
--    - 多来源订单时置空

ALTER TABLE public.material_inbound_detail
    ADD COLUMN IF NOT EXISTS order_id BIGINT;

COMMENT ON COLUMN public.material_inbound_detail.order_id IS '采购订单ID';

ALTER TABLE public.material_inbound_detail
    ADD COLUMN IF NOT EXISTS order_no VARCHAR(50);

COMMENT ON COLUMN public.material_inbound_detail.order_no IS '采购订单号';

CREATE INDEX IF NOT EXISTS idx_material_inbound_detail_order_detail_id
    ON public.material_inbound_detail (order_detail_id);

CREATE INDEX IF NOT EXISTS idx_material_inbound_detail_order_id
    ON public.material_inbound_detail (order_id);

-- 回填入库明细来源订单字段（按 order_detail_id -> purchase_order_detail -> purchase_order）
UPDATE public.material_inbound_detail mid
SET order_id = pod.order_id,
    order_no = COALESCE(pod.order_no, po.order_no)
FROM public.purchase_order_detail pod
LEFT JOIN public.purchase_order po ON po.id = pod.order_id
WHERE mid.order_detail_id = pod.id
  AND (
    mid.order_id IS DISTINCT FROM pod.order_id
    OR mid.order_no IS DISTINCT FROM COALESCE(pod.order_no, po.order_no)
  );

-- 单头订单字段：仅单一来源订单时写回
WITH inbound_single_order AS (
    SELECT
        d.inbound_id,
        MAX(d.order_id) AS order_id,
        MAX(d.order_no) AS order_no
    FROM public.material_inbound_detail d
    WHERE d.order_id IS NOT NULL
    GROUP BY d.inbound_id
    HAVING COUNT(DISTINCT d.order_id) = 1
)
UPDATE public.material_inbound mi
SET order_id = s.order_id,
    order_no = s.order_no
FROM inbound_single_order s
WHERE mi.id = s.inbound_id
  AND (
    mi.order_id IS DISTINCT FROM s.order_id
    OR mi.order_no IS DISTINCT FROM s.order_no
  );

-- 单头订单字段：多来源订单时清空（采购入库场景）
UPDATE public.material_inbound mi
SET order_id = NULL,
    order_no = NULL
WHERE mi.inbound_type = 1
  AND EXISTS (
      SELECT 1
      FROM public.material_inbound_detail d
      WHERE d.inbound_id = mi.id
      GROUP BY d.inbound_id
      HAVING COUNT(DISTINCT d.order_id) > 1
  );

-- 口径修正：库存批次、库存数量、采购到货回写只认“已入库(status=1)”的入库单。
-- 历史采购申请明细如果缺供应商，则优先从物料主数据默认供应商回填，保证拆单可按供应商分组。
UPDATE public.purchase_request_detail prd
SET supplier_id = m.supplier_id,
    supplier_name = COALESCE(prd.supplier_name, m.supplier_name),
    updated_at = CURRENT_TIMESTAMP
FROM public.material m
WHERE prd.material_id = m.id
  AND prd.supplier_id IS NULL
  AND m.supplier_id IS NOT NULL;

-- 清理旧版本在待入库/已取消申请阶段提前生成的批次。
DELETE FROM public.material_batch mb
USING public.material_inbound mi
WHERE mb.inbound_id = mi.id
  AND (
    COALESCE(mi.status, 0) <> 1
    OR COALESCE(mi.is_deleted, 0) = 1
  );

-- 重算物料主数据库存。
WITH batch_stock AS (
    SELECT
        material_id,
        COALESCE(SUM(remaining_quantity), 0) AS stock_quantity
    FROM public.material_batch
    WHERE COALESCE(status, 'available') <> 'depleted'
    GROUP BY material_id
)
UPDATE public.material m
SET stock_quantity = COALESCE(s.stock_quantity, 0),
    updated_at = CURRENT_TIMESTAMP
FROM batch_stock s
WHERE m.id = s.material_id
  AND m.stock_quantity IS DISTINCT FROM COALESCE(s.stock_quantity, 0);

UPDATE public.material m
SET stock_quantity = 0,
    updated_at = CURRENT_TIMESTAMP
WHERE COALESCE(m.is_deleted, 0) = 0
  AND m.stock_quantity IS DISTINCT FROM 0
  AND NOT EXISTS (
      SELECT 1
      FROM public.material_batch mb
      WHERE mb.material_id = m.id
        AND COALESCE(mb.status, 'available') <> 'depleted'
  );

-- 重算采购订单明细到货量：只统计已确认入库单。
WITH confirmed_inbound AS (
    SELECT
        d.order_detail_id,
        COALESCE(SUM(d.inbound_quantity), 0) AS inbound_quantity
    FROM public.material_inbound_detail d
    JOIN public.material_inbound mi ON mi.id = d.inbound_id
    WHERE d.order_detail_id IS NOT NULL
      AND COALESCE(mi.status, 0) = 1
      AND COALESCE(mi.is_deleted, 0) = 0
    GROUP BY d.order_detail_id
)
UPDATE public.purchase_order_detail pod
SET inbound_quantity = COALESCE(c.inbound_quantity, 0),
    status = CASE
        WHEN COALESCE(c.inbound_quantity, 0) <= 0 THEN 0
        WHEN COALESCE(c.inbound_quantity, 0) < COALESCE(pod.quantity, 0) THEN 1
        ELSE 2
    END,
    updated_at = CURRENT_TIMESTAMP
FROM confirmed_inbound c
WHERE pod.id = c.order_detail_id
  AND (
    pod.inbound_quantity IS DISTINCT FROM COALESCE(c.inbound_quantity, 0)
    OR pod.status IS DISTINCT FROM CASE
        WHEN COALESCE(c.inbound_quantity, 0) <= 0 THEN 0
        WHEN COALESCE(c.inbound_quantity, 0) < COALESCE(pod.quantity, 0) THEN 1
        ELSE 2
    END
  );

UPDATE public.purchase_order_detail pod
SET inbound_quantity = 0,
    status = 0,
    updated_at = CURRENT_TIMESTAMP
WHERE EXISTS (
      SELECT 1
      FROM public.material_inbound_detail d
      WHERE d.order_detail_id = pod.id
  )
  AND NOT EXISTS (
      SELECT 1
      FROM public.material_inbound_detail d
      JOIN public.material_inbound mi ON mi.id = d.inbound_id
      WHERE d.order_detail_id = pod.id
        AND COALESCE(mi.status, 0) = 1
        AND COALESCE(mi.is_deleted, 0) = 0
  )
  AND (
    pod.inbound_quantity IS DISTINCT FROM 0
    OR pod.status IS DISTINCT FROM 0
  );

-- 重算采购订单单头状态。
WITH affected_orders AS (
    SELECT DISTINCT pod.order_id
    FROM public.purchase_order_detail pod
    WHERE EXISTS (
        SELECT 1
        FROM public.material_inbound_detail d
        WHERE d.order_detail_id = pod.id
    )
),
order_detail_status AS (
    SELECT
        pod.order_id,
        BOOL_AND(COALESCE(pod.status, 0) = 0) AS all_pending,
        BOOL_AND(COALESCE(pod.status, 0) = 2) AS all_finished
    FROM public.purchase_order_detail pod
    JOIN affected_orders ao ON ao.order_id = pod.order_id
    GROUP BY pod.order_id
)
UPDATE public.purchase_order po
SET status = CASE
        WHEN s.all_pending THEN 1
        WHEN s.all_finished THEN 3
        ELSE 2
    END,
    updated_at = CURRENT_TIMESTAMP
FROM order_detail_status s
WHERE po.id = s.order_id
  AND COALESCE(po.status, 0) <> 4
  AND po.status IS DISTINCT FROM CASE
        WHEN s.all_pending THEN 1
        WHEN s.all_finished THEN 3
        ELSE 2
    END;

-- 重算采购申请明细入库量与状态。
WITH request_detail_tracking AS (
    SELECT
        prd.id AS request_detail_id,
        COALESCE(SUM(pod.quantity), 0) AS ordered_quantity,
        COALESCE(SUM(pod.inbound_quantity), 0) AS inbound_quantity
    FROM public.purchase_request_detail prd
    LEFT JOIN public.purchase_order_detail pod ON pod.request_detail_id = prd.id
    WHERE EXISTS (
        SELECT 1
        FROM public.purchase_order_detail pod2
        WHERE pod2.request_detail_id = prd.id
          AND EXISTS (
              SELECT 1
              FROM public.material_inbound_detail d
              WHERE d.order_detail_id = pod2.id
          )
    )
    GROUP BY prd.id
)
UPDATE public.purchase_request_detail prd
SET ordered_quantity = COALESCE(t.ordered_quantity, 0),
    inbound_quantity = COALESCE(t.inbound_quantity, 0),
    status = CASE
        WHEN COALESCE(prd.quantity, 0) > 0 AND COALESCE(t.inbound_quantity, 0) >= COALESCE(prd.quantity, 0) THEN 4
        WHEN COALESCE(t.inbound_quantity, 0) > 0 THEN 3
        WHEN COALESCE(prd.quantity, 0) > 0 AND COALESCE(t.ordered_quantity, 0) >= COALESCE(prd.quantity, 0) THEN 2
        WHEN COALESCE(t.ordered_quantity, 0) > 0 THEN 1
        ELSE 0
    END,
    updated_at = CURRENT_TIMESTAMP
FROM request_detail_tracking t
WHERE prd.id = t.request_detail_id;

-- 重算采购申请单头状态。
WITH affected_requests AS (
    SELECT DISTINCT prd.request_id
    FROM public.purchase_request_detail prd
    JOIN public.purchase_order_detail pod ON pod.request_detail_id = prd.id
    WHERE EXISTS (
        SELECT 1
        FROM public.material_inbound_detail d
        WHERE d.order_detail_id = pod.id
    )
),
request_detail_status AS (
    SELECT
        prd.request_id,
        BOOL_AND(COALESCE(prd.status, 0) >= 4) AS all_finished,
        BOOL_OR(COALESCE(prd.status, 0) > 0) AS any_started
    FROM public.purchase_request_detail prd
    JOIN affected_requests ar ON ar.request_id = prd.request_id
    GROUP BY prd.request_id
)
UPDATE public.purchase_request pr
SET status = CASE
        WHEN s.all_finished THEN 3
        WHEN s.any_started THEN 2
        ELSE 1
    END,
    updated_at = CURRENT_TIMESTAMP
FROM request_detail_status s
WHERE pr.id = s.request_id
  AND COALESCE(pr.status, 0) NOT IN (0, 4)
  AND pr.status IS DISTINCT FROM CASE
        WHEN s.all_finished THEN 3
        WHEN s.any_started THEN 2
        ELSE 1
    END;
