-- 2026-04-18
-- Supplier first workflow:
-- company creates purchase order -> supplier accepts -> supplier ships in batches -> company receives inbound.

WITH qingdao_dept AS (
    SELECT parent_id, ancestors
    FROM public.sys_dept
    WHERE dept_name = '青岛分公司'
      AND del_flag = '0'
    ORDER BY dept_id
    LIMIT 1
),
supplier_dept_parent AS (
    SELECT parent_id, ancestors FROM qingdao_dept
    UNION ALL
    SELECT 0::BIGINT AS parent_id, '0'::VARCHAR AS ancestors
    WHERE NOT EXISTS (SELECT 1 FROM qingdao_dept)
    LIMIT 1
),
supplier_dept_order AS (
    SELECT COALESCE(MAX(sys_dept.order_num), 0) + 1 AS order_num
    FROM public.sys_dept
    CROSS JOIN supplier_dept_parent
    WHERE sys_dept.parent_id = supplier_dept_parent.parent_id
      AND sys_dept.del_flag = '0'
)
INSERT INTO public.sys_dept (
    parent_id, ancestors, dept_name, order_num,
    leader, phone, email, status, del_flag,
    create_by, create_time, update_by, update_time
)
SELECT
    supplier_dept_parent.parent_id,
    supplier_dept_parent.ancestors,
    '物料供应商',
    supplier_dept_order.order_num,
    '', '', '', '0', '0',
    'admin', CURRENT_TIMESTAMP, '', NULL
FROM supplier_dept_parent
CROSS JOIN supplier_dept_order
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_dept
    WHERE dept_name = '物料供应商'
      AND parent_id = supplier_dept_parent.parent_id
      AND del_flag = '0'
);

ALTER TABLE public.sys_user
    ADD COLUMN IF NOT EXISTS partner_id BIGINT,
    ADD COLUMN IF NOT EXISTS partner_name VARCHAR(200);

COMMENT ON COLUMN public.sys_user.partner_id IS 'bound partner id for supplier portal';
COMMENT ON COLUMN public.sys_user.partner_name IS 'bound partner name for supplier portal';

ALTER TABLE public.purchase_order
    ADD COLUMN IF NOT EXISTS supplier_confirm_status SMALLINT DEFAULT 0,
    ADD COLUMN IF NOT EXISTS supplier_confirm_time TIMESTAMP,
    ADD COLUMN IF NOT EXISTS supplier_confirm_user_id BIGINT,
    ADD COLUMN IF NOT EXISTS supplier_confirm_user_name VARCHAR(100),
    ADD COLUMN IF NOT EXISTS supplier_confirm_remark VARCHAR(500);

COMMENT ON COLUMN public.purchase_order.supplier_confirm_status IS 'supplier confirm status: 0 pending, 1 accepted, 2 rejected';
COMMENT ON COLUMN public.purchase_order.supplier_confirm_time IS 'supplier confirm time';
COMMENT ON COLUMN public.purchase_order.supplier_confirm_user_id IS 'supplier confirm user id';
COMMENT ON COLUMN public.purchase_order.supplier_confirm_user_name IS 'supplier confirm user name';
COMMENT ON COLUMN public.purchase_order.supplier_confirm_remark IS 'supplier confirm remark';

ALTER TABLE public.purchase_order_detail
    ADD COLUMN IF NOT EXISTS supplier_progress_percent NUMERIC(5, 2) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS supplier_est_finish_time TIMESTAMP,
    ADD COLUMN IF NOT EXISTS latest_expected_date TIMESTAMP,
    ADD COLUMN IF NOT EXISTS delay_flag SMALLINT DEFAULT 0,
    ADD COLUMN IF NOT EXISTS delay_reason VARCHAR(500);

COMMENT ON COLUMN public.purchase_order_detail.supplier_progress_percent IS 'supplier progress percent';
COMMENT ON COLUMN public.purchase_order_detail.supplier_est_finish_time IS 'supplier estimated finish time';
COMMENT ON COLUMN public.purchase_order_detail.latest_expected_date IS 'latest expected arrival date';
COMMENT ON COLUMN public.purchase_order_detail.delay_flag IS 'delay flag';
COMMENT ON COLUMN public.purchase_order_detail.delay_reason IS 'delay reason';

