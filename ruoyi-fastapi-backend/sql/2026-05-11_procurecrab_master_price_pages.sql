BEGIN;

ALTER TABLE public.partner
    ADD COLUMN IF NOT EXISTS category_name VARCHAR(100),
    ADD COLUMN IF NOT EXISTS region_name VARCHAR(100),
    ADD COLUMN IF NOT EXISTS priority BIGINT DEFAULT 100;

ALTER TABLE IF EXISTS public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS supplier_code VARCHAR(50),
    ALTER COLUMN supplier_id DROP NOT NULL;

CREATE TABLE IF NOT EXISTS public.procure_steel_price (
    id BIGSERIAL PRIMARY KEY,
    material_mark VARCHAR(100) NOT NULL,
    material_name VARCHAR(200),
    specification VARCHAR(200),
    unit_price NUMERIC(18, 4) NOT NULL,
    unit VARCHAR(20) DEFAULT 'kg',
    supplier_id BIGINT,
    supplier_code VARCHAR(50),
    supplier_name VARCHAR(200),
    effective_status VARCHAR(20) DEFAULT 'active',
    approval_status VARCHAR(20) DEFAULT 'approved',
    effective_date TIMESTAMP WITHOUT TIME ZONE,
    expire_date TIMESTAMP WITHOUT TIME ZONE,
    remark TEXT,
    source_type VARCHAR(50),
    source_ref VARCHAR(100),
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_procure_steel_price_material
    ON public.procure_steel_price (material_mark, effective_status, approval_status);

CREATE INDEX IF NOT EXISTS idx_procure_steel_price_supplier
    ON public.procure_steel_price (supplier_id);

CREATE TABLE IF NOT EXISTS public.procure_hardware_price (
    id BIGSERIAL PRIMARY KEY,
    material_no VARCHAR(100),
    material_name VARCHAR(200) NOT NULL,
    specification VARCHAR(200),
    brand VARCHAR(100),
    unit_price NUMERIC(18, 4) NOT NULL,
    unit VARCHAR(20) DEFAULT 'pcs',
    currency VARCHAR(16) DEFAULT 'CNY',
    tax_rate NUMERIC(8, 2) DEFAULT 13.00,
    tax_included SMALLINT DEFAULT 1,
    supplier_id BIGINT,
    supplier_code VARCHAR(50),
    supplier_name VARCHAR(200),
    effective_status VARCHAR(20) DEFAULT 'active',
    approval_status VARCHAR(20) DEFAULT 'approved',
    effective_date TIMESTAMP WITHOUT TIME ZONE,
    expire_date TIMESTAMP WITHOUT TIME ZONE,
    remark TEXT,
    source_type VARCHAR(50),
    source_ref VARCHAR(100),
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_procure_hardware_price_material
    ON public.procure_hardware_price (material_no, material_name, effective_status, approval_status);

CREATE INDEX IF NOT EXISTS idx_procure_hardware_price_supplier
    ON public.procure_hardware_price (supplier_id);

CREATE UNIQUE INDEX IF NOT EXISTS uk_procure_hardware_price_source
    ON public.procure_hardware_price (source_type, source_ref)
    WHERE source_type IS NOT NULL AND source_ref IS NOT NULL;

CREATE TABLE IF NOT EXISTS public.procure_price_approval (
    id BIGSERIAL PRIMARY KEY,
    price_type VARCHAR(20) NOT NULL,
    price_id BIGINT,
    action_type VARCHAR(20) NOT NULL,
    material_no VARCHAR(100),
    material_name VARCHAR(200),
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    before_price NUMERIC(18, 4),
    after_price NUMERIC(18, 4),
    status VARCHAR(20) DEFAULT 'pending',
    apply_reason TEXT,
    approval_comment TEXT,
    applied_by BIGINT,
    applied_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    approved_by BIGINT,
    approved_at TIMESTAMP WITHOUT TIME ZONE,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_procure_price_approval_status
    ON public.procure_price_approval (status, price_type, action_type);

UPDATE public.sys_menu
SET visible = '0',
    status = '0',
    update_by = 'procurecrab_master_price_pages',
    update_time = now(),
    remark = '主数据'
WHERE path = 'master'
  AND parent_id = 0;

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, "query", route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'), '主数据', 0, 13, 'master', NULL, '', 'Master',
    1, 0, 'M', '0', '0', '', 'table',
    'procurecrab_master_price_pages', now(), 'procurecrab_master_price_pages', now(), '主数据'
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE path = 'master' AND parent_id = 0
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
    planned.path,
    planned.component,
    '',
    planned.route_name,
    1,
    0,
    'C',
    '0',
    '0',
    planned.perms,
    planned.icon,
    'procurecrab_master_price_pages',
    now(),
    'procurecrab_master_price_pages',
    now(),
    planned.remark
FROM (
    VALUES
        ('供应商管理', 1, 'supplier', 'master/supplier/index', 'MasterSupplier', 'master:supplier:list', 'peoples', '内部采购供应商主档'),
        ('拆单规则', 2, 'splitRule', 'master/splitRule/index', 'MasterSplitRule', 'master:splitRule:list', 'tree-table', '采购拆单匹配规则'),
        ('钢料价格', 3, 'steelPrice', 'master/price/steel/index', 'MasterSteelPrice', 'master:steelPrice:list', 'money', '钢料价格库'),
        ('五金价格', 4, 'hardwarePrice', 'master/price/hardware/index', 'MasterHardwarePrice', 'master:hardwarePrice:list', 'shopping', '五金价格库')
) AS planned(menu_name, order_num, path, component, route_name, perms, icon, remark)
CROSS JOIN LATERAL (
    SELECT menu_id FROM public.sys_menu WHERE path = 'master' AND parent_id = 0 LIMIT 1
) AS parent_menu
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu existing
    WHERE existing.parent_id = parent_menu.menu_id
      AND existing.component = planned.component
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
    planned.path,
    planned.component,
    '',
    planned.route_name,
    1,
    0,
    'C',
    '0',
    '0',
    planned.perms,
    planned.icon,
    'procurecrab_master_price_pages',
    now(),
    'procurecrab_master_price_pages',
    now(),
    planned.remark
FROM (
    VALUES
        ('物料比价', 11, 'priceCompare', 'purchase/priceCompare/index', 'PurchasePriceCompare', 'purchase:priceCompare:list', 'chart', '多供应商价格对比'),
        ('异常价格', 12, 'priceException', 'purchase/priceException/index', 'PurchasePriceException', 'purchase:priceException:list', 'bug', '价格风险项'),
        ('价格审批', 13, 'priceApproval', 'purchase/priceApproval/index', 'PurchasePriceApproval', 'purchase:priceApproval:list', 'finished', '价格变更审批')
) AS planned(menu_name, order_num, path, component, route_name, perms, icon, remark)
CROSS JOIN LATERAL (
    SELECT menu_id FROM public.sys_menu WHERE path = 'purchase' AND parent_id = 0 LIMIT 1
) AS parent_menu
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu existing
    WHERE existing.parent_id = parent_menu.menu_id
      AND existing.component = planned.component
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
    'procurecrab_master_price_pages',
    now(),
    'procurecrab_master_price_pages',
    now(),
    planned.menu_name
FROM (
    VALUES
        ('供应商查询', 'master/supplier/index', 1, 'master:supplier:list'),
        ('供应商新增', 'master/supplier/index', 2, 'master:supplier:add'),
        ('供应商修改', 'master/supplier/index', 3, 'master:supplier:edit'),
        ('供应商删除', 'master/supplier/index', 4, 'master:supplier:remove'),
        ('供应商启停', 'master/supplier/index', 5, 'master:supplier:toggle'),
        ('拆单规则查询', 'master/splitRule/index', 1, 'master:splitRule:list'),
        ('拆单规则新增', 'master/splitRule/index', 2, 'master:splitRule:add'),
        ('拆单规则修改', 'master/splitRule/index', 3, 'master:splitRule:edit'),
        ('拆单规则删除', 'master/splitRule/index', 4, 'master:splitRule:remove'),
        ('拆单规则启停', 'master/splitRule/index', 5, 'master:splitRule:toggle'),
        ('钢料价格查询', 'master/price/steel/index', 1, 'master:steelPrice:list'),
        ('钢料价格新增', 'master/price/steel/index', 2, 'master:steelPrice:add'),
        ('钢料价格修改', 'master/price/steel/index', 3, 'master:steelPrice:edit'),
        ('钢料价格删除', 'master/price/steel/index', 4, 'master:steelPrice:remove'),
        ('钢料价格导入', 'master/price/steel/index', 5, 'master:steelPrice:import'),
        ('钢料价格导出', 'master/price/steel/index', 6, 'master:steelPrice:export'),
        ('五金价格查询', 'master/price/hardware/index', 1, 'master:hardwarePrice:list'),
        ('五金价格新增', 'master/price/hardware/index', 2, 'master:hardwarePrice:add'),
        ('五金价格修改', 'master/price/hardware/index', 3, 'master:hardwarePrice:edit'),
        ('五金价格删除', 'master/price/hardware/index', 4, 'master:hardwarePrice:remove'),
        ('五金价格导入', 'master/price/hardware/index', 5, 'master:hardwarePrice:import'),
        ('五金价格导出', 'master/price/hardware/index', 6, 'master:hardwarePrice:export'),
        ('物料比价查询', 'purchase/priceCompare/index', 1, 'purchase:priceCompare:list'),
        ('物料比价详情', 'purchase/priceCompare/index', 2, 'purchase:priceCompare:detail'),
        ('异常价格查询', 'purchase/priceException/index', 1, 'purchase:priceException:list'),
        ('异常价格详情', 'purchase/priceException/index', 2, 'purchase:priceException:detail'),
        ('异常价格处理', 'purchase/priceException/index', 3, 'purchase:priceException:resolve'),
        ('价格审批查询', 'purchase/priceApproval/index', 1, 'purchase:priceApproval:list'),
        ('价格审批通过', 'purchase/priceApproval/index', 2, 'purchase:priceApproval:approve'),
        ('价格审批驳回', 'purchase/priceApproval/index', 3, 'purchase:priceApproval:reject')
) AS planned(menu_name, component, order_num, perms)
JOIN public.sys_menu parent_menu
  ON parent_menu.component = planned.component
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu existing
    WHERE existing.parent_id = parent_menu.menu_id
      AND existing.perms = planned.perms
);

COMMIT;
