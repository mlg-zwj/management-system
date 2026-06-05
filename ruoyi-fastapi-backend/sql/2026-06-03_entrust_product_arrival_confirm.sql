-- 委外成品发货：对齐采购到货确认 + 仓储入库两段流程
-- 可重复执行

ALTER TABLE entrust_product_shipments
    ADD COLUMN IF NOT EXISTS outsource_type VARCHAR(20) DEFAULT 'part',
    ADD COLUMN IF NOT EXISTS arrival_status VARCHAR(32) DEFAULT 'pending_arrival_confirm',
    ADD COLUMN IF NOT EXISTS arrival_confirmed_qty INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS arrival_exception_qty INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS inbound_received_qty INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS return_qty INTEGER NOT NULL DEFAULT 0;

COMMENT ON COLUMN entrust_product_shipments.outsource_type IS '委外类型：part-零件委外 operation-工序委外';
COMMENT ON COLUMN entrust_product_shipments.arrival_status IS 'pending_arrival_confirm/partial_arrival_confirmed/arrival_confirmed';
COMMENT ON COLUMN entrust_product_shipments.arrival_confirmed_qty IS '累计到货确认数量';
COMMENT ON COLUMN entrust_product_shipments.arrival_exception_qty IS '累计到货异常数量（缺失+破损）';
COMMENT ON COLUMN entrust_product_shipments.inbound_received_qty IS '仓储已入库数量';
COMMENT ON COLUMN entrust_product_shipments.return_qty IS '已退回数量';

ALTER TABLE entrust_product_shipment_lines
    ADD COLUMN IF NOT EXISTS mold_no VARCHAR(64),
    ADD COLUMN IF NOT EXISTS is_end_operation BOOLEAN,
    ADD COLUMN IF NOT EXISTS arrival_confirmed_qty INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS arrival_exception_qty INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS inbound_received_qty INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS return_qty INTEGER NOT NULL DEFAULT 0;

COMMENT ON COLUMN entrust_product_shipment_lines.mold_no IS '模具号';
COMMENT ON COLUMN entrust_product_shipment_lines.is_end_operation IS '是否最后一道工序（来自 entrust_upload_lines）';
COMMENT ON COLUMN entrust_product_shipment_lines.arrival_confirmed_qty IS '累计到货确认数量';
COMMENT ON COLUMN entrust_product_shipment_lines.arrival_exception_qty IS '累计到货异常数量';
COMMENT ON COLUMN entrust_product_shipment_lines.inbound_received_qty IS '仓储已入库数量';
COMMENT ON COLUMN entrust_product_shipment_lines.return_qty IS '已退回数量';

-- 历史数据：原 received_qty 视为已到货确认（尚未走仓储入库时 inbound 仍为 0）
UPDATE entrust_product_shipment_lines
SET arrival_confirmed_qty = GREATEST(arrival_confirmed_qty, received_qty)
WHERE received_qty > 0 AND arrival_confirmed_qty = 0;

UPDATE entrust_product_shipments s
SET arrival_confirmed_qty = COALESCE((
    SELECT SUM(l.arrival_confirmed_qty) FROM entrust_product_shipment_lines l WHERE l.shipment_id = s.id
), 0),
    arrival_status = CASE
        WHEN COALESCE((SELECT SUM(l.arrival_confirmed_qty + l.arrival_exception_qty) FROM entrust_product_shipment_lines l WHERE l.shipment_id = s.id), 0) = 0
            THEN 'pending_arrival_confirm'
        WHEN COALESCE((SELECT SUM(l.arrival_confirmed_qty + l.arrival_exception_qty) FROM entrust_product_shipment_lines l WHERE l.shipment_id = s.id), 0)
            < COALESCE((SELECT SUM(l.qty) FROM entrust_product_shipment_lines l WHERE l.shipment_id = s.id), 0)
            THEN 'partial_arrival_confirmed'
        ELSE 'arrival_confirmed'
    END
WHERE s.arrival_status IS NULL OR s.arrival_status = 'pending_arrival_confirm';