ALTER TABLE public.material_inbound_detail
    ADD COLUMN IF NOT EXISTS supplier_delivery_id BIGINT,
    ADD COLUMN IF NOT EXISTS supplier_delivery_detail_id BIGINT;

COMMENT ON COLUMN public.material_inbound_detail.supplier_delivery_id IS 'supplier delivery id';
COMMENT ON COLUMN public.material_inbound_detail.supplier_delivery_detail_id IS 'supplier delivery detail id';

CREATE TABLE IF NOT EXISTS public.purchase_supplier_delivery (
    id BIGSERIAL PRIMARY KEY,
    delivery_no VARCHAR(50) NOT NULL UNIQUE,
    purchase_order_id BIGINT NOT NULL,
    purchase_order_no VARCHAR(50),
    partner_id BIGINT NOT NULL,
    partner_name VARCHAR(200),
    delivery_qty NUMERIC(10, 3) DEFAULT 0,
    received_qty NUMERIC(10, 3) DEFAULT 0,
    logistics_no VARCHAR(100),
    delivery_time TIMESTAMP,
    expected_arrival_time TIMESTAMP,
    status VARCHAR(30) DEFAULT 'shipping',
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0,
    created_by BIGINT,
    updated_by BIGINT
);

COMMENT ON TABLE public.purchase_supplier_delivery IS 'supplier delivery to company warehouse';
COMMENT ON COLUMN public.purchase_supplier_delivery.delivery_no IS 'supplier delivery no';
COMMENT ON COLUMN public.purchase_supplier_delivery.purchase_order_id IS 'purchase order id';
COMMENT ON COLUMN public.purchase_supplier_delivery.partner_id IS 'supplier partner id';
COMMENT ON COLUMN public.purchase_supplier_delivery.delivery_qty IS 'delivery quantity';
COMMENT ON COLUMN public.purchase_supplier_delivery.received_qty IS 'company received quantity';
COMMENT ON COLUMN public.purchase_supplier_delivery.logistics_no IS 'logistics no';
COMMENT ON COLUMN public.purchase_supplier_delivery.status IS 'shipping/partial_received/received/cancelled';

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_delivery_order_id
    ON public.purchase_supplier_delivery (purchase_order_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_delivery_partner_id
    ON public.purchase_supplier_delivery (partner_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_delivery_status
    ON public.purchase_supplier_delivery (status)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE TABLE IF NOT EXISTS public.purchase_supplier_delivery_detail (
    id BIGSERIAL PRIMARY KEY,
    delivery_id BIGINT NOT NULL,
    delivery_no VARCHAR(50),
    purchase_order_id BIGINT NOT NULL,
    purchase_order_no VARCHAR(50),
    purchase_order_detail_id BIGINT NOT NULL,
    material_id BIGINT,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    specification VARCHAR(200),
    unit VARCHAR(20),
    delivery_qty NUMERIC(10, 3) DEFAULT 0,
    received_qty NUMERIC(10, 3) DEFAULT 0,
    remark VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

COMMENT ON TABLE public.purchase_supplier_delivery_detail IS 'supplier delivery detail';
COMMENT ON COLUMN public.purchase_supplier_delivery_detail.delivery_id IS 'supplier delivery id';
COMMENT ON COLUMN public.purchase_supplier_delivery_detail.purchase_order_detail_id IS 'purchase order detail id';
COMMENT ON COLUMN public.purchase_supplier_delivery_detail.delivery_qty IS 'delivery quantity';
COMMENT ON COLUMN public.purchase_supplier_delivery_detail.received_qty IS 'company received quantity';

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_delivery_detail_delivery_id
    ON public.purchase_supplier_delivery_detail (delivery_id);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_delivery_detail_order_detail_id
    ON public.purchase_supplier_delivery_detail (purchase_order_detail_id);

CREATE INDEX IF NOT EXISTS idx_material_inbound_detail_supplier_delivery
    ON public.material_inbound_detail (supplier_delivery_id, supplier_delivery_detail_id);

WITH supplier_menu AS (
    INSERT INTO public.sys_menu (
        menu_name, parent_id, order_num, path, component, query, route_name,
        is_frame, is_cache, menu_type, visible, status, perms, icon,
        create_by, create_time, update_by, update_time, remark
    )
    SELECT
        '供应商端', 0, 8, 'supplier', NULL, '', '',
        1, 0, 'M', '0', '0', '', 'shopping',
        'admin', CURRENT_TIMESTAMP, '', NULL, '供应商端目录'
    WHERE NOT EXISTS (
        SELECT 1 FROM public.sys_menu WHERE path = 'supplier' AND parent_id = 0
    )
    RETURNING menu_id
),
supplier_root AS (
    SELECT menu_id FROM supplier_menu
    UNION ALL
    SELECT menu_id FROM public.sys_menu WHERE path = 'supplier' AND parent_id = 0
    LIMIT 1
),
supplier_pages(menu_name, order_num, path, component, route_name, perms, icon) AS (
    VALUES
        ('我的采购订单', 1, 'order', 'supplier/order/index', 'SupplierOrder', 'supplier:purchaseOrder:list', 'shopping-cart'),
        ('我的发货单', 2, 'delivery', 'supplier/delivery/index', 'SupplierDelivery', 'supplier:delivery:list', 'truck'),
        ('入库结果', 3, 'inbound', 'supplier/inbound/index', 'SupplierInbound', 'supplier:inbound:list', 'documentation')
),
inserted_supplier_pages AS (
    INSERT INTO public.sys_menu (
        menu_name, parent_id, order_num, path, component, query, route_name,
        is_frame, is_cache, menu_type, visible, status, perms, icon,
        create_by, create_time, update_by, update_time, remark
    )
    SELECT
        supplier_pages.menu_name, supplier_root.menu_id, supplier_pages.order_num,
        supplier_pages.path, supplier_pages.component, '', supplier_pages.route_name,
        1, 0, 'C', '0', '0', supplier_pages.perms, supplier_pages.icon,
        'admin', CURRENT_TIMESTAMP, '', NULL, supplier_pages.menu_name
    FROM supplier_pages
    CROSS JOIN supplier_root
    WHERE NOT EXISTS (
        SELECT 1 FROM public.sys_menu WHERE sys_menu.perms = supplier_pages.perms
    )
    RETURNING menu_id, perms
),
all_supplier_pages AS (
    SELECT menu_id, perms FROM inserted_supplier_pages
    UNION ALL
    SELECT menu_id, perms
    FROM public.sys_menu
    WHERE perms IN ('supplier:purchaseOrder:list', 'supplier:delivery:list', 'supplier:inbound:list')
),
supplier_buttons(parent_perm, menu_name, order_num, perms) AS (
    VALUES
        ('supplier:purchaseOrder:list', '订单查询', 1, 'supplier:purchaseOrder:query'),
        ('supplier:purchaseOrder:list', '确认接单', 2, 'supplier:purchaseOrder:accept'),
        ('supplier:purchaseOrder:list', '更新进度', 3, 'supplier:purchaseOrder:progress'),
        ('supplier:delivery:list', '发货查询', 1, 'supplier:delivery:query'),
        ('supplier:delivery:list', '新增发货', 2, 'supplier:delivery:add'),
        ('supplier:delivery:list', '修改发货', 3, 'supplier:delivery:edit'),
        ('supplier:inbound:list', '入库查询', 1, 'supplier:inbound:query')
)
INSERT INTO public.sys_menu (
    menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    supplier_buttons.menu_name, all_supplier_pages.menu_id, supplier_buttons.order_num,
    '#', '', '', '',
    1, 0, 'F', '0', '0', supplier_buttons.perms, '#',
    'admin', CURRENT_TIMESTAMP, '', NULL, ''
FROM supplier_buttons
JOIN all_supplier_pages ON all_supplier_pages.perms = supplier_buttons.parent_perm
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE sys_menu.perms = supplier_buttons.perms
);

WITH purchase_delivery_menu AS (
    INSERT INTO public.sys_menu (
        menu_name, parent_id, order_num, path, component, query, route_name,
        is_frame, is_cache, menu_type, visible, status, perms, icon,
        create_by, create_time, update_by, update_time, remark
    )
    SELECT
        '供应商发货单', 4000, 5, 'supplierDelivery', 'purchase/supplierDelivery/index', '', 'PurchaseSupplierDelivery',
        1, 0, 'C', '0', '0', 'purchase:supplierDelivery:list', 'truck',
        'admin', CURRENT_TIMESTAMP, '', NULL, '供应商发货单菜单'
    WHERE NOT EXISTS (
        SELECT 1 FROM public.sys_menu WHERE perms = 'purchase:supplierDelivery:list'
    )
    RETURNING menu_id
),
purchase_delivery_page AS (
    SELECT menu_id FROM purchase_delivery_menu
    UNION ALL
    SELECT menu_id FROM public.sys_menu WHERE perms = 'purchase:supplierDelivery:list'
    LIMIT 1
),
purchase_delivery_buttons(menu_name, order_num, perms) AS (
    VALUES
        ('发货单查询', 1, 'purchase:supplierDelivery:query'),
        ('生成入库单', 2, 'purchase:supplierDelivery:inbound'),
        ('发货单修改', 3, 'purchase:supplierDelivery:edit'),
        ('发货单删除', 4, 'purchase:supplierDelivery:remove')
)
INSERT INTO public.sys_menu (
    menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    purchase_delivery_buttons.menu_name, purchase_delivery_page.menu_id, purchase_delivery_buttons.order_num,
    '#', '', '', '',
    1, 0, 'F', '0', '0', purchase_delivery_buttons.perms, '#',
    'admin', CURRENT_TIMESTAMP, '', NULL, ''
FROM purchase_delivery_buttons
CROSS JOIN purchase_delivery_page
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE sys_menu.perms = purchase_delivery_buttons.perms
);

UPDATE public.sys_menu
SET route_name = 'PurchaseOrder'
WHERE perms = 'purchase:order:list'
  AND COALESCE(route_name, '') = '';

UPDATE public.sys_menu
SET route_name = 'PurchaseSupplierDelivery'
WHERE perms = 'purchase:supplierDelivery:list'
  AND COALESCE(route_name, '') = '';

UPDATE public.sys_menu
SET route_name = CASE perms
    WHEN 'supplier:purchaseOrder:list' THEN 'SupplierOrder'
    WHEN 'supplier:delivery:list' THEN 'SupplierDelivery'
    WHEN 'supplier:inbound:list' THEN 'SupplierInbound'
    ELSE route_name
END
WHERE perms IN ('supplier:purchaseOrder:list', 'supplier:delivery:list', 'supplier:inbound:list')
  AND COALESCE(route_name, '') = '';

WITH material_supplier_role AS (
    INSERT INTO public.sys_role (
        role_name, role_key, role_sort, data_scope,
        menu_check_strictly, dept_check_strictly,
        status, del_flag, create_by, create_time,
        update_by, update_time, remark
    )
    SELECT
        '物料供应商', 'material_supplier', 8, '2',
        1, 1,
        '0', '0', 'admin', CURRENT_TIMESTAMP,
        '', NULL, '物料供应商端角色，仅允许查看自己的采购订单、发货单和入库结果'
    WHERE NOT EXISTS (
        SELECT 1 FROM public.sys_role WHERE role_key = 'material_supplier'
    )
    RETURNING role_id
),
role_ref AS (
    SELECT role_id FROM material_supplier_role
    UNION ALL
    SELECT role_id FROM public.sys_role WHERE role_key = 'material_supplier'
    LIMIT 1
),
supplier_role_menus AS (
    SELECT menu_id
    FROM public.sys_menu
    WHERE (path = 'supplier' AND parent_id = 0)
       OR perms IN (
            'supplier:purchaseOrder:list',
            'supplier:purchaseOrder:query',
            'supplier:purchaseOrder:accept',
            'supplier:purchaseOrder:progress',
            'supplier:delivery:list',
            'supplier:delivery:query',
            'supplier:delivery:add',
            'supplier:delivery:edit',
            'supplier:inbound:list',
            'supplier:inbound:query'
       )
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT role_ref.role_id, supplier_role_menus.menu_id
FROM role_ref
CROSS JOIN supplier_role_menus
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_role_menu
    WHERE sys_role_menu.role_id = role_ref.role_id
      AND sys_role_menu.menu_id = supplier_role_menus.menu_id
);
