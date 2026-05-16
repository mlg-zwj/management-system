BEGIN;

CREATE TABLE IF NOT EXISTS public.procure_steel_long_fee_rule (
    id BIGSERIAL PRIMARY KEY,
    supplier_id BIGINT,
    supplier_code VARCHAR(50),
    supplier_name VARCHAR(200),
    material_mark VARCHAR(100) NOT NULL,
    length_start NUMERIC(10, 3) NOT NULL,
    length_end NUMERIC(10, 3) NOT NULL,
    fee_price NUMERIC(18, 4) NOT NULL,
    unit VARCHAR(20) DEFAULT 'piece',
    effective_status VARCHAR(20) DEFAULT 'active',
    approval_status VARCHAR(20) DEFAULT 'approved',
    effective_date TIMESTAMP WITHOUT TIME ZONE,
    expire_date TIMESTAMP WITHOUT TIME ZONE,
    remark TEXT,
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_procure_steel_long_fee_rule_supplier_mark
    ON public.procure_steel_long_fee_rule (supplier_id, material_mark, effective_status, approval_status);

CREATE INDEX IF NOT EXISTS idx_procure_steel_long_fee_rule_range
    ON public.procure_steel_long_fee_rule (material_mark, length_start, length_end);

ALTER TABLE public.purchase_request_split_group_detail
    ADD COLUMN IF NOT EXISTS steel_base_unit_price NUMERIC(18, 4),
    ADD COLUMN IF NOT EXISTS steel_long_fee_rule_id BIGINT,
    ADD COLUMN IF NOT EXISTS steel_long_fee_price NUMERIC(18, 4);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, "query", route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '长条费规则',
    parent_menu.menu_id,
    5,
    'steelLongFee',
    'master/price/steelLongFee/index',
    '',
    'MasterSteelLongFee',
    1,
    0,
    'C',
    '0',
    '0',
    'master:steelLongFee:list',
    'histogram',
    'steel_long_fee',
    now(),
    'steel_long_fee',
    now(),
    '钢料长条费规则'
FROM (
    SELECT menu_id
    FROM public.sys_menu
    WHERE path = 'master' AND parent_id = 0
    LIMIT 1
) AS parent_menu
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_menu existing
    WHERE existing.component = 'master/price/steelLongFee/index'
);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, "query", route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    planned.menu_name,
    parent_menu.menu_id,
    planned.order_num,
    '#',
    '',
    '',
    '',
    1,
    0,
    'F',
    '0',
    '0',
    planned.perms,
    '#',
    'steel_long_fee',
    now(),
    'steel_long_fee',
    now(),
    planned.menu_name
FROM (
    VALUES
        ('长条费规则查询', 1, 'master:steelLongFee:list'),
        ('长条费规则新增', 2, 'master:steelLongFee:add'),
        ('长条费规则修改', 3, 'master:steelLongFee:edit'),
        ('长条费规则删除', 4, 'master:steelLongFee:remove')
) AS planned(menu_name, order_num, perms)
JOIN public.sys_menu parent_menu
  ON parent_menu.component = 'master/price/steelLongFee/index'
WHERE NOT EXISTS (
    SELECT 1
    FROM public.sys_menu existing
    WHERE existing.parent_id = parent_menu.menu_id
      AND existing.perms = planned.perms
);

COMMIT;