-- 菜单：成品到货确认（替换原「成品确认收货」入口文案与路由）
UPDATE public.sys_menu
SET menu_name = '到货确认',
    path = 'arrivalConfirm',
    component = 'entrust/arrivalConfirm/index',
    perms = 'entrust:arrivalConfirm:list',
    remark = '委外成品到货确认（采购中间环节，确认后进入仓储入库）',
    update_time = now()
WHERE menu_id = 9512;

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '到货确认提交', page.menu_id, 1, '#', '', '', '', 1, 0, 'F', '0', '0',
       'entrust:arrivalConfirm:confirm', '#', 'admin', now(), '', NULL, '提交委外到货确认'
FROM (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'entrust:arrivalConfirm:list'
     ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
     LIMIT 1
) page
WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'entrust:arrivalConfirm:confirm');

UPDATE public.sys_menu child
   SET menu_name = '到货确认提交',
       parent_id = page.menu_id,
       order_num = 1,
       path = '#',
       component = '',
       query = '',
       route_name = '',
       is_frame = 1,
       is_cache = 0,
       menu_type = 'F',
       visible = '0',
       status = '0',
       icon = '#',
       update_by = 'admin',
       update_time = now(),
       remark = '提交委外到货确认'
  FROM (
      SELECT menu_id
        FROM public.sys_menu
       WHERE perms = 'entrust:arrivalConfirm:list'
       ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
       LIMIT 1
  ) page
 WHERE child.perms = 'entrust:arrivalConfirm:confirm';

INSERT INTO public.sys_menu (
    menu_id, menu_name, parent_id, order_num, path, component, query, route_name,
    is_frame, is_cache, menu_type, visible, status, perms, icon,
    create_by, create_time, update_by, update_time, remark
)
SELECT nextval('public.sys_menu_menu_id_seq'), '委外入库确认', page.menu_id, 2, '#', '', '', '', 1, 0, 'F', '0', '0',
       'entrust:arrivalConfirm:inbound', '#', 'admin', now(), '', NULL, '委外成品仓储入库确认'
FROM (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'entrust:arrivalConfirm:list'
     ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
     LIMIT 1
) page
WHERE NOT EXISTS (SELECT 1 FROM public.sys_menu WHERE perms = 'entrust:arrivalConfirm:inbound');

UPDATE public.sys_menu child
   SET menu_name = '委外入库确认',
       parent_id = page.menu_id,
       order_num = 2,
       path = '#',
       component = '',
       query = '',
       route_name = '',
       is_frame = 1,
       is_cache = 0,
       menu_type = 'F',
       visible = '0',
       status = '0',
       icon = '#',
       update_by = 'admin',
       update_time = now(),
       remark = '委外成品仓储入库确认'
  FROM (
      SELECT menu_id
        FROM public.sys_menu
       WHERE perms = 'entrust:arrivalConfirm:list'
       ORDER BY CASE WHEN menu_id = 9512 THEN 0 ELSE 1 END, menu_id
       LIMIT 1
  ) page
 WHERE child.perms = 'entrust:arrivalConfirm:inbound';

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT page_role.role_id, confirm_menu.menu_id
  FROM public.sys_role_menu page_role
  JOIN public.sys_menu page_menu
    ON page_menu.menu_id = page_role.menu_id
  JOIN public.sys_menu confirm_menu
    ON confirm_menu.perms = 'entrust:arrivalConfirm:confirm'
 WHERE page_menu.perms = 'entrust:arrivalConfirm:list'
   AND NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = page_role.role_id
          AND existing.menu_id = confirm_menu.menu_id
   );

INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT inbound_role.role_id, inbound_menu.menu_id
  FROM public.sys_role_menu inbound_role
  JOIN public.sys_menu material_inbound_menu
    ON material_inbound_menu.menu_id = inbound_role.menu_id
  JOIN public.sys_menu inbound_menu
    ON inbound_menu.perms = 'entrust:arrivalConfirm:inbound'
 WHERE material_inbound_menu.perms = 'material:inbound:add'
   AND NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = inbound_role.role_id
          AND existing.menu_id = inbound_menu.menu_id
   );

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);
