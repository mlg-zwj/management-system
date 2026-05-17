BEGIN;

INSERT INTO public.receive_site (
    site_code,
    site_name,
    site_type,
    address,
    status,
    is_deleted
)
VALUES
    ('FACTORY-DEFAULT', '本厂默认仓', 'factory', '本厂默认收货地址', 'active', 0),
    ('OUTSOURCE-DEFAULT', '委外默认点', 'outsource', '委外默认收货地址', 'active', 0)
ON CONFLICT DO NOTHING;

WITH factory_site AS (
    SELECT id, site_name, site_type, address
    FROM public.receive_site
    WHERE site_code = 'FACTORY-DEFAULT'
      AND is_deleted = 0
    LIMIT 1
)
UPDATE public.purchase_request_split_group AS g
SET receive_site_id = factory_site.id,
    receive_site_name = COALESCE(g.receive_site_name, factory_site.site_name),
    receive_site_type = COALESCE(g.receive_site_type, factory_site.site_type),
    receive_address_snapshot = COALESCE(g.receive_address_snapshot, factory_site.address)
FROM factory_site
WHERE g.receive_site_id IS NULL
  AND COALESCE(g.receive_mode, 'company_warehouse') = 'company_warehouse';

WITH outsource_site AS (
    SELECT id, site_name, site_type, address
    FROM public.receive_site
    WHERE site_code = 'OUTSOURCE-DEFAULT'
      AND is_deleted = 0
    LIMIT 1
)
UPDATE public.purchase_request_split_group AS g
SET receive_site_id = outsource_site.id,
    receive_site_name = COALESCE(g.receive_site_name, outsource_site.site_name),
    receive_site_type = COALESCE(g.receive_site_type, outsource_site.site_type),
    receive_address_snapshot = COALESCE(g.receive_address_snapshot, outsource_site.address)
FROM outsource_site
WHERE g.receive_site_id IS NULL
  AND COALESCE(g.receive_mode, '') = 'direct_to_outsource';

INSERT INTO public.supplier_receive_site_priority (
    supplier_id,
    receive_site_id,
    priority_level,
    priority_type,
    remark,
    is_deleted
)
SELECT
    p.id AS supplier_id,
    rs.id AS receive_site_id,
    9 AS priority_level,
    'normal' AS priority_type,
    'seeded default priority' AS remark,
    0 AS is_deleted
FROM public.partner p
CROSS JOIN public.receive_site rs
WHERE p.partner_type = 2
  AND p.status = 'active'
  AND p.is_deleted = 0
  AND rs.site_code IN ('FACTORY-DEFAULT', 'OUTSOURCE-DEFAULT')
  AND NOT EXISTS (
      SELECT 1
      FROM public.supplier_receive_site_priority sp
      WHERE sp.supplier_id = p.id
        AND sp.receive_site_id = rs.id
        AND sp.is_deleted = 0
  );

COMMIT;
