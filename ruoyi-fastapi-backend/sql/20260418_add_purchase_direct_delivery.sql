-- 2026-04-18
-- Second version scope:
-- material supplier ships directly to outsource processor,
-- processor confirms receipt, then company confirms receipt for settlement.

ALTER TABLE public.purchase_order
    ADD COLUMN IF NOT EXISTS receive_mode VARCHAR(30) DEFAULT 'company_warehouse',
    ADD COLUMN IF NOT EXISTS receive_party_type VARCHAR(30) DEFAULT 'company',
    ADD COLUMN IF NOT EXISTS receive_party_id BIGINT,
    ADD COLUMN IF NOT EXISTS receive_party_name VARCHAR(200);

COMMENT ON COLUMN public.purchase_order.receive_mode IS 'receive mode: company_warehouse/direct_to_outsource';
COMMENT ON COLUMN public.purchase_order.receive_party_type IS 'receive party type: company/outsourcer';
COMMENT ON COLUMN public.purchase_order.receive_party_id IS 'receive party id';
COMMENT ON COLUMN public.purchase_order.receive_party_name IS 'receive party name';

UPDATE public.purchase_order
SET receive_mode = COALESCE(receive_mode, 'company_warehouse'),
    receive_party_type = COALESCE(receive_party_type, 'company')
WHERE receive_mode IS NULL
   OR receive_party_type IS NULL;

CREATE TABLE IF NOT EXISTS public.purchase_direct_delivery (
    id BIGSERIAL PRIMARY KEY,
    delivery_no VARCHAR(50) NOT NULL UNIQUE,
    purchase_order_id BIGINT NOT NULL,
    purchase_order_no VARCHAR(50),
    purchase_order_detail_id BIGINT NOT NULL,
    material_supplier_id BIGINT,
    material_supplier_name VARCHAR(200),
    outsource_processor_id BIGINT NOT NULL,
    outsource_processor_name VARCHAR(200),
    mold_id BIGINT,
    mold_no VARCHAR(50),
    part_id BIGINT,
    part_name VARCHAR(100),
    material_id BIGINT,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    specification VARCHAR(200),
    unit VARCHAR(20),
    delivery_qty NUMERIC(10, 3) DEFAULT 0,
    processor_confirmed_qty NUMERIC(10, 3) DEFAULT 0,
    company_confirmed_qty NUMERIC(10, 3) DEFAULT 0,
    logistics_no VARCHAR(100),
    supplier_delivery_time TIMESTAMP,
    processor_confirm_time TIMESTAMP,
    company_confirm_time TIMESTAMP,
    settlement_basis_flag SMALLINT DEFAULT 0,
    exception_flag SMALLINT DEFAULT 0,
    exception_remark VARCHAR(500),
    status VARCHAR(30) DEFAULT 'shipping',
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0,
    created_by BIGINT,
    updated_by BIGINT
);

COMMENT ON TABLE public.purchase_direct_delivery IS 'purchase direct delivery to outsource processor';
COMMENT ON COLUMN public.purchase_direct_delivery.delivery_no IS 'direct delivery no';
COMMENT ON COLUMN public.purchase_direct_delivery.purchase_order_id IS 'purchase order id';
COMMENT ON COLUMN public.purchase_direct_delivery.purchase_order_detail_id IS 'purchase order detail id';
COMMENT ON COLUMN public.purchase_direct_delivery.material_supplier_id IS 'material supplier id';
COMMENT ON COLUMN public.purchase_direct_delivery.outsource_processor_id IS 'outsource processor id';
COMMENT ON COLUMN public.purchase_direct_delivery.delivery_qty IS 'delivered quantity';
COMMENT ON COLUMN public.purchase_direct_delivery.processor_confirmed_qty IS 'processor confirmed quantity';
COMMENT ON COLUMN public.purchase_direct_delivery.company_confirmed_qty IS 'company confirmed quantity';
COMMENT ON COLUMN public.purchase_direct_delivery.settlement_basis_flag IS 'company confirmation can be used for settlement';
COMMENT ON COLUMN public.purchase_direct_delivery.status IS 'shipping/processor_confirmed/company_confirmed/cancelled';

