BEGIN;

CREATE TABLE IF NOT EXISTS public.supplier_split_category_config (
    id BIGSERIAL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    supplier_name VARCHAR(200),
    material_category VARCHAR(50) NOT NULL,
    category_name VARCHAR(200) NOT NULL,
    enabled SMALLINT NOT NULL DEFAULT 1,
    priority_no INTEGER,
    remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT NOT NULL DEFAULT 0
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_supplier_split_category_config_key
    ON public.supplier_split_category_config (supplier_id, material_category, category_name)
    WHERE is_deleted = 0;

CREATE INDEX IF NOT EXISTS idx_supplier_split_category_config_category
    ON public.supplier_split_category_config (material_category, category_name, enabled, priority_no);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, "query", route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT
    nextval('public.sys_menu_menu_id_seq'),
    '供应商分组配置',
    parent_menu.menu_id,
    6,
    'supplierSplitCategoryConfig',
    'master/supplierSplitCategoryConfig/index',
    '',
    'MasterSupplierSplitCategoryConfig',
    1,
    0,
    'C',
    '0',
    '0',
    'master:supplierSplitCategoryConfig:list',
    'connection',
    'supplier_split_category_config',
    now(),
    'supplier_split_category_config',
    now(),
    '供应商分组参与与优先级配置'
FROM (
    SELECT menu_id FROM public.sys_menu WHERE path = 'master' AND parent_id = 0 LIMIT 1
) AS parent_menu
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu WHERE perms = 'master:supplierSplitCategoryConfig:list'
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
    'supplier_split_category_config',
    now(),
    'supplier_split_category_config',
    now(),
    planned.menu_name
FROM (
    VALUES
        ('供应商分组配置查询', 1, 'master:supplierSplitCategoryConfig:list'),
        ('供应商分组配置新增', 2, 'master:supplierSplitCategoryConfig:add'),
        ('供应商分组配置修改', 3, 'master:supplierSplitCategoryConfig:edit'),
        ('供应商分组配置删除', 4, 'master:supplierSplitCategoryConfig:remove')
) AS planned(menu_name, order_num, perms)
JOIN public.sys_menu parent_menu
  ON parent_menu.component = 'master/supplierSplitCategoryConfig/index'
WHERE NOT EXISTS (
    SELECT 1 FROM public.sys_menu existing
    WHERE existing.parent_id = parent_menu.menu_id
      AND existing.perms = planned.perms
);

COMMIT;
