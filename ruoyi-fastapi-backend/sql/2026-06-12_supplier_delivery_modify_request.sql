-- Supplier delivery modify request workflow.

ALTER TABLE public.purchase_supplier_delivery
    ADD COLUMN IF NOT EXISTS modify_confirm_status varchar(30) DEFAULT 'none';

ALTER TABLE public.purchase_supplier_delivery
    ADD COLUMN IF NOT EXISTS pending_modify_request_id bigint;

COMMENT ON COLUMN public.purchase_supplier_delivery.modify_confirm_status IS 'none/pending/confirmed/rejected';
COMMENT ON COLUMN public.purchase_supplier_delivery.pending_modify_request_id IS 'pending supplier delivery modify request id';

CREATE TABLE IF NOT EXISTS public.purchase_supplier_delivery_modify_request (
    id bigserial PRIMARY KEY,
    request_no varchar(50) NOT NULL UNIQUE,
    delivery_id bigint NOT NULL,
    delivery_no varchar(50),
    partner_id bigint,
    partner_name varchar(200),
    before_payload text,
    after_payload text,
    change_reason varchar(500),
    status varchar(30) DEFAULT 'pending',
    supplier_remark varchar(500),
    exception_id bigint,
    requested_by bigint,
    requested_by_name varchar(100),
    requested_at timestamp,
    confirmed_by bigint,
    confirmed_by_name varchar(100),
    confirmed_at timestamp,
    created_at timestamp DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp,
    is_deleted smallint DEFAULT 0
);

COMMENT ON TABLE public.purchase_supplier_delivery_modify_request IS 'purchase supplier delivery modify request';
COMMENT ON COLUMN public.purchase_supplier_delivery_modify_request.request_no IS 'modify request no';
COMMENT ON COLUMN public.purchase_supplier_delivery_modify_request.status IS 'pending/confirmed/rejected/closed';

CREATE INDEX IF NOT EXISTS idx_psdmr_delivery_status
    ON public.purchase_supplier_delivery_modify_request (delivery_id, status);

CREATE INDEX IF NOT EXISTS idx_psdmr_partner_status
    ON public.purchase_supplier_delivery_modify_request (partner_id, status);

INSERT INTO public.sys_menu
    (menu_id, menu_name, parent_id, order_num, path, component, query, route_name, is_frame, is_cache, menu_type, visible, status, perms, icon, create_by, create_time, update_by, update_time, remark)
SELECT nextval('public.sys_menu_menu_id_seq'), '修改发货单', page.menu_id, 6, '#', '', '', '', 1, 0, 'F', '0', '0',
       'material:inbound:modifyDelivery', '#', 'admin', now(), '', NULL, '入库确认页发起供应商发货单修改'
  FROM public.sys_menu page
 WHERE page.component = 'warehouse/inbound/index'
   AND NOT EXISTS (
       SELECT 1
         FROM public.sys_menu existing
        WHERE existing.perms = 'material:inbound:modifyDelivery'
   )
 ORDER BY page.menu_id
 LIMIT 1;

UPDATE public.sys_menu
   SET menu_name = '修改发货单',
       order_num = 6,
       menu_type = 'F',
       visible = '0',
       status = '0',
       perms = 'material:inbound:modifyDelivery',
       update_by = 'admin',
       update_time = now(),
       remark = '入库确认页发起供应商发货单修改'
 WHERE perms = 'material:inbound:modifyDelivery';

WITH warehouse_roles AS (
    SELECT role_id
      FROM public.sys_role
     WHERE status = '0'
       AND del_flag = '0'
       AND (
           role_key IN ('entrust_warehouse_user', 'warehouse_user', 'warehouse_staff', 'warehouse_manager')
           OR role_name LIKE U&'%\4ed3\5e93\4eba\5458%'
       )
),
modify_menu AS (
    SELECT menu_id
      FROM public.sys_menu
     WHERE perms = 'material:inbound:modifyDelivery'
       AND status = '0'
)
INSERT INTO public.sys_role_menu (role_id, menu_id)
SELECT DISTINCT warehouse_roles.role_id, modify_menu.menu_id
  FROM warehouse_roles
 CROSS JOIN modify_menu
 WHERE NOT EXISTS (
       SELECT 1
         FROM public.sys_role_menu existing
        WHERE existing.role_id = warehouse_roles.role_id
          AND existing.menu_id = modify_menu.menu_id
   );

SELECT setval(
    'public.sys_menu_menu_id_seq',
    GREATEST(
        (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
        (SELECT last_value FROM public.sys_menu_menu_id_seq)
    ),
    true
);