CREATE INDEX IF NOT EXISTS idx_purchase_direct_delivery_order_id
    ON public.purchase_direct_delivery (purchase_order_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_purchase_direct_delivery_detail_id
    ON public.purchase_direct_delivery (purchase_order_detail_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_purchase_direct_delivery_processor_id
    ON public.purchase_direct_delivery (outsource_processor_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_purchase_direct_delivery_status
    ON public.purchase_direct_delivery (status)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE TABLE IF NOT EXISTS public.purchase_direct_delivery_confirm (
    id BIGSERIAL PRIMARY KEY,
    direct_delivery_id BIGINT NOT NULL,
    confirm_type VARCHAR(30) NOT NULL,
    confirm_qty NUMERIC(10, 3) DEFAULT 0,
    confirm_user_id BIGINT,
    confirm_user VARCHAR(100),
    confirm_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    exception_flag SMALLINT DEFAULT 0,
    exception_remark VARCHAR(500),
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE public.purchase_direct_delivery_confirm IS 'purchase direct delivery confirmation log';
COMMENT ON COLUMN public.purchase_direct_delivery_confirm.direct_delivery_id IS 'direct delivery id';
COMMENT ON COLUMN public.purchase_direct_delivery_confirm.confirm_type IS 'processor_receive/company_receive';
COMMENT ON COLUMN public.purchase_direct_delivery_confirm.confirm_qty IS 'confirmed quantity';

CREATE INDEX IF NOT EXISTS idx_purchase_direct_delivery_confirm_delivery_id
    ON public.purchase_direct_delivery_confirm (direct_delivery_id);

WITH inserted_menu AS (
    INSERT INTO public.sys_menu (
        menu_name,
        parent_id,
        order_num,
        path,
        component,
        query,
        route_name,
        is_frame,
        is_cache,
        menu_type,
        visible,
        status,
        perms,
        icon,
        create_by,
        create_time,
        update_by,
        update_time,
        remark
    )
    SELECT
        '直送委外确认',
        4000,
        4,
        'directDelivery',
        'purchase/directDelivery/index',
        '',
        '',
        1,
        0,
        'C',
        '0',
        '0',
        'purchase:directDelivery:list',
        'shopping-cart',
        'admin',
        CURRENT_TIMESTAMP,
        '',
        NULL,
        '采购直送委外确认菜单'
    WHERE NOT EXISTS (
        SELECT 1
        FROM public.sys_menu
        WHERE perms = 'purchase:directDelivery:list'
    )
    RETURNING menu_id
),
direct_delivery_menu AS (
    SELECT menu_id FROM inserted_menu
    UNION ALL
    SELECT menu_id
    FROM public.sys_menu
    WHERE perms = 'purchase:directDelivery:list'
    LIMIT 1
),
button_seed(menu_name, order_num, perms) AS (
    VALUES
        ('直送查询', 1, 'purchase:directDelivery:query'),
        ('直送新增', 2, 'purchase:directDelivery:add'),
        ('直送修改', 3, 'purchase:directDelivery:edit'),
        ('直送删除', 4, 'purchase:directDelivery:remove')
)
INSERT INTO public.sys_menu (
    menu_name,
    parent_id,
    order_num,
    path,
    component,
    query,
    route_name,
    is_frame,
    is_cache,
    menu_type,
    visible,
    status,
    perms,
    icon,
    create_by,
    create_time,
    update_by,
    update_time,
    remark
)
SELECT
    button_seed.menu_name,
    direct_delivery_menu.menu_id,
    button_seed.order_num,
    '#',
    '',
    '',
    '',
    1,
    0,
    'F',
    '0',
    '0',
    button_seed.perms,
    '#',
    'admin',
    CURRENT_TIMESTAMP,
    '',
    NULL,
    ''
FROM button_seed
CROSS JOIN direct_delivery_menu
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_menu
    WHERE sys_menu.perms = button_seed.perms
);
